"""AI-coding adoption per repo: onset, intensity, breadth, behavioural shift, stage.

Built from the PR and commit samples (non-automation rows only). Markers measure
*disclosed* AI use, so every repo also gets a behavioural signal (median PR size vs
its own 2024 baseline) that doesn't depend on disclosure.
"""

from __future__ import annotations

import math
import statistics as st
from datetime import date

AGENTS = ["claude", "codex", "copilot", "cursor", "gemini", "other"]
RECENT_MONTHS = 6
ONSET_WINDOW, ONSET_MIN_MARKERS, ONSET_MIN_SHARE = 3, 3, 0.01
# stage cutoffs on the recent-window marker share (Wilson lower bound) and distinct marked authors
STAGES = ["None yet", "Experimenting", "Adopting", "Embedded"]
ADOPTING_SHARE, ADOPTING_AUTHORS = 0.05, 5
EMBEDDED_SHARE, EMBEDDED_AUTHORS = 0.15, 10
# quadrants: "high markers" = adopting-level share; "shifted" = recent PRs >=1.5x the 2024 size.
# 1.5 sits above the 75th percentile of the same ratio measured 2022 -> 2024, before AI agents (null_shift).
QUAD_SHARE, QUAD_SIZE = 0.05, 1.5
Z90 = 1.645


def wilson(k: int, n: int, z: float = Z90) -> tuple[float | None, float | None]:
    if not n:
        return None, None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def _shift(m: date, k: int) -> date:
    y, mo = divmod(m.year * 12 + m.month - 1 + k, 12)
    return date(y, mo + 1, 1)


