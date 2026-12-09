/* ---------- 第十六章：混合 A*、Frenet 采样 ---------- */
function Heap(){ const a = []; return {push(x){ a.push(x); let i = a.length - 1; while (i > 0) { const p = (i - 1) >> 1; if (a[p][0] <= a[i][0]) break; [a[p], a[i]] = [a[i], a[p]]; i = p; } }, pop(){ const t = a[0], e = a.pop(); if (a.length) { a[0] = e; let i = 0; for (;;) { const l = 2 * i + 1, r = l + 1; let m = i; if (l < a.length && a[l][0] < a[m][0]) m = l; if (r < a.length && a[r][0] < a[m][0]) m = r; if (m === i) break; [a[m], a[i]] = [a[i], a[m]]; i = m; } } return t; }, get size(){ return a.length; }}; }
function lotRects(empty){
  const R = [[0, 0, 40, .5], [0, 23.5, 40, 24], [0, 0, .5, 24], [39.5, 0, 40, 24], [14, 10.5, 26, 13.5]];
  for (let k = 0; k < 13; k++) { const x = 2 + k * 2.8; if (!(empty[0] === 0 && empty[1] === k)) R.push([x + .4, .5, x + 2.4, 5.1]); if (!(empty[0] === 1 && empty[1] === k)) R.push([x + .4, 18.9, x + 2.4, 23.5]); }
  return R;
}
function circFree(R, cx, cy, r){ for (const [a, b, c, d] of R) { const dx = Math.max(a - cx, 0, cx - c), dy = Math.max(b - cy, 0, cy - d); if (dx * dx + dy * dy < r * r) return false; } return cx > 0 && cy > 0 && cx < 40 && cy < 24; }
function carFreeJS(R, x, y, th){ const c = Math.cos(th), s = Math.sin(th); return [-.2, 1.35, 2.9].every(f => circFree(R, x + f * c, y + f * s, 1.05)); }
function hybridJS(R, st, gl, opt){
  const step = 1.5, steers = [-MAXST, -MAXST / 2, 0, MAXST / 2, MAXST], key = (x, y, t) => Math.floor(x) + ',' + Math.floor(y) + ',' + ((Math.round(deg(wrapA(t)) / 10) % 36 + 36) % 36);
  const h = (x, y) => Math.hypot(x - gl[0], y - gl[1]);
  const H = Heap(), best = new Map(), seen = [];
  const s0 = {x: st[0], y: st[1], t: st[2], d: 1, g: 0, p: null};
  H.push([h(st[0], st[1]), s0]); best.set(key(st[0], st[1], st[2]), 0);
  let n = 0;
  while (H.size && n < (opt.max || 30000)) {
    const u = H.pop()[1]; n++;
    if (n % 3 === 0) seen.push([u.x, u.y]);
    if (Math.hypot(u.x - gl[0], u.y - gl[1]) < .7 && Math.abs(wrapA(u.t - gl[2])) < rad(10)) { const path = []; let q = u; while (q) { path.unshift(q); q = q.p; } return {path, n, seen}; }
    for (const d of opt.rev ? [1, -1] : [1]) for (const dl of steers) {
      let X = u.x, Y = u.y, T = u.t, ok = true;
      for (let k = 0; k < 3; k++) { X += d * step / 3 * Math.cos(T); Y += d * step / 3 * Math.sin(T); T = wrapA(T + d * step / 3 * Math.tan(dl) / WB); if (!carFreeJS(R, X, Y, T)) { ok = false; break; } }
      if (!ok) continue;
      const g = u.g + step * (d > 0 ? 1 : 2) + (d !== u.d ? 5 : 0) + .3 * Math.abs(dl), k = key(X, Y, T);
      if (g < (best.has(k) ? best.get(k) : Infinity)) { best.set(k, g); H.push([g + (opt.w || 1) * h(X, Y), {x: X, y: Y, t: T, d, g, p: u}]); }
    }
  }
  return {path: null, n, seen};
}
dev('#hybFig', fig => {
  const svg = $('svg', fig), sc = 13, X = x => 20 + x * sc, Y = y => 10 + (24 - y) * sc;
  const slots = [[0, 10], [0, 3], [1, 6]];
  let si = 0, rev = true, w = 1;
  btnRow($('.btns', fig), ['右下的空位', '左下的空位', '上排的空位'], 0, i => { si = i; run(); });
  btnRow($$('.btns', fig)[1], ['能倒车', '只能往前'], 0, i => { rev = i === 0; run(); });
  btnRow($$('.btns', fig)[2], ['启发函数 × 1', '× 2（更贪心）'], 0, i => { w = i ? 2 : 1; run(); });
  function run(){
    const [row, k] = slots[si], R = lotRects(slots[si]);
    const cx = 2 + k * 2.8 + 1.4, gl = row === 0 ? [cx, 2.6, Math.PI / 2] : [cx, 21.4, -Math.PI / 2];
    const t0 = performance.now(), r = hybridJS(R, [4, 9, 0], gl, {rev, w}), ms = performance.now() - t0;
    let h = '';
    R.forEach(([a, b, c, d]) => { h += '<rect x="' + X(a) + '" y="' + Y(d) + '" width="' + (c - a) * sc + '" height="' + (d - b) * sc + '" fill="var(--paper-2)" stroke="var(--ink-3)" stroke-width=".8"/>'; });
    r.seen.forEach(p => { h += '<circle cx="' + X(p[0]).toFixed(1) + '" cy="' + Y(p[1]).toFixed(1) + '" r="1.1" fill="var(--ter)" opacity=".35"/>'; });
    if (r.path) {
      r.path.forEach((q, i) => { if (i % 2 === 0 || i === r.path.length - 1) { const c = Math.cos(q.t), s = Math.sin(q.t), pts = [[-.9, -.95], [3.6, -.95], [3.6, .95], [-.9, .95]].map(([a, b]) => [q.x + a * c - b * s, q.y + a * s + b * c]); h += '<polygon points="' + pts.map(p => X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1)).join(' ') + '" fill="none" stroke="' + (q.d > 0 ? 'var(--main)' : 'var(--red)') + '" stroke-width=".9" opacity=".7"/>'; } });
      h += '<polyline points="' + r.path.map(q => X(q.x).toFixed(1) + ',' + Y(q.y).toFixed(1)).join(' ') + '" fill="none" stroke="var(--ink)" stroke-width="1.6"/>';
    }
    h += '<circle cx="' + X(gl[0]) + '" cy="' + Y(gl[1]) + '" r="5" fill="none" stroke="var(--ink)" stroke-width="2"/>';
    svg.innerHTML = h;
    if (!r.path) { $('.say', fig).textContent = '展开了 ' + r.n + ' 个节点也没找到（' + ms.toFixed(0) + ' 毫秒）。' + (rev ? '' : '只能往前开，车头朝外地停进这个车位做不到：先往前开过去再倒，需要倒车。'); return; }
    const nr = r.path.filter(q => q.d < 0).length - 0, sw = r.path.slice(2).filter((q, i) => q.d !== r.path[i + 1].d).length;
    $('.say', fig).textContent = '展开 ' + r.n + ' 个节点（' + ms.toFixed(0) + ' 毫秒）：' + (r.path.length - 1) + ' 段弧，其中倒车 ' + nr + ' 段（红框），换挡 ' + sw + ' 次。蓝点是搜索时看过的地方。' + (w > 1 ? '启发函数放大以后，看的地方少了，路线却可能变长、不再保证最短。' : '');
  }
  run();
});

