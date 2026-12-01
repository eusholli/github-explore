# Pilot: AI coding agents and change activity in 150 large repos

Data through **Oct 2026**. Exact monthly counts from GitHub search and commit history. Line counts and AI markers come from a sample of up to 50 merged PRs and 50 commits per repo-month. Indexed series are the **median across repos** of each repo's own value relative to its 2021–22 average, so a single giant repo cannot dominate.

## Trend-break test (last 6 months vs the 2021–2024 trend + seasonality, extrapolated)

Narrative write-up of these results: [executive summary](executive_summary.md).


## Organic growth after AI onset (staggered event study)

Each adopting repo's months after its AI onset are compared with repos that had **not yet adopted in the same calendar month**, so industry-wide trends cancel out. Outcomes are indexed to each repo's own 2021–2024 monthly mean (= 100). Generated/vendored code is excluded, one-off imports/merges/deletions are removed, and tests are reported separately. Adopters need ≥4 post-onset months; a month needs ≥8 not-yet-adopted repos.

| Outcome | Repos | Post-onset effect (index pts) | Pre-onset (placebo) | **Effect beyond pre-trend** (post − pre, 90% CI) | Repos above controls |
|---|---:|---:|---:|---:|---:|
| Organic net non-test code lines / month | 109 | +125 (+103 … +206) | +34 (+16 … +48) | **+95** (+62 … +163) | 81% |
| Organic net test code lines / month | 110 | +257 (+187 … +453) | +28 (+15 … +43) | **+234** (+187 … +391) | 82% |
| Gross code churn (added + deleted) / month | 113 | +95 (+70 … +124) | +16 (+9 … +40) | **+69** (+53 … +98) | 81% |

Effect = repo's index minus the median index of not-yet-adopted repos in the same month, averaged over its post-onset months. The pre-onset column is the same calculation over the 12 months before onset: it is not zero (adopters were already pulling ahead slightly), so the headline is each repo's post-onset effect minus its own pre-onset effect.

**Event-time profile** (median effect by months since onset). A jump at 0 means a change at onset, while a steady ramp from −12 would mean selection:

| Outcome | -12 | -9 | -6 | -3 | -1 | 0 | 1 | 3 | 6 | 9 | 12 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Organic net non-test code lines / month | +1 | +6 | +13 | +16 | +36 | +31 | +47 | +103 | +92 | +127 | +163 |
| Organic net test code lines / month | +2 | +8 | -0 | +24 | +26 | +68 | +70 | +128 | +159 | +298 | +289 |
| Gross code churn (added + deleted) / month | -8 | -2 | -5 | +4 | +17 | +41 | +34 | +37 | +67 | +111 | +82 |

Robustness (post − pre, median): organic net non-test code lines: later-adopters-only controls +94, ≥8 post months +107; organic net test code lines: later-adopters-only controls +128, ≥8 post months +239; gross code churn (added + deleted): later-adopters-only controls +35, ≥8 post months +74.

**By adoption stage** (median effect, repos):

| Outcome | Adopting | Embedded | Experimenting |
|---|---:|---:|---:|
| Organic net non-test code lines / month | +79 (30) | +492 (24) | +118 (55) |
| Organic net test code lines / month | +219 (32) | +783 (24) | +191 (54) |
| Gross code churn (added + deleted) / month | +102 (32) | +221 (24) | +65 (57) |

**Disclosed-AI share of lines added** (commits on the default branch whose message or author carries an AI marker, e.g. a `Co-Authored-By: Claude` trailer; a lower bound):

| Month | Median repo | Pooled (dominated by a few repos) |
|---|---:|---:|
| May 2026 | 0.5% | 11.0% |
| Jun 2026 | 0.5% | 10.7% |
| Jul 2026 | 0.5% | 11.6% |
| Aug 2026 | 0.7% | 15.4% |
| Sep 2026 | 1.0% | 18.9% |
| Oct 2026 | 1.8% | 23.1% |

Months containing a level-shift commit are left out of the share.

![Organic growth per month by year](organic_growth.png)

Four 2026 bulk commits were reviewed by hand: Appwrite's console rebuild and OpenBB V5 were written in the repo over months and landed in one commit, so they are kept and re-timed to the months the work was done; the VS Code Copilot and PostHog desktop-app imports are removed. Reasons per commit are in the audit.

Per-repo detail and everything removed: [LOC outlier audit](loc_audit.md) (150 repos measured).


| Series | Actual index | Trend index | Excess over trend |
|---|---:|---:|---:|
| Non-automation merged PRs (est.) | 154 | 133 | +16% |
| Commits | 128 | 105 | +22% |
| Non-automation PR lines changed (est.) | 277 | 111 | +150% |

## Is AI the cause? Dose-response across repos

Repos are grouped by their recent visible AI-marker share (max of PR and commit share, last 6 months). Each group is compared on the same calendar months (Jan–Sep) of 2024 and 2026, using non-automation PRs and commits only.

| Group | Repos | Median PR lines 2024 → 2026 | Median commit lines 2024 → 2026 | Merged PRs × | Commits × | Repos with larger PRs | Members |
|---|---:|---:|---:|---:|---:|---:|---|
| A: <1% markers | 34 | 20 → 30 (+50%) | 23 → 30 (+30%) | 1.06 | 1.07 | 26/34 | kong, puppeteer, php-src, obs-studio, jekyll, chakra-ui, servo, bevy, pdf.js, nocodb, swift, jax, godot, penpot, yt-dlp, kubernetes, protobuf, etcd, go-ethereum, tensorflow, grpc, brew, mastodon, node, okhttp, tauri, helix, jest, bitcoin, odoo, discourse, django, mpv, server |
| B: 1–10% markers | 58 | 28 → 40 (+43%) | 27 → 39 (+44%) | 1.22 | 1.17 | 44/58 | erpnext, Leaflet, medusa, material-ui, serverless, excalidraw, vuetify, ccxt, framework, ionic-framework, dbeaver, jellyfin, nushell, freqtrade, selenium, fastlane, prometheus, metasploit-framework, directus, prettier, taro, moby, babel, deno, opencv, keras, nest, scikit-learn, openpilot, svelte, neovim, rails, ansible, RxJava, trivy, query, netdata, rust, halo, Files, FreeCAD, freeCodeCamp, duckdb, tailwindcss, llvm-project, netty, istio, expo, polars, nuxt, pytorch, vite, ant-design, flutter, tailscale, qBittorrent, gatsby, traefik |
| C: ≥10% markers | 58 | 29 → 64 (+121%) | 30 → 66 (+120%) | 1.46 | 1.37 | 56/58 | fastapi, mermaid, seaweedfs, storybook, sentry, qdrant, remotion, n8n, webpack, Trilium, pandas, gitea, kotlin, meteor, Ghost, mattermost, electron, supabase, posthog, cypress, chatwoot, OpenBB, Rocket.Chat, logseq, appwrite, portainer, pixijs, trpc, mindshub, metabase, julia, core, PowerShell, react, outline, strapi, gradio, bootstrap, docusaurus, ray, cpython, ClickHouse, vscode, hugo, DeepSpeed, v, streamlit, next.js, keycloak, milvus, redis, tidb, appsmith, cli, backstage, transformers, pnpm, grafana |

Read this as: if AI drove the change, the effect should grow with AI intensity (dose-response). Repos with near-zero markers still show some PR-size growth (unmarked AI use, or a general trend), so the gap between groups is the stronger evidence, not the absolute growth.

In group C, PRs **without** a visible marker also grew (median 29 → 62 lines), so the jump is repo-wide and not just the marked AI PRs entering the sample. That fits heavy unmarked AI use in those repos, but selection bias (see caveats) could also produce it.

## AI adoption: when it started, who is adopting

Built from the coding-agent markers in the PR and commit samples (non-automation only). Agent-named markers dated before the agent existed are excluded. Interactive version: the **AI adoption** tab of the site.

