# Data dictionary

Data for the [Codebase growth explorer](../index.html) and its [executive summary](../summary.md).
150 large, popular, organisation-owned GitHub repos, monthly from 2020-12 to 2026-10.
Generated 2026-12-01.

**Start with [`repos.csv`](repos.csv)** (or [`repos.json`](repos.json)): one row per repo with plain, labelled columns.
Use [`data.json`](data.json) for full monthly series. Machine-readable version of this page: [`schema.json`](schema.json).

## repos.csv / repos.json

| Column | Meaning |
|---|---|
| `repo` | owner/name on GitHub |
| `org` | Organisation name |
| `language` | Primary language (GitHub) |
| `stars` | GitHub stars when selected |
| `created` | Repo creation date |
| `description` | GitHub description |
| `note` | Why this repo's name or numbers need explaining: a GitHub rename (the old name redirects) or a codebase reset. Blank for most repos |
| `first_month` | First month of data (Dec 2020 = LOC baseline) |
| `last_month` | Last full month of data |
| `loc_code_first` | Code lines at first_month |
| `loc_code_last` | Code lines at last_month |
| `loc_all_last` | All-text lines at last_month |
| `org_src_last` | Organic source lines at last_month |
| `org_test_last` | Organic test lines at last_month |
| `org_src_per_mo_2021_24` | Mean monthly change in organic source lines, Jan 2021 - Dec 2024 (the pre-AI baseline) |
| `org_src_per_mo_latest_year` | Mean monthly change in organic source lines, 2026-01 to 2026-10 |
| `org_test_per_mo_2021_24` | Mean monthly change in organic test lines, Jan 2021 - Dec 2024 |
| `org_test_per_mo_latest_year` | Mean monthly change in organic test lines, 2026-01 to 2026-10 |
| `prs_merged_per_mo_2024` | Mean merged PRs per month in 2024 |
| `prs_merged_per_mo_latest_year` | Mean merged PRs per month, 2026-01 to 2026-10 |
| `pr_mean_lines_2024` | Average lines (added + deleted) per non-automation merged PR, mean of monthly sample means, 2024 |
| `pr_mean_lines_latest_year` | Same, 2026-01 to 2026-10 |
| `pr_median_lines_2024` | Mean of monthly median non-automation PR size, 2024 (medians are much smaller than means: PR sizes are right-skewed) |
| `pr_median_lines_latest_year` | Same, 2026-01 to 2026-10 |
| `step_change_months` | Months flagged as one-off step changes (see data/README.md, events) |
| `ai_stage` | Adoption stage name |
| `ai_onset` | Sustained AI onset month (blank = none visible) |
| `ai_tenure_months` | Months since onset |
| `ai_marker_share` | Recent marker share (lower bound on AI use) |
| `ai_marker_share_lo90` | 90% Wilson lower bound |
| `ai_marker_share_hi90` | 90% Wilson upper bound |
| `ai_marker_source` | PRs or commits |
| `ai_authors` | Distinct authors with marked work |
| `ai_top_agent` | Most-marked agent, recent window (blank = no markers in the recent window) |
| `ai_quadrant` | Disclosed-use vs PR-size quadrant |
| `pr_size_shift` | Median PR size in the recent window (last 6 months) / the same 6 months two years earlier. Note: a different window from pr_*_lines_* (calendar years) and from pr_size_x (last 12 months vs 2021) |
| `loc_x_end_vs_start` | From the explorer's growth table (default view: full range, code lines, step changes kept). Ratio, LOC at the last month / LOC at the first month of the range (Dec 2020). |
| `loc_pct_per_yr` | From the explorer's growth table (default view: full range, code lines, step changes kept). Compound annual LOC growth, %. |
| `churn_share_of_size_12mo_pct` | From the explorer's growth table (default view: full range, code lines, step changes kept). Trailing-12-month git churn as % of codebase size. Blank for a codebase reset (see note), where the tiny size makes the ratio meaningless. |
| `merged_prs_x` | From the explorer's growth table (default view: full range, code lines, step changes kept). Average month in the last 12 months / average month in 2021, raw monthly values; blank if the repo had fewer than 12 merged PRs in either window. Measures: merged PRs (non-automation). |
| `pr_size_x` | From the explorer's growth table (default view: full range, code lines, step changes kept). Average month in the last 12 months / average month in 2021, raw monthly values; blank if the repo had fewer than 12 merged PRs in either window. Measures: median PR size. |
| `pr_lines_x` | From the explorer's growth table (default view: full range, code lines, step changes kept). Average month in the last 12 months / average month in 2021, raw monthly values; blank if the repo had fewer than 12 merged PRs in either window. Measures: merged PRs x median PR size. |
| `git_churn_x` | From the explorer's growth table (default view: full range, code lines, step changes kept). Average month of exact git churn in the last 12 months / in 2021. |
| `growth_before_onset_pct_yr` | From the explorer's growth table (default view: full range, code lines, step changes kept). Annualised code growth in the window (up to 12 months) before AI onset, %. Blank if onset < 6 months ago or none. |
| `growth_after_onset_pct_yr` | From the explorer's growth table (default view: full range, code lines, step changes kept). Annualised code growth from onset to the end, %. |
| `growth_change_pts` | From the explorer's growth table (default view: full range, code lines, step changes kept). After minus before, percentage points. |

