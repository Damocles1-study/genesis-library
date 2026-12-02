/* ---------- 第十一章：一笔画、给岛涂颜色 ---------- */
dev('#eulerFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const G = [
    {t: '信封', V: [[200, 230], [440, 230], [200, 120], [440, 120], [320, 30]], E: [[0, 1], [0, 2], [1, 3], [2, 3], [0, 3], [1, 2], [2, 4], [3, 4]]},
    {t: '五角星', V: [[320, 25], [460, 125], [405, 240], [235, 240], [180, 125]], E: [[0, 2], [2, 4], [4, 1], [1, 3], [3, 0]]},
    {t: '蝴蝶结', V: [[150, 50], [150, 210], [320, 130], [490, 50], [490, 210]], E: [[0, 1], [0, 2], [1, 2], [2, 3], [2, 4], [3, 4]]},
    {t: '七座桥', V: [[320, 30], [320, 230], [180, 130], [480, 130]], E: [[0, 2, -26], [0, 2, 26], [1, 2, -26], [1, 2, 26], [0, 3, 0], [1, 3, 0], [2, 3, 0]]},
    {t: '方框加两条对角线', V: [[220, 40], [420, 40], [420, 220], [220, 220]], E: [[0, 1], [1, 2], [2, 3], [3, 0], [0, 2], [1, 3]]}
  ];
  let g = G[0], used = [], cur = -1, start = -1, timer = 0;
  btnRow($('[data-k="pick"]', fig), G.map(x => x.t), 0, i => { g = G[i]; reset(); });
  const deg = v => g.E.filter(e => e[0] === v || e[1] === v).length;
  const pathD = e => { const [a, b, bend] = e, [x1, y1] = g.V[a], [x2, y2] = g.V[b]; const bb = bend || 0, mx = (x1 + x2) / 2, my = (y1 + y2) / 2, d = Math.hypot(x2 - x1, y2 - y1); return 'M' + x1 + ' ' + y1 + ' Q' + (mx - (y2 - y1) / d * bb * 2).toFixed(1) + ' ' + (my + (x2 - x1) / d * bb * 2).toFixed(1) + ' ' + x2 + ' ' + y2; };
  function reset(){ clearInterval(timer); used = []; cur = -1; start = -1; draw(); const odd = g.V.map((_, v) => v).filter(v => deg(v) % 2); say.innerHTML = '奇数度的点有 <b>' + odd.length + '</b> 个（红色）。' + (odd.length === 0 ? '从哪个点起笔都能一笔画完，而且回到起点。' : odd.length === 2 ? '能一笔画，要从一个红点起笔、在另一个红点收笔。' : '画不出来：奇数点超过 2 个。') + ' 先点一个点当起点。'; }
  function draw(){
    let h = '';
    g.E.forEach((e, i) => { const u = used.indexOf(i); h += '<g data-e="' + i + '" style="cursor:pointer"><path d="' + pathD(e) + '" stroke="transparent" stroke-width="18" fill="none"/><path d="' + pathD(e) + '" stroke="' + (u >= 0 ? 'var(--main)' : 'var(--ink-3)') + '" stroke-width="' + (u >= 0 ? 5 : 2.5) + '" fill="none" stroke-linecap="round"/></g>'; });
    used.forEach((i, k) => { const [a, b, bend] = g.E[i]; const [x1, y1] = g.V[a], [x2, y2] = g.V[b], d = Math.hypot(x2 - x1, y2 - y1), bb = bend || 0; h += txt((x1 + x2) / 2 - (y2 - y1) / d * bb, (y1 + y2) / 2 + (x2 - x1) / d * bb + 4, k + 1, {s: 12, w: true, c: 'var(--main)'}); });
    g.V.forEach((p, v) => { const odd = deg(v) % 2; h += '<g data-v="' + v + '" style="cursor:pointer"><circle cx="' + p[0] + '" cy="' + p[1] + '" r="15" fill="' + (v === cur ? 'var(--main)' : odd ? 'color-mix(in srgb,var(--red) 30%,var(--card))' : 'var(--card)') + '" stroke="' + (odd ? 'var(--red)' : 'var(--ink-2)') + '" stroke-width="2"/>' + txt(p[0], p[1] + 5, deg(v), {s: 12, c: v === cur ? 'var(--paper)' : 'var(--ink)', halo: false}) + '</g>'; });
    svg.innerHTML = h;
  }
  svg.addEventListener('click', e => {
    if (timer) return;
    const vg = e.target.closest('g[data-v]'), eg = e.target.closest('g[data-e]');
    if (cur < 0) { if (vg) { cur = start = +vg.dataset.v; draw(); say.innerHTML = '起点选好了（圈里的数是这个点的度）。现在点一条连着它的线。'; } else say.innerHTML = '先点一个点当起点。'; return; }
    if (!eg) return;
    const i = +eg.dataset.e, [a, b] = g.E[i];
    if (used.includes(i)) { say.innerHTML = '这条线已经画过了。'; return; }
    if (a !== cur && b !== cur) { say.innerHTML = '这条线不连着现在的点（实心的那个）。'; return; }
    used.push(i); cur = a === cur ? b : a; draw();
    const left = g.E.map((_, k) => k).filter(k => !used.includes(k));
    if (!left.length) say.innerHTML = '<b>画完了！</b>每条线恰好一次。' + (cur === start ? '而且回到了起点：欧拉回路。' : '从一个奇数点画到另一个奇数点：欧拉路。');
    else if (!left.some(k => g.E[k][0] === cur || g.E[k][1] === cur)) say.innerHTML = '卡住了：现在的点没有没画过的线了，还剩 ' + left.length + ' 条。点“重来”。';
    else say.innerHTML = '画了 ' + used.length + ' 条，还剩 ' + left.length + ' 条。';
  });
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'reset') { reset(); return; }
    clearInterval(timer); timer = 0;
    const odd = g.V.map((_, v) => v).filter(v => deg(v) % 2);
    if (odd.length > 2) { reset(); say.innerHTML = '电脑也画不出来：奇数度的点有 ' + odd.length + ' 个，欧拉证明了这不可能。'; return; }
    const adj = g.V.map(() => []); g.E.forEach((e2, i) => { adj[e2[0]].push([e2[1], i]); adj[e2[1]].push([e2[0], i]); });
    const u = new Set(), st = [[odd.length ? odd[0] : 0, -1]], out = [];
    while (st.length) { const [v] = st[st.length - 1]; while (adj[v].length && u.has(adj[v][adj[v].length - 1][1])) adj[v].pop(); if (adj[v].length) { const [w, i] = adj[v].pop(); u.add(i); st.push([w, i]); } else out.push(st.pop()); }
    const seq = out.reverse().slice(1).map(x => x[1]);
    used = []; cur = start = odd.length ? odd[0] : 0; draw();
    let k = 0;
    timer = setInterval(() => { const i = seq[k++]; used.push(i); const [a2, b2] = g.E[i]; cur = a2 === cur ? b2 : a2; draw(); if (k >= seq.length) { clearInterval(timer); timer = 0; say.innerHTML = '电脑用希尔霍尔策算法画完了：' + (odd.length ? '从一个奇数点出发，到另一个奇数点结束。' : '回到了起点。'); } }, 380);
  });
  reset();
});
dev('#colorFig', fig => {
  const map = $('[data-k="map"]', fig), say = $('.say', fig), grid = isleGrid(ISLAND);
  const rid = [], cellsOf = [];
  for (let y = 0; y < 10; y++) rid.push(Array(16).fill(-1));
  let R = 0;
  for (let y = 0; y < 10; y++) for (let x = 0; x < 16; x++) if (rid[y][x] < 0) {
    const t = isleT(x, y), q = [[x, y]]; rid[y][x] = R; cellsOf[R] = [];
    while (q.length) { const [a, b] = q.shift(); cellsOf[R].push([a, b]); NB4(a, b).forEach(([c, d]) => { if (c >= 0 && c < 16 && d >= 0 && d < 10 && rid[d][c] < 0 && isleT(c, d) === t) { rid[d][c] = R; q.push([c, d]); } }); }
    R++;
  }
  const adj = Array.from({length: R}, () => new Set());
  for (let y = 0; y < 10; y++) for (let x = 0; x < 16; x++) NB4(x, y).forEach(([c, d]) => { if (c >= 0 && c < 16 && d >= 0 && d < 10 && rid[d][c] !== rid[y][x]) { adj[rid[y][x]].add(rid[d][c]); } });
  const NAMEK = {'~': '水', '.': '草', '#': '石', 'T': '树', ':': '沙'};
  let col = Array(R).fill(-1);
  function draw(){
    const bad = (x, y) => { const r = rid[y][x]; return col[r] >= 0 && NB4(x, y).some(([c, d]) => c >= 0 && c < 16 && d >= 0 && d < 10 && rid[d][c] !== r && col[rid[d][c]] === col[r]); };
    isleDraw(map, grid, {mark: (x, y) => (col[rid[y][x]] >= 0 ? 'k' + col[rid[y][x]] : '') + (bad(x, y) ? ' path' : ''), label: (x, y) => { const c0 = cellsOf[rid[y][x]][0]; return c0[0] === x && c0[1] === y ? NAMEK[isleT(x, y)] : ''; }, click: (x, y) => { const r = rid[y][x]; col[r] = col[r] >= 3 ? -1 : col[r] + 1; draw(); }});
    let clash = 0; for (let r = 0; r < R; r++) adj[r].forEach(s => { if (s > r && col[r] >= 0 && col[r] === col[s]) clash++; });
    const used = new Set(col.filter(c => c >= 0)), done = col.every(c => c >= 0);
    say.innerHTML = '一共 ' + R + ' 片，相邻的有 ' + adj.reduce((s, a) => s + a.size, 0) / 2 + ' 对。已经涂了 ' + col.filter(c => c >= 0).length + ' 片，用了 ' + used.size + ' 种颜色' + (clash ? '，有 <b style="color:var(--red)">' + clash + '</b> 对相邻的同色。' : '。') + (done && !clash ? ' <b>涂好了！</b>' + (used.size <= 3 ? '只用了 ' + used.size + ' 种，这张图的色数就是 3（有三片两两相邻，两种肯定不够）。' : '能不能再少一种？') : '');
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'clear') { col = Array(R).fill(-1); draw(); return; }
    for (let k = 1; k <= 4; k++) { const c = Array(R).fill(-1), order = [...Array(R).keys()].sort((a, b2) => adj[b2].size - adj[a].size);
      const go = i => { if (i === R) return true; const v = order[i]; for (let x = 0; x < k; x++) if ([...adj[v]].every(w => c[w] !== x)) { c[v] = x; if (go(i + 1)) return true; } c[v] = -1; return false; };
      if (go(0)) { col = c; draw(); say.innerHTML += ' 电脑先试 1 种、2 种……试到 ' + k + ' 种颜色时成功了。'; return; } }
  });
  draw();
});
