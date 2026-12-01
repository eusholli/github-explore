"""Measured codebase size (LOC) and exact default-branch churn, from shallow git clones.

For each repo: shallow-clone the default branch, pick the last first-parent commit of
every month, count lines at the first snapshot (diff against the empty tree) and then
accumulate each month's snapshot-to-snapshot numstat. Gross churn (every first-parent
commit's diff, merge commits diffed against their first parent) is bucketed by commit
date. The clone is deleted afterwards unless --keep is given.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path

import pathspec

from .ai_markers import AGENT_EARLIEST, detect
from .crawl import months, _next_month
from .store import ROOT

CLONE_DIR = ROOT / "data" / "clones"
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
FIRST_MONTH = "2020-12"  # baseline snapshot, so Jan 2021 growth is measurable
SHALLOW_SINCE = "2020-10-01"

# Vendored, generated, lock and snapshot files are excluded from every count.
EXCLUDE_GLOBS = [
    "**/vendor/**", "**/vendored/**", "**/third_party/**", "**/third-party/**", "**/thirdparty/**",
    "**/3rdparty/**", "**/extern/**", "**/external/**", "**/node_modules/**", "**/bower_components/**",
    "deps/**",  # node, redis: vendored v8/openssl/jemalloc
    "**/Pods/**",  # CocoaPods
    "**/package-lock.json", "**/yarn.lock", "**/pnpm-lock.yaml", "**/*.lock", "**/go.sum",
    "**/bun.lockb", "**/npm-shrinkwrap.json",
    "**/*.min.js", "**/*.min.css", "**/*.map", "**/*.bundle.js",
    "**/__snapshots__/**", "**/*.snap",
    "**/generated/**", "**/*.generated.*", "**/*_generated.*", "**/*.pb.go", "**/*_pb2.py", "**/*.pb.h", "**/*.pb.cc",
]
PATHSPECS = [f":(exclude,glob){g}" for g in EXCLUDE_GLOBS]

# Repo-specific vendored trees whose folder names are too generic to exclude globally.
REPO_EXCLUDE_GLOBS: dict[str, list[str]] = {
    "ClickHouse/ClickHouse": ["contrib/**", "base/poco/**"],  # third-party libs, vendored Poco
    # TanStack Router's generated route tree; MPEG-TS video segments named *.ts (binary today, guarded anyway).
    "appwrite/appwrite": ["**/public/videos/**/*.ts", "**/routeTree.gen.ts"],
}


def _repo(repo_dir: Path) -> str:
    return repo_dir.name.replace("__", "/", 1)  # clone dirs are named owner__name


def pathspecs(repo_dir: Path) -> list[str]:
    """Exclude pathspecs for a clone."""
    return PATHSPECS + [f":(exclude,glob){g}" for g in REPO_EXCLUDE_GLOBS.get(_repo(repo_dir), [])]


# Deterministically generated trees that a repo's .gitattributes doesn't fully mark. Rules are
# (gitignore-style pattern, generated?) and, as in .gitattributes, the last matching rule wins.
# ccxt: every language binding is transpiled from ts/src by build/transpile*.ts, except the
# hand-written base classes. Before its 2023 TypeScript move js/ was the source, so dropping js/
# turns that move into a one-off level shift (flagged later) instead of double counting after it.
REPO_GENERATED_RULES: dict[str, list[tuple[str, bool]]] = {
    "ccxt/ccxt": [(f"/{d}/**", True) for d in ("python", "php", "js", "dist", "cs", "go", "java", "rust")]
                 + [("**/base/**", False)],
}

_ATTR = re.compile(r"^(-|!)?linguist-(generated|vendored)(?:=(\S+))?$")


def parse_gitattributes(text: str, base: str = "") -> list[tuple[str, bool]]:
    """linguist-generated/-vendored rules from one .gitattributes file located in directory `base`."""
    rules = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("[attr]"):
            continue
        pat, *attrs = line.split()
        val = None
        for a in attrs:
            m = _ATTR.match(a)
            if m:
                neg, _, v = m.groups()
                val = not neg and (v is None or v.lower() in ("true", "1"))
        if val is None:
            continue
        if base:
            body = pat.lstrip("/")
            pat = f"/{base}/{body}" if "/" in pat.rstrip("/") else f"/{base}/**/{pat}"
        rules.append((pat, val))
    return rules


class GeneratedFilter:
    """Path predicate for generated/vendored files; the last matching rule wins. Results are cached."""

    def __init__(self, rules: list[tuple[str, bool]]):
        self.rules = [(pathspec.PathSpec.from_lines("gitignore", [p]).patterns[0].regex, v, p) for p, v in rules]
        self.globs = [p for p, v in rules if v]
        self._cache: dict[str, bool] = {}

    def __call__(self, path: str) -> bool:
        hit = self._cache.get(path)
        if hit is None:
            hit = False
            for rx, v, _ in self.rules:
                if rx.match(path):
                    hit = v
            self._cache[path] = hit
        return hit


def generated_filter(repo_dir: Path) -> GeneratedFilter:
    """Rules from every .gitattributes at HEAD plus REPO_GENERATED_RULES, applied to all of history."""
    names = _git(repo_dir, "ls-tree", "-r", "--name-only", "-z", "HEAD").split(b"\0")
    rules = []
    for n in sorted((x.decode("utf-8", "replace") for x in names if x.endswith(b".gitattributes")),
                    key=lambda x: x.count("/")):
        if n.rsplit("/", 1)[-1] != ".gitattributes":
            continue
        text = _git(repo_dir, "show", f"HEAD:{n}").decode("utf-8", "replace")
        rules += parse_gitattributes(text, n.rsplit("/", 1)[0] if "/" in n else "")
    return GeneratedFilter(rules + REPO_GENERATED_RULES.get(_repo(repo_dir), []))

CODE_EXT = {
    "py", "pyi", "pyx", "pxd", "js", "jsx", "mjs", "cjs", "ts", "tsx", "mts", "cts", "go", "rs",
    "c", "h", "cc", "cpp", "cxx", "hpp", "hh", "hxx", "inl", "ipp", "m", "mm", "cu", "cuh", "s", "asm",
    "swift", "java", "kt", "kts", "scala", "groovy", "rb", "php", "cs", "fs", "lua", "vim", "el",
    "sh", "bash", "zsh", "fish", "ps1", "gd", "dart", "svelte", "vue", "astro", "css", "scss", "sass", "less",
    "sql", "proto", "cmake", "zig", "r", "jl", "ex", "exs", "erl", "hs", "ml", "mli", "clj", "cljs", "cljc",
    "v", "sol",
    "glsl", "hlsl", "wgsl", "metal", "td", "ll", "mlir", "gn", "gni", "bzl", "nix", "tf",
}
CODE_NAMES = {"makefile", "cmakelists.txt", "dockerfile", "build", "build.bazel", "rakefile", "meson.build"}


def is_code(path: str) -> bool:
    name = path.rsplit("/", 1)[-1].lower()
    if name in CODE_NAMES:
        return True
    return "." in name and name.rsplit(".", 1)[1] in CODE_EXT


_TEST_DIR = re.compile(r"(^|/)(tests?|__tests__|unittests?|spec|specs|testdata|test_data|testing|fixtures|e2e"
                       r"|[^/]*[._-]tests?)/", re.I)
_TEST_FILE = re.compile(r"([._-](test|tests|spec)\.[^/.]+$)|((^|/)test_[^/]*\.py$)"
                        r"|([a-z0-9]Tests?\.(java|kt|kts|scala|cs|swift|php|groovy|m|mm)$)")


def is_test(path: str) -> bool:
    return bool(_TEST_DIR.search(path) or _TEST_FILE.search(path))


def dir_key(path: str) -> str:
    """Top two directory levels of a path, e.g. `packages/core/`; root files map to `/`."""
    parts = path.split("/")[:-1][:2]
    return "/".join(parts) + "/" if parts else "/"


@dataclass
class Delta:
    added: int = 0
    deleted: int = 0
    added_code: int = 0
    deleted_code: int = 0
    added_test: int = 0      # code lines in test paths (subset of *_code)
    deleted_test: int = 0
    excluded: int = 0        # net lines dropped by the generated-code filter
    dirs: dict[str, list[int]] = field(default_factory=dict)  # dir -> [net_all, net_code]
    skip: Callable[[str], bool] | None = field(default=None, repr=False)

    def add(self, a: int, d: int, path: str) -> None:
        if self.skip is not None and self.skip(path):
            self.excluded += a - d
            return
        self.added += a
        self.deleted += d
        code = is_code(path)
        if code:
            self.added_code += a
            self.deleted_code += d
            if is_test(path):
                self.added_test += a
                self.deleted_test += d
        n = self.dirs.setdefault(dir_key(path), [0, 0])
        n[0] += a - d
        if code:
            n[1] += a - d

    def merge(self, o: "Delta") -> None:
        """Add another delta's line counts (not its dirs)."""
        for f in ("added", "deleted", "added_code", "deleted_code", "added_test", "deleted_test", "excluded"):
            setattr(self, f, getattr(self, f) + getattr(o, f))

    def top_dirs(self, k: int = 3) -> list[list]:
        """Directories with the largest code-line net change: [[dir, net_code, net_all], ...]."""
        items = sorted(self.dirs.items(), key=lambda kv: -abs(kv[1][1]))[:k]
        return [[d, v[1], v[0]] for d, v in items if v[1] or v[0]]


