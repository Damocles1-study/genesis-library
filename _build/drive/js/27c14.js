/* ---------- 第十四章：取平均的陷阱、见过的和没见过的 ---------- */
dev('#avgFig', fig => {
  const svg = $('svg', fig);
  const r = rng(14), pts = [];
  const C = [[280, 50, .4], [110, 200, .3], [450, 190, .3]];       // 直行、左转、右转的终点（像素）
  for (let i = 0; i < 150; i++) { const u = r(); const c = u < C[0][2] ? C[0] : u < C[0][2] + C[1][2] ? C[1] : C[2]; pts.push([c[0] + gaussR(r) * 14, c[1] + gaussR(r) * 14]); }
  let mode = 0, heads, steps;
  function reset(){ heads = mode === 0 ? [[280, 290]] : [[260, 290], [280, 290], [300, 290]]; steps = 0; }
  reset();
  btnRow($('.btns', fig), ['一个输出（均方误差）', '三个输出（赢家通吃）', '重新训练'], 0, i => { if (i < 2) mode = i; reset(); });
  function train(){
    const lr = .05;
    pts.forEach(p => {
      let k = 0;
      if (mode === 1) { let bd = Infinity; heads.forEach((h, j) => { const d = (h[0] - p[0]) ** 2 + (h[1] - p[1]) ** 2; if (d < bd) { bd = d; k = j; } }); }
      heads[k][0] += lr * (p[0] - heads[k][0]) * .2; heads[k][1] += lr * (p[1] - heads[k][1]) * .2;
    });
    steps++;
  }
  function draw(){
    let h = '<rect x="250" y="20" width="60" height="300" fill="var(--road)" opacity=".25"/><path d="M250 210 Q250 190 230 190 L60 190 L60 220 L230 220 Q250 220 250 240 Z" fill="var(--road)" opacity=".25"/><path d="M310 210 Q310 180 330 180 L500 180 L500 210 L330 210 Q310 210 310 240 Z" fill="var(--road)" opacity=".25"/>';
    pts.forEach(p => { h += '<circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="2.4" fill="var(--ink-3)"/>'; });
    h += '<rect x="272" y="280" width="16" height="26" fill="var(--ter)"/>';
    heads.forEach(q => { h += '<line x1="280" y1="280" x2="' + q[0].toFixed(1) + '" y2="' + q[1].toFixed(1) + '" stroke="var(--main)" stroke-width="2" stroke-dasharray="5 3"/><circle cx="' + q[0].toFixed(1) + '" cy="' + q[1].toFixed(1) + '" r="8" fill="var(--main)"/>'; });
    svg.innerHTML = h;
    const near = heads.map(q => Math.min(...C.map(c => Math.hypot(c[0] - q[0], c[1] - q[1])))).reduce((a, b) => Math.max(a, b), 0);
    $('.say', fig).textContent = '训练第 ' + steps + ' 轮。' + (steps < 20 ? '正在训练……' : mode === 0 ? '一个输出的模型停在了 (' + heads[0][0].toFixed(0) + ', ' + heads[0][1].toFixed(0) + ')：三团终点的平均，在路口中间那片没路的地方。' : (near < 30 ? '三个输出各自找到了一个方向。' : '三个输出正在分开……'));
  }
  whenVisible(svg, () => { if (steps < 200) { train(); draw(); } });
  draw();
});

dev('#shiftFig', fig => {
  const svg = $('svg', fig);
  const r = rng(41), data = [];
  for (let i = 0; i < 60; i++) { const v = 5 + r() * 5; data.push([v, 3 * v + gaussR(r) * .8 - .02 * (v - 7.5) ** 2 * 3]); }
  let deg_ = 5, vt = 3;
  function polyfit(d){
    const n = d + 1, A = Array.from({length: n}, () => new Array(n + 1).fill(0));
    data.forEach(([v, y]) => { const x = (v - 7.5) / 2.5, ph = []; for (let k = 0; k < n; k++) ph.push(x ** k); for (let i = 0; i < n; i++) { for (let j = 0; j < n; j++) A[i][j] += ph[i] * ph[j]; A[i][n] += ph[i] * y; } });
    for (let i = 0; i < n; i++) A[i][i] += 1e-6;
    for (let i = 0; i < n; i++) { let p = i; for (let k = i + 1; k < n; k++) if (Math.abs(A[k][i]) > Math.abs(A[p][i])) p = k; [A[i], A[p]] = [A[p], A[i]]; for (let k = 0; k < n; k++) if (k !== i) { const f = A[k][i] / A[i][i]; for (let c = i; c <= n; c++) A[k][c] -= f * A[i][c]; } }
    const w = A.map((row, i) => row[n] / row[i]);
    return v => { const x = (v - 7.5) / 2.5; return w.reduce((s, wk, k) => s + wk * x ** k, 0); };
  }
  function draw(){
    const f = polyfit(deg_), X = v => 40 + v / 20 * 500, Y = y => 230 - clamp(y, -20, 80) / 80 * 210;
    let h = '<rect x="' + X(5) + '" y="20" width="' + (X(10) - X(5)) + '" height="210" fill="var(--ter)" opacity=".08"/>' + txt(X(7.5), 34, '训练时见过的速度', {s: 11, c: 'var(--ter)'});
    h += '<line x1="40" x2="540" y1="' + Y(0) + '" y2="' + Y(0) + '" stroke="var(--rule)"/>';
    for (let v = 0; v <= 20; v += 5) h += txt(X(v), 248, v + ' 米/秒', {s: 10.5, c: 'var(--ink-3)', halo: false});
    let p1 = '', p2 = '';
    for (let v = 0; v <= 20; v += .2) { p1 += X(v).toFixed(1) + ',' + Y(3 * v).toFixed(1) + ' '; p2 += X(v).toFixed(1) + ',' + Y(f(v)).toFixed(1) + ' '; }
    h += '<polyline points="' + p1 + '" fill="none" stroke="var(--ter)" stroke-width="2" stroke-dasharray="5 3"/><polyline points="' + p2 + '" fill="none" stroke="var(--main)" stroke-width="2.2"/>';
    data.forEach(([v, y]) => { h += '<circle cx="' + X(v).toFixed(1) + '" cy="' + Y(y).toFixed(1) + '" r="2.4" fill="var(--ink-3)"/>'; });
    h += '<line x1="' + X(vt) + '" x2="' + X(vt) + '" y1="20" y2="230" stroke="var(--red)" stroke-dasharray="3 3"/><circle cx="' + X(vt) + '" cy="' + Y(f(vt)) + '" r="5" fill="var(--main)"/><circle cx="' + X(vt) + '" cy="' + Y(3 * vt) + '" r="5" fill="var(--ter)"/>';
    svg.innerHTML = h;
    const e = Math.abs(f(vt) - 3 * vt), inside = vt >= 5 && vt <= 10;
    $('.say', fig).textContent = '速度 ' + vt.toFixed(1) + ' 米/秒：物理规律说 3 秒走 ' + (3 * vt).toFixed(1) + ' 米，学出来的曲线说 ' + f(vt).toFixed(1) + ' 米，差 ' + e.toFixed(1) + ' 米。' + (inside ? '在见过的范围里，学的和物理差不多。' : '超出了见过的范围：' + (deg_ >= 3 ? '次数越高，曲线在外面拐得越离谱。' : '低次的曲线外推得还算老实。'));
  }
  slider('shD', v => v + ' 次', v => { deg_ = +v; draw(); });
  slider('shV', v => (+v).toFixed(1) + ' 米/秒', v => { vt = +v; draw(); });
});
