"""Pilot report: indexed volume trends, AI-marker share, per-repo acceleration."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .store import ROOT  # noqa: E402

SERIES = ["#257de0", "#f47230", "#00b894", "#6a4ce2", "#ee7fac", "#008a17"]
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
EVENTS = [
    (date(2022, 6, 1), "Copilot GA"),
    (date(2022, 11, 1), "ChatGPT"),
    (date(2024, 3, 1), "Agentic IDEs"),
    (date(2025, 5, 1), "Claude Code / Codex /\nCopilot agent GA"),
]
BASE_START, BASE_END = date(2021, 1, 1), date(2022, 12, 1)


def _style(ax, title: str, ylabel: str) -> None:
    ax.set_title(title, loc="left", color=TEXT, fontsize=12, fontweight="bold")
    ax.set_ylabel(ylabel, color=MUTED)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]:
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ymax = ax.get_ylim()[1]
    for d, label in EVENTS:
        ax.axvline(d, color=MUTED, linewidth=0.8, linestyle=(0, (3, 3)))
        ax.text(d, ymax, " " + label, color=MUTED, fontsize=7.5, va="top", ha="left")


def _save(fig, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _trend_excess(months: list[date], vals: np.ndarray) -> tuple[float, float]:
    """Fit linear trend + month-of-year seasonality on 2021-2024; return (actual, expected) mean of last 6 months."""
    t = np.array([(m.year - 2021) * 12 + m.month for m in months], dtype=float)
    X = np.column_stack([t] + [np.array([m.month == k for m in months], dtype=float) for k in range(1, 13)])
    fit = np.array([m < date(2025, 1, 1) for m in months]) & ~np.isnan(vals)
    coef, *_ = np.linalg.lstsq(X[fit], vals[fit], rcond=None)
    last = slice(-6, None)
    return float(np.nanmean(vals[last])), float(np.mean(X[last] @ coef))


GROUP_SQL = """
  SELECT repo, CASE WHEN greatest(coalesce(ai_pr_share_recent,0), coalesce(ai_commit_share_recent,0)) < 0.01 THEN 'A: <1% markers'
                    WHEN greatest(coalesce(ai_pr_share_recent,0), coalesce(ai_commit_share_recent,0)) < 0.10 THEN 'B: 1–10% markers'
                    ELSE 'C: ≥10% markers' END AS g
  FROM v_repo_acceleration"""


def _dose_response(con) -> list[tuple]:
    """Compare repos by visible AI-marker intensity, Jan–Sep 2026 vs Jan–Sep 2024 (same calendar months)."""
    return con.execute(f"""
      WITH grp AS ({GROUP_SQL}),
      prs AS (SELECT repo, year(month) y, additions + deletions l FROM pr_sample
              WHERE NOT is_automation AND month(month) <= 9 AND year(month) IN (2024, 2026)),
      cms AS (SELECT repo, year(month) y, additions + deletions l FROM commit_sample
              WHERE NOT is_automation AND month(month) <= 9 AND year(month) IN (2024, 2026)),
      per_repo AS (SELECT repo, median(l) FILTER (y = 2026) m26, median(l) FILTER (y = 2024) m24 FROM prs GROUP BY 1),
      vol AS (SELECT repo,
                sum(prs_merged) FILTER (year(month) = 2026)::DOUBLE / nullif(sum(prs_merged) FILTER (year(month) = 2024), 0) mr,
                sum(commits)    FILTER (year(month) = 2026)::DOUBLE / nullif(sum(commits)    FILTER (year(month) = 2024), 0) cr
              FROM repo_month WHERE month(month) <= 9 GROUP BY 1)
      SELECT g.g, count(DISTINCT g.repo),
        (SELECT median(l) FROM prs p JOIN grp x USING (repo) WHERE x.g = g.g AND y = 2024),
        (SELECT median(l) FROM prs p JOIN grp x USING (repo) WHERE x.g = g.g AND y = 2026),
        (SELECT median(l) FROM cms p JOIN grp x USING (repo) WHERE x.g = g.g AND y = 2024),
        (SELECT median(l) FROM cms p JOIN grp x USING (repo) WHERE x.g = g.g AND y = 2026),
        median(v.mr), median(v.cr),
        count(*) FILTER (r.m26 > r.m24),
        string_agg(DISTINCT split_part(g.repo, '/', 2), ', ')
      FROM grp g JOIN vol v USING (repo) JOIN per_repo r USING (repo)
      GROUP BY g.g ORDER BY g.g""").fetchall()


def _adoption_md(con) -> list[str]:
    """Markdown for the AI-adoption section: onset, takeoff, stages, quadrants."""
    from .adoption import compute
    from .crawl import last_full_month, months as month_range
    from .loc import FIRST_MONTH

    ms = month_range(FIRST_MONTH, last_full_month())
    sel = {r for (r,) in con.execute("SELECT repo FROM repos WHERE selected").fetchall()}
    a = compute(con, ms)
    S, A, P = {r: v for r, v in a["summary"].items() if r in sel}, a["aggregate"], a["params"]
    lab = [m.strftime("%b %Y") for m in ms]
    n = A["n"]
    k = [sum(A[g][i] for g in P["agents"]) for i in range(len(ms))]
    share = [k[i] / n[i] if n[i] else 0 for i in range(len(ms))]
    pre = sum(k[i] for i, m in enumerate(ms) if m.year <= 2024)
    takeoff = next((i for i in range(3, len(ms)) if share[i] >= 0.02 and share[i] >= 2 * sum(share[i - 3:i]) / 3), None)
    onsets = sorted(v["onset"] for v in S.values() if v["onset"])
    first = sorted(A["agent_first"].items(), key=lambda x: x[1])
    pct = lambda v: f"{100 * v:.1f}%" if v < 0.1 else f"{100 * v:.0f}%"  # noqa: E731
    ym = lambda s: date.fromisoformat(s + "-01").strftime("%b %Y")  # noqa: E731
    yi = {y: next(i for i, m in enumerate(ms) if m.year == y and m.month == 1) for y in (2025, 2026)}
    md = ["", "## AI adoption: when it started, who is adopting", "",
          "Built from the coding-agent markers in the PR and commit samples (non-automation only). "
          "Agent-named markers dated before the agent existed are excluded. "
          "Interactive version: the **AI adoption** tab of the site.", "",
          f"- **Before 2025 there is nothing:** {pre} coding markers in 2021–2024 across all sampled PRs and commits.",
          f"- **First signals:** " + ", ".join(f"{g} {ym(m)}" for g, m in first)
          + " (month the agent's cumulative markers in the sample reach 3).",
          f"- **First sustained use:** {ym(onsets[0])}. {len([o for o in onsets if o < '2026'])} repos had passed onset by the end of 2025, "
          f"{len(onsets)} of {len(S)} by {lab[-1]}. (Onset is dated to the first marked month of the qualifying window, so it can precede an agent's first-seen month.)" if onsets else "- No repo has reached sustained use.",
          (f"- **Takeoff: {lab[takeoff]}.** The marked share of sampled work went {pct(share[takeoff - 1])} → {pct(share[takeoff])} in one month "
           f"and reached {pct(share[-1])} by {lab[-1]} (PRs {pct(A['pr_share'][-1] or 0)}, commits {pct(A['commit_share'][-1] or 0)})."
           if takeoff else ""),
          f"- **Behaviour moved with it:** the median repo's PR size, indexed to its own 2021–24 average, was "
          f"{A['size_index'][yi[2025] + 5]:.0f} in Jun 2025 and {A['size_index'][-1]:.0f} in {lab[-1]} "
          f"(single months are noisy; the site shows a 3-month smooth).", "",
          "### Adoption stages", "",
          f"Recent window {ym(P['recent'][0])} – {ym(P['recent'][1])}. *Marker share* is PRs or commits, whichever is higher, "
          f"with a 90% Wilson interval. *Authors* = distinct people with marked work (an agent bot counts once). "
          f"Embedded = lower bound ≥{P['embedded'][0]:.0%} and ≥{P['embedded'][1]} authors; "
          f"Adopting = lower bound ≥{P['adopting'][0]:.0%} and ≥{P['adopting'][1]} authors; "
          f"Experimenting = sustained onset but below that; None yet = no sustained run "
          f"(a {P['onset'][0]}-month window with ≥{P['onset'][1]} markers and ≥{P['onset'][2]:.0%} share).", "",
          "| Stage | Repo | Onset | Marker share [90% CI] | Authors | Top agent | PR size 2024 → 2026 | Quadrant |",
          "|---|---|---|---:|---:|---|---:|---|"]
    for r, v in sorted(S.items(), key=lambda x: -x[1]["score"]):
        sz = f"{v['size_base']:.0f} → {v['size_recent']:.0f} (×{v['size_shift']:.2f})" if v["size_shift"] else "–"
        md.append(f"| {P['stages'][v['stage']]} | [{r}](https://github.com/{r}) | {ym(v['onset']) if v['onset'] else '–'} | "
                  f"{pct(v['intensity'])} [{pct(v['lo'])}–{pct(v['hi'])}] {v['source']} | {v['breadth']} | {v['top_agent'] or '–'} | {sz} | {v['quadrant']} |")
    q = lambda name: sorted(r.split("/")[1] for r, v in S.items() if v["quadrant"] == name)  # noqa: E731
    ns = P["null_shift"] or {}
    md += ["", "### Disclosed use vs changed behaviour", "",
           f"High markers = share ≥{P['quad'][0]:.0%}; changed behaviour = median PR size ≥×{P['quad'][1]} vs the same months of 2024. "
           f"Before agents, the same two-year ratio ({ym(ns.get('window', ['2022-05'])[0])} → {ym(ns.get('window', [0, '2024-10'])[1])}) "
           f"had quartiles ×{ns.get('p25')} / ×{ns.get('p50')} / ×{ns.get('p75')}, so a single repo's shift is noisy.", ""]
    for name, gloss in [("Disclosed adopter", "high markers, bigger PRs"), ("Hidden adopter?", "few markers, but PRs grew: a lead to check, not a finding"),
                        ("Marker-only", "high markers, PR size flat"), ("Holdout", "few markers, PR size flat")]:
        md.append(f"- **{name}** ({gloss}, {len(q(name))}): {', '.join(q(name)) or '–'}")
    md += ["", "Markers measure **disclosure, not use**: autocomplete, chat-assisted edits and agents committing under a human's name "
           "leave no trace. *None yet* means none visible. Squash merges drop commit trailers, which is why the stage uses "
           "PRs or commits, whichever shows more."]
    return md


def _organic_md(con, out_dir: Path) -> list[str]:
    """Organic-growth event study (needs the re-counted LOC columns) + the outlier audit file."""
    from .organic import audit_md, headline_md, run
    series, onsets, _ = run(con)
    if not series:
        return []
    (out_dir / "loc_audit.md").write_text(audit_md(con, series, onsets))
    _organic_by_year_chart(series, out_dir / "organic_growth.png")
    return ["", "Narrative write-up of these results: [executive summary](executive_summary.md).", ""] + \
        headline_md(series, onsets) + [
        "", "![Organic growth per month by year](organic_growth.png)", "",
        "Four 2026 bulk commits were reviewed by hand: Appwrite's console rebuild and OpenBB V5 were written in "
        "the repo over months and landed in one commit, so they are kept and re-timed to the months the work was "
        "done; the VS Code Copilot and PostHog desktop-app imports are removed. Reasons per commit are in the audit.",
        "", f"Per-repo detail and everything removed: [LOC outlier audit](loc_audit.md) "
        f"({len(series)} repos measured).", ""]


def _organic_by_year_chart(series: dict, path: Path) -> None:
    """Pooled organic source and test lines added per month, averaged within each calendar year."""
    src: dict[int, float] = {}
    tst: dict[int, float] = {}
    mon: dict[int, set] = {}
    for s in series.values():
        for m, a, b in zip(s.months[1:], s.org_net_src[1:], s.org_net_test[1:]):
            src[m.year] = src.get(m.year, 0) + a
            tst[m.year] = tst.get(m.year, 0) + b
            mon.setdefault(m.year, set()).add(m.month)
    years = sorted(src)
    ys = np.array([src[y] / len(mon[y]) / 1e3 for y in years])
    yt = np.array([tst[y] / len(mon[y]) / 1e3 for y in years])
    base = float(np.mean([v for y, v in zip(years, ys) if y <= 2024]))
    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = np.arange(len(years))
    for off, vals, color, label in ((-0.2, ys, SERIES[0], "Source"), (0.2, yt, "#bdbdb5", "Tests")):
        bars = ax.bar(x + off, vals, 0.38, color=color, label=label)
        ax.bar_label(bars, labels=[f"{v:,.0f}" for v in vals], fontsize=8, color=MUTED, padding=2)
    ax.set_xticks(x, [str(y) + (f"\n(Jan–{date(2000, max(mon[y]), 1):%b})" if len(mon[y]) < 12 else "")
                      for y in years])
    ax.set_title(f"Organic source growth in {years[-1]} ran at {ys[-1] / base:.1f}× its 2021–24 pace",
                 loc="left", color=TEXT, fontsize=12, fontweight="bold")
    ax.set_ylabel("Net lines added per month (thousands)", color=MUTED)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for sp in ["top", "right", "left"]:
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    _save(fig, path)


def pilot_report(con, out: str | None = None) -> str:
    out_dir = Path(out) if out else ROOT / "reports" / "pilot"
    out_dir.mkdir(parents=True, exist_ok=True)
    n_repos = con.execute("SELECT count(DISTINCT repo) FROM repo_month").fetchone()[0]

    # Per-repo index vs 2021-2022 baseline, then median across repos (robust to giant repos).
    idx = con.execute(f"""
        WITH b AS (
          SELECT repo, avg(nonauto_prs_merged_est) bm, avg(commits) bc, avg(est_pr_lines_changed) bl, avg(prs_opened) bo
          FROM v_repo_month WHERE month BETWEEN DATE '{BASE_START}' AND DATE '{BASE_END}' GROUP BY repo
        )
        SELECT v.month,
          median(100.0 * v.nonauto_prs_merged_est / nullif(b.bm,0)) AS merged_idx,
          median(100.0 * v.prs_opened / nullif(b.bo,0)) AS opened_idx,
          median(100.0 * v.commits    / nullif(b.bc,0)) AS commits_idx,
          median(100.0 * v.est_pr_lines_changed / nullif(b.bl,0)) AS lines_idx,
          sum(v.prs_merged) AS merged_total, sum(v.commits) AS commits_total,
          count(*) AS repos
        FROM v_repo_month v JOIN b USING (repo) GROUP BY 1 ORDER BY 1
    """).fetchall()
    months = [r[0] for r in idx]
    cols = {k: np.array([np.nan if r[i] is None else r[i] for r in idx], dtype=float)
            for i, k in enumerate(["_", "merged", "opened", "commits", "lines"]) if k != "_"}

    fig, ax = plt.subplots(figsize=(10, 4.6))
    for (key, label), c in zip([("merged", "Non-automation merged PRs (est.)"), ("commits", "Commits (default branch)"),
                                ("lines", "Non-automation PR lines changed (est.)")], SERIES):
        ax.plot(months, cols[key], color=c, linewidth=2, label=label)
    ax.axhline(100, color=MUTED, linewidth=0.8)
    _style(ax, f"Change activity, median across {n_repos} large repos (2021–22 avg = 100)", "Index")
    ax.legend(frameon=False, fontsize=9, loc="upper left", bbox_to_anchor=(0, -0.08), ncol=3)
    _save(fig, out_dir / "activity_index.png")

    # AI-marker share over time.
    ai = con.execute("""
        SELECT month, sum(ai_prs_sample)::DOUBLE / sum(sample_prs) AS pr_share,
               sum(ai_commits_sample)::DOUBLE / sum(sample_commits) AS commit_share
        FROM repo_month GROUP BY 1 ORDER BY 1""").fetchall()
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot([r[0] for r in ai], [100 * (r[1] or 0) for r in ai], color=SERIES[0], linewidth=2, label="Merged PRs")
    ax.plot([r[0] for r in ai], [100 * (r[2] or 0) for r in ai], color=SERIES[1], linewidth=2, label="Commits")
    _style(ax, "Share of sampled work carrying a visible AI-agent marker", "% of sample")
    ax.legend(frameon=False, fontsize=9, loc="upper left", bbox_to_anchor=(0, -0.08), ncol=2)
    _save(fig, out_dir / "ai_share.png")

    # AI share by agent (PRs + commits pooled), top 5 agents.
    agents = [r[0] for r in con.execute("""
        SELECT ai_agent FROM (SELECT ai_agent FROM pr_sample WHERE is_ai UNION ALL
                              SELECT ai_agent FROM commit_sample WHERE is_ai)
        GROUP BY 1 ORDER BY count(*) DESC LIMIT 5""").fetchall()]
    if agents:
        fig, ax = plt.subplots(figsize=(10, 4.2))
        tot = dict(con.execute("""SELECT month, sum(sample_prs + sample_commits) FROM repo_month GROUP BY 1""").fetchall())
        for a, c in zip(agents, SERIES):
            rows = dict(con.execute("""
                SELECT month, count(*) FROM (SELECT month FROM pr_sample WHERE ai_agent = ? UNION ALL
                                             SELECT month FROM commit_sample WHERE ai_agent = ?) GROUP BY 1""",
                                    [a, a]).fetchall())
            ax.plot(months, [100 * rows.get(m, 0) / tot[m] if tot.get(m) else np.nan for m in months],
                    color=c, linewidth=2, label=a)
        _style(ax, "Visible AI markers by agent (PRs + commits sampled)", "% of sample")
        ax.legend(frameon=False, fontsize=9, loc="upper left", bbox_to_anchor=(0, -0.08), ncol=len(agents))
        _save(fig, out_dir / "ai_by_agent.png")

    # PR size over time.
    size = con.execute("""
        SELECT month, median(additions + deletions), quantile_cont(additions + deletions, 0.9)
        FROM pr_sample WHERE NOT is_automation GROUP BY 1 ORDER BY 1""").fetchall()
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot([r[0] for r in size], [r[1] for r in size], color=SERIES[0], linewidth=2, label="Median")
    ax.plot([r[0] for r in size], [r[2] for r in size], color=SERIES[2], linewidth=2, label="90th percentile")
    ax.set_yscale("log")
    _style(ax, "Lines changed per merged PR (non-automation, sampled)", "Lines (log scale)")
    ax.legend(frameon=False, fontsize=9, loc="upper left", bbox_to_anchor=(0, -0.08), ncol=2)
    _save(fig, out_dir / "pr_size.png")

    # Acceleration vs AI share, per repo.
    acc = con.execute("""
        SELECT repo, nonauto_merged_ratio, commit_ratio, lines_ratio, ai_pr_share_recent, ai_commit_share_recent,
               merged_recent, merged_base, merged_pr_ratio, automation_share_base
        FROM v_repo_acceleration ORDER BY nonauto_merged_ratio DESC NULLS LAST""").fetchall()
    pts = [(r[1], max(r[4] or 0, r[5] or 0)) for r in acc if r[1]]
    rho = float("nan")
    if len(pts) > 3:
        x, y = np.array(pts).T
        rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y))
        rho = float(np.corrcoef(rx, ry)[0, 1])
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.scatter(100 * y, x, s=40, color=SERIES[0], edgecolors="white", linewidths=1.5)
        for r in acc:
            if r[1] and (r[1] > 1.6 or max(r[4] or 0, r[5] or 0) > 0.15):
                ax.annotate(r[0].split("/")[1], (100 * max(r[4] or 0, r[5] or 0), r[1]), fontsize=7.5,
                            color=MUTED, xytext=(4, 2), textcoords="offset points")
        ax.axhline(1, color=MUTED, linewidth=0.8)
        ax.set_title(f"PR growth vs AI-marker share per repo (Spearman ρ = {rho:.2f})",
                     loc="left", color=TEXT, fontsize=11, fontweight="bold")
        ax.set_xlabel("AI-marked share of recent sample, % (max of PRs, commits)", color=MUTED)
        ax.set_ylabel("Non-automation merged PRs, last 6 mo ÷ same months 2 yrs earlier", color=MUTED)
        ax.grid(color=GRID, linewidth=0.8); ax.set_axisbelow(True)
        for s in ["top", "right"]:
            ax.spines[s].set_visible(False)
        _save(fig, out_dir / "acceleration_vs_ai.png")

    # Trend-break test on the median indices.
    gate = {k: _trend_excess(months, cols[k]) for k in ["merged", "commits", "lines"]}

    # Discovery tables for marker tuning.
    prefixes = con.execute("""
        SELECT split_part(head_ref, '/', 1) AS prefix, count(*) n, count(*) FILTER (is_ai) ai
        FROM pr_sample WHERE month >= DATE '2025-01-01' AND head_ref LIKE '%/%'
        GROUP BY 1 ORDER BY n DESC LIMIT 15""").fetchall()
    bots = con.execute("""
        SELECT author, count(*) n, count(*) FILTER (is_ai) FROM pr_sample WHERE author_type = 'Bot'
        GROUP BY 1 ORDER BY n DESC LIMIT 15""").fetchall()
    last = months[-1] if months else None

    def f(v, pct=False):
        if v is None or (isinstance(v, float) and np.isnan(v)):
            return "–"
        return f"{100 * v:.1f}%" if pct else f"{v:.2f}"

    md = [f"# Pilot: AI coding agents and change activity in {n_repos} large repos", "",
          f"Data through **{last:%b %Y}**. Exact monthly counts from GitHub search and commit history. "
          "Line counts and AI markers come from a sample of up to 50 merged PRs and 50 commits per repo-month. "
          "Indexed series are the **median across repos** of each repo's own value relative to its 2021–22 average, "
          "so a single giant repo cannot dominate.", "",
          "## Trend-break test (last 6 months vs the 2021–2024 trend + seasonality, extrapolated)", "",
          "| Series | Actual index | Trend index | Excess over trend |", "|---|---:|---:|---:|"]
    for k, label in [("merged", "Non-automation merged PRs (est.)"), ("commits", "Commits"), ("lines", "Non-automation PR lines changed (est.)")]:
        a, t = gate[k]
        md.append(f"| {label} | {a:.0f} | {t:.0f} | {100 * (a / t - 1):+.0f}% |")
    md[5:5] = _organic_md(con, out_dir)
    dr = _dose_response(con)
    c_un = con.execute(f"""WITH grp AS ({GROUP_SQL})
        SELECT median(additions + deletions) FILTER (year(month) = 2024), median(additions + deletions) FILTER (year(month) = 2026)
        FROM pr_sample JOIN grp USING (repo) WHERE grp.g LIKE 'C%' AND NOT is_automation AND NOT is_ai
          AND month(month) <= 9 AND year(month) IN (2024, 2026)""").fetchone()
    md += ["", "## Is AI the cause? Dose-response across repos", "",
           "Repos are grouped by their recent visible AI-marker share (max of PR and commit share, last 6 months). "
           "Each group is compared on the same calendar months (Jan–Sep) of 2024 and 2026, using non-automation PRs and commits only.", "",
           "| Group | Repos | Median PR lines 2024 → 2026 | Median commit lines 2024 → 2026 | Merged PRs × | Commits × | Repos with larger PRs | Members |",
           "|---|---:|---:|---:|---:|---:|---:|---|"]
    for g, n, p24, p26, c24, c26, mr, cr, up, members in dr:
        md.append(f"| {g} | {n} | {p24:.0f} → {p26:.0f} ({100 * (p26 / p24 - 1):+.0f}%) | "
                  f"{c24:.0f} → {c26:.0f} ({100 * (c26 / c24 - 1):+.0f}%) | {mr:.2f} | {cr:.2f} | {up}/{n} | {members} |")
    md += ["", "Read this as: if AI drove the change, the effect should grow with AI intensity (dose-response). "
           "Repos with near-zero markers still show some PR-size growth (unmarked AI use, or a general trend), "
           "so the gap between groups is the stronger evidence, not the absolute growth.",
           "", f"In group C, PRs **without** a visible marker also grew (median {c_un[0]:.0f} → {c_un[1]:.0f} lines), so the jump is repo-wide "
           "and not just the marked AI PRs entering the sample. That fits heavy unmarked AI use in those repos, "
           "but selection bias (see caveats) could also produce it."]
    md += _adoption_md(con)
    md += ["", f"Spearman correlation between per-repo non-automation merged-PR growth and recent AI-marker share: **ρ = {rho:.2f}**.", "",
           "![activity](activity_index.png)", "", "![ai share](ai_share.png)", "",
           "![ai by agent](ai_by_agent.png)", "", "![pr size](pr_size.png)", "",
           "![acceleration](acceleration_vs_ai.png)", "",
           "## Per-repo acceleration (last 6 months vs same months two years earlier)", "",
           "| Repo | Non-automation merged PRs × | All merged PRs × | Commits × | Lines × | AI PR share | AI commit share | Merged (recent / base) | Base automation |",
           "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in acc:
        md.append(f"| [{r[0]}](https://github.com/{r[0]}) | {f(r[1])} | {f(r[8])} | {f(r[2])} | {f(r[3])} | {f(r[4], True)} | "
                  f"{f(r[5], True)} | {r[6] or 0} / {r[7] or 0} | {f(r[9], True)}{' ⚠' if (r[9] or 0) > 0.5 else ''} |")
    orgs = con.execute("""
        SELECT org || CASE WHEN small_base_flag THEN ' ⚠' ELSE '' END, coalesce(name, org), website, nonauto_merged_ratio, lines_ratio, ai_share_recent, ai_velocity_score,
               left(coalesce(description, ''), 90)
        FROM org_acceleration ORDER BY ai_velocity_score DESC LIMIT 20""").fetchall()
    md += ["", "## Organizations ranked by AI velocity", "",
           "`ai_velocity_score` is the mean percentile rank of non-automation merged-PR growth, PR-lines growth and visible AI share. "
           "Org type (company vs foundation/community) comes from the org profile; check it before outreach.", "",
           "| Org | Name | Website | PRs × | Lines × | AI share | Score | Description |", "|---|---|---|---:|---:|---:|---:|---|"]
    for o, name, web, mr, lr, ai, sc, desc in orgs:
        md.append(f"| [{o}](https://github.com/{o.split()[0]}) | {name} | {web or ''} | {f(mr)} | {f(lr)} | {f(ai, True)} | {f(sc)} | {desc} |")
    md += ["", "⚠ = more than half the base-period PRs were automation (dependabot, renovate…); the non-automation columns fall back to all merged PRs and lines are omitted."]
    md += ["", "## Marker discovery (to tune `ai_markers.py`)", "", "Branch prefixes in merged PRs since 2025:", "",
           "| Prefix | PRs | AI-flagged |", "|---|---:|---:|"]
    md += [f"| `{p}/` | {n} | {a} |" for p, n, a in prefixes]
    md += ["", "Bot PR authors:", "", "| Bot | PRs | AI-flagged |", "|---|---:|---:|"]
    md += [f"| `{b}` | {n} | {a} |" for b, n, a in bots]
    md += ["", "## Caveats", "",
           "- Markers catch only AI use that leaves a trace (agent accounts, agent branch names, tool footers, "
           "co-author trailers). Most AI-assisted work leaves none, so the AI share is a **floor**.",
           "- Since the speed fix, PR text markers (e.g. the Claude Code footer) are checked on only 15 of the 50 sampled PRs per month "
           "(`pr_sample.body_checked`), so the **PR AI share is understated**. Commit share checks every sampled message and is the better gauge.",
           "- n8n's `codex/<version>` docs branches and any agent marker dated before the agent shipped are excluded from every AI share.",
           "- **Selection bias:** repos were chosen by today's stars. That favors projects whose popularity surged in the AI era "
           "(n8n, supabase, remotion) and can inflate both acceleration and the growth–AI correlation. Next step: a cohort chosen by 2021–22 PR activity.",
           "- The repos are top-starred, org-owned, PR-driven codebases created before 2021. That is a fixed cohort, "
           "not a random sample of GitHub.",
           "- Non-automation merged PRs = exact merged count × (1 − automation share of the 50-PR sample). Lines changed = median lines per sampled non-automation PR × non-automation merged PRs. The median resists vendored-dependency PRs of millions of lines.",
           "- Commits count only the default branch. Squash-merge repos record one commit per PR."]
    path = out_dir / "README.md"
    path.write_text("\n".join(md) + "\n")
    return str(path)