def parse_numstat_z(out: bytes, delta: Delta | None = None) -> Delta:
    """Parse `git diff/log --numstat -z` output. Binary files (`-`) are skipped.

    Records are `A\\tD\\tpath\\0`, or `A\\tD\\t\\0old\\0new\\0` for renames. In `git log`
    output, lines that don't look like a numstat record (commit headers) are ignored.
    """
    delta = delta or Delta()
    toks = out.split(b"\0")
    i = 0
    while i < len(toks):
        t = toks[i]
        # git log puts the commit header and a newline before the first record
        if b"\n" in t:
            t = t.rsplit(b"\n", 1)[1]
        parts = t.split(b"\t")
        i += 1
        if len(parts) != 3:
            continue
        a, d, path = parts
        if path == b"":  # rename: next two tokens are old and new path
            path = toks[i + 1] if i + 1 < len(toks) else b""
            i += 2
        if a == b"-" or not a.isdigit() or not d.isdigit():
            continue
        delta.add(int(a), int(d), path.decode("utf-8", "replace"))
    return delta


def _git(repo_dir: Path, *args: str) -> bytes:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    r = subprocess.run(["git", "-C", str(repo_dir), *args], capture_output=True, env=env)
    if r.returncode:
        raise RuntimeError(f"git {' '.join(args[:3])} failed: {r.stderr.decode(errors='replace')[:500]}")
    return r.stdout


