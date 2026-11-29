# Pilot: AI coding agents and change activity in 50 large repos

Data through **Oct 2026**. Exact monthly counts from GitHub search and commit history. Line counts and AI markers come from a sample of up to 50 merged PRs and 50 commits per repo-month. Indexed series are the **median across repos** of each repo's own value relative to its 2021–22 average, so a single giant repo cannot dominate.

## Trend-break test (last 6 months vs the 2021–2024 trend + seasonality, extrapolated)

| Series | Actual index | Trend index | Excess over trend |
|---|---:|---:|---:|
| Non-automation merged PRs (est.) | 141 | 137 | +2% |
| Commits | 122 | 110 | +10% |
| Non-automation PR lines changed (est.) | 227 | 117 | +94% |

## Is AI the cause? Dose-response across repos

Repos are grouped by their recent visible AI-marker share (max of PR and commit share, last 6 months). Each group is compared on the same calendar months (Jan–Sep) of 2024 and 2026, using non-automation PRs and commits only.

| Group | Repos | Median PR lines 2024 → 2026 | Median commit lines 2024 → 2026 | Merged PRs × | Commits × | Repos with larger PRs | Members |
|---|---:|---:|---:|---:|---:|---:|---|
| A: <1% markers | 12 | 19 → 25 (+32%) | 22 → 26 (+18%) | 1.01 | 0.92 | 10/12 | django, node, tauri, tensorflow, bitcoin, puppeteer, protobuf, yt-dlp, kubernetes, godot, obs-studio, swift |
| B: 1–10% markers | 19 | 29 → 36 (+24%) | 31 → 39 (+26%) | 1.14 | 1.17 | 14/19 | freeCodeCamp, tailwindcss, pytorch, vite, prometheus, neovim, scikit-learn, svelte, material-ui, excalidraw, moby, nest, deno, opencv, rust, ant-design, flutter, ansible, netdata |
| C: ≥10% markers | 19 | 30 → 61 (+103%) | 30 → 61 (+103%) | 1.30 | 1.21 | 19/19 | grafana, next.js, vscode, hugo, redis, electron, supabase, mermaid, fastapi, react, strapi, core, remotion, n8n, cpython, transformers, bootstrap, storybook, OpenBB |

Read this as: if AI drove the change, the effect should grow with AI intensity (dose-response). Repos with near-zero markers still show some PR-size growth (unmarked AI use, or a general trend), so the gap between groups is the stronger evidence, not the absolute growth.

In group C, PRs **without** a visible marker also grew (median 30 → 59 lines), so the jump is repo-wide and not just the marked AI PRs entering the sample. That fits heavy unmarked AI use in those repos, but selection bias (see caveats) could also produce it.

## AI adoption: when it started, who is adopting

Built from the coding-agent markers in the PR and commit samples (non-automation only). Agent-named markers dated before the agent existed are excluded. Interactive version: the **AI adoption** tab of the site.

