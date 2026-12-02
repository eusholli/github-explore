"""Make the published site readable by AI agents that don't run JavaScript.

Everything here is derived from files that are already in site/ (data.json, the pre-rendered
index.html, the executive summary), so it can be rebuilt without the database:
`ghx site --agent-only`. A full `ghx site` runs it at the end.

Outputs (all under site/, the only directory GitHub Pages publishes):
  index.html      JS-filled text pre-rendered (ghx.prerender), JSON-LD, alternate links, intro note
  llms.txt        entry point for agents: the story, headline numbers, links, caveats
  summary.md      the executive summary as markdown
  data/repos.csv  one row per repo, plain columns (also repos.json)
  data/README.md  data dictionary for every file and field; data/schema.json the same, machine-readable
  robots.txt, sitemap.xml
"""

from __future__ import annotations

import csv
import html
import json
import os
import re
import statistics
from html.parser import HTMLParser
from pathlib import Path

SITE_URL = os.environ.get("GHX_SITE_URL", "https://eusholli.github.io/github-explore/")
TITLE = "Codebase growth explorer: large GitHub codebases in the age of coding agents"

# Meaning of every per repo-month field in data.json (ghx.site.FIELDS); tests check they stay in sync.
FIELD_DOCS = {
    "loc_code": ("lines", "Lines of source code at month end on the default branch (code file extensions only; vendored, generated, lock and minified files excluded). Exact, measured from git."),
    "loc_all": ("lines", "Lines of all text files at month end (code plus docs, JSON, YAML, test data), same exclusions. Exact."),
    "churn_code": ("lines", "Code lines added + deleted by all first-parent commits on the default branch in the month. Exact."),
    "churn_all": ("lines", "All-text lines added + deleted by first-parent commits in the month. Exact."),
    "net_code": ("lines", "Net code-line change, month-end snapshot vs previous month-end snapshot. Exact."),
    "fp_commits": ("count", "First-parent commits on the default branch in the month. Exact."),
    "prs_merged": ("count", "PRs merged in the month (GitHub search). Exact."),
    "prs_opened": ("count", "PRs opened in the month (GitHub search). Exact."),
    "prs_nonauto": ("count", "Merged PRs excluding automation (Dependabot, Renovate, other bots). Estimated: prs_merged x (1 - automation share in the sample)."),
    "commits": ("count", "Commits in the month from the commit sample's search count."),
    "pr_med": ("lines", "Median size (additions + deletions) of non-automation merged PRs in the sample. Sampled: up to 50 PRs per repo-month."),
    "pr_p25": ("lines", "25th percentile PR size, same sample."),
    "pr_p75": ("lines", "75th percentile PR size, same sample."),
    "pr_mean": ("lines", "Mean PR size, same sample (right-skewed; prefer pr_med)."),
    "pr_n": ("count", "Number of PRs in the size sample (max 50)."),
    "automation": ("share 0-1", "Share of sampled merged PRs authored by automation."),
    "ai_share": ("share 0-1", "Share of sampled PRs or commits (whichever is higher) carrying a visible coding-agent marker. A lower bound on AI use: it measures disclosure."),
    "org_src": ("lines", "Organic non-test code lines: loc_code split by path into source vs tests, with one-off bulk imports (single commits of >=100k lines and >=5% of the codebase) removed, or re-timed where reviewed by hand."),
    "org_test": ("lines", "Organic test code lines (tests/, *_test.go, *.spec.ts ...), same treatment as org_src."),
}

ADOPTION_SUMMARY_DOCS = {
    "stage": "Adoption stage index into params.stages: 0 None yet, 1 Experimenting, 2 Adopting, 3 Embedded.",
    "onset": "YYYY-MM of sustained onset: first month of the first 3-month window with >=3 marked items and >=1% of the sample. null = no sustained visible use.",
    "tenure": "Months from onset to the last month of data.",
    "intensity": "Marker share over the recent window (params.recent), PRs or commits, whichever is higher.",
    "lo": "Lower bound of the 90% Wilson interval for intensity (used for stage cutoffs).",
    "hi": "Upper bound of the 90% Wilson interval for intensity.",
    "source": "Which sample intensity came from: 'PRs' or 'commits'.",
    "pr_share": "Marker share of sampled PRs, recent window.",
    "commit_share": "Marker share of sampled commits, recent window.",
    "n": "Sample size behind intensity.",
    "breadth": "Distinct authors with marked work.",
    "size_shift": "Median PR size in the recent window / median PR size in the same months two years earlier (params.base).",
    "size_recent": "Median PR size (lines), recent window.",
    "size_base": "Median PR size (lines), base window.",
    "quadrant": "'Disclosed adopter' (intensity>=5% and size_shift>=1.5), 'Marker-only' (high markers only), 'Hidden adopter?' (PR size shifted, few markers), 'Holdout' (neither).",
    "top_agent": "Agent with the most markers in the recent window (claude, codex, copilot, cursor, gemini, other).",
    "agents": "Marked items per agent in the recent window.",
    "score": "Continuous progression score: stage + within-stage rank by (lo, breadth, tenure). Used to sort.",
}

