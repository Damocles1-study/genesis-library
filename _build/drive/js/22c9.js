/* ---------- 第九章：配对、边开边跟 ---------- */
function perms(n){ if (n === 0) return [[]]; const out = []; perms(n - 1).forEach(p => { for (let i = 0; i <= p.length; i++) out.push(p.slice(0, i).concat([n - 1], p.slice(i))); }); return out; }
/* 小表用穷举求最优配对（行 ≤ 列）；返回 [[行, 列], …] */
function bestAssign(C, gate){
  const n = C.length, m = C[0].length; let best = null, bc = Infinity;
  const cols = [...Array(m).keys()];
  const choose = (k, start, acc) => { if (acc.length === n) { perms(n).forEach(p => { let c = 0; const pr = []; p.forEach((j, i) => { const v = C[i][acc[j]]; if (v <= gate) { c += v; pr.push([i, acc[j]]); } else c += gate * 1.0001; }); if (c < bc) { bc = c; best = pr; } }); return; } for (let j = start; j < m; j++) choose(k + 1, j + 1, acc.concat([cols[j]])); };
  choose(0, 0, []);
  return best || [];
}
function greedyAssign(C, gate){
  const used = new Set(), usedc = new Set(), cells = [];
  C.forEach((row, i) => row.forEach((v, j) => cells.push([v, i, j])));
  cells.sort((a, b) => a[0] - b[0]);
  const out = [];
  cells.forEach(([v, i, j]) => { if (v <= gate && !used.has(i) && !usedc.has(j)) { used.add(i); usedc.add(j); out.push([i, j]); } });
  return out;
}
dev('#hungFig', fig => {
  const svg = $('svg', fig);
  const T = [[90, 80], [90, 150], [90, 220]], D = [[230, 95], [215, 150], [300, 200], [260, 255]];
  let gate = 4, drag = -1;
  const sc = 1 / 50;                         // 一像素 = 2 厘米
  function draw(){
    const C = T.map(t => D.map(d => Math.hypot(t[0] - d[0], t[1] - d[1]) * sc));
    const best = bestAssign(C, gate), gr = greedyAssign(C, gate);
    const cost = pr => pr.reduce((s, [i, j]) => s + C[i][j], 0), un = pr => T.length - pr.length;
    let h = '';
    gr.forEach(([i, j]) => { h += '<line x1="' + T[i][0] + '" y1="' + T[i][1] + '" x2="' + D[j][0] + '" y2="' + D[j][1] + '" stroke="var(--ink-3)" stroke-width="5" opacity=".35"/>'; });
    best.forEach(([i, j]) => { h += '<line x1="' + T[i][0] + '" y1="' + T[i][1] + '" x2="' + D[j][0] + '" y2="' + D[j][1] + '" stroke="var(--main)" stroke-width="2" stroke-dasharray="5 3"/>'; });
    T.forEach((t, i) => { h += '<circle cx="' + t[0] + '" cy="' + t[1] + '" r="8" fill="var(--main)"/>' + txt(t[0] - 18, t[1] + 4, '轨' + (i + 1), {s: 11, a: 'end'}); });
    D.forEach((d, j) => { h += '<rect x="' + (d[0] - 7) + '" y="' + (d[1] - 7) + '" width="14" height="14" fill="var(--ter)" style="cursor:grab"/>' + txt(d[0], d[1] - 12, '检' + (j + 1), {s: 11}); });
    // 代价表
    const tx = 360, ty = 60, cw = 46, ch = 30;
    h += txt(tx + 2 * cw, ty - 24, '距离（米）', {s: 11, c: 'var(--ink-3)'});
    D.forEach((d, j) => { h += txt(tx + (j + .5) * cw + 20, ty - 6, '检' + (j + 1), {s: 11}); });
    C.forEach((row, i) => { h += txt(tx + 8, ty + (i + .5) * ch + 4, '轨' + (i + 1), {s: 11, a: 'start'}); row.forEach((v, j) => { const inB = best.some(p => p[0] === i && p[1] === j), inG = gr.some(p => p[0] === i && p[1] === j); h += '<rect x="' + (tx + j * cw + 20) + '" y="' + (ty + i * ch) + '" width="' + (cw - 2) + '" height="' + (ch - 2) + '" fill="' + (inB ? 'var(--main)' : 'var(--card)') + '" fill-opacity="' + (inB ? .22 : 1) + '" stroke="' + (inG ? 'var(--ink-2)' : 'var(--rule)') + '" stroke-width="' + (inG ? 2 : 1) + '"/>' + txt(tx + (j + .5) * cw + 19, ty + (i + .5) * ch + 4, v > gate ? '—' : v.toFixed(1), {s: 11.5, mono: 1, halo: false, c: v > gate ? 'var(--ink-3)' : 'var(--ink)'}); }); });
    h += txt(tx + 100, ty + 3 * ch + 24, '橙底：最优　粗框：贪心', {s: 11, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    const same = best.length === gr.length && best.every(p => gr.some(q => q[0] === p[0] && q[1] === p[1]));
    $('.say', fig).textContent = '最优：' + best.length + ' 对，总距离 ' + cost(best).toFixed(1) + ' 米' + (un(best) ? '，' + un(best) + ' 条轨迹没配上' : '') + '；贪心：' + gr.length + ' 对，总距离 ' + cost(gr).toFixed(1) + ' 米。' + (same ? '两种配法一样。试着把检 1 拖到轨 1 和轨 2 中间。' : '两种配法不一样：贪心先吃了眼前最近的一口。');
  }
  onDrag(svg, p => { drag = D.findIndex(d => Math.hypot(d[0] - p[0], d[1] - p[1]) < 14); if (drag < 0) return false; }, p => { D[drag] = [clamp(p[0], 140, 340), clamp(p[1], 30, 285)]; draw(); }, () => { drag = -1; });
  slider('hgG', v => (+v).toFixed(1) + ' 米', v => { gate = +v; draw(); });
});

dev('#motFig', fig => {
  const svg = $('svg', fig), m = mapper({x0: -10, y0: -10, x1: 130, y1: 130, W: 420, H: 420});
  const ox = 70;
  let miss = .1, death = 5, usePred = true, cars, tracks, nextId, frame, sw, lastMatch, rr, acc;
  const COLS = ['#c0392b', '#2471a3', '#1e8449', '#b9770e', '#7d3c98', '#117a65', '#a04000', '#5d6d7e', '#cb4335', '#2e86c1', '#28b463', '#d68910'];
  function reset(){ cars = spawnCars(TOWN, 10, 5); cars.forEach((c, i) => c.id = i); tracks = []; nextId = 0; frame = 0; sw = 0; lastMatch = {}; rr = rng(77); acc = 0; }
  reset();
  btnRow($('.btns', fig), ['卡尔曼预测', '不预测（用上一帧位置）', '重来'], 0, i => { if (i === 2) reset(); else { usePred = i === 0; reset(); } });
  function stepTrack(){
    const dt = .1;
    cars.forEach(c => stepCar(c, dt));
    const dets = [];
    cars.forEach(c => { if (rr() > miss) dets.push([c.x + gaussR(rr) * .3, c.y + gaussR(rr) * .3]); });
    if (rr() < .15) dets.push([rr() * 120, rr() * 120]);
    tracks.forEach(t => { if (usePred) { t.fx.predict(); t.fy.predict(); } });
    const pos = t => [t.fx.x[0], t.fy.x[0]];
    const C = tracks.map(t => dets.map(d => Math.hypot(pos(t)[0] - d[0], pos(t)[1] - d[1])));
    const pairs = tracks.length && dets.length ? greedyAssign(C, 3) : [];
    const ht = new Set(), hd = new Set();
    pairs.forEach(([i, j]) => { const t = tracks[i]; if (usePred) { t.fx.update(dets[j][0], .09); t.fy.update(dets[j][1], .09); } else { t.fx.x[0] = dets[j][0]; t.fy.x[0] = dets[j][1]; } t.hits++; t.miss = 0; if (t.hits >= 2) t.ok = true; t.trail.push(pos(t)); if (t.trail.length > 30) t.trail.shift(); ht.add(i); hd.add(j); });
    tracks.forEach((t, i) => { if (!ht.has(i)) t.miss++; });
    tracks = tracks.filter(t => t.miss < (t.ok ? death : 2));
    dets.forEach((d, j) => { if (!hd.has(j)) { const fx_ = kf1(2, dt), fy_ = kf1(2, dt); fx_.x = [d[0], 0]; fy_.x = [d[1], 0]; fx_.P = [[.3, 0], [0, 30]]; fy_.P = [[.3, 0], [0, 30]]; tracks.push({id: nextId++, fx: fx_, fy: fy_, hits: 1, miss: 0, ok: false, trail: [d]}); } });
    // 记 ID 跳变：每辆真车配 2 米内最近的正式轨迹
    const vis = tracks.filter(t => t.ok && t.miss === 0);
    cars.forEach(c => { let b = null, bd = 2; vis.forEach(t => { const dd = Math.hypot(t.fx.x[0] - c.x, t.fy.x[0] - c.y); if (dd < bd) { bd = dd; b = t; } }); if (b) { if (lastMatch[c.id] !== undefined && lastMatch[c.id] !== b.id) sw++; lastMatch[c.id] = b.id; } });
    frame++;
    return dets;
  }
  let lastDets = [];
  function draw(){
    let h = '<g transform="translate(' + ox + ',0)">' + townSVG(m, TOWN, {lanes: false});
    lastDets.forEach(d => { h += '<circle cx="' + m.X(d[0]).toFixed(1) + '" cy="' + m.Y(d[1]).toFixed(1) + '" r="2.5" fill="var(--ink-3)"/>'; });
    tracks.filter(t => t.ok).forEach(t => { const col = COLS[t.id % COLS.length]; h += '<polyline points="' + t.trail.map(p => P(m, p)).join(' ') + '" fill="none" stroke="' + col + '" stroke-width="2" opacity="' + (t.miss ? .4 : .9) + '"/>'; const p = [t.fx.x[0], t.fy.x[0]]; h += '<circle cx="' + m.X(p[0]).toFixed(1) + '" cy="' + m.Y(p[1]).toFixed(1) + '" r="4" fill="' + col + '"/>' + txt(m.X(p[0]) + 7, m.Y(p[1]) - 5, t.id, {s: 10.5, a: 'start', c: col, mono: 1}); });
    h += '</g>';
    svg.innerHTML = h;
    $('.say', fig).textContent = '第 ' + frame + ' 帧（' + (frame / 10).toFixed(1) + ' 秒）：10 辆车，已经发了 ' + nextId + ' 个编号（含试用的），ID 跳变 ' + sw + ' 次。' + (usePred ? '' : '不预测时，车 0.1 秒走近 1 米，配对常常配错。');
  }
  whenVisible(svg, dt => { acc += dt; while (acc > .1) { acc -= .1; lastDets = stepTrack(); } draw(); });
  slider('mtM', v => Math.round(v * 100) + '%', v => { miss = +v; });
  slider('mtD', v => v + ' 帧', v => { death = +v; });
  draw();
});