dev('#latFig', fig => {
  const svg = $('svg', fig);
  let obsS = 40, busy = false;
  function quinticJS(x0, v0, a0, x1, v1, a1, T){ const A = [[T ** 3, T ** 4, T ** 5], [3 * T * T, 4 * T ** 3, 5 * T ** 4], [6 * T, 12 * T * T, 20 * T ** 3]], b = [x1 - (x0 + v0 * T + a0 * T * T / 2), v1 - (v0 + a0 * T), a1 - a0]; const c = solve3(A, b); return [x0, v0, a0 / 2, c[0], c[1], c[2]]; }
  function solve3(A, b){ const M = A.map((r, i) => r.concat([b[i]])); for (let i = 0; i < 3; i++) { let p = i; for (let k = i + 1; k < 3; k++) if (Math.abs(M[k][i]) > Math.abs(M[p][i])) p = k; [M[i], M[p]] = [M[p], M[i]]; for (let k = 0; k < 3; k++) if (k !== i) { const f = M[k][i] / M[i][i]; for (let j = i; j < 4; j++) M[k][j] -= f * M[i][j]; } } return M.map((r, i) => r[3] / r[i]); }
  const pe = (c, t, d) => { let s = 0; for (let i = d; i < c.length; i++) { let f = 1; for (let k = 0; k < d; k++) f *= i - k; s += f * c[i] * t ** (i - d); } return s; };
  function quarticJS(x0, v0, a0, v1, T){ const A = [[3 * T * T, 4 * T ** 3], [6 * T, 12 * T * T]], b = [v1 - (v0 + a0 * T), -a0]; const det = A[0][0] * A[1][1] - A[0][1] * A[1][0]; return [x0, v0, a0 / 2, (b[0] * A[1][1] - A[0][1] * b[1]) / det, (A[0][0] * b[1] - b[0] * A[1][0]) / det, 0]; }
  btnRow($('.btns', fig), ['左车道没车', '左车道有车从后面超上来'], 0, i => { busy = i === 1; draw(); });
  function draw(){
    const obs = [[obsS, 0, 0]].concat(busy ? [[-15, 3.5, 16]] : []), out = [];
    for (const dT of [0, 1.75, 3.5]) for (const T of [2, 3, 4, 5]) for (const vT of [0, 4, 8, 12]) {
      const lat = quinticJS(0, 0, 0, dT, 0, 0, T), lon = quarticJS(0, 12, 0, vT, T), pts = [];
      let why = null, J = 0;
      for (let t = 0; t <= 5.001; t += .1) {
        const s = t <= T ? pe(lon, t, 0) : pe(lon, T, 0) + vT * (t - T), d = t <= T ? pe(lat, t, 0) : dT;
        if (t <= T) { const v = pe(lon, t, 1), a = pe(lon, t, 2); J += (pe(lat, t, 3) ** 2 + pe(lon, t, 3) ** 2) * .1; if (v < -.1 && !why) why = '倒车'; if (Math.abs(a) > 4 && !why) why = '加速度太大'; }
        pts.push([s, d]);
        if (!why) for (const [so, dd, vo] of obs) if (Math.abs(s - (so + vo * t)) < 5.5 && Math.abs(d - dd) < 2.3) why = '会撞';
      }
      if (!why && dT === 1.75) why = '停在两条车道中间';
      out.push({pts, why, cost: .1 * J + 2 / T + dT * dT / 3.5 + 1.5 * (12 - vT) ** 2 / 12, dT, T, vT});
    }
    const ok = out.filter(c => !c.why), best = ok.sort((a, b) => a.cost - b.cost)[0];
    const sx = s => 20 + (s + 20) / 100 * 520, sy = d => 150 - d * 22;
    let h = '<rect x="20" y="' + sy(5.25) + '" width="520" height="' + (sy(-1.75) - sy(5.25)) + '" fill="var(--road)" opacity=".2"/><line x1="20" x2="540" y1="' + sy(1.75) + '" y2="' + sy(1.75) + '" stroke="var(--lane)" stroke-dasharray="8 6"/>';
    out.forEach(c => { if (c !== best) h += '<polyline points="' + c.pts.map(p => sx(p[0]).toFixed(1) + ',' + sy(p[1]).toFixed(1)).join(' ') + '" fill="none" stroke="' + (c.why ? 'var(--red)' : 'var(--ter)') + '" stroke-width="1" opacity="' + (c.why ? .25 : .7) + '"/>'; });
    if (best) h += '<polyline points="' + best.pts.map(p => sx(p[0]).toFixed(1) + ',' + sy(p[1]).toFixed(1)).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="3"/>';
    obs.forEach(([s, d, v]) => { h += '<rect x="' + (sx(s) - 11) + '" y="' + (sy(d) - 4.5) + '" width="22" height="9" fill="' + (v ? 'var(--ink-2)' : 'var(--ink)') + '"/>' + (v ? txt(sx(s), sy(d) - 8, '16 米/秒 →', {s: 10}) : ''); });
    h += '<rect x="' + (sx(0) - 11) + '" y="' + (sy(0) - 4.5) + '" width="22" height="9" fill="var(--main)"/>';
    svg.innerHTML = h;
    const cnt = {}; out.forEach(c => { const k = c.why || '可行'; cnt[k] = (cnt[k] || 0) + 1; });
    $('.say', fig).textContent = '48 条候选：' + Object.entries(cnt).map(([k, v]) => k + ' ' + v).join('，') + '。' + (best ? '选中（粗线）：终点横向 ' + best.dT + ' 米、' + best.T + ' 秒、终点速度 ' + best.vT + ' 米/秒。' : '没有可行的。');
  }
  slider('ltS', v => v + ' 米', v => { obsS = +v; draw(); });
});