# columns of the explorer's growth table (#tbl), header text -> csv column
GROWTH_COLS = {
    "LOC ×": "loc_x_end_vs_start", "LOC %/yr": "loc_pct_per_yr",
    "Churn / size, 12 mo": "churn_share_of_size_12mo_pct", "Merged PRs ×": "merged_prs_x",
    "PR size ×": "pr_size_x", "PR lines ×": "pr_lines_x", "Git churn ×": "git_churn_x",
    "Growth before /yr": "growth_before_onset_pct_yr", "Growth after /yr": "growth_after_onset_pct_yr",
    "Change": "growth_change_pts",
}
PRX = ("Average month in the last 12 months / average month in 2021, raw monthly values; blank if the repo had "
       "fewer than 12 merged PRs in either window. Measures: ")
REPO_COLUMN_DOCS = {
    "repo": "owner/name on GitHub", "org": "Organisation name", "language": "Primary language (GitHub)",
    "stars": "GitHub stars when selected", "created": "Repo creation date", "description": "GitHub description",
    "note": "Why this repo's name or numbers need explaining: a GitHub rename (the old name redirects) or a codebase reset. Blank for most repos",
    "first_month": "First month of data (Dec 2020 = LOC baseline)", "last_month": "Last full month of data",
    "loc_code_first": "Code lines at first_month", "loc_code_last": "Code lines at last_month",
    "loc_all_last": "All-text lines at last_month",
    "org_src_last": "Organic source lines at last_month", "org_test_last": "Organic test lines at last_month",
    "org_src_per_mo_2021_24": "Mean monthly change in organic source lines, Jan 2021 - Dec 2024 (the pre-AI baseline)",
    "org_src_per_mo_latest_year": "Mean monthly change in organic source lines, January to last_month of the latest year",
    "org_test_per_mo_2021_24": "Mean monthly change in organic test lines, Jan 2021 - Dec 2024",
    "org_test_per_mo_latest_year": "Mean monthly change in organic test lines, latest year to date",
    "prs_merged_per_mo_2024": "Mean merged PRs per month in 2024",
    "prs_merged_per_mo_latest_year": "Mean merged PRs per month, latest year to date",
    "pr_mean_lines_2024": "Average lines (added + deleted) per non-automation merged PR, mean of monthly sample means, 2024",
    "pr_mean_lines_latest_year": "Same, latest year to date",
    "pr_median_lines_2024": "Mean of monthly median non-automation PR size, 2024 (medians are much smaller than means: PR sizes are right-skewed)",
    "pr_median_lines_latest_year": "Same, latest year to date",
    "step_change_months": "Months flagged as one-off step changes (see data/README.md, events)",
    "ai_stage": "Adoption stage name", "ai_onset": "Sustained AI onset month (blank = none visible)",
    "ai_tenure_months": "Months since onset", "ai_marker_share": "Recent marker share (lower bound on AI use)",
    "ai_marker_share_lo90": "90% Wilson lower bound", "ai_marker_share_hi90": "90% Wilson upper bound",
    "ai_marker_source": "PRs or commits", "ai_authors": "Distinct authors with marked work",
    "ai_top_agent": "Most-marked agent, recent window (blank = no markers in the recent window)", "ai_quadrant": "Disclosed-use vs PR-size quadrant",
    "pr_size_shift": "Median PR size in the recent window (last 6 months) / the same 6 months two years earlier. Note: a different window from pr_*_lines_* (calendar years) and from pr_size_x (last 12 months vs 2021)",
    **{v: "From the explorer's growth table (default view: full range, code lines, step changes kept). "
          + {"loc_x_end_vs_start": "Ratio, LOC at the last month / LOC at the first month of the range (Dec 2020).",
             "loc_pct_per_yr": "Compound annual LOC growth, %.",
             "churn_share_of_size_12mo_pct": "Trailing-12-month git churn as % of codebase size. Blank for a codebase reset (see note), where the tiny size makes the ratio meaningless.",
             "merged_prs_x": PRX + "merged PRs (non-automation).", "pr_size_x": PRX + "median PR size.",
             "pr_lines_x": PRX + "merged PRs x median PR size.",
             "git_churn_x": "Average month of exact git churn in the last 12 months / in 2021.",
             "growth_before_onset_pct_yr": "Annualised code growth in the window (up to 12 months) before AI onset, %. Blank if onset < 6 months ago or none.",
             "growth_after_onset_pct_yr": "Annualised code growth from onset to the end, %.",
             "growth_change_pts": "After minus before, percentage points.",
             }[v]
       for v in GROWTH_COLS.values()},
}


