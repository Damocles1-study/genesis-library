/* ---------- 第十九章 · 代价和连接顺序 ---------- */
const GAME_SCORES = [27, 25, 26, 33, 26, 32, 16, 32, 30, 27, 41, 34, 29, 39, 26, 32, 36, 34, 29, 25, 26, 28, 21, 28, 32, 29, 31, 31, 27, 32, 26, 31, 30, 19, 32, 25, 30, 34, 27, 22, 22, 29, 40, 32, 36, 39, 33, 37, 41, 28, 29, 31, 27, 31, 31, 25, 22, 28, 34, 24, 34, 31, 24, 32, 29, 23, 25, 35, 26, 29, 29, 30, 40, 38, 26, 25, 28, 27, 29, 38, 18, 22, 23, 32, 38, 24, 37, 25, 26, 29, 32, 33, 28, 33, 29, 37, 27, 23, 32, 35, 40];   // 主线 games 里每个得分（0—100）各有几局，第二十章也用
dev('#histFig', box => {
  const COLS = [
    {k: 'games.score', t: '得分（差不多均匀）', lo: 0, c: GAME_SCORES, x0: 95, op0: 2},
    {k: 'games.player', t: '玩家（不太均匀）', lo: 1, c: [747, 747, 749, 378, 379], x0: 1, op0: 0},
    {k: 'digs.item', t: '挖到什么（很不均匀）', lo: 1, c: [2204, 1527, 773, 0, 0, 0, 0, 750, 0, 746], x0: 2, op0: 1},
  ];
  const OPS = ['= x', '≤ x', '≥ x'];
  let ci = 0, op = 2, x = 95, S;
  const stats = col => {
    const v = []; col.c.forEach((n, j) => { for (let k = 0; k < n; k++) v.push(col.lo + j); });
    const n = v.length, lo = v[0], hi = v[n - 1], B = 10, w = (hi - lo + 1) / B;
    const width = new Array(B).fill(0); v.forEach(t => width[Math.min(B - 1, Math.floor((t - lo) / w))]++);
    const depth = []; for (let j = 0; j < B; j++) depth.push(v[Math.min(n - 1, Math.floor(n * j / B))]); depth.push(hi);
    return {n, lo, hi, w, width, depth, V: col.c.filter(t => t > 0).length};
  };
  const rng = (a, b, how) => {
    a = Math.max(a, S.lo); b = Math.min(b, S.hi); if (a > b) return 0;
    if (how === 'u') return (b - a + 1) / (S.hi - S.lo + 1);
    if (how === 'w') { let t = 0; S.width.forEach((cnt, j) => { const x0 = S.lo + j * S.w, x1 = S.lo + (j + 1) * S.w; t += cnt * Math.max(0, Math.min(b + 1, x1) - Math.max(a, x0)) / S.w; }); return t / S.n; }
    const d = S.depth; let t = 0;
    for (let j = 0; j < d.length - 1; j++) { let x0 = d[j], x1 = d[j + 1] + (j === d.length - 2 ? 1 : 0); if (x1 <= x0) x1 = x0 + 1; t += Math.max(0, Math.min(b + 1, x1) - Math.max(a, x0)) / (x1 - x0) / (d.length - 1); }
    return t;
  };
  const range = () => op === 0 ? [x, x] : op === 1 ? [S.lo, x] : [x, S.hi];
  const draw = () => {
    if (!S) return;
    const col = COLS[ci], [a, b] = range(), m = col.c.length, mx = Math.max(...col.c);
    const real = col.c.reduce((s, n, j) => s + (col.lo + j >= a && col.lo + j <= b ? n : 0), 0);
    const eu = op === 0 ? S.n / S.V : rng(a, b, 'u') * S.n, ew = rng(a, b, 'w') * S.n, ed = rng(a, b, 'd') * S.n;
    const W = 560, X0 = 30, H = 112, bw = W / m;
    let h = '';
    col.c.forEach((n, j) => { const v = col.lo + j, hh = n / mx * H; h += '<rect x="' + (X0 + j * bw + bw * 0.08) + '" y="' + (10 + H - hh) + '" width="' + Math.max(1, bw * 0.84) + '" height="' + hh + '" fill="' + (v >= a && v <= b ? 'var(--main)' : 'var(--ink-3)') + '" opacity="' + (v >= a && v <= b ? 0.9 : 0.35) + '"/>'; });
    let pts = ''; col.c.forEach((n, j) => { const v = col.lo + j, e = rng(v, v, 'w') * S.n, y = 10 + H - Math.min(e, mx * 1.2) / mx * H; pts += (X0 + j * bw) + ',' + y + ' ' + (X0 + (j + 1) * bw) + ',' + y + ' '; });
    h += '<polyline points="' + pts + '" fill="none" stroke="var(--ter)" stroke-width="2" stroke-dasharray="5 4"/>';
    h += '<line x1="' + X0 + '" y1="' + (10 + H) + '" x2="' + (X0 + W) + '" y2="' + (10 + H) + '" stroke="var(--rule)"/>';
    const lab = m > 20 ? [0, 25, 50, 75, 100] : col.c.map((_, j) => col.lo + j);
    lab.forEach(v => { h += txt(X0 + (v - col.lo + 0.5) * bw, 140, v, {s: 11, c: 'var(--ink-2)'}); });
    $('[data-k="svg"]', box).innerHTML = h;
    const f = v => Math.round(v).toLocaleString(), ratio = e => real ? (e / real >= 1 ? '× ' + (e / real).toFixed(2) : '÷ ' + (real / Math.max(e, 0.5)).toFixed(2)) : '';
    kv($('[data-k="kv"]', box), [['实际', f(real) + ' 行'], ['只看最值（均匀）', f(eu) + ' 行 ' + ratio(eu)], ['等宽直方图', f(ew) + ' 行 ' + ratio(ew)], ['等深直方图', f(ed) + ' 行 ' + ratio(ed)]]);
    $('.say', box).innerHTML = [
      '得分在 0—100 之间差不多均匀，三种估法都不差。直方图在这种列上帮不了多少忙。',
      '玩家只有 5 种，1、2、3 号各约四分之一，4、5 号少一半。“只看最值”按 1/5 估，总是 600；等宽直方图一个值一段，估得准；等深直方图每段 300 行，分界都挤在 1、2、3 上，反而会估偏。',
      '挖到的东西大多是木头（1）和石头（2），中间 4—7、9 根本没有。“只看最值”以为 1—10 处处一样多，估 x ≤ 2 只有两成，实际六成多；等宽直方图每段正好一个值，估得一点不差。',
    ][ci];
  };
  const setCol = i => { ci = i; S = stats(COLS[i]); const r = $('#hsX'); r.min = S.lo; r.max = S.hi; r.value = COLS[i].x0; x = COLS[i].x0; op = COLS[i].op0; $$('[data-k="op"] button', box).forEach((b2, k) => b2.classList.toggle('on', k === op)); r.dispatchEvent(new Event('input')); };
  btnRow($('[data-k="col"]', box), COLS.map(c => c.t), 0, setCol);
  btnRow($('[data-k="op"]', box), OPS, op, k => { op = k; draw(); });
  slider('hsX', v => { x = v; return 'x = ' + v; }, draw);
  setCol(0);
});

