/* ---------- 第十五章：连续分配 ---------- */
dev('#fitFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const N = 64, ALG = [['首次适应', 'first'], ['邻近适应', 'next'], ['最佳适应', 'best'], ['最坏适应', 'worst']];
  let alg = 0, S;
  btnRow($('[data-k="alg"]', fig), ALG.map(a => a[0]), 0, i => { alg = i; reset(); draw(); });
  const parse = () => ($('#ftS').value || '').split(/[,，]/).map(x => x.trim()).filter(Boolean).map(x => { const m = x.match(/^(-|−)?\s*([A-Za-z]\w*)\s*(\d+)?$/); return m ? {free: !!m[1], n: m[2], sz: +(m[3] || 0)} : null; }).filter(Boolean);
  function reset(){ S = {k: 0, blocks: [], rover: 0, msg: '内存一共 ' + N + ' 格，空着。', fails: []}; }
  const holes = () => { const h = []; let at = 0; S.blocks.slice().sort((a, b) => a.s - b.s).forEach(b => { if (b.s > at) h.push({s: at, z: b.s - at}); at = b.s + b.z; }); if (at < N) h.push({s: at, z: N - at}); return h; };
  function step(){
    const ev = parse(); if (S.k >= ev.length) return false;
    const e = ev[S.k++];
    if (e.free) { const i = S.blocks.findIndex(b => b.n === e.n); if (i >= 0) { S.blocks.splice(i, 1); S.msg = e.n + ' 走了，它那块和前后的空地合在一起。'; } else S.msg = '没有叫 ' + e.n + ' 的。'; return true; }
    const hs = holes().filter(h => h.z >= e.sz), a = ALG[alg][1];
    let h = null;
    if (hs.length) {
      if (a === 'best') h = hs.reduce((x, y) => y.z < x.z ? y : x);
      else if (a === 'worst') h = hs.reduce((x, y) => y.z > x.z ? y : x);
      else if (a === 'next') h = hs.find(x => x.s >= S.rover) || hs[0];
      else h = hs[0];
    }
    if (!h) { S.fails.push(e.n); const tot = holes().reduce((s, x) => s + x.z, 0); S.msg = '<b style="color:var(--red)">' + e.n + ' 要 ' + e.sz + ' 格，放不下！</b>空地加起来 ' + tot + ' 格' + (tot >= e.sz ? '，够，可是被切碎了。试试“紧凑”，再从这一步重来。' : '，本来就不够。'); return true; }
    S.blocks.push({n: e.n, s: h.s, z: e.sz}); S.rover = h.s + e.sz;
    S.msg = e.n + ' 要 ' + e.sz + ' 格：' + ALG[alg][0] + '挑了从第 ' + h.s + ' 格开始、有 ' + h.z + ' 格的那块空地' + (h.z > e.sz ? '，剩下 ' + (h.z - e.sz) + ' 格。' : '，正好。');
    return true;
  }
  function compact(){ let at = 0; S.blocks.sort((a, b) => a.s - b.s).forEach(b => { b.s = at; at += b.z; }); S.msg = '紧凑：大家挪到一头，空地合成一整块（' + (N - at) + ' 格）。'; if (S.fails.length) { S.k--; S.fails.pop(); S.msg += ' 刚才放不下的那件事，再做一次。'; } }
  function draw(){
    const X0 = 10, cw = 620 / N;
    let h = '<rect x="' + X0 + '" y="14" width="620" height="34" fill="var(--paper-2)" stroke="var(--rule)"/>';
    S.blocks.forEach(b => { const j = 'ABCDEFGHIJKLMNOP'.indexOf(b.n[0].toUpperCase()); h += '<rect x="' + (X0 + b.s * cw) + '" y="14" width="' + (b.z * cw - 1) + '" height="34" fill="' + JOBC[(j < 0 ? 0 : j) % JOBC.length] + '"/>' + txt(X0 + (b.s + b.z / 2) * cw, 36, b.n + ' ' + b.z, {s: 11, c: 'var(--paper)', halo: false}); });
    holes().forEach(x => { h += txt(X0 + (x.s + x.z / 2) * cw, 66, x.z, {s: 10.5, c: 'var(--ink-3)'}); });
    for (let x = 0; x <= N; x += 16) h += txt(X0 + x * cw, 84, x, {s: 10, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    const ev = parse();
    say.innerHTML = S.msg + (S.k < ev.length ? ' 下一件：' + (ev[S.k].free ? ev[S.k].n + ' 走' : ev[S.k].n + ' 要 ' + ev[S.k].sz + ' 格') + '。' : ' 事件做完了。') + (S.fails.length ? ' 放不下的：' + S.fails.join('、') + '。' : '');
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x; if (x === 'next') step(); if (x === 'all') while (step()); if (x === 'compact') compact(); if (x === 'reset') reset(); draw(); });
  $('#ftS').addEventListener('change', () => { reset(); draw(); });
  reset(); draw();
});
dev('#buddyFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const N = 16;
  let free, used, next, msg;
  function reset(){ free = {16: [0], 8: [], 4: [], 2: [], 1: []}; used = []; next = 0; msg = '一整块 16 页，空着。'; }
  function alloc(n){
    let k = 1; while (k < n) k *= 2;
    let s = k; while (s <= N && !free[s].length) s *= 2;
    if (s > N) { msg = '<b style="color:var(--red)">要 ' + n + ' 页（取整成 ' + k + ' 页），没有够大的空闲块了。</b>'; return; }
    const at = free[s].sort((a, b) => a - b).shift(), steps = [];
    while (s > k) { s /= 2; free[s].push(at + s); steps.push('把 ' + (s * 2) + ' 页的块劈成两个 ' + s + ' 页，后一半挂起来'); }
    const name = 'ABCDEFGHIJKL'[next++ % 12];
    used.push({n: name, s: at, z: k, want: n});
    msg = name + ' 要 ' + n + ' 页 → 取整成 ' + k + ' 页。' + (steps.length ? steps.join('；') + '。' : '') + '给它第 ' + at + '—' + (at + k - 1) + ' 页' + (k > n ? '（浪费 ' + (k - n) + ' 页：内部碎片）' : '') + '。';
  }
  function release(i){
    const b = used.splice(i, 1)[0]; let at = b.s, z = b.z; const steps = [];
    while (z < N) { const bud = at ^ z, j = free[z].indexOf(bud); if (j < 0) break; free[z].splice(j, 1); steps.push('伙伴 ' + bud + '—' + (bud + z - 1) + ' 也空着，合成 ' + (2 * z) + ' 页'); at = Math.min(at, bud); z *= 2; }
    free[z].push(at);
    msg = b.n + ' 还回第 ' + b.s + '—' + (b.s + b.z - 1) + ' 页。' + (steps.length ? steps.join('；') + '。' : '它的伙伴还在用，不能合并。');
  }
  function draw(){
    const X0 = 10, cw = 620 / N;
    let h = '';
    Object.entries(free).forEach(([z, list]) => list.forEach(s => { h += '<rect x="' + (X0 + s * cw) + '" y="10" width="' + (z * cw - 2) + '" height="30" rx="3" fill="var(--paper-2)" stroke="var(--rule)"/>' + txt(X0 + (s + z / 2) * cw, 30, '空 ' + z, {s: 10.5, c: 'var(--ink-3)'}); }));
    used.forEach((b, i) => { h += '<g data-i="' + i + '" style="cursor:pointer"><rect x="' + (X0 + b.s * cw) + '" y="10" width="' + (b.z * cw - 2) + '" height="30" rx="3" fill="' + JOBC[i % JOBC.length] + '"/>' + txt(X0 + (b.s + b.z / 2) * cw, 30, b.n + ' ' + b.want + '/' + b.z, {s: 10.5, c: 'var(--paper)', halo: false}) + '</g>'; });
    for (let x = 0; x <= N; x += 4) h += txt(X0 + x * cw, 58, x, {s: 10, c: 'var(--ink-3)'});
    svg.innerHTML = h; say.innerHTML = msg + ' （点一块已分配的，释放它。）';
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-n]'); if (b) { alloc(+b.dataset.n); draw(); return; } const g = e.target.closest('[data-i]'); if (g) { release(+g.dataset.i); draw(); return; } if (e.target.closest('[data-x="reset"]')) { reset(); draw(); } });
  reset(); draw();
});