# ---------- helpers ----------
class _Rows(HTMLParser):
    """Collect table rows as lists of cell text."""

    def __init__(self):
        super().__init__()
        self.rows, self._row, self._cell = [], None, None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self.rows.append(self._row)
            self._row = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


def _inner(doc: str, el_id: str) -> str:
    from .prerender import _span
    sp = _span(doc, el_id)
    return doc[sp[0]:sp[1]] if sp else ""


def _text(frag: str) -> str:
    return html.unescape(" ".join(re.sub(r"<[^>]+>", " ", frag).split()))


def _num(s: str):
    """'×2.71' -> 2.71, '+18.7%' -> 18.7, '−38.0 pts' -> -38.0, '862k' -> 862000, '–' -> None."""
    s = s.replace("−", "-").replace("×", "").replace("%", "").replace("pts", "").replace(",", "").strip()
    m = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)\s*([kMB]?)", s)
    if not m:
        return None
    v = float(m.group(1)) * {"": 1, "k": 1e3, "M": 1e6, "B": 1e9}[m.group(2)]
    return int(v) if m.group(2) else v


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 1) if xs else None


def _monthly_change(vals, idxs):
    pairs = [(vals[i - 1], vals[i]) for i in idxs if i > 0 and vals[i] is not None and vals[i - 1] is not None]
    return round(sum(b - a for a, b in pairs) / len(pairs)) if pairs else None


def _put_block(doc: str, name: str, content: str) -> str:
    """Replace <!-- agent:name -->...<!-- /agent:name --> with content (idempotent)."""
    return re.sub(r"<!-- agent:%s -->.*?<!-- /agent:%s -->" % (name, name),
                  lambda _: f"<!-- agent:{name} -->{content}<!-- /agent:{name} -->", doc, flags=re.S)


# ---------- builders ----------
def repo_rows(D: dict, index_html: str) -> list[dict]:
    months, F = D["months"], D["fields"]
    fi = {f: i for i, f in enumerate(F)}
    last = len(months) - 1
    y2124 = [i for i, m in enumerate(months) if "2021" <= m[:4] <= "2024"]
    y2024 = [i for i, m in enumerate(months) if m[:4] == "2024"]
    ylast = [i for i, m in enumerate(months) if m[:4] == months[last][:4]]
    ad, stages = D["adoption"]["summary"], D["adoption"]["params"]["stages"]

    growth = {}
    t = _Rows()
    t.feed(_inner(index_html, "tbl"))
    if t.rows:
        head = [re.sub(r"\s*\(.*\)$", "", h.replace("▼", "").replace("▲", "")).strip() for h in t.rows[0]]
        for r in t.rows[1:]:
            cells = dict(zip(head, r))
            growth[cells.get("Repo", "")] = {col: _num(cells.get(h, "")) for h, col in GROWTH_COLS.items()}

    out = []
    for m in D["repos"]:
        s = {f: D["series"][m["repo"]][fi[f]] for f in F}
        a = ad.get(m["repo"], {})
        row = {
            "repo": m["repo"], "org": m["org"], "language": m["language"], "stars": m["stars"],
            "created": m["created"], "description": m["description"], "note": m.get("note"),
            "first_month": months[0], "last_month": months[last],
            "loc_code_first": s["loc_code"][0], "loc_code_last": s["loc_code"][last], "loc_all_last": s["loc_all"][last],
            "org_src_last": s["org_src"][last], "org_test_last": s["org_test"][last],
            "org_src_per_mo_2021_24": _monthly_change(s["org_src"], y2124),
            "org_src_per_mo_latest_year": _monthly_change(s["org_src"], ylast),
            "org_test_per_mo_2021_24": _monthly_change(s["org_test"], y2124),
            "org_test_per_mo_latest_year": _monthly_change(s["org_test"], ylast),
            "prs_merged_per_mo_2024": _mean(s["prs_merged"][i] for i in y2024),
            "prs_merged_per_mo_latest_year": _mean(s["prs_merged"][i] for i in ylast),
            "pr_mean_lines_2024": _mean(s["pr_mean"][i] for i in y2024),
            "pr_mean_lines_latest_year": _mean(s["pr_mean"][i] for i in ylast),
            "pr_median_lines_2024": _mean(s["pr_med"][i] for i in y2024),
            "pr_median_lines_latest_year": _mean(s["pr_med"][i] for i in ylast),
            "step_change_months": ";".join(months[e[0]] for e in D["events"].get(m["repo"], [])),
            "ai_stage": stages[a["stage"]] if a else None, "ai_onset": a.get("onset"),
            "ai_tenure_months": a.get("tenure"), "ai_marker_share": a.get("intensity"),
            "ai_marker_share_lo90": a.get("lo"), "ai_marker_share_hi90": a.get("hi"),
            "ai_marker_source": a.get("source"), "ai_authors": a.get("breadth"),
            "ai_top_agent": a.get("top_agent"), "ai_quadrant": a.get("quadrant"),
            "pr_size_shift": a.get("size_shift"),
            **growth.get(m["repo"], {c: None for c in GROWTH_COLS.values()}),
        }
        out.append(row)
    return out


