"""Write the static explorer's data (site/data/data.json) from DuckDB.

Everything is precomputed per repo-month so the page needs no database: exact counts,
measured LOC and churn, and PR-size quantiles from the (non-automation) PR sample.
"""

from __future__ import annotations

import html
import json
import math
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from .crawl import last_full_month, months
from .loc import FIRST_MONTH
from .store import ROOT

SITE_DIR = ROOT / "site"
STEP_SHARE, STEP_MIN, STEP_SPIKE = 0.05, 20_000, 4  # step change: >=5% of LOC, >=20k lines, >=4x typical month
RESET_SHARE = 0.10  # codebase reset: last measured code lines below 10% of the repo's peak

# Repos whose GitHub name or history needs a word of explanation next to their numbers.
# Names are what the GitHub API returns now; old names redirect there.
REPO_NOTES = {
    "openbq-org/OpenBB": "Formerly OpenBB-finance/OpenBB: the organisation was renamed on GitHub.",
    "mindsdb/mindshub": "Formerly mindsdb/mindsdb. The codebase was replaced on 2026-06-08 (PR #12461, \"Fresh\", "
                        "about 208k lines deleted) and now holds about 45 files, mostly docs. "
                        "LOC growth and churn ratios are not meaningful after the reset.",
}


def is_reset(loc: list) -> bool:
    """A codebase reset: the last measured code-line count is a small fraction of the repo's peak.

    Ratios with size in the denominator (churn / size, LOC growth) then describe the wipe, not development.
    """
    vals = [v for v in loc if v]
    return bool(vals) and vals[-1] < RESET_SHARE * max(vals)

# per repo-month fields, in output order
FIELDS = [
    "loc_code", "loc_all",                       # measured codebase size (month end)
    "churn_code", "churn_all",                   # gross lines added+deleted on the default branch
    "net_code",                                  # snapshot-to-snapshot net growth
    "fp_commits",                                # first-parent commits on the default branch
    "prs_merged", "prs_opened", "prs_nonauto",   # exact counts (non-automation is estimated)
    "commits",
    "pr_med", "pr_p25", "pr_p75", "pr_mean",     # non-automation merged-PR size (lines added+deleted)
    "pr_n",                                      # PRs in the sample
    "automation", "ai_share",
    "org_src", "org_test",                       # organic LOC (ghx.organic): non-test / test code, reviewed shifts applied
]


def _clean(v):
    if v is None:
        return None
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            return None
        return round(v, 4) if abs(v) < 100 else round(v, 1)
    return int(v)


