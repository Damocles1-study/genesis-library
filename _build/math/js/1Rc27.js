/* ---------- 第二十七章：画一条最贴近的线、压缩一张图 ---------- */
dev('#fitFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let pts = [], k = .4, b = 2;
  const O = [50, 260], S = 22, P = (x, y) => [O[0] + x * S, O[1] - y * S];
  const newPts = () => { pts = []; for (let t = 0; t <= 20; t += 2) pts.push([t, 1 + 0.45 * t + (Math.random() - .5) * 3]); };
  const fit = () => { const n = pts.length, mx = pts.reduce((s, p) => s + p[0], 0) / n, my = pts.reduce((s, p) => s + p[1], 0) / n; const d = pts.reduce((s, p) => s + (p[0] - mx) * (p[1] - my), 0) / pts.reduce((s, p) => s + (p[0] - mx) ** 2, 0); return [d, my - d * mx]; };
  const sse = (kk, bb) => pts.reduce((s, p) => s + (p[1] - (kk * p[0] + bb)) ** 2, 0);
  function draw(){
    let h = gridSvg(O, S, 0, 26, -1, 11);
    pts.forEach(p => { const r = p[1] - (k * p[0] + b), [x, y] = P(p[0], p[1]), side = Math.abs(r) * S; h += '<rect x="' + x.toFixed(1) + '" y="' + (r > 0 ? y : y - side).toFixed(1) + '" width="' + side.toFixed(1) + '" height="' + side.toFixed(1) + '" fill="var(--gold)" opacity=".25" stroke="var(--gold)"/>'; });
    const [a1, a2] = [P(-2, k * -2 + b), P(28, k * 28 + b)];
    h += '<line x1="' + a1[0] + '" y1="' + a1[1] + '" x2="' + a2[0] + '" y2="' + a2[1] + '" stroke="var(--main)" stroke-width="2.5"/>';
    pts.forEach(p => { const [x, y] = P(p[0], p[1]); h += '<circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="5" fill="var(--ter)"/>'; });
    svg.innerHTML = h;
    const [bk, bb] = fit(), mine = sse(k, b), best = sse(bk, bb);
    say.innerHTML = '你的直线 y = ' + k.toFixed(2) + 'x + ' + b.toFixed(1) + '，黄色正方形的面积加起来（残差平方和）= <b>' + mine.toFixed(2) + '</b>。最小二乘的直线 y = ' + bk.toFixed(2) + 'x + ' + bb.toFixed(2) + '，平方和 ' + best.toFixed(2) + '。' + (mine - best < .05 ? ' 你找到了最好的那一条！' : '');
  }
  const sk = slider('ftK', v => v.toFixed(2), v => { k = v; if (pts.length) draw(); });
  const sb = slider('ftB', v => v.toFixed(1), v => { b = v; if (pts.length) draw(); });
  svg.addEventListener('click', e => { const pt = svg.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY; const p = pt.matrixTransform(svg.getScreenCTM().inverse()); pts.push([(p.x - O[0]) / S, (O[1] - p.y) / S]); draw(); });
  fig.addEventListener('click', e => { const t = e.target.closest('[data-x]'); if (!t) return; if (t.dataset.x === 'new') newPts(); else { [k, b] = fit(); $('#ftK').value = k; $('#ftB').value = b; $('#ftKO').textContent = k.toFixed(2); $('#ftBO').textContent = b.toFixed(1); } draw(); });
  newPts(); draw();
});
dev('#svdFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const N = 32;
  const PICS = [
    ['团团的脸', (x, y) => { const d = Math.hypot(x - 15.5, y - 15.5); let v = d < 13 ? .85 : .1; if (Math.hypot(x - 11, y - 12) < 2.2 || Math.hypot(x - 20, y - 12) < 2.2) v = 0; if (y > 18 && y < 21 && Math.abs(x - 15.5) < 6 - (y - 18) * 0) v = .2; return v; }],
    ['方格岛', (x, y) => ({'~': .15, '.': .7, '#': .4, 'T': .3, ':': .95})[isleT(Math.floor(x / 2), Math.floor(y / 3.2))] || .15],
    ['棋盘', (x, y) => ((Math.floor(x / 4) + Math.floor(y / 4)) % 2) ? .9 : .1],
    ['雪花点（随机）', () => Math.random()]
  ];
  let A = [], parts = [], k = 3;
  function decompose(){
    let R = A.map(r => r.slice()); parts = [];
    for (let c = 0; c < 16; c++) {
      let v = Array.from({length: N}, (_, i) => 1 + Math.sin(i * 7.3 + c));
      for (let it = 0; it < 60; it++) { const u = R.map(r => r.reduce((s, x, j) => s + x * v[j], 0)); v = Array.from({length: N}, (_, j) => R.reduce((s, r, i) => s + r[j] * u[i], 0)); const n = Math.hypot(...v) || 1; v = v.map(x => x / n); }
      const u0 = R.map(r => r.reduce((s, x, j) => s + x * v[j], 0)), s = Math.hypot(...u0) || 0, u = u0.map(x => s ? x / s : 0);
      parts.push([s, u, v]); R = R.map((r, i) => r.map((x, j) => x - s * u[i] * v[j]));
    }
  }
  const cell = (x, y, v, X0) => '<rect x="' + (X0 + x * 8) + '" y="' + (10 + y * 8) + '" width="8" height="8" fill="hsl(38,30%,' + Math.round(Math.max(0, Math.min(1, v)) * 80 + 8) + '%)"/>';
  function draw(){
    let h = '';
    const B = A.map((r, i) => r.map((_, j) => parts.slice(0, k).reduce((s, [sg, u, v]) => s + sg * u[i] * v[j], 0)));
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { h += cell(x, y, A[y][x], 30) + cell(x, y, B[y][x], 350); }
    h += txt(158, 284, '原图：1024 个数', {s: 12}) + txt(478, 284, '前 ' + k + ' 层：' + k * (2 * N + 1) + ' 个数', {s: 12});
    svg.innerHTML = h;
    const tot = A.flat().reduce((s, x) => s + x * x, 0), err = A.reduce((s, r, i) => s + r.reduce((t, x, j) => t + (x - B[i][j]) ** 2, 0), 0);
    say.innerHTML = '前 ' + k + ' 层还原了 <b>' + ((1 - err / tot) * 100).toFixed(1) + '%</b>（按平方和算）。奇异值从大到小：' + parts.slice(0, 8).map(p => p[0].toFixed(1)).join('、') + '……' + ((r => r > 0 && r < 8 ? ' 从第 ' + (r + 1) + ' 个起奇异值几乎是 0：这张图的秩只有 ' + r + '，' + r + ' 层就完全还原了（棋盘 = 一层灰底 + 一层黑白交错）。' : '')(parts.findIndex(p => p[0] < 1e-3 * parts[0][0]))) + (parts[15] && parts[15][0] > 0.15 * parts[0][0] ? ' 雪花点没有规律，每一层都差不多重要，压缩不了多少。' : '');
  }
  btnRow($('[data-k="pic"]', fig), PICS.map(p => p[0]), 0, i => { A = Array.from({length: N}, (_, y) => Array.from({length: N}, (_, x) => PICS[i][1](x, y))); decompose(); draw(); });
  A = Array.from({length: N}, (_, y) => Array.from({length: N}, (_, x) => PICS[0][1](x, y))); decompose();
  slider('svK', null, v => { k = v; draw(); });
});