STAGE_TABLE_ID = "stage-tbl"


def _ratio(a, b):
    return a / b if a is not None and b is not None and a > 0 and b > 0 else None


def stage_table(rows: list[dict], D: dict) -> dict:
    """Median of each per-repo measure by adoption stage, computed only from repos.csv columns.

    Every measure is listed, including the ones where the middle stages swap order, and each
    cell carries its n (repos with a value), so the table can be reproduced from the CSV.
    """
    ly = f"{D['months'][-1][:4]}"
    lyw = f"Jan–{_month_name(D['months'][-1])} {ly}"
    stages = list(reversed(D["adoption"]["params"]["stages"]))  # Embedded first
    g = lambda r, k: r.get(k)  # noqa: E731
    measures = [
        ("Code growth after onset minus before, pts", "pts", lambda r: g(r, "growth_change_pts"),
         "`growth_change_pts`"),
        ("Code growth before onset, % a year", "pct", lambda r: g(r, "growth_before_onset_pct_yr"),
         "`growth_before_onset_pct_yr`"),
        ("Code growth after onset, % a year", "pct", lambda r: g(r, "growth_after_onset_pct_yr"),
         "`growth_after_onset_pct_yr`"),
        (f"Organic source lines added a month, {lyw} vs 2021–24", "x",
         lambda r: _ratio(g(r, "org_src_per_mo_latest_year"), g(r, "org_src_per_mo_2021_24")),
         "`org_src_per_mo_latest_year` / `org_src_per_mo_2021_24`, both > 0"),
        (f"Organic test lines added a month, {lyw} vs 2021–24", "x",
         lambda r: _ratio(g(r, "org_test_per_mo_latest_year"), g(r, "org_test_per_mo_2021_24")),
         "`org_test_per_mo_latest_year` / `org_test_per_mo_2021_24`, both > 0"),
        (f"Merged PRs a month, {lyw} vs 2024", "x",
         lambda r: _ratio(g(r, "prs_merged_per_mo_latest_year"), g(r, "prs_merged_per_mo_2024")),
         "`prs_merged_per_mo_latest_year` / `prs_merged_per_mo_2024`"),
        (f"Median PR size, {lyw} vs 2024", "x",
         lambda r: _ratio(g(r, "pr_median_lines_latest_year"), g(r, "pr_median_lines_2024")),
         "`pr_median_lines_latest_year` / `pr_median_lines_2024`"),
        (f"PR line volume (merged PRs × average PR size), {lyw} vs 2024", "x",
         lambda r: (lambda p, s: p * s if p and s else None)(
             _ratio(g(r, "prs_merged_per_mo_latest_year"), g(r, "prs_merged_per_mo_2024")),
             _ratio(g(r, "pr_mean_lines_latest_year"), g(r, "pr_mean_lines_2024"))),
         "merged-PR ratio × `pr_mean_lines_latest_year` / `pr_mean_lines_2024`"),
        ("Merged PRs, last 12 months vs 2021", "x", lambda r: g(r, "merged_prs_x"), "`merged_prs_x`"),
        ("Median PR size, last 12 months vs 2021", "x", lambda r: g(r, "pr_size_x"), "`pr_size_x`"),
        ("PR lines (merged PRs × median size), last 12 months vs 2021", "x", lambda r: g(r, "pr_lines_x"),
         "`pr_lines_x`"),
        ("Git churn (lines added + deleted), last 12 months vs 2021", "x", lambda r: g(r, "git_churn_x"),
         "`git_churn_x`"),
        ("Lines changed in the last 12 months, % of codebase size", "pct",
         lambda r: g(r, "churn_share_of_size_12mo_pct"), "`churn_share_of_size_12mo_pct`"),
        (f"Codebase size, {_month_name(D['months'][-1])} {ly} vs {_month_name(D['months'][0])} {D['months'][0][:4]}",
         "x", lambda r: g(r, "loc_x_end_vs_start"), "`loc_x_end_vs_start`"),
    ]
    groups = [(s, [r for r in rows if r["ai_stage"] == s]) for s in stages] + [("All", rows)]
    out = []
    for label, unit, fn, src in measures:
        cells = []
        for _, rs in groups:
            v = [x for x in (fn(r) for r in rs) if x is not None]
            cells.append((statistics.median(v), len(v)) if v else (None, 0))
        out.append({"label": label, "unit": unit, "source": src, "cells": cells})

    # share of the set's organic source growth produced by Embedded repos, with and without the largest contributor
    src = [(r["repo"], r["ai_stage"], r["org_src_per_mo_latest_year"] or 0) for r in rows]
    tot = sum(v for _, _, v in src)
    top = max(src, key=lambda x: x[2])
    emb = sum(v for _, s, v in src if s == stages[0])
    share = {"stage": stages[0], "year": lyw, "share": emb / tot if tot > 0 else None, "top": top[0],
             "share_wo_top": ((emb - (top[2] if top[1] == stages[0] else 0)) / (tot - top[2])) if tot - top[2] > 0 else None,
             "n": len([1 for _, s, _ in src if s == stages[0]]), "of": len(src)}
    return {"columns": [s for s, _ in groups], "sizes": [len(rs) for _, rs in groups], "rows": out, "share": share}


