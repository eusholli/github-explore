"""Candidate discovery and selection of large, widely used, actively developed repos."""

from __future__ import annotations

from datetime import date, timedelta

from .gh import GraphQL

STAR_SLICES = [
    "stars:>=100000", "stars:50000..99999", "stars:30000..49999", "stars:20000..29999",
    "stars:15000..19999", "stars:10000..14999", "stars:7000..9999", "stars:5000..6999",
]

Q = """
query($q: String!, $after: String) {
  {RATE}
  search(type: REPOSITORY, query: $q, first: 100, after: $after) {
    pageInfo { hasNextPage endCursor }
    nodes { ... on Repository {
      nameWithOwner owner { __typename login } stargazerCount diskUsage
      primaryLanguage { name } isFork isArchived isMirror createdAt description
      pullRequests(states: MERGED) { totalCount }
    } }
  }
}
"""

# Popular repos that are content/data rather than a software codebase.
EXCLUDE = {"iptv-org/iptv", "github/gitignore", "public-apis/public-apis", "EbookFoundation/free-programming-books",
           "TheAlgorithms/Python", "TheAlgorithms/Java", "jwasham/coding-interview-university", "kamranahmedse/developer-roadmap",
           "DefinitelyTyped/DefinitelyTyped", "Homebrew/homebrew-core", "Homebrew/homebrew-cask", "microsoft/winget-pkgs",
           "nixos/nixpkgs", "NixOS/nixpkgs", "conda-forge/staged-recipes", "flathub/flathub", "mdn/content",
           "github/docs", "MicrosoftDocs/azure-docs", "doocs/leetcode", "OI-wiki/OI-wiki"}

NON_CODE_LANGS = {None, "Markdown", "TeX", "HTML", "Jupyter Notebook", "CSS"}


def discover(gql: GraphQL, con, min_stars_slices: list[str] = STAR_SLICES) -> int:
    pushed = (date.today() - timedelta(days=60)).isoformat()
    n = 0
    for sl in min_stars_slices:
        q = f"{sl} fork:false archived:false pushed:>{pushed} sort:stars"
        after = None
        while True:
            d = gql.query(Q, {"q": q, "after": after})
            s = d["search"]
            rows = []
            for r in s["nodes"]:
                if not r or r.get("isMirror"):
                    continue
                rows.append((
                    r["nameWithOwner"], r["owner"]["login"], r["owner"]["__typename"],
                    r["stargazerCount"], r["diskUsage"],
                    (r.get("primaryLanguage") or {}).get("name"),
                    r["pullRequests"]["totalCount"], r["createdAt"], (r.get("description") or "")[:300],
                ))
            if rows:
                con.executemany(
                    """INSERT INTO repos (repo, owner, owner_type, stars, disk_kb, language,
                       merged_prs_total, created_at, description) VALUES (?,?,?,?,?,?,?,?,?)
                       ON CONFLICT (repo) DO UPDATE SET stars=excluded.stars, disk_kb=excluded.disk_kb,
                       merged_prs_total=excluded.merged_prs_total, fetched_at=now()""",
                    rows,
                )
            n += len(rows)
            print(f"[discover] {sl}: +{len(rows)} (total {n}, points used {gql.points_used})", flush=True)
            if not s["pageInfo"]["hasNextPage"]:
                break
            after = s["pageInfo"]["endCursor"]
    return n


def select(con, n: int, min_disk_mb: int = 50, min_merged_prs: int = 3000,
           created_before: str = "2021-01-01", orgs_only: bool = True, per_owner: int = 1) -> list[str]:
    """Pick the top-n repos by stars among large, PR-driven, org-owned codebases."""
    langs = ",".join(f"'{l}'" for l in NON_CODE_LANGS if l)
    excl = ",".join(f"'{r}'" for r in EXCLUDE)
    con.execute("UPDATE repos SET selected = FALSE, selected_reason = NULL")
    rows = con.execute(f"""
        WITH c AS (
          SELECT *, row_number() OVER (PARTITION BY owner ORDER BY merged_prs_total DESC) AS rk
          FROM repos
          WHERE disk_kb >= ? AND merged_prs_total >= ? AND created_at < ?::TIMESTAMP
            AND language IS NOT NULL AND language NOT IN ({langs})
            AND repo NOT IN ({excl})
            {"AND owner_type = 'Organization'" if orgs_only else ""}
        )
        SELECT repo FROM c WHERE rk <= ? ORDER BY stars DESC LIMIT ?
    """, [min_disk_mb * 1024, min_merged_prs, created_before, per_owner, n]).fetchall()
    picked = [r[0] for r in rows]
    con.executemany(
        "UPDATE repos SET selected = TRUE, selected_reason = 'top_stars_large_pr_driven' WHERE repo = ?",
        [(r,) for r in picked],
    )
    return picked
