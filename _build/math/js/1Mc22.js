/* ---------- 第二十二章：箭头接龙、团团的视线 ---------- */
/* 和主线第 22 步同一套规则：前方 90° 以内、8 格以内、连线上没有树和石头 */
function seesJ(t, f, g){
  const d = [g[0] - t[0], g[1] - t[1]], n = Math.hypot(d[0], d[1]);
  if (!n) return true;
  if (n > 8) return false;
  const c = (d[0] * f[0] + d[1] * f[1]) / (n * Math.hypot(f[0], f[1]));
  if (Math.acos(Math.max(-1, Math.min(1, c))) * 180 / Math.PI > 45) return false;
  const k = Math.floor(Math.max(Math.abs(d[0]), Math.abs(d[1])) * 4) + 1;
  for (let i = 1; i < k; i++) { const x = Math.round(t[0] + d[0] * i / k), y = Math.round(t[1] + d[1] * i / k); if (!(x === t[0] && y === t[1]) && !(x === g[0] && y === g[1]) && 'T#'.includes(isleT(x, y))) return false; }
  return true;
}
dev('#vecFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  let A = [3, 2], B = [1, -4], drag = null;
  const S = 32, O = [200, 160], P = v => [O[0] + v[0] * S, O[1] - v[1] * S];
  function arrow(from, to, col, w, id){ const [x1, y1] = P(from), [x2, y2] = P(to); return '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" stroke="' + col + '" stroke-width="' + w + '" marker-end="url(#vec' + id + ')"/>'; }
  function draw(){
    let h = arrowDefs('vecA', 'var(--red)') + arrowDefs('vecB', 'var(--ter)') + arrowDefs('vecC', 'var(--l3)');
    for (let x = -6; x <= 13; x++) h += '<line x1="' + P([x, 0])[0] + '" x2="' + P([x, 0])[0] + '" y1="0" y2="320" stroke="var(--rule)" stroke-width="' + (x ? .5 : 1.2) + '"/>';
    for (let y = -5; y <= 5; y++) h += '<line x1="0" x2="640" y1="' + P([0, y])[1] + '" y2="' + P([0, y])[1] + '" stroke="var(--rule)" stroke-width="' + (y ? .5 : 1.2) + '"/>';
    const C = [A[0] + B[0], A[1] + B[1]];
    h += arrow(A, C, 'var(--ter)', 2, 'B').replace('stroke-width="2"', 'stroke-width="2" stroke-dasharray="5 4"');
    h += arrow([0, 0], C, 'var(--l3)', 3, 'C') + arrow([0, 0], A, 'var(--red)', 3, 'A') + arrow([0, 0], B, 'var(--ter)', 3, 'B');
    [[A, 'var(--red)', 'a'], [B, 'var(--ter)', 'b']].forEach(([v, c, n]) => { const [x, y] = P(v); h += '<circle cx="' + x + '" cy="' + y + '" r="9" fill="' + c + '" opacity=".35" data-h="' + n + '" style="cursor:grab"/>' + txt(x + 12, y - 8, n + ' (' + v.join(', ') + ')', {a: 'start', s: 12, w: true, c: c}); });
    const [cx, cy] = P(C); h += txt(cx + 10, cy + 14, 'a + b', {a: 'start', s: 12, c: 'var(--l3)'});
    svg.innerHTML = h;
    const dt = A[0] * B[0] + A[1] * B[1], la = Math.hypot(...A), lb = Math.hypot(...B), ang = la && lb ? Math.acos(Math.max(-1, Math.min(1, dt / (la * lb)))) * 180 / Math.PI : 0, cr = A[0] * B[1] - A[1] * B[0];
    kv(kvb, [['a + b', '(' + C.join(', ') + ')'], ['|a|', la.toFixed(2)], ['|b|', lb.toFixed(2)], ['点积 a·b', dt], ['夹角', ang.toFixed(1) + '°'], ['叉积 a×b', cr]]);
    say.innerHTML = dt > 0 ? '点积是正的：两个方向大致相同（夹角小于 90°）。' : dt < 0 ? '点积是负的：两个方向大致相反（夹角大于 90°）。' : '<b>点积是 0：两个箭头正好垂直！</b>';
    say.innerHTML += ' 叉积 ' + (cr > 0 ? '是正的：b 在 a 的左边（逆时针一侧）。' : cr < 0 ? '是负的：b 在 a 的右边。' : '是 0：两个箭头在一条直线上。') + '它的大小 ' + Math.abs(cr) + ' 就是两个箭头拼成的平行四边形的面积。';
  }
  const pos = e => { const pt = svg.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY; const p = pt.matrixTransform(svg.getScreenCTM().inverse()); return [Math.round((p.x - O[0]) / S), Math.round((O[1] - p.y) / S)]; };
  svg.addEventListener('pointerdown', e => { const h = e.target.closest('[data-h]'); if (!h) return; drag = h.dataset.h; svg.setPointerCapture(e.pointerId); });
  svg.addEventListener('pointermove', e => { if (!drag) return; const v = pos(e); v[0] = clamp(v[0], -6, 12); v[1] = clamp(v[1], -5, 5); if (drag === 'a') A = v; else B = v; draw(); });
  svg.addEventListener('pointerup', () => drag = null);
  draw();
});
dev('#sightFig', fig => {
  const map = $('[data-k="dir"]', fig).nextElementSibling, say = $('.say', fig), grid = isleGrid(ISLAND);
  const DIRS = [['↑ 北', [0, -1]], ['↗', [1, -1]], ['→ 东', [1, 0]], ['↘', [1, 1]], ['↓ 南', [0, 1]], ['↙', [-1, 1]], ['← 西', [-1, 0]], ['↖', [-1, -1]]];
  let t = [10, 3], f = [-1, 0];
  btnRow($('[data-k="dir"]', fig), DIRS.map(d => d[0]), 6, i => { f = DIRS[i][1]; draw(); });
  function draw(){
    let n = 0;
    isleDraw(map, grid, {px: ME[0], py: ME[1], mobs: [t], mark: (x, y) => { if (!'.:'.includes(isleT(x, y)) || (x === t[0] && y === t[1])) return ''; const s = seesJ(t, f, [x, y]); if (s) n++; return s ? 'hl' : ''; }, click: (x, y) => { if ('.:'.includes(isleT(x, y))) { t = [x, y]; draw(); } }});
    const d = [ME[0] - t[0], ME[1] - t[1]], dt = d[0] * f[0] + d[1] * f[1];
    say.innerHTML = '团团在 (' + t + ')，脸朝 (' + f + ')，能看见 ' + n + ' 格。指向你的箭头 (' + d + ')，和脸朝的方向点积 ' + dt + '：' + (seesJ(t, f, ME) ? '<b>它看见你了！</b>' : dt <= 0 ? '你在它背后或旁边，看不见。' : '你在它前面，可是' + (Math.hypot(...d) > 8 ? '太远了。' : '角度太偏或者被挡住了。'));
  }
  draw();
});