def _month_name(ym_: str) -> str:
    return ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][int(ym_[5:7]) - 1]


def _fmt(v, unit) -> str:
    if v is None:
        return "–"
    if unit == "x":
        return f"×{v:.2f}"
    if unit == "pts":
        return f"{v:+.1f} pts".replace("-", "−")
    return f"{v:.1f}%"


STAGE_NOTE = ("This table is fixed to the default view (all repos, full range, code lines, step changes kept) and does "
              "not follow the controls above. Each cell is the median across the repos in that stage, with n (repos that have a value) in brackets. "
              "Ratios compare each repo with its own past before taking the median, so one large repo cannot dominate. "
              "The first block uses calendar windows, the same as the executive summary; the second uses the explorer's "
              "growth-table windows (last 12 months vs 2021), the same as the `*_x` columns in repos.csv. The two windows "
              "give different ratios by design. Adjacent stages, Adopting and Experimenting most often, are close on "
              "several measures and swap order depending on the window, so read the stages as a gradient from Embedded to None yet, not as a "
              "strict ranking. Before/after onset growth is blank for repos with no onset or an onset under 6 months ago; "
              "for repos with no visible AI, section 5 measures the same change around the median adopter onset. "
              "Lines changed as a share of size uses all code lines, so it can differ slightly from section 4's map. "
              "Stages measure disclosed agent use; \"None yet\" means none visible.")


def _share_sentence(t: dict) -> str:
    s = t["share"]
    if s["share"] is None:
        return ""
    wo = f" ({s['share_wo_top']:.0%} without {s['top']}, the largest contributor)" if s["share_wo_top"] is not None else ""
    return (f"The {s['n']} {s['stage']} repos ({s['n'] / s['of']:.0%} of the set) produced {s['share']:.0%} of its "
            f"organic source growth in {s['year']}{wo}: the sum of `org_src_per_mo_latest_year`.")


def stage_table_md(t: dict) -> str:
    head = "| Median repo | " + " | ".join(f"{c} ({n})" for c, n in zip(t["columns"], t["sizes"])) + " | From repos.csv |"
    sep = "|---" * (len(t["columns"]) + 2) + "|"
    body = [f"| {r['label']} | " + " | ".join(f"{_fmt(v, r['unit'])} ({n})" if v is not None else "–"
                                              for v, n in r["cells"]) + f" | {r['source']} |" for r in t["rows"]]
    return "\n".join([head, sep, *body]) + "\n\n" + _share_sentence(t) + "\n\n" + STAGE_NOTE


def stage_table_html(t: dict) -> str:
    md_code = lambda s: re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(s, quote=False))  # noqa: E731
    head = "<tr><th>Median repo</th>" + "".join(f"<th>{html.escape(c)} <span class=\"flabel\">({n})</span></th>"
                                                for c, n in zip(t["columns"], t["sizes"])) + "</tr>"
    body = "".join("<tr><td>" + html.escape(r["label"]) + "</td>" + "".join(
        f"<td>{html.escape(_fmt(v, r['unit']))} <span class=\"flabel\">({n})</span></td>" if v is not None else "<td>–</td>"
        for v, n in r["cells"]) + "</tr>" for r in t["rows"])
    return (f'\n<div class="tablewrap short stage"><table id="{STAGE_TABLE_ID}"><thead>{head}</thead><tbody>{body}</tbody></table></div>\n'
            f'<p class="take">{md_code(_share_sentence(t))}</p>\n<p class="note">{md_code(STAGE_NOTE)}</p>\n')


def _stage_section(t: dict | None, title: str = "Median repo by adoption stage") -> str:
    if not t:
        return ""
    return (f"## {title}\n\nMedians of the repos.csv columns by `ai_stage` "
            f"(the explorer's growth view, section 5, shows the same table).\n\n{stage_table_md(t)}\n\n")


def tiles(index_html: str, el_id: str) -> list[str]:
    out = []
    for k, v, d in re.findall(r'<div class="k">(.*?)</div>\s*<div class="v">(.*?)</div>\s*(?:<div class="d">(.*?)</div>)?',
                              _inner(index_html, el_id), re.S):
        out.append(f"{_text(k)}: **{_text(v)}**" + (f" ({_text(d)})" if _text(d) else ""))
    return out


