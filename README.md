# ghx: how fast are large codebases growing and changing?

Tracks how fast large, widely used public GitHub codebases grow and change over
time: measured lines of code, exact default-branch churn, and merged-PR count ×
size. It also records how much of that work carries a visible AI-agent marker.
The results are published as an interactive static site in `site/`.

## Pipeline

```bash
uv sync
uv run ghx discover            # GitHub search sliced by star range, about 5k candidates
uv run ghx select --n 200      # top-n by stars among large (>=50 MB), PR-driven (>=3k merged), org-owned, pre-2021, one repo per org
uv run ghx crawl --from 2021-01  # exact monthly counts + 50 PR / 50 commit samples per repo-month (resumable)
uv run ghx loc                 # shallow-clone each repo, measure month-end LOC + exact churn, delete the clone
uv run ghx site                # site/data/data.json for the static explorer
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

## Static site (GitHub Pages)

`site/` is a self-contained static page: `index.html`, `app.js`, `style.css`,
`data/data.json` and ECharts from a CDN. Preview it locally:

```bash
uv run ghx site && python -m http.server -d site 8000   # http://localhost:8000
```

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
