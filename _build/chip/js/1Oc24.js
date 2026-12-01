/* ---------- 第二十四章：问“好了没有”的代价 ---------- */
dev('#pollFig', fig => {
  const tl = $('.tl', fig), box = $('.kv', fig), say = $('.say', fig);
  const F = 500e6, v = {d: 10, q: 100, c: 100};
  const fmt = n => n >= 1e6 ? n / 1e6 + ' 百万' : n >= 1e4 ? n / 1e4 + ' 万' : String(n);
  const calc = () => {
    const share = v.q * v.c / F, lose = v.q < v.d;
    const pct = Math.min(1, share);
    tl.innerHTML = '<div class="row"><b>CPU 的一秒</b><div class="track"><span class="seg r" style="left:0;width:' + Math.max(pct * 100, .4) + '%"></span><span class="seg" style="left:' + pct * 100 + '%;width:' + (100 - pct * 100) + '%">' + (pct < 1 ? '做别的事' : '') + '</span></div></div>';
    kv(box, [['查询占用', share >= 1 ? '超过 100%：根本忙不过来' : (share * 100).toPrecision(3) + '%'], ['每秒来的数', fmt(v.d)], ['每秒问的次数', fmt(v.q)], ['会不会丢', lose ? '会：问得比来得慢' : '不会']]);
    say.textContent = '占比 = 每秒问的次数 × 每次的拍数 ÷ 主频（500 MHz）。要不丢数据，每秒问的次数至少要和每秒来的数一样多。' + (lose ? '现在问得太少，会丢数据。' : share > .1 ? '不丢，可是 CPU 一大半时间在问。该换中断或 DMA 了。' : '');
  };
  slider('plD', x => fmt(10 ** x), x => { v.d = 10 ** x; calc(); });
  slider('plQ', x => fmt(10 ** x), x => { v.q = 10 ** x; calc(); });
  slider('plC', x => x + ' 拍', x => { v.c = x; calc(); });
});
