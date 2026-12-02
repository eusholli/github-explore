/* AI adoption view. Loaded before app.js and uses its helpers (D, M, S, $, css, esc, num, median,
   quantile, mount, setOpt, base, lineS, endLabel, bandS, spaghetti, highlights, ttFormatter,
   hlColor, toggleHl, rng, smoothArr, fmtN, fmtX, fmtPctAbs). */
"use strict";

const AG_LABEL = { claude: "Claude", codex: "Codex", copilot: "Copilot", cursor: "Cursor", gemini: "Gemini", other: "Other" };
const AX_NOTES = {
  score: "Stages run left to right. Within a stage, repos are ordered by marker share (lower bound of the 90% interval), then by number of authors, then by months since onset. Use the other buttons to see which part of that ranking moves each repo.",
  intensity: "Share of sampled PRs or commits (whichever is higher) with a coding-agent marker over the last 6 months, on a log axis. The whiskers are the 90% Wilson interval. Repos with no markers sit on the left edge.",
  breadth: "Distinct people behind marked PRs or commits in the last 6 months. An agent bot account counts as one. A high share with few authors means one enthusiast, not a team.",
  onset: "First month of sustained use: a 3-month window with ≥3 markers and ≥1% of the sample. Repos without sustained use sit on the right, under \"None yet\".",
  size: "Median non-automation PR size over the last 6 months ÷ the same months of 2024 (log axis). The shaded band is the middle half of the same two-year ratio measured before agents existed. Past ×1.5 the shift counts as changed behaviour.",
};
const STAGE_TIP = [
  "no sustained run of markers",
  "sustained markers, but below the Adopting bar",
  "lower bound ≥5% and ≥5 authors",
  "lower bound ≥15% and ≥10 authors",
];

const AP = () => D.adoption.params;
const AS = (r) => D.adoption.summary[r];
const AX = (r) => D.adoption.series[r];
const agColor = (a) => css("--ag-" + a);
const stColor = (s) => css("--st-" + s);
const pct = (v, d = 1) => (num(v) ? (v * 100 >= 10 || d === 0 ? (v * 100).toFixed(0) : (v * 100).toFixed(d)) + "%" : "–");
const ym = (s) => { if (!s) return "–"; const [y, m] = s.split("-"); return ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][+m - 1] + " " + y; };
const short = (r) => r.split("/")[1];
const adoptionRepos = () => scopeRepos().filter((r) => AS(r));

function pooled(repos) {
  const n = M.length, z = () => new Array(n).fill(0), o = { pn: z(), pk: z(), cn: z(), ck: z(), n: z(), k: z() };
  for (const a of AP().agents) o[a] = z();
  for (const r of repos) {
    const s = AX(r);
    for (let i = 0; i < n; i++) {
      o.pn[i] += s.pr_n[i]; o.pk[i] += s.pr_ai[i]; o.cn[i] += s.c_n[i]; o.ck[i] += s.c_ai[i];
      for (const a of AP().agents) o[a][i] += s[a][i];
    }
  }
  for (let i = 0; i < n; i++) { o.n[i] = o.pn[i] + o.cn[i]; o.k[i] = o.pk[i] + o.ck[i]; }
  o.share = o.k.map((k, i) => (o.n[i] ? k / o.n[i] : null));
  o.first = {};
  for (const a of AP().agents) { let c = 0; for (let i = 0; i < n; i++) { c += o[a][i]; if (c >= 3) { o.first[a] = i; break; } } }
  // takeoff: first month whose share is >=2% and at least double the mean of the 3 months before it
  o.takeoff = null;
  for (let i = 3; i < n; i++) {
    const prev = (o.share[i - 1] + o.share[i - 2] + o.share[i - 3]) / 3;
    if (o.share[i] >= 0.02 && o.share[i] >= 2 * prev) { o.takeoff = i; o.prev3 = prev; break; }
  }
  return o;
}
const onsetIdx = (r) => (AS(r).onset ? M.indexOf(AS(r).onset) : null);
function trailing(r, w = 3) {
  const s = AX(r);
  return M.map((_, i) => {
    if (i < w - 1) return null;
    let k = 0, n = 0;
    for (let j = i - w + 1; j <= i; j++) { k += s.pr_ai[j] + s.c_ai[j]; n += s.pr_n[j] + s.c_n[j]; }
    return n ? k / n : null;
  });
}
function recentPrs(r) {
  const a = D.series[r][FI.prs_merged].slice(-6).filter(num);
  return a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0;
}
function sizeIndex(r) {
  const a = D.series[r][FI.pr_med];
  const b = a.filter((v, i) => num(v) && +M[i].slice(0, 4) <= 2024);
  const bm = b.length ? b.reduce((x, y) => x + y, 0) / b.length : null;
  return a.map((v) => (num(v) && bm ? (v / bm) * 100 : null));
}
function itemTip(r) {
  const s = AS(r);
  const rows = [
    ["Stage", AP().stages[s.stage]],
    ["Onset", s.onset ? ym(s.onset) : "none yet"],
    ["Marker share", `${pct(s.intensity)} (${pct(s.lo)}–${pct(s.hi)}) of ${s.source}`],
    ["Authors", String(s.breadth)],
    ["Top agent", s.top_agent ? AG_LABEL[s.top_agent] : "–"],
    ["PR size", s.size_shift ? `${fmtN(s.size_base)} → ${fmtN(s.size_recent)} lines (${fmtX(s.size_shift)})` : "–"],
    ["Quadrant", s.quadrant],
  ];
  return `<div class="tt"><div class="h">${esc(r)}</div>` +
    rows.map(([k, v]) => `<div class="r"><b>${esc(v)}</b><span>${esc(k)}</span></div>`).join("") + "</div>";
}
const ttBox = () => ({
  trigger: "item", confine: true, backgroundColor: css("--surface-1"), borderColor: css("--border"),
  textStyle: { color: css("--text-primary"), fontSize: 12 },
});
function valAxis(type, min, max, fmt, name) {
  const t2 = css("--text-secondary");
  return {
    type, min, max, name: name || "", nameLocation: "middle", nameGap: 28, nameTextStyle: { color: t2 },
    axisLine: { lineStyle: { color: css("--axis") } }, axisTick: { show: false },
    axisLabel: { color: t2, formatter: fmt, hideOverlap: true }, splitLine: { lineStyle: { color: css("--grid") } },
  };
}

