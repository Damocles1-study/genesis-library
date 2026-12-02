/* ---------- 第二十五章：面积放大几倍、点回地图 ---------- */
dev('#detFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let m = [2, 1, 0.5, 1.5];
  const F = [[0.2, 0.15], [0.2, 0.85], [0.7, 0.85], [0.2, 0.85], [0.2, 0.5], [0.55, 0.5]];
  function draw(){
    const O = [320, 165], S = 40, M = [[m[0], m[1]], [m[2], m[3]]], sq = [[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]];
    let h = gridSvg(O, S, -8, 8, -4, 4);
    h += '<polygon points="' + polyPts(sq, [[1, 0], [0, 1]], O, S) + '" fill="var(--paper-2)" stroke="var(--ink-3)" stroke-width="1.5"/><polyline points="' + polyPts(F, [[1, 0], [0, 1]], O, S) + '" fill="none" stroke="var(--ink-3)" stroke-width="2"/>';
    const det = m[0] * m[3] - m[1] * m[2];
    h += '<polygon points="' + polyPts(sq, M, O, S) + '" fill="color-mix(in srgb,var(--' + (det < 0 ? 'l2' : 'main') + ') 25%,transparent)" stroke="var(--' + (det < 0 ? 'l2' : 'main') + ')" stroke-width="2.5"/><polyline points="' + polyPts(F, M, O, S) + '" fill="none" stroke="var(--red)" stroke-width="2.5"/>';
    svg.innerHTML = h;
    say.innerHTML = '行列式 = ' + m[0] + ' × ' + m[3] + ' − ' + m[1] + ' × ' + m[2] + ' = <b>' + +det.toFixed(3) + '</b>。' + (Math.abs(det) < 1e-9 ? '是 0：小方块被<b>压扁成了一条线</b>，这个变换撤销不了（没有逆矩阵）。' : det < 0 ? '负的：面积变成 ' + +Math.abs(det).toFixed(3) + ' 倍，而且<b>翻了个面</b>（看“F”反过来了）。' : '面积变成原来的 ' + +det.toFixed(3) + ' 倍。') + (Math.abs(det) > 1e-9 ? ' 逆矩阵是 ' + fmtMat([[m[3] / det, -m[1] / det], [-m[2] / det, m[0] / det]]) + '。' : '');
  }
  ['dtA', 'dtB', 'dtC', 'dtD'].forEach((id, i) => slider(id, null, v => { m[i] = v; draw(); }));
});
dev('#pickFig2', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let ang = 15, sz = 20, hit = null;
  const COL = {'~': 'var(--t-w)', '.': 'var(--t-g)', '#': 'var(--t-s)', 'T': 'var(--t-t)', ':': 'var(--t-d)'};
  const cam = () => { const t = ang * Math.PI / 180; return [[sz * Math.cos(t), -sz * Math.sin(t), 320 - sz * (7.5 * Math.cos(t) - 4.5 * Math.sin(t))], [sz * Math.sin(t), sz * Math.cos(t), 165 - sz * (7.5 * Math.sin(t) + 4.5 * Math.cos(t))], [0, 0, 1]]; };
  function inv(M){ const d = M[0][0] * M[1][1] - M[0][1] * M[1][0]; const a = M[1][1] / d, b = -M[0][1] / d, c = -M[1][0] / d, e = M[0][0] / d; return [[a, b, -(a * M[0][2] + b * M[1][2])], [c, e, -(c * M[0][2] + e * M[1][2])], [0, 0, 1]]; }
  function draw(){
    const C = cam();
    let h = '';
    for (let y = 0; y < 10; y++) for (let x = 0; x < 16; x++) {
      const pts = [[x - .5, y - .5], [x + .5, y - .5], [x + .5, y + .5], [x - .5, y + .5]].map(p => mat3vec(C, [p[0], p[1], 1]));
      const on = hit && hit[0] === x && hit[1] === y;
      h += '<polygon points="' + pts.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' ') + '" fill="' + COL[isleT(x, y)] + '" stroke="' + (on ? 'var(--red)' : 'var(--card)') + '" stroke-width="' + (on ? 3 : .6) + '"/>';
    }
    const me = mat3vec(C, [ME[0], ME[1], 1]); h += '<circle cx="' + me[0].toFixed(1) + '" cy="' + me[1].toFixed(1) + '" r="' + sz * .3 + '" fill="var(--t-p)"/>';
    svg.innerHTML = h;
  }
  svg.addEventListener('click', e => {
    const pt = svg.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY; const p = pt.matrixTransform(svg.getScreenCTM().inverse());
    const w = mat3vec(inv(cam()), [p.x, p.y, 1]), c = [Math.round(w[0]), Math.round(w[1])];
    hit = c[0] >= 0 && c[0] < 16 && c[1] >= 0 && c[1] < 10 ? c : null; draw();
    const C = cam(), det = C[0][0] * C[1][1] - C[0][1] * C[1][0];
    say.innerHTML = '你点了像素 (' + p.x.toFixed(0) + ', ' + p.y.toFixed(0) + ')。逆矩阵算回地图坐标 (' + w[0].toFixed(2) + ', ' + w[1].toFixed(2) + ')，四舍五入是第 (' + c + ') 格' + (hit ? '（' + ({'~': '水', '.': '草', '#': '石', 'T': '树', ':': '沙'})[isleT(...c)] + '）' : '，在地图外面') + '。摄像机矩阵的行列式 ' + det.toFixed(0) + ' = ' + sz + '²：每格的面积放大了这么多倍。';
  });
  slider('pkA', v => v + '°', v => { ang = v; hit = null; draw(); });
  slider('pkS', v => v + ' 像素', v => { sz = v; hit = null; draw(); });
});
