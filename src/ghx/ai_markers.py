"""Shared AI-authorship marker detector.

Markers only catch AI use that leaves a visible trace (agent bot accounts,
agent branch names, tool footers, co-author trailers). They undercount real
AI usage and are meant to validate cause and drive spot checks.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Agent accounts (GraphQL returns app logins without the "[bot]" suffix).
AI_AUTHORS: dict[str, str] = {
    "copilot": "copilot",
    "copilot-swe-agent": "copilot",
    "devin-ai-integration": "devin",
    "chatgpt-codex-connector": "codex",
    "codex": "codex",
    "cursor": "cursor",
    "cursoragent": "cursor",
    "claude": "claude",
    "google-labs-jules": "jules",
    "sweep-ai": "sweep",
    "openhands-agent": "openhands",
    "amazon-q-developer": "amazon-q",
    "codegen-sh": "codegen",
    "tembo-io": "tembo",
}

# Non-AI automation: excluded from "human" counts, never counted as AI.
# Mirror/import bots carry human-written code from internal monorepos: count as human work.
MIRROR_AUTHORS = {"copybara-service", "facebook-github-bot", "pytorchmergebot", "k8s-infra-cherrypick-robot"}

AUTOMATION_AUTHORS = {
    "dependabot", "dependabot-preview", "renovate", "renovate-bot", "github-actions",
    "mergify", "pre-commit-ci", "k8s-ci-robot", "netlify",
    "vercel", "allcontributors", "imgbot", "snyk-bot", "greenkeeper",
    # dependency rollers and backport/cherry-pick bots: tiny or duplicated PRs
    "engine-flutter-autoroll", "skia-flutter-autoroll", "fuchsia-flutter-autoroll",
    "miss-islington", "pytorchbot", "auto-submit",
}


def is_automation_login(login: str) -> bool:
    return login in AUTOMATION_AUTHORS or "autoroll" in login or login.endswith("-bot") or login.endswith("-robot")

AI_BRANCH_PREFIXES: dict[str, str] = {
    "claude/": "claude",
    "codex/": "codex",
    "copilot/": "copilot",
    "cursor/": "cursor",
    "devin/": "devin",
    "jules/": "jules",
    "openhands/": "openhands",
    "sweep/": "sweep",
    "codegen-bot/": "codegen",
}

# Text found in PR bodies or commit messages.
AI_TEXT_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"generated with \[?claude code", re.I), "claude"),
    (re.compile(r"co-authored-by:\s*claude", re.I), "claude"),
    (re.compile(r"noreply@anthropic\.com", re.I), "claude"),
    (re.compile(r"claude\.ai/code", re.I), "claude"),
    (re.compile(r"chatgpt\.com/codex", re.I), "codex"),
    (re.compile(r"co-authored-by:\s*copilot", re.I), "copilot"),
    (re.compile(r"co-authored-by:\s*cursor", re.I), "cursor"),
    (re.compile(r"cursoragent@cursor\.com", re.I), "cursor"),
    (re.compile(r"cursor\.com/(agents|background-agent)", re.I), "cursor"),
    (re.compile(r"app\.devin\.ai", re.I), "devin"),
    (re.compile(r"jules\.google", re.I), "jules"),
    (re.compile(r"co-authored-by:\s*openhands", re.I), "openhands"),
    (re.compile(r"co-authored-by:\s*aider", re.I), "aider"),
    (re.compile(r"co-authored-by:\s*gemini", re.I), "gemini"),
]

# Branch names that look like agent prefixes but aren't (n8n's "codex" node-docs release branches).
NOT_AI_BRANCH = re.compile(r"^codex/\d")

# Markers dated before the agent shipped are name collisions, not AI (OpenAI Codex CLI: Apr 2025).
AGENT_EARLIEST: dict[str, str] = {"codex": "2025-04-01"}


@dataclass(frozen=True)
class Marker:
    is_ai: bool
    is_automation: bool
    kind: str | None  # author | branch | text
    agent: str | None


NONE = Marker(False, False, None, None)


def _norm_login(login: str | None) -> str:
    return (login or "").lower().removesuffix("[bot]")


def detect(
    author: str | None = None,
    author_type: str | None = None,
    branch: str | None = None,
    text: str | None = None,
    author_name: str | None = None,
) -> Marker:
    login = _norm_login(author)
    if login in AI_AUTHORS:
        return Marker(True, False, "author", AI_AUTHORS[login])
    if author_name and author_name.strip().endswith("(aider)"):
        return Marker(True, False, "author", "aider")
    if branch:
        b = branch.lower()
        for prefix, agent in AI_BRANCH_PREFIXES.items():
            if b.startswith(prefix) and not NOT_AI_BRANCH.match(b):
                return Marker(True, False, "branch", agent)
    if text:
        for pat, agent in AI_TEXT_PATTERNS:
            if pat.search(text):
                return Marker(True, False, "text", agent)
    if login in MIRROR_AUTHORS:
        return NONE
    automation = is_automation_login(login) or (author_type == "Bot" and login not in AI_AUTHORS)
    if automation:
        return Marker(False, True, "author", None)
    return NONE


def reclassify_ai(con, gql, batch: int = 40) -> dict[str, int]:
    """Re-detect stored rows whose marker depends on rules that changed (Copilot text markers,
    codex/<version> branches). Bodies and messages aren't stored, so those rows are re-fetched."""
    prs = con.execute(r"""SELECT repo, number FROM pr_sample
        WHERE (ai_agent = 'copilot' AND ai_kind = 'text')
           OR (ai_kind = 'branch' AND regexp_matches(lower(head_ref), '^codex/\d'))
        ORDER BY repo, number""").fetchall()
    cms = con.execute("""SELECT repo, oid FROM commit_sample
        WHERE ai_agent = 'copilot' AND ai_kind = 'text' ORDER BY repo, oid""").fetchall()
    changed = {"prs": 0, "commits": 0}
    touched: set[tuple] = set()

    def chunks(rows):
        by: dict[str, list] = {}
        for repo, key in rows:
            by.setdefault(repo, []).append(key)
        for repo, keys in by.items():
            for i in range(0, len(keys), batch):
                yield repo, keys[i:i + batch]

    for repo, nums in chunks(prs):
        owner, name = repo.split("/", 1)
        q = "query { {RATE} r: repository(owner: \"%s\", name: \"%s\") { %s } }" % (owner, name, " ".join(
            f"p{n}: pullRequest(number: {n}) {{ body headRefName author {{ login __typename }} }}" for n in nums))
        r = (gql.query(q).get("r") or {})
        for n in nums:
            p = r.get(f"p{n}")
            if not p:
                continue
            a = p.get("author") or {}
            mk = detect(a.get("login"), a.get("__typename"), p.get("headRefName"), p.get("body"))
            n_up = con.execute("""UPDATE pr_sample SET is_ai = ?, is_automation = ?, ai_kind = ?, ai_agent = ?,
                    body_checked = TRUE
                WHERE repo = ? AND number = ? AND (is_ai IS DISTINCT FROM ? OR ai_kind IS DISTINCT FROM ?)
                RETURNING month""", [mk.is_ai, mk.is_automation, mk.kind, mk.agent, repo, n, mk.is_ai, mk.kind]).fetchall()
            changed["prs"] += len(n_up)
            touched.update((repo, m) for (m,) in n_up)

    for repo, oids in chunks(cms):
        owner, name = repo.split("/", 1)
        q = "query { {RATE} r: repository(owner: \"%s\", name: \"%s\") { %s } }" % (owner, name, " ".join(
            f'c{i}: object(oid: "{o}") {{ ... on Commit {{ message author {{ name email user {{ login }} }} }} }}'
            for i, o in enumerate(oids)))
        r = (gql.query(q).get("r") or {})
        for i, o in enumerate(oids):
            c = r.get(f"c{i}")
            if not c:
                continue
            au = c.get("author") or {}
            mk = detect((au.get("user") or {}).get("login"), None, None,
                        (c.get("message") or "") + "\n" + (au.get("email") or ""), au.get("name"))
            n_up = con.execute("""UPDATE commit_sample SET is_ai = ?, is_automation = ?, ai_kind = ?, ai_agent = ?
                WHERE repo = ? AND oid = ? AND (is_ai IS DISTINCT FROM ? OR ai_kind IS DISTINCT FROM ?)
                RETURNING month""", [mk.is_ai, mk.is_automation, mk.kind, mk.agent, repo, o, mk.is_ai, mk.kind]).fetchall()
            changed["commits"] += len(n_up)
            touched.update((repo, m) for (m,) in n_up)

    # an agent can't leave a marker before it existed (n8n's 2021-22 "codex/" docs branches)
    for table in ("pr_sample", "commit_sample"):
        for agent, first in AGENT_EARLIEST.items():
            rows = con.execute(f"""UPDATE {table} SET is_ai = FALSE, ai_kind = 'prelaunch'
                WHERE is_ai AND ai_agent = ? AND month < ?::DATE RETURNING repo, month""", [agent, first]).fetchall()
            changed["prs" if table == "pr_sample" else "commits"] += len(rows)
            touched.update(rows)

    # keep repo_month's AI counts in step with the samples
    con.execute("""UPDATE repo_month rm SET
            ai_prs_sample = coalesce((SELECT sum(is_ai::INT) FROM pr_sample p WHERE p.repo = rm.repo AND p.month = rm.month), 0),
            ai_commits_sample = coalesce((SELECT sum(is_ai::INT) FROM commit_sample c WHERE c.repo = rm.repo AND c.month = rm.month), 0)""")
    changed["repo_months"] = len(touched)
    changed["candidates"] = len(prs) + len(cms)
    return changed


def reclassify_automation(con) -> int:
    """Re-apply the automation rules to stored samples (bodies aren't stored, so AI flags are kept)."""
    n = 0
    for table in ("pr_sample", "commit_sample"):
        rows = con.execute(f"SELECT DISTINCT author FROM {table} WHERE NOT is_ai AND NOT is_automation "
                           "AND author IS NOT NULL").fetchall()
        hit = [a for (a,) in rows if a.lower() not in MIRROR_AUTHORS and is_automation_login(a.lower())]
        if hit:
            n += con.execute(f"UPDATE {table} SET is_automation = TRUE WHERE NOT is_ai AND list_contains(?, author)",
                             [hit]).fetchone()[0]
    return n
