# Large codebases in the age of coding agents: executive summary

*150 of GitHub's largest, most-used organisation-owned codebases, measured monthly from Jan 2021 to Oct 2026. Data as of 30 Nov 2026.*

## The short version

For four years, big established codebases grew at a steady pace. You could predict it from the year before. That changed in 2025, and sharply from February 2026, when coding agents moved from experiment to everyday use. Repos that adopted agents began growing and changing much faster than peers that had not yet adopted. Most of the extra activity takes the form of bigger changes, not more of them.

This is not one uniform shift. A few company-run product repos account for much of it, while foundations and big-tech-maintained projects have moved far less. Some of what we see should worry maintainers as much as it encourages them:

- There is much more code to review.
- Test code has grown twice as fast as source.
- Codebases are being added to far more than they are being rewritten.
- The usual ways of measuring all this, including whether AI was involved, are starting to break.

## Before AI (2021–2024): a predictable baseline

The typical repo in our set added about **2,100 lines of non-test source a month**, plus about 900 lines of tests. Across all 150 repos, organic source growth stayed between 0.6M and 0.75M lines a month in every year from 2021 to 2024. Pull requests got slowly more frequent: the median repo merged 69 a month in 2021 and 95 in 2024. Their size stayed in a band of roughly 220–320 lines.

Swings in a single repo were mostly noise. Across repos, a two-year change in average PR size ranged from ×0.74 to ×1.42 (middle half). The big jumps in codebase size were rare and easy to explain: a vendored library brought in, two repos merged, a code generator switched on. Over these four years we found exactly one commit marked as written by an AI agent.

![Organic source and test growth per month, all 150 repos, by year](organic_growth.png)

*For four years the pooled pace barely moved. It rose modestly in 2025 and broke away in 2026, with test code rising as fast as source.*

## After AI: what changed

**When.** The first repos began using agents steadily in March 2025. From February 2026 adoption accelerated, and by October 2026, 118 of the 150 repos had passed their onset: the month their default branch started carrying agent markers consistently.

**Activity: bigger changes, not just more of them.** Against each repo's own pre-AI trend, merged PRs are up about 16% and commits about 22%. The lines changed in those PRs are up about 150%. The median repo now merges 136 PRs a month, averaging about 380 lines each. In 2024 it merged 95, averaging about 220.

**Growth.** Across all repos, organic source growth went from roughly 0.65M lines a month before 2025 to **2.9M a month in 2026**. That is about four times the old pace, or three and a half times without PostHog, the largest single contributor. The typical repo now adds about 6,100 lines of source a month, three times its baseline.

To check that this isn't just a calendar-wide trend, we compared each adopter with repos that had **not yet adopted in the same month**. After onset, adopters' source growth rises by **+95 points of their own pre-AI monthly average** beyond what they were already doing. Test growth rises by +234 points of its own baseline. Four in five adopters end up above their controls. The gap opens over the quarter around onset and keeps widening for a year afterwards (+163 points at 12 months).

**Change in kind, not just in pace.** The most striking cases are not faster versions of old work. They are projects that would not have been attempted before:

- **Appwrite** rebuilt its whole web console and website in a new framework, on a branch that started almost empty, in nine months (Jan–Oct 2026). The branch has 3,575 commits; 577 carry an agent marker. The team writes that "a large share of the code in this repository was written with coding agents". The branch opens with a single 112K-line unmarked "POC" commit: a complete React app scaffold, not a copy of the old Svelte console. The company is now rewriting its PHP backend in Rust, and says "AI made a rewrite of this size possible" and that "a migration that would once have taken years is now measured in weeks".
- **OpenBB** rebuilt its data platform as V5 on a five-month branch (Apr–Sep 2026), mostly the work of one developer across about 114 sub-PRs. It landed as a single 605K-line commit. It dropped 16 data providers, added new government-data providers, and changed its licence. Claude and Copilot trailers appear throughout the squashed history.
- **VS Code** absorbed its Copilot extension (+661K lines, Apr 2026). That code had roughly doubled after being open-sourced in mid-2025, in a separate repo with 355 agent-marked commits.
- **PostHog** absorbed its agent desktop app (+618K lines, Aug 2026). The app had been built from scratch since Sep 2025.
- **PostHog's data connectors** show the other side: breadth instead of one big rewrite. Since June 2026 one engineer has made about 4,900 commits, roughly 27 a day, adding hundreds of SaaS import sources and tables to its data warehouse: about 1.6M lines of organic code. About 110 of those commits carry Claude trailers; the rest have no marker.

