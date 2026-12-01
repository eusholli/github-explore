from datetime import date

import duckdb

from ghx.organic import load
from ghx.store import SCHEMA


def test_level_shift_removed_from_organic_series():
    con = duckdb.connect(":memory:")
    con.execute(SCHEMA)
    rows = [
        # month, loc_code, loc_test, net, net_test, gross_added, gross_deleted, max_net, max_test
        (date(2020, 12, 1), 1_000_000, 200_000, 0, 0, 0, 0, 0, 0),
        (date(2021, 1, 1), 1_010_000, 202_000, 10_000, 2_000, 12_000, 2_000, 3_000, 0),
        (date(2021, 2, 1), 1_920_000, 302_000, 910_000, 100_000, 905_000, 5_000, 900_000, 100_000),  # import
        (date(2021, 3, 1), 1_930_000, 304_000, 10_000, 2_000, 12_000, 2_000, 4_000, 0),
    ]
    for m, loc, lt, net, nt, ga, gd, mx, mt in rows:
        con.execute("""INSERT INTO repo_loc_month (repo, month, loc_code, loc_test, added_code, deleted_code,
                       added_test, deleted_test, gross_added_code, gross_deleted_code, max_commit_net,
                       max_commit_test, max_commit_sha, top_dirs)
                       VALUES ('o/r', ?, ?, ?, ?, 0, ?, 0, ?, ?, ?, ?, 'abc', '[["engine/", 900000, 900000]]')""",
                    [m, loc, lt, net, nt, ga, gd, mx, mt])
    s = load(con)["o/r"]
    assert [e["month"] for e in s.shifts] == ["2021-02"]
    assert s.org_net_src == [0, 8_000, 10_000, 8_000]       # 810K src net minus the 800K src import
    assert s.org_net_test == [0, 2_000, 0, 2_000]
    assert s.org_loc_src[-1] == 800_000 + 26_000


def test_commit_undone_same_month_is_not_a_shift():
    con = duckdb.connect(":memory:")
    con.execute(SCHEMA)
    for m, loc, net, mx in [(date(2020, 12, 1), 1_000_000, 0, 0), (date(2021, 1, 1), 1_030_000, 30_000, -750_000)]:
        con.execute("""INSERT INTO repo_loc_month (repo, month, loc_code, loc_test, added_code, deleted_code,
                       added_test, deleted_test, gross_added_code, gross_deleted_code, max_commit_net,
                       max_commit_test, max_commit_sha, top_dirs) VALUES ('o/r', ?, ?, 0, ?, 0, 0, 0, 800000, 770000, ?, 0, 'x', '[]')""",
                    [m, loc, net, mx])
    s = load(con)["o/r"]
    assert s.shifts == [] and s.org_net_src == [0, 30_000]


def _series_with_shift(con):
    con.execute(SCHEMA)
    rows = [  # month, loc_code, net, gross_added, max_net
        (date(2020, 12, 1), 1_000_000, 0, 0, 0),
        (date(2021, 1, 1), 1_010_000, 10_000, 10_000, 3_000),
        (date(2021, 2, 1), 1_020_000, 10_000, 10_000, 3_000),
        (date(2021, 3, 1), 1_630_000, 610_000, 610_000, 600_000),  # squash / merge of branch work
    ]
    for m, loc, net, ga, mx in rows:
        con.execute("""INSERT INTO repo_loc_month (repo, month, loc_code, loc_test, added_code, deleted_code,
                       added_test, deleted_test, gross_added_code, gross_deleted_code, max_commit_net,
                       max_commit_test, max_commit_sha, top_dirs)
                       VALUES ('o/r', ?, ?, 0, ?, 0, 0, 0, ?, 0, ?, 0, 'beef1234', '[]')""", [m, loc, net, ga, mx])


def test_spread_override_conserves_and_retimes():
    con = duckdb.connect(":memory:")
    _series_with_shift(con)
    ov = {"beef": {"repo": "o/r", "action": "spread", "from": "2021-01", "to": "2021-03", "why": "x"}}
    s = load(con, overrides=ov, profiles={})["o/r"]
    assert s.org_net_src == [0, 210_000, 210_000, 210_000]
    assert s.org_loc_src[-1] == 1_630_000 and s.shifts[0]["override"]["action"] == "spread"
    assert load(con, overrides={}, profiles={})["o/r"].org_loc_src[-1] == 1_030_000   # default: removed


def test_redate_override_uses_profile():
    con = duckdb.connect(":memory:")
    _series_with_shift(con)
    ov = {"beef": {"repo": "o/r", "action": "redate", "why": "x"}}
    prof = {"o/r": {"months": {"2021-01": {"net_code": 100, "net_test": 0, "added_code": 100, "ai_added_code": 50},
                               "2021-02": {"net_code": 300, "net_test": 0, "added_code": 300, "ai_added_code": 0}}}}
    s = load(con, overrides=ov, profiles=prof)["o/r"]
    assert s.org_net_src == [0, 160_000, 460_000, 10_000]          # 600K split 1:3 by when it was written
    assert s.org_loc_src[-1] == 1_630_000
    assert s.ai_added_code[1] == 50 and s.gross_added_code[1] == 10_100
    # no profile: the shift stays where it landed rather than disappearing
    assert load(con, overrides=ov, profiles={})["o/r"].org_loc_src[-1] == 1_630_000