- **Before 2025 there is nothing:** 1 coding markers in 2021–2024 across all sampled PRs and commits.
- **First signals:** copilot Jan 2025, claude Mar 2025, other Mar 2025, codex May 2025, gemini Jul 2025, cursor Aug 2025 (month the agent's cumulative markers in the sample reach 3).
- **First sustained use:** Mar 2025. 52 repos had passed onset by the end of 2025, 118 of 150 by Oct 2026. (Onset is dated to the first marked month of the qualifying window, so it can precede an agent's first-seen month.)
- **Takeoff: Feb 2026.** The marked share of sampled work went 1.6% → 4.2% in one month and reached 13% by Oct 2026 (PRs 9.8%, commits 16%).
- **Behaviour moved with it:** the median repo's PR size, indexed to its own 2021–24 average, was 82 in Jun 2025 and 181 in Oct 2026 (single months are noisy; the site shows a 3-month smooth).

### Adoption stages

Recent window May 2026 – Oct 2026. *Marker share* is PRs or commits, whichever is higher, with a 90% Wilson interval. *Authors* = distinct people with marked work (an agent bot counts once). Embedded = lower bound ≥15% and ≥10 authors; Adopting = lower bound ≥5% and ≥5 authors; Experimenting = sustained onset but below that; None yet = no sustained run (a 3-month window with ≥3 markers and ≥1% share).

| Stage | Repo | Onset | Marker share [90% CI] | Authors | Top agent | PR size 2024 → 2026 | Quadrant |
|---|---|---|---:|---:|---|---:|---|
| Embedded | [cypress-io/cypress](https://github.com/cypress-io/cypress) | Mar 2026 | 88% [84%–91%] commits | 11 | claude | 32 → 83 (×2.59) | Disclosed adopter |
| Embedded | [remotion-dev/remotion](https://github.com/remotion-dev/remotion) | Jun 2025 | 62% [58%–67%] PRs | 11 | codex | 44 → 100 (×2.28) | Disclosed adopter |
| Embedded | [trpc/trpc](https://github.com/trpc/trpc) | Sep 2025 | 64% [55%–72%] commits | 15 | cursor | 61 → 88 (×1.44) | Marker-only |
| Embedded | [mattermost/mattermost](https://github.com/mattermost/mattermost) | Mar 2025 | 56% [51%–60%] commits | 22 | cursor | 24 → 144 (×6.00) | Disclosed adopter |
| Embedded | [n8n-io/n8n](https://github.com/n8n-io/n8n) | Nov 2025 | 52% [47%–57%] commits | 49 | claude | 53 → 147 (×2.77) | Disclosed adopter |
| Embedded | [microsoft/vscode](https://github.com/microsoft/vscode) | May 2025 | 52% [47%–57%] commits | 36 | copilot | 15 → 108 (×7.20) | Disclosed adopter |
| Embedded | [qdrant/qdrant](https://github.com/qdrant/qdrant) | Feb 2026 | 48% [42%–54%] commits | 16 | claude | 60 → 124 (×2.06) | Disclosed adopter |
| Embedded | [cli/cli](https://github.com/cli/cli) | Jul 2025 | 43% [39%–48%] commits | 12 | copilot | 38 → 60 (×1.60) | Disclosed adopter |
| Embedded | [ClickHouse/ClickHouse](https://github.com/ClickHouse/ClickHouse) | Jan 2026 | 40% [35%–44%] commits | 17 | claude | 7 → 80 (×11.43) | Disclosed adopter |
| Embedded | [gradio-app/gradio](https://github.com/gradio-app/gradio) | Jul 2025 | 39% [34%–44%] commits | 15 | claude | 29 → 106 (×3.64) | Disclosed adopter |
| Embedded | [ray-project/ray](https://github.com/ray-project/ray) | Jun 2025 | 38% [34%–43%] commits | 39 | claude | 42 → 54 (×1.27) | Marker-only |
| Embedded | [electron/electron](https://github.com/electron/electron) | Dec 2025 | 38% [31%–47%] PRs | 12 | claude | 39 → 83 (×2.13) | Disclosed adopter |
| Embedded | [chatwoot/chatwoot](https://github.com/chatwoot/chatwoot) | Apr 2025 | 35% [30%–39%] PRs | 10 | codex | 40 → 70 (×1.75) | Disclosed adopter |
| Embedded | [milvus-io/milvus](https://github.com/milvus-io/milvus) | Jan 2026 | 33% [29%–38%] commits | 24 | claude | 21 → 141 (×6.71) | Disclosed adopter |
| Embedded | [pixijs/pixijs](https://github.com/pixijs/pixijs) | Apr 2025 | 35% [28%–42%] commits | 10 | claude | 28 → 120 (×4.21) | Disclosed adopter |
| Embedded | [seaweedfs/seaweedfs](https://github.com/seaweedfs/seaweedfs) | Jul 2025 | 26% [22%–31%] commits | 14 | claude | 12 → 167 (×13.36) | Disclosed adopter |
| Embedded | [storybookjs/storybook](https://github.com/storybookjs/storybook) | Aug 2025 | 25% [21%–29%] commits | 13 | claude | 24 → 121 (×5.04) | Disclosed adopter |
| Embedded | [home-assistant/core](https://github.com/home-assistant/core) | Jun 2025 | 25% [21%–29%] commits | 28 | claude | 8 → 13 (×1.62) | Disclosed adopter |
| Embedded | [backstage/backstage](https://github.com/backstage/backstage) | Jul 2025 | 24% [20%–29%] commits | 14 | claude | 34 → 72 (×2.12) | Disclosed adopter |
| Embedded | [pnpm/pnpm](https://github.com/pnpm/pnpm) | Nov 2025 | 22% [18%–26%] commits | 20 | claude | 51 → 275 (×5.39) | Disclosed adopter |
| Embedded | [JuliaLang/julia](https://github.com/JuliaLang/julia) | May 2025 | 21% [18%–25%] commits | 17 | claude | 13 → 22 (×1.69) | Disclosed adopter |
| Embedded | [strapi/strapi](https://github.com/strapi/strapi) | Jan 2026 | 21% [17%–25%] commits | 17 | claude | 54 → 159 (×2.94) | Disclosed adopter |
| Embedded | [PostHog/posthog](https://github.com/PostHog/posthog) | Aug 2025 | 19% [16%–23%] commits | 33 | claude | 35 → 86 (×2.46) | Disclosed adopter |
| Embedded | [appwrite/appwrite](https://github.com/appwrite/appwrite) | Aug 2025 | 19% [16%–23%] PRs | 14 | claude | 41 → 60 (×1.45) | Marker-only |
| Adopting | [pandas-dev/pandas](https://github.com/pandas-dev/pandas) | Dec 2025 | 64% [59%–68%] commits | 7 | claude | 13 → 30 (×2.31) | Disclosed adopter |
| Adopting | [streamlit/streamlit](https://github.com/streamlit/streamlit) | Mar 2025 | 51% [45%–56%] commits | 9 | claude | 88 → 177 (×2.01) | Disclosed adopter |
| Adopting | [appsmithorg/appsmith](https://github.com/appsmithorg/appsmith) | Feb 2026 | 45% [40%–51%] commits | 5 | claude | 34 → 134 (×3.94) | Disclosed adopter |
| Adopting | [meta/docusaurus](https://github.com/meta/docusaurus) | Feb 2026 | 34% [29%–40%] commits | 7 | claude | 36 → 46 (×1.28) | Marker-only |
| Adopting | [mermaid-js/mermaid](https://github.com/mermaid-js/mermaid) | Nov 2025 | 26% [22%–31%] PRs | 8 | claude | 34 → 127 (×3.73) | Disclosed adopter |
| Adopting | [logseq/logseq](https://github.com/logseq/logseq) | Mar 2026 | 24% [21%–29%] commits | 7 | cursor | 200 → 100 (×0.50) | Marker-only |
| Adopting | [pingcap/tidb](https://github.com/pingcap/tidb) | Mar 2026 | 24% [19%–29%] PRs | 9 | codex | 58 → 200 (×3.44) | Disclosed adopter |
| Adopting | [JetBrains/kotlin](https://github.com/JetBrains/kotlin) | Mar 2026 | 18% [15%–22%] commits | 6 | claude | 99 → 84 (×0.85) | Marker-only |
| Adopting | [mindsdb/mindshub](https://github.com/mindsdb/mindshub) | Aug 2025 | 27% [15%–45%] PRs | 5 | claude | 12 → 26 (×2.26) | Disclosed adopter |
| Adopting | [deepspeedai/DeepSpeed](https://github.com/deepspeedai/DeepSpeed) | Jan 2026 | 18% [14%–22%] commits | 12 | copilot | 10 → 74 (×7.40) | Disclosed adopter |
| Adopting | [supabase/supabase](https://github.com/supabase/supabase) | Jul 2025 | 16% [13%–20%] commits | 25 | claude | 14 → 61 (×4.36) | Disclosed adopter |
| Adopting | [python/cpython](https://github.com/python/cpython) | Nov 2025 | 16% [13%–20%] commits | 9 | claude | 26 → 37 (×1.42) | Marker-only |
| Adopting | [getsentry/sentry](https://github.com/getsentry/sentry) | Dec 2025 | 16% [13%–20%] commits | 21 | claude | 24 → 49 (×2.08) | Disclosed adopter |
| Adopting | [metabase/metabase](https://github.com/metabase/metabase) | Dec 2025 | 15% [12%–19%] commits | 13 | claude | 48 → 78 (×1.64) | Disclosed adopter |
| Adopting | [grafana/grafana](https://github.com/grafana/grafana) | Feb 2026 | 14% [11%–18%] commits | 26 | claude | 21 → 69 (×3.29) | Disclosed adopter |
| Adopting | [huggingface/transformers](https://github.com/huggingface/transformers) | Feb 2026 | 14% [11%–17%] commits | 16 | claude | 12 → 28 (×2.33) | Disclosed adopter |
| Adopting | [RocketChat/Rocket.Chat](https://github.com/RocketChat/Rocket.Chat) | Feb 2026 | 14% [11%–17%] commits | 10 | claude | 39 → 64 (×1.64) | Disclosed adopter |
| Adopting | [react/react](https://github.com/react/react) | Jun 2026 | 14% [11%–18%] commits | 11 | claude | 65 → 121 (×1.86) | Disclosed adopter |
| Adopting | [TryGhost/Ghost](https://github.com/TryGhost/Ghost) | Feb 2026 | 14% [11%–18%] PRs | 7 | codex | 18 → 87 (×4.83) | Disclosed adopter |
| Adopting | [openbq-org/OpenBB](https://github.com/openbq-org/OpenBB) | Sep 2026 | 19% [10%–32%] commits | 6 | claude | 291 → 118 (×0.41) | Marker-only |
| Adopting | [keycloak/keycloak](https://github.com/keycloak/keycloak) | Feb 2026 | 13% [10.0%–16%] commits | 20 | copilot | 27 → 57 (×2.11) | Disclosed adopter |
| Adopting | [redis/redis](https://github.com/redis/redis) | May 2025 | 12% [9.2%–15%] commits | 20 | claude | 34 → 41 (×1.21) | Marker-only |
| Adopting | [PowerShell/PowerShell](https://github.com/PowerShell/PowerShell) | Oct 2025 | 13% [9.1%–17%] commits | 8 | copilot | 28 → 25 (×0.89) | Marker-only |
| Adopting | [go-gitea/gitea](https://github.com/go-gitea/gitea) | Jan 2026 | 11% [8.4%–14%] commits | 13 | claude | 12 → 48 (×3.84) | Disclosed adopter |
| Adopting | [vercel/next.js](https://github.com/vercel/next.js) | Nov 2025 | 11% [8.2%–14%] PRs | 16 | codex | 25 → 82 (×3.28) | Disclosed adopter |
| Adopting | [medusajs/medusa](https://github.com/medusajs/medusa) | Jan 2026 | 11% [8.0%–14%] commits | 6 | claude | 116 → 101 (×0.87) | Marker-only |
| Adopting | [fastlane/fastlane](https://github.com/fastlane/fastlane) | Nov 2025 | 9.5% [6.5%–14%] commits | 17 | claude | 18 → 34 (×1.89) | Disclosed adopter |
| Adopting | [pytorch/pytorch](https://github.com/pytorch/pytorch) | Mar 2026 | 8.4% [6.1%–11%] commits | 18 | claude | 35 → 48 (×1.37) | Marker-only |
| Adopting | [portainer/portainer](https://github.com/portainer/portainer) | Nov 2025 | 25% [5.8%–64%] PRs | 12 | claude | 41 → 88 (×2.16) | Disclosed adopter |
| Adopting | [llvm/llvm-project](https://github.com/llvm/llvm-project) | Mar 2026 | 7.7% [5.5%–11%] commits | 8 | claude | 31 → 26 (×0.84) | Marker-only |
| Adopting | [babel/babel](https://github.com/babel/babel) | Jan 2026 | 8.1% [5.3%–12%] commits | 5 | claude | 77 → 81 (×1.05) | Marker-only |
| Adopting | [frappe/erpnext](https://github.com/frappe/erpnext) | May 2026 | 8.1% [5.2%–12%] PRs | 5 | claude | 12 → 29 (×2.42) | Disclosed adopter |
| Adopting | [excalidraw/excalidraw](https://github.com/excalidraw/excalidraw) | Apr 2026 | 8.0% [5.1%–12%] commits | 9 | claude | 35 → 222 (×6.36) | Disclosed adopter |
| Experimenting | [webpack/webpack](https://github.com/webpack/webpack) | Mar 2026 | 38% [33%–43%] PRs | 1 | claude | 138 → 320 (×2.31) | Disclosed adopter |
| Experimenting | [TriliumNext/Trilium](https://github.com/TriliumNext/Trilium) | Nov 2025 | 35% [30%–39%] commits | 4 | claude | 74 → 544 (×7.30) | Disclosed adopter |
| Experimenting | [gohugoio/hugo](https://github.com/gohugoio/hugo) | Dec 2025 | 27% [22%–32%] commits | 2 | claude | 40 → 70 (×1.75) | Disclosed adopter |
| Experimenting | [outline/outline](https://github.com/outline/outline) | Mar 2025 | 25% [21%–30%] commits | 4 | claude | 71 → 62 (×0.87) | Marker-only |
| Experimenting | [fastapi/fastapi](https://github.com/fastapi/fastapi) | Jun 2026 | 18% [14%–23%] PRs | 2 | codex | 24 → 38 (×1.56) | Disclosed adopter |
| Experimenting | [twbs/bootstrap](https://github.com/twbs/bootstrap) | Nov 2025 | 17% [13%–21%] commits | 4 | claude | 5 → 43 (×8.60) | Disclosed adopter |
| Experimenting | [vlang/v](https://github.com/vlang/v) | Feb 2026 | 14% [11%–17%] PRs | 4 | codex | 35 → 195 (×5.57) | Disclosed adopter |
| Experimenting | [meteor/meteor](https://github.com/meteor/meteor) | Dec 2025 | 13% [9.8%–16%] commits | 2 | claude | 36 → 113 (×3.18) | Disclosed adopter |
| Experimenting | [serverless/serverless](https://github.com/serverless/serverless) | Jan 2026 | 11% [7.6%–16%] PRs | 4 | claude | 20 → 83 (×4.15) | Disclosed adopter |
| Experimenting | [halo-dev/halo](https://github.com/halo-dev/halo) | Dec 2025 | 9.1% [6.7%–12%] PRs | 2 | codex | 35 → 110 (×3.14) | Disclosed adopter |
| Experimenting | [pola-rs/polars](https://github.com/pola-rs/polars) | Nov 2025 | 7.0% [4.9%–9.8%] commits | 7 | claude | 45 → 54 (×1.21) | Marker-only |
| Experimenting | [directus/directus](https://github.com/directus/directus) | Jul 2025 | 6.8% [4.7%–9.6%] commits | 10 | claude | 18 → 110 (×5.92) | Disclosed adopter |
| Experimenting | [rails/rails](https://github.com/rails/rails) | May 2026 | 6.7% [4.7%–9.4%] commits | 9 | claude | 14 → 22 (×1.57) | Disclosed adopter |
| Experimenting | [ReactiveX/RxJava](https://github.com/ReactiveX/RxJava) | Aug 2026 | 7.6% [4.3%–13%] PRs | 4 | codex | 166 → 525 (×3.16) | Disclosed adopter |
| Experimenting | [mui/material-ui](https://github.com/mui/material-ui) | Jan 2026 | 6.3% [4.3%–9.1%] commits | 11 | claude | 20 → 35 (×1.75) | Disclosed adopter |
| Experimenting | [ant-design/ant-design](https://github.com/ant-design/ant-design) | Jul 2025 | 6.2% [4.1%–9.3%] commits | 13 | claude | 21 → 32 (×1.52) | Disclosed adopter |
| Experimenting | [expo/expo](https://github.com/expo/expo) | Feb 2026 | 5.5% [3.7%–8.2%] commits | 15 | claude | 26 → 49 (×1.85) | Disclosed adopter |
| Experimenting | [aquasecurity/trivy](https://github.com/aquasecurity/trivy) | May 2026 | 5.6% [3.5%–8.8%] commits | 14 | claude | 43 → 58 (×1.35) | Marker-only |
| Experimenting | [netdata/netdata](https://github.com/netdata/netdata) | Apr 2025 | 5.4% [3.4%–8.3%] commits | 5 | copilot | 36 → 127 (×3.48) | Disclosed adopter |
| Experimenting | [nushell/nushell](https://github.com/nushell/nushell) | Nov 2025 | 4.7% [3.0%–7.3%] commits | 10 | claude | 36 → 108 (×3.00) | Hidden adopter? |
| Experimenting | [ansible/ansible](https://github.com/ansible/ansible) | Jun 2026 | 4.7% [2.7%–8.2%] commits | 7 | claude | 23 → 21 (×0.91) | Holdout |
| Experimenting | [NervJS/taro](https://github.com/NervJS/taro) | Jul 2026 | 5.4% [2.5%–12%] PRs | 7 | claude | 52 → 97 (×1.86) | Disclosed adopter |
| Experimenting | [vuetifyjs/vuetify](https://github.com/vuetifyjs/vuetify) | Sep 2026 | 4.3% [2.5%–7.5%] PRs | 2 | claude | 8 → 86 (×10.75) | Hidden adopter? |
| Experimenting | [laravel/framework](https://github.com/laravel/framework) | Feb 2026 | 3.7% [2.3%–6.0%] commits | 8 | claude | 15 → 35 (×2.33) | Hidden adopter? |
| Experimenting | [SeleniumHQ/selenium](https://github.com/SeleniumHQ/selenium) | May 2026 | 3.7% [2.3%–5.9%] PRs | 7 | claude | 29 → 66 (×2.28) | Hidden adopter? |
| Experimenting | [tailwindlabs/tailwindcss](https://github.com/tailwindlabs/tailwindcss) | Jan 2026 | 4.2% [2.2%–7.9%] PRs | 6 | claude | 86 → 79 (×0.92) | Holdout |
| Experimenting | [prometheus/prometheus](https://github.com/prometheus/prometheus) | Mar 2026 | 3.6% [2.2%–5.9%] commits | 11 | claude | 46 → 42 (×0.92) | Holdout |
| Experimenting | [freqtrade/freqtrade](https://github.com/freqtrade/freqtrade) | Apr 2026 | 5.4% [2.2%–13%] PRs | 2 | codex | 38 → 86 (×2.26) | Disclosed adopter |
| Experimenting | [keras-team/keras](https://github.com/keras-team/keras) | Jul 2025 | 3.4% [2.0%–5.6%] commits | 4 | gemini | 31 → 40 (×1.29) | Holdout |
| Experimenting | [flutter/flutter](https://github.com/flutter/flutter) | Jul 2025 | 3.5% [1.9%–6.4%] commits | 7 | gemini | 40 → 45 (×1.14) | Holdout |
| Experimenting | [netty/netty](https://github.com/netty/netty) | Jul 2026 | 3.7% [1.9%–7.0%] PRs | 5 | claude | 41 → 60 (×1.46) | Holdout |
| Experimenting | [gatsbyjs/gatsby](https://github.com/gatsbyjs/gatsby) | Aug 2025 | 8.3% [1.9%–30%] PRs | 1 | claude | 14 → 68 (×4.86) | Disclosed adopter |
| Experimenting | [rapid7/metasploit-framework](https://github.com/rapid7/metasploit-framework) | Apr 2026 | 3.0% [1.8%–5.1%] commits | 5 | claude | 79 → 114 (×1.44) | Holdout |
| Experimenting | [nestjs/nest](https://github.com/nestjs/nest) | Jun 2026 | 3.3% [1.7%–6.3%] commits | 4 | claude | 16 → 61 (×3.70) | Hidden adopter? |
| Experimenting | [scikit-learn/scikit-learn](https://github.com/scikit-learn/scikit-learn) | Apr 2026 | 3.0% [1.6%–5.4%] PRs | 6 | claude | 16 → 19 (×1.15) | Holdout |
| Experimenting | [sveltejs/svelte](https://github.com/sveltejs/svelte) | Feb 2026 | 3.1% [1.6%–5.9%] commits | 3 | claude | 46 → 50 (×1.07) | Holdout |
| Experimenting | [neovim/neovim](https://github.com/neovim/neovim) | Mar 2026 | 2.8% [1.6%–4.8%] commits | 1 | claude | 26 → 32 (×1.23) | Holdout |
| Experimenting | [denoland/deno](https://github.com/denoland/deno) | Nov 2025 | 2.7% [1.5%–4.9%] PRs | 4 | codex | 45 → 82 (×1.83) | Hidden adopter? |
| Experimenting | [vitejs/vite](https://github.com/vitejs/vite) | Jul 2025 | 2.7% [1.5%–4.9%] commits | 12 | claude | 20 → 20 (×1.00) | Holdout |
| Experimenting | [moby/moby](https://github.com/moby/moby) | Jul 2026 | 2.6% [1.4%–4.7%] commits | 2 | claude | 28 → 32 (×1.14) | Holdout |
| Experimenting | [TanStack/query](https://github.com/TanStack/query) | Apr 2026 | 2.5% [1.3%–4.5%] commits | 5 | claude | 42 → 52 (×1.23) | Holdout |
| Experimenting | [dbeaver/dbeaver](https://github.com/dbeaver/dbeaver) | Oct 2025 | 2.3% [1.3%–4.2%] commits | 7 | claude | 18 → 38 (×2.14) | Hidden adopter? |
| Experimenting | [FreeCAD/FreeCAD](https://github.com/FreeCAD/FreeCAD) | Aug 2026 | 1.8% [0.9%–3.6%] commits | 3 | claude | 14 → 16 (×1.14) | Holdout |
| Experimenting | [opencv/opencv](https://github.com/opencv/opencv) | Apr 2026 | 1.7% [0.8%–3.4%] commits | 6 | claude | 22 → 38 (×1.75) | Hidden adopter? |
| Experimenting | [traefik/traefik](https://github.com/traefik/traefik) | Jul 2026 | 1.7% [0.8%–3.4%] PRs | 2 | claude | 40 → 60 (×1.51) | Hidden adopter? |
| Experimenting | [ionic-team/ionic-framework](https://github.com/ionic-team/ionic-framework) | Jul 2026 | 1.8% [0.8%–3.9%] commits | 3 | claude | 122 → 247 (×2.03) | Hidden adopter? |
| Experimenting | [jellyfin/jellyfin](https://github.com/jellyfin/jellyfin) | Feb 2026 | 1.6% [0.7%–3.5%] PRs | 3 | codex | 11 → 50 (×4.54) | Hidden adopter? |
| Experimenting | [qbittorrent/qBittorrent](https://github.com/qbittorrent/qBittorrent) | Jun 2026 | 1.6% [0.7%–3.4%] PRs | 2 | codex | 34 → 18 (×0.55) | Holdout |
| Experimenting | [prettier/prettier](https://github.com/prettier/prettier) | May 2026 | 1.7% [0.7%–4.2%] commits | 4 | claude | 70 → 80 (×1.14) | Holdout |
| Experimenting | [freeCodeCamp/freeCodeCamp](https://github.com/freeCodeCamp/freeCodeCamp) | Sep 2025 | 1.4% [0.6%–3.1%] commits | 6 | claude | 14 → 8 (×0.55) | Holdout |
| Experimenting | [ccxt/ccxt](https://github.com/ccxt/ccxt) | Apr 2026 | 1.4% [0.6%–3.0%] PRs | 4 | claude | 13 → 43 (×3.31) | Hidden adopter? |
| Experimenting | [istio/istio](https://github.com/istio/istio) | Apr 2026 | 1.3% [0.6%–2.9%] commits | 4 | claude | 6 → 6 (×1.08) | Holdout |
| Experimenting | [duckdb/duckdb](https://github.com/duckdb/duckdb) | Sep 2026 | 1.3% [0.6%–2.9%] commits | 4 | claude | 32 → 82 (×2.51) | Hidden adopter? |
| Experimenting | [rust-lang/rust](https://github.com/rust-lang/rust) | Jun 2026 | 1.3% [0.6%–2.9%] commits | 2 | claude | 65 → 56 (×0.87) | Holdout |
| Experimenting | [files-community/Files](https://github.com/files-community/Files) | May 2026 | 1.2% [0.5%–2.9%] commits | 3 | claude | 25 → 67 (×2.68) | Hidden adopter? |
| Experimenting | [nuxt/nuxt](https://github.com/nuxt/nuxt) | Feb 2026 | 1.1% [0.4%–2.8%] commits | 3 | claude | 8 → 80 (×9.47) | Hidden adopter? |
| Experimenting | [commaai/openpilot](https://github.com/commaai/openpilot) | Feb 2026 | 1.0% [0.4%–2.5%] PRs | 3 | codex | 14 → 18 (×1.32) | Holdout |
| Experimenting | [Homebrew/brew](https://github.com/Homebrew/brew) | Jul 2025 | 0.7% [0.2%–2.1%] commits | 2 | copilot | 10 → 50 (×5.00) | Hidden adopter? |
| Experimenting | [nocodb/nocodb](https://github.com/nocodb/nocodb) | Apr 2025 | 0.7% [0.2%–2.0%] commits | 2 | claude | 42 → 76 (×1.81) | Hidden adopter? |
| Experimenting | [puppeteer/puppeteer](https://github.com/puppeteer/puppeteer) | Jan 2026 | 0.6% [0.1%–2.8%] PRs | 1 | cursor | 28 → 51 (×1.79) | Hidden adopter? |
| Experimenting | [ethereum/go-ethereum](https://github.com/ethereum/go-ethereum) | Mar 2026 | 0.3% [0.1%–1.5%] PRs | 1 | claude | 14 → 26 (×1.86) | Hidden adopter? |
| None yet | [Leaflet/Leaflet](https://github.com/Leaflet/Leaflet) | – | 2.7% [0.9%–7.8%] commits | 2 | claude | 12 → 146 (×12.12) | Hidden adopter? |
| None yet | [tailscale/tailscale](https://github.com/tailscale/tailscale) | – | 1.3% [0.6%–2.9%] commits | 4 | claude | 29 → 68 (×2.35) | Hidden adopter? |
| None yet | [lysine-dev/okhttp](https://github.com/lysine-dev/okhttp) | – | 1.2% [0.3%–5.1%] PRs | 1 | claude | 3 → 81 (×27.00) | Hidden adopter? |
| None yet | [jestjs/jest](https://github.com/jestjs/jest) | – | 1.0% [0.2%–4.4%] PRs | 1 | claude | 27 → 193 (×7.15) | Hidden adopter? |
| None yet | [penpot/penpot](https://github.com/penpot/penpot) | – | 0.7% [0.2%–2.0%] PRs | 1 | claude | 44 → 67 (×1.51) | Hidden adopter? |
| None yet | [nextcloud/server](https://github.com/nextcloud/server) | – | 0.9% [0.2%–3.8%] PRs | 1 | claude | 13 → 37 (×2.85) | Hidden adopter? |
| None yet | [chakra-ui/chakra-ui](https://github.com/chakra-ui/chakra-ui) | – | 0.8% [0.2%–3.3%] commits | 1 | claude | 33 → 51 (×1.54) | Hidden adopter? |
| None yet | [tauri-apps/tauri](https://github.com/tauri-apps/tauri) | – | 0.5% [0.1%–2.0%] PRs | 1 | claude | 30 → 41 (×1.37) | Holdout |
| None yet | [nodejs/node](https://github.com/nodejs/node) | – | 0.4% [0.1%–1.8%] PRs | 2 | claude | 12 → 23 (×1.84) | Hidden adopter? |
| None yet | [discourse/discourse](https://github.com/discourse/discourse) | – | 0.4% [0.1%–1.7%] PRs | 1 | codex | 23 → 60 (×2.61) | Hidden adopter? |
| None yet | [django/django](https://github.com/django/django) | – | 0.3% [0.1%–1.5%] PRs | 1 | codex | 16 → 24 (×1.42) | Holdout |
| None yet | [kubernetes/kubernetes](https://github.com/kubernetes/kubernetes) | – | 0.3% [0.1%–1.5%] PRs | 1 | claude | 22 → 62 (×2.79) | Hidden adopter? |
| None yet | [jax-ml/jax](https://github.com/jax-ml/jax) | – | 0.0% [0.0%–0.9%] PRs | 0 | – | 23 → 36 (×1.56) | Hidden adopter? |
| None yet | [mpv-player/mpv](https://github.com/mpv-player/mpv) | – | 0.0% [0.0%–1.1%] PRs | 0 | – | 12 → 14 (×1.17) | Holdout |
| None yet | [servo/servo](https://github.com/servo/servo) | – | 0.0% [0.0%–1.1%] PRs | 0 | – | 44 → 41 (×0.94) | Holdout |
| None yet | [php/php-src](https://github.com/php/php-src) | – | 0.0% [0.0%–0.9%] PRs | 0 | – | 22 → 32 (×1.46) | Holdout |
| None yet | [Kong/kong](https://github.com/Kong/kong) | – | 0.0% [0.0%–4.7%] PRs | 0 | – | 21 → 20 (×0.95) | Holdout |
| None yet | [grpc/grpc](https://github.com/grpc/grpc) | – | 0.0% [0.0%–0.9%] PRs | 0 | – | 34 → 59 (×1.76) | Hidden adopter? |
| None yet | [helix-editor/helix](https://github.com/helix-editor/helix) | – | 0.0% [0.0%–2.4%] PRs | 0 | – | 10 → 8 (×0.85) | Holdout |
| None yet | [bevyengine/bevy](https://github.com/bevyengine/bevy) | – | 0.0% [0.0%–0.9%] PRs | 0 | – | 23 → 35 (×1.52) | Hidden adopter? |
| None yet | [mastodon/mastodon](https://github.com/mastodon/mastodon) | – | 0.0% [0.0%–1.2%] PRs | 0 | – | 18 → 28 (×1.56) | Hidden adopter? |
| None yet | [jekyll/jekyll](https://github.com/jekyll/jekyll) | – | 0.0% [0.0%–23%] PRs | 0 | – | 18 → 8 (×0.44) | Holdout |
| None yet | [etcd-io/etcd](https://github.com/etcd-io/etcd) | – | 0.0% [0.0%–1.1%] PRs | 0 | – | 26 → 30 (×1.15) | Holdout |
| None yet | [mozilla/pdf.js](https://github.com/mozilla/pdf.js) | – | 0.0% [0.0%–1.0%] PRs | 0 | – | 28 → 44 (×1.55) | Hidden adopter? |
| None yet | [odoo/odoo](https://github.com/odoo/odoo) | – | 0.0% [0.0%–73%] PRs | 0 | – | 1166 → 120 (×0.10) | Holdout |
| None yet | [swiftlang/swift](https://github.com/swiftlang/swift) | – | 0.0% [0.0%–0.9%] PRs | 0 | – | 30 → 50 (×1.67) | Hidden adopter? |
| None yet | [protocolbuffers/protobuf](https://github.com/protocolbuffers/protobuf) | – | 0.0% [0.0%–0.9%] PRs | 0 | – | 30 → 36 (×1.18) | Holdout |
| None yet | [obsproject/obs-studio](https://github.com/obsproject/obs-studio) | – | 0.0% [0.0%–1.1%] PRs | 0 | – | 11 → 13 (×1.18) | Holdout |
| None yet | [bitcoin/bitcoin](https://github.com/bitcoin/bitcoin) | – | 0.0% [0.0%–0.9%] PRs | 0 | – | 12 → 17 (×1.42) | Holdout |
| None yet | [godotengine/godot](https://github.com/godotengine/godot) | – | 0.0% [0.0%–0.9%] PRs | 0 | – | 9 → 10 (×1.06) | Holdout |
| None yet | [tensorflow/tensorflow](https://github.com/tensorflow/tensorflow) | – | 0.0% [0.0%–0.9%] PRs | 0 | – | 37 → 46 (×1.23) | Holdout |
| None yet | [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) | – | 0.0% [0.0%–1.6%] PRs | 0 | – | 22 → 21 (×0.93) | Holdout |

### Disclosed use vs changed behaviour

High markers = share ≥5%; changed behaviour = median PR size ≥×1.5 vs the same months of 2024. Before agents, the same two-year ratio (May 2022 → Oct 2024) had quartiles ×0.74 / ×1.06 / ×1.42, so a single repo's shift is noisy.

- **Disclosed adopter** (high markers, bigger PRs, 62): ClickHouse, DeepSpeed, Ghost, Rocket.Chat, RxJava, Trilium, ant-design, appsmith, backstage, bootstrap, chatwoot, cli, core, cypress, directus, electron, erpnext, excalidraw, expo, fastapi, fastlane, freqtrade, gatsby, gitea, gradio, grafana, halo, hugo, julia, keycloak, material-ui, mattermost, mermaid, metabase, meteor, milvus, mindshub, n8n, netdata, next.js, pandas, pixijs, pnpm, portainer, posthog, qdrant, rails, react, remotion, seaweedfs, sentry, serverless, storybook, strapi, streamlit, supabase, taro, tidb, transformers, v, vscode, webpack
- **Hidden adopter?** (few markers, but PRs grew: a lead to check, not a finding, 35): Files, Leaflet, bevy, brew, ccxt, chakra-ui, dbeaver, deno, discourse, duckdb, framework, go-ethereum, grpc, ionic-framework, jax, jellyfin, jest, kubernetes, mastodon, nest, nocodb, node, nushell, nuxt, okhttp, opencv, pdf.js, penpot, puppeteer, selenium, server, swift, tailscale, traefik, vuetify
- **Marker-only** (high markers, PR size flat, 17): OpenBB, PowerShell, appwrite, babel, cpython, docusaurus, kotlin, llvm-project, logseq, medusa, outline, polars, pytorch, ray, redis, trivy, trpc
- **Holdout** (few markers, PR size flat, 36): FreeCAD, ansible, bitcoin, django, etcd, flutter, freeCodeCamp, godot, helix, istio, jekyll, keras, kong, metasploit-framework, moby, mpv, neovim, netty, obs-studio, odoo, openpilot, php-src, prettier, prometheus, protobuf, qBittorrent, query, rust, scikit-learn, servo, svelte, tailwindcss, tauri, tensorflow, vite, yt-dlp

Markers measure **disclosure, not use**: autocomplete, chat-assisted edits and agents committing under a human's name leave no trace. *None yet* means none visible. Squash merges drop commit trailers, which is why the stage uses PRs or commits, whichever shows more.

Spearman correlation between per-repo non-automation merged-PR growth and recent AI-marker share: **ρ = 0.28**.

![activity](activity_index.png)

![ai share](ai_share.png)

![ai by agent](ai_by_agent.png)

![pr size](pr_size.png)

![acceleration](acceleration_vs_ai.png)

## Per-repo acceleration (last 6 months vs same months two years earlier)

| Repo | Non-automation merged PRs × | All merged PRs × | Commits × | Lines × | AI PR share | AI commit share | Merged (recent / base) | Base automation |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [JetBrains/kotlin](https://github.com/JetBrains/kotlin) | 556.27 | 560.60 | 1.50 | 16.43 | 3.0% | 18.3% | 2803 / 5 | 0.0% |
| [TriliumNext/Trilium](https://github.com/TriliumNext/Trilium) | 399.18 | 959.50 | 10.47 | 637.99 | 5.7% | 34.3% | 1919 / 2 | 0.0% |
| [pnpm/pnpm](https://github.com/pnpm/pnpm) | 16.07 | 16.64 | 11.35 | 72.48 | 7.7% | 21.0% | 3595 / 216 | 0.5% |
| [webpack/webpack](https://github.com/webpack/webpack) | 13.32 | 9.80 | 2.91 | 26.86 | 34.0% | 7.0% | 1685 / 172 | 33.8% |
| [logseq/logseq](https://github.com/logseq/logseq) | 12.16 | 12.21 | 0.74 | 5.44 | 15.8% | 24.3% | 635 / 52 | 0.0% |
| [PostHog/posthog](https://github.com/PostHog/posthog) | 10.00 | 10.95 | 10.94 | 24.09 | 8.7% | 19.0% | 30617 / 2795 | 4.7% |
| [remotion-dev/remotion](https://github.com/remotion-dev/remotion) | 7.02 | 6.95 | 3.07 | 15.63 | 61.7% | 16.7% | 3081 / 443 | 2.3% |
| [seaweedfs/seaweedfs](https://github.com/seaweedfs/seaweedfs) | 6.88 | 6.88 | 4.01 | – | 10.3% | 23.0% | 2132 / 310 | 50.2% ⚠ |
| [outline/outline](https://github.com/outline/outline) | 6.32 | 5.02 | 2.13 | 5.33 | 6.3% | 21.7% | 1450 / 289 | 35.4% |
| [Leaflet/Leaflet](https://github.com/Leaflet/Leaflet) | 5.38 | 3.87 | 6.63 | 96.62 | 0.0% | 1.9% | 147 / 38 | 41.4% |
| [fastlane/fastlane](https://github.com/fastlane/fastlane) | 5.37 | 5.75 | 5.83 | 3.74 | 0.0% | 8.1% | 345 / 60 | 11.2% |
| [TanStack/query](https://github.com/TanStack/query) | 4.65 | 4.59 | 3.33 | 41.45 | 0.3% | 2.3% | 1382 / 301 | 4.9% |
| [appwrite/appwrite](https://github.com/appwrite/appwrite) | 4.62 | 4.62 | 5.01 | 8.75 | 19.0% | 18.0% | 1794 / 388 | 0.0% |
| [lysine-dev/okhttp](https://github.com/lysine-dev/okhttp) | 4.18 | 4.18 | 4.20 | – | 0.5% | 0.0% | 230 / 55 | 83.3% ⚠ |
| [cypress-io/cypress](https://github.com/cypress-io/cypress) | 3.82 | 2.80 | 2.83 | 8.91 | 46.0% | 73.3% | 958 / 342 | 37.4% |
| [vlang/v](https://github.com/vlang/v) | 3.78 | 3.88 | 4.23 | 16.19 | 13.0% | 1.0% | 2922 / 753 | 0.0% |
| [penpot/penpot](https://github.com/penpot/penpot) | 3.63 | 3.69 | 1.80 | 5.52 | 0.7% | 0.0% | 1570 / 425 | 0.0% |
| [TryGhost/Ghost](https://github.com/TryGhost/Ghost) | 3.57 | 3.43 | 2.61 | 17.98 | 11.7% | 0.7% | 3847 / 1120 | 21.3% |
| [twbs/bootstrap](https://github.com/twbs/bootstrap) | 3.56 | 3.56 | 4.15 | – | 5.9% | 14.8% | 427 / 120 | 60.9% ⚠ |
| [n8n-io/n8n](https://github.com/n8n-io/n8n) | 3.49 | 5.12 | 4.57 | 11.02 | 5.0% | 49.3% | 8755 / 1711 | 7.0% |
| [nestjs/nest](https://github.com/nestjs/nest) | 3.45 | 3.45 | 2.60 | – | 0.0% | 2.0% | 1024 / 297 | 81.5% ⚠ |
| [ReactiveX/RxJava](https://github.com/ReactiveX/RxJava) | 3.38 | 3.38 | 3.52 | – | 4.6% | 1.1% | 203 / 60 | 98.6% ⚠ |
| [frappe/erpnext](https://github.com/frappe/erpnext) | 3.24 | 3.24 | 5.18 | – | 4.3% | 3.3% | 5354 / 1652 | 64.7% ⚠ |
| [ClickHouse/ClickHouse](https://github.com/ClickHouse/ClickHouse) | 2.96 | 3.03 | 5.11 | 21.53 | 4.0% | 39.7% | 15135 / 4997 | 0.0% |
| [netty/netty](https://github.com/netty/netty) | 2.96 | 5.30 | 2.08 | 2.29 | 2.0% | 0.7% | 1128 / 213 | 0.6% |
| [servo/servo](https://github.com/servo/servo) | 2.81 | 2.27 | 2.29 | 2.54 | 0.0% | 0.0% | 3026 / 1333 | 40.0% |
| [SeleniumHQ/selenium](https://github.com/SeleniumHQ/selenium) | 2.72 | 2.17 | 1.58 | 5.53 | 3.7% | 3.0% | 635 / 292 | 15.0% |
| [chatwoot/chatwoot](https://github.com/chatwoot/chatwoot) | 2.64 | 2.47 | 2.26 | 3.38 | 34.0% | 4.0% | 940 / 381 | 8.1% |
| [microsoft/vscode](https://github.com/microsoft/vscode) | 2.53 | 2.63 | 2.60 | 20.72 | 3.9% | 51.4% | 10750 / 4092 | 0.0% |
| [jestjs/jest](https://github.com/jestjs/jest) | 2.45 | 2.21 | 2.34 | 14.39 | 0.8% | 0.0% | 197 / 89 | 25.3% |
| [prettier/prettier](https://github.com/prettier/prettier) | 2.37 | 2.37 | 2.46 | – | 0.7% | 1.0% | 746 / 315 | 61.9% ⚠ |
| [discourse/discourse](https://github.com/discourse/discourse) | 2.36 | 1.91 | 1.70 | 5.75 | 0.3% | 0.0% | 4666 / 2443 | 28.7% |
| [Homebrew/brew](https://github.com/Homebrew/brew) | 2.36 | 1.71 | 1.49 | 11.74 | 0.0% | 0.7% | 1750 / 1026 | 33.3% |
| [redis/redis](https://github.com/redis/redis) | 2.34 | 2.38 | 2.16 | 2.05 | 9.0% | 12.0% | 392 / 165 | 0.0% |
| [duckdb/duckdb](https://github.com/duckdb/duckdb) | 2.31 | 2.31 | 2.24 | 7.32 | 0.7% | 1.3% | 3015 / 1305 | 0.0% |
| [pandas-dev/pandas](https://github.com/pandas-dev/pandas) | 2.21 | 2.31 | 2.30 | 6.16 | 1.7% | 58.7% | 1921 / 831 | 1.0% |
| [storybookjs/storybook](https://github.com/storybookjs/storybook) | 2.19 | 2.05 | 1.98 | 5.53 | 10.7% | 25.0% | 1250 / 611 | 17.7% |
| [opencv/opencv](https://github.com/opencv/opencv) | 2.17 | 2.17 | 2.02 | 3.98 | 1.0% | 1.7% | 919 / 423 | 0.0% |
| [keras-team/keras](https://github.com/keras-team/keras) | 2.16 | 2.15 | 1.39 | 2.70 | 0.0% | 3.3% | 640 / 297 | 2.9% |
| [supabase/supabase](https://github.com/supabase/supabase) | 2.12 | 2.20 | 2.20 | 9.44 | 7.3% | 16.3% | 3638 / 1651 | 0.3% |
| [metabase/metabase](https://github.com/metabase/metabase) | 2.00 | 2.00 | 1.70 | 3.47 | 3.0% | 15.3% | 8449 / 4234 | 0.7% |
| [electron/electron](https://github.com/electron/electron) | 2.00 | 2.00 | 1.73 | – | 13.3% | 31.0% | 3193 / 1594 | 63.3% ⚠ |
| [expo/expo](https://github.com/expo/expo) | 1.96 | 2.04 | 1.90 | 3.07 | 2.0% | 5.3% | 4140 / 2029 | 0.7% |
| [meta/docusaurus](https://github.com/meta/docusaurus) | 1.96 | 2.07 | 2.06 | 3.55 | 23.1% | 26.1% | 426 / 206 | 15.6% |
| [go-gitea/gitea](https://github.com/go-gitea/gitea) | 1.96 | 1.96 | 2.10 | 7.28 | 2.3% | 11.0% | 1514 / 773 | 0.0% |
| [laravel/framework](https://github.com/laravel/framework) | 1.93 | 1.94 | 1.29 | 4.11 | 1.7% | 3.7% | 1169 / 603 | 1.0% |
| [traefik/traefik](https://github.com/traefik/traefik) | 1.92 | 1.92 | 1.92 | 3.54 | 1.7% | 1.3% | 533 / 277 | 0.0% |
| [RocketChat/Rocket.Chat](https://github.com/RocketChat/Rocket.Chat) | 1.91 | 1.59 | 1.50 | 3.15 | 3.3% | 13.3% | 1596 / 1003 | 24.3% |
| [llvm/llvm-project](https://github.com/llvm/llvm-project) | 1.87 | 1.90 | 1.38 | 1.64 | 1.3% | 7.7% | 27000 / 14194 | 0.0% |
| [mattermost/mattermost](https://github.com/mattermost/mattermost) | 1.78 | 1.70 | 1.46 | 13.30 | 22.7% | 55.7% | 2310 / 1356 | 6.7% |
| [dbeaver/dbeaver](https://github.com/dbeaver/dbeaver) | 1.76 | 1.76 | 1.52 | 4.75 | 0.3% | 2.3% | 932 / 531 | 0.0% |
| [deepspeedai/DeepSpeed](https://github.com/deepspeedai/DeepSpeed) | 1.75 | 1.75 | 1.75 | 14.91 | 0.0% | 17.7% | 454 / 259 | 0.0% |
| [mozilla/pdf.js](https://github.com/mozilla/pdf.js) | 1.69 | 1.95 | 1.91 | 2.54 | 0.0% | 0.0% | 843 / 433 | 0.3% |
| [cli/cli](https://github.com/cli/cli) | 1.66 | 2.31 | 1.68 | 2.85 | 0.7% | 38.7% | 416 / 180 | 17.9% |
| [mermaid-js/mermaid](https://github.com/mermaid-js/mermaid) | 1.66 | 1.49 | 1.18 | 5.51 | 21.1% | 15.0% | 293 / 196 | 26.7% |
| [streamlit/streamlit](https://github.com/streamlit/streamlit) | 1.64 | 3.86 | 3.34 | 4.04 | 4.0% | 32.7% | 2010 / 521 | 5.7% |
| [grpc/grpc](https://github.com/grpc/grpc) | 1.63 | 1.62 | 0.90 | 2.16 | 0.0% | 0.0% | 425 / 263 | 1.6% |
| [jax-ml/jax](https://github.com/jax-ml/jax) | 1.62 | 1.60 | 1.18 | 2.41 | 0.0% | 0.0% | 3166 / 1973 | 1.0% |
| [directus/directus](https://github.com/directus/directus) | 1.61 | 0.97 | 0.58 | 9.01 | 1.0% | 6.8% | 585 / 603 | 40.7% |
| [python/cpython](https://github.com/python/cpython) | 1.60 | 1.60 | 1.24 | – | 1.3% | 16.0% | 7151 / 4467 | 55.7% ⚠ |
| [home-assistant/core](https://github.com/home-assistant/core) | 1.59 | 1.64 | 1.60 | 3.43 | 14.7% | 23.7% | 11905 / 7270 | 1.0% |
| [qdrant/qdrant](https://github.com/qdrant/qdrant) | 1.56 | 1.83 | 2.23 | 2.90 | 7.7% | 39.3% | 1497 / 820 | 23.0% |
| [strapi/strapi](https://github.com/strapi/strapi) | 1.56 | 1.77 | 1.47 | 4.49 | 2.7% | 18.7% | 983 / 555 | 0.0% |
| [rapid7/metasploit-framework](https://github.com/rapid7/metasploit-framework) | 1.54 | 1.54 | 1.54 | 2.12 | 0.0% | 3.0% | 390 / 254 | 0.7% |
| [ray-project/ray](https://github.com/ray-project/ray) | 1.53 | 1.53 | 1.50 | 2.08 | 10.0% | 38.3% | 2317 / 1516 | 0.0% |
| [qbittorrent/qBittorrent](https://github.com/qbittorrent/qBittorrent) | 1.53 | 1.56 | 1.31 | 0.89 | 1.5% | 0.4% | 318 / 204 | 0.7% |
| [mastodon/mastodon](https://github.com/mastodon/mastodon) | 1.50 | 1.21 | 1.16 | 2.69 | 0.0% | 0.0% | 1801 / 1489 | 39.0% |
| [rails/rails](https://github.com/rails/rails) | 1.49 | 1.49 | 1.52 | 2.21 | 3.7% | 6.7% | 1444 / 966 | 0.0% |
| [neovim/neovim](https://github.com/neovim/neovim) | 1.49 | 1.42 | 1.47 | 1.66 | 1.3% | 2.7% | 1750 / 1234 | 17.0% |
| [PowerShell/PowerShell](https://github.com/PowerShell/PowerShell) | 1.47 | 1.35 | 0.93 | 1.58 | 0.4% | 11.6% | 419 / 310 | 16.3% |
| [meteor/meteor](https://github.com/meteor/meteor) | 1.46 | 1.34 | 0.82 | 4.26 | 8.8% | 12.7% | 242 / 181 | 10.2% |
| [gohugoio/hugo](https://github.com/gohugoio/hugo) | 1.45 | 1.62 | 1.15 | 2.68 | 6.3% | 21.5% | 270 / 167 | 15.0% |
| [ccxt/ccxt](https://github.com/ccxt/ccxt) | 1.45 | 1.48 | 3.62 | 4.33 | 1.3% | 0.7% | 1687 / 1140 | 0.3% |
| [grafana/grafana](https://github.com/grafana/grafana) | 1.44 | 1.40 | 1.66 | 5.61 | 6.7% | 14.0% | 7617 / 5432 | 12.0% |
| [keycloak/keycloak](https://github.com/keycloak/keycloak) | 1.44 | 1.12 | 1.04 | 2.34 | 1.0% | 12.3% | 2244 / 2006 | 26.0% |
| [JuliaLang/julia](https://github.com/JuliaLang/julia) | 1.44 | 1.44 | 1.62 | 2.41 | 3.3% | 21.3% | 1559 / 1084 | 0.0% |
| [serverless/serverless](https://github.com/serverless/serverless) | 1.39 | 2.44 | 1.74 | 6.04 | 6.3% | 2.6% | 396 / 162 | 2.6% |
| [nodejs/node](https://github.com/nodejs/node) | 1.37 | 1.47 | 1.69 | 2.56 | 0.3% | 0.3% | 1836 / 1246 | 10.7% |
| [freeCodeCamp/freeCodeCamp](https://github.com/freeCodeCamp/freeCodeCamp) | 1.37 | 1.49 | 1.50 | 0.69 | 0.7% | 1.3% | 1806 / 1216 | 0.0% |
| [getsentry/sentry](https://github.com/getsentry/sentry) | 1.36 | 1.53 | 1.52 | 3.08 | 1.3% | 15.3% | 11001 / 7180 | 0.0% |
| [vuetifyjs/vuetify](https://github.com/vuetifyjs/vuetify) | 1.35 | 1.35 | 1.39 | 11.78 | 4.3% | 0.0% | 195 / 144 | 0.0% |
| [jellyfin/jellyfin](https://github.com/jellyfin/jellyfin) | 1.35 | 1.28 | 1.62 | 4.56 | 1.4% | 0.7% | 523 / 410 | 23.9% |
| [tailscale/tailscale](https://github.com/tailscale/tailscale) | 1.34 | 1.35 | 1.26 | 3.27 | 0.0% | 1.3% | 1017 / 755 | 0.7% |
| [ethereum/go-ethereum](https://github.com/ethereum/go-ethereum) | 1.31 | 1.31 | 1.31 | 2.05 | 0.3% | 0.0% | 530 / 405 | 0.0% |
| [kubernetes/kubernetes](https://github.com/kubernetes/kubernetes) | 1.25 | 1.25 | 1.36 | 3.39 | 0.3% | 0.0% | 2248 / 1795 | 0.0% |
| [netdata/netdata](https://github.com/netdata/netdata) | 1.25 | 1.67 | 1.56 | 4.05 | 3.3% | 4.3% | 1672 / 1000 | 6.0% |
| [flutter/flutter](https://github.com/flutter/flutter) | 1.24 | 1.24 | 0.58 | – | 0.0% | 2.3% | 3158 / 2551 | 60.0% ⚠ |
| [swiftlang/swift](https://github.com/swiftlang/swift) | 1.23 | 1.23 | 1.01 | 1.93 | 0.0% | 0.0% | 3385 / 2751 | 0.0% |
| [nextcloud/server](https://github.com/nextcloud/server) | 1.22 | 1.70 | 1.28 | 2.85 | 0.3% | 0.0% | 4324 / 2538 | 48.3% |
| [ant-design/ant-design](https://github.com/ant-design/ant-design) | 1.21 | 1.31 | 1.31 | 2.25 | 4.0% | 5.0% | 1179 / 899 | 7.7% |
| [bitcoin/bitcoin](https://github.com/bitcoin/bitcoin) | 1.21 | 1.21 | 1.17 | 1.65 | 0.0% | 0.0% | 775 / 640 | 0.0% |
| [denoland/deno](https://github.com/denoland/deno) | 1.19 | 1.20 | 1.22 | 1.74 | 2.7% | 0.4% | 1619 / 1345 | 0.3% |
| [huggingface/transformers](https://github.com/huggingface/transformers) | 1.18 | 1.18 | 1.17 | 2.32 | 2.3% | 13.7% | 1835 / 1558 | 3.0% |
| [rust-lang/rust](https://github.com/rust-lang/rust) | 1.17 | 1.16 | 1.19 | 0.95 | 0.0% | 1.3% | 4776 / 4110 | 0.3% |
| [protocolbuffers/protobuf](https://github.com/protocolbuffers/protobuf) | 1.16 | 1.16 | 1.13 | 1.06 | 0.0% | 0.0% | 1294 / 1120 | 0.0% |
| [vitejs/vite](https://github.com/vitejs/vite) | 1.13 | 1.24 | 1.30 | 1.40 | 2.0% | 2.3% | 628 / 508 | 9.4% |
| [django/django](https://github.com/django/django) | 1.13 | 1.13 | 1.25 | 1.80 | 0.3% | 0.0% | 410 / 362 | 0.0% |
| [nuxt/nuxt](https://github.com/nuxt/nuxt) | 1.13 | 1.13 | 1.24 | – | 0.0% | 1.0% | 1065 / 942 | 57.3% ⚠ |
| [moby/moby](https://github.com/moby/moby) | 1.12 | 1.48 | 1.63 | 1.10 | 0.7% | 2.3% | 902 / 611 | 0.0% |
| [FreeCAD/FreeCAD](https://github.com/FreeCAD/FreeCAD) | 1.12 | 1.34 | 1.33 | 1.50 | 1.0% | 1.7% | 1774 / 1322 | 0.0% |
| [milvus-io/milvus](https://github.com/milvus-io/milvus) | 1.09 | 1.07 | 1.00 | 6.73 | 7.7% | 33.0% | 2432 / 2276 | 4.3% |
| [vercel/next.js](https://github.com/vercel/next.js) | 1.07 | 1.09 | 0.96 | 3.27 | 10.3% | 6.7% | 2641 / 2418 | 3.0% |
| [nushell/nushell](https://github.com/nushell/nushell) | 1.07 | 1.05 | 1.04 | 3.55 | 0.7% | 4.3% | 742 / 707 | 13.3% |
| [nocodb/nocodb](https://github.com/nocodb/nocodb) | 1.07 | 0.97 | 2.21 | 2.33 | 0.3% | 0.7% | 748 / 770 | 8.3% |
| [excalidraw/excalidraw](https://github.com/excalidraw/excalidraw) | 1.05 | 1.03 | 1.03 | 6.33 | 1.2% | 8.0% | 164 / 159 | 1.4% |
| [etcd-io/etcd](https://github.com/etcd-io/etcd) | 1.05 | 1.05 | 0.93 | 1.18 | 0.0% | 0.0% | 413 / 395 | 13.6% |
| [freqtrade/freqtrade](https://github.com/freqtrade/freqtrade) | 1.04 | 1.04 | 0.83 | – | 1.0% | 0.0% | 386 / 371 | 82.0% ⚠ |
| [pola-rs/polars](https://github.com/pola-rs/polars) | 0.99 | 0.97 | 0.96 | 1.24 | 0.7% | 7.0% | 1570 / 1620 | 2.3% |
| [ionic-team/ionic-framework](https://github.com/ionic-team/ionic-framework) | 0.97 | 1.19 | 1.97 | 2.08 | 1.0% | 1.4% | 371 / 312 | 5.3% |
| [tensorflow/tensorflow](https://github.com/tensorflow/tensorflow) | 0.97 | 0.97 | 1.16 | 1.55 | 0.0% | 0.0% | 6586 / 6816 | 0.0% |
| [prometheus/prometheus](https://github.com/prometheus/prometheus) | 0.96 | 1.25 | 1.08 | 1.06 | 1.7% | 3.3% | 831 / 664 | 8.0% |
| [php/php-src](https://github.com/php/php-src) | 0.95 | 0.95 | 1.24 | 1.47 | 0.0% | 0.0% | 1019 / 1077 | 0.0% |
| [puppeteer/puppeteer](https://github.com/puppeteer/puppeteer) | 0.91 | 0.99 | 1.01 | 1.18 | 0.3% | 0.0% | 486 / 490 | 40.0% |
| [fastapi/fastapi](https://github.com/fastapi/fastapi) | 0.90 | 1.24 | 1.09 | 2.88 | 12.2% | 0.4% | 461 / 372 | 3.8% |
| [pingcap/tidb](https://github.com/pingcap/tidb) | 0.87 | 0.71 | 0.61 | 3.18 | 17.7% | 1.0% | 1532 / 2161 | 38.0% |
| [godotengine/godot](https://github.com/godotengine/godot) | 0.85 | 0.85 | 0.79 | 0.98 | 0.0% | 0.0% | 2104 / 2461 | 0.0% |
| [istio/istio](https://github.com/istio/istio) | 0.85 | 0.92 | 0.57 | 0.96 | 0.0% | 1.3% | 1510 / 1644 | 0.0% |
| [scikit-learn/scikit-learn](https://github.com/scikit-learn/scikit-learn) | 0.85 | 0.84 | 0.82 | 0.82 | 2.3% | 2.0% | 529 / 630 | 22.0% |
| [bevyengine/bevy](https://github.com/bevyengine/bevy) | 0.84 | 0.85 | 0.85 | 1.09 | 0.0% | 0.0% | 1189 / 1393 | 1.7% |
| [commaai/openpilot](https://github.com/commaai/openpilot) | 0.83 | 0.83 | 0.75 | 1.05 | 1.0% | 0.3% | 779 / 934 | 0.0% |
| [backstage/backstage](https://github.com/backstage/backstage) | 0.78 | 0.76 | 0.57 | 1.50 | 4.7% | 20.3% | 1303 / 1715 | 32.3% |
| [ansible/ansible](https://github.com/ansible/ansible) | 0.76 | 0.76 | 0.57 | 0.75 | 0.3% | 4.7% | 431 / 568 | 0.0% |
| [babel/babel](https://github.com/babel/babel) | 0.75 | 1.12 | 0.80 | 0.86 | 0.5% | 6.5% | 331 / 296 | 17.3% |
| [trpc/trpc](https://github.com/trpc/trpc) | 0.73 | 0.52 | 0.53 | 1.39 | 30.5% | 58.6% | 125 / 242 | 31.3% |
| [pixijs/pixijs](https://github.com/pixijs/pixijs) | 0.66 | 0.66 | 0.64 | 3.21 | 22.8% | 34.6% | 123 / 185 | 0.0% |
| [tauri-apps/tauri](https://github.com/tauri-apps/tauri) | 0.65 | 0.69 | 0.73 | 1.08 | 0.4% | 0.0% | 442 / 645 | 14.3% |
| [halo-dev/halo](https://github.com/halo-dev/halo) | 0.64 | 0.63 | 0.60 | 1.86 | 9.0% | 1.1% | 317 / 505 | 3.7% |
| [chakra-ui/chakra-ui](https://github.com/chakra-ui/chakra-ui) | 0.63 | 0.42 | 0.14 | 0.52 | 0.0% | 0.7% | 93 / 220 | 43.7% |
| [obsproject/obs-studio](https://github.com/obsproject/obs-studio) | 0.62 | 0.62 | 0.57 | 0.74 | 0.0% | 0.0% | 235 / 377 | 0.3% |
| [mpv-player/mpv](https://github.com/mpv-player/mpv) | 0.62 | 0.63 | 0.82 | 0.85 | 0.0% | 0.0% | 312 / 492 | 0.0% |
| [files-community/Files](https://github.com/files-community/Files) | 0.61 | 0.75 | 0.94 | 2.16 | 0.4% | 1.0% | 278 / 372 | 1.0% |
| [medusajs/medusa](https://github.com/medusajs/medusa) | 0.57 | 0.61 | 0.66 | 0.50 | 2.7% | 9.7% | 1144 / 1863 | 7.3% |
| [aquasecurity/trivy](https://github.com/aquasecurity/trivy) | 0.57 | 0.67 | 0.69 | 0.67 | 1.1% | 4.5% | 301 / 448 | 14.7% |
| [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) | 0.54 | 0.61 | 0.59 | 0.73 | 0.0% | 0.0% | 209 / 344 | 0.0% |
| [mui/material-ui](https://github.com/mui/material-ui) | 0.53 | 0.64 | 0.59 | 0.90 | 3.0% | 6.0% | 805 / 1266 | 44.0% |
| [helix-editor/helix](https://github.com/helix-editor/helix) | 0.52 | 0.51 | 0.91 | 0.60 | 0.0% | 0.0% | 141 / 274 | 13.1% |
| [NervJS/taro](https://github.com/NervJS/taro) | 0.47 | 0.47 | 0.11 | 0.68 | 5.4% | 4.2% | 74 / 158 | 0.3% |
| [openbq-org/OpenBB](https://github.com/openbq-org/OpenBB) | 0.46 | 0.46 | 0.11 | 4.28 | 2.6% | 18.8% | 144 / 315 | 0.0% |
| [tailwindlabs/tailwindcss](https://github.com/tailwindlabs/tailwindcss) | 0.45 | 0.45 | 0.50 | 0.40 | 3.9% | 1.2% | 155 / 341 | 3.7% |
| [gradio-app/gradio](https://github.com/gradio-app/gradio) | 0.41 | 0.43 | 0.58 | 1.53 | 12.4% | 36.5% | 343 / 794 | 2.3% |
| [pytorch/pytorch](https://github.com/pytorch/pytorch) | 0.40 | 0.72 | 1.27 | 0.88 | 2.5% | 8.3% | 165 / 228 | 32.2% |
| [gatsbyjs/gatsby](https://github.com/gatsbyjs/gatsby) | 0.35 | 0.37 | 0.43 | 0.86 | 5.0% | 0.0% | 20 / 54 | 31.5% |
| [react/react](https://github.com/react/react) | 0.34 | 0.33 | 0.27 | 0.57 | 3.4% | 13.7% | 319 / 954 | 1.0% |
| [sveltejs/svelte](https://github.com/sveltejs/svelte) | 0.30 | 0.29 | 0.27 | 0.37 | 0.4% | 2.7% | 332 / 1162 | 16.0% |
| [jekyll/jekyll](https://github.com/jekyll/jekyll) | 0.24 | 0.24 | 0.13 | 0.41 | 0.0% | 0.0% | 9 / 37 | 0.0% |
| [appsmithorg/appsmith](https://github.com/appsmithorg/appsmith) | 0.23 | 0.29 | 0.24 | 1.14 | 11.7% | 44.3% | 387 / 1336 | 0.3% |
| [Kong/kong](https://github.com/Kong/kong) | 0.14 | 0.11 | 0.06 | 0.26 | 0.0% | 0.0% | 55 / 488 | 17.7% |
| [odoo/odoo](https://github.com/odoo/odoo) | 0.12 | 0.12 | 1022.89 | 0.01 | 0.0% | 0.0% | 1 / 8 | 0.0% |
| [mindsdb/mindshub](https://github.com/mindsdb/mindshub) | 0.04 | 0.04 | 0.04 | 37.99 | 27.3% | 19.4% | 22 / 493 | 0.0% |
| [portainer/portainer](https://github.com/portainer/portainer) | 0.01 | 0.01 | 1.85 | 2.07 | 25.0% | 23.0% | 4 / 292 | 0.0% |

## Organizations ranked by AI velocity

`ai_velocity_score` is the mean percentile rank of non-automation merged-PR growth, PR-lines growth and visible AI share. Org type (company vs foundation/community) comes from the org profile; check it before outreach.

| Org | Name | Website | PRs × | Lines × | AI share | Score | Description |
|---|---|---|---:|---:|---:|---:|---|
| [TriliumNext](https://github.com/TriliumNext) | Trilium Next | https://triliumnotes.org | 399.18 | 637.99 | 34.3% | 0.97 | The community developing Trilium Notes, an open-source knowledge base and note-taking appl |
| [remotion-dev](https://github.com/remotion-dev) | Remotion | https://remotion.dev | 7.02 | 15.63 | 61.7% | 0.96 | Make videos programmatically |
| [webpack](https://github.com/webpack) | webpack | https://webpack.js.org | 13.32 | 26.86 | 34.0% | 0.95 |  |
| [pnpm](https://github.com/pnpm) | pnpm | https://pnpm.io | 16.07 | 72.48 | 21.0% | 0.92 | Fast, disk space efficient package manager |
| [cypress-io](https://github.com/cypress-io) | Cypress.io | https://cypress.io | 3.82 | 8.91 | 73.3% | 0.92 | Easily create tests for your modern web applications, debug them visually, and automatical |
| [ClickHouse](https://github.com/ClickHouse) | ClickHouse | https://clickhouse.com | 2.96 | 21.53 | 39.7% | 0.91 | The leading database for AI |
| [microsoft](https://github.com/microsoft) | Microsoft | https://opensource.microsoft.com | 2.53 | 20.72 | 51.4% | 0.91 | Open source projects and samples from Microsoft |
| [n8n-io](https://github.com/n8n-io) | n8n - Workflow Automation | https://n8n.io | 3.49 | 11.02 | 49.3% | 0.90 | Free and open fair-code licensed node based Workflow Automation Tool. |
| [PostHog](https://github.com/PostHog) | PostHog | https://posthog.com | 10.00 | 24.09 | 19.0% | 0.90 | The single platform to analyze, test, observe, and deploy new features |
| [JetBrains](https://github.com/JetBrains) | JetBrains | https://jetbrains.com/opensource | 556.27 | 16.43 | 18.3% | 0.89 | JetBrains Open Source |
| [logseq](https://github.com/logseq) | Logseq | https://logseq.com | 12.16 | 5.44 | 24.3% | 0.86 | A privacy-first, open-source platform for knowledge management and collaboration. |
| [pandas-dev](https://github.com/pandas-dev) | pandas | http://pandas.pydata.org | 2.21 | 6.16 | 58.7% | 0.86 | Powerful data manipulation tools for Python |
| [mattermost](https://github.com/mattermost) | Mattermost | https://mattermost.com | 1.78 | 13.30 | 55.7% | 0.85 | Mattermost is a secure collaboration platform for connecting your teams, tools and process |
| [appwrite](https://github.com/appwrite) | Appwrite | https://appwrite.io | 4.62 | 8.75 | 19.0% | 0.85 | Build like a team of hundreds_ |
| [outline](https://github.com/outline) | Outline | https://www.getoutline.com | 6.32 | 5.33 | 21.7% | 0.84 | We're building an open source collaborative knowledge base for modern teams |
| [vlang](https://github.com/vlang) | The V Programming Language | https://vlang.io | 3.78 | 16.19 | 13.0% | 0.83 | Simple, fast, safe, compiled language for developing maintainable software |
| [TryGhost](https://github.com/TryGhost) | Ghost | https://ghost.org | 3.57 | 17.98 | 11.7% | 0.82 | Turn your audience into a business.  Publishing, newsletters, memberships and subscription |
| [storybookjs](https://github.com/storybookjs) | Storybook | https://storybook.js.org | 2.19 | 5.53 | 25.0% | 0.80 | Build bulletproof user interfaces |
| [chatwoot](https://github.com/chatwoot) | Chatwoot | www.chatwoot.com | 2.64 | 3.38 | 34.0% | 0.78 | The modern, AI-powered, open-source, self-hosted customer support platform. |
| [supabase](https://github.com/supabase) | Supabase | https://supabase.com | 2.12 | 9.44 | 16.3% | 0.78 | The Postgres Development Platform. |

⚠ = more than half the base-period PRs were automation (dependabot, renovate…); the non-automation columns fall back to all merged PRs and lines are omitted.

## Marker discovery (to tune `ai_markers.py`)

Branch prefixes in merged PRs since 2025:

| Prefix | PRs | AI-flagged |
|---|---:|---:|
| `fix/` | 10452 | 158 |
| `dependabot/` | 6621 | 2 |
| `renovate/` | 5133 | 0 |
| `feat/` | 2578 | 35 |
| `chore/` | 2498 | 40 |
| `docs/` | 1733 | 34 |
| `backport/` | 1147 | 0 |
| `feature/` | 886 | 20 |
| `codex/` | 804 | 803 |
| `refactor/` | 703 | 14 |
| `test/` | 698 | 9 |
| `dbeaver/` | 671 | 0 |
| `trop/` | 611 | 0 |
| `mergify/` | 538 | 2 |
| `claude/` | 513 | 513 |

Bot PR authors:

| Bot | PRs | AI-flagged |
|---|---:|---:|
| `dependabot` | 21909 | 2 |
| `renovate` | 12907 | 0 |
| `copybara-service` | 5825 | 0 |
| `github-actions` | 3582 | 1 |
| `trop` | 1741 | 0 |
| `mergify` | 1621 | 2 |
| `backportbot` | 655 | 0 |
| `depfu` | 630 | 0 |
| `backportbot-nextcloud` | 542 | 0 |
| `copilot-swe-agent` | 274 | 274 |
| `metabase-bot` | 267 | 0 |
| `allcontributors` | 239 | 0 |
| `dependabot-preview` | 209 | 0 |
| `dionisio-bot` | 178 | 0 |
| `neovim-backports` | 175 | 0 |

## Caveats

- Markers catch only AI use that leaves a trace (agent accounts, agent branch names, tool footers, co-author trailers). Most AI-assisted work leaves none, so the AI share is a **floor**.
- Since the speed fix, PR text markers (e.g. the Claude Code footer) are checked on only 15 of the 50 sampled PRs per month (`pr_sample.body_checked`), so the **PR AI share is understated**. Commit share checks every sampled message and is the better gauge.
- n8n's `codex/<version>` docs branches and any agent marker dated before the agent shipped are excluded from every AI share.
- **Selection bias:** repos were chosen by today's stars. That favors projects whose popularity surged in the AI era (n8n, supabase, remotion) and can inflate both acceleration and the growth–AI correlation. Next step: a cohort chosen by 2021–22 PR activity.
- The repos are top-starred, org-owned, PR-driven codebases created before 2021. That is a fixed cohort, not a random sample of GitHub.
- Non-automation merged PRs = exact merged count × (1 − automation share of the 50-PR sample). Lines changed = median lines per sampled non-automation PR × non-automation merged PRs. The median resists vendored-dependency PRs of millions of lines.
- Commits count only the default branch. Squash-merge repos record one commit per PR.
