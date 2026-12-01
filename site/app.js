/* Codebase growth explorer. Static: reads data/data.json, renders with ECharts. */
"use strict";

let D, M, FI;                 // data, month labels, field index
const charts = {};
const S = {                   // UI state (mirrored to the URL hash)
  from: 0, to: 0, langs: null, hl: [], basis: "code", agg: "median", smooth: 3,
  locmode: "index", steps: "keep", sort: "locX", sortDir: -1, detail: null,
  view: "adoption", ax: "score", align: "calendar", asort: "stage", adir: -1,   // AI-adoption view
  mapmode: "now", amapcol: "stage", gmapcol: "dgrowth", bametric: "growth",     // codebase map, before/after
};
const HL_SLOTS = ["--series-1", "--series-2", "--series-3"];
let hovered = null;

// ---------- small utils ----------
const $ = (id) => document.getElementById(id);
const css = (v) => getComputedStyle(document.querySelector(".viz-root")).getPropertyValue(v).trim();
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = (v) => v !== null && v !== undefined && Number.isFinite(v);
function quantile(arr, q) {
  const a = arr.filter(num).sort((x, y) => x - y);
  if (!a.length) return null;
  const p = (a.length - 1) * q, lo = Math.floor(p), hi = Math.ceil(p);
  return a[lo] + (a[hi] - a[lo]) * (p - lo);
}
const median = (a) => quantile(a, 0.5);
const pos = (a) => a.map((v) => (num(v) && v > 0 ? v : null));  // log axes need positive values
const mean = (a) => { const b = a.filter(num); return b.length ? b.reduce((s, x) => s + x, 0) / b.length : null; };
const sum = (a) => { const b = a.filter(num); return b.length ? b.reduce((s, x) => s + x, 0) : null; };
function fmtN(v, d = 1) {
  if (!num(v)) return "–";
  const a = Math.abs(v);
  if (a >= 1e9) return (v / 1e9).toFixed(d) + "B";
  if (a >= 1e6) return (v / 1e6).toFixed(d) + "M";
  if (a >= 1e4) return (v / 1e3).toFixed(0) + "k";
  if (a >= 1e3) return (v / 1e3).toFixed(d) + "k";
  return a >= 100 ? v.toFixed(0) : v.toFixed(a >= 10 ? 0 : 1);
}
// axis ticks: enough precision that neighbouring ticks never print the same text
function fmtAxis(v) {
  const a = Math.abs(v), t = (x) => String(+x.toFixed(2));
  if (a >= 1e9) return t(v / 1e9) + "B";
  if (a >= 1e6) return t(v / 1e6) + "M";
  if (a >= 1e3) return t(v / 1e3) + "k";
  return t(v);
}
const fmtX = (v) => (num(v) ? "×" + (v >= 10 ? v.toFixed(1) : v.toFixed(2)) : "–");
const fmtPct = (v, d = 0) => (num(v) ? (v * 100 >= 0 ? "+" : "") + (v * 100).toFixed(d) + "%" : "–");
const fmtPctAbs = (v, d = 0) => (num(v) ? (v * 100).toFixed(d) + "%" : "–");

// ---------- data access ----------
const raw = (repo, f) => D.series[repo][FI[f]];
const LOC_FIELD = { code: "loc_code", all: "loc_all", src: "org_src", test: "org_test" };
const BASIS_WORD = { code: "code", all: "text", src: "source", test: "test code" };
const locF = () => LOC_FIELD[S.basis];
const churnF = () => (S.basis === "all" ? "churn_all" : "churn_code");   // churn isn't split by test/source
function scopeRepos() {
  return D.repos.filter((r) => S.langs.has(r.language)).map((r) => r.repo);
}
// codebase resets (site.py is_reset): size-denominated ratios describe the wipe, so they sit out LOC/churn aggregates
const metaOf = (r) => D.repos.find((x) => x.repo === r) || {};
const isReset = (r) => !!metaOf(r).reset;
const NM = "n/m";
function rng(arr) { return arr.slice(S.from, S.to + 1); }
function smoothArr(a, k) {
  if (k <= 1) return a.slice();
  return a.map((_, i) => {
    const w = a.slice(Math.max(0, i - k + 1), i + 1).filter(num);
    return w.length >= Math.ceil(k / 2) ? w.reduce((s, x) => s + x, 0) / w.length : null;
  });
}
// first/last 12 months of the visible range (halves if the range is shorter than 24 months)
function windows() {
  const n = S.to - S.from + 1, w = Math.max(1, Math.min(12, Math.floor(n / 2)));
  return { w, base: [0, w - 1], recent: [n - w, n - 1] };
}
const winMean = (a, [i, j]) => mean(a.slice(i, j + 1));
// PR measures: the first 12 months of the range that have PR data (Dec 2020 is a LOC-only baseline) vs the last 12.
// Raw monthly values, so the smoothing control doesn't change these ratios.
function prWindows() {
  const s = S.from === 0 ? 1 : 0, n = S.to - S.from + 1, w = Math.max(1, Math.min(12, Math.floor((n - s) / 2)));
  return { w, base: [s, s + w - 1], recent: [n - w, n - 1] };
}
function winLabel([i, j]) {
  const a = M[S.from + i], b = M[S.from + j];
  if (a === b) return ym(a);
  return a.endsWith("-01") && b.endsWith("-12") && a.slice(0, 4) === b.slice(0, 4) ? a.slice(0, 4) : `${ym(a)}–${ym(b)}`;
}
const prCache = new Map();
const PR_MIN = 12;   // merged PRs needed in each window for a PR-size median to mean anything
// one definition for every PR figure on the page: each repo's mean month in the recent window ÷ its mean month in the base window
function prRatios(r) {
  const key = `${r}|${S.from}|${S.to}|${S.basis}|${S.steps}`;
  if (prCache.has(key)) return prCache.get(key);
  const W = prWindows(), c = rng(raw(r, "prs_nonauto")), sz = rng(raw(r, "pr_med"));
  const p = c.map((x, i) => (num(x) && num(sz[i]) ? x * sz[i] : null));
  const o = { count: ratio(c, W), size: ratio(sz, W), prod: ratio(p, W), churn: ratio(rng(stepChurn(r)), W) };
  const tot = ([i, j]) => c.slice(i, j + 1).filter(num).reduce((x, y) => x + y, 0);
  o.ok = num(o.count) && num(o.size) && o.count > 0 && o.size > 0 && tot(W.base) >= PR_MIN && tot(W.recent) >= PR_MIN;
  if (!o.ok) o.count = o.size = o.prod = null;
  prCache.set(key, o);
  return o;
}
const prRepos = (repos) => repos.filter((r) => prRatios(r).ok);
function ratio(a, W) { const b = winMean(a, W.base), r = winMean(a, W.recent); return num(b) && b > 0 && num(r) ? r / b : null; }
function indexTo(a, base) { return a.map((v) => (num(v) && num(base) && base > 0 ? (v / base) * 100 : null)); }
function aggregate(arrs, how) {
  const n = arrs.length ? arrs[0].length : 0;
  return Array.from({ length: n }, (_, i) => {
    const col = arrs.map((a) => a[i]);
    return how === "total" ? sum(col) : median(col);
  });
}
function hlColor(repo) { const i = S.hl.indexOf(repo); return i < 0 ? null : css(HL_SLOTS[i]); }

