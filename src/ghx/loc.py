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
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path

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
}


def pathspecs(repo_dir: Path) -> list[str]:
    """Exclude pathspecs for a clone (clone dirs are named owner__name)."""
    repo = repo_dir.name.replace("__", "/", 1)
    return PATHSPECS + [f":(exclude,glob){g}" for g in REPO_EXCLUDE_GLOBS.get(repo, [])]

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
    dirs: dict[str, list[int]] = field(default_factory=dict)  # dir -> [net_all, net_code]

    def add(self, a: int, d: int, path: str) -> None:
        self.added += a
        self.deleted += d
        code = is_code(path)
        if code:
            self.added_code += a
            self.deleted_code += d
        n = self.dirs.setdefault(dir_key(path), [0, 0])
        n[0] += a - d
        if code:
            n[1] += a - d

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


def _diff(repo_dir: Path, a: str, b: str) -> Delta:
    return parse_numstat_z(_git(repo_dir, "-c", "core.quotepath=off", "diff", "--numstat", "-z", "-M",
                                a, b, "--", *pathspecs(repo_dir)))


def _ts(d: date) -> str:
    return f"{d.isoformat()}T00:00:00Z"


@dataclass
class Month:
    month: date
    sha: str
    loc_all: int = 0
    loc_code: int = 0
    snap: Delta = field(default_factory=Delta)
    gross: Delta = field(default_factory=Delta)
    fp_commits: int = 0


@dataclass
class Result:
    months: list[Month]
    dirs: dict[str, list[int]]  # dir -> [loc_all_start, loc_code_start, loc_all_end, loc_code_end]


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
    # baseline: full line count at the first snapshot
    base = _diff(repo_dir, EMPTY_TREE, out[0].sha)
    out[0].loc_all, out[0].loc_code = base.added, base.added_code
    dirs = {k: [v[0], v[1], v[0], v[1]] for k, v in base.dirs.items()}
    for prev, cur in zip(out, out[1:]):
        d = _diff(repo_dir, prev.sha, cur.sha) if cur.sha != prev.sha else Delta()
        cur.snap = d
        cur.loc_all = prev.loc_all + d.added - d.deleted
        cur.loc_code = prev.loc_code + d.added_code - d.deleted_code
        for k, (na, nc) in d.dirs.items():
            v = dirs.setdefault(k, [0, 0, 0, 0])
            v[2] += na
            v[3] += nc
    _gross(repo_dir, out)
    return Result(out, dirs)


def _gross(repo_dir: Path, out: list[Month]) -> None:
    """Sum every first-parent commit's numstat into its (committer-date) month."""
    by_month = {m.month: m for m in out}
    since, until = out[0].month, _next_month(out[-1].month)
    raw = _git(repo_dir, "-c", "core.quotepath=off", "log", "--first-parent", "--diff-merges=first-parent",
               "--numstat", "-z", "--format=%x01%ct", f"--since={_ts(since)}", f"--until={_ts(until)}",
               "HEAD", "--", *pathspecs(repo_dir))
    for chunk in raw.split(b"\x01")[1:]:
        head, _, body = chunk.partition(b"\n")
        ts = int(head.strip(b"\0").strip() or 0)
        dt = datetime.fromtimestamp(ts, tz=timezone.utc).date()
        m = by_month.get(date(dt.year, dt.month, 1))
        if m is None:
            continue
        m.fp_commits += 1
        parse_numstat_z(body, m.gross)


def save(con, repo: str, res: Result) -> None:
    con.execute("DELETE FROM repo_loc_month WHERE repo = ?", [repo])
    con.execute("DELETE FROM repo_loc_dir WHERE repo = ?", [repo])
    con.executemany(
        """INSERT INTO repo_loc_month (repo, month, sha, loc_all, loc_code, added, deleted,
           added_code, deleted_code, gross_added, gross_deleted, gross_added_code, gross_deleted_code, fp_commits,
           top_dirs) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        [[repo, r.month, r.sha, r.loc_all, r.loc_code, r.snap.added, r.snap.deleted, r.snap.added_code,
          r.snap.deleted_code, r.gross.added, r.gross.deleted, r.gross.added_code, r.gross.deleted_code,
          r.fp_commits, json.dumps(r.snap.top_dirs())] for r in res.months])
    keep = [(k, v) for k, v in res.dirs.items() if max(map(abs, v)) >= 1000]
    con.executemany("INSERT INTO repo_loc_dir VALUES (?,?,?,?,?,?)", [[repo, k, *v] for k, v in keep])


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


def run(con, repos: list[str], end: str, start: str = FIRST_MONTH, keep: bool = False, workers: int = 2) -> None:
    last = date(*map(int, end.split("-")), 1)
    done = {r for (r,) in con.execute("SELECT repo FROM repo_loc_month WHERE month = ? AND top_dirs IS NOT NULL", [last]).fetchall()}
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
