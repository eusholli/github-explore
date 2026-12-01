"""Organic codebase growth and the AI-onset event study.

"Organic" = measured LOC (generated/vendored code already filtered out in loc.py) with one-off
level shifts removed: a month whose largest single first-parent commit is huge and dominates the
month (an import, monorepo merge, move-out or mass deletion) has that commit's net subtracted.

Event study: each adopting repo's post-onset months are compared with repos that had not yet
adopted in the same calendar month (staggered difference-in-differences), so calendar-wide trends
are netted out. Outcomes are indexed to each repo's own 2021-24 mean, so giant repos don't dominate.
"""

from __future__ import annotations

import json
import random
import statistics as st
from dataclasses import dataclass, field
from datetime import date

from .store import ROOT

SHIFT_MIN = 100_000      # a level-shift commit moves at least this many code lines...
SHIFT_SHARE_LOC = 0.05   # ...and at least this share of the codebase. Only the part of it still visible in
                         # the month's net is removed (a commit undone the same month, e.g. a revert, is not).
BASE_YEARS = (2021, 2024)
MIN_POST = 4             # adopters need this many post-onset months to enter the study
PROFILE_KS = (-12, -9, -6, -3, -1, 0, 1, 3, 6, 9, 12)
MIN_CONTROLS = 8         # a calendar month needs this many not-yet-adopted repos to be used
PRE_WINDOW = 12
PROFILE_PATH = ROOT / "data" / "shift_profiles.json"

# Reviewed level shifts (Nov 2026 audit), keyed by commit sha prefix. Default treatment removes a
# shift as a one-off; these record why, and re-time real work that landed in one commit:
#   spread  - a squash of a long branch: spread its net evenly over the branch's months
#   redate  - a merge of an in-repo branch: allocate its net by when the branch's commits were
#             written (profile from `ghx organic --profiles`, cached in data/shift_profiles.json)
#   remove  - an import of code written in another repo (the default, with a note)
SHIFT_OVERRIDES: dict[str, dict] = {
    "a17e2249": {"repo": "appwrite/appwrite", "action": "redate", "path": ".",
                 "why": "kept, re-dated Jan–Oct 2026: Console IV was written in-repo on a branch from scratch "
                        "(3,575 commits, 577 AI-marked; Appwrite: 'a large share… written with coding agents')"},
    "bbf1ab20": {"repo": "openbq-org/OpenBB", "action": "spread", "from": "2026-04", "to": "2026-09",
                 "why": "kept, spread Apr–Sep 2026: squash of the 5-month V5 branch (~114 sub-PRs), new code "
                        "not a restructure. Its Sep 2026 AI onset rests partly on this squash's quoted trailers "
                        "(too recent for the event study either way)"},
    "3bb4cc19": {"repo": "microsoft/vscode", "action": "remove",
                 "why": "removed: import of microsoft/vscode-copilot-chat, itself AI-era work (non-test code "
                        "~doubled after its Jun 2025 open-sourcing; 355 AI-marked commits)"},
    "abd278d6": {"repo": "PostHog/posthog", "action": "remove",
                 "why": "removed: squash import of PostHog/code (created Sep 2025, an agent product; ≥125 of "
                        "2,489 commits Claude-marked)"},
}


@dataclass
class RepoSeries:
    repo: str
    months: list[date]
    loc_code: list[int]
    loc_test: list[int]
    net_code: list[int]          # snapshot net per month (first month = 0)
    net_test: list[int]
    churn_code: list[int]        # gross added + deleted code lines
    gross_added_code: list[int]
    ai_added_code: list[int]
    excluded: list[int]
    shifts: list[dict] = field(default_factory=list)   # {i, month, net, test, sha, top_dirs}
    org_net_src: list[int] = field(default_factory=list)   # organic net non-test code
    org_net_test: list[int] = field(default_factory=list)
    org_loc_src: list[int] = field(default_factory=list)
    org_loc_test: list[int] = field(default_factory=list)