dev('#orderFig', box => {
  const NAME = {p: 'players(小格)', g: 'games', d: 'digs', i: 'items(煤)'};
  const D = {"pgdi":[[600,1200,120],[747,1517,182],[0,0,0]],"pgid":[[600,600,120],[747,747,182],[0,1,0]],"pdgi":[[6000,1200,120],[6000,1517,182],[1,0,0]],"pdig":[[6000,600,120],[6000,773,182],[1,0,0]],"pigd":[[1,600,120],[1,747,182],[1,0,0]],"pidg":[[1,600,120],[1,773,182],[1,0,0]],"gpdi":[[600,1200,120],[747,1517,182],[0,0,0]],"gpid":[[600,600,120],[747,747,182],[0,1,0]],"gdpi":[[6000,1200,120],[6000,1517,182],[0,0,0]],"gdip":[[6000,600,120],[6000,773,182],[0,0,0]],"gipd":[[3000,600,120],[3000,747,182],[1,0,0]],"gidp":[[3000,600,120],[3000,773,182],[1,0,0]],"dpgi":[[6000,1200,120],[6000,1517,182],[1,0,0]],"dpig":[[6000,600,120],[6000,773,182],[1,0,0]],"dgpi":[[6000,1200,120],[6000,1517,182],[0,0,0]],"dgip":[[6000,600,120],[6000,773,182],[0,0,0]],"dipg":[[600,600,120],[773,773,182],[0,1,0]],"digp":[[600,600,120],[773,773,182],[0,0,0]],"ipgd":[[1,600,120],[1,747,182],[1,0,0]],"ipdg":[[1,600,120],[1,773,182],[1,0,0]],"igpd":[[3000,600,120],[3000,747,182],[1,0,0]],"igdp":[[3000,600,120],[3000,773,182],[1,0,0]],"idpg":[[600,600,120],[773,773,182],[0,1,0]],"idgp":[[600,600,120],[773,773,182],[0,0,0]]};
  const sum = a => a.reduce((s, x) => s + x, 0);
  const noX = Object.keys(D).filter(k => !D[k][2].some(Boolean));
  const bestNoX = noX.reduce((a, b) => sum(D[b][0]) < sum(D[a][0]) ? b : a);
  const bestAll = Object.keys(D).reduce((a, b) => sum(D[b][1]) < sum(D[a][1]) ? b : a);
  let seq = [];
  const draw = () => {
    $('[data-k="tabs"]', box).innerHTML = 'pgdi'.split('').map(t => '<button class="btn' + (seq.includes(t) ? ' on' : '') + '" data-t="' + t + '"' + (seq.includes(t) ? ' disabled' : '') + '>' + NAME[t] + '</button>').join('') + '<button class="btn" data-t="reset">重排</button>';
    $('[data-k="seq"]', box).innerHTML = seq.length ? seq.map((t, k) => (k ? '<span class="dim">⋈</span>' : '') + '<span class="on">' + NAME[t] + '</span>').join('') : '<span class="dim">还没排。点上面的表。</span>';
    if (seq.length < 4) { kv($('[data-k="kv"]', box), [['已经排了', seq.length + ' / 4 张']]); $('.say', box).innerHTML = seq.length ? '接着点下一张。' : '提示：每一步出来的行数越少，后面就越省事。'; return; }
    const key = seq.join(''), [es, ac, cr] = D[key];
    kv($('[data-k="kv"]', box), [['估的代价', sum(es).toLocaleString()], ['实际代价', sum(ac).toLocaleString()], ['每一步估的行数', es.join(' → ')], ['每一步实际行数', ac.join(' → ')]]);
    const cx = cr.map((c, k) => c ? '第 ' + (k + 1) + ' 步' : '').filter(Boolean);
    $('.say', box).innerHTML = (cx.length ? cx.join('、') + '没有条件能把新表和已有的连起来，只好<b>做积</b>。' : '这个顺序不用做积。') +
      ' 主线的优化器只看不做积的 8 种，它挑的是 ' + bestNoX.split('').map(t => NAME[t]).join(' ⋈ ') + '（估 ' + sum(D[bestNoX][0]) + '，实际 ' + sum(D[bestNoX][1]) + '）。' +
      ' 可 24 种里实际最省的是 ' + bestAll.split('').map(t => NAME[t]).join(' ⋈ ') + '（实际 ' + sum(D[bestAll][1]) + '）：小格和煤都只有 1 行，先把它们做积也只有 1 行。“不做积”这条省事的规矩，偶尔会错过更好的顺序。';
  };
  box.addEventListener('click', e => {
    const b = e.target.closest('[data-t]'); if (!b) return;
    if (b.dataset.t === 'reset') seq = []; else if (seq.length < 4 && !seq.includes(b.dataset.t)) seq.push(b.dataset.t);
    draw();
  });
  draw();
});
