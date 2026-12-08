/* ---------- 第十一章 · B+ 树 ---------- */
// 和主线 BPTree 同样的规矩：m 阶，叶子最多 m − 1 个键，除根外至少 ⌈m/2⌉ − 1 个键；内部结点最多 m 个孩子
function bisectR(a, x){ let lo = 0, hi = a.length; while (lo < hi) { const m = (lo + hi) >> 1; if (x < a[m]) hi = m; else lo = m + 1; } return lo; }
function bisectL(a, x){ let lo = 0, hi = a.length; while (lo < hi) { const m = (lo + hi) >> 1; if (a[m] < x) lo = m + 1; else hi = m; } return lo; }
function BPT(m){
  const T = {m, root: {leaf: true, keys: [], kids: [], next: null}, log: []};
  const minK = () => Math.ceil(m / 2) - 1;
  T.path = key => { const p = []; let n = T.root; p.push(n); while (!n.leaf) { n = n.kids[bisectR(n.keys, key)]; p.push(n); } return p; };
  T.has = key => { const p = T.path(key), l = p[p.length - 1]; return l.keys.includes(key); };
  const ins = (n, key) => {
    if (n.leaf) {
      const i = bisectL(n.keys, key); if (n.keys[i] === key) return null;
      n.keys.splice(i, 0, key);
      if (n.keys.length < m) return null;
      const h = n.keys.length >> 1, r = {leaf: true, keys: n.keys.slice(h), kids: [], next: n.next};
      n.keys = n.keys.slice(0, h); n.next = r;
      T.log.push('叶子满了（' + m + ' 个数），劈成 [' + n.keys.join(' ') + '] 和 [' + r.keys.join(' ') + ']，把 ' + r.keys[0] + ' 抄到上一层');
      return [r.keys[0], r];
    }
    const i = bisectR(n.keys, key), res = ins(n.kids[i], key);
    if (!res) return null;
    n.keys.splice(i, 0, res[0]); n.kids.splice(i + 1, 0, res[1]);
    if (n.kids.length <= m) return null;
    const h = n.keys.length >> 1, up = n.keys[h], r = {leaf: false, keys: n.keys.slice(h + 1), kids: n.kids.slice(h + 1), next: null};
    n.keys = n.keys.slice(0, h); n.kids = n.kids.slice(0, h + 1);
    T.log.push('路标结点也满了（' + (m + 1) + ' 个孩子），劈开，中间的 ' + up + ' 挪到上一层');
    return [up, r];
  };
  T.insert = key => {
    T.log = [];
    const res = ins(T.root, key);
    if (res) { T.root = {leaf: false, keys: [res[0]], kids: [T.root, res[1]], next: null}; T.log.push('根也劈开了：加一个新根，树长高一层'); }
  };
  const del = (n, key) => {
    if (n.leaf) { const i = bisectL(n.keys, key); if (n.keys[i] !== key) return false; n.keys.splice(i, 1); return true; }
    const i = bisectR(n.keys, key), c = n.kids[i], found = del(c, key);
    if (c.keys.length >= minK()) return found;
    const L = i > 0 ? n.kids[i - 1] : null, R = i + 1 < n.kids.length ? n.kids[i + 1] : null;
    if (L && L.keys.length > minK()) {
      if (c.leaf) { c.keys.unshift(L.keys.pop()); n.keys[i - 1] = c.keys[0]; }
      else { c.keys.unshift(n.keys[i - 1]); n.keys[i - 1] = L.keys.pop(); c.kids.unshift(L.kids.pop()); }
      T.log.push('结点太空了，向左边的兄弟借了一个');
    } else if (R && R.keys.length > minK()) {
      if (c.leaf) { c.keys.push(R.keys.shift()); n.keys[i] = R.keys[0]; }
      else { c.keys.push(n.keys[i]); n.keys[i] = R.keys.shift(); c.kids.push(R.kids.shift()); }
      T.log.push('结点太空了，向右边的兄弟借了一个');
    } else {
      let a, b, j; if (L) { a = L; b = c; j = i - 1; } else { a = c; b = R; j = i; }
      if (a.leaf) { a.keys = a.keys.concat(b.keys); a.next = b.next; }
      else { a.keys = a.keys.concat([n.keys[j]], b.keys); a.kids = a.kids.concat(b.kids); }
      n.keys.splice(j, 1); n.kids.splice(j + 1, 1);
      T.log.push('结点太空了，兄弟也借不出，和兄弟合并成一个；上一层少了一个路标');
    }
    return found;
  };
  T.remove = key => {
    T.log = [];
    const f = del(T.root, key);
    if (!T.root.leaf && T.root.kids.length === 1) { T.root = T.root.kids[0]; T.log.push('根只剩一个孩子：孩子当新根，树矮了一层'); }
    return f;
  };
  T.height = () => { let h = 1, n = T.root; while (!n.leaf) { n = n.kids[0]; h++; } return h; };
  T.leaves = () => { let n = T.root; while (!n.leaf) n = n.kids[0]; const out = []; while (n) { out.push(n); n = n.next; } return out; };
  T.count = () => T.leaves().reduce((a, l) => a + l.keys.length, 0);
  return T;
}
/* 画树：返回 SVG 内容；mark 是要高亮的结点集合，keyHi(k) 判断要不要高亮一个数 */
function drawBPT(svg, T, mark, keyHi){
  const levels = []; let row = [T.root];
  while (row.length) { levels.push(row); row = row[0].leaf ? [] : row.flatMap(n => n.kids); }
  const KW = 24, GAP = 14, LH = 64, w = n => Math.max(1, n.keys.length) * KW + 8;
  const pos = new Map(); let x = 10;
  levels[levels.length - 1].forEach(n => { pos.set(n, x); x += w(n) + GAP; });
  for (let d = levels.length - 2; d >= 0; d--) levels[d].forEach(n => { const a = pos.get(n.kids[0]), z = pos.get(n.kids[n.kids.length - 1]) + w(n.kids[n.kids.length - 1]); pos.set(n, (a + z) / 2 - w(n) / 2); });
  const W = Math.max(700, x + 10), H = levels.length * LH + 10;
  svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H); svg.style.minWidth = W > 700 ? W * 0.75 + 'px' : '';
  let s = '<defs><marker id="bptArr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ink-3)"/></marker></defs>';
  levels.forEach((lv, d) => lv.forEach(n => {
    const nx = pos.get(n), y = 8 + d * LH;
    if (!n.leaf) n.kids.forEach((c, i) => { s += '<line x1="' + (nx + 4 + i * KW) + '" y1="' + (y + 24) + '" x2="' + (pos.get(c) + w(c) / 2) + '" y2="' + (y + LH) + '" stroke="var(--rule)" stroke-width="1.2"/>'; });
    if (n.leaf && n.next) s += '<line x1="' + (nx + w(n)) + '" y1="' + (y + 12) + '" x2="' + (pos.get(n.next) - 1) + '" y2="' + (y + 12) + '" stroke="var(--ink-3)" stroke-width="1" marker-end="url(#bptArr)"/>';
    const on = mark && mark.has(n);
    s += '<rect x="' + nx + '" y="' + y + '" width="' + w(n) + '" height="24" rx="4" fill="' + (on ? 'var(--hl)' : n.leaf ? 'color-mix(in srgb,var(--ter) 14%,var(--card))' : 'var(--card)') + '" stroke="' + (on ? 'var(--main)' : 'var(--ink-3)') + '" stroke-width="' + (on ? 2 : 1) + '"/>';
    n.keys.forEach((k, i) => { s += txt(nx + 4 + i * KW + KW / 2, y + 17, k, {s: 12.5, mono: true, w: keyHi && keyHi(k, n), c: keyHi && keyHi(k, n) ? 'var(--main)' : 'var(--ink)', halo: false}); if (i) s += '<line x1="' + (nx + 4 + i * KW) + '" y1="' + (y + 4) + '" x2="' + (nx + 4 + i * KW) + '" y2="' + (y + 20) + '" stroke="var(--rule)"/>'; });
  }));
  svg.innerHTML = s;
}