def load_profiles() -> dict:
    return json.loads(PROFILE_PATH.read_text()) if PROFILE_PATH.exists() else {}


def build_profiles() -> dict:
    """Re-dating profiles for every "redate" override, from the kept clones (data/clones/)."""
    from .loc import CLONE_DIR, branch_monthly_net
    out = load_profiles()
    for sha, ov in SHIFT_OVERRIDES.items():
        if ov["action"] != "redate":
            continue
        d = CLONE_DIR / ov["repo"].replace("/", "__", 1)
        out[ov["repo"]] = {"sha": sha, "months": branch_monthly_net(d, sha, ov.get("path", "."))}
    PROFILE_PATH.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    return out


def load(con, overrides: dict | None = None, profiles: dict | None = None) -> dict[str, RepoSeries]:
    overrides = SHIFT_OVERRIDES if overrides is None else overrides
    profiles = load_profiles() if profiles is None else profiles
    rows = con.execute("""
        SELECT repo, month, loc_code, loc_test, added_code - deleted_code, added_test - deleted_test,
               gross_added_code + gross_deleted_code, gross_added_code, gross_deleted_code,
               coalesce(ai_added_code, 0), coalesce(excluded_lines, 0),
               max_commit_net, coalesce(max_commit_test, 0), max_commit_sha, top_dirs
        FROM repo_loc_month WHERE loc_test IS NOT NULL ORDER BY repo, month""").fetchall()
    out: dict[str, RepoSeries] = {}
    raw: dict[str, list] = {}
    for r in rows:
        raw.setdefault(r[0], []).append(r)
    for repo, rs in raw.items():
        s = RepoSeries(repo, [r[1] for r in rs], [r[2] for r in rs], [r[3] for r in rs],
                       [0] + [r[4] for r in rs[1:]], [0] + [r[5] for r in rs[1:]],
                       [r[6] for r in rs], [r[7] for r in rs], [r[9] for r in rs], [r[10] for r in rs])
        for i in range(1, len(rs)):
            mx, mt, sha, top = rs[i][11], rs[i][12], rs[i][13], rs[i][14]
            if not mx:
                continue
            prior, month_net = s.loc_code[i - 1], s.net_code[i]
            if abs(mx) < max(SHIFT_MIN, SHIFT_SHARE_LOC * prior) or mx * month_net <= 0:
                continue
            keep = min(1.0, month_net / mx)          # share of the commit still in the month's net
            s.shifts.append({"i": i, "month": s.months[i].isoformat()[:7], "net": round(mx * keep),
                             "test": round(mt * keep), "commit_net": mx, "sha": sha,
                             "top_dirs": json.loads(top or "[]")})
        # Each shift is removed from its month; a "spread"/"redate" override then adds it back over
        # the months the work was actually done, so totals are conserved and only timing changes.
        add_src = [0.0] * len(rs)
        add_tst = [0.0] * len(rs)
        for e in s.shifts:
            ov = next((v for k, v in overrides.items() if e["sha"].startswith(k)), None)
            if not ov:
                continue
            e["override"] = ov
            if ov["action"] == "spread":
                w = [1.0 if ov["from"] <= m.isoformat()[:7] <= ov["to"] else 0.0 for m in s.months]
                w_src = w_tst = w
            elif ov["action"] == "redate":
                prof = profiles.get(repo, {}).get("months", {})
                w_src = [prof.get(m.isoformat()[:7], {}).get("net_code", 0)
                         - prof.get(m.isoformat()[:7], {}).get("net_test", 0) for m in s.months]
                w_tst = [prof.get(m.isoformat()[:7], {}).get("net_test", 0) for m in s.months]
                for j, m in enumerate(s.months):       # the branch's own added/AI lines, for AI share
                    p = prof.get(m.isoformat()[:7])
                    if p and j != e["i"]:
                        s.gross_added_code[j] += p["added_code"]
                        s.ai_added_code[j] += p["ai_added_code"]
            else:
                continue
            for w, tot, acc in ((w_src, e["net"] - e["test"], add_src), (w_tst, e["test"], add_tst)):
                sw = sum(w)
                if not sw:                              # no profile: leave it where it landed
                    acc[e["i"]] += tot
                    continue
                for j, x in enumerate(w):
                    acc[j] += tot * x / sw
        adj = {e["i"]: e for e in s.shifts}
        src, tst = s.loc_code[0] - s.loc_test[0], s.loc_test[0]
        for i in range(len(rs)):
            e = adj.get(i)
            ns = s.net_code[i] - s.net_test[i] - ((e["net"] - e["test"]) if e else 0) + round(add_src[i])
            nt = s.net_test[i] - (e["test"] if e else 0) + round(add_tst[i])
            if i:
                src, tst = src + ns, tst + nt
            s.org_net_src.append(ns if i else 0)
            s.org_net_test.append(nt if i else 0)
            s.org_loc_src.append(src)
            s.org_loc_test.append(tst)
        out[repo] = s
    return out


