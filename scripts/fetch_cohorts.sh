#!/usr/bin/env bash
# Fetch cohorts of 50 repos by star rank (51-100, 101-150, 151-200) and rebuild outputs.
# Re-runnable: crawl and loc resume. GHX_RESERVE keeps 1,000 GraphQL points/hour free for other use.
# Do not run `ghx discover` between cohorts: refreshed stars would reorder the ranks.
set -euo pipefail
cd "$(dirname "$0")/.."
export GHX_RESERVE="${GHX_RESERVE:-1000}"
END="${END:-2026-10}"
for N in ${COHORTS:-100 150 200}; do
  echo "=== cohort to $N: select ==="
  uv run ghx select --n "$N" > /dev/null
  uv run ghx crawl --from 2021-01 --to "$END" --workers 4
  uv run ghx crawl --from 2021-01 --to "$END" --workers 4   # retry pass for failed months
  uv run ghx loc --to "$END" --workers 2
  uv run ghx orgs
  uv run ghx site
  uv run ghx report > /dev/null
  uv run ghx export > /dev/null
  echo "=== cohort to $N done ==="
done