Whole-product rewrites and consolidations used to be multi-year projects. They now happen within a year, and they land as one enormous commit.

## Is every repo behaving the same? No.

**Spread.** Against its own 2021–24 average, the middle half of repos now grow source 1.3× to 6.2× as fast each month. 43% grow more than three times as fast, while 19% grow slower than they used to.

**Who.** Who runs the repo matters:

| Who runs the repo | Repos past onset | Of those, embedded | Extra source growth (median adopter) | Adopters above controls |
|---|---|---|---|---|
| Commercial product companies (PostHog, n8n, ClickHouse, Appwrite, Supabase…) | 55 of 61 | 15 | +136 pts | 81% |
| Community and foundation projects | 46 of 66 | 6 (33 still experimenting) | +96 pts | 68% |
| Big-tech-maintained projects (React, TensorFlow, PyTorch, Kotlin…) | 17 of 23 | 3 | +25 pts | 60% |

- **Commercial product companies** have gone furthest. Most of them use agents heavily rather than occasionally.
- **Community and foundation projects** are adopting more slowly and more tentatively.
- **Big-tech-maintained projects** mostly show adoption without a growth change: their markers appear, but their growth barely moves.

By language, Python adopters gained least (+46 points) against about +100 for TypeScript/JavaScript, but most language groups are too small to compare with confidence (Rust 6 repos, C/C++ 5).

**Depth matters more than the label.** Repos where agents are embedded in day-to-day work grow far faster after onset (+492 points) than repos still experimenting (+118) or adopting (+79). PR size behaves the same way: up 121% where at least 10% of PRs carry markers, against 43–50% where markers are rare. Embedded repos were already the fastest growers before onset, at about 22% a year against 10% for repos still experimenting, so what matters is how much their growth changed after onset, not how big they have become. The explorer's growth view (section 5) breaks every measure down by stage.

**Disclosure and behaviour don't always line up.** We grouped repos by two questions: do PRs carry agent markers, and did PR size change?

- **Disclosed adopters (62):** markers, and PRs grew.
- **Hidden adopters (35):** PRs grew but carry almost no markers, so agents may be in use without disclosure.
- **Marker-only (17):** markers appear but nothing changed. Examples are LLVM, PyTorch and CPython.
- **Holdouts (36):** neither. Examples are Rust, Django, Godot and TensorFlow.

**Concentration.** Growth is becoming more concentrated. The ten fastest-growing repos produced 36% of organic growth in 2021–24 and 50% in 2026. PostHog alone added 5.4M lines of organic source in 2026, about a fifth of the whole set's growth. The 24 embedded repos, 16% of the set, produced half of its 2026 organic source growth (39% without PostHog). The disclosed-AI share of added lines shows the same pattern: 1.8% for the median repo in October 2026, against 23% pooled.

## What may be a problem, or needs re-thinking

**There is much more code to review.** The typical repo merges more PRs than in 2024, and each is larger. Each repo's PR line volume in 2026 is a median **1.7× its 2024 level**, and a quarter of repos are above 3.5×. Pooled across all repos the rise is 1.4×. We have no data on how many people are reviewing, and none on whether review quality kept up. That is the first thing we would want to know.

**Test code has grown twice as fast as source.** For the typical repo, monthly source growth roughly tripled from the pre-AI baseline (2,100 → 6,100 lines). Test growth rose about six-fold (900 → 5,600). Repos now add about one line of test for every line of source; before, it was about 0.8 pooled and 0.6 for the median repo. This could mean better-tested software. It could also mean agent-generated test bulk that is slow to run, brittle, and costly to maintain. A qualitative sample of the new tests is needed to tell which.

**Code is being added far more than it is being replaced.** Before AI, about 23% of the lines a typical repo touched (added plus deleted) remained as net growth. In 2026 it is 46%. The extra output is mostly new code piling up, not old code being rewritten or removed. Every line has to be owned, secured, upgraded and understood. Codebases growing three to six times faster will face that bill later.

**Our own metrics nearly threw away the most important events.** Standard codebase-growth methods treat any huge single commit as a one-off import and remove it. Two of the four largest such commits in 2026, Appwrite's console and OpenBB V5, were in fact months of in-repo work. That work was agent-heavy and landed in one commit. We now keep them and spread them back over the months they were written. Measuring growth in the agent era needs to look at where code came from, not just how big the jump was.

