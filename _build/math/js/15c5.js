/* ---------- 第五章：关系的三样性质、合成顺序 ---------- */
function arrowDefs(id, col){ return '<defs><marker id="' + id + '" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="' + col + '"/></marker></defs>'; }
dev('#relFig', fig => {
  const mat = $('[data-k="mat"]', fig), svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const PRE = [
    {t: '同奇偶', L: ['1', '2', '3', '4', '5'], f: (a, b) => (a - b) % 2 === 0},
    {t: '比……大', L: ['1', '2', '3', '4', '5'], f: (a, b) => a > b},
    {t: '整除', L: ['1', '2', '3', '4', '6'], f: (a, b) => b % a === 0},
    {t: '挨着（一排五格）', L: ['1', '2', '3', '4', '5'], f: (a, b) => Math.abs(a - b) === 1},
    {t: '空的，自己点', L: ['甲', '乙', '丙', '丁', '戊'], f: () => false}
  ];
  const N = 5; let L = [], M = [], added = null;
  function load(k){ const P = PRE[k]; L = P.L; const v = L.map(x => +x || 0); M = v.map(a => v.map(b => P.f(a, b))); added = null; draw(); }
  btnRow($('[data-k="pre"]', fig), PRE.map(p => p.t), 0, load);
  const props = () => {
    const r = {}, bad = {};
    for (let i = 0; i < N; i++) if (!M[i][i]) { bad.ref = bad.ref || '(' + L[i] + ', ' + L[i] + ') 不在里面'; }
    for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
      if (M[i][j] && !M[j][i]) bad.sym = bad.sym || '有 (' + L[i] + ', ' + L[j] + ')，没有 (' + L[j] + ', ' + L[i] + ')';
      if (i !== j && M[i][j] && M[j][i]) bad.anti = bad.anti || '(' + L[i] + ', ' + L[j] + ') 和 (' + L[j] + ', ' + L[i] + ') 都在';
      for (let k = 0; k < N; k++) if (M[i][j] && M[j][k] && !M[i][k]) bad.tr = bad.tr || '有 (' + L[i] + ', ' + L[j] + ') 和 (' + L[j] + ', ' + L[k] + ')，没有 (' + L[i] + ', ' + L[k] + ')';
    }
    return bad;
  };
  function draw(){
    let h = '<table class="ttab"><tr><th></th>' + L.map(x => '<th>' + x + '</th>').join('') + '</tr>';
    for (let i = 0; i < N; i++) h += '<tr><th>' + L[i] + '</th>' + L.map((_, j) => '<td data-i="' + i + '" data-j="' + j + '" style="cursor:pointer;min-width:2em' + (added && added[0] === i && added[1] === j ? ';background:var(--hl)' : '') + '" class="' + (M[i][j] ? 't' : 'f') + '">' + (M[i][j] ? '✓' : '·') + '</td>').join('') + '</tr>';
    mat.innerHTML = h + '</table>';
    const P = L.map((_, i) => [150 + 95 * Math.sin(i * 2 * Math.PI / N), 128 - 95 * Math.cos(i * 2 * Math.PI / N)]);
    let g = arrowDefs('relArr', 'var(--main)');
    for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) if (M[i][j]) {
      const hi = added && added[0] === i && added[1] === j, col = hi ? 'var(--red)' : 'var(--main)';
      if (i === j) { const [x, y] = P[i], dx = (x - 150) / 95, dy = (y - 128) / 95; g += '<circle cx="' + (x + dx * 24).toFixed(1) + '" cy="' + (y + dy * 24).toFixed(1) + '" r="10" fill="none" stroke="' + col + '" stroke-width="1.6"/>'; continue; }
      const [x1, y1] = P[i], [x2, y2] = P[j], d = Math.hypot(x2 - x1, y2 - y1), ux = (x2 - x1) / d, uy = (y2 - y1) / d, off = M[j][i] ? 4 : 0;
      g += '<line x1="' + (x1 + ux * 18 - uy * off).toFixed(1) + '" y1="' + (y1 + uy * 18 + ux * off).toFixed(1) + '" x2="' + (x2 - ux * 18 - uy * off).toFixed(1) + '" y2="' + (y2 - uy * 18 + ux * off).toFixed(1) + '" stroke="' + col + '" stroke-width="' + (hi ? 2.6 : 1.6) + '" marker-end="url(#relArr)"/>';
    }
    P.forEach((p, i) => { g += '<circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="15" fill="var(--card)" stroke="var(--ink-2)"/>' + txt(p[0], p[1] + 5, L[i], {s: 14, w: true}); });
    svg.innerHTML = g;
    const b = props(), yes = x => x ? '✗' : '✓';
    kv(kvb, [['自反', yes(b.ref)], ['对称', yes(b.sym)], ['反对称', yes(b.anti)], ['传递', yes(b.tr)], ['有几对', M.flat().filter(Boolean).length]]);
    const eq = !b.ref && !b.sym && !b.tr, po = !b.ref && !b.anti && !b.tr;
    say.innerHTML = (eq ? '<b>是等价关系</b>：自反、对称、传递都有。' : po ? '<b>是偏序</b>：自反、反对称、传递。' : '') +
      ['ref', 'sym', 'tr'].filter(k => b[k]).map(k => ({ref: '不自反', sym: '不对称', tr: '不传递'})[k] + '：' + b[k] + '。').join(' ');
  }
  mat.addEventListener('click', e => { const td = e.target.closest('td[data-i]'); if (!td) return; const i = +td.dataset.i, j = +td.dataset.j; M[i][j] = !M[i][j]; added = null; draw(); });
  fig.addEventListener('click', e => {
    const x = e.target.closest('[data-x]'); if (!x) return;
    if (x.dataset.x === 'clr') { M = M.map(r => r.map(() => false)); added = null; draw(); return; }
    for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) for (let k = 0; k < N; k++) if (M[i][j] && M[j][k] && !M[i][k]) { M[i][k] = true; added = [i, k]; draw(); say.innerHTML = '补上 (' + L[i] + ', ' + L[k] + ')：因为有 (' + L[i] + ', ' + L[j] + ') 和 (' + L[j] + ', ' + L[k] + ')。再点继续补。 ' + say.innerHTML; return; }
    added = null; draw(); say.innerHTML = '已经是传递的了，不用再补。这就是<b>传递闭包</b>：包含原来那些箭头的、最小的传递关系。 ' + say.innerHTML;
  });
  load(0);
});
dev('#craftFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const IT = ['木头', '石头', '煤', '木板', '木棍', '工作台', '火把', '木镐', '石镐'];
  const POS = [[110, 245], [330, 245], [550, 245], [110, 170], [200, 95], [60, 95], [450, 30], [200, 30], [330, 30]];
  const NEED = [[3, 0], [4, 3], [5, 3], [7, 4], [7, 3], [7, 5], [8, 4], [8, 1], [8, 5], [6, 4], [6, 2]];
  const req = i => NEED.filter(e => e[0] === i).map(e => e[1]);
  const clo = IT.map((_, i) => { const s = new Set(), st = [i]; while (st.length) { const x = st.pop(); req(x).forEach(y => { if (!s.has(y)) { s.add(y); st.push(y); } }); } return s; });
  const hasse = NEED.filter(([a, b]) => !req(a).some(c => c !== b && clo[c].has(b)));
  let built = [], showAll = false;
  function draw(){
    let h = arrowDefs('crArr', 'var(--ink-3)');
    if (showAll) IT.forEach((_, a) => clo[a].forEach(b => { if (!hasse.some(e => e[0] === a && e[1] === b)) h += '<line x1="' + POS[a][0] + '" y1="' + (POS[a][1] + 14) + '" x2="' + POS[b][0] + '" y2="' + (POS[b][1] - 14) + '" stroke="var(--red)" stroke-dasharray="4 4" stroke-width="1.2" opacity=".7"/>'; }));
    hasse.forEach(([a, b]) => { h += '<line x1="' + POS[a][0] + '" y1="' + (POS[a][1] + 14) + '" x2="' + POS[b][0] + '" y2="' + (POS[b][1] - 16) + '" stroke="var(--ink-3)" stroke-width="1.6" marker-end="url(#crArr)"/>'; });
    IT.forEach((nm, i) => {
      const done = built.includes(i), can = !done && req(i).every(r => built.includes(r)), [x, y] = POS[i];
      h += '<g data-i="' + i + '" style="cursor:' + (can ? 'pointer' : 'default') + '"><rect x="' + (x - 40) + '" y="' + (y - 14) + '" width="80" height="28" rx="6" fill="' + (done ? 'var(--ter)' : can ? 'var(--card)' : 'var(--paper-2)') + '" stroke="' + (can ? 'var(--main)' : 'var(--rule)') + '" stroke-width="' + (can ? 2 : 1) + '"/>' + txt(x, y + 5, (done ? (built.indexOf(i) + 1) + '. ' : '') + nm, {s: 13, c: done ? 'var(--paper)' : can ? 'var(--ink)' : 'var(--ink-3)', halo: false}) + '</g>';
    });
    svg.innerHTML = h;
    const nAll = IT.reduce((s, _, i) => s + clo[i].size, 0);
    say.innerHTML = (built.length === IT.length ? '<b>全造出来了！</b>你的顺序：' + built.map(i => IT[i]).join(' → ') + '。这就是一个拓扑排序。' : built.length ? '已经造了：' + built.map(i => IT[i]).join(' → ') + '。亮框的现在能造。' : '亮框的现在就能造：它们什么都不用。') +
      (showAll ? '　红色虚线是“间接要用”：全部箭头一共 ' + nAll + ' 条，哈斯图只画了 ' + hasse.length + ' 条。' : '');
  }
  svg.addEventListener('click', e => { const g = e.target.closest('g[data-i]'); if (!g) return; const i = +g.dataset.i; if (built.includes(i) || !req(i).every(r => built.includes(r))) return; built.push(i); draw(); });
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'all') { showAll = !showAll; b.classList.toggle('on', showAll); }
    if (b.dataset.x === 'reset') built = [];
    if (b.dataset.x === 'auto') { built = []; while (built.length < IT.length) { const i = IT.findIndex((_, k) => !built.includes(k) && req(k).every(r => built.includes(r))); built.push(i); } }
    draw();
  });
  draw();
});
