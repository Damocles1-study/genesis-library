/* ---------- 第十七章：抹平一条路径、S-T 图 ---------- */
dev('#smFig', fig => {
  const svg = $('svg', fig);
  // 一条锯齿路径（像格子 A* 的输出），每 0.5 米一个点，两端固定
  const raw = [];
  const corners = [[2, 2], [10, 2], [14, 6], [14, 12], [20, 12], [26, 18], [34, 18]];
  for (let i = 0; i < corners.length - 1; i++) { const a = corners[i], b = corners[i + 1], L = Math.hypot(b[0] - a[0], b[1] - a[1]); for (let s = 0; s < L; s += .5) raw.push([a[0] + (b[0] - a[0]) * s / L, a[1] + (b[1] - a[1]) * s / L]); }
  raw.push(corners[corners.length - 1]);
  const n = raw.length;
  let ws = 10, P = raw.map(p => p.slice()), it = 0, gd = false;
  function solveExact(){
    // 五对角矩阵 A = w_s·DᵀD + I，只解内部点；用一般的高斯消元（点数不多）
    const m = n - 2, A = Array.from({length: m}, () => new Float64Array(m)), B = [new Float64Array(m), new Float64Array(m)];
    const full = (i, j) => { let v = i === j ? 1 : 0; for (let r = 0; r < n - 2; r++) { const ci = i - r, cj = j - r; const di = ci === 0 ? 1 : ci === 1 ? -2 : ci === 2 ? 1 : 0, dj = cj === 0 ? 1 : cj === 1 ? -2 : cj === 2 ? 1 : 0; v += ws * di * dj; } return v; };
    for (let i = 1; i < n - 1; i++) for (let j = Math.max(1, i - 2); j <= Math.min(n - 2, i + 2); j++) A[i - 1][j - 1] = full(i, j);
    for (let k = 0; k < 2; k++) for (let i = 1; i < n - 1; i++) { let b = raw[i][k]; if (i <= 2) b -= full(i, 0) * raw[0][k]; if (i >= n - 3) b -= full(i, n - 1) * raw[n - 1][k]; B[k][i - 1] = b; }
    for (let i = 0; i < m; i++) for (let k = i + 1; k < Math.min(m, i + 3); k++) { const f = A[k][i] / A[i][i]; for (let j = i; j < Math.min(m, i + 3); j++) A[k][j] -= f * A[i][j]; B[0][k] -= f * B[0][i]; B[1][k] -= f * B[1][i]; }
    const out = raw.map(p => p.slice());
    for (let k = 0; k < 2; k++) { const x = new Float64Array(m); for (let i = m - 1; i >= 0; i--) { let v = B[k][i]; for (let j = i + 1; j < Math.min(m, i + 3); j++) v -= A[i][j] * x[j]; x[i] = v / A[i][i]; } for (let i = 0; i < m; i++) out[i + 1][k] = x[i]; }
    return out;
  }
  function gradStep(){
    const lr = 1 / (1 + 16 * ws), g = P.map(() => [0, 0]);
    for (let i = 1; i < n - 1; i++) for (let k = 0; k < 2; k++) g[i][k] += P[i][k] - raw[i][k];
    for (let i = 1; i < n - 1; i++) for (let k = 0; k < 2; k++) { const s = P[i - 1][k] - 2 * P[i][k] + P[i + 1][k]; g[i - 1][k] += ws * s; g[i][k] -= 2 * ws * s; g[i + 1][k] += ws * s; }
    for (let i = 1; i < n - 1; i++) for (let k = 0; k < 2; k++) P[i][k] -= lr * g[i][k];
    it++;
  }
  const minR = Q => { let k = 0; for (let i = 2; i < Q.length - 2; i++) { const a = Q[i - 2], b = Q[i], c = Q[i + 2]; const h1 = Math.atan2(b[1] - a[1], b[0] - a[0]), h2 = Math.atan2(c[1] - b[1], c[0] - b[0]); k = Math.max(k, Math.abs(wrapA(h2 - h1)) / 2); } return k > 1e-6 ? 1 / k : Infinity; };
  const X = x => 30 + x * 14, Y = y => 290 - y * 14;
  btnRow($('.btns', fig), ['一步解出来', '梯度下降：走 50 步', '梯度下降：再走 500 步', '重来'], 0, i => {
    if (i === 0) { P = solveExact(); gd = false; it = 0; }
    else if (i === 3) { P = raw.map(p => p.slice()); it = 0; gd = true; }
    else { gd = true; for (let k = 0; k < (i === 1 ? 50 : 500); k++) gradStep(); }
    draw();
  });
  function draw(){
    const E = solveExact();
    let h = '<rect x="' + X(5) + '" y="' + Y(11) + '" width="' + 6.5 * 14 + '" height="' + 6.5 * 14 + '" fill="var(--paper-2)" stroke="var(--ink-3)"/><rect x="' + X(15) + '" y="' + Y(20) + '" width="' + 6.5 * 14 + '" height="' + 5.5 * 14 + '" fill="var(--paper-2)" stroke="var(--ink-3)"/>';
    h += '<polyline points="' + raw.map(p => X(p[0]) + ',' + Y(p[1])).join(' ') + '" fill="none" stroke="var(--ink-3)" stroke-width="1.4" stroke-dasharray="4 3"/>';
    if (gd) h += '<polyline points="' + E.map(p => X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1)).join(' ') + '" fill="none" stroke="var(--ter)" stroke-width="1" opacity=".6"/>';
    h += '<polyline points="' + P.map(p => X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1)).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="2.4"/>';
    svg.innerHTML = h;
    const dev_ = Math.max(...P.map((p, i) => Math.hypot(p[0] - raw[i][0], p[1] - raw[i][1]))), gap = Math.max(...P.map((p, i) => Math.hypot(p[0] - E[i][0], p[1] - E[i][1])));
    const inObs = P.filter(p => (p[0] > 5 && p[0] < 11.5 && p[1] > 4.5 && p[1] < 11) || (p[0] > 15 && p[0] < 21.5 && p[1] > 14.5 && p[1] < 20)).length;
    $('.say', fig).textContent = (gd ? '梯度下降第 ' + it + ' 步，离一步解出来的答案（细蓝线）还差 ' + gap.toFixed(2) + ' 米。' : '一步解出来。') + '最小转弯半径约 ' + (isFinite(minR(P)) ? minR(P).toFixed(1) : '∞') + ' 米，离原路径最远 ' + dev_.toFixed(2) + ' 米' + (inObs ? '，有 ' + inObs + ' 个点压进了障碍物。' : '。');
  }
  slider('smW', v => (+v).toFixed(v < 1 ? 1 : 0), v => { ws = +v; if (!gd) P = solveExact(); draw(); });
});