def compute(con, ms: list[date]) -> dict:
    """Per repo-month AI series + per-repo adoption summary + sample-wide aggregate, over months `ms`."""
    idx = {m: i for i, m in enumerate(ms)}
    n_m = len(ms)
    last = ms[-1]
    recent = [_shift(last, -k) for k in range(RECENT_MONTHS)]
    base = [_shift(m, -24) for m in recent]  # same calendar months two years earlier (pilot's window)
    from .ai_markers import AGENT_EARLIEST
    # an agent can't leave a marker before it shipped: enforce here too, so a fresh crawl can't reintroduce them
    AI = "(is_ai AND NOT (" + " OR ".join(f"(ai_agent = '{a}' AND month < DATE '{d}')" for a, d in AGENT_EARLIEST.items()) + "))"
    agent_case = "CASE WHEN ai_agent IN ('claude','codex','copilot','cursor','gemini') THEN ai_agent ELSE 'other' END"

    repos = [r for (r,) in con.execute("SELECT repo FROM repos WHERE selected ORDER BY stars DESC").fetchall()]
    blank = lambda: [0] * n_m  # noqa: E731
    S: dict[str, dict] = {r: {"pr_n": blank(), "pr_ai": blank(), "c_n": blank(), "c_ai": blank(),
                             **{a: blank() for a in AGENTS}} for r in repos}

    for table, nk, ak in (("pr_sample", "pr_n", "pr_ai"), ("commit_sample", "c_n", "c_ai")):
        for repo, m, n, k in con.execute(f"""
                SELECT repo, month, count(*), sum({AI}::INT)
                FROM {table} WHERE NOT is_automation GROUP BY 1, 2""").fetchall():
            if repo in S and m in idx:
                S[repo][nk][idx[m]] = int(n)
                S[repo][ak][idx[m]] = int(k)
    for repo, m, agent, k in con.execute(f"""
            SELECT repo, month, {agent_case}, count(*) FROM (
              SELECT repo, month, ai_agent FROM pr_sample WHERE {AI}
              UNION ALL SELECT repo, month, ai_agent FROM commit_sample WHERE {AI}) GROUP BY 1, 2, 3""").fetchall():
        if repo in S and m in idx:
            S[repo][agent][idx[m]] += int(k)

    # breadth: distinct humans behind marked work in the recent window (agent bot accounts count once)
    from .ai_markers import AI_AUTHORS
    breadth: dict[str, set] = {r: set() for r in repos}
    for repo, who in con.execute(f"""
            SELECT repo, author FROM pr_sample WHERE {AI} AND month >= ?
            UNION ALL SELECT repo, coalesce(author, author_name) FROM commit_sample WHERE {AI} AND month >= ?""",
                                 [min(recent), min(recent)]).fetchall():
        if repo in breadth and who:
            w = who.lower().removesuffix("[bot]")
            breadth[repo].add("agent:" + AI_AUTHORS[w] if w in AI_AUTHORS else w)

    # behaviour: pooled median non-automation PR size, recent vs base window
    sizes: dict[tuple, list] = {}
    null_win = [_shift(m, -48) for m in recent]  # same months four years earlier: pre-agent control
    for repo, m, lines in con.execute("""SELECT repo, month, additions + deletions FROM pr_sample
                                         WHERE NOT is_automation AND additions IS NOT NULL""").fetchall():
        win = "recent" if m in recent else "base" if m in base else "null" if m in null_win else None
        if win:
            sizes.setdefault((repo, win), []).append(lines)
    null_shift = sorted(st.median(sizes[(r, "base")]) / st.median(sizes[(r, "null")]) for r in repos
                        if sizes.get((r, "base")) and sizes.get((r, "null")) and st.median(sizes[(r, "null")]) > 0)

    out_series, summary = {}, {}
    for r in repos:
        s = S[r]
        mk = [s["pr_ai"][i] + s["c_ai"][i] for i in range(n_m)]
        nn = [s["pr_n"][i] + s["c_n"][i] for i in range(n_m)]
        onset = None
        for i in range(ONSET_WINDOW - 1, n_m):
            w = range(i - ONSET_WINDOW + 1, i + 1)
            k, n = sum(mk[j] for j in w), sum(nn[j] for j in w)
            if k >= ONSET_MIN_MARKERS and n and k / n >= ONSET_MIN_SHARE:
                onset = next(j for j in w if mk[j] > 0)
                break
        ri = [idx[m] for m in recent if m in idx]
        kp, np_ = sum(s["pr_ai"][i] for i in ri), sum(s["pr_n"][i] for i in ri)
        kc, nc = sum(s["c_ai"][i] for i in ri), sum(s["c_n"][i] for i in ri)
        sp, sc = (kp / np_ if np_ else 0), (kc / nc if nc else 0)
        k, n, src = (kp, np_, "PRs") if sp >= sc else (kc, nc, "commits")
        intensity = k / n if n else 0.0
        lo, hi = wilson(k, n)
        b = len(breadth[r])
        if onset is None:
            stage = 0
        elif (lo or 0) >= EMBEDDED_SHARE and b >= EMBEDDED_AUTHORS:
            stage = 3
        elif (lo or 0) >= ADOPTING_SHARE and b >= ADOPTING_AUTHORS:
            stage = 2
        else:
            stage = 1
        rs, bs = sizes.get((r, "recent")), sizes.get((r, "base"))
        size_shift = st.median(rs) / st.median(bs) if rs and bs and st.median(bs) > 0 else None
        hi_mark = intensity >= QUAD_SHARE
        shifted = size_shift is not None and size_shift >= QUAD_SIZE
        quadrant = ("Disclosed adopter" if hi_mark and shifted else "Marker-only" if hi_mark
                    else "Hidden adopter?" if shifted else "Holdout")
        agent_tot = {a: sum(s[a][i] for i in ri) for a in AGENTS}
        top = max(agent_tot, key=agent_tot.get) if any(agent_tot.values()) else None
        summary[r] = {
            "stage": stage, "onset": ms[onset].isoformat()[:7] if onset is not None else None,
            "tenure": (n_m - 1 - onset) if onset is not None else 0,
            "intensity": round(intensity, 4), "lo": round(lo or 0, 4), "hi": round(hi or 0, 4),
            "source": src, "pr_share": round(sp, 4), "commit_share": round(sc, 4), "n": n,
            "breadth": b, "size_shift": round(size_shift, 3) if size_shift else None,
            "size_recent": st.median(rs) if rs else None, "size_base": st.median(bs) if bs else None,
            "quadrant": quadrant, "top_agent": top, "agents": agent_tot,
        }
        out_series[r] = {k_: s[k_] for k_ in ("pr_n", "pr_ai", "c_n", "c_ai", *AGENTS)}

    # continuous progression score: stage + within-stage rank by (intensity lower bound, breadth, tenure)
    for stg in range(4):
        members = sorted((r for r in repos if summary[r]["stage"] == stg),
                         key=lambda r: (summary[r]["lo"], summary[r]["breadth"], summary[r]["tenure"]))
        for j, r in enumerate(members):
            summary[r]["score"] = round(stg + (j + 1) / (len(members) + 1), 3)

    # sample-wide aggregate
    agg = {"pr_share": [], "commit_share": [], **{a: [] for a in AGENTS}}
    for i in range(n_m):
        pn = sum(S[r]["pr_n"][i] for r in repos); pk = sum(S[r]["pr_ai"][i] for r in repos)
        cn = sum(S[r]["c_n"][i] for r in repos); ck = sum(S[r]["c_ai"][i] for r in repos)
        agg["pr_share"].append(round(pk / pn, 4) if pn else None)
        agg["commit_share"].append(round(ck / cn, 4) if cn else None)
        for a in AGENTS:
            agg[a].append(sum(S[r][a][i] for r in repos))
    agg["n"] = [sum(S[r]["pr_n"][i] + S[r]["c_n"][i] for r in repos) for i in range(n_m)]
    agg["adopters"] = [sum(1 for r in repos if summary[r]["onset"] and ms.index(date.fromisoformat(
        summary[r]["onset"] + "-01")) <= i) for i in range(n_m)]
    first = {}
    for a in AGENTS:
        cum = 0
        for i, v in enumerate(agg[a]):
            cum += v
            if cum >= ONSET_MIN_MARKERS:
                first[a] = ms[i].isoformat()[:7]
                break
    agg["agent_first"] = first

    # median repo's PR size, indexed to its own 2021-24 average (= 100)
    med = {r: [None] * n_m for r in repos}
    for repo, m, v in con.execute("""SELECT repo, month, median(additions + deletions) FROM pr_sample
                                     WHERE NOT is_automation GROUP BY 1, 2""").fetchall():
        if repo in med and m in idx:
            med[repo][idx[m]] = v
    idxd = []
    for r in repos:
        b = [v for i, v in enumerate(med[r]) if v is not None and ms[i].year <= 2024]
        bm = sum(b) / len(b) if b else None
        idxd.append([v / bm * 100 if v is not None and bm else None for v in med[r]])
    agg["size_index"] = [round(st.median(c), 1) if (c := [a[i] for a in idxd if a[i] is not None]) else None
                         for i in range(n_m)]

    return {
        "series": out_series, "summary": summary, "aggregate": agg,
        "params": {"recent": [min(recent).isoformat()[:7], last.isoformat()[:7]],
                   "base": [min(base).isoformat()[:7], max(base).isoformat()[:7]],
                   "onset": [ONSET_WINDOW, ONSET_MIN_MARKERS, ONSET_MIN_SHARE],
                   "stages": STAGES, "adopting": [ADOPTING_SHARE, ADOPTING_AUTHORS],
                   "embedded": [EMBEDDED_SHARE, EMBEDDED_AUTHORS], "quad": [QUAD_SHARE, QUAD_SIZE],
                   "agents": AGENTS,
                   "null_shift": {"window": [min(null_win).isoformat()[:7], max(base).isoformat()[:7]],
                                  **{f"p{int(p * 100)}": round(null_shift[int(p * (len(null_shift) - 1))], 2)
                                     for p in (0.25, 0.5, 0.75, 0.9)}} if null_shift else None},
    }