// ---------- tiles ----------
function renderATiles(repos, P) {
  const e = S.to;
  const ons = repos.map(onsetIdx).filter((i) => i !== null).sort((a, b) => a - b);
  const third = ons.length >= 3 ? ons[2] : null;
  const stg = [0, 0, 0, 0]; for (const r of repos) stg[AS(r).stage]++;
  const sizeNow = median(repos.map((r) => mean(sizeIndex(r).slice(Math.max(0, e - 5), e + 1))));
  const tiles = [
    ["Sustained AI coding began", ons.length ? ym(M[ons[0]]) : "–", third !== null ? `first repo · 3 repos by ${ym(M[third])}` : "first repo"],
    ["Takeoff", P.takeoff !== null ? ym(M[P.takeoff]) : "–", P.takeoff !== null ? `marked share ${pct(P.share[P.takeoff])}, over 2× its prior 3-month average (${pct(P.prev3)})` : "no takeoff month yet"],
    ["Marked share, " + ym(M[e]), pct(P.share[e]), `PRs ${pct(P.pn[e] ? P.pk[e] / P.pn[e] : null)} · commits ${pct(P.cn[e] ? P.ck[e] / P.cn[e] : null)}`],
    ["Repos with sustained use", `${ons.filter((i) => i <= e).length} / ${repos.length}`, `${repos.length - ons.length} with no visible use yet`],
    ["Adopting or embedded", String(stg[2] + stg[3]), `${stg[3]} embedded · ${stg[2]} adopting · ${stg[1]} experimenting`],
    ["Median PR size", num(sizeNow) ? fmtX(sizeNow / 100) : "–", "median repo, last 6 mo vs its 2021–24 average"],
  ];
  $("a-tiles").innerHTML = tiles.map(([k, v, d]) =>
    `<div class="tile"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div><div class="d">${esc(d)}</div></div>`).join("");
}

// ---------- 1 · timeline ----------
function renderATime(P) {
  const ags = AP().agents;
  const o = base();
  o.xAxis.boundaryGap = true;
  o.yAxis.axisLabel.formatter = (v) => v + "%";
  o.grid = { left: 48, right: 24, top: 28, bottom: 32 };
  const share = (arr) => rng(arr.map((k, i) => (P.n[i] ? +((k / P.n[i]) * 100).toFixed(2) : null)));
  o.series = ags.map((a, j) => ({
    type: "bar", name: AG_LABEL[a], id: "ag-" + a, stack: "ai", data: share(P[a]), barCategoryGap: "18%",
    itemStyle: { color: agColor(a), borderColor: css("--surface-1"), borderWidth: 1, borderRadius: j === ags.length - 1 ? [3, 3, 0, 0] : 0 },
    emphasis: { focus: "none" },
  }));
  if (P.takeoff !== null && P.takeoff >= S.from && P.takeoff <= S.to) {
    o.series[0].markLine = {
      silent: true, symbol: "none", lineStyle: { color: css("--text-primary"), type: "solid", width: 1 },
      label: { formatter: "Takeoff " + ym(M[P.takeoff]), color: css("--text-primary"), position: "insideEndTop", fontSize: 12 },
      data: [{ xAxis: P.takeoff - S.from }],
    };
  }
  o.tooltip.axisPointer = { type: "shadow", shadowStyle: { color: css("--ghost") } };
  o.tooltip.formatter = (ps) => {
    const i = ps[0].dataIndex + S.from;
    const rows = [[pct(P.share[i]), "All coding markers", css("--text-primary")],
      [pct(P.pn[i] ? P.pk[i] / P.pn[i] : null), "of PRs", null], [pct(P.cn[i] ? P.ck[i] / P.cn[i] : null), "of commits", null]];
    for (const a of [...ags].reverse()) if (P[a][i]) rows.push([`${P[a][i]}`, AG_LABEL[a] + " items", agColor(a)]);
    rows.push([fmtN(P.n[i]), "items sampled", null]);
    return `<div class="tt"><div class="h">${esc(ym(M[i]))}</div>` + rows.map(([v, k, c]) =>
      `<div class="r"><b>${esc(v)}</b>${c ? `<i style="background:${c}"></i>` : "<i></i>"}<span>${esc(k)}</span></div>`).join("") + "</div>";
  };
  setOpt("a-time", o);
  $("a-agents-legend").innerHTML = ags.map((a) =>
    `<span><i style="background:${agColor(a)}"></i>${esc(AG_LABEL[a])}${P.first[a] !== undefined ? ` <span class="flabel">first seen ${esc(ym(M[P.first[a]]))}</span>` : ""}</span>`).join("");
  const pre = P.share.slice(0, M.indexOf("2025-01")).filter(num);
  const preMax = pre.length ? Math.max(...pre) : 0;
  const firstAg = Object.entries(P.first).sort((a, b) => a[1] - b[1])[0];
  $("a-t-time").textContent = `Coding-agent markers are ${preMax < 0.001 ? "absent" : "near zero (≤" + pct(preMax) + ")"} from 2021 through 2024. ` +
    (firstAg ? `They first appear in ${ym(M[firstAg[1]])} (${AG_LABEL[firstAg[0]]}). ` : "") +
    (P.takeoff !== null ? `Use takes off in ${ym(M[P.takeoff])}, the first month the marked share passed 2% and was more than double its average over the previous 3 months (${pct(P.prev3)} → ${pct(P.share[P.takeoff])}). It reaches ${pct(P.share[M.length - 1])} by ${ym(M[M.length - 1])}. ` : "") +
    (() => { const tot = ags.map((g) => [g, P[g].slice(S.from, S.to + 1).reduce((x, y) => x + y, 0)]).sort((x, y) => y[1] - x[1]);
      const all = tot.reduce((x, y) => x + y[1], 0);
      return all ? `${AG_LABEL[tot[0][0]]} accounts for ${pct(tot[0][1] / all, 0)} of marked items, ${AG_LABEL[tot[1][0]]} for ${pct(tot[1][1] / all, 0)}. ` : ""; })() +
    agentMixShift(P, ags);
}