def _onsets(con, ms: list[date]) -> dict[str, dict]:
    from .adoption import compute
    a = compute(con, ms)
    stages = a["params"]["stages"]
    return {r: {"onset": date.fromisoformat(v["onset"] + "-01") if v["onset"] else None,
                "stage": stages[v["stage"]]} for r, v in a["summary"].items()}


def _index(s: RepoSeries, vals: list[int]) -> list[float | None] | None:
    """Values as % of the repo's own mean over the base years (None if that mean isn't positive)."""
    b = [v for m, v in zip(s.months, vals) if BASE_YEARS[0] <= m.year <= BASE_YEARS[1]]
    bm = sum(b) / len(b) if b else 0
    if bm <= 0:
        return None
    return [None if i == 0 else 100.0 * v / bm for i, v in enumerate(vals)]


OUTCOMES = {
    "net_src": ("Organic net non-test code lines / month", lambda s: s.org_net_src),
    "net_test": ("Organic net test code lines / month", lambda s: s.org_net_test),
    "churn": ("Gross code churn (added + deleted) / month", lambda s: s.churn_code),
}


def _boot_ci(xs: list[float], n: int = 2000, seed: int = 7) -> tuple[float, float]:
    rnd = random.Random(seed)
    meds = sorted(st.median(rnd.choices(xs, k=len(xs))) for _ in range(n))
    return meds[int(0.05 * n)], meds[int(0.95 * n)]


def event_study(series: dict[str, RepoSeries], onsets: dict[str, dict], outcome: str,
                pool: str = "all", min_post: int = MIN_POST) -> dict:
    """Staggered DiD: per adopter and post month, index minus the median index of not-yet-adopted
    repos in that calendar month; repo effect = mean over its post months (and its pre window)."""
    get = OUTCOMES[outcome][1]
    idx = {r: x for r, s in series.items() if (x := _index(s, get(s))) is not None}
    by_m: dict[date, dict[str, float]] = {}
    for r, x in idx.items():
        for m, v in zip(series[r].months, x):
            if v is not None:
                by_m.setdefault(m, {})[r] = v

    def control(m: date, exclude: str) -> float | None:
        c = [v for r, v in by_m.get(m, {}).items()
             if r != exclude and (onsets.get(r, {}).get("onset") is None and pool == "all"
                                  or onsets.get(r, {}).get("onset") is not None and onsets[r]["onset"] > m)]
        return st.median(c) if len(c) >= MIN_CONTROLS else None

    effects, pre_effects, by_k = {}, {}, {}
    for r, x in idx.items():
        o = onsets.get(r, {}).get("onset")
        if o is None:
            continue
        ms = series[r].months
        if o not in ms:
            continue
        oi = ms.index(o)
        post, pre = [], []
        for i in range(max(1, oi - PRE_WINDOW), len(ms)):
            if x[i] is None or (c := control(ms[i], r)) is None:
                continue
            d = x[i] - c
            (post if i >= oi else pre).append(d)
            by_k.setdefault(i - oi, []).append(d)
        if len(post) >= min_post:
            effects[r] = sum(post) / len(post)
            if pre:
                pre_effects[r] = sum(pre) / len(pre)
    eff = list(effects.values())
    res = {"outcome": outcome, "label": OUTCOMES[outcome][0], "n_indexed": len(idx), "n": len(eff),
           "effects": effects, "pre_effects": pre_effects,
           "profile": {k: (st.median(v), len(v)) for k, v in sorted(by_k.items()) if len(v) >= 5}}
    if eff:
        res["median"] = st.median(eff)
        res["ci"] = _boot_ci(eff)
        res["share_positive"] = sum(e > 0 for e in eff) / len(eff)
    if pre_effects:
        pe = list(pre_effects.values())
        res["pre_median"], res["pre_ci"] = st.median(pe), _boot_ci(pe)
        net = [effects[r] - pre_effects[r] for r in effects if r in pre_effects]
        res["net_median"], res["net_ci"], res["net_n"] = st.median(net), _boot_ci(net), len(net)
    by_stage: dict[str, list[float]] = {}
    for r, e in effects.items():
        by_stage.setdefault(onsets[r]["stage"], []).append(e)
    res["by_stage"] = {k: (st.median(v), len(v)) for k, v in by_stage.items()}
    return res