// ---------- per-repo derived series (over the visible range) ----------
// Step-change removal (code lines only): C[i] = cumulative net code lines of step-change months up to i.
const stepsOn = () => S.steps === "remove" && S.basis === "code";
function stepCum(repo) {
  const C = new Array(M.length).fill(0);
  if (!stepsOn()) return C;
  for (const [i, net] of D.events[repo] || []) C[i] += net;
  for (let i = 1; i < C.length; i++) C[i] += C[i - 1];
  return C;
}
function stepChurn(repo) {
  const c = raw(repo, churnF()).slice();
  if (stepsOn()) for (const [i, net] of D.events[repo] || []) if (num(c[i])) c[i] = Math.max(0, c[i] - Math.abs(net));
  return c;
}
function locSeries(repo) {
  const a = raw(repo, locF()), C = stepCum(repo);
  return rng(a.map((v, i) => (num(v) ? v - (C[i] - C[S.from]) : null))).map((v) => (num(v) && v > 0 ? v : null));
}
function yoySeries(repo) {
  const a = raw(repo, locF()), C = stepCum(repo);
  return rng(a.map((v, i) => (i >= 12 && num(v) && num(a[i - 12]) && a[i - 12] > 0 ? (v - (C[i] - C[i - 12])) / a[i - 12] - 1 : null)));
}
function turnoverSeries(repo) {
  if (S.basis === "src" || S.basis === "test") return rng(M.map(() => null));   // churn isn't split, so no ratio
  const c = stepChurn(repo), l = raw(repo, locF());
  return rng(c.map((_, i) => {
    if (i < 12) return null;
    const w = c.slice(i - 11, i + 1);
    if (w.filter(num).length < 12 || !num(l[i]) || l[i] <= 0) return null;
    return w.reduce((s, x) => s + x, 0) / l[i];
  }));
}
function decompRepo(repo) {
  const k = S.smooth;
  const count = smoothArr(rng(raw(repo, "prs_nonauto")), k);
  const size = smoothArr(rng(raw(repo, "pr_med")), k);
  const prod = smoothArr(rng(raw(repo, "prs_nonauto").map((c, i) => (num(c) && num(raw(repo, "pr_med")[i]) ? c * raw(repo, "pr_med")[i] : null))), k);
  const churn = smoothArr(rng(stepChurn(repo)), k);
  return { count, size, prod, churn };
}

