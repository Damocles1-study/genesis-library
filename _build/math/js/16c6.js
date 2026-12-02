/* ---------- 第六章：函数机器、希尔伯特旅馆 ---------- */
dev('#funFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const PRE = [{t: '5 个人 → 4 个季节', L: ['甲', '乙', '丙', '丁', '戊'], R: ['春', '夏', '秋', '冬']},
    {t: '4 个人 → 4 把椅子', L: ['甲', '乙', '丙', '丁'], R: ['1 号', '2 号', '3 号', '4 号']},
    {t: '3 个格子 → 5 个编号', L: ['(0,0)', '(1,0)', '(0,1)'], R: ['0', '1', '2', '3', '16']}];
  let P = PRE[0], E = [], pick = -1;
  btnRow($('[data-k="pre"]', fig), PRE.map(p => p.t), 0, i => { P = PRE[i]; E = []; pick = -1; draw(); });
  const ly = (n, i) => 30 + (i + .5) * 200 / n;
  function draw(){
    let h = arrowDefs('fnArr', 'var(--main)');
    E.forEach(([a, b]) => { h += '<line x1="190" y1="' + ly(P.L.length, a) + '" x2="440" y2="' + ly(P.R.length, b) + '" stroke="var(--main)" stroke-width="2" marker-end="url(#fnArr)"/>'; });
    P.L.forEach((nm, i) => { h += '<g data-l="' + i + '" style="cursor:pointer"><rect x="90" y="' + (ly(P.L.length, i) - 15) + '" width="96" height="30" rx="15" fill="' + (pick === i ? 'var(--hl)' : 'var(--card)') + '" stroke="var(--ter)" stroke-width="' + (pick === i ? 2.5 : 1.4) + '"/>' + txt(138, ly(P.L.length, i) + 5, nm, {s: 14, halo: false}) + '</g>'; });
    P.R.forEach((nm, i) => { const used = E.some(e => e[1] === i); h += '<g data-r="' + i + '" style="cursor:pointer"><rect x="450" y="' + (ly(P.R.length, i) - 15) + '" width="96" height="30" rx="15" fill="' + (used ? 'var(--card)' : 'var(--paper-2)') + '" stroke="var(--l2)" stroke-width="1.4"/>' + txt(498, ly(P.R.length, i) + 5, nm, {s: 14, halo: false}) + '</g>'; });
    h += txt(138, 18, '定义域', {s: 12, c: 'var(--ink-3)'}) + txt(498, 18, '陪域', {s: 12, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    const out = P.L.map((_, i) => E.filter(e => e[0] === i).map(e => e[1]));
    const isF = out.every(o => o.length === 1);
    const hits = P.R.map((_, j) => E.filter(e => e[1] === j).length);
    const inj = isF && hits.every(c => c <= 1), sur = isF && hits.every(c => c >= 1);
    kv(kvb, [['是函数吗', isF ? '✓' : '✗'], ['不撞车（单射）', isF ? (inj ? '✓' : '✗') : '—'], ['都用上（满射）', isF ? (sur ? '✓' : '✗') : '—'], ['一一对应（双射）', isF ? (inj && sur ? '✓' : '✗') : '—']]);
    if (!isF) { const z = out.findIndex(o => o.length === 0), m = out.findIndex(o => o.length > 1); say.innerHTML = m >= 0 ? '<b>' + P.L[m] + '</b> 连出了 ' + out[m].length + ' 条箭头：函数要求恰好一条。' : '<b>' + P.L[z] + '</b> 还没有箭头：每一个都要连出恰好一条。（先点左边，再点右边。）'; return; }
    const col = hits.findIndex(c => c > 1), un = hits.findIndex(c => c === 0);
    say.innerHTML = (inj && sur ? '<b>一一对应！</b>左右配成了一对一对，可以倒着用。' : (!inj ? P.R[col] + ' 被打到了 ' + hits[col] + ' 次：撞车了。' : '') + (!sur ? ' ' + P.R[un] + ' 没被用上。' : '')) +
      (P.L.length > P.R.length ? ' 左边 ' + P.L.length + ' 个、右边只有 ' + P.R.length + ' 个，怎样连都会撞车：这叫鸽笼原理（第九章）。' : P.L.length < P.R.length ? ' 左边比右边少，怎样连也用不完右边。' : '');
  }
  svg.addEventListener('click', e => {
    const l = e.target.closest('g[data-l]'), r = e.target.closest('g[data-r]');
    if (l) { pick = +l.dataset.l; draw(); return; }
    if (r && pick >= 0) { const b = +r.dataset.r, k = E.findIndex(x => x[0] === pick && x[1] === b); if (k >= 0) E.splice(k, 1); else E.push([pick, b]); pick = -1; draw(); }
  });
  draw();
});
dev('#hotelFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let mode = 0, moved = false, rows = [];
  const rnd = rng(11);
  btnRow($('[data-k="mode"]', fig), ['来了一位客人', '来了一辆大巴（无穷多人）', '对角线：住不下的客人'], 0, i => { mode = i; moved = false; if (i === 2) rows = Array.from({length: 7}, () => Array.from({length: 10}, () => rnd() < .5 ? 1 : 0)); draw(); });
  const RX = i => 18 + i * 51;
  function room(i, who, col){ return '<rect x="' + RX(i) + '" y="120" width="46" height="60" rx="4" fill="var(--card)" stroke="var(--rule)"/>' + txt(RX(i) + 23, 196, (i + 1) + ' 号', {s: 11, c: 'var(--ink-3)'}) + (who ? '<circle cx="' + (RX(i) + 23) + '" cy="150" r="17" fill="' + col + '"/>' + txt(RX(i) + 23, 155, who, {s: 12, c: 'var(--paper)', halo: false}) : ''); }
  function draw(){
    let h = arrowDefs('htArr', 'var(--ter)');
    if (mode < 2) {
      for (let i = 0; i < 12; i++) {
        let who = '', col = 'var(--main)';
        if (!moved) who = '客' + (i + 1);
        else if (mode === 0) { who = i === 0 ? '新' : '客' + i; col = i === 0 ? 'var(--ter)' : 'var(--main)'; }
        else { if ((i + 1) % 2 === 0) who = '客' + (i + 1) / 2; else { who = '车' + (i + 2) / 2; col = 'var(--ter)'; } }
        h += room(i, who, col);
      }
      h += txt(630, 155, '…', {s: 20, a: 'end'});
      if (moved) for (let n = 1; n <= (mode === 0 ? 11 : 6); n++) { const to = mode === 0 ? n + 1 : 2 * n, x1 = RX(n - 1) + 23, x2 = RX(to - 1) + 23, top = 110 - Math.min(80, (x2 - x1) * .35); h += '<path d="M' + x1 + ' 116 Q' + ((x1 + x2) / 2) + ' ' + top + ' ' + x2 + ' 116" fill="none" stroke="var(--ter)" stroke-width="1.5" marker-end="url(#htArr)"/>'; }
      svg.innerHTML = h;
      say.innerHTML = !moved ? '旅馆全住满了：每一间房都有客人，后面还有无穷多间，也都住满了。' : mode === 0 ? '每位客人从 n 号搬到 n + 1 号。没有人没地方住（房间没有尽头），1 号空出来给新客人。' :
        '每位客人从 n 号搬到 2n 号，全住进了双号房。单号房 1、3、5……全空了，大巴上的第 k 位客人住 2k − 1 号。双号和全部房号一样多！';
    } else {
      const S = 24, X0 = 120, Y0 = 26;
      rows.forEach((r, i) => { h += txt(X0 - 12, Y0 + i * S + 16, (i + 1) + ' 号房', {a: 'end', s: 12}); r.forEach((b, j) => { const dg = i === j; h += '<rect x="' + (X0 + j * S) + '" y="' + (Y0 + i * S) + '" width="' + (S - 2) + '" height="' + (S - 2) + '" rx="3" fill="' + (dg ? 'var(--hl)' : 'var(--card)') + '" stroke="' + (dg ? 'var(--main)' : 'var(--rule)') + '"/>' + txt(X0 + j * S + 11, Y0 + i * S + 16, b, {s: 13, mono: true, halo: false}); }); h += txt(X0 + 10 * S + 6, Y0 + i * S + 16, '…', {a: 'start', s: 13}); });
      h += txt(X0 + 5 * S, Y0 + 7 * S + 14, '……下面还有无穷多间房', {s: 12, c: 'var(--ink-3)'});
      if (moved) { const y = Y0 + 7 * S + 24; h += txt(X0 - 12, y + 16, '捣蛋串', {a: 'end', s: 12, w: true, c: 'var(--red)'}); for (let j = 0; j < 10; j++) { const b = j < 7 ? 1 - rows[j][j] : (rnd() < .5 ? 1 : 0); h += '<rect x="' + (X0 + j * S) + '" y="' + y + '" width="' + (S - 2) + '" height="' + (S - 2) + '" rx="3" fill="var(--card)" stroke="var(--red)" stroke-width="' + (j < 7 ? 2 : 1) + '"/>' + txt(X0 + j * S + 11, y + 16, b, {s: 13, mono: true, w: true, halo: false}); } }
      svg.innerHTML = h;
      say.innerHTML = !moved ? '每位客人帽子上写着一串无穷长的 0 和 1。假设经理已经把它们排好了。黄色是“对角线”：第 1 间房的第 1 位，第 2 间房的第 2 位……' :
        '捣蛋串的第 k 位和 k 号房那串的第 k 位相反（红粗框）。它和 1 号房不同（第 1 位不同），和 2 号房不同（第 2 位不同）……和每一间房都不同，所以它没有房间。怎样排都会漏掉人：0/1 串比房间<b>多</b>。';
    }
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; moved = b.dataset.x === 'go'; draw(); });
  draw();
});