def ai_line_share(series: dict[str, RepoSeries]) -> list[tuple[date, float | None, float | None, int]]:
    """Per month: pooled and median-repo share of gross added code lines in disclosed-AI commits."""
    ms = sorted({m for s in series.values() for m in s.months})
    out = []
    for m in ms:
        num = den = 0
        shares = []
        for s in series.values():
            if m in s.months:
                i = s.months.index(m)
                if i == 0 or any(e["i"] == i for e in s.shifts):
                    continue
                num += s.ai_added_code[i]
                den += s.gross_added_code[i]
                if s.gross_added_code[i]:
                    shares.append(s.ai_added_code[i] / s.gross_added_code[i])
        out.append((m, num / den if den else None, st.median(shares) if shares else None, len(shares)))
    return out[1:]


def _fmt(n: float) -> str:
    a = abs(n)
    return f"{n / 1e6:.2f}M" if a >= 1e6 else f"{n / 1e3:.0f}K" if a >= 1e3 else f"{n:.0f}"


def audit_md(con, series: dict[str, RepoSeries], onsets: dict[str, dict]) -> str:
    """Outlier audit: largest growers (raw and organic) and >10x repos, with what was removed and why."""
    meta = dict(con.execute("SELECT repo, generated_globs FROM repo_loc_meta").fetchall())
    dirs: dict[str, list] = {}
    for repo, d, cs, ce in con.execute("""SELECT repo, dir, loc_code_start, loc_code_end FROM repo_loc_dir
            QUALIFY row_number() OVER (PARTITION BY repo ORDER BY loc_code_end - loc_code_start DESC) <= 5
            ORDER BY repo, loc_code_end - loc_code_start DESC""").fetchall():
        dirs.setdefault(repo, []).append(f"`{d}` {_fmt(ce - cs)}")
    raw_net = {r: s.loc_code[-1] - s.loc_code[0] for r, s in series.items()}
    org_net = {r: s.org_loc_src[-1] - s.org_loc_src[0] for r, s in series.items()}
    pick = set(sorted(raw_net, key=lambda r: -raw_net[r])[:25]) | set(sorted(org_net, key=lambda r: -org_net[r])[:25])
    pick |= {r for r, s in series.items() if s.loc_code[-1] > 10 * max(s.loc_code[0], 1)}
    tot_raw = sum(raw_net.values())
    tot_org = sum(org_net.values())
    md = ["# LOC outlier audit", "",
          f"{len(series)} repos. Total net code growth {_fmt(tot_raw)} raw → {_fmt(tot_org)} organic non-test "
          f"(test code: {_fmt(sum(s.org_loc_test[-1] - s.org_loc_test[0] for s in series.values()))}). "
          f"Level-shift months: {sum(len(s.shifts) for s in series.values())} in "
          f"{sum(1 for s in series.values() if s.shifts)} repos.", "",
          "Raw = measured code LOC after vendored/generated filtering. Organic = raw minus level-shift commits, "
          "non-test code only. Excluded = generated/vendored lines present at the end that the filter dropped. "
          "† = organic level would go negative: a bulk import was neutralized but its code was later removed "
          "gradually. Only the audit's levels are affected, not the monthly flows the event study uses. "
          "ccxt: the hand-written source before its 2023 TypeScript migration lived in excluded `js/`, so the "
          "early baseline is understated.", "",
          "AI-line share = added code lines in commits carrying an AI marker ÷ all added code lines, leaving out "
          "level-shift months (a squash whose message quotes a few sub-PR trailers would otherwise count every line "
          "as AI, and a merge commit hides the markers on the branch it brings in). Markers on merged branches are "
          "only counted for re-dated shifts, so the share is a lower bound elsewhere.", "",
          "**Reviewed level shifts** (Nov 2026). The four largest AI-era bulk commits were checked by hand "
          "(branch history, release notes, blog posts). Two are real in-repo work that landed in one commit and "
          "are kept, timed to when the work was done; two are imports of code written in another repo and are "
          "removed, though that code was itself largely written in the AI era:", ""]
    md += [f"- `{k}` {v['repo']}: {v['why']}" for k, v in SHIFT_OVERRIDES.items()]
    md += ["",
          "| Repo | Raw start → end | Organic src start → end | Test end | Excluded | AI-line share | Onset | Level shifts | Top growing dirs | Generated rules |",
          "|---|---:|---:|---:|---:|---:|---|---|---|---|"]
    for r in sorted(pick, key=lambda r: -org_net[r]):
        s = series[r]
        skip = {0} | {e["i"] for e in s.shifts}
        ga = sum(x for i, x in enumerate(s.gross_added_code) if i not in skip)
        ai = sum(x for i, x in enumerate(s.ai_added_code) if i not in skip) / ga if ga else 0
        tag = {"spread": " kept, spread", "redate": " kept, re-dated", "remove": " removed, reviewed"}
        sh = "; ".join(f"{e['month']} {_fmt(e['net'])} ({e['sha'][:8]}{', ' + e['top_dirs'][0][0] if e['top_dirs'] else ''}"
                       f"{tag[e['override']['action']] if e.get('override') else ''})"
                       for e in s.shifts) or "–"
        globs = json.loads(meta.get(r) or "[]")
        g = ", ".join(f"`{x}`" for x in globs[:4]) + (f" +{len(globs) - 4}" if len(globs) > 4 else "") if globs else "–"
        o = onsets.get(r, {}).get("onset")
        md.append(f"| [{r}](https://github.com/{r}) | {_fmt(s.loc_code[0])} → {_fmt(s.loc_code[-1])} "
                  f"({s.loc_code[-1] / max(s.loc_code[0], 1):.1f}×) | {_fmt(s.org_loc_src[0])} → {_fmt(s.org_loc_src[-1])} | "
                  f"{_fmt(s.org_loc_test[-1]) if s.org_loc_test[-1] >= 0 else '0†'} | {_fmt(s.excluded[-1])} | {ai:.1%} | {o.isoformat()[:7] if o else '–'} | "
                  f"{sh} | {', '.join(dirs.get(r, [])) or '–'} | {g} |")
    return "\n".join(md) + "\n"