dev('#bptFig', box => {
  let m = 4, T = BPT(m), mark = null, hi = null;
  const svg = $('[data-k="svg"]', box), say = $('.say', box);
  const draw = msg => {
    drawBPT(svg, T, mark, hi);
    kv($('[data-k="kv"]', box), [['阶数 m', m], ['几层', T.height()], ['几个数', T.count()], ['几个叶子', T.leaves().length]]);
    if (msg !== undefined) say.innerHTML = msg;
  };
  const val = () => { const v = parseInt($('[data-k="key"]', box).value, 10); return isNaN(v) ? null : Math.max(-99, Math.min(999, v)); };
  const doIns = k => { const h = T.height(); T.insert(k); return (T.log.length ? T.log.join('；') + '。' : '') + (T.height() > h ? '' : ''); };
  $('[data-x="ins"]', box).onclick = () => { const k = val(); if (k === null) return; mark = null; hi = x => x === k; if (T.has(k)) return draw(k + ' 已经在树里了。'); const msg = doIns(k); draw('插入 ' + k + '：' + (msg || '放进叶子里，没满，不用劈。')); };
  $('[data-x="del"]', box).onclick = () => { const k = val(); if (k === null) return; mark = null; hi = null; const f = T.remove(k); draw(f ? '删掉 ' + k + '：' + (T.log.length ? T.log.join('；') + '。' : '叶子里还够多，不用借也不用合并。') : '树里没有 ' + k + '。'); };
  $('[data-x="find"]', box).onclick = () => { const k = val(); if (k === null) return; const p = T.path(k); mark = new Set(p); hi = x => x === k; const ok = p[p.length - 1].keys.includes(k); draw('找 ' + k + '：从根往下，每层看它落在哪两个路标之间，走了 ' + p.length + ' 个结点（读 ' + p.length + ' 页），' + (ok ? '在叶子里找到了。' : '到了叶子也没有，说明树里没有它。')); };
  $('[data-x="seq"]', box).onclick = () => { let n = 0; for (let k = 1; k <= 20; k++) { const h = T.height(); if (!T.has(k)) { T.insert(k); if (T.height() > h) n++; } } mark = null; hi = null; draw('按顺序插入 1 到 20：树长高了 ' + n + ' 次。注意按顺序插入时，每次都劈最右边的叶子，左边的叶子都只有半满。'); };
  $('[data-x="rnd"]', box).onclick = () => { const r = Math.random; const got = []; while (got.length < 10) { const k = 1 + Math.floor(r() * 99); if (!T.has(k)) { T.insert(k); got.push(k); } } mark = null; hi = x => got.includes(x); draw('随便插了 10 个：' + got.join('、') + '。'); };
  $('[data-x="range"]', box).onclick = () => {
    const p = T.path(10); let leaf = p[p.length - 1]; const seen = [leaf]; mark = new Set(p);
    while (leaf.next && leaf.keys[leaf.keys.length - 1] <= 30) { leaf = leaf.next; seen.push(leaf); mark.add(leaf); }
    hi = x => x >= 10 && x <= 30;
    const got = T.leaves().flatMap(l => l.keys).filter(x => x >= 10 && x <= 30);
    draw('找 10 到 30：先往下走 ' + p.length + ' 层找到 10 该在的叶子，再顺着链往右读了 ' + (seen.length - 1) + ' 个叶子，找到 ' + got.length + ' 个数' + (got.length ? '：' + got.join(' ') : '') + '。');
  };
  $('[data-x="clear"]', box).onclick = () => { T = BPT(m); mark = null; hi = null; draw('清空了。'); };
  btnRow($('[data-k="m"]', box), ['3 阶', '4 阶', '5 阶', '6 阶'], 1, i => { const keys = T.leaves().flatMap(l => l.keys); m = i + 3; T = BPT(m); keys.forEach(k => T.insert(k)); mark = null; hi = null; draw('换成 ' + m + ' 阶，把原来的数重新插入一遍。阶数越大，结点越胖，树越矮。'); });
  [5, 15, 25, 35, 45, 55, 65, 75].forEach(k => T.insert(k));
  draw('先放了 5 15 25 35 45 55 65 75（和主线第 11 步一样，4 阶）。在框里写一个数试试。');
});

