/* ---------- 第二十六章：找不转的方向、反复乘 ---------- */
function eig2J(M){ const tr = M[0][0] + M[1][1], d = M[0][0] * M[1][1] - M[0][1] * M[1][0], disc = tr * tr - 4 * d; if (disc < -1e-12) return null; const s = Math.sqrt(Math.max(0, disc)); return [(tr + s) / 2, (tr - s) / 2]; }
function eigvec2(M, l){ const a = M[0][0] - l, b = M[0][1], c = M[1][0], d = M[1][1] - l; let v = Math.abs(b) > 1e-9 || Math.abs(a) > 1e-9 ? [-b, a] : [-d, c]; if (Math.hypot(...v) < 1e-9) v = [1, 0]; const n = Math.hypot(...v); return [v[0] / n, v[1] / n]; }
dev('#eigFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const PRE = [['[[2,1],[1,2]]', [[2, 1], [1, 2]]], ['[[4,1],[2,3]]', [[4, 1], [2, 3]]], ['翻转', [[1, 0], [0, -1]]], ['错切', [[1, 1], [0, 1]]], ['转 90°', [[0, -1], [1, 0]]], ['压扁', [[1, 2], [2, 4]]]];
  let M = PRE[0][1], th = 20;
  btnRow($('[data-k="pre"]', fig), PRE.map(p => p[0]), 0, i => { M = PRE[i][1]; draw(); });
  function draw(){
    const O = [320, 150], S = 26, t = th * Math.PI / 180, v = [Math.cos(t) * 2, Math.sin(t) * 2], w = [M[0][0] * v[0] + M[0][1] * v[1], M[1][0] * v[0] + M[1][1] * v[1]];
    let h = arrowDefs('egA', 'var(--ter)') + arrowDefs('egB', 'var(--red)') + gridSvg(O, S, -12, 12, -5, 5);
    const ev = eig2J(M);
    if (ev) [...new Set(ev.map(x => +x.toFixed(9)))].forEach(l => { const e = eigvec2(M, l); h += '<line x1="' + (O[0] - e[0] * 300) + '" y1="' + (O[1] + e[1] * 300) + '" x2="' + (O[0] + e[0] * 300) + '" y2="' + (O[1] - e[1] * 300) + '" stroke="var(--gold)" stroke-width="1.5" stroke-dasharray="6 4"/>'; });
    const cr = v[0] * w[1] - v[1] * w[0], par = Math.abs(cr) < 0.06 * Math.hypot(...w) * 2 + 1e-9;
    h += '<line x1="' + O[0] + '" y1="' + O[1] + '" x2="' + (O[0] + w[0] * S) + '" y2="' + (O[1] - w[1] * S) + '" stroke="var(--red)" stroke-width="' + (par ? 4 : 2.5) + '" marker-end="url(#egB)"/>';
    h += '<line x1="' + O[0] + '" y1="' + O[1] + '" x2="' + (O[0] + v[0] * S) + '" y2="' + (O[1] - v[1] * S) + '" stroke="var(--ter)" stroke-width="3" marker-end="url(#egA)"/>';
    svg.innerHTML = h;
    const ratio = Math.hypot(...v) ? (w[0] * v[0] + w[1] * v[1]) / (v[0] * v[0] + v[1] * v[1]) : 0;
    say.innerHTML = (par ? '<b>找到了！</b>输出和输入在一条直线上：这是一个特征向量，被' + (ratio < -1e-9 ? '掉头并' : '') + '拉长了 ' + +ratio.toFixed(2) + ' 倍（特征值 ' + +ratio.toFixed(2) + '）。' : '输出（红）和输入（青）不在一条线上，方向被转了。') +
      (ev ? ' 这个矩阵的特征值是 ' + ev.map(x => +x.toFixed(3)).join(' 和 ') + '，黄色虚线是特征向量的方向。' : ' 这个矩阵没有实数特征值：平面上没有不转弯的方向。') + (ev && Math.abs(ev[0] - ev[1]) < 1e-9 && M[0][1] ? ' 两个特征值一样，却只有一条虚线：它不能对角化。' : '');
  }
  slider('egT', v => v + '°', v => { th = v; draw(); });
});
dev('#powFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const PRE = [['[[2,1],[1,2]]', [[2, 1], [1, 2]]], ['[[4,1],[2,3]]', [[4, 1], [2, 3]]], ['天气链（转置）', [[0.8, 0.4], [0.2, 0.6]]], ['[[1,0.9],[0.9,1]]', [[1, .9], [.9, 1]]]];
  let M = PRE[0][1], hist = [];
  btnRow($('[data-k="pre"]', fig), PRE.map(p => p[0]), 0, i => { M = PRE[i][1]; reset(); });
  function reset(){ const t = Math.random() * Math.PI * 2; hist = [[Math.cos(t), Math.sin(t)]]; draw(); }
  function draw(){
    const O = [150, 130], S = 90, ev = eig2J(M), e = eigvec2(M, ev[0]);
    let h = arrowDefs('pwA', 'var(--main)') + '<circle cx="' + O[0] + '" cy="' + O[1] + '" r="' + S + '" fill="none" stroke="var(--rule)"/>';
    h += '<line x1="' + (O[0] - e[0] * 110) + '" y1="' + (O[1] + e[1] * 110) + '" x2="' + (O[0] + e[0] * 110) + '" y2="' + (O[1] - e[1] * 110) + '" stroke="var(--gold)" stroke-dasharray="6 4" stroke-width="1.5"/>';
    hist.forEach((v, i) => { const last = i === hist.length - 1; h += '<line x1="' + O[0] + '" y1="' + O[1] + '" x2="' + (O[0] + v[0] * S).toFixed(1) + '" y2="' + (O[1] - v[1] * S).toFixed(1) + '" stroke="' + (last ? 'var(--main)' : 'var(--ink-3)') + '" stroke-width="' + (last ? 3 : 1) + '" opacity="' + (last ? 1 : .4) + '"' + (last ? ' marker-end="url(#pwA)"' : '') + '/>'; });
    const angs = hist.map(v => { const c = Math.abs(v[0] * e[0] + v[1] * e[1]); return Math.acos(Math.min(1, c)) * 180 / Math.PI; });
    const X0 = 300, W = 320, mx = Math.max(1, ...angs);
    h += txt(X0, 18, '离黄线还差几度', {a: 'start', s: 11, c: 'var(--ink-3)'});
    angs.forEach((a, i) => { const x = X0 + i * Math.min(30, W / Math.max(1, angs.length)), y = 230 - a / mx * 190; h += '<rect x="' + x.toFixed(1) + '" y="' + y.toFixed(1) + '" width="' + (Math.min(30, W / Math.max(1, angs.length)) - 3).toFixed(1) + '" height="' + (230 - y).toFixed(1) + '" fill="var(--ter)" opacity=".75"/>'; });
    svg.innerHTML = h;
    const r = Math.abs(ev[1] / ev[0]);
    say.innerHTML = '乘了 ' + (hist.length - 1) + ' 次，离最大特征向量还差 <b>' + angs[angs.length - 1].toFixed(3) + '°</b>。特征值 ' + ev.map(x => +x.toFixed(3)).join(' 和 ') + '，每乘一次误差大约乘 |λ₂/λ₁| = ' + r.toFixed(3) + (r > .8 ? '：很接近 1，要乘很多次。' : '。') + (PRE[2][1] === M ? ' 天气链里，最后的方向归一化就是平稳分布 (2/3, 1/3)。' : '');
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; if (b.dataset.x === 'reset') { reset(); return; } const v = hist[hist.length - 1], w = [M[0][0] * v[0] + M[0][1] * v[1], M[1][0] * v[0] + M[1][1] * v[1]], n = Math.hypot(...w); hist.push([w[0] / n, w[1] / n]); if (hist.length > 12) hist.shift(); draw(); });
  reset();
});