def headline_md(series: dict[str, RepoSeries], onsets: dict[str, dict]) -> list[str]:
    md = ["", "## Organic growth after AI onset (staggered event study)", "",
          "Each adopting repo's months after its AI onset are compared with repos that had **not yet adopted in the "
          "same calendar month**, so industry-wide trends cancel out. Outcomes are indexed to each repo's own "
          f"{BASE_YEARS[0]}–{BASE_YEARS[1]} monthly mean (= 100). Generated/vendored code is excluded, one-off "
          "imports/merges/deletions are removed, and tests are reported separately. "
          f"Adopters need ≥{MIN_POST} post-onset months; a month needs ≥{MIN_CONTROLS} not-yet-adopted repos.", "",
          "| Outcome | Repos | Post-onset effect (index pts) | Pre-onset (placebo) | **Effect beyond pre-trend** (post − pre, 90% CI) | Repos above controls |",
          "|---|---:|---:|---:|---:|---:|"]
    studies = {k: event_study(series, onsets, k) for k in OUTCOMES}
    for k, r in studies.items():
        if "median" not in r:
            md.append(f"| {r['label']} | {r['n']} | – | – | – | – |")
            continue
        pre = f"{r['pre_median']:+.0f} ({r['pre_ci'][0]:+.0f} … {r['pre_ci'][1]:+.0f})" if "pre_median" in r else "–"
        net = (f"**{r['net_median']:+.0f}** ({r['net_ci'][0]:+.0f} … {r['net_ci'][1]:+.0f})"
               if "net_median" in r else "–")
        md.append(f"| {r['label']} | {r['n']} | {r['median']:+.0f} ({r['ci'][0]:+.0f} … {r['ci'][1]:+.0f}) | {pre} | "
                  f"{net} | {r['share_positive']:.0%} |")
    md += ["", "Effect = repo's index minus the median index of not-yet-adopted repos in the same month, averaged over "
           "its post-onset months. The pre-onset column is the same calculation over the 12 months before onset: "
           "it is not zero (adopters were already pulling ahead slightly), so the headline is each repo's post-onset "
           "effect minus its own pre-onset effect.", "",
           "**Event-time profile** (median effect by months since onset). A jump at 0 means a "
           "change at onset, while a steady ramp from −12 would mean selection:", "",
           "| Outcome | " + " | ".join(str(k) for k in PROFILE_KS) + " |", "|---|" + "---:|" * len(PROFILE_KS)]
    for k, r in studies.items():
        md.append(f"| {r['label']} | " + " | ".join(
            f"{r['profile'][e][0]:+.0f}" if e in r["profile"] else "–" for e in PROFILE_KS) + " |")
    md += ["", "Robustness (post − pre, median): "
           + "; ".join(f"{OUTCOMES[k][0].split(' /')[0].lower()}: later-adopters-only controls "
                       f"{a.get('net_median', float('nan')):+.0f}, ≥8 post months {b.get('net_median', float('nan')):+.0f}"
                       for k in OUTCOMES
                       for a, b in [(event_study(series, onsets, k, pool="later"), event_study(series, onsets, k, min_post=8))])
           + ".", "",
           "**By adoption stage** (median effect, repos):", ""]
    stages = sorted({s for r in studies.values() for s in r["by_stage"]})
    md += ["| Outcome | " + " | ".join(stages) + " |", "|---|" + "---:|" * len(stages)]
    for k, r in studies.items():
        md.append(f"| {r['label']} | " + " | ".join(
            f"{r['by_stage'][s][0]:+.0f} ({r['by_stage'][s][1]})" if s in r["by_stage"] else "–" for s in stages) + " |")
    share = ai_line_share(series)
    recent = [x for x in share if x[1] is not None][-6:]
    if recent:
        md += ["", "**Disclosed-AI share of lines added** (commits on the default branch whose message or author "
               "carries an AI marker, e.g. a `Co-Authored-By: Claude` trailer; a lower bound):", "",
               "| Month | Median repo | Pooled (dominated by a few repos) |", "|---|---:|---:|"]
        md += [f"| {m.strftime('%b %Y')} | {q:.1%} | {p:.1%} |" for m, p, q, _ in recent]
        md += ["", "Months containing a level-shift commit are left out of the share."]
    return md


def run(con) -> tuple[dict, dict, dict]:
    from .crawl import last_full_month, months as month_range
    from .loc import FIRST_MONTH
    series = load(con)
    onsets = _onsets(con, month_range(FIRST_MONTH, last_full_month()))
    return series, onsets, {k: event_study(series, onsets, k) for k in OUTCOMES}