def clone(repo: str, dest: Path, full: bool = False) -> None:
    if (dest / ".git").exists() or (dest / "HEAD").exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    r = subprocess.run(
        ["git", "clone", "--quiet", "--single-branch", "--no-tags", "--no-checkout",
         *([] if full else [f"--shallow-since={SHALLOW_SINCE}"]), f"https://github.com/{repo}.git", str(dest)],
        capture_output=True, env=env)
    if r.returncode:
        shutil.rmtree(dest, ignore_errors=True)
        raise RuntimeError(f"clone {repo} failed: {r.stderr.decode(errors='replace')[:500]}")


def _diff(repo_dir: Path, a: str, b: str, skip=None) -> Delta:
    return parse_numstat_z(_git(repo_dir, "-c", "core.quotepath=off", "diff", "--numstat", "-z", "-M",
                                a, b, "--", *pathspecs(repo_dir)), Delta(skip=skip))


def _ts(d: date) -> str:
    return f"{d.isoformat()}T00:00:00Z"


@dataclass
class Month:
    month: date
    sha: str
    loc_all: int = 0
    loc_code: int = 0
    loc_test: int = 0
    excluded: int = 0   # generated/vendored lines present at month end that the filter dropped
    snap: Delta = field(default_factory=Delta)
    gross: Delta = field(default_factory=Delta)
    fp_commits: int = 0
    ai: Delta = field(default_factory=Delta)      # lines of commits with a disclosed-AI marker
    ai_commits: int = 0
    ai_by_agent: dict[str, int] = field(default_factory=dict)  # agent -> added code lines
    bot: Delta = field(default_factory=Delta)     # lines of automation commits
    max_net: int = 0     # net code lines of the month's largest commit (by |net|)
    max_test: int = 0    # ...of which in test paths
    max_sha: str = ""