dev('#stFig', fig => {
  const svg = $('svg', fig);
  let t0 = 3.3, rule = false, fine = false;
  btnRow($('.btns', fig), ['只用代价', '加上“遇到行人让行”'], 0, i => { rule = i === 1; draw(); });
  btnRow($$('.btns', fig)[1], ['每 0.5 秒查一次冲突', '每 0.05 秒查一次'], 0, i => { fine = i === 1; draw(); });
  function dp(){
    const dt = .5, T = 8, nt = 17, ns = 111, t1 = t0 + 2, v0 = 12;
    const blocked = (t, s) => t >= t0 && t <= t1 && s >= 31 && s <= 44;
    const cost = Array.from({length: nt}, () => new Float64Array(ns).fill(Infinity)), vel = Array.from({length: nt}, () => new Float64Array(ns)), par = Array.from({length: nt}, () => new Int32Array(ns).fill(-1));
    cost[0][0] = 0; vel[0][0] = v0;
    for (let i = 1; i < nt; i++) { const t = i * dt; for (let j = 0; j < ns; j++) {
      if (blocked(t, j)) continue;
      let best = Infinity, bv = 0, bp = -1;
      for (let k = Math.max(0, j - 7); k <= j; k++) {
        if (cost[i - 1][k] === Infinity) continue;
        const v = (j - k) / dt, a = (v - vel[i - 1][k]) / dt;
        if (Math.abs(a) > 4) continue;
        const sub = fine ? 10 : 2; let bad = false;
        for (let q = 1; q < sub; q++) { const tq = t - dt + dt * q / sub, sq = k + (j - k) * q / sub; if (blocked(tq, sq)) { bad = true; break; } }
        if (bad) continue;
        if (rule && a > .5 && t <= t1 + .5 && j <= 44 + 6 && j >= 20) continue;   // 行人附近不许加速去抢
        const c = cost[i - 1][k] + ((v - 12) ** 2 + 4 * a * a) * dt;
        if (c < best) { best = c; bv = v; bp = k; }
      }
      cost[i][j] = best; vel[i][j] = bv; par[i][j] = bp;
    } }
    let j = 0; for (let q = 0; q < ns; q++) if (cost[nt - 1][q] < cost[nt - 1][j]) j = q;
    const s = [j]; for (let i = nt - 1; i > 0; i--) { j = par[i][j]; s.unshift(j); }
    return s;
  }
  function draw(){
    const s = dp(), X = t => 50 + t / 8 * 470, Y = v => 200 - v / 110 * 180, t1 = t0 + 2;
    let h = '<rect x="' + X(t0) + '" y="' + Y(44) + '" width="' + (X(t1) - X(t0)) + '" height="' + (Y(31) - Y(44)) + '" fill="var(--red)" opacity=".25"/>' + txt((X(t0) + X(t1)) / 2, Y(44) - 5, '行人占着（含车身和安全距离）', {s: 10.5, c: 'var(--red)'});
    [0, 2, 4, 6, 8].forEach(t => { h += txt(X(t), 216, t + ' 秒', {s: 10, c: 'var(--ink-3)', halo: false}); });
    [0, 40, 80].forEach(v => { h += '<line x1="50" x2="520" y1="' + Y(v) + '" y2="' + Y(v) + '" stroke="var(--rule)"/>' + txt(46, Y(v) + 4, v + ' 米', {s: 10, a: 'end', c: 'var(--ink-3)', halo: false}); });
    h += '<polyline points="' + s.map((v, i) => X(i * .5).toFixed(1) + ',' + Y(v).toFixed(1)).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="2.4"/>';
    s.forEach((v, i) => { h += '<circle cx="' + X(i * .5).toFixed(1) + '" cy="' + Y(v).toFixed(1) + '" r="2.6" fill="var(--main)"/>'; });
    const vs = s.slice(1).map((v, i) => (v - s[i]) / .5);
    h += txt(52, 236, '速度：' + vs.map(v => v.toFixed(0)).join(' '), {s: 10.5, a: 'start', c: 'var(--ink-2)', halo: false});
    svg.innerHTML = h;
    let tc = Infinity; for (let i = 1; i < s.length; i++) if (s[i] > 43 && s[i - 1] <= 43) tc = (i - 1) * .5 + (43 - s[i - 1]) / (s[i] - s[i - 1]) * .5;
    const amax = Math.max(0, ...vs.map((v, i) => (v - (i ? vs[i - 1] : 12)) / .5));
    const verdict = tc > t1 ? '等人过去再走' : tc < t0 ? (amax > .5 ? '加速抢在人前面' : '在人到之前过去') : '';
    $('.say', fig).textContent = '第 ' + (isFinite(tc) ? tc.toFixed(2) : '—') + ' 秒过行人那条线（人在 ' + t0.toFixed(1) + '—' + t1.toFixed(1) + ' 秒）。' + (verdict || '人到了以后才冲过去：冲突漏在了检查的格子之间！') + (tc <= t1 && tc >= t0 ? '' : '');
  }
  slider('stT', v => (+v).toFixed(1) + ' 秒', v => { t0 = +v; draw(); });
});