def build_site(con, out: str | None = None, base_url: str | None = None, prerender: bool = True) -> list[Path]:
    out_dir = Path(out) if out else SITE_DIR / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    # never run past the last measured month: rebuilding the site in a new month without
    # re-measuring would otherwise add an empty month and blank every end-of-range figure
    measured = con.execute("SELECT strftime(max(month), '%Y-%m') FROM repo_loc_month").fetchone()[0]
    end = min(last_full_month(), measured) if measured else last_full_month()
    ms = months(FIRST_MONTH, end)
    idx = {m: i for i, m in enumerate(ms)}

    repos = con.execute("""
        SELECT r.repo, r.language, r.stars, r.description, r.created_at, o.name AS org_name,
               a.ai_pr_share_recent, a.ai_commit_share_recent
        FROM repos r
        LEFT JOIN v_repo_acceleration a USING (repo)
        LEFT JOIN orgs o ON lower(o.login) = lower(split_part(r.repo, '/', 1))
        WHERE r.selected ORDER BY r.stars DESC""").fetchall()

    rows = con.execute(f"""
        WITH s AS (
          SELECT repo, month,
                 median(additions + deletions)              FILTER (NOT is_automation) AS pr_med,
                 quantile_cont(additions + deletions, 0.25) FILTER (NOT is_automation) AS pr_p25,
                 quantile_cont(additions + deletions, 0.75) FILTER (NOT is_automation) AS pr_p75,
                 avg(additions + deletions)                 FILTER (NOT is_automation) AS pr_mean,
                 count(*) AS pr_n
          FROM pr_sample GROUP BY 1, 2
        )
        SELECT coalesce(l.repo, v.repo) AS repo, coalesce(l.month, v.month) AS month,
               l.loc_code, l.loc_all,
               l.gross_added_code + l.gross_deleted_code AS churn_code,
               l.gross_added + l.gross_deleted AS churn_all,
               l.added_code - l.deleted_code AS net_code,
               l.fp_commits,
               v.prs_merged, v.prs_opened, v.nonauto_prs_merged_est AS prs_nonauto, v.commits,
               s.pr_med, s.pr_p25, s.pr_p75, s.pr_mean, s.pr_n,
               v.automation_share AS automation,
               greatest(coalesce(v.ai_pr_share, 0), coalesce(v.ai_commit_share, 0)) AS ai_share
        FROM repo_loc_month l
        FULL JOIN v_repo_month v ON v.repo = l.repo AND v.month = l.month
        LEFT JOIN s ON s.repo = coalesce(l.repo, v.repo) AND s.month = coalesce(l.month, v.month)
        WHERE coalesce(l.month, v.month) BETWEEN DATE '{ms[0]}' AND DATE '{ms[-1]}'
        """).fetchall()

    series: dict[str, dict[str, list]] = {}
    for r in rows:
        repo, m, vals = r[0], r[1], r[2:]
        s = series.setdefault(repo, {f: [None] * len(ms) for f in FIELDS})
        i = idx.get(m)
        if i is None:
            continue
        for f, v in zip(FIELDS, vals):
            s[f][i] = _clean(v)
    # Organic LOC: level-shift commits removed, or re-timed where they were reviewed (ghx.organic)
    from .organic import load as organic_load
    for repo, o in organic_load(con).items():
        s = series.get(repo)
        if not s:
            continue
        for m, a, b in zip(o.months, o.org_loc_src, o.org_loc_test):
            if m in idx:
                s["org_src"][idx[m]], s["org_test"][idx[m]] = _clean(a), _clean(b)
    # December 2020 is only a LOC baseline: no PR crawl that month, churn not bucketed
    for s in series.values():
        for f in ("churn_code", "churn_all", "net_code", "fp_commits"):
            s[f][0] = None

    # Step changes: months whose net code change is large relative to the codebase, with the dirs behind them
    events: dict[str, list] = {}
    per_repo: dict[str, list] = {}
    for repo, m, net, loc, top in con.execute("""
            SELECT repo, month, added_code - deleted_code, loc_code, top_dirs FROM repo_loc_month
            WHERE month > (SELECT min(month) FROM repo_loc_month) ORDER BY repo, month""").fetchall():
        if m in idx:
            per_repo.setdefault(repo, []).append((idx[m], int(net or 0), loc or 0, top))
    for repo, rows in per_repo.items():
        for j, (i, net, loc, top) in enumerate(rows):
            if not loc or abs(net) < max(STEP_SHARE * loc, STEP_MIN):
                continue
            # a step is a spike: far above the repo's typical monthly change around it,
            # so sustained fast growth is not removed as if it were an import
            around = sorted(abs(r[1]) for r in rows[max(0, j - 6):j + 7] if r[0] != i)
            typical = around[len(around) // 2] if around else 0
            if abs(net) >= STEP_SPIKE * max(typical, 1):
                events.setdefault(repo, []).append([i, net, json.loads(top or "[]")])
    dirs: dict[str, list] = {}
    for repo, d, cs, ce, as_, ae in con.execute("""
            SELECT repo, dir, loc_code_start, loc_code_end, loc_all_start, loc_all_end FROM repo_loc_dir
            QUALIFY row_number() OVER (PARTITION BY repo ORDER BY greatest(abs(loc_code_end - loc_code_start),
                                                                       loc_code_end) DESC) <= 15
            ORDER BY repo, loc_code_end DESC""").fetchall():
        dirs.setdefault(repo, []).append([d, cs, ce, as_, ae])

    meta = []
    for repo, lang, stars, desc, created, org_name, ai_pr, ai_c in repos:
        if repo not in series:
            continue
        meta.append({
            "repo": repo, "org": org_name or repo.split("/")[0], "language": lang or "Other",
            "stars": stars, "description": (desc or "")[:200],
            "created": created.date().isoformat() if created else None,
            "ai_share": _clean(max(ai_pr or 0, ai_c or 0)),
            "has_loc": any(v is not None for v in series[repo]["loc_code"]),
            "reset": is_reset(series[repo]["loc_code"]),
            "note": REPO_NOTES.get(repo),
        })
        if meta[-1]["reset"] and not meta[-1]["note"]:
            meta[-1]["note"] = ("Codebase reset: code lines fell below 10% of their peak. "
                                "LOC growth and churn ratios are not meaningful.")

    data = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "months": [m.isoformat()[:7] for m in ms],
        "fields": FIELDS,
        "repos": meta,
        "series": {m["repo"]: [series[m["repo"]][f] for f in FIELDS] for m in meta},
        "events": events,
        "dirs": dirs,
    }
    from .adoption import compute
    ad = compute(con, ms)
    keep = {m["repo"] for m in meta}
    data["adoption"] = {
        "series": {r: v for r, v in ad["series"].items() if r in keep},
        "summary": {r: v for r, v in ad["summary"].items() if r in keep},
        "aggregate": ad["aggregate"], "params": ad["params"],
    }
    p = out_dir / "data.json"
    p.write_text(json.dumps(data, separators=(",", ":")))
    written = [p] + build_summary(out_dir.parent)
    if out is None:  # agent-readable files only make sense next to the real page
        from .agent import build_agent_files
        written += build_agent_files(out_dir.parent, base_url, prerender)
    return written


