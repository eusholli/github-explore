"""The published site must be readable by agents that don't run JavaScript."""

import csv
import json
import re

import pytest

from ghx.agent import ADOPTION_SUMMARY_DOCS, FIELD_DOCS, REPO_COLUMN_DOCS, _num, _put_block, repo_rows
from ghx.prerender import TARGETS, _clean, _span
from ghx.site import FIELDS, REPO_NOTES, SITE_DIR, is_reset

INDEX = SITE_DIR / "index.html"
needs_site = pytest.mark.skipif(not (SITE_DIR / "data" / "data.json").exists(), reason="site not built")


def test_field_docs_cover_every_field():
    assert list(FIELD_DOCS) == FIELDS


def test_num_parses_table_formats():
    assert _num("×2.71") == 2.71
    assert _num("+18.7%") == 18.7
    assert _num("−38.0 pts") == -38.0
    assert _num("862k") == 862_000
    assert _num("–") is None and _num("") is None


def test_span_balances_nested_tags():
    doc = '<div id="a"><div>x</div><div>y</div></div><div>z</div>'
    s, e = _span(doc, "a")
    assert doc[s:e] == "<div>x</div><div>y</div>"


def test_clean_drops_interactive_bits():
    frag = '<tr data-r="x" style="c"><td><button>☆</button></td><td>a<svg><path/></svg></td></tr>'
    assert _clean(frag) == "<tr><td></td><td>a</td></tr>"


def test_put_block_is_idempotent():
    doc = "a<!-- agent:x --><!-- /agent:x -->b"
    once = _put_block(doc, "x", "1")
    assert _put_block(once, "x", "1") == once == "a<!-- agent:x -->1<!-- /agent:x -->b"


@needs_site
def test_index_has_prerendered_text():
    doc = INDEX.read_text()
    for ids in TARGETS.values():
        for i in ids:
            sp = _span(doc, i)
            assert sp, i
            assert re.sub(r"<[^>]+>", "", doc[sp[0]:sp[1]]).strip(), f"#{i} is empty without JS"
    assert '"@type": "Dataset"' in doc and 'href="llms.txt"' in doc


@needs_site
def test_llms_links_resolve():
    text = (SITE_DIR / "llms.txt").read_text()
    links = re.findall(r"\]\(([^)]+)\)", text)
    assert links
    for link in links:
        assert (SITE_DIR / link).exists(), link


@needs_site
def test_repos_csv_matches_dictionary():
    rows = list(csv.DictReader(open(SITE_DIR / "data" / "repos.csv")))
    D = json.loads((SITE_DIR / "data" / "data.json").read_text())
    assert len(rows) == len(D["repos"])
    assert list(rows[0]) == list(REPO_COLUMN_DOCS)
    assert list(rows[0]) == list(repo_rows(D, INDEX.read_text())[0])
    readme = (SITE_DIR / "data" / "README.md").read_text()
    for name in [*FIELDS, *ADOPTION_SUMMARY_DOCS, *REPO_COLUMN_DOCS]:
        assert f"`{name}`" in readme, name


def test_is_reset_flags_wiped_codebases_only():
    assert is_reset([None, 200_000, 218_000, 180_000, 186])          # mindshub-style wipe
    assert not is_reset([100_000, 722_000, 166_000])                # big shrink, still a real codebase (23% of peak)
    assert not is_reset([1_846, 400_000, 861_532])                  # growth
    assert not is_reset([None, None])


@needs_site
def test_reset_repos_are_annotated_and_blank_in_csv():
    D = json.loads((SITE_DIR / "data" / "data.json").read_text())
    rows = {r["repo"]: r for r in csv.DictReader(open(SITE_DIR / "data" / "repos.csv"))}
    for m in D["repos"]:
        if m["reset"]:
            assert m["note"]
            r = rows[m["repo"]]
            assert r["note"] and r["churn_share_of_size_12mo_pct"] == "" and r["loc_x_end_vs_start"] == ""
    for repo in REPO_NOTES:
        assert rows[repo]["note"] == REPO_NOTES[repo]


QUADRANT_BULLETS = {"Disclosed adopters": "Disclosed adopter", "Hidden adopters": "Hidden adopter?",
                    "Marker-only": "Marker-only", "Holdouts": "Holdout"}


@needs_site
def test_summary_quadrants_match_repos_csv():
    """Counts and named examples in the summary's quadrant bullets must agree with repos.csv."""
    from ghx.site import SUMMARY_MD
    md = SUMMARY_MD.read_text()
    rows = list(csv.DictReader(open(SITE_DIR / "data" / "repos.csv")))
    by_name = {}
    for r in rows:
        by_name.setdefault(r["repo"].split("/")[1].lower(), set()).add(r["ai_quadrant"])
        by_name.setdefault(r["org"].lower(), set()).add(r["ai_quadrant"])
    for label, quad in QUADRANT_BULLETS.items():
        m = re.search(r"^- \*\*%s \((\d+)\):\*\*(.*)$" % re.escape(label), md, re.M)
        assert m, label
        assert int(m.group(1)) == sum(r["ai_quadrant"] == quad for r in rows), label
        ex = re.search(r"Examples are (.+?)\.\s*$", m.group(2))
        for name in re.split(r",\s*|\s+and\s+", ex.group(1)) if ex else []:
            key = {"llvm": "llvm-project"}.get(name.lower(), name.lower())
            assert quad in by_name.get(key, set()), f"{name} is not a {quad} in repos.csv"


@needs_site
def test_stage_table_reproduces_from_csv():
    from ghx.agent import stage_table
    D = json.loads((SITE_DIR / "data" / "data.json").read_text())
    rows = repo_rows(D, INDEX.read_text())
    t = stage_table(rows, D)
    assert t["columns"][0] == "Embedded" and t["columns"][-1] == "All"
    assert sum(t["sizes"][:-1]) == t["sizes"][-1] == len(rows)
    for r in t["rows"]:
        assert all(n <= size for (_, n), size in zip(r["cells"], t["sizes"])), r["label"]
    assert 0 < t["share"]["share"] <= 1
    doc = INDEX.read_text()
    assert 'id="stage-tbl"' in doc
    assert "Median repo by adoption stage" in (SITE_DIR / "data" / "README.md").read_text()
