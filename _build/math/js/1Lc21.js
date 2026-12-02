/* ---------- 第二十一章：明天的天气、团团最爱待在哪儿 ---------- */
dev('#weatherFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let a = .8, b = .4, days = null;
  function sim(){ days = []; let s = 0; for (let i = 0; i < 100; i++) { days.push(s); s = Math.random() < (s === 0 ? a : b) ? 0 : 1; } }
  function draw(){
    const X0 = 40, W = 580, D = 15, xs = d => X0 + d / D * W, ys = v => 150 - v * 130;
    let h = '<line x1="' + X0 + '" x2="' + (X0 + W) + '" y1="150" y2="150" stroke="var(--rule)"/><line x1="' + X0 + '" x2="' + X0 + '" y1="20" y2="150" stroke="var(--rule)"/>' + txt(X0 - 4, 24, '1', {a: 'end', s: 11}) + txt(X0 - 4, 154, '0', {a: 'end', s: 11});
    const pi = (a + b - 1 === 1 || (1 - a + b) === 0) ? .5 : b / (1 - a + b);
    h += '<line x1="' + X0 + '" x2="' + (X0 + W) + '" y1="' + ys(pi) + '" y2="' + ys(pi) + '" stroke="var(--ink-3)" stroke-dasharray="5 4"/>';
    [[1, 'var(--gold)', '第一天晴'], [0, 'var(--l2)', '第一天雨']].forEach(([p0, c, lab], k) => {
      let p = p0, d = 'M' + xs(0) + ' ' + ys(p);
      for (let i = 1; i <= D; i++) { p = p * a + (1 - p) * b; d += ' L' + xs(i).toFixed(1) + ' ' + ys(p).toFixed(1); }
      h += '<path d="' + d + '" fill="none" stroke="' + c + '" stroke-width="2.5"/>' + txt(X0 + 8 + k * 90, 14, '— ' + lab, {a: 'start', s: 11, c: c});
    });
    for (let i = 0; i <= D; i += 5) h += txt(xs(i), 166, '第 ' + (i + 1) + ' 天', {s: 10});
    if (days) days.forEach((s, i) => { h += '<rect x="' + (X0 + i * 5.8).toFixed(1) + '" y="186" width="5" height="16" fill="' + (s === 0 ? 'var(--gold)' : 'var(--l2)') + '"/>'; });
    svg.innerHTML = h;
    const sunny = days ? days.filter(s => s === 0).length : 0;
    say.innerHTML = '黄线和蓝线最后都停在 <b>' + (pi * 100).toFixed(1) + '%</b>（虚线）：这就是平稳分布里晴天的可能性，算法是“今天晴转雨的流量 = 今天雨转晴的流量”。' + (days ? ' 随便过的 100 天里（下面一排，黄是晴）有 ' + sunny + ' 个晴天。' : '') + (Math.abs(a - b) > .9 ? ' 两个数差得太大时，天气很“粘”，要过很多天才稳定。' : '');
  }
  slider('wtA', v => (v / 100).toFixed(2), v => { a = v / 100; draw(); });
  slider('wtB', v => (v / 100).toFixed(2), v => { b = v / 100; draw(); });
  $('[data-x="sim"]', fig).addEventListener('click', () => { sim(); draw(); });
});
dev('#hauntFig', fig => {
  const map = $('[data-k="map"]', fig), say = $('.say', fig), grid = isleGrid(ISLAND);
  const W8 = []; for (let y = 0; y < 10; y++) for (let x = 0; x < 16; x++) if ('.:'.includes(isleT(x, y))) W8.push([x, y]);
  const key = c => c[0] + ',' + c[1], NBW = {};
  W8.forEach(c => NBW[key(c)] = NB4(c[0], c[1]).filter(n => '.:'.includes(isleT(n[0], n[1]))));
  const E2 = W8.reduce((s, c) => s + NBW[key(c)].length, 0);
  let cur, cnt, steps, showNb = false;
  function reset(){ cur = [3, 7]; cnt = {}; steps = 0; draw(); say.innerHTML = '团团在窝里 (3, 7)。'; }
  function draw(){
    const mx = Math.max(1, ...Object.values(cnt));
    isleDraw(map, grid, {mobs: [cur], mark: (x, y) => { const k = x + ',' + y; if (!(k in NBW) || (x === cur[0] && y === cur[1])) return ''; return 'f' + Math.min(5, Math.floor((cnt[k] || 0) / mx * 5.99)); }, label: (x, y) => showNb && NBW[x + ',' + y] && !(x === cur[0] && y === cur[1]) ? NBW[x + ',' + y].length : ''});
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'reset') { reset(); return; }
    if (b.dataset.x === 'nb') { showNb = !showNb; b.classList.toggle('on', showNb); draw(); return; }
    for (let i = 0; i < 10000; i++) { const ns = NBW[key(cur)]; cur = ns[Math.floor(Math.random() * ns.length)]; cnt[key(cur)] = (cnt[key(cur)] || 0) + 1; }
    steps += 10000; draw();
    const best = Object.keys(cnt).reduce((a, k) => cnt[k] > cnt[a] ? k : a);
    let err = 0; W8.forEach(c => { err = Math.max(err, Math.abs((cnt[key(c)] || 0) / steps - NBW[key(c)].length / E2)); });
    say.innerHTML = '走了 ' + steps.toLocaleString() + ' 步。待得最久的是 (' + best + ')，它有 ' + NBW[best].length + ' 个邻居。公式说：在一格的时间比例 = 邻居数 ÷ ' + E2 + '；和数出来的比例最多差 ' + err.toFixed(4) + '，走得越多差得越少。';
  });
  reset();
});