dev('#prefixFig', box => {
  const idx = ISLE_GAMES.map(g => [g[1], g[2], g[0], g[3]]).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const Q = [
    ['player = 1', 'SELECT * FROM games WHERE player = 1', r => r[0] === 1, 'range', '玩家 1 的项挨在一起：在树里找到第一个“玩家 1”，往后读到不是 1 为止。读到局号后还要回表取整行（score 不在索引里）。'],
    ['player = 3 AND day = 4', 'SELECT * FROM games WHERE player = 3 AND day = 4', r => r[0] === 3 && r[1] === 4, 'range', '两列都用上了：直接找到“玩家 3、第 4 天”那一项，一项就够。'],
    ['day = 4', 'SELECT * FROM games WHERE day = 4', r => r[1] === 4, 'scan', '第 4 天的局散在每个玩家里（看标黄的两行隔得多远）。索引是先按 player 排的，没有最左边的 player，就不知道从哪儿开始，只能整个读一遍，或者干脆扫全表。'],
    ['player = 2 AND day >= 3', 'SELECT * FROM games WHERE player = 2 AND day >= 3', r => r[0] === 2 && r[1] >= 3, 'range', 'player 等于、day 是范围：找到“玩家 2、第 3 天”，往后读到玩家 2 结束。'],
    ['day = 6 AND player = 4', 'SELECT * FROM games WHERE day = 6 AND player = 4', r => r[0] === 4 && r[1] === 6, 'range', 'WHERE 里先写 day 也没关系，优化器会把条件重新排好，照样两列都能用。'],
    ['player >= 4', 'SELECT * FROM games WHERE player >= 4', r => r[0] >= 4, 'range', '最左边的列是范围也能用：从第一个“玩家 4”读到最后。'],
    ['player = 1 ORDER BY day', 'SELECT * FROM games WHERE player = 1 ORDER BY day', r => r[0] === 1, 'range', '玩家 1 的项在索引里已经按 day 排好了，读出来就是有序的，不用再排序。'],
    ['只要 player 和 day', 'SELECT player, day FROM games WHERE player = 4', r => r[0] === 4, 'cover', '要的列（player、day）全在索引里，读完索引就有答案，不用回表。这叫覆盖索引。'],
    ['player + 0 = 1', 'SELECT * FROM games WHERE player + 0 = 1', r => r[0] === 1, 'scan', '对列做了运算：索引里排的是 player，不是 player + 0，数据库一般认不出来，只能整个读。意思一样，写法不同，速度天差地别。'],
  ];
  const show = i => {
    const q = Q[i]; $('[data-k="sql"]', box).textContent = q[1];
    const rows = idx.map(r => [r[0], r[1], '→ ' + r[2]]);
    let first = -1, last = -1; idx.forEach((r, j) => { if (q[2](r)) { if (first < 0) first = j; last = j; } });
    $('[data-k="idx"]', box).innerHTML = tableHtml(['player', 'day', '局号'], rows, {caption: '索引 (player, day) · 12 项', hi: (r, j) => q[3] === 'scan' ? (q[2](idx[j]) ? 'hi' : '') : (j >= first && j <= last ? 'hi' : '')});
    const read = q[3] === 'scan' ? 12 : last - first + 1;
    $('[data-k="note"]', box).innerHTML = '<p><span class="vd ' + (q[3] === 'scan' ? 'n">用不上' : 'y">能用') + '</span>' + (q[3] === 'cover' ? '<span class="vd y">不用回表</span>' : '') + '</p><p>' + q[4] + '</p><p class="dim" style="font-size:14px">读了索引里 ' + read + ' 项' + (q[3] === 'scan' ? '（全部）' : '') + '。</p>';
  };
  btnRow($('[data-k="qs"]', box), Q.map(q => q[0]), 0, show);
  show(0);
});
