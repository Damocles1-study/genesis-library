/* ---------- 第零章 ---------- */
/* 好读的时间和大小 */
const fmtT = s => s >= 1 ? s.toFixed(s >= 10 ? 1 : 3) + ' 秒' : s >= 1e-3 ? (s * 1e3).toFixed(s >= 1e-2 ? 1 : 3) + ' 毫秒' : (s * 1e6).toFixed(s >= 1e-5 ? 1 : 2) + ' 微秒';
const fmtB = b => b >= 1e6 ? (b / 1e6).toFixed(b >= 1e7 ? 0 : 1) + ' MB' : b >= 1e3 ? (b / 1e3).toFixed(b >= 1e4 ? 0 : 1) + ' KB' : b + ' 字节';
const fmtR = r => r >= 1e9 ? r / 1e9 + ' Gbps' : r >= 1e6 ? r / 1e6 + ' Mbps' : r >= 1e3 ? r / 1e3 + ' kbps' : r + ' bps';
const SIZES = [64, 200, 500, 1000, 1500, 4000, 1e4, 3e4, 1e5, 3e5, 1e6, 3e6, 1e7];
const RATES = [56e3, 1e6, 10e6, 54e6, 100e6, 1e9, 10e9, 40e9, 100e9];
const DISTS = [[0.01, '10 米（同一个房间）'], [0.1, '100 米（同一栋楼）'], [5, '5 千米（同一个区）'], [1200, '1200 千米（北京到上海）'], [3000, '3000 千米'], [8000, '8000 千米'], [12000, '1.2 万千米（跨太平洋）'], [20000, '2 万千米（地球另一边）'], [72000, '7.2 万千米（经过同步卫星）']];
dev('#delayFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  let S = 1000, R = 100e6, D = 1200, Hn = 3;
  function draw(){
    const bits = S * 8, tx = bits / R, prop = D * 1e3 / 2e8, proc = 50e-6, q = 1e-3;
    const parts = [['发送', tx * (Hn + 1), 'var(--l2)'], ['传播', prop, 'var(--ter)'], ['处理', proc * Hn, 'var(--l1)'], ['排队', q * Hn, 'var(--l3)']];
    const tot = parts.reduce((s, p) => s + p[1], 0), X0 = 20, W = 600;
    let x = X0, h = '';
    parts.forEach(p => { const w = p[1] / tot * W; h += '<rect x="' + x.toFixed(1) + '" y="30" width="' + Math.max(0, w).toFixed(1) + '" height="40" fill="' + p[2] + '"/>'; if (w > 50) h += txt(x + w / 2, 55, p[0], {s: 12, c: 'var(--paper)', halo: false}); x += w; });
    parts.forEach((p, i) => { h += '<rect x="' + (X0 + i * 150) + '" y="96" width="12" height="12" fill="' + p[2] + '"/>' + txt(X0 + i * 150 + 18, 106, p[0] + ' ' + fmtT(p[1]), {a: 'start', s: 12}); });
    h += txt(X0, 20, '一共 ' + fmtT(tot), {a: 'start', s: 13, w: true});
    svg.innerHTML = h;
    kv(kvb, [['发一次（一段线）', fmtT(tx)], ['存储转发要发', (Hn + 1) + ' 次'], ['传播', fmtT(prop)], ['一共', fmtT(tot)]]);
    const big = parts.slice().sort((a, b) => b[1] - a[1])[0][0];
    say.innerHTML = '现在最费时间的是<b>' + big + '</b>。' + (big === '发送' ? '包大、线慢：换一根快一点的线最管用。' : big === '传播' ? '路太远：线再快也没用，光速定死了。' : big === '排队' ? '路上的路由器太多、太忙：排队的时间加起来最多。' : '');
  }
  slider('dfS', v => fmtB(SIZES[v]), v => { S = SIZES[v]; draw(); });
  slider('dfR', v => fmtR(RATES[v]), v => { R = RATES[v]; draw(); });
  slider('dfD', v => DISTS[v][1], v => { D = DISTS[v][0]; draw(); });
  slider('dfH', v => v + ' 台', v => { Hn = v; draw(); });
});
dev('#bdpFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const BR = [1e6, 10e6, 100e6, 1e9, 10e9, 100e9, 400e9];
  const BD = [[1, '1 千米'], [100, '100 千米'], [1200, '1200 千米'], [12000, '1.2 万千米'], [36000, '3.6 万千米'], [384000, '38.4 万千米（到月亮）']];
  let R = 100e6, D = 1200, t0 = 0, raf = 0;
  function draw(ts){
    const prop = D * 1e3 / 2e8, bdp = R * prop, dots = Math.max(1, Math.min(160, Math.round(Math.log10(bdp + 1) * 18)));
    let h = '<rect x="40" y="40" width="560" height="34" rx="17" fill="var(--paper-2)" stroke="var(--rule)"/>';
    const ph = ((ts || 0) / 1500) % 1;
    for (let i = 0; i < dots; i++) { const f = (i / dots + ph / dots * 3) % 1; h += '<circle cx="' + (52 + f * 536).toFixed(1) + '" cy="' + (57 + ((i * 7) % 3 - 1) * 7) + '" r="3" fill="var(--main)"/>'; }
    h += txt(36, 62, '甲', {a: 'end', s: 13, w: true}) + txt(604, 62, '乙', {a: 'start', s: 13, w: true});
    h += txt(320, 100, '线上同时飞着约 ' + (bdp >= 1e6 ? (bdp / 1e6).toFixed(1) + ' 百万' : Math.round(bdp)) + ' 位', {s: 13});
    svg.innerHTML = h;
    kv(kvb, [['传播时延', fmtT(prop)], ['时延带宽积', bdp >= 8e3 ? fmtB(Math.round(bdp / 8)) : Math.round(bdp) + ' 位'], ['相当于', bdp / 8 >= 1500 ? Math.round(bdp / 8 / 1500) + ' 个 1500 字节的包' : '不到一个包']]);
    say.innerHTML = bdp / 8 > 64e3 ? '管子里能装好几十个包。要是发一包就停下来等确认，管子大半时间是空的：第五章和第十九章讲怎样把它装满。' : '管子很短很细，发一包等一下也浪费不了多少。';
  }
  const loop = ts => { draw(ts); raf = requestAnimationFrame(loop); };
  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { if (!raf) raf = requestAnimationFrame(loop); } else { cancelAnimationFrame(raf); raf = 0; } }));
  io.observe(fig);
  slider('bfR', v => fmtR(BR[v]), v => { R = BR[v]; draw(0); });
  slider('bfD', v => BD[v][1], v => { D = BD[v][0]; draw(0); });
});
