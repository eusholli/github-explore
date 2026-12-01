# ghx: how fast are large codebases growing and changing?

Tracks how fast large, widely used public GitHub codebases grow and change over
time: measured lines of code, exact default-branch churn, and merged-PR count ×
size. It also records how much of that work carries a visible AI-agent marker.
The results are published as an interactive static site in `site/`.

## Findings so far

150 of GitHub's largest organisation-owned codebases, Jan 2021 – Oct 2026. The
narrative write-up is the
**[executive summary](reports/pilot/executive_summary.md)** (also built into
the site as `summary.html`). Full tables are in the
[pilot report](reports/pilot/README.md).

- **Before AI, growth was steady.** Pooled organic source growth stayed
  between 0.6M and 0.75M lines a month every year from 2021 to 2024.
- **In 2026 it ran at about 4× that pace** (2.9M lines a month), with test
  code growing as fast as source. 118 of 150 repos have passed their AI onset.
- **Adopters grew faster than repos that hadn't adopted yet**, measured in the
  same calendar months. Organic source growth rose **+95** points of each repo's
  own 2021–24 monthly average (90% CI +62 … +163), and tests rose +234. About
  four in five adopters end up above their controls.
- **The effect is uneven.** Repos where agents are embedded in daily work show
  +492, against +79 to +118 for lighter use. Commercial product repos moved most
  and big-tech-maintained projects least.
- **Bulk commits need reviewing by hand.** Four 2026 commits of over 600K lines
  were checked one by one. Appwrite's console rebuild and OpenBB V5 were
  agent-heavy work done in the repo over months, then landed in one commit, so
  they are kept and re-timed to when the work was done. The VS Code Copilot and
  PostHog desktop-app imports are removed. Reasons are in
  [`loc_audit.md`](reports/pilot/loc_audit.md) and `SHIFT_OVERRIDES` in
  `src/ghx/organic.py`.

## Pipeline

```bash
uv sync
uv run ghx discover            # GitHub search sliced by star range, about 5k candidates
uv run ghx select --n 200      # top-n by stars among large (>=50 MB), PR-driven (>=3k merged), org-owned, pre-2021, one repo per org
uv run ghx crawl --from 2021-01  # exact monthly counts + 50 PR / 50 commit samples per repo-month (resumable)
uv run ghx loc                 # shallow-clone each repo, measure month-end LOC + exact churn, delete the clone
uv run ghx organic --profiles  # organic LOC + AI-onset event study -> reports/pilot/loc_audit.md
                               # (--profiles rebuilds data/shift_profiles.json from kept clones; needs `ghx loc --keep`)
uv run ghx site                # site/data/data.json + site/summary.html for the static explorer
uv run ghx orgs                # org profiles for company targeting
uv run ghx report              # reports/pilot/README.md + charts
uv run ghx export              # data/exports/*.parquet (committed; data/ghx.duckdb is gitignored)
```

Cost: one repo-month (opened count, merged count with 50 PR line stats,
commit count with 50 commits) is about **1 GraphQL point**. The limit is
5,000 points per hour, so about 70 repos × 70 months fits in an hour.

## Lines of code (`ghx loc`)

For each selected repo, `ghx loc` shallow-clones the default branch (history
since Oct 2020, no tags) into `data/clones/`, then does the following:

- Takes the last first-parent commit of every month.
- Counts lines at the Dec 2020 snapshot (a diff against the empty tree).
- Adds each month's snapshot-to-snapshot `git diff --numstat` to that count.
- Records gross churn: every first-parent commit's numstat, with merge commits
  diffed against their first parent.
- Records the top directories behind each month's change, so step changes can be
  explained (repo merges, vendored imports, codegen).

It deletes the clone when it finishes, so disk use peaks at a few repos. It skips
vendored and third-party trees, lock files, minified bundles, snapshots and
generated code (see `EXCLUDE_GLOBS` in `src/ghx/loc.py`). `loc_code` counts
source-code extensions only. `loc_all` counts all text. Pass `--keep` to keep
clones and `--redo` to re-measure.

