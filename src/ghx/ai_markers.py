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
    (re.compile(r"generated (?:with|by) (?:github )?copilot", re.I), "copilot"),
]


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
            if b.startswith(prefix):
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
