/* ---------- 第二十五章：在网页里学一个线性世界模型，看想象怎样走偏 ---------- */
function solveLin(A, b){
  const n = b.length, M = A.map((r, i) => [...r, b[i]]);
  for (let c = 0; c < n; c++) { let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r; [M[c], M[p]] = [M[p], M[c]];
    for (let r = 0; r < n; r++) if (r !== c) { const f = M[r][c] / M[c][c]; for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k]; } }
  return M.map((r, i) => r[n] / r[i]);
}
function fwLog(seed, pol){
  // 和 fwWorld 一样的世界，但记下每 0.2 秒的（状态，动作，下一状态）
  const w = fwWorld(seed, pol), tr = w.trace, out = [];
  for (let k = 0; k + 2 < tr.length; k += 2) { const s = [tr[k][1], tr[k][2], tr[k][3]], s2 = [tr[k + 2][1], tr[k + 2][2], tr[k + 2][3]]; out.push([s, (s2[1] - s[1]) / 0.2, s2]); }
  return out;
}
dev('#wmFig', fig => {
  const svg = $('svg', fig);
  let H = 10, seg = 0, W = null, careful = false;
  function train(){
    const rows = [];
    for (let sd = 0; sd < 60; sd++) { const r = rng(sd + 50); fwLog(300 + sd, s => fwExpert(s) + (r() - .5) * 3).forEach(x => { if (!careful || x[0][0] > 20) rows.push(x); }); }
    // 三个输出各做一次最小二乘：输入 [车距, 自车速度, 前车速度, 动作, 1]
    W = [0, 1, 2].map(o => { const A = [...Array(5)].map(() => Array(5).fill(0)), b = Array(5).fill(0);
      rows.forEach(([s, a, s2]) => { const x = [s[0], s[1], s[2], a, 1], y = s2[o] - s[o]; for (let i = 0; i < 5; i++) { b[i] += x[i] * y; for (let j = 0; j < 5; j++) A[i][j] += x[i] * x[j]; } });
      for (let i = 0; i < 5; i++) A[i][i] += 1e-6; return solveLin(A, b); });
    return rows.length;
  }
  const step = (s, a) => { const x = [s[0], s[1], s[2], a, 1]; return s.map((v, o) => o ? Math.max(0, v + W[o].reduce((t, w, i) => t + w * x[i], 0)) : v + W[o].reduce((t, w, i) => t + w * x[i], 0)); };
  let nRows = 0;
  function draw(){
    const test = fwLog(900 + seg, fwExpert);
    const X = k => 40 + k / test.length * 500, Y = g => 200 - Math.min(Math.max(g, -10), 50) / 60 * 170 - 28;
    let h = '<rect x="40" y="20" width="500" height="180" fill="none" stroke="var(--rule)"/><line x1="40" x2="540" y1="' + Y(0) + '" y2="' + Y(0) + '" stroke="var(--red)" stroke-dasharray="3 3"/>';
    h += '<polyline points="' + test.map((x, k) => X(k).toFixed(1) + ',' + Y(x[0][0]).toFixed(1)).join(' ') + '" fill="none" stroke="var(--ter)" stroke-width="2"/>';
    let errs = [];
    for (let k0 = 0; k0 + H < test.length; k0 += 10) {
      let s = test[k0][0].slice(); const pts = [[k0, s[0]]];
      for (let h2 = 0; h2 < H; h2++) { s = step(s, test[k0 + h2][1]); pts.push([k0 + h2 + 1, s[0]]); }
      errs.push(Math.abs(s[0] - test[k0 + H][0][0]));
      h += '<polyline points="' + pts.map(p => X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1)).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="1.3" opacity=".85"/><circle cx="' + X(k0) + '" cy="' + Y(pts[0][1]) + '" r="2.5" fill="var(--main)"/>';
    }
    [0, 10, 20, 30].forEach(t => { h += txt(X(t * 5), 214, t + ' 秒', {s: 10, c: 'var(--ink-3)', halo: false}); });
    [0, 20, 40].forEach(g => { h += txt(34, Y(g) + 4, g, {s: 10, a: 'end', c: 'var(--ink-3)', halo: false}); });
    h += txt(44, 14, '车距（米）：蓝 = 真实；橙 = 从每个点出发、照着真实的动作“想象”' + (H * 0.2).toFixed(1) + ' 秒', {s: 11, a: 'start', c: 'var(--ink-3)', halo: false});
    svg.innerHTML = h;
    const m = errs.reduce((a, b) => a + b, 0) / Math.max(1, errs.length);
    $('.say', fig).textContent = '用 ' + nRows + ' 条“状态、动作、0.2 秒后”学了一个线性模型。想象 ' + (H * 0.2).toFixed(1) + ' 秒后，车距平均差 ' + m.toFixed(1) + ' 米。前车什么时候急刹，模型看不见，只能按“平均”猜，所以每次前车急刹，橙线都会冲过头。';
  }
  slider('wmH', v => (v * 0.2).toFixed(1) + ' 秒', v => { H = +v; if (W) draw(); });
  btnRow($('.btns', fig), ['换一段', '只用“特别小心”的数据（车距都大于 20 米）', '用全部数据'], -1, i => { if (i === 0) seg = (seg + 1) % 20; else { careful = i === 1; nRows = train(); } draw(); });
  nRows = train(); draw();
});
