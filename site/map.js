/* Codebase map (size × change) and before/after-AI-onset views. Shared by both tabs.
   Loaded after adoption.js and before app.js; uses helpers from both. */
"use strict";

const MIN_AFTER = 6;      // months since onset before a repo's before/after comparison counts
const MAX_WIN = 12;       // longest before-window compared
const ISO = [0.1, 0.25, 0.5, 1, 2];   // churn ÷ size per year, map diagonals
const onIdx = (r) => (AS(r) && AS(r).onset ? M.indexOf(AS(r).onset) : null);

// The adoption tab hides the Lines / Step-changes controls, so its map is pinned to code lines with steps removed.
const mapOpts = (tab) => (tab === "a" ? { basis: "code", steps: true } : { basis: S.basis, steps: S.steps === "remove" });
const locFull = (r, o) => raw(r, LOC_FIELD[o.basis]);
function stepC(r, o) {
  const C = new Array(M.length).fill(0);
  if (!(o.steps && o.basis === "code")) return C;
  for (const [i, net] of D.events[r] || []) C[i] += net;
  for (let i = 1; i < C.length; i++) C[i] += C[i - 1];
  return C;
}
function churnFull(r, o) {
  const c = raw(r, o.basis === "all" ? "churn_all" : "churn_code").slice();
  if (o.steps && o.basis === "code") for (const [i, net] of D.events[r] || []) if (num(c[i])) c[i] = Math.max(0, c[i] - Math.abs(net));
  return c;
}
function trail12(c, i) {
  if (i < 11) return null;
  const w = c.slice(i - 11, i + 1);
  return w.every(num) ? w.reduce((s, x) => s + x, 0) : null;
}
// annualised LOC growth between month-ends i0 and i1, net of step changes in between
function growthBetween(L, C, i0, i1) {
  if (!num(L[i0]) || !num(L[i1]) || L[i0] <= 0 || i1 <= i0) return null;
  const ratio = (L[i1] - (C[i1] - C[i0])) / L[i0];
  return ratio > 0 ? Math.pow(ratio, 12 / (i1 - i0)) - 1 : null;
}
// annualised churn over months a..b, absolute and as a share of the mean codebase size
function churnBetween(L, c, a, b) {
  const w = c.slice(a, b + 1), l = L.slice(a, b + 1).filter(num);
  if (!w.length || !w.every(num) || !l.length) return { annual: null, rate: null };
  const annual = (w.reduce((s, x) => s + x, 0) * 12) / w.length;
  const ml = l.reduce((s, x) => s + x, 0) / l.length;
  return { annual, rate: ml > 0 ? annual / ml : null };
}
// before = the kB months ending at onset−1; after = onset → S.to (kA months); kB = min(kA, 12)
function beforeAfter(r, o, oi) {
  if (oi === null || oi > S.to) return null;
  const kA = S.to - oi + 1, kB = Math.min(kA, MAX_WIN);
  if (oi - kB - 1 < 0) return null;
  const L = locFull(r, o), C = stepC(r, o), c = churnFull(r, o);
  const preG = growthBetween(L, C, oi - kB - 1, oi - 1), postG = growthBetween(L, C, oi - 1, S.to);
  const pre = churnBetween(L, c, oi - kB, oi - 1), post = churnBetween(L, c, oi, S.to);
  return {
    oi, kA, kB, ok: kA >= MIN_AFTER, preG, postG, preC: pre.rate, postC: post.rate,
    preCA: pre.annual, postCA: post.annual, preL: L[oi - 1], postL: L[S.to],
    dG: num(preG) && num(postG) ? postG - preG : null, dC: num(pre.rate) && num(post.rate) ? post.rate - pre.rate : null,
  };
}
// adopters at their own onset; repos with no visible onset at the median adopter onset (the control)
function baAll(repos, o) {
  const ons = repos.map(onIdx).filter((i) => i !== null && i <= S.to);
  const pseudo = ons.length ? Math.round(median(ons)) : null;
  const by = {};
  for (const r of repos) {
    const oi = onIdx(r);
    if (oi !== null && oi > S.to) { by[r] = null; continue; }   // onset after the range end: neither group
    if (isReset(r)) { by[r] = null; continue; }                  // codebase reset: growth/churn rates describe the wipe
    const b = beforeAfter(r, o, oi !== null ? oi : pseudo);
    by[r] = b ? { ...b, adopter: oi !== null } : null;
  }
  return { by, pseudo };
}
const pp = (v) => (num(v) ? (v >= 0 ? "+" : "−") + Math.abs(v * 100).toFixed(1) + " pts" : "–");
const pctS = (v) => (num(v) ? (v >= 0 ? "+" : "−") + Math.abs(v * 100).toFixed(1) + "%" : "–");
function dvColor(b) {
  if (!b || !b.adopter || !b.ok || !num(b.dG)) return null;
  const d = b.dG;
  return css(d <= -0.1 ? "--dv-0" : d <= -0.03 ? "--dv-1" : d < 0.03 ? "--dv-2" : d < 0.1 ? "--dv-3" : "--dv-4");
}