def summary_parts(md: str) -> tuple[str, str]:
    """(title, the short version as plain paragraphs) from the executive summary markdown."""
    title = re.search(r"^# (.+)$", md, re.M)
    short = re.search(r"^## The short version\n(.*?)(?=^## )", md, re.S | re.M)
    return (title.group(1) if title else "Executive summary"), (short.group(1).strip() if short else "")


def _concrete(doc: str, D: dict) -> str:
    """Name the actual window for 'latest year' columns."""
    ly = f"{D['months'][-1][:4]}-01 to {D['months'][-1]}"
    return doc.replace("latest year to date", ly).replace("January to last_month of the latest year", ly)


def data_readme(D: dict, stages: dict | None = None) -> str:
    p = D["adoption"]["params"]
    fields = "\n".join(f"| {i} | `{f}` | {FIELD_DOCS[f][0]} | {FIELD_DOCS[f][1]} |" for i, f in enumerate(D["fields"]))
    summ = "\n".join(f"| `{k}` | {v} |" for k, v in ADOPTION_SUMMARY_DOCS.items())
    cols = "\n".join(f"| `{k}` | {_concrete(v, D)} |" for k, v in REPO_COLUMN_DOCS.items())
    ns = p.get("null_shift") or {}
    return f"""# Data dictionary

Data for the [Codebase growth explorer](../index.html) and its [executive summary](../summary.md).
{len(D['repos'])} large, popular, organisation-owned GitHub repos, monthly from {D['months'][0]} to {D['months'][-1]}.
Generated {D['generated'][:10]}.

**Start with [`repos.csv`](repos.csv)** (or [`repos.json`](repos.json)): one row per repo with plain, labelled columns.
Use [`data.json`](data.json) for full monthly series. Machine-readable version of this page: [`schema.json`](schema.json).

## repos.csv / repos.json

| Column | Meaning |
|---|---|
{cols}

{_stage_section(stages)}## data.json

Top-level keys:

| Key | Shape | Meaning |
|---|---|---|
| `generated` | ISO timestamp | When the file was built |
| `months` | `[str]`, {len(D['months'])} entries | `YYYY-MM`, index `m` used by every series. Index 0 ({D['months'][0]}) is a lines-of-code baseline only: churn, net change and commit fields are null there and the PR crawl starts at index 1 |
| `fields` | `[str]` | Names of the per repo-month series, index `i` (table below) |
| `repos` | `[{{repo, org, language, stars, description, created, ai_share, has_loc, reset, note}}]` | Repo metadata, sorted by stars. `reset` = codebase reset (last code-line count below 10% of the repo's peak); `note` explains renames and resets |
| `series` | `{{repo: [[value per month] per field]}}` | `series[repo][i][m]` = field `fields[i]` in month `months[m]`. `null` = not measured |
| `events` | `{{repo: [[m, net_lines, [[dir, lines_before, lines_after], ...]], ...]}}` | Step changes: months whose net code change was >=5% of the codebase, >=20k lines and >=4x the typical month around them (repo merges, vendored imports, code generation), with the directories behind them |
| `dirs` | `{{repo: [[dir, code_start, code_end, all_start, all_end], ...]}}` | Top 15 directories by code lines, at the first and last month |
| `adoption` | object | AI-adoption measures (below) |

### Per repo-month fields (`fields`)

| i | Field | Unit | Meaning |
|---|---|---|---|
{fields}

### `adoption`

- `adoption.series[repo]`: monthly arrays aligned with `months`. `pr_n` / `c_n` = sampled non-automation PRs / commits; `pr_ai` / `c_ai` = how many of them carry a coding-agent marker; `{"`, `".join(p['agents'])}` = marked items per agent.
- `adoption.aggregate`: sample-wide monthly arrays: `pr_share`, `commit_share` (marked share), per-agent counts, `n` (sample size), `adopters` (repos past onset by that month), `size_index` (median repo's median PR size indexed to its own 2021-24 average = 100), and `agent_first` (month each agent's cumulative markers first reached 3).
- `adoption.params`: the rules used.
  - `recent` = {p['recent']}: window for current marker share and PR size. `base` = {p['base']}: same months two years earlier.
  - `onset` = {p['onset']}: [window months, min marked items, min share] for sustained onset.
  - `stages` = {p['stages']}. Adopting needs a Wilson lower bound >= {p['adopting'][0]} and >= {p['adopting'][1]} marked authors; Embedded >= {p['embedded'][0]} and >= {p['embedded'][1]}.
  - `quad` = {p['quad']}: quadrant cutoffs [marker share, PR-size ratio].
  - `null_shift` = {ns}: spread of the same PR-size ratio measured before agents existed, i.e. how much PR size moves with no AI.
- `adoption.summary[repo]`:

| Key | Meaning |
|---|---|
{summ}

## How to read the numbers

- **Markers measure disclosure, not use.** A coding-agent marker is an agent bot author, an agent branch prefix (`claude/`, `codex/`...) or a tool footer / co-author trailer. Autocomplete, chat-assisted coding and agent output committed under a human's name leave no trace. Every AI share is a lower bound.
- PR size is sampled (up to 50 PRs per repo-month); LOC and churn are exact, from git.
- The sample is popular, surviving, org-owned repos: not GitHub at large.
- Single-month LOC jumps are usually imports or merges, not organic growth. Check `events`, or use `org_src` / `org_test`.
- Repo names are the current GitHub names. Renamed repos (e.g. `OpenBB-finance/OpenBB` -> `openbq-org/OpenBB`, `mindsdb/mindsdb` -> `mindsdb/mindshub`) carry a `note`.
- A **codebase reset** (`reset` = true; currently `mindsdb/mindshub`, wiped to about 45 files in June 2026) keeps its raw LOC, churn and PR data. Its size-based ratios (`loc_x_end_vs_start`, `loc_pct_per_yr`, `churn_share_of_size_12mo_pct`, before/after growth) are blank, and it is left out of the explorer's LOC and churn medians.
"""