@dataclass
class Result:
    months: list[Month]
    dirs: dict[str, list[int]]  # dir -> [loc_all_start, loc_code_start, loc_all_end, loc_code_end]
    generated_globs: list[str] = field(default_factory=list)


def measure(repo_dir: Path, start: str, end: str) -> Result:
    """Month-end LOC and churn for every month in [start, end]. The first month is the baseline."""
    ms = months(start, end)
    out: list[Month] = []
    for m in ms:
        sha = _git(repo_dir, "rev-list", "--first-parent", "-1", f"--before={_ts(_next_month(m))}", "HEAD").strip().decode()
        if sha:
            out.append(Month(m, sha))
    if not out:
        return Result(out, {})
    gen = generated_filter(repo_dir)
    # baseline: full line count at the first snapshot
    base = _diff(repo_dir, EMPTY_TREE, out[0].sha, gen)
    out[0].loc_all, out[0].loc_code, out[0].loc_test = base.added, base.added_code, base.added_test
    out[0].excluded = base.excluded
    dirs = {k: [v[0], v[1], v[0], v[1]] for k, v in base.dirs.items()}
    for prev, cur in zip(out, out[1:]):
        d = _diff(repo_dir, prev.sha, cur.sha, gen) if cur.sha != prev.sha else Delta()
        cur.snap = d
        cur.loc_all = prev.loc_all + d.added - d.deleted
        cur.loc_code = prev.loc_code + d.added_code - d.deleted_code
        cur.loc_test = prev.loc_test + d.added_test - d.deleted_test
        cur.excluded = prev.excluded + d.excluded
        for k, (na, nc) in d.dirs.items():
            v = dirs.setdefault(k, [0, 0, 0, 0])
            v[2] += na
            v[3] += nc
    _gross(repo_dir, out, gen)
    return Result(out, dirs, gen.globs)


_NOREPLY = re.compile(r"^(?:\d+\+)?([^@]+)@users\.noreply\.github\.com$", re.I)