// ---------- AI onset marks for the calendar charts on the growth tab ----------
function onsetDots(repos, fn) {
  const data = [];
  for (const r of repos) {
    const oi = onIdx(r);
    if (oi === null || oi < S.from || oi > S.to) continue;
    const v = fn(r)[oi - S.from];
    if (!num(v)) continue;
    const h = hlColor(r);
    data.push({
      value: [oi - S.from, v], symbolSize: h ? 10 : 5,
      itemStyle: { color: h ? css("--surface-1") : css("--text-secondary"), borderColor: h || "transparent", borderWidth: h ? 2.5 : 0, opacity: h ? 1 : 0.55 },
      label: { show: !!h, formatter: "AI onset", position: "top", color: h || undefined, fontSize: 11 }, z: h ? 7 : 6,
    });
  }
  return { type: "scatter", id: "onsets", data, silent: true, z: 6, tooltip: { show: false } };
}
function aiEra(repos) {
  const ons = repos.map(onIdx).filter((i) => i !== null && i <= S.to);
  if (!ons.length) return undefined;
  const f = Math.max(Math.min(...ons), S.from);
  return {
    silent: true, itemStyle: { color: css("--ghost") },
    label: { show: true, position: "insideTopLeft", color: css("--text-secondary"), fontSize: 11 },
    data: [[{ xAxis: f - S.from, name: "AI coding era →" }, { xAxis: S.to - S.from }]],
  };
}

// ---------- chart 1, aligned to AI onset ----------
function renderLocOnset(repos) {
  const o = mapOpts("g"), BA = baAll(repos, o);
  const ad = repos.filter((r) => BA.by[r] && BA.by[r].adopter), ctl = repos.filter((r) => BA.by[r] && !BA.by[r].adopter);
  const maxPost = Math.max(1, ...ad.map((r) => S.to - onIdx(r)));
  const xs = Array.from({ length: maxPost + 25 }, (_, j) => j - 24);
  const cache = {};
  const fn = (r, oi) => {
    const key = r + oi;
    if (cache[key]) return cache[key];
    const L = locFull(r, o), C = stepC(r, o), b = L[oi - 1];
    return (cache[key] = xs.map((d) => {
      const i = oi + d;
      if (i < 0 || i > S.to || !num(L[i]) || !num(b) || b <= 0) return null;
      const v = ((L[i] - (C[i] - C[oi - 1])) / b) * 100;
      return v > 0 ? v : null;
    }));
  };
  const adF = (r) => fn(r, onIdx(r));
  const colMed = (rs, f) => xs.map((_, j) => { const col = rs.map((r) => f(r)[j]).filter(num); return { n: col.length, v: col.length >= 5 ? median(col) : null }; });
  const aggA = colMed(ad, adF), aggC = BA.pseudo !== null ? colMed(ctl, (r) => fn(r, BA.pseudo)) : xs.map(() => ({ n: 0, v: null }));
  const oo = base();
  oo.xAxis.data = xs.map((d) => (d > 0 ? "+" : "") + d);
  oo.xAxis.axisLabel.formatter = (v) => (+v % 6 === 0 ? (v === "0" ? "onset" : v + " mo") : "");
  oo.yAxis.type = "log"; oo.yAxis.axisLabel.formatter = fmtAxis;
  oo.yAxis.min = (e) => Math.max(e.min / 1.05, 1); oo.yAxis.max = (e) => e.max * 1.05;
  oo.yAxis.axisLabel.showMinLabel = false; oo.yAxis.axisLabel.showMaxLabel = false;
  const tt = ttFormatter((v) => v.toFixed(0));
  oo.tooltip.formatter = (ps) => {
    if (!ps.length) return "";
    const j = ps[0].dataIndex;
    return tt(ps).replace(/<\/div>$/, `<div class="r"><span>n = ${aggA[j].n} adopters · ${aggC[j].n} non-adopters</span></div></div>`);
  };
  oo.series = [
    ...spaghetti(ad, adF),
    lineS("No visible AI (at median onset)", aggC.map((a) => a.v), css("--text-secondary"), { id: "ctl", lineStyle: { width: 2, type: "dashed", color: css("--text-secondary") }, endLabel: endLabel("No visible AI"), z: 4 }),
    lineS("Median adopter", aggA.map((a) => a.v), css("--agg"), { id: "agg", lineStyle: { width: 2.5, color: css("--agg") }, endLabel: endLabel("Median adopter"), z: 5,
      markLine: { silent: true, symbol: "none", lineStyle: { color: css("--text-primary"), type: "solid", width: 1 },
        label: { formatter: "AI onset", color: css("--text-primary"), position: "insideEndTop" }, data: [{ xAxis: "0" }] } }),
    ...highlights((r) => (BA.by[r] && BA.by[r].adopter ? adF(r) : [])),
  ];
  setOpt("c-loc", oo);
  const at = (a, d) => (a[d + 24] ? a[d + 24].v : null);
  const g = (a, d) => { const v = at(a, d); return num(v) ? (d < 0 ? 100 / v - 1 : v / 100 - 1) : null; };
  const d = num(at(aggA, 12)) ? 12 : num(at(aggA, 6)) ? 6 : null;
  $("t-loc").textContent = d === null ? "Too few adopters have enough months after onset to compare." :
    `Each line is a repo indexed to its size the month before its first sustained AI use (= 100). In the ${d} months after onset the median adopter grew ${pctS(g(aggA, d))} (n = ${aggA[d + 24].n}); in the ${d} months before, ${pctS(g(aggA, -d))}. ` +
    (num(at(aggC, d)) ? `Repos with no visible AI, aligned to the median onset (${ym(M[BA.pseudo])}), grew ${pctS(g(aggC, d))} after and ${pctS(g(aggC, -d))} before.` : "");
}