// agent mix in the first agent-era calendar year vs the last month in range, top two agents of each
function agentMixShift(P, ags) {
  const y0 = M.findIndex((m) => m >= "2025-01"), last = S.to;
  const y1 = M.findIndex((m) => m >= "2026-01") - 1;
  if (y0 < 0 || y1 < y0 || last <= y1 || S.from > y0) return "";
  const mix = (a, b) => { const t = ags.map((g) => [g, P[g].slice(a, b + 1).reduce((x, y) => x + y, 0)]); const all = t.reduce((x, y) => x + y[1], 0);
    return all ? t.sort((x, y) => y[1] - x[1]).map(([g, v]) => [g, v / all]) : null; };
  const m0 = mix(y0, y1), m1 = mix(last, last);
  if (!m0 || !m1) return "";
  const f = (m) => m.slice(0, 2).map(([g, v]) => `${AG_LABEL[g]} ${pct(v, 0)}`).join(", ");
  const share = (m, g) => pct((m.find((x) => x[0] === g) || [g, 0])[1], 0);
  return `The mix has moved fast: in ${M[y0].slice(0, 4)} the leaders were ${f(m0)}; in ${ym(M[last])} they were ${f(m1)} (${AG_LABEL[m0[0][0]]} ${share(m1, m0[0][0])}). ` +
    `Part of that shift is disclosure, not use: some tools add a co-author trailer by default (Claude Code), while others, such as editor autocomplete, leave no trace.`;
}

// ---------- 2 · repos past onset ----------
function renderAOnset(repos) {
  const ons = repos.map(onsetIdx);
  const cnt = M.map((_, i) => ons.filter((o) => o !== null && o <= i).length);
  const o = base();
  o.grid = { left: 44, right: 24, top: 16, bottom: 32 };
  o.yAxis.max = repos.length; o.yAxis.minInterval = 1;
  o.tooltip.formatter = ttFormatter((v) => `${v} of ${repos.length} repos`);
  o.series = [lineS("Repos with sustained use", rng(cnt), css("--series-1"), { step: "end", areaStyle: { color: css("--band") } })];
  setOpt("a-onset", o);
  const half = cnt.findIndex((c) => c >= repos.length / 2);
  const y1 = M.indexOf("2026-01");
  $("a-t-onset").textContent = `${cnt[M.length - 1]} of ${repos.length} repos now show sustained use, ${y1 >= 0 ? cnt[y1 - 1] : "–"} of them before 2026. ` +
    (half >= 0 ? `Half the sample had started by ${ym(M[half])}.` : "Fewer than half have started.");
}

// ---------- 3 · PR size index ----------
function renderASize(repos) {
  const arrs = repos.map((r) => smoothArr(sizeIndex(r), 3));
  const med = M.map((_, i) => median(arrs.map((a) => a[i])));
  const lo = M.map((_, i) => quantile(arrs.map((a) => a[i]), 0.25));
  const hi = M.map((_, i) => quantile(arrs.map((a) => a[i]), 0.75));
  const o = base();
  o.grid = { left: 44, right: 24, top: 16, bottom: 32 };
  o.yAxis.scale = true;
  o.tooltip.formatter = ttFormatter((v) => v.toFixed(0));
  o.series = [
    ...bandS("sz", rng(lo), rng(hi)),
    lineS("Median repo (2021–24 = 100)", rng(med), css("--agg"), { id: "agg", markLine: {
      silent: true, symbol: "none", lineStyle: { color: css("--axis"), type: "solid", width: 1 }, label: { show: false }, data: [{ yAxis: 100 }] } }),
    ...highlights((r) => rng(smoothArr(sizeIndex(r), 3))),
  ];
  setOpt("a-size", o);
  const at = (m) => med[M.indexOf(m)];
  $("a-t-size").textContent = `Median PR size held near its 2021–24 level until mid-2025 (${fmtN(at("2025-06"))} in Jun 2025), then climbed to ${fmtN(med[M.length - 1])} by ${ym(M[M.length - 1])}. The rise tracks the marker curve above. 3-month smoothing; the band spans the middle half of repos.`;
}