SUMMARY_MD = ROOT / "reports" / "pilot" / "executive_summary.md"
SUMMARY_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="icon" href="data:,">
<link rel="stylesheet" href="style.css">
<link rel="alternate" type="text/markdown" href="summary.md" title="This summary as markdown">
<link rel="alternate" type="text/plain" href="llms.txt" title="Guide for AI agents">
</head>
<body>
<div class="viz-root">
<main class="doc">
<p class="back"><a href="./">← Codebase growth explorer</a> · <a href="summary.md">markdown</a> · <a href="data/repos.csv">per-repo data (CSV)</a> · <a href="data/README.md">data dictionary</a></p>
{body}
</main>
</div>
</body>
</html>
"""


def build_summary(site_dir: Path) -> list[Path]:
    """site/summary.html from reports/pilot/executive_summary.md (the repo copy is the source of truth).
    Links to other report files are dropped to plain text: only site/ is published."""
    if not SUMMARY_MD.exists():
        return []
    import markdown
    text = SUMMARY_MD.read_text()
    text = re.sub(r"\[([^\]]+)\]\((?!https?:)[^)]*\.md\)", r"\1", text)
    body = markdown.markdown(text, extensions=["tables"])
    title = re.search(r"^# (.+)$", text, re.M)
    short = re.search(r"^## The short version\n+(.+?)\n", text, re.M)
    desc = short.group(1) if short else ""
    out = site_dir / "summary.html"
    out.write_text(SUMMARY_PAGE.format(title=html.escape(title.group(1) if title else "Executive summary"),
                                       description=html.escape(desc), body=body))
    (site_dir / "summary.md").write_text(text)  # same cleaned markdown, for agents
    written = [out, site_dir / "summary.md"]
    for img in re.findall(r"!\[[^\]]*\]\(([^)]+\.png)\)", text):
        src = SUMMARY_MD.parent / img
        if src.exists():
            shutil.copy(src, site_dir / Path(img).name)
            written.append(site_dir / Path(img).name)
    return written