// ---------- codebase map ----------
function renderMap(tab, repos) {
  const id = tab + "-map", o = mapOpts(tab), col = tab === "a" ? S.amapcol : S.gmapcol, ba = S.mapmode === "ba";
  const BA = baAll(repos, o);
  const maxPr = Math.max(...repos.map(recentPrs), 1);
  const pts = [];
  for (const r of repos) {
    const L = locFull(r, o), c = churnFull(r, o), b = BA.by[r];
    let x = L[S.to], y = trail12(c, S.to), x0 = null, y0 = null;
    if (ba) { if (!b || (b.adopter && !b.ok)) continue; x = b.postL; y = b.postCA; x0 = b.preL; y0 = b.preCA; }
    if (!num(x) || !num(y) || x <= 0 || y <= 0) continue;
    pts.push({ r, x, y, x0, y0, b });
  }
  const c = mount(id);
  if (!pts.length) { setOpt(id, {}); $(tab + "-mapcard").innerHTML = "<p class='note'>No repos to place.</p>"; return; }
  const sel = S.detail && pts.find((p) => p.r === S.detail) ? S.detail : null;
  // trajectory of the selected repo: month-end size vs trailing-12-month churn
  const traj = [];
  let trajOn = null;
  if (sel) {
    const L = locFull(sel, o), ch = churnFull(sel, o), oi = onIdx(sel);
    for (let i = Math.max(S.from, 11); i <= S.to; i++) {
      const y = trail12(ch, i);
      if (num(L[i]) && num(y) && y > 0) { traj.push([L[i], y, M[i]]); if (i === oi) trajOn = [L[i], y]; }
    }
  }
  const allX = [...pts.map((p) => p.x), ...pts.map((p) => p.x0).filter(num), ...traj.map((t) => t[0])];
  const allY = [...pts.map((p) => p.y), ...pts.map((p) => p.y0).filter(num), ...traj.map((t) => t[1])].filter((v) => v > 0);
  const xa = Math.min(...allX) / 1.5, xb = Math.max(...allX) * 1.5, ya = Math.min(...allY) / 1.5, yb = Math.max(...allY) * 1.5;
  const t2 = css("--text-secondary"), hl = new Set(S.hl);
  const colorOf = (p) => (col === "stage" ? stColor(AS(p.r) ? AS(p.r).stage : 0) : dvColor(p.b));
  const iso = ISO.map((t) => {
    const s = Math.max(xa, ya / t), e = Math.min(xb, yb / t);
    if (s >= e) return null;
    return { type: "line", id: "iso" + t, data: [[s, s * t], [e, e * t]], silent: true, showSymbol: false, z: 1,
      lineStyle: { width: 1, color: t === 1 ? css("--axis") : css("--grid") }, tooltip: { show: false },
      endLabel: { show: true, formatter: (t * 100) + "%/yr", color: t2, fontSize: 11 } };
  }).filter(Boolean);
  const data = pts.map((p) => {
    const on = hl.has(p.r) || p.r === sel, fill = colorOf(p);
    return {
      name: p.r, repo: p.r, value: [p.x, p.y], symbolSize: 7 + 14 * Math.sqrt(recentPrs(p.r) / maxPr),
      itemStyle: { color: fill || css("--surface-1"), borderColor: on ? css("--text-primary") : fill ? css("--surface-1") : css("--text-secondary"), borderWidth: on ? 2.5 : fill ? 1 : 1.5 },
      label: { show: true, formatter: short(p.r), position: "right", distance: 4, color: on ? css("--text-primary") : t2, fontSize: 11, fontWeight: on ? 600 : 400 },
      z: on ? 6 : 4,
    };
  });
  const mx = median(pts.map((p) => p.x)), my = median(pts.map((p) => p.y));
  const corner = (name, a, b, pos) => [{ coord: a, name, itemStyle: { color: "transparent" },
    label: { show: true, position: pos, color: css("--text-primary"), fontSize: 12, fontWeight: 600 } }, { coord: b }];
  const series = [...iso];
  if (ba) {
    series.push({
      type: "lines", id: "arrows", coordinateSystem: "cartesian2d", silent: true, z: 3, symbol: ["none", "arrow"], symbolSize: 7,
      data: pts.filter((p) => num(p.x0) && num(p.y0) && p.y0 > 0).map((p) => ({ coords: [[p.x0, p.y0], [p.x, p.y]],
        lineStyle: { color: p.b.adopter ? (colorOf(p) || t2) : t2, width: p.r === sel ? 2 : 1.2, type: p.b.adopter ? "solid" : "dashed", opacity: p.b.adopter && p.b.ok ? 0.85 : 0.45 } })),
    }, {
      type: "scatter", id: "mbefore", silent: true, z: 3, symbolSize: 5, tooltip: { show: false },
      data: pts.filter((p) => num(p.x0) && num(p.y0) && p.y0 > 0).map((p) => ({ value: [p.x0, p.y0], itemStyle: { color: css("--surface-1"), borderColor: t2, borderWidth: 1 } })),
    });
  }
  if (traj.length) series.push({
    type: "line", id: "mtraj", data: traj, showSymbol: false, z: 5, silent: true, smooth: 0.2,
    lineStyle: { width: 1.5, color: css("--text-primary"), opacity: 0.7 }, tooltip: { show: false },
    markPoint: trajOn ? { symbol: "circle", symbolSize: 12, silent: true, label: { show: true, formatter: "AI onset", position: "left", color: css("--text-primary"), fontSize: 11 },
      itemStyle: { color: "transparent", borderColor: css("--text-primary"), borderWidth: 2 }, data: [{ coord: trajOn }] } : undefined,
  });
  series.push({
    type: "scatter", id: "mpts", data, cursor: "pointer", labelLayout: { hideOverlap: true }, emphasis: { scale: 1.25 },
    markLine: { silent: true, symbol: "none", lineStyle: { color: css("--axis"), type: "dashed" }, label: { show: false }, data: [{ xAxis: mx }, { yAxis: my }] },
    markArea: { silent: true, data: [
      corner("Small & busy", [xa, yb], [mx, my], "insideTopLeft"), corner("Large & busy", [mx, yb], [xb, my], "insideTopRight"),
      corner("Small & stable", [xa, my], [mx, ya], "insideBottomLeft"), corner("Large & stable", [mx, my], [xb, ya], "insideBottomRight"),
    ] },
  });
  // keep the viewer's zoom across re-renders (clicking a dot re-renders the page)
  const prev = c.getOption ? c.getOption() : null;
  const keep = (zid) => { const z = prev && (prev.dataZoom || []).find((d) => d.id === zid); return z ? { start: z.start, end: z.end } : { start: 0, end: 100 }; };
  const unit = BASIS_WORD[o.basis];
  setOpt(id, {
    animationDuration: 300, animationDurationUpdate: 500, textStyle: { fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif' },
    grid: { left: 64, right: 84, top: 16, bottom: 74 },
    tooltip: { ...ttBox(), formatter: (e) => (e.seriesId === "mpts" ? mapTip(e.data.repo, BA.by[e.data.repo], o) : "") },
    xAxis: { ...lim(valAxis("log", xa, xb, fmtAxis, `Lines of ${unit}${ba ? " (now)" : ""}, ${ym(M[S.to])} (log)`)), nameGap: 26 },
    yAxis: { ...lim(valAxis("log", ya, yb, fmtAxis, ba ? `Lines changed per year (annualised), before → after AI onset (log)` : `Lines changed, 12 months to ${ym(M[S.to])} (log)`)), nameGap: 44 },
    dataZoom: [
      { type: "inside", id: "zx", xAxisIndex: 0, filterMode: "none", zoomOnMouseWheel: "ctrl", moveOnMouseWheel: false, ...keep("zx") },
      { type: "inside", id: "zy", yAxisIndex: 0, filterMode: "none", zoomOnMouseWheel: "ctrl", moveOnMouseWheel: false, ...keep("zy") },
      { type: "slider", id: "szx", xAxisIndex: 0, filterMode: "none", height: 12, bottom: 6, showDetail: false, brushSelect: false, ...keep("zx") },
      { type: "slider", id: "szy", yAxisIndex: 0, filterMode: "none", width: 12, right: 6, showDetail: false, brushSelect: false, ...keep("zy") },
    ],
    series,
  });
  if (!c._mClick) {
    c._mClick = true;
    c.on("click", (e) => { if (e.seriesId === "mpts") { const r = e.data.repo; S.detail = r; if (!S.hl.includes(r)) toggleHl(r); else render(); } });
  }
  // legend, takeaway, card
  const leg = col === "stage"
    ? AP().stages.map((n, i) => `<span><i class="dot" style="background:${stColor(i)}"></i>${esc(n)}</span>`).join("")
    : [["--dv-0", "≥10 pts slower"], ["--dv-1", "3–10 slower"], ["--dv-2", "about the same"], ["--dv-3", "3–10 faster"], ["--dv-4", "≥10 pts faster"]]
      .map(([v, n]) => `<span><i class="dot" style="background:${css(v)}"></i>${n}</span>`).join("") + `<span><i class="ring" style="border-color:${t2};border-width:1.5px"></i>no visible AI or &lt;${MIN_AFTER} mo since onset</span>`;
  $(tab + "-map-legend").innerHTML = leg + `<span class="flabel">dot size = merged PRs / month · diagonals = lines changed per year ÷ size</span>`;
  // median share of its size each stage group changed in the 12 months to S.to, under line settings oo
  const shares = (oo) => [(st) => st >= 2, (st) => st === 1, (st) => st === 0].map((f) => {
    const v = repos.filter((r) => AS(r) && f(AS(r).stage)).map((r) => {
      const L = locFull(r, oo)[S.to], y = trail12(churnFull(r, oo), S.to);
      return num(L) && num(y) && L > 0 && y > 0 ? y / L : null;
    }).filter(num);
    return v.length ? pctS(median(v)).replace("+", "") : "–";
  });
  const tr = (p) => p.y / p.x;
  const grp = (f) => pts.filter((p) => AS(p.r) && f(AS(p.r).stage));
  const busy = (rs) => rs.length ? pctS(median(rs.map(tr))).replace("+", "") : "–";
  const ad = pts.filter((p) => p.b && p.b.adopter && p.b.ok && num(p.b.dC)), ct = pts.filter((p) => p.b && !p.b.adopter && num(p.b.dC));
  $(tab + "-t-map").textContent = ba
    ? `Arrows run from each repo's position over the months before AI onset to its position since. Annualised lines changed ÷ size moved a median ${pp(median(ad.map((p) => p.b.dC)))} for ${ad.length} adopters with ≥${MIN_AFTER} months since onset, vs ${pp(median(ct.map((p) => p.b.dC)))} for ${ct.length} repos with no visible AI over the same calendar windows (dashed arrows).`
    : `Repos that are Adopting or Embedded changed a median ${shares(o)[0]} of their size in the last 12 months; Experimenting repos ${shares(o)[1]}; repos with no visible AI ${shares(o)[2]} (${basisWords(o)}). ` +
      (sameOpts(o, mapOpts("a")) ? "" : `With ${basisWords(mapOpts("a"))}, as in the ${tab === "a" ? "growth" : "AI adoption"} view, the same medians are ${shares(mapOpts("a")).join(", ")}. `) +
      (tab === "a" && !sameOpts(mapOpts("g"), o) ? `The growth view's map follows its own Lines and Step-changes controls, so it can show different figures. ` : "") +
      `Bigger codebases change more lines but a smaller share of themselves.`;
  $(tab + "-n-map").textContent = (tab === "a" ? "Code lines, with step changes removed. " : `Follows the Lines and Step-changes controls above. `) +
    `Pinch, or Ctrl + scroll, to zoom; drag to pan; the sliders zoom one axis. Click a dot to select it: its month-by-month path across the map is drawn, and the card on the right links to its detail. Dashed lines split the repos at the median size and the median lines changed. ` +
    (ba ? `Adopters with fewer than ${MIN_AFTER} months since onset are left out. Before = the ${MAX_WIN} months (fewer if onset is more recent) before onset; after = onset → ${ym(M[S.to])}. Repos with no visible AI use the median adopter onset${BA.pseudo !== null ? " (" + ym(M[BA.pseudo]) + ")" : ""}.` : "");
  renderMapCard(tab, sel, BA.by[sel], o);
}
const sameOpts = (a, b) => a.basis === b.basis && a.steps === b.steps;
const basisWords = (o) => `lines of ${BASIS_WORD[o.basis]}, step changes ${o.steps && o.basis === "code" ? "removed" : "kept"}`;
// hide the odd-valued min/max ticks of a padded log axis
function lim(ax) { ax.axisLabel = { ...ax.axisLabel, showMinLabel: false, showMaxLabel: false }; return ax; }
function mapTip(r, b, o) {
  const s = AS(r), L = locFull(r, o), ch = trail12(churnFull(r, o), S.to);
  const rows = [
    ["Size", fmtN(L[S.to], 2) + " lines"], ["Changed, 12 mo", num(ch) ? `${fmtN(ch, 2)} (${fmtPctAbs(ch / L[S.to])} of size)` : "–"],
    ["Stage", s ? AP().stages[s.stage] : "–"], ["AI onset", s && s.onset ? ym(s.onset) : "none visible"],
  ];
  if (b && b.adopter) rows.push(["Growth /yr", `${pctS(b.preG)} → ${pctS(b.postG)}${b.ok ? "" : " (too recent)"}`], ["Changed ÷ size /yr", `${fmtPctAbs(b.preC)} → ${fmtPctAbs(b.postC)}`]);
  return `<div class="tt"><div class="h">${esc(r)}</div>` + rows.map(([k, v]) => `<div class="r"><b>${esc(v)}</b><span>${esc(k)}</span></div>`).join("") + "</div>";
}
function renderMapCard(tab, r, b, o) {
  const box = $(tab + "-mapcard");
  if (!r) {
    box.innerHTML = `<p class="note">Click a dot to see that repo here. Its path over time is drawn on the map.</p><p class="note">Zoom: pinch or Ctrl + scroll, or use the sliders. Drag to pan.</p>`;
    return;
  }
  const s = AS(r), meta = D.repos.find((x) => x.repo === r), L = locFull(r, o), ch = trail12(churnFull(r, o), S.to);
  const row = (k, v) => `<div class="kv"><span>${esc(k)}</span><b>${esc(v)}</b></div>`;
  box.innerHTML = `<h3 class="mc-h">${esc(r)}</h3><p class="flabel">${esc(meta.language)} · ${esc(meta.stars.toLocaleString())} stars</p>` +
    (s ? `<p class="stage"><i style="background:${stColor(s.stage)}"></i>${esc(AP().stages[s.stage])} · onset ${esc(s.onset ? ym(s.onset) : "none visible")}</p>` : "") +
    row("Size", fmtN(L[S.to], 2) + " lines") + row("Changed, 12 mo", num(ch) ? fmtN(ch, 2) + " lines" : "–") +
    row("Changed ÷ size", num(ch) ? fmtPctAbs(ch / L[S.to]) : "–") + row("Merged PRs / mo", fmtN(recentPrs(r))) +
    (s ? row("Marker share", pct(s.intensity)) : "") +
    (b ? `<h3>${b.adopter ? "Before → after AI onset" : "Before → after median onset (control)"}</h3>` +
      row(`Growth /yr (${b.kB} → ${b.kA} mo)`, `${pctS(b.preG)} → ${pctS(b.postG)}`) + row("Change", pp(b.dG)) +
      row("Changed ÷ size /yr", `${fmtPctAbs(b.preC)} → ${fmtPctAbs(b.postC)}`) +
      (b.ok ? "" : `<p class="note">Only ${b.kA} months since onset: too recent to judge.</p>`) : "") +
    `<div class="mc-btns"><button data-go="growth" data-repo="${esc(r)}">Growth detail →</button><button data-go="adoption" data-repo="${esc(r)}">AI detail →</button><button class="ghost" data-clear="1">Clear</button></div>`;
}

// ---------- did growth speed up after onset? (dumbbell) ----------
function renderBA(repos) {
  const o = mapOpts("g"), BA = baAll(repos, o), g = S.bametric === "growth";
  const v = (b) => (g ? [b.preG, b.postG] : [b.preC, b.postC]);
  const dv = (b) => (g ? b.dG : b.dC);
  const valid = (r) => BA.by[r] && v(BA.by[r]).every(num);
  const ad = repos.filter((r) => valid(r) && BA.by[r].adopter && BA.by[r].ok).sort((a, b) => dv(BA.by[b]) - dv(BA.by[a]));
  const recent = repos.filter((r) => BA.by[r] && BA.by[r].adopter && !BA.by[r].ok);
  const ctl = repos.filter((r) => valid(r) && !BA.by[r].adopter).sort((a, b) => dv(BA.by[b]) - dv(BA.by[a]));
  const medRow = (rs) => [median(rs.map((r) => v(BA.by[r])[0])), median(rs.map((r) => v(BA.by[r])[1]))];
  const rows = [
    { label: "Adopters · median", pre: medRow(ad)[0], post: medRow(ad)[1], kind: "agg", n: ad.length },
    { label: "No visible AI · median", pre: medRow(ctl)[0], post: medRow(ctl)[1], kind: "ctlagg", n: ctl.length },
    ...ad.map((r) => ({ label: short(r), r, pre: v(BA.by[r])[0], post: v(BA.by[r])[1], kind: "ad" })),
    ...ctl.map((r) => ({ label: short(r) + " ·", r, pre: v(BA.by[r])[0], post: v(BA.by[r])[1], kind: "ctl" })),
  ].filter((x) => num(x.pre) && num(x.post));
  const el = $("c-ba"), h = rows.length * 18 + 70;
  if (el.style.height !== h + "px") { el.style.height = h + "px"; if (charts["c-ba"]) charts["c-ba"].resize(); }
  const t2 = css("--text-secondary"), hl = new Set(S.hl);
  const colr = (x) => (x.kind === "agg" ? css("--agg") : x.kind === "ctlagg" || x.kind === "ctl" ? t2 : hl.has(x.r) ? hlColor(x.r) : stColor(AS(x.r).stage));
  const pc = (a) => a * 100;
  const vals = rows.flatMap((x) => [pc(x.pre), pc(x.post)]);
  const lo = Math.min(0, ...vals), hiV = Math.max(...vals);
  const c = mount("c-ba");
  if (!c._bClick) { c._bClick = true; c.on("click", (e) => { const r = e.data && e.data.repo; if (r) { S.detail = r; if (!S.hl.includes(r)) toggleHl(r); else render(); } }); }
  setOpt("c-ba", {
    animationDuration: 300, textStyle: { fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif' },
    grid: { left: 150, right: 30, top: 34, bottom: 36 },
    tooltip: { ...ttBox(), formatter: (e) => {
      const x = rows[e.data.row];
      const b = x.r ? BA.by[x.r] : null;
      const f = g ? pctS : fmtPctAbs;
      const lines = [[f(x.pre), `before${b ? ` (${b.kB} mo to ${ym(M[b.oi - 1])})` : ""}`], [f(x.post), `after${b ? ` (${ym(M[b.oi])} → ${ym(M[S.to])})` : ""}`], [pp(x.post - x.pre), "change"]];
      return `<div class="tt"><div class="h">${esc(x.r || x.label)}${x.n ? ` · n = ${x.n}` : ""}</div>` + lines.map(([a, k]) => `<div class="r"><b>${esc(a)}</b><span>${esc(k)}</span></div>`).join("") + "</div>";
    } },
    xAxis: { ...valAxis("value", Math.floor(lo / 5) * 5, Math.ceil(hiV / 5) * 5, (x) => x + "%", g ? "Lines of code, annualised growth" : "Lines changed per year ÷ size"), position: "top", nameLocation: "middle", nameGap: 22 },
    yAxis: { type: "category", inverse: true, data: rows.map((x) => x.label), axisTick: { show: false }, axisLine: { show: false },
      axisLabel: { color: t2, fontSize: 11 } },
    series: [
      { type: "lines", id: "bars", coordinateSystem: "cartesian2d", silent: true, z: 2,
        data: rows.map((x, i) => ({ coords: [[pc(x.pre), i], [pc(x.post), i]], lineStyle: { color: colr(x), width: x.kind.endsWith("agg") ? 3 : 2, opacity: 0.6, type: x.kind === "ctlagg" ? "dashed" : "solid" } })),
        markLine: g ? { silent: true, symbol: "none", lineStyle: { color: css("--axis"), type: "solid" }, label: { show: false }, data: [{ xAxis: 0 }] } : undefined,
        markArea: { silent: true, data: [[{ yAxis: rows[0].label, itemStyle: { color: css("--ghost") } }, { yAxis: rows[1].label }]] } },
      { type: "scatter", id: "bpre", z: 3, symbolSize: 8, data: rows.map((x, i) => ({ value: [pc(x.pre), i], row: i, repo: x.r, itemStyle: { color: css("--surface-1"), borderColor: colr(x), borderWidth: 1.5 } })) },
      { type: "scatter", id: "bpost", z: 4, symbolSize: 9, cursor: "pointer", data: rows.map((x, i) => ({ value: [pc(x.post), i], row: i, repo: x.r, itemStyle: { color: colr(x), borderColor: hl.has(x.r) ? css("--text-primary") : css("--surface-1"), borderWidth: hl.has(x.r) ? 2 : 1 } })) },
    ],
  });
  const dA = median(ad.map((r) => dv(BA.by[r]))), dC = median(ctl.map((r) => dv(BA.by[r])));
  const up = (rs) => rs.filter((r) => dv(BA.by[r]) > 0).length;
  const what = g ? "annualised code growth" : "lines changed per year as a share of size";
  $("t-ba").textContent = `Comparing ${what} after AI onset with the same-length window before it: the median adopter moved ${pp(dA)} (${up(ad)} of ${ad.length} rose); repos with no visible AI, measured around the median onset (${BA.pseudo !== null ? ym(M[BA.pseudo]) : "–"}), moved ${pp(dC)} (${up(ctl)} of ${ctl.length} rose). ` +
    (num(dA) && num(dC) ? (Math.abs(dA - dC) < 0.02 ? "The two groups moved about the same, so this window shows no adopter-specific speed-up." : dA > dC ? "Adopters moved more than the control group." : "The control group moved more than adopters.") : "");
  $("n-ba").textContent = `Hollow dot = the ${MAX_WIN} months before onset (fewer if onset is more recent); filled dot = onset → ${ym(M[S.to])}, both annualised. Rows are sorted by the change. Repos marked "·" have no visible AI markers and are measured around the median adopter onset, so they show what changed across the sample in the same calendar months. "No visible AI" means no disclosed agent use, not no AI use. ` +
    (recent.length ? `Not shown, fewer than ${MIN_AFTER} months since onset: ${recent.map(short).join(", ")}. ` : "") +
    `Follows the Lines and Step-changes controls. Click a filled dot to select the repo.`;
}

// ---------- wiring shared by both tabs ----------
function wireMap() {
  const seg = (id, key) => { $(id).onclick = (e) => { const v = e.target.dataset.v; if (!v) return; S[key] = v; render(); }; };
  seg("a-mapmode", "mapmode"); seg("g-mapmode", "mapmode"); seg("a-mapcol", "amapcol"); seg("g-mapcol", "gmapcol"); seg("g-bametric", "bametric");
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-reset],[data-go],[data-clear]");
    if (!t) return;
    if (t.dataset.reset) { const c = charts[t.dataset.reset]; if (c) c.dispatchAction({ type: "dataZoom", batch: [0, 1, 2, 3].map((i) => ({ dataZoomIndex: i, start: 0, end: 100 })) }); return; }
    if (t.dataset.clear) { S.detail = null; render(); return; }
    if (t.dataset.go) {
      if (t.dataset.repo) S.detail = t.dataset.repo;
      S.view = t.dataset.go; render();
      const box = $(S.view === "growth" ? "detail" : "a-detail");
      requestAnimationFrame(() => box.scrollIntoView({ behavior: "smooth", block: "start" }));
    }
  });
}