## Organic growth (`ghx organic`)

Organic LOC splits code lines into test code (by path) and source, then removes
level shifts: single commits of at least 100K lines and 5% of the codebase,
which are usually imports, repo merges or code generation. A shift can be
overridden by its commit sha in `SHIFT_OVERRIDES`:

- `remove`: the default.
- `spread`: spread the shift evenly over a month range.
- `redate`: allocate the shift by the author months of the merged branch's
  commits, read from a kept clone into `data/shift_profiles.json`.

Totals are conserved, so only the timing changes. The event study then compares
each adopting repo, after its AI onset, with repos not yet adopted in the same
month.

AI line shares count disclosure, not use. A squash commit that quotes a
sub-PR's AI trailer tags every line in it as AI. A merge commit doesn't show
the markers on the branch it merges. Shift months are therefore left out of the
AI share.

## Static site (GitHub Pages)

`site/` is a self-contained static page: `index.html`, `app.js`, `style.css`,
`data/data.json` and ECharts from a CDN. `ghx site` also renders
`reports/pilot/executive_summary.md` into `site/summary.html`, which the header
links to; edit the markdown, not the HTML. The **Lines** filter includes
*Source (organic)* and *Tests (organic)*. Preview it locally:

```bash
uv run ghx site && python -m http.server -d site 8000   # http://localhost:8000
```

### Agent-readable output

Most AI agents and crawlers fetch pages without running JavaScript, so `ghx site`
also writes files that carry the same insights as plain text (module `ghx.agent`):

- `index.html`: the tiles, takeaways, notes, both repo tables and the adoption
  method are pre-rendered from the real JS (headless Chrome, default view;
  `ghx.prerender`). The JS overwrites them at runtime. The page also gets
  schema.org `Dataset` JSON-LD and links to the files below.
- `llms.txt`: the entry point for agents: the story, headline numbers, links, caveats.
- `summary.md`: the executive summary as markdown.
- `data/repos.csv` / `repos.json`: one row per repo, plain labelled columns. The
  medians of its `*_2024` / `*_2021_24` and `*_latest_year` columns reproduce the
  summary's typical-repo numbers.
- `data/README.md` / `schema.json`: a dictionary of every file and field.
- `robots.txt`, `sitemap.xml`: absolute URLs from `$GHX_SITE_URL` or `--base-url`.

`uv run ghx site --agent-only` rebuilds just these from the existing `site/`,
without touching `data.json`. Pre-rendering needs Chrome or Chromium (`$CHROME`
to point at it); without it, the previous pre-rendered text is kept.

To deploy, push to GitHub, then set Settings → Pages → Source to **GitHub
Actions**. `.github/workflows/pages.yml` publishes `site/` on every push to
`main` that touches it. On a free plan, Pages needs a public repo. The view
state (range, filters, highlighted repos) is kept in the URL hash, so links are
shareable.

## Why not GH Archive / all of GitHub?

- Probing GH Archive (Nov 2026) showed that GitHub trimmed event payloads
  in Oct 2025. PR events no longer carry additions/deletions, title or body,
  and push events no longer carry a commit count. Only `head.ref` survives as
  an AI signal.
- GH Archive capture is also erratic in 2026. Same-hour event counts range
  from 0 to 56k, against 130k–265k per hour in earlier years. Absolute totals
  from the archive (and from its BigQuery mirror) can't be compared across time.
- Most public repos are personal or toy projects. This tool targets large,
  real codebases instead.

## AI markers

`src/ghx/ai_markers.py`: agent bot accounts (Copilot, Devin, Codex, Jules…),
agent branch prefixes (`claude/`, `codex/`, `copilot/`, `cursor/`…), tool footers
and co-author trailers (`Generated with Claude Code`, `noreply@anthropic.com`,
`cursoragent@cursor.com`, `(aider)`). Dependabot, Renovate and similar bots are
tracked as automation, not AI. Markers undercount, so the AI share is a lower bound.