- **Before 2025 there is nothing:** 0 coding markers in 2021–2024 across all sampled PRs and commits.
- **First signals:** copilot May 2025, claude Jul 2025, gemini Aug 2025, cursor Nov 2025, other Jan 2026, codex Feb 2026 (month the agent's cumulative markers in the sample reach 3).
- **First sustained use:** Apr 2025. 19 repos had passed onset by the end of 2025, 39 of 50 by Oct 2026. (Onset is dated to the first marked month of the qualifying window, so it can precede an agent's first-seen month.)
- **Takeoff: Feb 2026.** The marked share of sampled work went 1.7% → 4.7% in one month and reached 13% by Oct 2026 (PRs 11%, commits 14%).
- **Behaviour moved with it:** the median repo's PR size, indexed to its own 2021–24 average, was 86 in Jun 2025 and 173 in Oct 2026 (single months are noisy; the site shows a 3-month smooth).

### Adoption stages

Recent window May 2026 – Oct 2026. *Marker share* is PRs or commits, whichever is higher, with a 90% Wilson interval. *Authors* = distinct people with marked work (an agent bot counts once). Embedded = lower bound ≥15% and ≥10 authors; Adopting = lower bound ≥5% and ≥5 authors; Experimenting = sustained onset but below that; None yet = no sustained run (a 3-month window with ≥3 markers and ≥1% share).

| Stage | Repo | Onset | Marker share [90% CI] | Authors | Top agent | PR size 2024 → 2026 | Quadrant |
|---|---|---|---:|---:|---|---:|---|
| Embedded | [remotion-dev/remotion](https://github.com/remotion-dev/remotion) | Jun 2025 | 62% [58%–67%] PRs | 11 | codex | 44 → 100 (×2.28) | Disclosed adopter |
| Embedded | [n8n-io/n8n](https://github.com/n8n-io/n8n) | Nov 2025 | 52% [47%–57%] commits | 49 | claude | 53 → 147 (×2.77) | Disclosed adopter |
| Embedded | [microsoft/vscode](https://github.com/microsoft/vscode) | May 2025 | 52% [47%–57%] commits | 36 | copilot | 15 → 108 (×7.20) | Disclosed adopter |
| Embedded | [electron/electron](https://github.com/electron/electron) | Dec 2025 | 38% [31%–47%] PRs | 12 | claude | 39 → 83 (×2.13) | Disclosed adopter |
| Embedded | [storybookjs/storybook](https://github.com/storybookjs/storybook) | Aug 2025 | 25% [21%–29%] commits | 13 | claude | 24 → 121 (×5.04) | Disclosed adopter |
| Embedded | [home-assistant/core](https://github.com/home-assistant/core) | Jun 2025 | 25% [21%–29%] commits | 28 | claude | 8 → 13 (×1.62) | Disclosed adopter |
| Embedded | [strapi/strapi](https://github.com/strapi/strapi) | Jan 2026 | 21% [17%–25%] commits | 17 | claude | 54 → 159 (×2.94) | Disclosed adopter |
| Adopting | [mermaid-js/mermaid](https://github.com/mermaid-js/mermaid) | Nov 2025 | 26% [22%–31%] PRs | 8 | claude | 34 → 127 (×3.73) | Disclosed adopter |
| Adopting | [supabase/supabase](https://github.com/supabase/supabase) | Jul 2025 | 16% [13%–20%] commits | 25 | claude | 14 → 61 (×4.36) | Disclosed adopter |
| Adopting | [python/cpython](https://github.com/python/cpython) | Nov 2025 | 16% [13%–20%] commits | 9 | claude | 26 → 37 (×1.42) | Marker-only |
| Adopting | [grafana/grafana](https://github.com/grafana/grafana) | Feb 2026 | 14% [11%–18%] commits | 26 | claude | 21 → 69 (×3.29) | Disclosed adopter |
| Adopting | [huggingface/transformers](https://github.com/huggingface/transformers) | Feb 2026 | 14% [11%–17%] commits | 16 | claude | 12 → 28 (×2.33) | Disclosed adopter |
| Adopting | [react/react](https://github.com/react/react) | Jun 2026 | 14% [11%–18%] commits | 11 | claude | 65 → 121 (×1.86) | Disclosed adopter |
| Adopting | [openbq-org/OpenBB](https://github.com/openbq-org/OpenBB) | Sep 2026 | 19% [10%–32%] commits | 6 | claude | 291 → 118 (×0.41) | Marker-only |
| Adopting | [redis/redis](https://github.com/redis/redis) | May 2025 | 12% [9.2%–15%] commits | 20 | claude | 34 → 41 (×1.21) | Marker-only |
| Adopting | [vercel/next.js](https://github.com/vercel/next.js) | Nov 2025 | 11% [8.2%–14%] PRs | 16 | codex | 25 → 82 (×3.28) | Disclosed adopter |
| Adopting | [pytorch/pytorch](https://github.com/pytorch/pytorch) | Mar 2026 | 8.4% [6.1%–11%] commits | 18 | claude | 35 → 48 (×1.37) | Marker-only |
| Adopting | [excalidraw/excalidraw](https://github.com/excalidraw/excalidraw) | Apr 2026 | 8.0% [5.1%–12%] commits | 9 | claude | 35 → 222 (×6.36) | Disclosed adopter |
| Experimenting | [gohugoio/hugo](https://github.com/gohugoio/hugo) | Dec 2025 | 27% [22%–32%] commits | 2 | claude | 40 → 70 (×1.75) | Disclosed adopter |
| Experimenting | [fastapi/fastapi](https://github.com/fastapi/fastapi) | Jun 2026 | 18% [14%–23%] PRs | 2 | codex | 24 → 38 (×1.56) | Disclosed adopter |
| Experimenting | [twbs/bootstrap](https://github.com/twbs/bootstrap) | Nov 2025 | 17% [13%–21%] commits | 4 | claude | 5 → 43 (×8.60) | Disclosed adopter |
| Experimenting | [mui/material-ui](https://github.com/mui/material-ui) | Jan 2026 | 6.3% [4.3%–9.1%] commits | 11 | claude | 20 → 35 (×1.75) | Disclosed adopter |
| Experimenting | [ant-design/ant-design](https://github.com/ant-design/ant-design) | Jul 2025 | 6.2% [4.1%–9.3%] commits | 13 | claude | 21 → 32 (×1.52) | Disclosed adopter |
| Experimenting | [netdata/netdata](https://github.com/netdata/netdata) | Apr 2025 | 5.4% [3.4%–8.3%] commits | 5 | copilot | 36 → 127 (×3.48) | Disclosed adopter |
| Experimenting | [ansible/ansible](https://github.com/ansible/ansible) | Jun 2026 | 4.7% [2.7%–8.2%] commits | 7 | claude | 23 → 21 (×0.91) | Holdout |
| Experimenting | [tailwindlabs/tailwindcss](https://github.com/tailwindlabs/tailwindcss) | Jan 2026 | 4.2% [2.2%–7.9%] PRs | 6 | claude | 86 → 79 (×0.92) | Holdout |
| Experimenting | [prometheus/prometheus](https://github.com/prometheus/prometheus) | Mar 2026 | 3.6% [2.2%–5.9%] commits | 11 | claude | 46 → 42 (×0.92) | Holdout |
| Experimenting | [flutter/flutter](https://github.com/flutter/flutter) | Jul 2025 | 3.5% [1.9%–6.4%] commits | 7 | gemini | 40 → 45 (×1.14) | Holdout |
| Experimenting | [nestjs/nest](https://github.com/nestjs/nest) | Jun 2026 | 3.3% [1.7%–6.3%] commits | 4 | claude | 16 → 61 (×3.70) | Hidden adopter? |
| Experimenting | [scikit-learn/scikit-learn](https://github.com/scikit-learn/scikit-learn) | Apr 2026 | 3.0% [1.6%–5.4%] PRs | 6 | claude | 16 → 19 (×1.15) | Holdout |
| Experimenting | [sveltejs/svelte](https://github.com/sveltejs/svelte) | Feb 2026 | 3.1% [1.6%–5.9%] commits | 3 | claude | 46 → 50 (×1.07) | Holdout |
| Experimenting | [neovim/neovim](https://github.com/neovim/neovim) | Mar 2026 | 2.8% [1.6%–4.8%] commits | 1 | claude | 26 → 32 (×1.23) | Holdout |
| Experimenting | [denoland/deno](https://github.com/denoland/deno) | Nov 2025 | 2.7% [1.5%–4.9%] PRs | 4 | codex | 45 → 82 (×1.83) | Hidden adopter? |
| Experimenting | [vitejs/vite](https://github.com/vitejs/vite) | Jul 2025 | 2.7% [1.5%–4.9%] commits | 12 | claude | 20 → 20 (×1.00) | Holdout |
| Experimenting | [moby/moby](https://github.com/moby/moby) | Jul 2026 | 2.6% [1.4%–4.7%] commits | 2 | claude | 28 → 32 (×1.14) | Holdout |
| Experimenting | [opencv/opencv](https://github.com/opencv/opencv) | Apr 2026 | 1.7% [0.8%–3.4%] commits | 6 | claude | 22 → 38 (×1.75) | Hidden adopter? |
| Experimenting | [freeCodeCamp/freeCodeCamp](https://github.com/freeCodeCamp/freeCodeCamp) | Sep 2025 | 1.4% [0.6%–3.1%] commits | 6 | claude | 14 → 8 (×0.55) | Holdout |
| Experimenting | [rust-lang/rust](https://github.com/rust-lang/rust) | Jun 2026 | 1.3% [0.6%–2.9%] commits | 2 | claude | 65 → 56 (×0.87) | Holdout |
| Experimenting | [puppeteer/puppeteer](https://github.com/puppeteer/puppeteer) | Jan 2026 | 0.6% [0.1%–2.8%] PRs | 1 | cursor | 28 → 51 (×1.79) | Hidden adopter? |
| None yet | [tauri-apps/tauri](https://github.com/tauri-apps/tauri) | – | 0.5% [0.1%–2.0%] PRs | 1 | claude | 30 → 41 (×1.37) | Holdout |
| None yet | [nodejs/node](https://github.com/nodejs/node) | – | 0.4% [0.1%–1.8%] PRs | 2 | claude | 12 → 23 (×1.84) | Hidden adopter? |
| None yet | [django/django](https://github.com/django/django) | – | 0.3% [0.1%–1.5%] PRs | 1 | codex | 16 → 24 (×1.42) | Holdout |
| None yet | [kubernetes/kubernetes](https://github.com/kubernetes/kubernetes) | – | 0.3% [0.1%–1.5%] PRs | 1 | claude | 22 → 62 (×2.79) | Hidden adopter? |
| None yet | [swiftlang/swift](https://github.com/swiftlang/swift) | – | 0.0% [0.0%–0.9%] PRs | 0 | – | 30 → 50 (×1.67) | Hidden adopter? |
| None yet | [protocolbuffers/protobuf](https://github.com/protocolbuffers/protobuf) | – | 0.0% [0.0%–0.9%] PRs | 0 | – | 30 → 36 (×1.18) | Holdout |
| None yet | [obsproject/obs-studio](https://github.com/obsproject/obs-studio) | – | 0.0% [0.0%–1.1%] PRs | 0 | – | 11 → 13 (×1.18) | Holdout |
| None yet | [bitcoin/bitcoin](https://github.com/bitcoin/bitcoin) | – | 0.0% [0.0%–0.9%] PRs | 0 | – | 12 → 17 (×1.42) | Holdout |
| None yet | [godotengine/godot](https://github.com/godotengine/godot) | – | 0.0% [0.0%–0.9%] PRs | 0 | – | 9 → 10 (×1.06) | Holdout |
| None yet | [tensorflow/tensorflow](https://github.com/tensorflow/tensorflow) | – | 0.0% [0.0%–0.9%] PRs | 0 | – | 37 → 46 (×1.23) | Holdout |
| None yet | [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) | – | 0.0% [0.0%–1.6%] PRs | 0 | – | 22 → 21 (×0.93) | Holdout |

### Disclosed use vs changed behaviour

High markers = share ≥5%; changed behaviour = median PR size ≥×1.5 vs the same months of 2024. Before agents, the same two-year ratio (May 2022 → Oct 2024) had quartiles ×0.79 / ×1.07 / ×1.42, so a single repo's shift is noisy.

- **Disclosed adopter** (high markers, bigger PRs, 20): ant-design, bootstrap, core, electron, excalidraw, fastapi, grafana, hugo, material-ui, mermaid, n8n, netdata, next.js, react, remotion, storybook, strapi, supabase, transformers, vscode
- **Hidden adopter?** (few markers, but PRs grew: a lead to check, not a finding, 7): deno, kubernetes, nest, node, opencv, puppeteer, swift
- **Marker-only** (high markers, PR size flat, 4): OpenBB, cpython, pytorch, redis
- **Holdout** (few markers, PR size flat, 19): ansible, bitcoin, django, flutter, freeCodeCamp, godot, moby, neovim, obs-studio, prometheus, protobuf, rust, scikit-learn, svelte, tailwindcss, tauri, tensorflow, vite, yt-dlp

Markers measure **disclosure, not use**: autocomplete, chat-assisted edits and agents committing under a human's name leave no trace. *None yet* means none visible. Squash merges drop commit trailers, which is why the stage uses PRs or commits, whichever shows more.

Spearman correlation between per-repo non-automation merged-PR growth and recent AI-marker share: **ρ = 0.43**.

![activity](activity_index.png)

![ai share](ai_share.png)

![ai by agent](ai_by_agent.png)

![pr size](pr_size.png)

![acceleration](acceleration_vs_ai.png)

## Per-repo acceleration (last 6 months vs same months two years earlier)

| Repo | Non-automation merged PRs × | All merged PRs × | Commits × | Lines × | AI PR share | AI commit share | Merged (recent / base) | Base automation |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [remotion-dev/remotion](https://github.com/remotion-dev/remotion) | 7.02 | 6.95 | 3.07 | 15.63 | 61.7% | 16.7% | 3081 / 443 | 2.3% |
| [twbs/bootstrap](https://github.com/twbs/bootstrap) | 3.56 | 3.56 | 4.15 | – | 5.9% | 14.8% | 427 / 120 | 60.9% ⚠ |
| [n8n-io/n8n](https://github.com/n8n-io/n8n) | 3.49 | 5.12 | 4.57 | 11.02 | 5.0% | 49.3% | 8755 / 1711 | 7.0% |
| [nestjs/nest](https://github.com/nestjs/nest) | 3.45 | 3.45 | 2.60 | – | 0.0% | 2.0% | 1024 / 297 | 81.5% ⚠ |
| [microsoft/vscode](https://github.com/microsoft/vscode) | 2.53 | 2.63 | 2.60 | 20.72 | 3.9% | 51.4% | 10750 / 4092 | 0.0% |
| [redis/redis](https://github.com/redis/redis) | 2.34 | 2.38 | 2.16 | 2.05 | 9.0% | 12.0% | 392 / 165 | 0.0% |
| [storybookjs/storybook](https://github.com/storybookjs/storybook) | 2.19 | 2.05 | 1.98 | 5.53 | 10.7% | 25.0% | 1250 / 611 | 17.7% |
| [opencv/opencv](https://github.com/opencv/opencv) | 2.17 | 2.17 | 2.02 | 3.98 | 1.0% | 1.7% | 919 / 423 | 0.0% |
| [supabase/supabase](https://github.com/supabase/supabase) | 2.12 | 2.20 | 2.20 | 9.44 | 7.3% | 16.3% | 3638 / 1651 | 0.3% |
| [electron/electron](https://github.com/electron/electron) | 2.00 | 2.00 | 1.73 | – | 13.3% | 31.0% | 3193 / 1594 | 63.3% ⚠ |
| [mermaid-js/mermaid](https://github.com/mermaid-js/mermaid) | 1.66 | 1.49 | 1.18 | 5.51 | 21.1% | 15.0% | 293 / 196 | 26.7% |
| [python/cpython](https://github.com/python/cpython) | 1.60 | 1.60 | 1.24 | – | 1.3% | 16.0% | 7151 / 4467 | 55.7% ⚠ |
| [home-assistant/core](https://github.com/home-assistant/core) | 1.59 | 1.64 | 1.60 | 3.43 | 14.7% | 23.7% | 11905 / 7270 | 1.0% |
| [strapi/strapi](https://github.com/strapi/strapi) | 1.56 | 1.77 | 1.47 | 4.49 | 2.7% | 18.7% | 983 / 555 | 0.0% |
| [neovim/neovim](https://github.com/neovim/neovim) | 1.49 | 1.42 | 1.47 | 1.66 | 1.3% | 2.7% | 1750 / 1234 | 17.0% |
| [gohugoio/hugo](https://github.com/gohugoio/hugo) | 1.45 | 1.62 | 1.15 | 2.68 | 6.3% | 21.5% | 270 / 167 | 15.0% |
| [grafana/grafana](https://github.com/grafana/grafana) | 1.44 | 1.40 | 1.66 | 5.61 | 6.7% | 14.0% | 7617 / 5432 | 12.0% |
| [nodejs/node](https://github.com/nodejs/node) | 1.37 | 1.47 | 1.69 | 2.56 | 0.3% | 0.3% | 1836 / 1246 | 10.7% |
| [freeCodeCamp/freeCodeCamp](https://github.com/freeCodeCamp/freeCodeCamp) | 1.37 | 1.49 | 1.50 | 0.69 | 0.7% | 1.3% | 1806 / 1216 | 0.0% |
| [kubernetes/kubernetes](https://github.com/kubernetes/kubernetes) | 1.25 | 1.25 | 1.36 | 3.39 | 0.3% | 0.0% | 2248 / 1795 | 0.0% |
| [netdata/netdata](https://github.com/netdata/netdata) | 1.25 | 1.67 | 1.56 | 4.05 | 3.3% | 4.3% | 1672 / 1000 | 6.0% |
| [flutter/flutter](https://github.com/flutter/flutter) | 1.24 | 1.24 | 0.58 | – | 0.0% | 2.3% | 3158 / 2551 | 60.0% ⚠ |
| [swiftlang/swift](https://github.com/swiftlang/swift) | 1.23 | 1.23 | 1.01 | 1.93 | 0.0% | 0.0% | 3385 / 2751 | 0.0% |
| [ant-design/ant-design](https://github.com/ant-design/ant-design) | 1.21 | 1.31 | 1.31 | 2.25 | 4.0% | 5.0% | 1179 / 899 | 7.7% |
| [bitcoin/bitcoin](https://github.com/bitcoin/bitcoin) | 1.21 | 1.21 | 1.17 | 1.65 | 0.0% | 0.0% | 775 / 640 | 0.0% |
| [denoland/deno](https://github.com/denoland/deno) | 1.19 | 1.20 | 1.22 | 1.74 | 2.7% | 0.4% | 1619 / 1345 | 0.3% |
| [huggingface/transformers](https://github.com/huggingface/transformers) | 1.18 | 1.18 | 1.17 | 2.32 | 2.3% | 13.7% | 1835 / 1558 | 3.0% |
| [rust-lang/rust](https://github.com/rust-lang/rust) | 1.17 | 1.16 | 1.19 | 0.95 | 0.0% | 1.3% | 4776 / 4110 | 0.3% |
| [protocolbuffers/protobuf](https://github.com/protocolbuffers/protobuf) | 1.16 | 1.16 | 1.13 | 1.06 | 0.0% | 0.0% | 1294 / 1120 | 0.0% |
| [vitejs/vite](https://github.com/vitejs/vite) | 1.13 | 1.24 | 1.30 | 1.40 | 2.0% | 2.3% | 628 / 508 | 9.4% |
| [django/django](https://github.com/django/django) | 1.13 | 1.13 | 1.25 | 1.80 | 0.3% | 0.0% | 410 / 362 | 0.0% |
| [moby/moby](https://github.com/moby/moby) | 1.12 | 1.48 | 1.63 | 1.10 | 0.7% | 2.3% | 902 / 611 | 0.0% |
| [vercel/next.js](https://github.com/vercel/next.js) | 1.07 | 1.09 | 0.96 | 3.27 | 10.3% | 6.7% | 2641 / 2418 | 3.0% |
| [excalidraw/excalidraw](https://github.com/excalidraw/excalidraw) | 1.05 | 1.03 | 1.03 | 6.33 | 1.2% | 8.0% | 164 / 159 | 1.4% |
| [tensorflow/tensorflow](https://github.com/tensorflow/tensorflow) | 0.97 | 0.97 | 1.16 | 1.55 | 0.0% | 0.0% | 6586 / 6816 | 0.0% |
| [prometheus/prometheus](https://github.com/prometheus/prometheus) | 0.96 | 1.25 | 1.08 | 1.06 | 1.7% | 3.3% | 831 / 664 | 8.0% |
| [puppeteer/puppeteer](https://github.com/puppeteer/puppeteer) | 0.91 | 0.99 | 1.01 | 1.18 | 0.3% | 0.0% | 486 / 490 | 40.0% |
| [fastapi/fastapi](https://github.com/fastapi/fastapi) | 0.90 | 1.24 | 1.09 | 2.88 | 12.2% | 0.4% | 461 / 372 | 3.8% |
| [godotengine/godot](https://github.com/godotengine/godot) | 0.85 | 0.85 | 0.79 | 0.98 | 0.0% | 0.0% | 2104 / 2461 | 0.0% |
| [scikit-learn/scikit-learn](https://github.com/scikit-learn/scikit-learn) | 0.85 | 0.84 | 0.82 | 0.82 | 2.3% | 2.0% | 529 / 630 | 22.0% |
| [ansible/ansible](https://github.com/ansible/ansible) | 0.76 | 0.76 | 0.57 | 0.75 | 0.3% | 4.7% | 431 / 568 | 0.0% |
| [tauri-apps/tauri](https://github.com/tauri-apps/tauri) | 0.65 | 0.69 | 0.73 | 1.08 | 0.4% | 0.0% | 442 / 645 | 14.3% |
| [obsproject/obs-studio](https://github.com/obsproject/obs-studio) | 0.62 | 0.62 | 0.57 | 0.74 | 0.0% | 0.0% | 235 / 377 | 0.3% |
| [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) | 0.54 | 0.61 | 0.59 | 0.73 | 0.0% | 0.0% | 209 / 344 | 0.0% |
| [mui/material-ui](https://github.com/mui/material-ui) | 0.53 | 0.64 | 0.59 | 0.90 | 3.0% | 6.0% | 805 / 1266 | 44.0% |
| [openbq-org/OpenBB](https://github.com/openbq-org/OpenBB) | 0.46 | 0.46 | 0.11 | 4.28 | 2.6% | 18.8% | 144 / 315 | 0.0% |
| [tailwindlabs/tailwindcss](https://github.com/tailwindlabs/tailwindcss) | 0.45 | 0.45 | 0.50 | 0.40 | 3.9% | 1.2% | 155 / 341 | 3.7% |
| [pytorch/pytorch](https://github.com/pytorch/pytorch) | 0.40 | 0.72 | 1.27 | 0.88 | 2.5% | 8.3% | 165 / 228 | 32.2% |
| [react/react](https://github.com/react/react) | 0.34 | 0.33 | 0.27 | 0.57 | 3.4% | 13.7% | 319 / 954 | 1.0% |
| [sveltejs/svelte](https://github.com/sveltejs/svelte) | 0.30 | 0.29 | 0.27 | 0.37 | 0.4% | 2.7% | 332 / 1162 | 16.0% |

## Organizations ranked by AI velocity

`ai_velocity_score` is the mean percentile rank of non-automation merged-PR growth, PR-lines growth and visible AI share. Org type (company vs foundation/community) comes from the org profile; check it before outreach.

| Org | Name | Website | PRs × | Lines × | AI share | Score | Description |
|---|---|---|---:|---:|---:|---:|---|
| [remotion-dev](https://github.com/remotion-dev) | Remotion | https://remotion.dev | 7.02 | 15.63 | 61.7% | 0.99 | Make videos programmatically |
| [microsoft](https://github.com/microsoft) | Microsoft | https://opensource.microsoft.com | 2.53 | 20.72 | 51.4% | 0.97 | Open source projects and samples from Microsoft |
| [n8n-io](https://github.com/n8n-io) | n8n - Workflow Automation | https://n8n.io | 3.49 | 11.02 | 49.3% | 0.96 | Free and open fair-code licensed node based Workflow Automation Tool. |
| [storybookjs](https://github.com/storybookjs) | Storybook | https://storybook.js.org | 2.19 | 5.53 | 25.0% | 0.89 | Build bulletproof user interfaces |
| [supabase](https://github.com/supabase) | Supabase | https://supabase.com | 2.12 | 9.44 | 16.3% | 0.86 | The Postgres Development Platform. |
| [mermaid-js](https://github.com/mermaid-js) | mermaid-js |  | 1.66 | 5.51 | 21.1% | 0.84 |  |
| [home-assistant](https://github.com/home-assistant) | Home Assistant | https://www.home-assistant.io | 1.59 | 3.43 | 23.7% | 0.80 | Open source home automation that puts local control and privacy first. Powered by a worldw |
| [strapi](https://github.com/strapi) | strapi | https://strapi.io | 1.56 | 4.49 | 18.7% | 0.80 | Build powerful back-end with no effort. |
| [grafana](https://github.com/grafana) | Grafana Labs | https://grafana.com | 1.44 | 5.61 | 14.0% | 0.77 | Grafana Labs is behind leading open source projects Grafana and Loki, and the creator of t |
| [gohugoio](https://github.com/gohugoio) | GoHugo.io | gohugo.io | 1.45 | 2.68 | 21.5% | 0.75 | A Fast and Flexible Static Site Generator built with love in GoLang |
| [redis](https://github.com/redis) | Redis | https://redis.io | 2.34 | 2.05 | 12.0% | 0.71 |  |
| [opencv](https://github.com/opencv) | OpenCV | https://opencv.org | 2.17 | 3.98 | 1.7% | 0.64 |  |
| [netdata](https://github.com/netdata) | netdata | https://www.netdata.cloud | 1.25 | 4.05 | 4.3% | 0.63 |  |
| [excalidraw](https://github.com/excalidraw) | Excalidraw | https://excalidraw.com | 1.05 | 6.33 | 8.0% | 0.61 | Excalidraw is a whiteboard tool that lets you easily sketch diagrams that have a hand-draw |
| [huggingface](https://github.com/huggingface) | Hugging Face | https://huggingface.co/ | 1.18 | 2.32 | 13.7% | 0.60 | The AI community building the future. |
| [electron ⚠](https://github.com/electron) | Electron | https://electronjs.org | 2.00 | – | 31.0% | 0.59 | Build cross platform desktop apps with JavaScript, HTML, and CSS |
| [openbq-org](https://github.com/openbq-org) | openbq-org |  | 0.46 | 4.28 | 18.8% | 0.58 |  |
| [twbs ⚠](https://github.com/twbs) | Bootstrap | https://getbootstrap.com | 3.56 | – | 14.8% | 0.58 | Source code and more for the most popular front-end framework in the world. |
| [vercel](https://github.com/vercel) | Vercel | https://vercel.com | 1.07 | 3.27 | 10.3% | 0.56 | Agentic infrastructure for every app and agent. |
| [ant-design](https://github.com/ant-design) | Ant Design Team | https://ant.design | 1.21 | 2.25 | 5.0% | 0.56 | A UI Design Language |

⚠ = more than half the base-period PRs were automation (dependabot, renovate…); the non-automation columns fall back to all merged PRs and lines are omitted.

## Marker discovery (to tune `ai_markers.py`)

Branch prefixes in merged PRs since 2025:

| Prefix | PRs | AI-flagged |
|---|---:|---:|
| `fix/` | 3632 | 59 |
| `renovate/` | 1798 | 0 |
| `dependabot/` | 1653 | 0 |
| `feat/` | 759 | 16 |
| `chore/` | 732 | 16 |
| `trop/` | 611 | 0 |
| `docs/` | 531 | 16 |
| `codex/` | 329 | 329 |
| `sebbie/` | 278 | 1 |
| `feature/` | 278 | 3 |
| `dwelle/` | 226 | 0 |
| `changeset-release/` | 207 | 0 |
| `depfu/` | 197 | 0 |
| `orkon/` | 193 | 0 |
| `release/` | 184 | 0 |

Bot PR authors:

| Bot | PRs | AI-flagged |
|---|---:|---:|
| `dependabot` | 6021 | 0 |
| `renovate` | 4593 | 0 |
| `copybara-service` | 3191 | 0 |
| `trop` | 1741 | 0 |
| `github-actions` | 1329 | 1 |
| `depfu` | 630 | 0 |
| `neovim-backports` | 175 | 0 |
| `electron-roller` | 170 | 0 |
| `release-please` | 151 | 0 |
| `copilot-swe-agent` | 124 | 124 |
| `n8n-assistant` | 112 | 2 |
| `code-infra-renovate` | 92 | 0 |
| `grafana-pr-automation` | 61 | 0 |
| `auto-submit` | 51 | 0 |
| `claude` | 48 | 48 |

## Caveats

- Markers catch only AI use that leaves a trace (agent accounts, agent branch names, tool footers, co-author trailers). Most AI-assisted work leaves none, so the AI share is a **floor**.
- Since the speed fix, PR text markers (e.g. the Claude Code footer) are checked on only 15 of the 50 sampled PRs per month (`pr_sample.body_checked`), so the **PR AI share is understated**. Commit share checks every sampled message and is the better gauge.
- n8n's `codex/<version>` docs branches and any agent marker dated before the agent shipped are excluded from every AI share.
- **Selection bias:** repos were chosen by today's stars. That favors projects whose popularity surged in the AI era (n8n, supabase, remotion) and can inflate both acceleration and the growth–AI correlation. Next step: a cohort chosen by 2021–22 PR activity.
- The repos are top-starred, org-owned, PR-driven codebases created before 2021. That is a fixed cohort, not a random sample of GitHub.
- Non-automation merged PRs = exact merged count × (1 − automation share of the 50-PR sample). Lines changed = median lines per sampled non-automation PR × non-automation merged PRs. The median resists vendored-dependency PRs of millions of lines.
- Commits count only the default branch. Squash-merge repos record one commit per PR.