def _gross(repo_dir: Path, out: list[Month], gen=None) -> None:
    """Every first-parent commit's numstat into its (committer-date) month: gross churn, lines of
    commits with a disclosed-AI marker (message trailers/links, author), and the largest commit."""
    by_month = {m.month: m for m in out}
    since, until = out[0].month, _next_month(out[-1].month)
    # header: SEP <ts> \x02 <sha> \x02 <author name> \x02 <author email> \x02 <message> END, then numstat.
    # Multi-byte separators: commit messages can contain stray control bytes (grafana has a \x01).
    raw = _git(repo_dir, "-c", "core.quotepath=off", "log", "--first-parent", "--diff-merges=first-parent",
               "--numstat", "-z", "--format=%x01ghx%x01%ct%x02%H%x02%an%x02%ae%x02%B%x03ghx%x03",
               f"--since={_ts(since)}",
               f"--until={_ts(until)}", "HEAD", "--", *pathspecs(repo_dir))
    for chunk in raw.split(b"\x01ghx\x01")[1:]:
        head, _, body = chunk.partition(b"\x03ghx\x03")
        ts, sha, name, email, msg = (head.split(b"\x02", 4) + [b""] * 5)[:5]
        ts = ts.strip(b"\0").strip()
        if not ts.isdigit():
            continue
        ts = int(ts)
        dt = datetime.fromtimestamp(ts, tz=timezone.utc).date()
        m = by_month.get(date(dt.year, dt.month, 1))
        if m is None:
            continue
        m.fp_commits += 1
        c = parse_numstat_z(body, Delta(skip=gen))
        m.gross.merge(c)
        net = c.added_code - c.deleted_code
        if abs(net) > abs(m.max_net):
            m.max_net, m.max_test, m.max_sha = net, c.added_test - c.deleted_test, sha.decode()
        em = _NOREPLY.match(email.decode("utf-8", "replace").strip())
        mk = detect(author=em.group(1) if em else None, author_name=name.decode("utf-8", "replace"),
                    text=msg.decode("utf-8", "replace"))
        if mk.is_ai and mk.agent in AGENT_EARLIEST and dt.isoformat() < AGENT_EARLIEST[mk.agent]:
            continue
        if mk.is_ai:
            m.ai.merge(c)
            m.ai_commits += 1
            m.ai_by_agent[mk.agent or "other"] = m.ai_by_agent.get(mk.agent or "other", 0) + c.added_code
        elif mk.is_automation:
            m.bot.merge(c)