// ---------- chart chrome ----------
function base(extra = {}) {
  const t2 = css("--text-secondary"), grid = css("--grid"), axis = css("--axis");
  return {
    animationDuration: 300,
    textStyle: { fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif', color: t2 },
    grid: { left: 56, right: 112, top: 16, bottom: 32, containLabel: false },
    tooltip: {
      trigger: "axis", confine: true,
      backgroundColor: css("--surface-1"), borderColor: css("--border"), borderWidth: 1,
      padding: [8, 10], textStyle: { color: css("--text-primary"), fontSize: 12 },
      axisPointer: { type: "line", lineStyle: { color: axis, width: 1 } },
    },
    xAxis: {
      type: "category", data: rng(M), boundaryGap: false,
      axisLine: { lineStyle: { color: axis } }, axisTick: { show: false },
      axisLabel: { color: t2, formatter: (v) => (v.endsWith("-01") ? v.slice(0, 4) : ""), interval: 0, hideOverlap: true },
      splitLine: { show: false },
    },
    yAxis: {
      type: "value", axisLine: { show: false }, axisTick: { show: false },
      axisLabel: { color: t2 }, splitLine: { lineStyle: { color: grid, width: 1 } },
    },
    ...extra,
  };
}
function lineS(name, data, color, opt = {}) {
  return {
    type: "line", name, data, showSymbol: false, symbol: "circle", symbolSize: 8, connectNulls: false,
    lineStyle: { width: 2, color }, itemStyle: { color }, emphasis: { focus: "none" }, z: 3,
    labelLayout: { moveOverlap: "shiftY" }, ...opt,
  };
}
function endLabel(text) {
  return { show: true, formatter: text, color: css("--text-primary"), fontSize: 12, distance: 6 };
}
function bandS(id, lo, hi) {
  const c = css("--band");
  return [
    { type: "line", id: id + "-lo", name: id + "-lo", data: lo, stack: id, lineStyle: { opacity: 0 }, showSymbol: false, silent: true, z: 1, tooltip: { show: false } },
    { type: "line", id: id + "-hi", name: id + "-hi", data: hi.map((h, i) => (num(h) && num(lo[i]) ? h - lo[i] : null)), stack: id,
      lineStyle: { opacity: 0 }, areaStyle: { color: c }, showSymbol: false, silent: true, z: 1, tooltip: { show: false } },
  ];
}
function spaghetti(repos, fn) {
  const c = css("--spaghetti");
  return repos.filter((r) => !S.hl.includes(r)).map((r) => ({
    type: "line", id: "g:" + r, name: r, data: fn(r), showSymbol: false, connectNulls: false, z: 2,
    lineStyle: { width: 1, color: c }, itemStyle: { color: c }, triggerLineEvent: true,
    emphasis: { focus: "none", lineStyle: { width: 2, color: css("--text-secondary") } },
  }));
}
function highlights(fn, opt = {}) {
  return S.hl.filter((r) => D.series[r]).map((r) => lineS(r, fn(r), hlColor(r), {
    id: "h:" + r, endLabel: endLabel(r.split("/")[1]), z: 4, ...opt,
  }));
}
// axis tooltip: aggregate + highlights (+ hovered grey repo), values lead
function ttFormatter(valFmt) {
  return (ps) => {
    if (!ps.length) return "";
    const rows = [];
    for (const p of ps) {
      const id = p.seriesId || "";
      if (id.endsWith("-lo") || id.endsWith("-hi")) continue;
      if (id.startsWith("g:") && p.seriesName !== hovered) continue;
      if (!num(p.value)) continue;
      const col = id.startsWith("g:") ? css("--text-secondary") : p.color;
      rows.push(`<div class="r"><b>${esc(valFmt(p.value))}</b><i style="background:${col}"></i><span>${esc(p.seriesName)}</span></div>`);
    }
    return `<div class="tt"><div class="h">${esc(ps[0].axisValue)}</div>${rows.join("")}</div>`;
  };
}
function mount(id) {
  const el = $(id);
  if (!charts[id]) {
    charts[id] = echarts.init(el, null, { renderer: "canvas" });
    charts[id].on("mouseover", (e) => { if ((e.seriesId || "").startsWith("g:")) hovered = e.seriesName; });
    charts[id].on("mouseout", (e) => { if ((e.seriesId || "").startsWith("g:")) hovered = null; });
    charts[id].on("click", (e) => {
      const sid = e.seriesId || "", name = e.seriesName || (e.data && e.data.repo);
      if (sid.startsWith("g:") || sid === "pts") toggleHl(sid === "pts" ? e.data.repo : name);
    });
  }
  return charts[id];
}
function setOpt(id, opt) { const c = mount(id); c.setOption(opt, { notMerge: true }); }

// ---------- views ----------
function renderTiles(repos) {
  const n = S.to - S.from, all = repos;
  repos = repos.filter((r) => !isReset(r));
  const locX = repos.map((r) => { const a = locSeries(r); return num(a[0]) && num(a[n]) ? a[n] / a[0] : null; });
  const medX = median(locX);
  const yrs = n / 12;
  const tot0 = sum(repos.map((r) => locSeries(r)[0])), tot1 = sum(repos.map((r) => locSeries(r)[n]));
  const turn = median(repos.map((r) => turnoverSeries(r)[n]));
  const PW = prWindows(), PR = prRepos(all).map(prRatios);
  const cX = median(PR.map((x) => x.count)), sX = median(PR.map((x) => x.size)), pX = median(PR.map((x) => x.prod));
  const tiles = [
    ["Median codebase growth", fmtX(medX), `${M[S.from]} → ${M[S.to]}`],
    ["Median growth rate", num(medX) && yrs > 0 ? fmtPct(Math.pow(medX, 1 / yrs) - 1, 1) + "/yr" : "–", "compound annual, lines of " + BASIS_WORD[S.basis]],
    ["Total lines, " + repos.length + " repos", fmtN(tot1), `from ${fmtN(tot0)} (${fmtX(tot1 / tot0)})`],
    ["Yearly churn vs size", fmtPctAbs(turn), "median repo, trailing 12 mo at " + M[S.to]],
    ["Merged PRs", fmtX(cX), `median repo, ${winLabel(PW.recent)} vs ${winLabel(PW.base)}`],
    ["Median PR size", fmtX(sX), "median repo, same windows"],
    ["PR lines (count × size)", fmtX(pX), "median repo, same windows"],
  ];
  const reset = all.filter(isReset).map((r) => r.split("/")[1]);
  const left = all.filter((r) => !prRatios(r).ok).map((r) => r.split("/")[1]);
  $("n-tiles").textContent = `How the PR figures are measured, here and in sections 6–8 and the table: for each repo, its average month in ${winLabel(PW.recent)} ÷ its average month in ${winLabel(PW.base)}; the tile is the median of those ${PR.length} repo ratios` +
    (left.length ? ` (left out, with fewer than ${PR_MIN} merged PRs in one of the windows: ${left.join(", ")})` : "") +
    `. Each tile is its own median, so PR lines is not PRs × size. The AI adoption view's PR-size tile compares the last 6 months with each repo's 2021–24 average, and the executive summary compares 2024 with 2026. Those are different windows, so their ratios differ from these.` +
    (reset.length ? ` Lines-of-code and churn figures leave out ${reset.join(", ")}: its codebase was reset, so ratios to its size are not meaningful (see the table note).` : "");
  $("tiles").innerHTML = tiles.map(([k, v, d]) =>
    `<div class="tile"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div><div class="d">${esc(d)}</div></div>`).join("");
}

function renderLoc(repos) {
  if (S.locmode === "onset") {
    $("n-loc").textContent = "Months run relative to each repo's AI onset (0). Grey lines are adopters (hover for the name, click to highlight). The dark line is the median adopter and the dashed line the median repo with no visible AI, aligned to the median onset; each is drawn only where at least 5 repos contribute. Respects the Lines and Step-changes controls.";
    renderLocOnset(repos); return;
  }
  $("n-loc").textContent = "Grey lines are individual repos (hover for the name, click to highlight). The dark line is the aggregate across the filtered repos. Small dots mark each repo's AI onset; highlighted repos get a labelled marker. The shaded area starts at the first sustained AI use in the sample. LOC is measured at each month end on the default branch.";
  const idx = S.locmode === "index";
  const f = idx ? (r) => pos(indexTo(locSeries(r), locSeries(r)[0])) : (r) => pos(locSeries(r));
  let agg;
  if (idx && S.agg === "median") agg = aggregate(repos.map(f), "median");
  else if (idx) { const t = aggregate(repos.map(locSeries), "total"); agg = indexTo(t, t[0]); }
  else agg = aggregate(repos.map(locSeries), S.agg);
  const aggName = S.agg === "median" ? "Median repo" : "Total";
  const vf = idx ? (v) => v.toFixed(0) : (v) => fmtN(v, 2);
  const o = base();
  o.yAxis.type = "log";  // growth is multiplicative; a linear axis lets one ×200 repo flatten the rest
  o.yAxis.scale = true;
  o.yAxis.axisLabel.formatter = fmtAxis;
  o.tooltip.formatter = ttFormatter(vf);
  o.series = [
    ...spaghetti(repos, f),
    lineS(aggName, agg, css("--agg"), { id: "agg", lineStyle: { width: 2.5, color: css("--agg") }, endLabel: endLabel(aggName), z: 5, markArea: aiEra(repos) }),
    ...highlights(f),
    onsetDots(repos, f),
  ];
  setOpt("c-loc", o);
  const last = agg[agg.length - 1];
  $("t-loc").textContent = idx
    ? `${aggName === "Total" ? "Combined" : "The median repo's"} ${BASIS_WORD[S.basis]} grew to ${num(last) ? (last / 100).toFixed(2) + "×" : "–"} its ${M[S.from]} size by ${M[S.to]}.`
    : `${aggName}: ${fmtN(agg[0], 2)} → ${fmtN(last, 2)} lines.`;
}

function renderYoy(repos) {
  const per = repos.map(yoySeries);
  const lo = [], hi = [];
  const n = per[0] ? per[0].length : 0;
  for (let i = 0; i < n; i++) { const col = per.map((a) => a[i]); lo[i] = quantile(col, 0.25); hi[i] = quantile(col, 0.75); }
  const med = Array.from({ length: n }, (_, i) => median(per.map((a) => a[i])));
  const pct = (a) => a.map((v) => (num(v) ? v * 100 : null));
  const o = base();
  o.yAxis.axisLabel.formatter = (v) => v + "%";
  o.tooltip.formatter = ttFormatter((v) => (v >= 0 ? "+" : "") + v.toFixed(1) + "%");
  o.series = [
    ...bandS("iqr", pct(lo), pct(hi)),
    lineS("Median repo", pct(med), css("--agg"), { id: "agg", lineStyle: { width: 2.5, color: css("--agg") }, endLabel: endLabel("Median"), z: 5, markArea: aiEra(repos) }),
    ...highlights((r) => pct(yoySeries(r))),
    onsetDots(S.hl.filter((r) => repos.includes(r)), (r) => pct(yoySeries(r))),
  ];
  o.yAxis.min = (v) => Math.min(0, Math.floor(v.min / 5) * 5);
  setOpt("c-yoy", o);
  const lastV = med.filter(num), byYear = {};
  M.forEach((m, i) => { if (i >= S.from && i <= S.to && m.endsWith("-12")) byYear[m.slice(0, 4)] = med[i - S.from]; });
  const yrs = Object.entries(byYear).filter(([, v]) => num(v)).map(([y, v]) => `${y}: ${fmtPct(v, 1)}`);
  $("t-yoy").textContent = lastV.length
    ? `Median repo year-over-year growth: ${fmtPct(lastV[lastV.length - 1], 1)} at ${M[S.to]}.` + (yrs.length ? ` December readings: ${yrs.join(" · ")}.` : "")
    : "Needs at least 13 months of LOC data.";
}

function renderTurnover(repos) {
  const per = repos.map(turnoverSeries);
  const n = per[0] ? per[0].length : 0;
  const lo = [], hi = [], med = [];
  for (let i = 0; i < n; i++) { const col = per.map((a) => a[i]); lo[i] = quantile(col, 0.25); hi[i] = quantile(col, 0.75); med[i] = median(col); }
  const pct = (a) => a.map((v) => (num(v) ? v * 100 : null));
  const o = base();
  o.yAxis.axisLabel.formatter = (v) => v + "%";
  o.yAxis.min = 0;
  o.tooltip.formatter = ttFormatter((v) => v.toFixed(0) + "%");
  o.series = [
    ...bandS("iqr", pct(lo), pct(hi)),
    lineS("Median repo", pct(med), css("--agg"), { id: "agg", lineStyle: { width: 2.5, color: css("--agg") }, endLabel: endLabel("Median"), z: 5, markArea: aiEra(repos) }),
    ...highlights((r) => pct(turnoverSeries(r))),
    onsetDots(S.hl.filter((r) => repos.includes(r)), (r) => pct(turnoverSeries(r))),
  ];
  setOpt("c-turn", o);
  const v = med.filter(num);
  $("t-turn").textContent = v.length >= 2
    ? `In the 12 months to ${M[S.to]}, the median repo changed lines equal to ${fmtPctAbs(v[v.length - 1])} of its size. The first full 12-month window in range read ${fmtPctAbs(v[0])}.`
    : S.basis === "src" || S.basis === "test" ? "Churn isn't split into source and tests. Switch Lines to Code to see this chart."
    : "Needs at least 12 months of churn data.";
}

function decompAgg(repos) {
  const W = prWindows();
  const per = prRepos(repos).map(decompRepo);
  const keys = ["count", "size", "prod", "churn"];
  const out = {};
  if (S.agg === "median") {
    for (const k of keys) out[k] = aggregate(per.map((p) => indexTo(p[k], winMean(p[k], W.base))), "median");
  } else {
    const tc = aggregate(per.map((p) => p.count), "total"), tp = aggregate(per.map((p) => p.prod), "total");
    const tch = aggregate(per.map((p) => p.churn), "total");
    const ts = tc.map((c, i) => (num(c) && c > 0 && num(tp[i]) ? tp[i] / c : null));
    for (const [k, a] of [["count", tc], ["size", ts], ["prod", tp], ["churn", tch]]) out[k] = indexTo(a, winMean(a, W.base));
  }
  return out;
}
function decompOption(dec, sizeLabel) {
  const o = base();
  o.yAxis.type = "log";
  o.yAxis.logBase = 2;
  o.yAxis.scale = true;
  o.yAxis.axisLabel.formatter = (v) => v;
  o.tooltip.formatter = ttFormatter((v) => v.toFixed(0));
  o.series = [
    lineS("Merged PRs (non-automation)", pos(dec.count), css("--m-count"), { id: "count", endLabel: endLabel("Merged PRs") }),
    lineS(sizeLabel, pos(dec.size), css("--m-size"), { id: "size", endLabel: endLabel("PR size") }),
    lineS("PR lines = count × size", pos(dec.prod), css("--agg"), { id: "prod", lineStyle: { width: 3, color: css("--agg") }, endLabel: endLabel("PR lines"), z: 5 }),
    lineS("Git churn (exact)", pos(dec.churn), css("--m-churn"), { id: "churn", endLabel: endLabel("Git churn") }),
  ];
  o.legend = { show: true, top: 0, left: 0, icon: "path://M0,4h16v2h-16z", itemWidth: 16, itemHeight: 4, textStyle: { color: css("--text-secondary") } };
  o.grid.top = 36;
  return o;
}
function renderDecomp(repos) {
  const dec = decompAgg(repos);
  setOpt("c-dec", decompOption(dec, S.agg === "total" ? "Mean PR size (implied)" : "Median PR size"));
  const last = (a) => { const b = a.filter(num); return b.length ? b[b.length - 1] / 100 : null; };
  const W = prWindows(), R = prRepos(repos).map(prRatios);
  const c = median(R.map((x) => x.count)), s = median(R.map((x) => x.size)), p = median(R.map((x) => x.prod));
  const g = median(R.map((x) => x.churn).filter(num));
  const share = num(c) && num(s) && c > 1 && s > 1 ? Math.log(c) / (Math.log(c) + Math.log(s)) : null;
  $("t-dec").textContent = `Median repo, ${winLabel(W.recent)} vs ${winLabel(W.base)} (the tiles' figures): merged PRs ${fmtX(c)}, PR size ${fmtX(s)}, PR lines ${fmtX(p)}, exact git churn ${fmtX(g)}.` +
    (num(share) ? ` On a log scale, ${Math.round(share * 100)}% of the growth came from more PRs and ${Math.round((1 - share) * 100)}% from bigger PRs.` : "") +
    ` The lines end higher (merged PRs ${fmtX(last(dec.count))}, PR size ${fmtX(last(dec.size))} at ${ym(M[S.to])}) because they show single months${S.smooth > 1 ? ` (${S.smooth}-month average)` : ""}, and activity was still rising through the last 12 months, so the 12-month average sits below the end point.`;
}

function repoStats(repos) {
  const n = S.to - S.from, BA = baAll(repos, mapOpts("g"));
  return repos.map((r) => {
    const b = BA.by[r], use = b && b.adopter && b.ok;
    const l = locSeries(r), d = prRatios(r);
    const meta = metaOf(r), reset = !!meta.reset;
    const locX = !reset && num(l[0]) && num(l[n]) ? l[n] / l[0] : null;
    return {
      repo: r, language: meta.language, ai: meta.ai_share, reset, note: meta.note,
      loc0: l[0], loc1: l[n], locX, cagr: num(locX) && n > 0 ? Math.pow(locX, 12 / n) - 1 : null,
      turn: reset ? null : turnoverSeries(r)[n],
      countX: d.count, sizeX: d.size, prodX: d.prod, churnX: d.churn,
      onset: AS(r) && AS(r).onset ? AS(r).onset : "9999", recentOnset: b && b.adopter && !b.ok,
      preG: use ? b.preG : null, postG: use ? b.postG : null, dG: use ? b.dG : null,
    };
  });
}

function renderScatter(stats) {
  const pts = stats.filter((s) => num(s.countX) && num(s.sizeX) && s.countX > 0 && s.sizeX > 0);
  if (!pts.length) { setOpt("c-sc", {}); return; }
  const xs = pts.map((p) => p.countX), ys = pts.map((p) => p.sizeX);
  const lo = Math.min(...xs, ...ys) / 1.15, hi = Math.max(...xs, ...ys) * 1.15;
  const maxLoc = Math.max(...pts.map((p) => p.loc1 || 0));
  const top = new Set([...pts].sort((a, b) => b.prodX - a.prodX).slice(0, 4).map((p) => p.repo));
  const t2 = css("--text-secondary");
  const iso = [0.5, 1, 2, 4, 8, 16].filter((c) => c / hi < hi && c / lo > lo).map((c) => ({
    type: "line", id: "iso" + c, data: [[lo, c / lo], [hi, c / hi]], silent: true, showSymbol: false, z: 1,
    lineStyle: { width: 1, color: c === 1 ? css("--axis") : css("--grid") }, tooltip: { show: false },
    endLabel: { show: true, formatter: "×" + c + " lines", color: t2, fontSize: 11 },
  }));
  const data = pts.map((p) => {
    const c = hlColor(p.repo);
    const label = c || top.has(p.repo);
    return {
      value: [p.countX, p.sizeX], repo: p.repo, p,
      symbolSize: 8 + 22 * Math.sqrt((p.loc1 || 0) / maxLoc),
      itemStyle: { color: c || css("--text-secondary"), opacity: c ? 1 : 0.55, borderColor: css("--surface-1"), borderWidth: 2 },
      label: { show: !!label, formatter: p.repo.split("/")[1], position: "right", color: css("--text-primary"), fontSize: 12 },
      z: c ? 5 : 3,
    };
  });
  const ax = (name) => ({
    type: "log", min: lo, max: hi, name, nameLocation: "middle", nameGap: 28, nameTextStyle: { color: t2 },
    axisLine: { lineStyle: { color: css("--axis") } }, axisTick: { show: false },
    axisLabel: { color: t2, formatter: (v) => "×" + (+v.toPrecision(2)) }, splitLine: { lineStyle: { color: css("--grid") } },
  });
  setOpt("c-sc", {
    animationDuration: 300,
    textStyle: { fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif' },
    grid: { left: 60, right: 70, top: 16, bottom: 48 },
    xAxis: ax("Merged PRs ×"), yAxis: ax("Median PR size ×"),
    tooltip: {
      trigger: "item", confine: true, backgroundColor: css("--surface-1"), borderColor: css("--border"),
      textStyle: { color: css("--text-primary"), fontSize: 12 },
      formatter: (e) => {
        const p = e.data.p;
        return `<div class="tt"><div class="h">${esc(p.repo)}</div>` +
          [["Merged PRs", fmtX(p.countX)], ["PR size", fmtX(p.sizeX)], ["PR lines", fmtX(p.prodX)], ["Git churn", fmtX(p.churnX)], ["Code size", fmtN(p.loc1, 2) + " lines"]]
            .map(([k, v]) => `<div class="r"><b>${esc(v)}</b><span>${esc(k)}</span></div>`).join("") + "</div>";
      },
    },
    series: [...iso, { type: "scatter", id: "pts", data, emphasis: { scale: 1.2 }, cursor: "pointer" }],
  });
  const both = pts.filter((p) => p.countX > 1 && p.sizeX > 1).length;
  const sizeOnly = pts.filter((p) => p.countX <= 1 && p.sizeX > 1).length;
  const countOnly = pts.filter((p) => p.countX > 1 && p.sizeX <= 1).length;
  const neither = pts.filter((p) => p.countX <= 1 && p.sizeX <= 1).map((p) => p.repo.split("/")[1]);
  const left = stats.filter((s) => !pts.includes(s)).map((s) => s.repo.split("/")[1]);
  const W = prWindows();
  $("t-sc").textContent = `Of the ${pts.length} repos with at least ${PR_MIN} merged PRs in each window (${winLabel(W.recent)} vs ${winLabel(W.base)}), ${both} got both more and bigger PRs, ${sizeOnly} got only bigger PRs, ${countOnly} got only more PRs, and ${neither.length} got neither` +
    (neither.length ? ` (${neither.join(", ")})` : "") + `: ${both} + ${sizeOnly} + ${countOnly} + ${neither.length} = ${pts.length}.` +
    (left.length ? ` Not shown, with fewer than ${PR_MIN} merged PRs in one of the windows: ${left.join(", ")}.` : "");
}

function renderPrSize(repos) {
  repos = prRepos(repos);
  const k = S.smooth;
  const f = (r, fld) => smoothArr(rng(raw(r, fld)), k);
  const med = aggregate(repos.map((r) => f(r, "pr_med")), "median");
  const lo = aggregate(repos.map((r) => f(r, "pr_p25")), "median");
  const hi = aggregate(repos.map((r) => f(r, "pr_p75")), "median");
  const o = base();
  o.yAxis.type = "log";
  o.yAxis.scale = true;
  o.yAxis.axisLabel.formatter = fmtAxis;
  o.tooltip.formatter = ttFormatter((v) => v.toFixed(0) + " lines");
  o.series = [
    ...bandS("iqr", pos(lo), pos(hi)),
    lineS("Median repo, median PR", pos(med), css("--agg"), { id: "agg", lineStyle: { width: 2.5, color: css("--agg") }, endLabel: endLabel("Median"), z: 5 }),
    ...highlights((r) => pos(f(r, "pr_med"))),
  ];
  setOpt("c-prs", o);
  const W = prWindows();
  const line = aggregate(repos.map((r) => rng(raw(r, "pr_med"))), "median");
  const a = winMean(line, W.base), b = winMean(line, W.recent);
  const sX = median(repos.map((r) => prRatios(r).size));
  $("t-prs").textContent = `Repo by repo, the median repo's PRs got ${fmtX(sX)} bigger (${winLabel(W.recent)} vs ${winLabel(W.base)}; the tile's figure). ` +
    `The chart's line is a different median: the typical PR size across the repos in each month. It went from ${fmtN(a)} lines to ${fmtN(b)} lines over the same windows, ${fmtX(b / a)}. ` +
    `The two differ because the first compares each repo with its own past, while the line compares whichever repos sit in the middle at each date.`;
}

const COLS = [
  ["repo", "Repo", (s) => s.repo],
  ["language", "Language", (s) => s.language],
  ["star", "", null],
  ["loc0", "LOC start", (s) => fmtN(s.loc0, 2)],
  ["loc1", "LOC end", (s) => fmtN(s.loc1, 2)],
  ["locX", "LOC ×", (s) => fmtX(s.locX)],
  ["cagr", "LOC %/yr", (s) => fmtPct(s.cagr, 1)],
  ["turn", "Churn / size, 12 mo", (s) => fmtPctAbs(s.turn)],
  ["countX", "Merged PRs ×", (s) => fmtX(s.countX)],
  ["sizeX", "PR size ×", (s) => fmtX(s.sizeX)],
  ["prodX", "PR lines ×", (s) => fmtX(s.prodX)],
  ["churnX", "Git churn ×", (s) => fmtX(s.churnX)],
  ["ai", "AI-marker share", (s) => fmtPctAbs(s.ai)],
  ["onset", "AI onset", (s) => (s.onset === "9999" ? "–" : ym(s.onset) + (s.recentOnset ? " ·" : ""))],
  ["preG", "Growth before /yr", (s) => fmtPct(s.preG, 1)],
  ["postG", "Growth after /yr", (s) => fmtPct(s.postG, 1)],
  ["dG", "Change", (s) => pp(s.dG)],
];
function renderTable(stats) {
  const t = $("tbl");
  const sorted = [...stats].sort((a, b) => {
    const x = a[S.sort], y = b[S.sort];
    if (typeof x === "string") return S.sortDir * x.localeCompare(y);
    return S.sortDir * ((num(x) ? x : -Infinity) - (num(y) ? y : -Infinity));
  });
  const W = windows();
  const head = COLS.map(([k, label]) => k === "star" ? "<th></th>" :
    `<th data-k="${k}" class="${S.sort === k ? "sorted" : ""} ${k === "ai" ? "muted" : ""}" title="${k.endsWith("X") ? `last ${W.w} vs first ${W.w} months of range` : k === "preG" || k === "postG" || k === "dG" ? "annualised code growth before vs after AI onset (≥6 months since onset)" : k === "onset" ? "first month of sustained visible AI use; · = fewer than 6 months ago" : ""}">${esc(label)} ${S.sort === k ? `<span class="arr">${S.sortDir < 0 ? "▼" : "▲"}</span>` : ""}</th>`).join("");
  const body = sorted.map((s) => {
    const c = hlColor(s.repo);
    return `<tr data-repo="${esc(s.repo)}" tabindex="0" class="${S.detail === s.repo ? "sel" : ""}">` + COLS.map(([k, , f]) => {
      if (k === "star") return `<td><button class="star ${c ? "on" : ""}" data-star="${esc(s.repo)}" aria-label="Highlight ${esc(s.repo)}">${c ? "★" : "☆"}</button>${c ? `<i class="key" style="background:${c}"></i>` : ""}</td>`;
      if (k === "repo") return `<td><a href="https://github.com/${esc(s.repo)}" target="_blank" rel="noopener"${s.note ? ` class="noted" title="${esc(s.note)}"` : ""}>${esc(s.repo)}</a></td>`;
      if (s.reset && (k === "locX" || k === "cagr" || k === "turn")) return `<td class="muted" title="${esc(s.note || "")}">${NM}</td>`;
      return `<td class="${k === "ai" ? "muted" : ""}">${esc(f(s))}</td>`;
    }).join("") + "</tr>";
  }).join("");
  t.innerHTML = `<thead><tr>${head}</tr></thead><tbody>${body}</tbody>`;
}

function renderDetail() {
  const r = S.detail, box = $("detail");
  if (!r || !D.series[r]) { box.hidden = true; return; }
  box.hidden = false;
  const meta = D.repos.find((x) => x.repo === r);
  $("d-title").textContent = `Detail: ${r}`;
  $("d-desc").textContent = `${meta.language} · ${meta.stars.toLocaleString()} stars · ${meta.description}` + (meta.note ? ` · Note: ${meta.note}` : "");
  const solid = css("--series-1");
  const one = (id, data, fmt, opt = {}) => {
    const o = base();
    o.grid = { left: 52, right: 16, top: 12, bottom: 28 };
    o.tooltip.formatter = ttFormatter(fmt);
    o.yAxis.axisLabel.formatter = fmtAxis;
    if (opt.bar) {
      o.xAxis.boundaryGap = true;
      o.series = [{ type: "bar", name: opt.name, data, itemStyle: { color: solid, borderRadius: [4, 4, 0, 0] }, barCategoryGap: "20%" }];
    } else o.series = [lineS(opt.name, data, solid)];
    if (opt.extra) o.series.unshift(...opt.extra);
    if (opt.log) { o.yAxis.type = "log"; o.yAxis.scale = true; }
    if (opt.scale) o.yAxis.scale = true;
    setOpt(id, o);
  };
  one("d-loc", locSeries(r), (v) => fmtN(v, 2), { name: { code: "Code lines", all: "Text lines", src: "Organic source lines", test: "Organic test lines" }[S.basis], scale: true });
  const evIdx = (D.events[r] || []).map(([i]) => i - S.from).filter((i) => i >= 0 && i <= S.to - S.from);
  if (evIdx.length) charts["d-loc"].setOption({ series: [{ markPoint: {
    symbol: "circle", symbolSize: 9, label: { show: false },
    itemStyle: { color: css("--surface-1"), borderColor: css("--text-primary"), borderWidth: 2 },
    data: evIdx.map((i) => ({ coord: [i, locSeries(r)[i]], name: "step change" })) } }] });
  one("d-prs", rng(raw(r, "prs_merged")), (v) => fmtN(v), { name: "Merged PRs", bar: true });
  const g = css("--band");
  one("d-size", pos(rng(raw(r, "pr_med"))), (v) => fmtN(v) + " lines", {
    name: "Median PR size", log: true,
    extra: [
      { type: "line", id: "iqr-lo", data: pos(rng(raw(r, "pr_p25"))), showSymbol: false, silent: true, lineStyle: { width: 1, color: g }, tooltip: { show: false } },
      { type: "line", id: "iqr-hi", data: pos(rng(raw(r, "pr_p75"))), showSymbol: false, silent: true, lineStyle: { width: 1, color: g }, tooltip: { show: false } },
    ],
  });
  one("d-churn", rng(raw(r, churnF())), (v) => fmtN(v) + " lines", { name: "Git churn", bar: true });
  const p = decompRepo(r), W = windows();
  const dec = {};
  for (const k of ["count", "size", "prod", "churn"]) dec[k] = indexTo(p[k], winMean(p[k], W.base));
  setOpt("d-dec", decompOption(dec, "Median PR size"));
  const oi = onIdx(r);
  if (oi !== null && oi >= S.from && oi <= S.to) for (const id of ["d-loc", "d-prs", "d-size", "d-churn", "d-dec"]) charts[id].setOption({ series: [{ markLine: {
    silent: true, symbol: "none", lineStyle: { color: css("--text-primary"), type: "solid", width: 1 },
    label: { formatter: "AI onset", color: css("--text-primary"), position: "insideEndTop", fontSize: 11 }, data: [{ xAxis: oi - S.from }] } }] });
  const b = beforeAfter(r, mapOpts("g"), oi);
  $("d-ai").innerHTML = (AS(r) ? `<span class="stage"><i style="background:${stColor(AS(r).stage)}"></i>${esc(AP().stages[AS(r).stage])}</span> · ` : "") +
    (oi === null ? "No sustained visible AI use yet." : `AI onset ${esc(ym(M[oi]))}` + (b ? `: code growth ${esc(pctS(b.preG))}/yr in the ${b.kB} months before, ${esc(pctS(b.postG))}/yr since (${esc(pp(b.dG))}); lines changed ÷ size ${esc(fmtPctAbs(b.preC))} → ${esc(fmtPctAbs(b.postC))} /yr${b.ok ? "" : ", too recent to judge"}.` : ".")) +
    ` <button class="mini" type="button" data-go="adoption" data-repo="${esc(r)}">AI detail →</button>`;

  const ev = (D.events[r] || []).filter(([i]) => i >= S.from && i <= S.to);
  $("d-events").innerHTML = ev.length
    ? "<thead><tr><th>Month</th><th>Net code lines</th><th>Main directories (net code lines)</th></tr></thead><tbody>" +
      ev.map(([i, net, top]) => `<tr><td>${esc(M[i])}</td><td>${esc((net > 0 ? "+" : "") + fmtN(net, 2))}</td><td style="text-align:left">${
        top.map(([d, nc]) => `<code>${esc(d)}</code> ${esc((nc > 0 ? "+" : "") + fmtN(nc, 1))}`).join(", ")}</td></tr>`).join("") + "</tbody>"
    : "<tbody><tr><td>No step changes in range. Growth is gradual.</td></tr></tbody>";
  const dirs = D.dirs[r] || [];
  $("d-dirs").innerHTML = "<thead><tr><th>Directory</th><th>" + esc(M[0]) + "</th><th>" + esc(M[M.length - 1]) + "</th><th>Change</th></tr></thead><tbody>" +
    dirs.map(([d, cs, ce]) => `<tr><td><code>${esc(d)}</code></td><td>${esc(fmtN(cs, 1))}</td><td>${esc(fmtN(ce, 1))}</td><td>${esc(((ce - cs) > 0 ? "+" : "") + fmtN(ce - cs, 1))}</td></tr>`).join("") + "</tbody>";
}

// ---------- controls ----------
function setSeg(id, v) { for (const b of $(id).querySelectorAll("button")) b.classList.toggle("on", (b.dataset.v ?? b.dataset.preset) === String(v)); }
function toggleHl(repo) {
  if (!repo || !D.series[repo]) return;
  const i = S.hl.indexOf(repo);
  if (i >= 0) S.hl.splice(i, 1);
  else { if (S.hl.length >= HL_SLOTS.length) S.hl.shift(); S.hl.push(repo); }
  render();
}
function renderChips() {
  $("chips").innerHTML = S.hl.map((r) =>
    `<span class="chip"><i style="background:${hlColor(r)}"></i>${esc(r.split("/")[1])}<button data-rm="${esc(r)}" aria-label="Remove ${esc(r)}">×</button></span>`).join("");
}
function renderLangs() {
  const langs = [...new Set(D.repos.map((r) => r.language))].sort();
  const n = (l) => D.repos.filter((r) => r.language === l).length;
  $("langs").innerHTML = `<div class="ddact"><button data-all="1">All</button><button data-all="0">None</button></div>` +
    langs.map((l) => `<label><input type="checkbox" value="${esc(l)}" ${S.langs.has(l) ? "checked" : ""}> ${esc(l)} <span class="flabel">${n(l)}</span></label>`).join("");
  $("langsum").textContent = S.langs.size === langs.length ? "All" : `${S.langs.size} of ${langs.length}`;
}
function writeHash() {
  const p = new URLSearchParams();
  p.set("from", M[S.from]); p.set("to", M[S.to]);
  if (S.hl.length) p.set("hl", S.hl.join(","));
  const all = new Set(D.repos.map((r) => r.language));
  if (S.langs.size !== all.size) p.set("lang", [...S.langs].join(","));
  if (S.basis !== "code") p.set("basis", S.basis);
  if (S.agg !== "median") p.set("agg", S.agg);
  if (S.smooth !== 3) p.set("smooth", S.smooth);
  if (S.locmode !== "index") p.set("loc", S.locmode);
  if (S.steps !== "keep") p.set("steps", S.steps);
  if (S.detail) p.set("repo", S.detail);
  if (S.view !== (D.adoption ? "adoption" : "growth")) p.set("view", S.view);
  if (S.ax !== "score") p.set("ax", S.ax);
  if (S.align !== "calendar") p.set("align", S.align);
  if (S.mapmode !== "now") p.set("map", S.mapmode);
  if (S.amapcol !== "stage") p.set("amc", S.amapcol);
  if (S.gmapcol !== "dgrowth") p.set("gmc", S.gmapcol);
  if (S.bametric !== "growth") p.set("ba", S.bametric);
  history.replaceState(null, "", "#" + p.toString());
}
function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  const mi = (v, d) => { const i = M.indexOf(v); return i >= 0 ? i : d; };
  S.from = mi(p.get("from"), 0); S.to = mi(p.get("to"), M.length - 1);
  if (S.to - S.from < 2) { S.from = 0; S.to = M.length - 1; }
  S.hl = (p.get("hl") || "").split(",").filter((r) => D.series[r]).slice(0, 3);
  const all = D.repos.map((r) => r.language);
  S.langs = new Set(p.get("lang") ? p.get("lang").split(",").filter((l) => all.includes(l)) : all);
  if (!S.langs.size) S.langs = new Set(all);
  S.basis = ["all", "src", "test"].includes(p.get("basis")) ? p.get("basis") : "code";
  S.agg = p.get("agg") === "total" ? "total" : "median";
  S.smooth = [1, 3, 6].includes(+p.get("smooth")) ? +p.get("smooth") : 3;
  S.locmode = ["abs", "onset"].includes(p.get("loc")) ? p.get("loc") : "index";
  S.steps = p.get("steps") === "remove" ? "remove" : "keep";
  S.detail = D.series[p.get("repo")] ? p.get("repo") : null;
  S.view = p.get("view") === "growth" || !D.adoption ? "growth" : "adoption";
  S.ax = ["score", "intensity", "breadth", "onset", "size"].includes(p.get("ax")) ? p.get("ax") : "score";
  S.align = p.get("align") === "onset" ? "onset" : "calendar";
  S.mapmode = p.get("map") === "ba" ? "ba" : "now";
  S.amapcol = p.get("amc") === "dgrowth" ? "dgrowth" : "stage";
  S.gmapcol = p.get("gmc") === "stage" ? "stage" : "dgrowth";
  S.bametric = p.get("ba") === "churn" ? "churn" : "growth";
}

function render() {
  const view = S.view === "adoption" ? "adoption" : "growth", prev = document.querySelector(".viz-root").dataset.view;
  document.querySelector(".viz-root").dataset.view = view;
  $("v-growth").hidden = view !== "growth"; $("v-adoption").hidden = view !== "adoption";
  for (const b of $("tabs").querySelectorAll("button")) { b.classList.toggle("on", b.dataset.v === view); b.setAttribute("aria-selected", b.dataset.v === view); }
  if (prev !== view) for (const [id, c] of Object.entries(charts)) if ($(id).closest("main") === $("v-" + view)) c.resize();
  if (view === "adoption") {
    const pre = S.to === M.length - 1 ? (S.from === 0 ? "all" : M[S.from] === "2023-01" ? "2023" : S.to - S.from === 23 ? "24" : "") : "";
    for (const b of $("presets").querySelectorAll("button")) b.classList.toggle("on", b.dataset.preset === pre);
    $("from").value = S.from; $("to").value = S.to;
    renderChips(); renderLangs(); renderAdoption(); writeHash();
    return;
  }
  renderGrowth();
}
function renderGrowth() {
  const repos = scopeRepos().filter((r) => D.repos.find((x) => x.repo === r).has_loc);
  setSeg("basis", S.basis); setSeg("agg", S.agg); setSeg("smooth", S.smooth); setSeg("locmode", S.locmode); setSeg("steps", S.steps);
  for (const b of $("steps").querySelectorAll("button")) b.disabled = S.basis !== "code";
  const pre = S.to === M.length - 1 ? (S.from === 0 ? "all" : M[S.from] === "2023-01" ? "2023" : S.to - S.from === 23 ? "24" : "") : "";
  for (const b of $("presets").querySelectorAll("button")) b.classList.toggle("on", b.dataset.preset === pre);
  $("from").value = S.from; $("to").value = S.to;
  renderChips(); renderLangs();
  $("subtitle").textContent = `Measured lines of code, change rate and PR volume in ${repos.length} large, org-owned GitHub codebases, ${M[S.from]} to ${M[S.to]}.`;
  if (!repos.length) { $("tiles").innerHTML = "<p>No repos match the filters.</p>"; return; }
  const locRepos = repos.filter((r) => !isReset(r));
  renderTiles(repos);
  renderLoc(locRepos);
  renderYoy(locRepos);
  renderTurnover(locRepos);
  if (D.adoption) { renderMap("g", repos); renderBA(repos); setSeg("g-mapmode", S.mapmode); setSeg("g-mapcol", S.gmapcol); setSeg("g-bametric", S.bametric); }
  renderDecomp(repos);
  const stats = repoStats(repos);
  renderScatter(stats);
  renderPrSize(repos);
  renderTable(stats);
  renderDetail();
  writeHash();
}

function wire() {
  const opts = M.map((m, i) => `<option value="${i}">${m}</option>`).join("");
  $("from").innerHTML = opts; $("to").innerHTML = opts;
  $("from").onchange = (e) => { S.from = Math.min(+e.target.value, S.to - 2); render(); };
  $("to").onchange = (e) => { S.to = Math.max(+e.target.value, S.from + 2); render(); };
  $("presets").onclick = (e) => {
    const p = e.target.dataset.preset; if (!p) return;
    S.to = M.length - 1;
    S.from = p === "all" ? 0 : p === "2023" ? Math.max(0, M.indexOf("2023-01")) : Math.max(0, S.to - 23);
    render();
  };
  const seg = (id, key, cast = String) => { $(id).onclick = (e) => { const v = e.target.dataset.v; if (v === undefined) return; S[key] = cast(v); render(); }; };
  seg("basis", "basis"); seg("agg", "agg"); seg("steps", "steps"); seg("smooth", "smooth", Number); seg("locmode", "locmode");
  $("repolist").innerHTML = D.repos.map((r) => `<option value="${esc(r.repo)}">`).join("");
  $("hlinput").onchange = (e) => { const v = e.target.value.trim(); const m = D.repos.find((r) => r.repo.toLowerCase() === v.toLowerCase() || r.repo.split("/")[1].toLowerCase() === v.toLowerCase()); if (m && !S.hl.includes(m.repo)) toggleHl(m.repo); e.target.value = ""; };
  $("chips").onclick = (e) => { if (e.target.dataset.rm) toggleHl(e.target.dataset.rm); };
  $("langs").onchange = (e) => { if (e.target.checked) S.langs.add(e.target.value); else S.langs.delete(e.target.value); if (!S.langs.size) S.langs.add(e.target.value); render(); };
  $("langs").onclick = (e) => {
    if (e.target.dataset.all === undefined) return;
    const all = D.repos.map((r) => r.language);
    S.langs = new Set(e.target.dataset.all === "1" ? all : [all.sort()[0]]);
    render();
  };
  document.addEventListener("click", (e) => { const dd = $("langdd"); if (dd.open && !dd.contains(e.target)) dd.open = false; });
  $("tbl").onclick = (e) => {
    const th = e.target.closest("th[data-k]");
    if (th) { const k = th.dataset.k; S.sortDir = S.sort === k ? -S.sortDir : (k === "repo" || k === "language" ? 1 : -1); S.sort = k; render(); return; }
    if (e.target.dataset.star) { toggleHl(e.target.dataset.star); return; }
    if (e.target.closest("a")) return;
    const tr = e.target.closest("tr[data-repo]");
    if (tr) { S.detail = S.detail === tr.dataset.repo ? null : tr.dataset.repo; render(); if (S.detail) $("detail").scrollIntoView({ behavior: "smooth", block: "start" }); }
  };
  $("tbl").onkeydown = (e) => { if (e.key === "Enter" && e.target.matches("tr[data-repo]")) e.target.click(); };
  $("tabs").onclick = (e) => { const v = e.target.dataset.v; if (!v || v === S.view) return; S.view = v; render(); scrollTo({ top: 0 }); };
  if (D.adoption) { wireAdoption(); wireMap(); } else $("tabs").hidden = true;
  const themes = ["auto", "light", "dark"];
  $("theme").onclick = () => {
    const cur = document.documentElement.dataset.theme || "auto";
    const next = themes[(themes.indexOf(cur) + 1) % 3];
    if (next === "auto") delete document.documentElement.dataset.theme; else document.documentElement.dataset.theme = next;
    $("theme").textContent = "Theme: " + next;
    render();
  };
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", render);
  let t; addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => Object.values(charts).forEach((c) => c.resize()), 120); });
}

async function main() {
  D = await (await fetch("data/data.json")).json();
  M = D.months;
  FI = Object.fromEntries(D.fields.map((f, i) => [f, i]));
  readHash();
  wire();
  $("gen").textContent = `Data generated ${D.generated.slice(0, 10)} · ${D.repos.length} repos · ${M[0]} to ${M[M.length - 1]}.`;
  render();
}
main();
