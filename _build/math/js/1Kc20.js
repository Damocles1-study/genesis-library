/* ---------- 第二十章：池塘里有多少鱼、这枚硬币公平吗 ---------- */
dev('#fishFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let N = 0, m = 50, n = 100, tries = [], shown = false, fish = [];
  const newPond = () => { N = 300 + Math.floor(Math.random() * 900); tries = []; shown = false; fish = Array.from({length: Math.min(N, 600)}, () => [10 + Math.random() * 620, 10 + Math.random() * 120]); };
  function draw(last){
    let h = '<rect x="4" y="4" width="632" height="132" rx="40" fill="color-mix(in srgb,var(--l2) 18%,var(--card))" stroke="var(--rule)"/>';
    const markFrac = Math.min(1, m / N);
    fish.forEach(([x, y], i) => { const marked = i < fish.length * markFrac; h += '<ellipse cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" rx="4" ry="2" fill="' + (marked && tries.length ? 'var(--red)' : 'var(--ink-3)') + '" opacity=".75"/>'; });
    const ests = tries.filter(t => t.k > 0).map(t => m * n / t.k);
    if (ests.length) { const lo = 0, hi = 2400; h += '<line x1="20" x2="620" y1="170" y2="170" stroke="var(--rule)"/>'; ests.forEach(e => { const x = 20 + Math.min(1, e / hi) * 600; h += '<circle cx="' + x.toFixed(1) + '" cy="170" r="5" fill="var(--ter)" opacity=".7"/>'; }); [0, 600, 1200, 1800, 2400].forEach(v => h += txt(20 + v / hi * 600, 192, v, {s: 10})); if (shown) h += '<line x1="' + (20 + N / hi * 600).toFixed(1) + '" x2="' + (20 + N / hi * 600).toFixed(1) + '" y1="155" y2="185" stroke="var(--red)" stroke-width="2.5"/>'; }
    svg.innerHTML = h;
    let msg = '';
    if (last) msg = '第二次捞了 ' + n + ' 条，有记号的 ' + last.k + ' 条。估计：' + m + ' × ' + n + ' ÷ ' + last.k + ' ≈ <b>' + (last.k ? Math.round(m * n / last.k) : '没法算（一条有记号的都没捞到）') + '</b> 条。';
    if (ests.length > 1) { const K = tries.reduce((a, t) => a + t.k, 0); msg += ' 捞了 ' + tries.length + ' 次，每次的估计在 ' + Math.round(Math.min(...ests)) + ' 到 ' + Math.round(Math.max(...ests)) + ' 之间（下面的青点）。把所有次合起来算：一共捞了 ' + n * tries.length + ' 条、其中有记号的 ' + K + ' 条，估计 ' + (K ? Math.round(m * n * tries.length / K) : '—') + ' 条，比单看一次稳得多。'; }
    if (shown) msg += ' 真实是 <b>' + N + '</b> 条（红线）。做记号的鱼和第二次捞的鱼越多，估计越准。';
    say.innerHTML = msg || '池塘里的鱼数是电脑偷偷定的（300 到 1200 之间）。点“捞一次”。';
  }
  slider('fsM', null, v => { m = v; tries = []; draw(); });
  slider('fsN', null, v => { n = v; tries = []; draw(); });
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'new') { newPond(); draw(); return; }
    if (b.dataset.x === 'show') { shown = true; draw(); return; }
    let k = 0, marked = Math.min(m, N), left = N; for (let i = 0; i < Math.min(n, N); i++) { if (Math.random() < marked / left) { k++; marked--; } left--; }
    const t = {k}; tries.push(t); draw(t);
  });
  newPond(); draw();
});
dev('#coinFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let p = .5, n = 100, last = null, rate = null;
  const pval = h => { const z = Math.abs(h - n / 2) / Math.sqrt(n / 4); return 2 * (1 - normCdf(z)); };
  function draw(){
    const X0 = 30, W = 590, mu = n / 2, sd = Math.sqrt(n / 4), lo = Math.max(0, mu - 4.5 * sd), hi = Math.min(n, mu + 4.5 * sd), xs = v => X0 + (v - lo) / (hi - lo) * W, sc = 160 / normPdf(mu, mu, sd);
    const c = 1.96 * sd;
    let h = '<rect x="' + xs(lo).toFixed(1) + '" y="20" width="' + (xs(mu - c) - xs(lo)).toFixed(1) + '" height="170" fill="color-mix(in srgb,var(--red) 12%,transparent)"/><rect x="' + xs(mu + c).toFixed(1) + '" y="20" width="' + (xs(hi) - xs(mu + c)).toFixed(1) + '" height="170" fill="color-mix(in srgb,var(--red) 12%,transparent)"/>';
    let d = ''; for (let i = 0; i <= 200; i++) { const v = lo + (hi - lo) * i / 200; d += (i ? 'L' : 'M') + xs(v).toFixed(1) + ' ' + (190 - normPdf(v, mu, sd) * sc).toFixed(1); }
    h += '<path d="' + d + '" fill="none" stroke="var(--ink-2)" stroke-width="2"/><line x1="' + X0 + '" x2="' + (X0 + W) + '" y1="190" y2="190" stroke="var(--rule)"/>';
    h += txt(xs(mu), 205, Math.round(mu), {s: 11}) + txt(xs(mu - c), 205, Math.round(mu - c), {s: 11, c: 'var(--red)'}) + txt(xs(mu + c), 205, Math.round(mu + c), {s: 11, c: 'var(--red)'});
    h += txt(xs(mu), 14, '假如硬币公平，正面次数的分布', {s: 11, c: 'var(--ink-3)'});
    if (last !== null) h += '<line x1="' + xs(Math.max(lo, Math.min(hi, last))).toFixed(1) + '" x2="' + xs(Math.max(lo, Math.min(hi, last))).toFixed(1) + '" y1="24" y2="190" stroke="var(--main)" stroke-width="3"/>';
    svg.innerHTML = h;
    let msg = '';
    if (last !== null) { const pv = pval(last); msg = '扔 ' + n + ' 次，正面 <b>' + last + '</b> 次。p 值 ≈ ' + pv.toFixed(3) + '：' + (pv < .05 ? '落在红色区域，<b>不像巧合</b>，判断“不公平”。' : '在中间，<b>可能只是巧合</b>，没有证据说不公平。') + (p === .5 ? (pv < .05 ? '（其实硬币是公平的：这次冤枉了它。）' : '（其实硬币就是公平的。）') : (pv < .05 ? '（其实硬币确实不公平：抓住了。）' : '（其实硬币不公平：这次放过了它。）')); }
    if (rate !== null) msg += ' 检验一千次，判成“不公平”的有 ' + rate + ' 次（' + (rate / 10).toFixed(1) + '%）。' + (p === .5 ? '硬币公平时，这就是冤枉的比例，应该接近 5%。' : '硬币不公平时，这是抓住它的比例（功效）。扔的次数越多、偏得越厉害，越容易抓住。');
    say.innerHTML = msg || '红色区域是“离一半太远、不像巧合”的地方（各占 2.5%）。';
  }
  slider('cnP', v => (v / 100).toFixed(2), v => { p = v / 100; last = null; rate = null; draw(); });
  slider('cnN', null, v => { n = v; last = null; rate = null; draw(); });
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    const flip = () => { let h = 0; for (let i = 0; i < n; i++) if (Math.random() < p) h++; return h; };
    if (b.dataset.x === 'one') { last = flip(); rate = null; }
    else { rate = 0; for (let t = 0; t < 1000; t++) if (pval(flip()) < .05) rate++; last = flip(); }
    draw();
  });
});
