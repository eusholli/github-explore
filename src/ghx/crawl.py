"""Monthly crawl: exact PR/commit counts plus a capped detail sample per repo-month.

One repo-month costs about 1 GraphQL point. Several months are batched per request with
aliases. Months already present in repo_month are skipped, so the crawl resumes
where it stopped.
"""

from __future__ import annotations

import calendar
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date

from . import ai_markers
from .gh import GraphQL

SAMPLE = 50
BODY_SAMPLE = 15  # PR bodies are the expensive part of the response


def months(start: str, end: str) -> list[date]:
    y, m = map(int, start.split("-"))
    ey, em = map(int, end.split("-"))
    out = []
    while (y, m) <= (ey, em):
        out.append(date(y, m, 1))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def last_full_month() -> str:
    t = date.today()
    y, m = (t.year, t.month - 1) if t.month > 1 else (t.year - 1, 12)
    return f"{y:04d}-{m:02d}"


def _month_end(d: date) -> date:
    return date(d.year, d.month, calendar.monthrange(d.year, d.month)[1])


def _next_month(d: date) -> date:
    return date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def build_query(repo: str, ms: list[date]) -> str:
    owner, name = repo.split("/", 1)
    parts = ["{RATE}"]
    hist = []
    for i, d in enumerate(ms):
        rng = f"{d.isoformat()}..{_month_end(d).isoformat()}"
        parts.append(f'o{i}: search(type: ISSUE, first: 0, query: "repo:{repo} is:pr created:{rng}") {{ issueCount }}')
        parts.append(
            f'm{i}: search(type: ISSUE, first: {SAMPLE}, query: "repo:{repo} is:pr is:merged merged:{rng}") {{ issueCount '
            "nodes { ... on PullRequest { number additions deletions changedFiles headRefName "
            "author { login __typename } } } }"
        )
        parts.append(
            f'b{i}: search(type: ISSUE, first: {BODY_SAMPLE}, query: "repo:{repo} is:pr is:merged merged:{rng}") {{ '
            "nodes { ... on PullRequest { number body } } }"
        )
        hist.append(
            f'h{i}: history(first: {SAMPLE}, since: "{d.isoformat()}T00:00:00Z", until: "{_next_month(d).isoformat()}T00:00:00Z") '
            "{ totalCount nodes { oid additions deletions message author { name email user { login } } } }"
        )
    parts.append(
        f'r: repository(owner: "{owner}", name: "{name}") {{ defaultBranchRef {{ target {{ ... on Commit {{ '
        + " ".join(hist) + " } } } }"
    )
    return "query { " + "\n".join(parts) + " }"


def fetch(gql: GraphQL, repo: str, ms: list[date]) -> list[dict]:
    d = gql.query(build_query(repo, ms))
    target = (((d.get("r") or {}).get("defaultBranchRef") or {}).get("target")) or {}
    out = []
    for i, m in enumerate(ms):
        o, mg, h = d.get(f"o{i}"), d.get(f"m{i}"), target.get(f"h{i}")
        if o is None or mg is None or h is None:
            continue  # partial failure: leave the month for the next run
        prs, commits = [], []
        bodies = {p["number"]: p.get("body") for p in ((d.get(f"b{i}") or {}).get("nodes") or []) if p}
        for p in mg["nodes"]:
            if not p:
                continue
            a = p.get("author") or {}
            mk = ai_markers.detect(a.get("login"), a.get("__typename"), p.get("headRefName"), bodies.get(p["number"]))
            prs.append((repo, m, p["number"], p["additions"], p["deletions"], p["changedFiles"],
                        p.get("headRefName"), a.get("login"), a.get("__typename"),
                        mk.is_ai, mk.is_automation, mk.kind, mk.agent, p["number"] in bodies))
        for c in h["nodes"]:
            au = c.get("author") or {}
            login = (au.get("user") or {}).get("login")
            mk = ai_markers.detect(login, None, None,
                                   (c.get("message") or "") + "\n" + (au.get("email") or ""), au.get("name"))
            commits.append((repo, m, c["oid"], c.get("additions"), c.get("deletions"), login, au.get("name"),
                            mk.is_ai, mk.is_automation, mk.kind, mk.agent))
        out.append({"repo": repo, "month": m, "opened": o["issueCount"], "merged": mg["issueCount"],
                    "commits": h["totalCount"], "prs": prs, "commit_rows": commits})
    return out


def save(con, res: dict) -> None:
    prs, cs = res["prs"], res["commit_rows"]
    con.execute("BEGIN")
    try:
        if prs:
            con.executemany("""INSERT OR REPLACE INTO pr_sample (repo, month, number, additions, deletions, changed_files,
                head_ref, author, author_type, is_ai, is_automation, ai_kind, ai_agent, body_checked)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", prs)
        if cs:
            con.executemany("INSERT OR REPLACE INTO commit_sample VALUES (?,?,?,?,?,?,?,?,?,?,?)", cs)
        con.execute(
            """INSERT OR REPLACE INTO repo_month (repo, month, prs_opened, prs_merged, commits,
               sample_prs, sample_additions, sample_deletions, sample_changed_files, ai_prs_sample, bot_prs_sample,
               sample_commits, commit_additions, commit_deletions, ai_commits_sample)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            [res["repo"], res["month"], res["opened"], res["merged"], res["commits"],
             len(prs), sum(p[3] or 0 for p in prs), sum(p[4] or 0 for p in prs), sum(p[5] or 0 for p in prs),
             sum(p[9] for p in prs), sum(p[10] for p in prs),
             len(cs), sum(c[3] or 0 for c in cs), sum(c[4] or 0 for c in cs), sum(c[7] for c in cs)],
        )
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise


def crawl(gql: GraphQL, con, repos: list[str], start: str, end: str, batch: int = 1, workers: int = 4) -> None:
    all_ms = months(start, end)
    done = set(con.execute("SELECT repo, month FROM repo_month").fetchall())
    jobs = []
    for repo in repos:
        todo = [m for m in all_ms if (repo, m) not in done]
        for i in range(0, len(todo), batch):
            jobs.append((repo, todo[i:i + batch]))
    print(f"[crawl] {len(repos)} repos, {len(jobs)} requests to make", flush=True)
    ok = fail = 0
    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(fetch, gql, r, ms): (r, ms) for r, ms in jobs}
        for n, f in enumerate(as_completed(futs), 1):
            r, ms = futs[f]
            try:
                for res in f.result():
                    save(con, res)
                    ok += 1
            except Exception as e:  # keep going; month is retried next run
                fail += 1
                print(f"[crawl] FAIL {r} {ms[0]}: {str(e)[:200]}", flush=True)
            if n % 25 == 0:
                print(f"[crawl] {n}/{len(jobs)} requests, {ok} repo-months saved, {fail} failed, "
                      f"points used {gql.points_used}, remaining {gql.remaining}", flush=True)
    print(f"[crawl] done: {ok} repo-months saved, {fail} failed requests", flush=True)