// ---------- 4 · progression strip (beeswarm) ----------
function stripMetric(r) {
  const s = AS(r), p = AP();
  switch (S.ax) {
    case "intensity": return Math.max(s.intensity, 0.001);
    case "breadth": return s.breadth;
    case "onset": return s.onset ? M.indexOf(s.onset) : M.length + 2;
    case "size": return s.size_shift || null;
    default: return s.score;
  }
}
function stripAxis(repos) {
  const vals = repos.map(stripMetric).filter(num), p = AP();
  switch (S.ax) {
    case "intensity": return { type: "log", min: 0.001, max: 1, fmt: (v) => (v <= 0.001 ? "0" : pct(v, 1)), name: "Marker share, last 6 months (log)" };
    case "breadth": return { type: "value", min: 0, max: Math.ceil(Math.max(...vals) / 10) * 10, fmt: (v) => v, name: "Distinct people with marked work, last 6 months" };
    case "onset": {
      const lo = Math.min(...vals) - 2;
      return { type: "value", min: lo, max: M.length + 4, fmt: (v) => (v > M.length ? "None yet" : M[Math.round(v)] && M[Math.round(v)].endsWith("-01") || Math.round(v) === lo + 2 ? ym(M[Math.round(v)]) : ""), name: "Sustained-onset month", interval: 1 };
    }
    case "size": return { type: "log", min: Math.min(...vals) / 1.2, max: Math.max(...vals) * 1.2, fmt: (v) => "×" + (+v.toPrecision(2)), name: "Median PR size, last 6 months ÷ same months 2024 (log)" };
    default: return { type: "value", min: 0, max: 4, interval: 1, fmt: () => "", name: "" };
  }
}
function beeswarm(items, ax, width, step) {
  const f = ax.type === "log" ? Math.log10 : (v) => v;
  const a = f(ax.min), b = f(ax.max);
  const px = (v) => ((f(v) - a) / (b - a)) * width;
  const placed = [];
  for (const it of [...items].sort((x, y) => x.v - y.v)) {
    it.px = px(it.v);
    for (let k = 0; ; k++) {
      const row = k === 0 ? 0 : (k % 2 ? (k + 1) / 2 : -k / 2);
      const y = row * step;
      if (!placed.some((q) => Math.abs(q.px - it.px) < q.rad + it.rad + 1.5 && Math.abs(q.y - y) < q.rad + it.rad + 1.5)) { it.y = y; break; }
    }
    placed.push(it);
  }
}
function renderAStrip(repos) {
  const el = $("a-strip"), grid = { left: 24, right: 24, top: 30, bottom: 48 };
  const W = Math.max(200, el.clientWidth - grid.left - grid.right), H = el.clientHeight - grid.top - grid.bottom;
  const ax = stripAxis(repos), p = AP();
  const maxPr = Math.max(...repos.map(recentPrs), 1);
  const items = [...repos].sort().map((r) => ({ r, v: stripMetric(r), rad: (8 + 14 * Math.sqrt(recentPrs(r) / maxPr)) / 2 }))
    .filter((it) => num(it.v));
  beeswarm(items, ax, W, 7);
  const hl = new Set(S.hl);
  const ends = new Set([...items].sort((a, b) => b.v - a.v).slice(0, 3).map((i) => i.r));
  const data = items.map((it) => {
    const s = AS(it.r), on = hl.has(it.r);
    return {
      name: it.r, value: [it.v, it.y], repo: it.r, symbolSize: it.rad * 2,
      itemStyle: { color: stColor(s.stage), borderColor: on ? css("--text-primary") : css("--surface-1"), borderWidth: on ? 2.5 : 1 },
      label: { show: on || ends.has(it.r), formatter: short(it.r), position: "top", distance: 3, color: css("--text-primary"), fontSize: 11 },
      z: on ? 5 : 3,
    };
  });
  const whisk = [];
  if (S.ax === "intensity") for (const it of items) {
    const s = AS(it.r);
    if (s.hi > 0) whisk.push([Math.max(s.lo, 0.001), it.y], [Math.max(s.hi, 0.001), it.y], ["-", "-"]);
  }
  const bands = [];
  const bandStyle = (i) => ({ color: i % 2 ? css("--ghost") : "transparent" });
  if (S.ax === "score") p.stages.forEach((name, i) => bands.push([{ xAxis: i, name, itemStyle: bandStyle(i),
    label: { show: true, position: "insideTop", color: css("--text-primary"), fontSize: 12, fontWeight: 600, distance: -18 } }, { xAxis: i + 1 }]));
  if (S.ax === "onset") bands.push([{ xAxis: M.length + 0.5, name: "None yet", itemStyle: { color: css("--ghost") },
    label: { show: true, position: "insideTop", color: css("--text-primary"), fontSize: 12, distance: -18 } }, { xAxis: M.length + 4 }]);
  if (S.ax === "size" && p.null_shift) bands.push([{ xAxis: p.null_shift.p25, name: "Before agents (middle half)", itemStyle: { color: css("--ghost") },
    label: { show: true, position: "insideTop", color: css("--text-secondary"), fontSize: 11, distance: -18 } }, { xAxis: p.null_shift.p75 }]);
  const lines = [];
  if (S.ax === "size") lines.push({ xAxis: p.quad[1], label: { formatter: "×" + p.quad[1], color: css("--text-secondary") } });
  if (S.ax === "intensity") lines.push({ xAxis: p.adopting[0], label: { formatter: "5%", color: css("--text-secondary") } },
    { xAxis: p.embedded[0], label: { formatter: "15%", color: css("--text-secondary") } });
  const c = mount("a-strip");
  if (!c._aClick) {
    c._aClick = true;
    c.on("click", (e) => { if (e.seriesId === "apts") { const r = e.data.repo; S.detail = r; if (!S.hl.includes(r)) toggleHl(r); else render(); } });
  }
  c.setOption({
    animationDuration: 300, animationDurationUpdate: 650, animationEasingUpdate: "cubicInOut",
    textStyle: { fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif' },
    grid, tooltip: { ...ttBox(), formatter: (e) => (e.seriesId === "apts" ? itemTip(e.data.repo) : "") },
    xAxis: { ...valAxis(ax.type, ax.min, ax.max, ax.fmt, ax.name), interval: ax.interval, splitLine: { show: S.ax !== "score" && S.ax !== "onset", lineStyle: { color: css("--grid") } } },
    yAxis: { type: "value", min: -H / 2, max: H / 2, show: false },
    series: [
      { type: "line", id: "whisk", data: whisk, showSymbol: false, silent: true, z: 2, connectNulls: false,
        lineStyle: { width: 1, color: css("--text-secondary") }, tooltip: { show: false },
        markArea: { silent: true, data: bands }, markLine: { silent: true, symbol: "none", lineStyle: { color: css("--axis"), type: "dashed" }, data: lines } },
      { type: "scatter", id: "apts", data, cursor: "pointer", emphasis: { scale: 1.15 }, labelLayout: { hideOverlap: true } },
    ],
  }, { notMerge: false });
  const stg = [0, 0, 0, 0]; for (const r of repos) stg[AS(r).stage]++;
  $("a-stage-legend").innerHTML = p.stages.map((n, i) =>
    `<span title="${esc(STAGE_TIP[i])}"><i class="dot" style="background:${stColor(i)}"></i>${esc(n)} <span class="flabel">${stg[i]}</span></span>`).join("") +
    `<span><i class="ring"></i>highlighted</span><span class="flabel">dot size = merged PRs / month</span>`;
  $("a-n-strip").textContent = AX_NOTES[S.ax] + " Stage rules: " + p.stages.map((n, i) => `${n}: ${STAGE_TIP[i]}`).join("; ") + ".";
  const by = (k) => [...repos].sort((a, b) => (AS(b)[k] || 0) - (AS(a)[k] || 0));
  const take = {
    score: `${stg[3]} embedded, ${stg[2]} adopting, ${stg[1]} experimenting and ${stg[0]} with no visible use. Furthest along: ${by("score").slice(0, 3).map(short).join(", ")}. Furthest behind: ${by("score").slice(-3).reverse().map(short).join(", ")}.`,
    intensity: `The median repo marks ${pct(median(repos.map((r) => AS(r).intensity)))} of its recent work. ${by("intensity").slice(0, 3).map((r) => `${short(r)} (${pct(AS(r).intensity, 0)})`).join(", ")} lead.`,
    breadth: `Widest use: ${by("breadth").slice(0, 3).map((r) => `${short(r)} (${AS(r).breadth} people)`).join(", ")}. ${repos.filter((r) => AS(r).intensity >= 0.15 && AS(r).breadth < 5).map(short).join(", ") || "No repo"} ${repos.filter((r) => AS(r).intensity >= 0.15 && AS(r).breadth < 5).length === 1 ? "has" : "have"} a high share driven by fewer than 5 people.`,
    onset: (() => { const o = repos.filter((r) => AS(r).onset).sort((a, b) => AS(a).onset.localeCompare(AS(b).onset)); return `Earliest sustained use: ${o.slice(0, 3).map((r) => `${short(r)} (${ym(AS(r).onset)})`).join(", ")}. Most recent: ${o.slice(-2).map((r) => `${short(r)} (${ym(AS(r).onset)})`).join(", ")}.`; })(),
    size: `PR size grew at least ×${p.quad[1]} in ${repos.filter((r) => (AS(r).size_shift || 0) >= p.quad[1]).length} of ${repos.length} repos. Before agents, the same two-year ratio had a median of ×${p.null_shift ? p.null_shift.p50 : "–"}.`,
  };
  $("a-t-strip").textContent = take[S.ax];
}

// ---------- 5 · markers vs behaviour ----------
function renderAQuad(repos) {
  const p = AP(), [qs, qz] = p.quad;
  const pts = repos.filter((r) => num(AS(r).size_shift));
  const xs = pts.map((r) => Math.max(AS(r).intensity, 0.001)), ys = pts.map((r) => AS(r).size_shift);
  const x0 = 0.0008, x1 = 1, y0 = Math.min(...ys, 1) / 1.15, y1 = Math.max(...ys) * 1.15;
  const hl = new Set(S.hl);
  const data = pts.map((r, i) => {
    const on = hl.has(r);
    return {
      name: r, repo: r, value: [xs[i], ys[i]], symbolSize: 11,
      itemStyle: { color: stColor(AS(r).stage), borderColor: on ? css("--text-primary") : css("--surface-1"), borderWidth: on ? 2.5 : 1 },
      label: { show: true, formatter: short(r), position: "right", distance: 4, color: on ? css("--text-primary") : css("--text-secondary"), fontSize: 11 },
      z: on ? 5 : 3,
    };
  });
  const corner = (name, a, b, pos) => [{ coord: a, name, itemStyle: { color: "transparent" },
    label: { show: true, position: pos, color: css("--text-primary"), fontSize: 12, fontWeight: 600 } }, { coord: b }];
  const c = mount("a-quad");
  if (!c._aClick) {
    c._aClick = true;
    c.on("click", (e) => { if (e.seriesId === "qpts") { const r = e.data.repo; S.detail = r; if (!S.hl.includes(r)) toggleHl(r); else render(); } });
  }
  const t2 = css("--text-secondary");
  setOpt("a-quad", {
    animationDuration: 300, textStyle: { fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif' },
    grid: { left: 60, right: 40, top: 16, bottom: 48 },
    tooltip: { ...ttBox(), formatter: (e) => (e.seriesId === "qpts" ? itemTip(e.data.repo) : "") },
    xAxis: valAxis("log", x0, x1, (v) => (v < 0.001 ? "0" : pct(v, 1)), "Visible AI-marker share, last 6 months (log)"),
    yAxis: { ...valAxis("log", y0, y1, (v) => "×" + (+v.toPrecision(2)), "PR size, last 6 mo ÷ same months 2024 (log)"), nameGap: 40 },
    series: [{
      type: "scatter", id: "qpts", data, cursor: "pointer", labelLayout: { hideOverlap: true }, emphasis: { scale: 1.2 },
      markLine: { silent: true, symbol: "none", lineStyle: { color: css("--axis"), type: "dashed" }, label: { color: t2 },
        data: [{ xAxis: qs, label: { formatter: pct(qs, 0) } }, { yAxis: qz, label: { formatter: "×" + qz } }, { yAxis: 1, lineStyle: { type: "solid" }, label: { formatter: "×1" } }] },
      markArea: { silent: true, data: [
        ...(p.null_shift ? [[{ yAxis: p.null_shift.p25, itemStyle: { color: css("--ghost") }, name: "", label: { show: false } }, { yAxis: p.null_shift.p75 }]] : []),
        corner("Hidden adopter?", [x0, y1], [qs, qz], "insideTopLeft"),
        corner("Disclosed adopter", [qs, y1], [x1, qz], "insideTopRight"),
        corner("Marker-only", [qs, qz], [x1, y0], "insideBottomRight"),
        corner("Holdout", [x0, qz], [qs, y0], "insideBottomLeft"),
      ] },
    }],
  });
  const q = (name) => repos.filter((r) => AS(r).quadrant === name);
  const dis = q("Disclosed adopter"), hid = q("Hidden adopter?"), hold = q("Holdout"), mo = q("Marker-only");
  const med = (a) => median(a.map((r) => AS(r).size_shift));
  $("a-t-quad").textContent = `Repos with high visible use (≥${pct(qs, 0)}) grew PR size a median ×${fmtX(med(repos.filter((r) => AS(r).intensity >= qs))).slice(1)}; the rest grew ×${fmtX(med(repos.filter((r) => AS(r).intensity < qs))).slice(1)}. ` +
    `${dis.length} disclosed adopters, ${hid.length} possible hidden adopters (${hid.map(short).join(", ") || "none"}), ${mo.length} marker-only and ${hold.length} holdouts.`;
  $("a-n-quad").textContent = `The dashed lines are the quadrant cutoffs: ${pct(qs, 0)} marker share and ×${qz} PR size. The grey band is the middle half of the same PR-size ratio measured ${p.null_shift ? ym(p.null_shift.window[0]) + " → " + ym(p.null_shift.window[1]) : "before agents"} (×${p.null_shift ? p.null_shift.p25 : "–"}–×${p.null_shift ? p.null_shift.p75 : "–"}). That is how much PR size moves over two years with no AI at all. Repos with no markers sit on the left edge. Dot colour = stage.`;
}

// ---------- 6 · adoption curves ----------
function renderACurves(repos) {
  const tr = Object.fromEntries(repos.map((r) => [r, trailing(r)]));
  const o = base();
  o.grid = { left: 48, right: 112, top: 16, bottom: 32 };
  o.yAxis.axisLabel.formatter = (v) => (v * 100).toFixed(0) + "%";
  o.tooltip.formatter = ttFormatter((v) => pct(v));
  if (S.align === "onset") {
    const ad = repos.filter((r) => onsetIdx(r) !== null);
    const maxT = Math.max(...ad.map((r) => M.length - 1 - onsetIdx(r)), 1);
    const xs = Array.from({ length: maxT + 7 }, (_, j) => j - 6);
    const fn = (r) => xs.map((d) => { const i = onsetIdx(r) + d; return i >= 0 && i < M.length ? tr[r][i] : null; });
    o.xAxis.data = xs.map((d) => (d > 0 ? "+" : "") + d);
    o.xAxis.axisLabel.formatter = (v) => (+v % 3 === 0 ? v + " mo" : "");
    const agg = xs.map((_, j) => { const col = ad.map((r) => fn(r)[j]).filter(num); return col.length >= 5 ? median(col) : null; });
    o.series = [...spaghetti(ad, fn), lineS("Median adopter", agg, css("--agg"), { id: "agg", lineStyle: { width: 2.5, color: css("--agg") }, endLabel: endLabel("Median"), z: 5,
      markLine: { silent: true, symbol: "none", lineStyle: { color: css("--axis"), type: "solid" }, label: { formatter: "onset", color: css("--text-secondary") }, data: [{ xAxis: "0" }] } }),
      ...highlights((r) => (onsetIdx(r) !== null ? fn(r) : []))];
    const at = (d) => agg[d + 6];
    $("a-t-curves").textContent = `Six months after onset, the median adopter marks ${pct(at(6))} of its work; at 12 months, ${pct(at(12))}. ${ad.length} repos have reached onset.`;
  } else {
    const fn = (r) => rng(tr[r]);
    const agg = rng(M.map((_, i) => { const col = repos.filter((r) => onsetIdx(r) !== null && onsetIdx(r) <= i).map((r) => tr[r][i]).filter(num); return col.length >= 5 ? median(col) : null; }));
    o.series = [...spaghetti(repos, fn), lineS("Median repo past onset", agg, css("--agg"), { id: "agg", lineStyle: { width: 2.5, color: css("--agg") }, endLabel: endLabel("Median adopter"), z: 5 }),
      ...highlights(fn)];
    const top = [...repos].sort((a, b) => (tr[b][M.length - 1] || 0) - (tr[a][M.length - 1] || 0)).slice(0, 3);
    $("a-t-curves").textContent = `Use is recent: the median adopter reached onset ${median(repos.filter((r) => AS(r).onset).map((r) => AS(r).tenure))} months before ${ym(M[M.length - 1])}. Highest trailing-3-month share now: ${top.map((r) => `${short(r)} ${pct(tr[r][M.length - 1], 0)}`).join(", ")}.`;
  }
  setOpt("a-curves", o);
}

// ---------- table + detail ----------
const ACOLS = [
  ["star", "", null],
  ["repo", "Repo", (r) => r],
  ["stage", "Stage", (r) => AS(r).stage],
  ["onset", "Onset", (r) => AS(r).onset || "9999"],
  ["intensity", "Marker share [90% CI]", (r) => AS(r).intensity],
  ["source", "From", (r) => AS(r).source],
  ["breadth", "Authors", (r) => AS(r).breadth],
  ["top_agent", "Top agent", (r) => AS(r).top_agent || "~"],
  ["size_shift", "PR size 2024 → 2026", (r) => AS(r).size_shift],
  ["quadrant", "Quadrant", (r) => AS(r).quadrant],
];
function renderATable(repos) {
  const col = ACOLS.find((c) => c[0] === S.asort) || ACOLS[2];
  const sorted = [...repos].sort((a, b) => {
    let x = col[2](a), y = col[2](b);
    if (S.asort === "stage") { x = AS(a).score; y = AS(b).score; }
    if (typeof x === "string") return S.adir * x.localeCompare(y);
    return S.adir * ((num(x) ? x : -Infinity) - (num(y) ? y : -Infinity));
  });
  const head = ACOLS.map(([k, label]) => k === "star" ? "<th></th>" :
    `<th data-k="${k}" class="${S.asort === k ? "sorted" : ""}">${esc(label)} ${S.asort === k ? `<span class="arr">${S.adir < 0 ? "▼" : "▲"}</span>` : ""}</th>`).join("");
  const body = sorted.map((r) => {
    const s = AS(r), c = hlColor(r);
    const cells = [
      `<td><button class="star ${c ? "on" : ""}" data-star="${esc(r)}" aria-label="Highlight ${esc(r)}">${c ? "★" : "☆"}</button></td>`,
      `<td><a href="https://github.com/${esc(r)}" target="_blank" rel="noopener">${esc(r)}</a></td>`,
      `<td><span class="stage"><i style="background:${stColor(s.stage)}"></i>${esc(AP().stages[s.stage])}</span></td>`,
      `<td>${esc(s.onset ? ym(s.onset) : "–")}</td>`,
      `<td>${esc(pct(s.intensity))} <span class="flabel">[${esc(pct(s.lo))}–${esc(pct(s.hi))}]</span></td>`,
      `<td class="muted">${esc(s.source)}</td>`,
      `<td>${s.breadth}</td>`,
      `<td>${esc(s.top_agent ? AG_LABEL[s.top_agent] : "–")}</td>`,
      `<td>${s.size_shift ? `${esc(fmtN(s.size_base))} → ${esc(fmtN(s.size_recent))} <span class="flabel">${esc(fmtX(s.size_shift))}</span>` : "–"}</td>`,
      `<td>${esc(s.quadrant)}</td>`,
    ];
    return `<tr data-repo="${esc(r)}" tabindex="0" class="${S.detail === r ? "sel" : ""}">${cells.join("")}</tr>`;
  }).join("");
  $("a-tbl").innerHTML = `<thead><tr>${head}</tr></thead><tbody>${body}</tbody>`;
}
function renderADetail() {
  const r = S.detail, box = $("a-detail");
  if (!r || !AS(r)) { box.hidden = true; return; }
  box.hidden = false;
  const s = AS(r), x = AX(r), ags = AP().agents;
  $("a-d-title").textContent = `AI detail: ${r}`;
  $("a-d-desc").textContent = `${AP().stages[s.stage]} · onset ${s.onset ? ym(s.onset) : "none yet"} · ${pct(s.intensity)} of recent ${s.source} marked (90% CI ${pct(s.lo)}–${pct(s.hi)}) · ${s.breadth} people · ` +
    ags.filter((a) => s.agents[a]).map((a) => `${AG_LABEL[a]} ${s.agents[a]}`).join(", ") + (ags.some((a) => s.agents[a]) ? " marked items in the last 6 months" : "no marked items in the last 6 months");
  const n = x.pr_n.map((v, i) => v + x.c_n[i]);
  const o = base();
  o.grid = { left: 44, right: 16, top: 12, bottom: 28 };
  o.xAxis.boundaryGap = true;
  o.yAxis.axisLabel.formatter = (v) => v + "%";
  o.tooltip.formatter = ttFormatter((v) => v.toFixed(1) + "%");
  o.series = ags.map((a, j) => ({
    type: "bar", name: AG_LABEL[a], stack: "ai", data: rng(x[a].map((k, i) => (n[i] && k ? +((k / n[i]) * 100).toFixed(2) : null))),
    itemStyle: { color: agColor(a), borderColor: css("--surface-1"), borderWidth: 1 }, barCategoryGap: "18%",
  }));
  const oi = onsetIdx(r);
  if (oi !== null && oi >= S.from && oi <= S.to) o.series[0].markLine = { silent: true, symbol: "none",
    lineStyle: { color: css("--text-primary"), type: "solid", width: 1 }, label: { formatter: "onset", color: css("--text-primary"), position: "insideEndTop" }, data: [{ xAxis: oi - S.from }] };
  setOpt("a-d-agents", o);
  const o2 = base();
  o2.grid = { left: 44, right: 16, top: 12, bottom: 28 };
  o2.yAxis.type = "log"; o2.yAxis.scale = true; o2.yAxis.axisLabel.formatter = fmtAxis;
  o2.tooltip.formatter = ttFormatter((v) => v.toFixed(0) + " lines");
  o2.series = [lineS("Median PR size", pos(rng(D.series[r][FI.pr_med])), css("--series-1"), { lineStyle: { width: 1.5, color: css("--series-1") } }),
    lineS("3-month average", pos(rng(smoothArr(D.series[r][FI.pr_med], 3))), css("--agg"), { lineStyle: { width: 2.5, color: css("--agg") } })];
  if (oi !== null && oi >= S.from && oi <= S.to) o2.series[0].markLine = { silent: true, symbol: "none",
    lineStyle: { color: css("--text-primary"), type: "solid", width: 1 }, label: { formatter: "onset", color: css("--text-primary"), position: "insideEndTop" }, data: [{ xAxis: oi - S.from }] };
  setOpt("a-d-size", o2);
  $("a-d-go").dataset.repo = r;
}
function renderAMethod() {
  const p = AP();
  $("a-method").innerHTML = [
    `<b>Coding markers</b> come from up to 50 merged PRs and 50 default-branch commits per repo-month, automation excluded. They cover agent bot authors (Copilot agent, Devin, Codex, Jules…), agent branch prefixes (<code>claude/</code>, <code>codex/</code>, <code>cursor/</code>…), and tool footers or co-author trailers (<i>Generated with Claude Code</i>, <code>noreply@anthropic.com</code>, <code>cursoragent@cursor.com</code>, <i>(aider)</i>).`,
    `<b>Sustained onset:</b> the first ${p.onset[0]}-month window with ≥${p.onset[1]} marked items and ≥${pct(p.onset[2], 0)} of the sample. The onset month is the first marked month in that window.`,
    `<b>Marker share:</b> the last 6 months (${ym(p.recent[0])} – ${ym(p.recent[1])}), using PRs or commits, whichever is higher. Many repos squash-merge and drop commit trailers, while others never use agent branches. The 90% interval is Wilson's.`,
    `<b>Stages:</b> ${p.stages.map((n, i) => `<i>${esc(n)}</i>, ${esc(STAGE_TIP[i])}`).join("; ")}. The bars use the interval's lower bound, so a share that is high only because of a small sample doesn't promote a repo.`,
    `<b>PR-size shift:</b> pooled median size of sampled non-automation PRs, ${ym(p.recent[0])}–${ym(p.recent[1])} vs ${ym(p.base[0])}–${ym(p.base[1])}. As a pre-agent control, the same two-year ratio measured ${p.null_shift ? ym(p.null_shift.window[0]) + " → " + ym(p.null_shift.window[1]) : ""} has quartiles ×${p.null_shift ? p.null_shift.p25 : "–"} / ×${p.null_shift ? p.null_shift.p50 : "–"} / ×${p.null_shift ? p.null_shift.p75 : "–"}.`,
    `<b>Quadrants:</b> high markers = share ≥${pct(p.quad[0], 0)}; changed behaviour = PR size ≥×${p.quad[1]}.`,
  ].map((t) => `<li>${t}</li>`).join("");
}

function renderAdoption() {
  const repos = adoptionRepos();
  $("subtitle").textContent = `When AI coding started, and how far each of ${repos.length} large, org-owned GitHub codebases has gone with it.`;
  if (!repos.length) { $("a-tiles").innerHTML = "<p>No repos match the filters.</p>"; return; }
  const P = pooled(repos);
  renderATiles(repos, P);
  renderATime(P);
  renderMap("a", repos.filter((r) => D.repos.find((x) => x.repo === r).has_loc));
  setSeg("a-mapmode", S.mapmode); setSeg("a-mapcol", S.amapcol);
  renderAOnset(repos);
  renderASize(repos);
  renderAStrip(repos);
  renderAQuad(repos);
  renderACurves(repos);
  renderATable(repos);
  renderADetail();
  renderAMethod();
  setSeg("a-axis", S.ax); setSeg("a-align", S.align);
}

function wireAdoption() {
  $("a-axis").onclick = (e) => { const v = e.target.dataset.v; if (!v) return; S.ax = v; render(); };
  $("a-align").onclick = (e) => { const v = e.target.dataset.v; if (!v) return; S.align = v; render(); };
  $("a-tbl").onclick = (e) => {
    const th = e.target.closest("th[data-k]");
    if (th) { const k = th.dataset.k; S.adir = S.asort === k ? -S.adir : (k === "repo" || k === "onset" || k === "quadrant" ? 1 : -1); S.asort = k; render(); return; }
    if (e.target.dataset.star) { toggleHl(e.target.dataset.star); return; }
    if (e.target.closest("a")) return;
    const tr = e.target.closest("tr[data-repo]");
    if (tr) { S.detail = S.detail === tr.dataset.repo ? null : tr.dataset.repo; render(); if (S.detail) $("a-detail").scrollIntoView({ behavior: "smooth", block: "start" }); }
  };
  $("a-tbl").onkeydown = (e) => { if (e.key === "Enter" && e.target.matches("tr[data-repo]")) e.target.click(); };
}