def save(con, repo: str, res: Result) -> None:
    con.execute("DELETE FROM repo_loc_month WHERE repo = ?", [repo])
    con.execute("DELETE FROM repo_loc_dir WHERE repo = ?", [repo])
    con.execute("DELETE FROM repo_loc_meta WHERE repo = ?", [repo])
    con.executemany(
        """INSERT INTO repo_loc_month (repo, month, sha, loc_all, loc_code, added, deleted,
           added_code, deleted_code, gross_added, gross_deleted, gross_added_code, gross_deleted_code, fp_commits,
           top_dirs, loc_test, added_test, deleted_test, gross_added_test, gross_deleted_test, excluded_lines,
           ai_commits, ai_added, ai_deleted, ai_added_code, ai_deleted_code, ai_added_test, ai_by_agent,
           bot_added_code, bot_deleted_code, max_commit_net, max_commit_sha, max_commit_test)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        [[repo, r.month, r.sha, r.loc_all, r.loc_code, r.snap.added, r.snap.deleted, r.snap.added_code,
          r.snap.deleted_code, r.gross.added, r.gross.deleted, r.gross.added_code, r.gross.deleted_code,
          r.fp_commits, json.dumps(r.snap.top_dirs()), r.loc_test, r.snap.added_test, r.snap.deleted_test,
          r.gross.added_test, r.gross.deleted_test, r.excluded, r.ai_commits, r.ai.added, r.ai.deleted,
          r.ai.added_code, r.ai.deleted_code, r.ai.added_test, json.dumps(r.ai_by_agent), r.bot.added_code,
          r.bot.deleted_code, r.max_net, r.max_sha or None, r.max_test] for r in res.months])
    keep = [(k, v) for k, v in res.dirs.items() if max(map(abs, v)) >= 1000]
    con.executemany("INSERT INTO repo_loc_dir VALUES (?,?,?,?,?,?)", [[repo, k, *v] for k, v in keep])
    con.execute("INSERT INTO repo_loc_meta (repo, generated_globs) VALUES (?, ?)", [repo, json.dumps(res.generated_globs)])


def _work(repo: str, start: str, end: str, keep: bool) -> tuple[str, Result]:
    dest = CLONE_DIR / repo.replace("/", "__")
    try:
        clone(repo, dest)
        res = measure(dest, start, end)
        first = date(*map(int, start.split("-")), 1)
        if not res.months or res.months[0].month > first:
            # --shallow-since can cut the first-parent chain short (out-of-order commit dates);
            # fall back to a full clone so the series starts at the baseline month
            shutil.rmtree(dest, ignore_errors=True)
            clone(repo, dest, full=True)
            res = measure(dest, start, end)
        return repo, res
    finally:
        if not keep:
            shutil.rmtree(dest, ignore_errors=True)


def run(con, repos: list[str], end: str, start: str = FIRST_MONTH, keep: bool = False, workers: int = 2,
        redo: bool = False) -> None:
    """Measure repos not yet done for `end` (rows lacking the current columns count as not done, so
    a plain rerun resumes an interrupted re-count). `redo` forces every listed repo."""
    last = date(*map(int, end.split("-")), 1)
    done = {r for (r,) in con.execute(
        "SELECT repo FROM repo_loc_month WHERE month = ? AND loc_test IS NOT NULL AND max_commit_test IS NOT NULL",
        [last]).fetchall()}
    if redo:
        done = set()
    todo = [r for r in repos if r not in done]
    print(f"loc: {len(todo)} repos to measure ({len(done)} already done)", flush=True)
    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(_work, r, start, end, keep): r for r in todo}
        for f in as_completed(futs):
            r = futs[f]
            try:
                _, res = f.result()
            except Exception as e:  # keep going; the repo is retried next run
                print(f"  FAIL {r}: {e}", flush=True)
                continue
            save(con, r, res)
            rows = res.months
            if rows:
                a, b = rows[0], rows[-1]
                print(f"  {r}: code LOC {a.loc_code:,} -> {b.loc_code:,} "
                      f"({b.loc_code / max(a.loc_code, 1):.2f}x), {len(rows)} months", flush=True)


def branch_monthly_net(repo_dir: Path, merge_sha: str, path: str) -> dict[str, dict[str, int]]:
    """Per author-month code lines of the branch a merge commit brought in (`merge^1..merge^2`,
    non-merge commits under `path`): when work was written, not when it landed. Used to re-date a
    level shift that is an in-repo rewrite developed on a long-lived branch.
    Returns {"YYYY-MM": {"net_code", "net_test", "added_code", "ai_added_code"}}."""
    gen = generated_filter(repo_dir)
    raw = _git(repo_dir, "-c", "core.quotepath=off", "log", "--no-merges", "--numstat", "-z",
               "--format=%x01ghx%x01%at%x02%H%x02%an%x02%ae%x02%B%x03ghx%x03",
               f"{merge_sha}^1..{merge_sha}^2", "--", path, *pathspecs(repo_dir))
    out: dict[str, dict[str, int]] = {}
    for chunk in raw.split(b"\x01ghx\x01")[1:]:
        head, _, body = chunk.partition(b"\x03ghx\x03")
        ts, _sha, name, email, msg = (head.split(b"\x02", 4) + [b""] * 5)[:5]
        ts = ts.strip(b"\0").strip()
        if not ts.isdigit():
            continue
        dt = datetime.fromtimestamp(int(ts), tz=timezone.utc).date()
        c = parse_numstat_z(body, Delta(skip=gen))
        m = out.setdefault(f"{dt.year:04d}-{dt.month:02d}",
                           {"net_code": 0, "net_test": 0, "added_code": 0, "ai_added_code": 0})
        m["net_code"] += c.added_code - c.deleted_code
        m["net_test"] += c.added_test - c.deleted_test
        m["added_code"] += c.added_code
        em = _NOREPLY.match(email.decode("utf-8", "replace").strip())
        mk = detect(author=em.group(1) if em else None, author_name=name.decode("utf-8", "replace"),
                    text=msg.decode("utf-8", "replace"))
        if mk.is_ai and not (mk.agent in AGENT_EARLIEST and dt.isoformat() < AGENT_EARLIEST[mk.agent]):
            m["ai_added_code"] += c.added_code
    return dict(sorted(out.items()))