**"AI share" figures measure disclosure, not use.** We found three ways the markers mislead:

- They **undercount**: autocomplete and unattributed agent work leave no trace. Commits can't be checked for agent use without a marker. Appwrite's 112K-line opening commit, for example, has none.
- **Squash commits over-count**: OpenBB's V5 squash quoted a handful of sub-PR trailers, which tagged all 706K of its lines as AI.
- **Merge commits under-count**: Appwrite's console branch has about 10% marked lines across 577 agent commits, but the merge that landed it showed 0.3%.

Any published "percent of code written by AI" figure, ours included, should be read as a disclosure rate.

**Causality is suggestive, not proven.** Adopters were already pulling slightly ahead of their peers in the year before onset (+34 points). Teams that adopt early may simply be the ones already shipping fastest. We subtract that pre-trend, and the effect survives other checks, but we cannot rule out selection.

**The open data sources are drying up.** GitHub's public event archive lost the fields needed for this work in October 2025, and its 2026 capture is erratic. Measuring the agent era now means cloning and crawling a curated set of repos directly. That is reliable but expensive, and it doesn't scale to "all of GitHub".

## What we would do next

- **Measure review and quality**, not just volume: time to review, reverts, follow-up fix PRs, and incidents in adopting versus non-adopting repos.
- **Audit the new tests**: sample agent-era test code for redundancy, flakiness and real coverage.
- **Make growth metrics provenance-aware by default**: classify bulk commits as import, branch merge or squash before deciding how to count them, and read AI markers from merged branches as well as the merge commit.
- **Talk to the hidden adopters**: the 35 repos whose PRs changed without markers will show how much agent use goes undisclosed.

---

### Appendix: key numbers

| Measure | Before (2021–24) | After (2026 / post-onset) |
|---|---|---|
| Median repo, source / test lines per month | 2,100 / 900 | 6,100 / 5,600 |
| Median repo, merged PRs per month / lines per PR | 95 / 220 (2024) | 136 / 380 |
| Repo's PR line volume vs 2024 (median; quartiles) | – | 1.7× (0.8× / 3.5×); pooled 1.4× |
| Net growth as share of lines touched (median repo) | 23% | 46% |
| Agent-marked work | 1 marked commit in four years | 13% of sampled PRs + commits (Oct 2026) |
| Repos past AI onset | – | 118 of 150 |
| Extra growth after onset vs not-yet-adopted peers (post − pre) | – | source +95, tests +234, churn +69 index pts |
| Adopters growing faster than controls | – | 81% |
| Pre-onset gap (selection) | +34 | – |
| Top-10 repos' share of organic source growth | 36% | 50% |

**Method in one paragraph.** We shallow-clone each repo and measure lines of code at every month end, excluding vendored, generated and lock files. We separate test code from source by path. "Organic" growth removes one-off bulk commits: at least 100K lines and 5% of the codebase in a single commit. The four largest AI-era cases were reviewed by hand: Appwrite and OpenBB were kept and re-timed, and the VS Code and PostHog imports were removed. Pull-request and commit activity come from GitHub's API: exact monthly counts plus samples of 50 PRs and 50 commits per repo-month. AI markers are agent bot accounts, agent branch names, and co-author or "generated with" trailers. A repo's onset is the first month its markers become sustained. The effect estimates are a staggered difference-in-differences: each adopter is compared with repos not yet adopted in the same calendar month, indexed to its own 2021–24 monthly mean. The company/community/big-tech grouping is our own manual classification. Full detail is in the [pilot report](README.md) and the [LOC outlier audit](loc_audit.md).

**Sources.**
- Appwrite blog posts on Console IV and the PHP→Rust rewrite; [appwrite/appwrite PR #14232](https://github.com/appwrite/appwrite/pull/14232).
- [VS Code PR #302778](https://github.com/microsoft/vscode/pull/302778) ("Ship Copilot as a built-in extension") and the archive notice on [microsoft/vscode-copilot-chat](https://github.com/microsoft/vscode-copilot-chat).
- [PostHog/code](https://github.com/PostHog/code) (archived Aug 2026) and [PostHog issue #131350](https://github.com/PostHog/posthog/issues/131350).
- [OpenBB PR #7489](https://github.com/OpenBB-finance/OpenBB/pull/7489) ("V5").
