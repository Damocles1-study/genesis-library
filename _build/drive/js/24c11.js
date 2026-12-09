/* ---------- 第十一章：ICP 一步一步、位姿图 ---------- */
function tf2(p, x, y, th){ const c = Math.cos(th), s = Math.sin(th); return [c * p[0] - s * p[1] + x, s * p[0] + c * p[1] + y]; }
dev('#icpFig', fig => {
  const svg = $('svg', fig), m = mapper({x0: -6, y0: -6, x1: 22, y1: 10.5, W: 560, H: 330});
  // 场景：一个 L 形墙角、一段墙和两根柱子（上一圈的点，车身系）
  const r0 = rng(3), A = [];
  for (let x = 0; x <= 16; x += .4) A.push([x, 6 + gaussR(r0) * .03]);
  for (let y = -4; y <= 6; y += .4) A.push([16 + gaussR(r0) * .03, y]);
  for (let x = 2; x <= 9; x += .4) A.push([x, -4 + gaussR(r0) * .03]);
  [[6, 2], [11, 1]].forEach(c => { for (let a = 0; a < 6.28; a += .5) A.push([c[0] + .4 * Math.cos(a), c[1] + .4 * Math.sin(a)]); });
  const TRUE = [1.6, .3, rad(8)];                  // 这一圈相对上一圈：往前 1.6 米、左 0.3 米、转 8°
  const B = A.filter((_, i) => i % 2 === 0).map(p => { const c = Math.cos(-TRUE[2]), s = Math.sin(-TRUE[2]); const q = [p[0] - TRUE[0], p[1] - TRUE[1]]; return [c * q[0] - s * q[1] + gaussR(r0) * .03, s * q[0] + c * q[1] + gaussR(r0) * .03]; });
  let ea = 15, et = 1.5, est, it, pairs;
  function reset(){ est = [TRUE[0] + et * .8, TRUE[1] - et * .6, TRUE[2] + rad(ea)]; it = 0; pairs = []; draw(); }
  function step(){
    const Bt = B.map(p => tf2(p, ...est));
    pairs = [];
    Bt.forEach((p, i) => { let bj = -1, bd = 3; A.forEach((a, j) => { const d = Math.hypot(a[0] - p[0], a[1] - p[1]); if (d < bd) { bd = d; bj = j; } }); if (bj >= 0) pairs.push([i, bj]); });
    if (pairs.length < 5) return;
    let px = 0, py = 0, qx = 0, qy = 0;
    pairs.forEach(([i, j]) => { px += Bt[i][0]; py += Bt[i][1]; qx += A[j][0]; qy += A[j][1]; });
    const n = pairs.length; px /= n; py /= n; qx /= n; qy /= n;
    let sxx = 0, sxy = 0, syx = 0, syy = 0;
    pairs.forEach(([i, j]) => { const a = Bt[i][0] - px, b = Bt[i][1] - py, c = A[j][0] - qx, d = A[j][1] - qy; sxx += a * c; sxy += a * d; syx += b * c; syy += b * d; });
    const da = Math.atan2(sxy - syx, sxx + syy), c = Math.cos(da), s = Math.sin(da);
    const tx = qx - (c * px - s * py), ty = qy - (s * px + c * py);
    const nx = c * est[0] - s * est[1] + tx, ny = s * est[0] + c * est[1] + ty;
    est = [nx, ny, wrapA(est[2] + da)];
    it++;
  }
  function draw(){
    const Bt = B.map(p => tf2(p, ...est));
    let h = '';
    pairs.forEach(([i, j]) => { const p = tf2(B[i], ...est); h += '<line x1="' + m.X(p[0]).toFixed(1) + '" y1="' + m.Y(p[1]).toFixed(1) + '" x2="' + m.X(A[j][0]).toFixed(1) + '" y2="' + m.Y(A[j][1]).toFixed(1) + '" stroke="var(--ink-3)" stroke-width=".6" opacity=".7"/>'; });
    A.forEach(p => { h += '<circle cx="' + m.X(p[0]).toFixed(1) + '" cy="' + m.Y(p[1]).toFixed(1) + '" r="2.2" fill="var(--ink-3)"/>'; });
    Bt.forEach(p => { h += '<circle cx="' + m.X(p[0]).toFixed(1) + '" cy="' + m.Y(p[1]).toFixed(1) + '" r="2.4" fill="var(--main)"/>'; });
    const car = tf2([0, 0], ...est);
    h += '<rect x="' + (m.X(0) - 8) + '" y="' + (m.Y(0) - 5) + '" width="16" height="10" fill="var(--ink-3)"/><circle cx="' + m.X(car[0]) + '" cy="' + m.Y(car[1]) + '" r="5" fill="var(--main)"/>';
    svg.innerHTML = h;
    const e = Math.hypot(est[0] - TRUE[0], est[1] - TRUE[1]), ea_ = Math.abs(deg(wrapA(est[2] - TRUE[2])));
    $('.say', fig).textContent = '第 ' + it + ' 轮：估计 (' + est[0].toFixed(2) + ', ' + est[1].toFixed(2) + ', ' + deg(est[2]).toFixed(1) + '°)，真值 (1.60, 0.30, 8.0°)，位置差 ' + e.toFixed(2) + ' 米、角度差 ' + ea_.toFixed(1) + '°。' + (it >= 10 && (e > .3 || ea_ > 2) ? '已经不怎么动了，可还差得远：初值太差，陷进了错误的对齐。' : it >= 5 && e < .1 ? '对齐了。' : '');
  }
  btnRow($('.btns', fig), ['走一步', '走十步', '重来'], -1, i => { if (i === 2) reset(); else { for (let k = 0; k < (i ? 10 : 1); k++) step(); draw(); } });
  slider('icA', v => v + '°', v => { ea = +v; reset(); });
  slider('icT', v => (+v).toFixed(1) + ' 米', v => { et = +v; reset(); });
});

