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