def schema(D: dict) -> dict:
    return {
        "description": "Field definitions for data.json and repos.csv. See README.md for the narrative version.",
        "months": {"first": D["months"][0], "last": D["months"][-1], "baseline_index": 0},
        "series_layout": "series[repo][field_index][month_index]",
        "fields": [{"index": i, "name": f, "unit": FIELD_DOCS[f][0], "description": FIELD_DOCS[f][1]}
                   for i, f in enumerate(D["fields"])],
        "events_layout": "[month_index, net_code_lines, [[dir, lines_before, lines_after], ...]]",
        "dirs_layout": "[dir, code_start, code_end, all_start, all_end]",
        "adoption_summary": ADOPTION_SUMMARY_DOCS,
        "adoption_params": D["adoption"]["params"],
        "repos_csv_columns": {k: _concrete(v, D) for k, v in REPO_COLUMN_DOCS.items()},
    }


def llms_txt(D: dict, index_html: str, md: str, stages: dict | None = None) -> str:
    title, short = summary_parts(md)
    short = re.sub(r"\n(?=- )", "\n", short)
    a_t, g_t = tiles(index_html, "a-tiles"), tiles(index_html, "tiles")
    return f"""# {TITLE}

> Measured lines of code, change rate, PR volume and visible coding-agent use in {len(D['repos'])} of GitHub's largest, most-used organisation-owned codebases, monthly from {D['months'][1]} to {D['months'][-1]} (lines-of-code baseline {D['months'][0]}). Generated {D['generated'][:10]}.

## The short version

{short}

## Headline numbers: AI adoption (default view, all repos)

{chr(10).join('- ' + t for t in a_t)}

## Headline numbers: codebase growth (default view: all repos, full range, median repo, code lines)

{chr(10).join('- ' + t for t in g_t)}

The explorer's default view counts all code lines with one-off imports kept, over the full range. The executive summary uses organic lines (imports removed) and calendar windows, so the two can differ. For the story, quote the summary. To reproduce its typical-repo numbers, take the median across repos of the `*_2021_24` / `*_2024` and `*_latest_year` columns in data/repos.csv; sum `org_src_per_mo_*` for the all-repo totals.

{_stage_section(stages, "Codebase growth by adoption stage")}## Read first

- [Executive summary (markdown)](summary.md): the full story: the 2021-24 baseline, what changed after agents, how repos differ, risks. Also as [HTML](summary.html).
- [Per-repo table](data/repos.csv): one row per repo: size, growth, PR volume and size, AI stage, onset, marker share, quadrant. Also as [JSON](data/repos.json).
- [Data dictionary](data/README.md): every file, field, unit and rule. Machine-readable: [schema.json](data/schema.json).

## Explore

- [Interactive explorer](index.html): two views, AI adoption (default) and Codebase growth (`index.html#view=growth`). All takeaways, headline tiles, method notes and both repo tables are pre-rendered into the HTML for the default view, so they read without JavaScript. Charts need JavaScript.
- [Full monthly data](data/data.json): about 1.5 MB, every repo-month series. Read data/README.md first.

## Caveats

- Coding-agent markers measure disclosed use, not use. Every AI share is a lower bound and "None yet" means "none visible".
- The sample is popular, surviving, organisation-owned repos, not GitHub at large.
- PR size is sampled (up to 50 PRs per repo-month); lines of code and churn are measured exactly from git.
- One-off imports and repo merges show up as single-month jumps; the organic series (org_src, org_test) remove or re-time them.
- Data runs to {D['months'][-1]}, the last full month when it was built. "Latest year" in data/repos.csv means {D['months'][-1][:4]}-01 to {D['months'][-1]}.
- In index.html, the Codebase growth view comes first in the HTML and the AI adoption view second; each starts with a heading naming it. Its PR ratios (tiles, sections 6-8, table) all use one definition: each repo's average month in the last 12 months divided by its average month in 2021, then the median across repos with at least 12 merged PRs in each window. The charts' end points show single months and run higher, which the takeaways explain. The AI adoption view's PR-size tile compares the last 6 months with each repo's 2021-24 average, and the summary compares 2024 with 2026, so those ratios differ by design. The size × lines-changed map's medians depend on whether one-off imports (step changes) are removed: the adoption view removes them and the growth view keeps them by default, and each takeaway quotes both. "Marker share" appears three ways: the last 6 months of non-automation PRs or commits (adoption table, repos.csv: quote this one), the last 6 months with automation PRs left in the denominator (growth table, so a little lower), and a trailing 3 months (adoption curves).
- "Sustained onset" (first repo Mar 2025) is not the same as the first marker seen (Jan 2025).
"""