dev('#pgFig', fig => {
  const svg = $('svg', fig);
  // 一圈 40 个位姿：正方形绕一圈
  const N = 40, truth = [];
  for (let k = 0; k < N; k++) { const side = Math.floor(k / 10), t = (k % 10) / 10; const pts = [[0, 0], [40, 0], [40, 40], [0, 40], [0, 0]]; const a = pts[side], b = pts[side + 1]; truth.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, side * Math.PI / 2]); }
  truth.push([0, 0, 2 * Math.PI]);
  const rel = (a, b) => { const c = Math.cos(a[2]), s = Math.sin(a[2]), dx = b[0] - a[0], dy = b[1] - a[1]; return [c * dx + s * dy, -s * dx + c * dy, wrapA(b[2] - a[2])]; };
  const comp = (a, d) => [a[0] + Math.cos(a[2]) * d[0] - Math.sin(a[2]) * d[1], a[1] + Math.sin(a[2]) * d[0] + Math.cos(a[2]) * d[1], a[2] + d[2]];
  const r = rng(6), odoE = [];
  for (let k = 0; k < N; k++) { const d = rel(truth[k], truth[k + 1]); odoE.push([d[0] * 1.03 + gaussR(r) * .1, d[1] + gaussR(r) * .1, d[2] + rad(1.2) + gaussR(r) * rad(.3)]); }
  let X, loop = 0;
  function reset(){ X = [truth[0].slice()]; odoE.forEach(d => X.push(comp(X[X.length - 1], d))); }
  reset();
  function optimize(){
    // 高斯—牛顿：变量 3(N+1)，第一个节点固定
    const n = X.length, edges = odoE.map((z, k) => [k, k + 1, z, 10]);
    if (loop) edges.push([0, n - 1, loop === 1 ? [0, 0, 0] : [0, 12, 0], 100]);
    for (let itn = 0; itn < 8; itn++) {
      const M = 3 * n, H = Array.from({length: M}, () => new Float64Array(M)), b = new Float64Array(M);
      edges.forEach(([i, j, z, w]) => {
        const xi = X[i], xj = X[j], c = Math.cos(xi[2]), s = Math.sin(xi[2]), dx = xj[0] - xi[0], dy = xj[1] - xi[1];
        const e = [c * dx + s * dy - z[0], -s * dx + c * dy - z[1], wrapA(xj[2] - xi[2] - z[2])];
        const A = [[-c, -s, -s * dx + c * dy], [s, -c, -c * dx - s * dy], [0, 0, -1]], B = [[c, s, 0], [-s, c, 0], [0, 0, 1]];
        const blocks = [[i, A], [j, B]];
        blocks.forEach(([p, Jp]) => blocks.forEach(([q, Jq]) => { for (let a = 0; a < 3; a++) for (let d = 0; d < 3; d++) { let v = 0; for (let k = 0; k < 3; k++) v += Jp[k][a] * w * Jq[k][d]; H[3 * p + a][3 * q + d] += v; } }));
        blocks.forEach(([p, Jp]) => { for (let a = 0; a < 3; a++) { let v = 0; for (let k = 0; k < 3; k++) v += Jp[k][a] * w * e[k]; b[3 * p + a] += v; } });
      });
      for (let a = 0; a < 3; a++) H[a][a] += 1e6;
      // 高斯消元解 H dx = -b
      const Ab = H.map((row, i) => { const rr = Array.from(row); rr.push(-b[i]); return rr; });
      for (let i = 0; i < M; i++) { let p = i; for (let k = i + 1; k < M; k++) if (Math.abs(Ab[k][i]) > Math.abs(Ab[p][i])) p = k; [Ab[i], Ab[p]] = [Ab[p], Ab[i]]; const piv = Ab[i][i]; if (Math.abs(piv) < 1e-12) continue; for (let k = i + 1; k < M; k++) { const f = Ab[k][i] / piv; if (!f) continue; for (let c2 = i; c2 <= M; c2++) Ab[k][c2] -= f * Ab[i][c2]; } }
      const dx = new Float64Array(M);
      for (let i = M - 1; i >= 0; i--) { let v = Ab[i][M]; for (let k = i + 1; k < M; k++) v -= Ab[i][k] * dx[k]; dx[i] = v / Ab[i][i]; }
      X = X.map((x, k) => [x[0] + dx[3 * k], x[1] + dx[3 * k + 1], x[2] + dx[3 * k + 2]]);
    }
  }
  const err = () => X.reduce((s, x, k) => s + Math.hypot(x[0] - truth[k][0], x[1] - truth[k][1]), 0) / X.length;
  const m = mapper({x0: -14, y0: -14, x1: 62, y1: 56, W: 560, H: 330});
  function draw(note){
    let h = '<polyline points="' + truth.map(p => P(m, p)).join(' ') + '" fill="none" stroke="var(--ink-3)" stroke-width="2"/>';
    h += '<polyline points="' + X.map(p => P(m, p)).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="1.6"/>';
    X.forEach(p => { h += '<circle cx="' + m.X(p[0]).toFixed(1) + '" cy="' + m.Y(p[1]).toFixed(1) + '" r="2.4" fill="var(--main)"/>'; });
    if (loop) { const a = X[0], b = X[X.length - 1]; h += '<line x1="' + m.X(a[0]) + '" y1="' + m.Y(a[1]) + '" x2="' + m.X(b[0]) + '" y2="' + m.Y(b[1]) + '" stroke="' + (loop === 1 ? 'var(--ter)' : 'var(--red)') + '" stroke-width="2.4" stroke-dasharray="6 4"/>'; }
    svg.innerHTML = h;
    $('.say', fig).textContent = (note || '') + '平均位置误差 ' + err().toFixed(2) + ' 米，终点离起点 ' + Math.hypot(X[X.length - 1][0] - X[0][0], X[X.length - 1][1] - X[0][1]).toFixed(1) + ' 米。';
  }
  btnRow($('.btns', fig), ['只有里程计', '加回环边', '加一条错的回环边', '优化'], 0, i => {
    if (i === 3) { if (!loop) { draw('没有回环边，优化也改不了什么：里程计边彼此没有矛盾。'); return; } optimize(); draw(loop === 1 ? '优化完：误差被摊回一路上。' : '错的回环把整圈扭坏了。'); return; }
    reset(); loop = i; draw(i === 0 ? '里程计每段长 3%、每段多转 1.2°，一圈下来漂了很远。' : i === 1 ? '蓝色虚线：回环边说“终点就是起点”。按“优化”。' : '红色虚线：一条错的回环，说“终点在起点北边 12 米”。按“优化”。');
  });
  draw('里程计每段长 3%、每段多转 1.2°，一圈下来漂了很远。');
});
