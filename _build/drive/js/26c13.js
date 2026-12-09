/* ---------- 第十三章：三种预测、给几种可能才公平 ---------- */
/* 从车道 ln 的 s 处往前走 dist 米，所有走法：返回每种走法的点列 */
function lanePathsJS(ln, s, dist){
  const out = [];
  const go = (l, s0, left, acc) => {
    const pts = acc.slice();
    const end = Math.min(l.length, s0 + left);
    for (let q = s0; q <= end; q += .5) pts.push(lanePose(l, q).slice(0, 2));
    if (l.length - s0 >= left || !l.nexts.length) { out.push(pts); return; }
    l.nexts.forEach(n => go(n, 0, left - (l.length - s0), pts));
  };
  go(ln, s, dist, []);
  return out;
}
function alongPts(pts, dists){
  const seg = [0]; for (let i = 1; i < pts.length; i++) seg.push(seg[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  return dists.map(d => { let k = 0; while (k < seg.length - 2 && seg[k + 1] < d) k++; const t = Math.min(1, (d - seg[k]) / Math.max(seg[k + 1] - seg[k], 1e-9)); return [pts[k][0] + t * (pts[k + 1][0] - pts[k][0]), pts[k][1] + t * (pts[k + 1][1] - pts[k][1])]; });
}
dev('#predFig', fig => {
  const svg = $('svg', fig);
  let noise = .15, idx = 0;
  // 预先造几个“快到路口”的样本：一辆车开着，在离路口还有 10—25 米时切下来
  const samples = [];
  [3, 7, 11, 19, 23, 29].forEach(seed => {
    const c = spawnCars(TOWN, 1, seed)[0]; c.v = 7 + (seed % 3);
    const log = [];
    for (let k = 0; k < 600 && samples.length < 12; k++) {
      stepCar(c, .1); log.push([c.x, c.y, c.lane, c.s]);
      if (k > 12 && c.lane.kind === 'road') { const left = c.lane.length - c.s; if (left > 12 && left < 13.2 && log.length > 10) { samples.push({hist: log.slice(-11), v: c.v, seed, k}); } }
    }
  });
  // 每个样本的未来：从切下的那一刻接着开 3 秒（用同样的车和随机数）
  samples.forEach(sm => { const c = spawnCars(TOWN, 1, sm.seed)[0]; c.v = 7 + (sm.seed % 3); const fut = []; for (let k = 0; k <= sm.k + 30; k++) { stepCar(c, .1); if (k > sm.k) fut.push([c.x, c.y]); } sm.fut = fut; });
  btnRow($('.btns', fig), ['换一个样本'], -1, () => { idx = (idx + 1) % samples.length; draw(); });
  function draw(){
    const sm = samples[idx], r = rng(idx * 13 + 1);
    const H = sm.hist.map(p => [p[0] + gaussR(r) * noise, p[1] + gaussR(r) * noise]);
    // 估状态：最小二乘直线 + 角速度
    const n = H.length, ts = H.map((_, i) => (i - (n - 1)) * .1);
    const fit = k => { const mt = ts.reduce((a, b) => a + b, 0) / n, mv = H.reduce((a, p) => a + p[k], 0) / n; let num = 0, den = 0; ts.forEach((t, i) => { num += (t - mt) * (H[i][k] - mv); den += (t - mt) ** 2; }); const b = num / den; return [mv - b * mt, b]; };
    const fx_ = fit(0), fy_ = fit(1), p0 = [fx_[0], fy_[0]], v = Math.hypot(fx_[1], fy_[1]), yaw = Math.atan2(fy_[1], fx_[1]);
    const a1 = Math.atan2(H[4][1] - H[0][1], H[4][0] - H[0][0]), a2 = Math.atan2(H[n - 1][1] - H[n - 5][1], H[n - 1][0] - H[n - 5][0]), w = wrapA(a2 - a1) / .5;
    const cv = [], ct = []; let x = p0[0], y = p0[1], th = yaw;
    for (let k = 1; k <= 30; k++) { cv.push([p0[0] + v * k * .1 * Math.cos(yaw), p0[1] + v * k * .1 * Math.sin(yaw)]); th += w * .1; x += v * Math.cos(th) * .1; y += v * Math.sin(th) * .1; ct.push([x, y]); }
    const last = sm.hist[sm.hist.length - 1];
    const modes = lanePathsJS(last[2], last[3], v * 3 + 1).map(pts => alongPts(pts, [...Array(30)].map((_, k) => (k + 1) * .1 * v)));
    const all = H.concat(sm.fut, cv, ct, ...modes), xs = all.map(p => p[0]), ys = all.map(p => p[1]);
    const cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = (Math.min(...ys) + Math.max(...ys)) / 2, span = Math.max(Math.max(...xs) - Math.min(...xs), (Math.max(...ys) - Math.min(...ys)) * 560 / 340) / 2 + 8;
    const m = mapper({x0: cx - span, x1: cx + span, y0: cy - span * 340 / 560, y1: cy + span * 340 / 560, W: 560, H: 340});
    let h = townSVG(m, TOWN, {lanes: true});
    const line = (pts, col, wd, dash) => '<polyline points="' + pts.map(p => P(m, p)).join(' ') + '" fill="none" stroke="' + col + '" stroke-width="' + wd + '"' + (dash ? ' stroke-dasharray="' + dash + '"' : '') + '/>';
    modes.forEach(md => { h += line(md, 'var(--main)', 3, ''); });
    h += line(cv, 'var(--ter)', 2.4) + line(ct, '#7d3c98', 2.4) + line([p0].concat(sm.fut), 'var(--ink)', 2, '5 4');
    H.forEach(p => { h += '<circle cx="' + m.X(p[0]).toFixed(1) + '" cy="' + m.Y(p[1]).toFixed(1) + '" r="2.4" fill="var(--ink-3)"/>'; });
    const T = sm.fut[29], fde = q => Math.hypot(q[29][0] - T[0], q[29][1] - T[1]);
    h += '<circle cx="' + m.X(T[0]) + '" cy="' + m.Y(T[1]) + '" r="5" fill="var(--ink)"/>';
    svg.innerHTML = h;
    const mf = Math.min(...modes.map(fde));
    $('.say', fig).textContent = '样本 ' + (idx + 1) + ' / ' + samples.length + '：第 3 秒的终点误差，匀速直线 ' + fde(cv).toFixed(1) + ' 米、匀速转弯 ' + fde(ct).toFixed(1) + ' 米（估出的角速度 ' + deg(w).toFixed(0) + '°/秒）、沿车道 ' + modes.length + ' 种里最好的 ' + mf.toFixed(1) + ' 米。';
  }
  slider('prN', v => (+v).toFixed(2) + ' 米', v => { noise = +v; draw(); });
});

dev('#minFig', fig => {
  const svg = $('svg', fig);
  const T = [280, 70], S = [280, 230];
  const Pp = [[280, 140], [180, 120], [380, 120]];
  let drag = -1;
  const sc = 1 / 10;                                 // 一像素 = 0.1 米
  function draw(){
    const d = Pp.map(p => Math.hypot(p[0] - T[0], p[1] - T[1]) * sc), fde = d[0], mfde = Math.min(...d), miss = mfde > 2;
    const spread = (Math.hypot(Pp[0][0] - Pp[1][0], Pp[0][1] - Pp[1][1]) + Math.hypot(Pp[0][0] - Pp[2][0], Pp[0][1] - Pp[2][1]) + Math.hypot(Pp[1][0] - Pp[2][0], Pp[1][1] - Pp[2][1])) / 3 * sc;
    let h = '<rect x="250" y="40" width="60" height="210" fill="var(--road)" opacity=".25"/><rect x="40" y="60" width="480" height="60" fill="var(--road)" opacity=".25"/>';
    h += '<circle cx="' + T[0] + '" cy="' + T[1] + '" r="' + 20 + '" fill="none" stroke="var(--ink-3)" stroke-dasharray="3 3"/>' + txt(T[0] + 26, T[1] - 14, '2 米', {s: 10.5, a: 'start', c: 'var(--ink-3)'});
    Pp.forEach((p, i) => { h += '<line x1="' + S[0] + '" y1="' + S[1] + '" x2="' + p[0] + '" y2="' + p[1] + '" stroke="var(--main)" stroke-width="' + (i ? 1.4 : 2.4) + '" opacity=".7"/><circle cx="' + p[0] + '" cy="' + p[1] + '" r="' + (i ? 7 : 9) + '" fill="var(--main)" style="cursor:grab"/>' + txt(p[0], p[1] + 4, i + 1, {s: 10, c: 'var(--paper)', halo: false, w: 1}); });
    h += '<circle cx="' + T[0] + '" cy="' + T[1] + '" r="6" fill="var(--ink)"/><rect x="' + (S[0] - 6) + '" y="' + (S[1] - 10) + '" width="12" height="20" fill="var(--ter)"/>';
    svg.innerHTML = h;
    $('.say', fig).textContent = 'FDE（只看 1 号）' + fde.toFixed(1) + ' 米；minFDE@3 ' + mfde.toFixed(1) + ' 米；' + (miss ? '错失（最好的也差 2 米以上）' : '没有错失') + '。三个预测彼此平均相距 ' + spread.toFixed(1) + ' 米' + (spread > 15 ? '：撒得这么开，minFDE 很容易好看，规划却得处处设防。' : '。');
  }
  onDrag(svg, p => { drag = Pp.findIndex(q => Math.hypot(q[0] - p[0], q[1] - p[1]) < 14); if (drag < 0) return false; }, p => { Pp[drag] = [clamp(p[0], 20, 540), clamp(p[1], 20, 250)]; draw(); }, () => { drag = -1; });
  draw();
});
