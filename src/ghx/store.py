"""DuckDB data store: single source of truth for the schema."""

from __future__ import annotations

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "ghx.duckdb"
EXPORT_DIR = ROOT / "data" / "exports"

SCHEMA = """
CREATE TABLE IF NOT EXISTS repos (
    repo            TEXT PRIMARY KEY,   -- owner/name
    owner           TEXT,
    owner_type      TEXT,               -- Organization | User
    stars           INTEGER,
    disk_kb         BIGINT,
    language        TEXT,
    merged_prs_total INTEGER,
    created_at      TIMESTAMP,
    description     TEXT,
    selected        BOOLEAN DEFAULT FALSE,
    selected_reason TEXT,
    fetched_at      TIMESTAMP DEFAULT now()
);

-- Exact monthly totals from GitHub search/history counts + capped detail sample.
CREATE TABLE IF NOT EXISTS repo_month (
    repo              TEXT,
    month             DATE,
    prs_opened        INTEGER,   -- exact
    prs_merged        INTEGER,   -- exact
    commits           INTEGER,   -- exact, default branch
    sample_prs        INTEGER,   -- merged PRs sampled (<= 50)
    sample_additions  BIGINT,
    sample_deletions  BIGINT,
    sample_changed_files BIGINT,
    ai_prs_sample     INTEGER,
    bot_prs_sample    INTEGER,
    sample_commits    INTEGER,   -- commits sampled (<= 50)
    commit_additions  BIGINT,
    commit_deletions  BIGINT,
    ai_commits_sample INTEGER,
    source            TEXT DEFAULT 'graphql',
    ingested_at       TIMESTAMP DEFAULT now(),
    PRIMARY KEY (repo, month)
);

CREATE TABLE IF NOT EXISTS pr_sample (
    repo          TEXT,
    month         DATE,
    number        INTEGER,
    additions     INTEGER,
    deletions     INTEGER,
    changed_files INTEGER,
    head_ref      TEXT,
    author        TEXT,
    author_type   TEXT,
    is_ai         BOOLEAN,
    is_automation BOOLEAN,
    ai_kind       TEXT,
    ai_agent      TEXT,
    PRIMARY KEY (repo, number)
);
ALTER TABLE pr_sample ADD COLUMN IF NOT EXISTS body_checked BOOLEAN;

CREATE TABLE IF NOT EXISTS commit_sample (
    repo          TEXT,
    month         DATE,
    oid           TEXT,
    additions     INTEGER,
    deletions     INTEGER,
    author        TEXT,
    author_name   TEXT,
    is_ai         BOOLEAN,
    is_automation BOOLEAN,
    ai_kind       TEXT,
    ai_agent      TEXT,
    PRIMARY KEY (repo, oid)
);

-- Measured from shallow git clones (ghx loc): month-end codebase size and exact
-- default-branch churn. added/deleted = snapshot-to-snapshot diff (net of reverts);
-- gross_* = sum of every first-parent commit's diff in the month.
CREATE TABLE IF NOT EXISTS repo_loc_month (
    repo              TEXT,
    month             DATE,
    sha               TEXT,
    loc_all           BIGINT,    -- all text files, vendored/generated/lock excluded
    loc_code          BIGINT,    -- source-code extensions only
    added             BIGINT,
    deleted           BIGINT,
    added_code        BIGINT,
    deleted_code      BIGINT,
    gross_added       BIGINT,
    gross_deleted     BIGINT,
    gross_added_code  BIGINT,
    gross_deleted_code BIGINT,
    fp_commits        INTEGER,   -- first-parent commits on the default branch
    top_dirs          TEXT,      -- JSON [[dir, net_code, net_all], ...]: dirs driving the month's change
    PRIMARY KEY (repo, month)
);
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS top_dirs TEXT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS loc_test BIGINT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS added_test BIGINT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS deleted_test BIGINT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS gross_added_test BIGINT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS gross_deleted_test BIGINT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS excluded_lines BIGINT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS ai_commits INTEGER;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS ai_added BIGINT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS ai_deleted BIGINT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS ai_added_code BIGINT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS ai_deleted_code BIGINT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS ai_added_test BIGINT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS ai_by_agent TEXT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS bot_added_code BIGINT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS bot_deleted_code BIGINT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS max_commit_net BIGINT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS max_commit_sha TEXT;
ALTER TABLE repo_loc_month ADD COLUMN IF NOT EXISTS max_commit_test BIGINT;

-- Generated/vendored path rules applied per repo (.gitattributes linguist-* + repo-specific rules).
CREATE TABLE IF NOT EXISTS repo_loc_meta (
    repo            TEXT PRIMARY KEY,
    generated_globs TEXT,      -- JSON list of patterns marked generated/vendored
    measured_at     TIMESTAMP DEFAULT now()
);

-- LOC by top-two-level directory at the first and last measured snapshot (dirs >= 1k lines).
CREATE TABLE IF NOT EXISTS repo_loc_dir (
    repo           TEXT,
    dir            TEXT,
    loc_all_start  BIGINT,
    loc_code_start BIGINT,
    loc_all_end    BIGINT,
    loc_code_end   BIGINT,
    PRIMARY KEY (repo, dir)
);

CREATE TABLE IF NOT EXISTS orgs (
    login        TEXT PRIMARY KEY,
    name         TEXT,
    description  TEXT,
    website      TEXT,
    location     TEXT,
    email        TEXT,
    fetched_at   TIMESTAMP DEFAULT now()
);
"""