def jsonld(D: dict, base: str) -> str:
    return json.dumps({
        "@context": "https://schema.org", "@type": "Dataset",
        "name": TITLE,
        "description": (f"Monthly lines of code, git churn, PR counts and sizes, and visible coding-agent use for "
                        f"{len(D['repos'])} large organisation-owned GitHub repositories, {D['months'][0]} to {D['months'][-1]}."),
        "url": base, "dateModified": D["generated"],
        "temporalCoverage": f"{D['months'][0]}/{D['months'][-1]}",
        "keywords": ["AI coding agents", "lines of code", "GitHub", "pull requests", "software growth"],
        "variableMeasured": [{"@type": "PropertyValue", "name": f, "unitText": FIELD_DOCS[f][0],
                              "description": FIELD_DOCS[f][1]} for f in D["fields"]],
        "distribution": [
            {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": base + "data/repos.csv"},
            {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": base + "data/data.json"},
        ],
        "isAccessibleForFree": True,
    }, ensure_ascii=False, indent=1).replace("</", "<\\/")


HEAD_LINKS = ('<link rel="alternate" type="text/markdown" href="summary.md" title="Executive summary (markdown)">\n'
              '<link rel="alternate" type="text/plain" href="llms.txt" title="Guide for AI agents">\n'
              '<link rel="describedby" href="data/README.md" title="Data dictionary">\n')


def build_agent_files(site_dir: Path, base_url: str | None = None, prerender: bool = True) -> list[Path]:
    base = (base_url or SITE_URL).rstrip("/") + "/"
    index = site_dir / "index.html"
    if prerender:
        from .prerender import prerender as run
        try:
            run(site_dir)
        except Exception as e:  # keep the previous pre-rendered text rather than fail the build
            print(f"prerender skipped: {e}")
    D = json.loads((site_dir / "data" / "data.json").read_text())
    doc = index.read_text()
    md_path = site_dir / "summary.md"
    md = md_path.read_text() if md_path.exists() else ""
    written = []

    rows = repo_rows(D, doc)
    stages = stage_table(rows, D)
    with open(site_dir / "data" / "repos.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (site_dir / "data" / "repos.json").write_text(json.dumps(rows, ensure_ascii=False, indent=0))
    (site_dir / "data" / "README.md").write_text(data_readme(D, stages))
    (site_dir / "data" / "schema.json").write_text(json.dumps(schema(D), ensure_ascii=False, indent=1))
    (site_dir / "llms.txt").write_text(llms_txt(D, doc, md, stages))
    (site_dir / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {base}sitemap.xml\n")
    pages = ["", "summary.html", "summary.md", "llms.txt", "data/README.md", "data/repos.csv"]
    (site_dir / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{base}{p}</loc><lastmod>{D['generated'][:10]}</lastmod></url>\n" for p in pages)
        + "</urlset>\n")
    written += [site_dir / p for p in ("data/repos.csv", "data/repos.json", "data/README.md", "data/schema.json",
                                       "llms.txt", "robots.txt", "sitemap.xml")]

    doc = _put_block(doc, "stages", stage_table_html(stages))
    doc = _put_block(doc, "head", "\n" + HEAD_LINKS
                     + f'<script type="application/ld+json">\n{jsonld(D, base)}\n</script>\n')
    doc = _put_block(doc, "intro",
                     f'The text on this page (headline numbers, takeaways, tables) shows the default view: all '
                     f'{len(D["repos"])} repos, {D["months"][0]} to {D["months"][-1]}, median repo, code lines. '
                     f'Plain-text versions: <a href="llms.txt">llms.txt</a> · <a href="summary.md">summary (markdown)</a> · '
                     f'<a href="data/repos.csv">per-repo table (CSV)</a> · <a href="data/README.md">data dictionary</a>.')
    index.write_text(doc)
    written.append(index)
    return written
