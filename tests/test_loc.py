import os
import subprocess
from datetime import date

from ghx.loc import dir_key, is_code, measure, parse_numstat_z


def test_is_code():
    assert is_code("src/a.py") and is_code("x/Makefile") and is_code("a/b.tsx")
    assert not is_code("README.md") and not is_code("data.json") and not is_code("noext")


def test_dir_key():
    assert dir_key("a.py") == "/" and dir_key("src/a.py") == "src/" and dir_key("pkg/core/x/y.ts") == "pkg/core/"


def test_parse_numstat_binary_and_rename():
    out = b"3\t1\ta.py\x00-\t-\timg.png\x0010\t0\t\x00old.md\x00new.py\x00"
    d = parse_numstat_z(out)
    assert (d.added, d.deleted) == (13, 1)
    assert (d.added_code, d.deleted_code) == (13, 1)  # rename classified by its new path


def _commit(repo, when: str, files: dict[str, str | None], msg="c"):
    for name, body in files.items():
        p = repo / name
        if body is None:
            subprocess.run(["git", "-C", str(repo), "rm", "-q", name], check=True)
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)
        subprocess.run(["git", "-C", str(repo), "add", name], check=True)
    env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when,
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", msg], check=True, env=env)


def test_measure_accumulates(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    lines = lambda n: "".join(f"l{i}\n" for i in range(n))  # noqa: E731
    _commit(repo, "2020-12-10T12:00:00Z", {"a.py": lines(10), "README.md": lines(5), "vendor/x.js": lines(100)})
    _commit(repo, "2021-01-05T12:00:00Z", {"b.go": lines(20)})
    _commit(repo, "2021-01-20T12:00:00Z", {"b.go": lines(15)})        # -5
    # Feb: no commits
    _commit(repo, "2021-03-03T12:00:00Z", {"a.py": None, "c.md": lines(4)})

    res = measure(repo, "2020-12", "2021-03")
    rows = res.months
    by = {r.month: r for r in rows}
    assert [r.month for r in rows] == [date(2020, 12, 1), date(2021, 1, 1), date(2021, 2, 1), date(2021, 3, 1)]
    assert (by[date(2020, 12, 1)].loc_code, by[date(2020, 12, 1)].loc_all) == (10, 15)  # vendor/ excluded
    jan = by[date(2021, 1, 1)]
    assert (jan.loc_code, jan.loc_all) == (25, 30)
    assert (jan.snap.added, jan.snap.deleted) == (15, 0)       # net snapshot diff
    assert (jan.gross.added, jan.gross.deleted) == (20, 5)     # every commit counted
    assert jan.fp_commits == 2
    feb = by[date(2021, 2, 1)]
    assert feb.loc_code == 25 and feb.fp_commits == 0 and feb.gross.added == 0
    mar = by[date(2021, 3, 1)]
    assert (mar.loc_code, mar.loc_all) == (15, 24)
    assert mar.snap.top_dirs()[0] == ["/", -10, -6]
    assert res.dirs["/"] == [15, 10, 24, 15]


def test_is_test():
    from ghx.loc import is_test
    for p in ["tests/a.py", "src/__tests__/x.ts", "pkg/foo_test.go", "a/b.test.tsx", "a/b.spec.ts", "x/test_y.py",
              "src/FooTest.java", "llvm/test/CodeGen/x.ll", "js/js.tests/a.kt", "e2e/run.ts", "llvm/unittests/a.cpp"]:
        assert is_test(p), p
    for p in ["src/contest.py", "src/attest.go", "src/latest/x.py", "src/testimony.ts", "src/Contest.java"]:
        assert not is_test(p), p


def test_gitattributes_rules():
    from ghx.loc import GeneratedFilter, parse_gitattributes
    text = """# c
*.* text eol=lf
dist/** linguist-generated=true
php/*.php linguist-generated
*.pb.ts linguist-generated
keep/** linguist-vendored
keep/mine.py -linguist-vendored
x.md linguist-generated=false
"""
    f = GeneratedFilter(parse_gitattributes(text))
    assert f("dist/a/b.js") and f("php/x.php") and not f("php/sub/x.php") and f("a/b/c.pb.ts")
    assert f("keep/a.py") and not f("keep/mine.py") and not f("x.md") and not f("src/a.py")
    nested = GeneratedFilter(parse_gitattributes("gen.py linguist-generated\nout/*.js linguist-generated\n", "pkg/a"))
    assert nested("pkg/a/gen.py") and nested("pkg/a/deep/gen.py") and not nested("gen.py")
    assert nested("pkg/a/out/x.js") and not nested("out/x.js")


def test_ccxt_rules():
    from ghx.loc import REPO_GENERATED_RULES, GeneratedFilter
    f = GeneratedFilter(REPO_GENERATED_RULES["ccxt/ccxt"])
    assert f("python/ccxt/binance.py") and f("js/src/binance.js") and f("dist/ccxt.browser.js") and f("go/v4/x.go")
    assert not f("python/ccxt/base/exchange.py") and not f("ts/src/binance.ts") and not f("build/transpile.ts")


def test_gross_ai_and_max_commit(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    lines = lambda n: "".join(f"l{i}\n" for i in range(n))  # noqa: E731
    (repo / ".gitattributes").write_text("gen/** linguist-generated\n")
    subprocess.run(["git", "-C", str(repo), "add", ".gitattributes"], check=True)
    _commit(repo, "2020-12-10T12:00:00Z", {"a.py": lines(10)})
    _commit(repo, "2021-01-05T12:00:00Z", {"b.py": lines(20), "tests/t_b.py": lines(6)},
            msg="feat: b\n\nbody line\n\nCo-Authored-By: Claude Opus <noreply@anthropic.com>")
    _commit(repo, "2021-01-06T12:00:00Z", {"gen/big.py": lines(500), "c.py": lines(3)})
    res = measure(repo, "2020-12", "2021-01")
    jan = res.months[1]
    assert jan.loc_code == 39 and jan.loc_test == 6 and jan.excluded == 500
    assert (jan.ai_commits, jan.ai.added_code, jan.ai.added_test) == (1, 26, 6)
    assert jan.ai_by_agent == {"claude": 26}
    assert jan.max_net == 26 and jan.max_test == 6 and len(jan.max_sha) == 40
    assert jan.gross.added_code == 29 and jan.fp_commits == 2
    assert res.generated_globs == ["gen/**"]


def test_gross_survives_control_bytes_in_message(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    _commit(repo, "2020-12-10T12:00:00Z", {"a.py": "x\n"})
    _commit(repo, "2021-01-05T12:00:00Z", {"b.py": "y\nz\n"}, msg="merge\n\n\x01 Conflicts:\n\x03 x.md\x02")
    jan = measure(repo, "2020-12", "2021-01").months[1]
    assert jan.fp_commits == 1 and jan.gross.added_code == 2


def test_appwrite_excludes():
    from pathlib import Path
    from ghx.loc import pathspecs
    ps = pathspecs(Path("/x/appwrite__appwrite"))
    assert ":(exclude,glob)**/routeTree.gen.ts" in ps and ":(exclude,glob)**/public/videos/**/*.ts" in ps
    assert not any("routeTree" in p for p in pathspecs(Path("/x/other__repo")))


def test_branch_monthly_net(tmp_path):
    from ghx.loc import branch_monthly_net
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    lines = lambda n: "".join(f"l{i}\n" for i in range(n))  # noqa: E731
    _commit(repo, "2021-01-05T12:00:00Z", {"a.py": lines(10)})
    g = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)  # noqa: E731
    g("checkout", "-q", "-b", "feat")
    _commit(repo, "2021-02-05T12:00:00Z", {"app/x.py": lines(30)})
    _commit(repo, "2021-03-05T12:00:00Z", {"app/y.py": lines(20), "app/tests/t.py": lines(5)},
            msg="y\n\nCo-Authored-By: Claude Opus <noreply@anthropic.com>")
    g("checkout", "-q", "main")
    env = {**os.environ, "GIT_AUTHOR_DATE": "2021-04-01T12:00:00Z", "GIT_COMMITTER_DATE": "2021-04-01T12:00:00Z"}
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "merge", "-q", "--no-ff",
                    "-m", "merge", "feat"], check=True, env=env)
    sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    p = branch_monthly_net(repo, sha, "app")
    assert list(p) == ["2021-02", "2021-03"]
    assert p["2021-02"] == {"net_code": 30, "net_test": 0, "added_code": 30, "ai_added_code": 0}
    assert p["2021-03"] == {"net_code": 25, "net_test": 5, "added_code": 25, "ai_added_code": 25}