VIEWS = """
-- Robust estimates: automation share and median PR size come from the sample, so
-- vendored-dependency mega-PRs and dependabot/renovate floods don't distort trends.
CREATE OR REPLACE VIEW v_repo_month AS
WITH s AS (
  SELECT repo, month,
         avg(is_automation::INT) AS automation_share,
         median(additions + deletions) FILTER (NOT is_automation) AS median_nonauto_pr_lines
  FROM pr_sample GROUP BY 1, 2
)
SELECT rm.*,
       s.automation_share,
       s.median_nonauto_pr_lines,
       rm.prs_merged * (1 - coalesce(s.automation_share, 0)) AS nonauto_prs_merged_est,
       s.median_nonauto_pr_lines * rm.prs_merged * (1 - coalesce(s.automation_share, 0)) AS est_pr_lines_changed,
       CASE WHEN sample_prs > 0 THEN ai_prs_sample::DOUBLE / sample_prs END AS ai_pr_share,
       CASE WHEN sample_commits > 0 THEN ai_commits_sample::DOUBLE / sample_commits END AS ai_commit_share
FROM repo_month rm LEFT JOIN s USING (repo, month);

-- Per-repo acceleration: last 6 full months vs same calendar months 2 years earlier.
CREATE OR REPLACE VIEW v_repo_acceleration AS
WITH bounds AS (SELECT max(month) AS last_m FROM repo_month),
w AS (
  SELECT v.repo,
         CASE WHEN v.month >  b.last_m - INTERVAL 6 MONTH THEN 'recent'
              WHEN v.month >  b.last_m - INTERVAL 30 MONTH
               AND v.month <= b.last_m - INTERVAL 24 MONTH THEN 'base' END AS win,
         v.*
  FROM v_repo_month v, bounds b
)
-- Per-month averages, so a missing month in either window does not bias the ratio.
-- Repos whose base period was >50% automation get the all-PR ratio instead (small-base artifact).
, r AS (
SELECT repo,
  avg(prs_merged) FILTER (win='recent') / nullif(avg(prs_merged) FILTER (win='base'),0) AS merged_pr_ratio,
  avg(nonauto_prs_merged_est) FILTER (win='recent') / nullif(avg(nonauto_prs_merged_est) FILTER (win='base'),0) AS nonauto_merged_ratio,
  avg(commits)    FILTER (win='recent') / nullif(avg(commits)    FILTER (win='base'),0) AS commit_ratio,
  avg(est_pr_lines_changed) FILTER (win='recent') / nullif(avg(est_pr_lines_changed) FILTER (win='base'),0) AS lines_ratio,
  sum(ai_prs_sample) FILTER (win='recent')::DOUBLE / nullif(sum(sample_prs) FILTER (win='recent'),0) AS ai_pr_share_recent,
  sum(ai_commits_sample) FILTER (win='recent')::DOUBLE / nullif(sum(sample_commits) FILTER (win='recent'),0) AS ai_commit_share_recent,
  sum(prs_merged) FILTER (win='recent') AS merged_recent,
  sum(prs_merged) FILTER (win='base')   AS merged_base,
  avg(automation_share) FILTER (win='base') AS automation_share_base,
  count(*) FILTER (win='recent') AS months_recent,
  count(*) FILTER (win='base')   AS months_base
FROM w WHERE win IS NOT NULL GROUP BY repo
)
SELECT r.* REPLACE (
         CASE WHEN automation_share_base > 0.5 THEN merged_pr_ratio ELSE nonauto_merged_ratio END AS nonauto_merged_ratio,
         CASE WHEN automation_share_base > 0.5 THEN NULL ELSE lines_ratio END AS lines_ratio),
       coalesce(automation_share_base > 0.5, false) AS small_base_flag
FROM r;

-- Company targeting: per-org acceleration joined to org profile, with a rank-blended score.
CREATE OR REPLACE VIEW org_acceleration AS
WITH o AS (
  SELECT split_part(a.repo,'/',1) AS org,
         count(*) AS repos,
         median(nonauto_merged_ratio) AS nonauto_merged_ratio,
         median(commit_ratio) AS commit_ratio,
         median(lines_ratio)  AS lines_ratio,
         avg(greatest(coalesce(ai_pr_share_recent,0), coalesce(ai_commit_share_recent,0))) AS ai_share_recent,
         bool_or(small_base_flag) AS small_base_flag
  FROM v_repo_acceleration a GROUP BY 1
)
SELECT o.*, g.name, g.website, g.description, g.location,
       (percent_rank() OVER (ORDER BY nonauto_merged_ratio)
        + coalesce(percent_rank() OVER (ORDER BY lines_ratio NULLS FIRST), 0)
        + percent_rank() OVER (ORDER BY ai_share_recent)) / 3 AS ai_velocity_score
FROM o LEFT JOIN orgs g ON lower(g.login) = lower(o.org);
"""


def connect(path: Path = DB_PATH) -> duckdb.DuckDBPyConnection:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    con.execute(SCHEMA)
    con.execute(VIEWS)
    return con


def export(con: duckdb.DuckDBPyConnection) -> list[Path]:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    out = []
    for t in ["repos", "repo_month", "repo_loc_month", "repo_loc_dir", "pr_sample", "commit_sample", "orgs",
              "v_repo_acceleration", "org_acceleration"]:
        p = EXPORT_DIR / f"{t}.parquet"
        con.execute(f"COPY (SELECT * FROM {t}) TO '{p}' (FORMAT parquet, COMPRESSION zstd)")
        out.append(p)
    return out
