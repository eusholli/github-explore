"""ghx command line."""

from __future__ import annotations

import argparse

from . import store


def main() -> None:
    p = argparse.ArgumentParser(prog="ghx", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("discover", help="find candidate repos (GitHub search, sliced by stars)")

    s = sub.add_parser("select", help="pick large, PR-driven, org-owned repos")
    s.add_argument("--n", type=int, default=50)
    s.add_argument("--min-disk-mb", type=int, default=50)
    s.add_argument("--min-merged-prs", type=int, default=3000)
    s.add_argument("--per-owner", type=int, default=1)

    c = sub.add_parser("crawl", help="monthly counts + detail samples for selected repos")
    c.add_argument("--from", dest="start", default="2021-01")
    c.add_argument("--to", dest="end", default=None)
    c.add_argument("--repo", action="append", help="crawl only these repos (owner/name)")
    c.add_argument("--workers", type=int, default=4)
    c.add_argument("--sample", type=int, default=None, help="PRs/commits sampled per month (default 50)")
    c.add_argument("--body-sample", type=int, default=None, help="PR bodies checked per month (default 15)")

    lo = sub.add_parser("loc", help="measured LOC + exact churn per month from shallow clones")
    lo.add_argument("--repo", action="append", help="measure only these repos (owner/name)")
    lo.add_argument("--to", dest="end", default=None)
    lo.add_argument("--keep", action="store_true", help="keep clones in data/clones/ (default: delete)")
    lo.add_argument("--workers", type=int, default=2)
    lo.add_argument("--redo", action="store_true", help="re-measure repos that are already done")

    rc = sub.add_parser("reclassify", help="re-apply automation-author rules to stored samples")
    rc.add_argument("--ai", action="store_true",
                    help="also re-fetch and re-detect rows hit by changed AI rules (Copilot descriptions, codex/<ver>)")

    si = sub.add_parser("site", help="write the static explorer's data to site/data/")
    si.add_argument("--out", default=None)
    si.add_argument("--agent-only", action="store_true",
                    help="only rebuild the agent-readable files (pre-rendered text, llms.txt, repos.csv, data README) "
                         "from the existing site/, without the database")
    si.add_argument("--no-prerender", action="store_true", help="skip the headless-Chrome pre-render of index.html")
    si.add_argument("--base-url", default=None, help="absolute site URL for sitemap/JSON-LD (default $GHX_SITE_URL "
                                                     "or the GitHub Pages URL)")

    sub.add_parser("orgs", help="fetch org profiles for selected repos")
    r = sub.add_parser("report", help="write the pilot report to reports/pilot")
    r.add_argument("--out", default=None)
    sub.add_parser("export", help="export tables/views to data/exports/*.parquet")
    o = sub.add_parser("organic", help="organic LOC growth: level shifts, AI-onset event study, outlier audit")
    o.add_argument("--profiles", action="store_true",
                   help="first rebuild data/shift_profiles.json for re-dated shifts (needs kept clones)")

    a = p.parse_args()
    con = store.connect()

    if a.cmd == "discover":
        from .gh import GraphQL
        from .select_repos import discover
        print(f"discovered {discover(GraphQL(), con)} repos")
    elif a.cmd == "select":
        from .select_repos import select
        picked = select(con, a.n, a.min_disk_mb, a.min_merged_prs, per_owner=a.per_owner)
        print(f"selected {len(picked)}:\n  " + "\n  ".join(picked))
    elif a.cmd == "crawl":
        from . import crawl as crawl_mod
        from .crawl import crawl, last_full_month
        from .gh import GraphQL
        if a.sample:
            crawl_mod.SAMPLE = a.sample
        if a.body_sample is not None:
            crawl_mod.BODY_SAMPLE = a.body_sample
        repos = a.repo or [r[0] for r in con.execute(
            "SELECT repo FROM repos WHERE selected ORDER BY stars DESC").fetchall()]
        crawl(GraphQL(), con, repos, a.start, a.end or last_full_month(), workers=a.workers)
    elif a.cmd == "loc":
        from .crawl import last_full_month
        from .loc import run
        repos = a.repo or [r[0] for r in con.execute(
            "SELECT repo FROM repos WHERE selected ORDER BY stars DESC").fetchall()]
        run(con, repos, a.end or last_full_month(), keep=a.keep, workers=a.workers, redo=a.redo)
    elif a.cmd == "reclassify":
        from .ai_markers import reclassify_ai, reclassify_automation
        print(f"marked {reclassify_automation(con)} sample rows as automation")
        if a.ai:
            from .gh import GraphQL
            print(f"AI markers re-detected: {reclassify_ai(con, GraphQL())}")
    elif a.cmd == "site":
        if a.agent_only:
            from .agent import build_agent_files
            from .site import SITE_DIR, build_summary
            paths = build_summary(SITE_DIR) + build_agent_files(SITE_DIR, a.base_url, not a.no_prerender)
        else:
            from .site import build_site
            paths = build_site(con, a.out, a.base_url, not a.no_prerender)
        for path in paths:
            print(path)
    elif a.cmd == "orgs":
        from .gh import GraphQL
        from .orgs import fetch_orgs
        print(f"fetched {fetch_orgs(GraphQL(), con)} orgs")
    elif a.cmd == "report":
        from .report import pilot_report
        print(pilot_report(con, a.out))
    elif a.cmd == "organic":
        from .organic import audit_md, build_profiles, headline_md, run
        from .store import ROOT
        if a.profiles:
            print(f"profiles: {', '.join(build_profiles())}")
        series, onsets, _ = run(con)
        path = ROOT / "reports" / "pilot" / "loc_audit.md"
        path.write_text(audit_md(con, series, onsets))
        print("\n".join(headline_md(series, onsets)))
        print(f"\naudit: {path}")
    elif a.cmd == "export":
        for path in store.export(con):
            print(path)


if __name__ == "__main__":
    main()