## Median repo by adoption stage

Medians of the repos.csv columns by `ai_stage` (the explorer's growth view, section 5, shows the same table).

| Median repo | Embedded (24) | Adopting (33) | Experimenting (61) | None yet (32) | All (150) | From repos.csv |
|---|---|---|---|---|---|---|
| Code growth after onset minus before, pts | +37.5 pts (24) | +18.4 pts (30) | +14.8 pts (47) | – | +21.1 pts (101) | `growth_change_pts` |
| Code growth before onset, % a year | 22.4% (24) | 15.1% (30) | 10.2% (47) | – | 15.1% (101) | `growth_before_onset_pct_yr` |
| Code growth after onset, % a year | 74.5% (24) | 35.2% (30) | 26.3% (47) | – | 37.2% (101) | `growth_after_onset_pct_yr` |
| Organic source lines added a month, Jan–Oct 2026 vs 2021–24 | ×6.38 (24) | ×2.32 (28) | ×2.70 (58) | ×2.30 (30) | ×2.76 (140) | `org_src_per_mo_latest_year` / `org_src_per_mo_2021_24`, both > 0 |
| Organic test lines added a month, Jan–Oct 2026 vs 2021–24 | ×11.36 (24) | ×4.35 (32) | ×3.55 (56) | ×2.60 (29) | ×4.38 (141) | `org_test_per_mo_latest_year` / `org_test_per_mo_2021_24`, both > 0 |
| Merged PRs a month, Jan–Oct 2026 vs 2024 | ×1.84 (24) | ×1.37 (33) | ×1.22 (61) | ×1.15 (32) | ×1.31 (150) | `prs_merged_per_mo_latest_year` / `prs_merged_per_mo_2024` |
| Median PR size, Jan–Oct 2026 vs 2024 | ×2.02 (24) | ×1.97 (33) | ×1.53 (61) | ×1.34 (32) | ×1.64 (150) | `pr_median_lines_latest_year` / `pr_median_lines_2024` |
| PR line volume (merged PRs × average PR size), Jan–Oct 2026 vs 2024 | ×3.40 (24) | ×1.98 (33) | ×1.74 (61) | ×1.21 (32) | ×1.77 (150) | merged-PR ratio × `pr_mean_lines_latest_year` / `pr_mean_lines_2024` |
| Merged PRs, last 12 months vs 2021 | ×1.90 (24) | ×1.61 (31) | ×1.74 (61) | ×1.18 (31) | ×1.67 (147) | `merged_prs_x` |
| Median PR size, last 12 months vs 2021 | ×1.63 (24) | ×1.98 (31) | ×1.65 (61) | ×1.18 (31) | ×1.63 (147) | `pr_size_x` |
| PR lines (merged PRs × median size), last 12 months vs 2021 | ×5.71 (24) | ×3.74 (31) | ×3.32 (61) | ×2.73 (31) | ×3.27 (147) | `pr_lines_x` |
| Git churn (lines added + deleted), last 12 months vs 2021 | ×4.69 (24) | ×2.32 (33) | ×2.28 (61) | ×1.61 (32) | ×2.35 (150) | `git_churn_x` |
| Lines changed in the last 12 months, % of codebase size | 78.0% (24) | 68.5% (32) | 48.0% (61) | 34.5% (32) | 57.0% (149) | `churn_share_of_size_12mo_pct` |
| Codebase size, Oct 2026 vs Dec 2020 | ×6.55 (24) | ×3.52 (32) | ×2.52 (61) | ×1.73 (32) | ×2.78 (149) | `loc_x_end_vs_start` |

The 24 Embedded repos (16% of the set) produced 50% of its organic source growth in Jan–Oct 2026 (39% without PostHog/posthog, the largest contributor): the sum of `org_src_per_mo_latest_year`.

This table is fixed to the default view (all repos, full range, code lines, step changes kept) and does not follow the controls above. Each cell is the median across the repos in that stage, with n (repos that have a value) in brackets. Ratios compare each repo with its own past before taking the median, so one large repo cannot dominate. The first block uses calendar windows, the same as the executive summary; the second uses the explorer's growth-table windows (last 12 months vs 2021), the same as the `*_x` columns in repos.csv. The two windows give different ratios by design. Adjacent stages, Adopting and Experimenting most often, are close on several measures and swap order depending on the window, so read the stages as a gradient from Embedded to None yet, not as a strict ranking. Before/after onset growth is blank for repos with no onset or an onset under 6 months ago; for repos with no visible AI, section 5 measures the same change around the median adopter onset. Lines changed as a share of size uses all code lines, so it can differ slightly from section 4's map. Stages measure disclosed agent use; "None yet" means none visible.

## data.json

Top-level keys:

| Key | Shape | Meaning |
|---|---|---|
| `generated` | ISO timestamp | When the file was built |
| `months` | `[str]`, 71 entries | `YYYY-MM`, index `m` used by every series. Index 0 (2020-12) is a lines-of-code baseline only: churn, net change and commit fields are null there and the PR crawl starts at index 1 |
| `fields` | `[str]` | Names of the per repo-month series, index `i` (table below) |
| `repos` | `[{repo, org, language, stars, description, created, ai_share, has_loc, reset, note}]` | Repo metadata, sorted by stars. `reset` = codebase reset (last code-line count below 10% of the repo's peak); `note` explains renames and resets |
| `series` | `{repo: [[value per month] per field]}` | `series[repo][i][m]` = field `fields[i]` in month `months[m]`. `null` = not measured |
| `events` | `{repo: [[m, net_lines, [[dir, lines_before, lines_after], ...]], ...]}` | Step changes: months whose net code change was >=5% of the codebase, >=20k lines and >=4x the typical month around them (repo merges, vendored imports, code generation), with the directories behind them |
| `dirs` | `{repo: [[dir, code_start, code_end, all_start, all_end], ...]}` | Top 15 directories by code lines, at the first and last month |
| `adoption` | object | AI-adoption measures (below) |

### Per repo-month fields (`fields`)

| i | Field | Unit | Meaning |
|---|---|---|---|
| 0 | `loc_code` | lines | Lines of source code at month end on the default branch (code file extensions only; vendored, generated, lock and minified files excluded). Exact, measured from git. |
| 1 | `loc_all` | lines | Lines of all text files at month end (code plus docs, JSON, YAML, test data), same exclusions. Exact. |
| 2 | `churn_code` | lines | Code lines added + deleted by all first-parent commits on the default branch in the month. Exact. |
| 3 | `churn_all` | lines | All-text lines added + deleted by first-parent commits in the month. Exact. |
| 4 | `net_code` | lines | Net code-line change, month-end snapshot vs previous month-end snapshot. Exact. |
| 5 | `fp_commits` | count | First-parent commits on the default branch in the month. Exact. |
| 6 | `prs_merged` | count | PRs merged in the month (GitHub search). Exact. |
| 7 | `prs_opened` | count | PRs opened in the month (GitHub search). Exact. |
| 8 | `prs_nonauto` | count | Merged PRs excluding automation (Dependabot, Renovate, other bots). Estimated: prs_merged x (1 - automation share in the sample). |
| 9 | `commits` | count | Commits in the month from the commit sample's search count. |
| 10 | `pr_med` | lines | Median size (additions + deletions) of non-automation merged PRs in the sample. Sampled: up to 50 PRs per repo-month. |
| 11 | `pr_p25` | lines | 25th percentile PR size, same sample. |
| 12 | `pr_p75` | lines | 75th percentile PR size, same sample. |
| 13 | `pr_mean` | lines | Mean PR size, same sample (right-skewed; prefer pr_med). |
| 14 | `pr_n` | count | Number of PRs in the size sample (max 50). |
| 15 | `automation` | share 0-1 | Share of sampled merged PRs authored by automation. |
| 16 | `ai_share` | share 0-1 | Share of sampled PRs or commits (whichever is higher) carrying a visible coding-agent marker. A lower bound on AI use: it measures disclosure. |
| 17 | `org_src` | lines | Organic non-test code lines: loc_code split by path into source vs tests, with one-off bulk imports (single commits of >=100k lines and >=5% of the codebase) removed, or re-timed where reviewed by hand. |
| 18 | `org_test` | lines | Organic test code lines (tests/, *_test.go, *.spec.ts ...), same treatment as org_src. |

### `adoption`

- `adoption.series[repo]`: monthly arrays aligned with `months`. `pr_n` / `c_n` = sampled non-automation PRs / commits; `pr_ai` / `c_ai` = how many of them carry a coding-agent marker; `claude`, `codex`, `copilot`, `cursor`, `gemini`, `other` = marked items per agent.
- `adoption.aggregate`: sample-wide monthly arrays: `pr_share`, `commit_share` (marked share), per-agent counts, `n` (sample size), `adopters` (repos past onset by that month), `size_index` (median repo's median PR size indexed to its own 2021-24 average = 100), and `agent_first` (month each agent's cumulative markers first reached 3).
- `adoption.params`: the rules used.
  - `recent` = ['2026-05', '2026-10']: window for current marker share and PR size. `base` = ['2024-05', '2024-10']: same months two years earlier.
  - `onset` = [3, 3, 0.01]: [window months, min marked items, min share] for sustained onset.
  - `stages` = ['None yet', 'Experimenting', 'Adopting', 'Embedded']. Adopting needs a Wilson lower bound >= 0.05 and >= 5 marked authors; Embedded >= 0.15 and >= 10.
  - `quad` = [0.05, 1.5]: quadrant cutoffs [marker share, PR-size ratio].
  - `null_shift` = {'window': ['2022-05', '2024-10'], 'p25': 0.74, 'p50': 1.06, 'p75': 1.42, 'p90': 2.27}: spread of the same PR-size ratio measured before agents existed, i.e. how much PR size moves with no AI.
- `adoption.summary[repo]`:

| Key | Meaning |
|---|---|
| `stage` | Adoption stage index into params.stages: 0 None yet, 1 Experimenting, 2 Adopting, 3 Embedded. |
| `onset` | YYYY-MM of sustained onset: first month of the first 3-month window with >=3 marked items and >=1% of the sample. null = no sustained visible use. |
| `tenure` | Months from onset to the last month of data. |
| `intensity` | Marker share over the recent window (params.recent), PRs or commits, whichever is higher. |
| `lo` | Lower bound of the 90% Wilson interval for intensity (used for stage cutoffs). |
| `hi` | Upper bound of the 90% Wilson interval for intensity. |
| `source` | Which sample intensity came from: 'PRs' or 'commits'. |
| `pr_share` | Marker share of sampled PRs, recent window. |
| `commit_share` | Marker share of sampled commits, recent window. |
| `n` | Sample size behind intensity. |
| `breadth` | Distinct authors with marked work. |
| `size_shift` | Median PR size in the recent window / median PR size in the same months two years earlier (params.base). |
| `size_recent` | Median PR size (lines), recent window. |
| `size_base` | Median PR size (lines), base window. |
| `quadrant` | 'Disclosed adopter' (intensity>=5% and size_shift>=1.5), 'Marker-only' (high markers only), 'Hidden adopter?' (PR size shifted, few markers), 'Holdout' (neither). |
| `top_agent` | Agent with the most markers in the recent window (claude, codex, copilot, cursor, gemini, other). |
| `agents` | Marked items per agent in the recent window. |
| `score` | Continuous progression score: stage + within-stage rank by (lo, breadth, tenure). Used to sort. |

## How to read the numbers

- **Markers measure disclosure, not use.** A coding-agent marker is an agent bot author, an agent branch prefix (`claude/`, `codex/`...) or a tool footer / co-author trailer. Autocomplete, chat-assisted coding and agent output committed under a human's name leave no trace. Every AI share is a lower bound.
- PR size is sampled (up to 50 PRs per repo-month); LOC and churn are exact, from git.
- The sample is popular, surviving, org-owned repos: not GitHub at large.
- Single-month LOC jumps are usually imports or merges, not organic growth. Check `events`, or use `org_src` / `org_test`.
- Repo names are the current GitHub names. Renamed repos (e.g. `OpenBB-finance/OpenBB` -> `openbq-org/OpenBB`, `mindsdb/mindsdb` -> `mindsdb/mindshub`) carry a `note`.
- A **codebase reset** (`reset` = true; currently `mindsdb/mindshub`, wiped to about 45 files in June 2026) keeps its raw LOC, churn and PR data. Its size-based ratios (`loc_x_end_vs_start`, `loc_pct_per_yr`, `churn_share_of_size_12mo_pct`, before/after growth) are blank, and it is left out of the explorer's LOC and churn medians.
