/* ---------- 第十七章 ---------- */
/* 通用小折线图：plotLines(svg, {W, H, n, ymax, series: [{v, c, dot, dash, w, step}], yf, xl, yl, marks: [{x, t, c}]})；v 里的 null 会断开 */
function plotLines(svg, o){
  const W = o.W || 640, H = o.H || 220, L = 52, R = 12, T = 14, B = 30, n = Math.max(2, o.n);
  const X = i => L + (W - L - R) * i / (n - 1), Y = v => T + (H - T - B) * (1 - v / o.ymax);
  let h = '';
  for (let k = 0; k <= 4; k++) { const v = o.ymax * k / 4, y = Y(v); h += '<path d="M' + L + ' ' + y + 'H' + (W - R) + '" stroke="var(--rule)" stroke-width="1"/>' + txt(L - 6, y + 4, (o.yf || (x => Math.round(x)))(v), {a: 'end', s: 10, c: 'var(--ink-3)'}); }
  h += '<path d="M' + L + ' ' + T + 'V' + (H - B) + 'H' + (W - R) + '" stroke="var(--ink-3)" fill="none"/>';
  if (o.xl) h += txt((L + W - R) / 2, H - 6, o.xl, {s: 11, c: 'var(--ink-3)'});
  if (o.yl) h += txt(6, T + 2, o.yl, {a: 'start', s: 10, c: 'var(--ink-3)'});
  (o.marks || []).forEach(m => { h += '<path d="M' + X(m.x) + ' ' + T + 'V' + (H - B) + '" stroke="' + (m.c || 'var(--red)') + '" stroke-dasharray="3 3"/>' + (m.t ? txt(X(m.x) + 3, T + 12, m.t, {a: 'start', s: 10, c: m.c || 'var(--red)'}) : ''); });
  o.series.forEach(s => {
    let d = '', pen = false;
    s.v.forEach((v, i) => { if (v == null) { pen = false; return; } const x = X(i), y = Y(Math.min(v, o.ymax)); if (s.step && pen) d += 'H' + x.toFixed(1); d += (pen ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1); pen = true; });
    if (!s.dotOnly) h += '<path d="' + d + '" fill="none" stroke="' + s.c + '" stroke-width="' + (s.w || 2.2) + '"' + (s.dash ? ' stroke-dasharray="' + s.dash + '"' : '') + '/>';
    if (s.dot || s.dotOnly) s.v.forEach((v, i) => { if (v != null) h += '<circle cx="' + X(i).toFixed(1) + '" cy="' + Y(Math.min(v, o.ymax)).toFixed(1) + '" r="3.2" fill="' + s.c + '"/>'; });
  });
  svg.innerHTML = h;
  return {X, Y};
}
dev('#relFig', fig => {
  const svg = $('svg', fig), tab = $('.mtab', fig), say = $('.say', fig), fb = $('[data-x="fast"]', fig);
  const lost = new Set([2]); let fast = true;
  const sq = i => 1 + 1000 * i;
  function run(){
    const rows = [], buf = new Set(), q = [], retx = new Set(); let e = 0, last = 0, dups = 0, nf = 0, nt = 0, sent = 0;
    for (let i = 0; i < 8; i++) q.push({i, first: true});
    const go = () => {
      while (q.length) {
        const s = q.shift(); sent++;
        if (s.first && lost.has(s.i)) { rows.push(['小格', '发 seq=' + sq(s.i), '<span style="color:var(--red)">路上丢了</span>']); continue; }
        buf.add(s.i); while (buf.has(e)) e++;
        const ack = sq(e), dup = ack === last;
        rows.push(['豆子', '收到 seq=' + sq(s.i) + (s.first ? '' : '（重发的）'), '<b' + (dup ? ' style="color:var(--gold)"' : '') + '>' + ack + '</b>' + (dup ? '（重复第 ' + (dups + 1) + ' 次）' : '')]);
        if (dup) { dups++; if (dups === 3 && fast && !retx.has(e)) { retx.add(e); nf++; rows.push(['小格', '<b>三个重复确认：快重传 seq=' + sq(e) + '</b>', '']); q.push({i: e, first: false}); } }
        else if (ack > last) { last = ack; dups = 0; }
      }
    };
    go();
    while (e < 8) { nt++; rows.push(['小格', '<b style="color:var(--red)">计时器到点：重发 seq=' + sq(e) + '</b>', '']); retx.add(e); q.push({i: e, first: false}); go(); }
    tab.innerHTML = '<tr><th>谁</th><th>做了什么</th><th>回的确认号</th></tr>' + rows.map(r => '<tr><td>' + r.join('</td><td>') + '</td></tr>').join('');
    let h = '';
    for (let i = 0; i < 8; i++) { const x = 16 + i * 77, L = lost.has(i); h += '<g data-i="' + i + '" style="cursor:pointer"><rect x="' + x + '" y="8" width="70" height="40" rx="5" fill="' + (L ? 'var(--red)' : 'var(--ter)') + '"/>' + txt(x + 35, 26, '第 ' + (i + 1) + ' 段', {s: 12, c: 'var(--paper)', halo: false, w: true}) + txt(x + 35, 42, 'seq=' + sq(i), {s: 10, c: 'var(--paper)', halo: false, mono: true}) + '</g>' + (L ? txt(x + 35, 64, '会丢', {s: 11, c: 'var(--red)'}) : ''); }
    svg.innerHTML = h;
    say.innerHTML = '一共发了 ' + sent + ' 次，其中快重传 <b>' + nf + '</b> 次、超时重传 <b>' + nt + '</b> 次。' + (nt && fast ? ' 超时是因为：' + (lost.has(7) || lost.has(6) ? '丢的是最后几段，后面没有段来引出三个重复确认（第三层讲的“尾部丢包”）' : '丢了不止一段，补上第一段以后，后面没有新段引出重复确认了') + '。' : '') + (!fast && lost.size ? ' 快重传关掉以后，每一处丢包都要干等计时器。' : '') + (!lost.size ? ' 一段都没丢：8 个确认号一个比一个大。点一点上面的方块。' : '');
    fb.textContent = '快重传：' + (fast ? '开' : '关'); fb.classList.toggle('on', fast);
  }
  svg.addEventListener('click', ev => { const g = ev.target.closest('[data-i]'); if (!g) return; const i = +g.dataset.i; lost.has(i) ? lost.delete(i) : lost.add(i); run(); });
  fb.addEventListener('click', () => { fast = !fast; run(); });
  run();
});
dev('#rtoFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  let S = 100, P = [], srtt = null, rv = 0, rto = 1000;
  const r1 = x => Math.round(x * 10) / 10;
  function draw(note){
    const n = Math.max(8, P.length), ymax = Math.max(200, ...P.map(p => Math.max(p.rto, p.r || 0))) * 1.1;
    plotLines(svg, {n, ymax, xl: '第几次', yl: '毫秒', series: [{v: P.map(p => p.r), c: 'var(--ink-3)', dotOnly: true}, {v: P.map(p => p.srtt), c: 'var(--l2)'}, {v: P.map(p => p.rto), c: 'var(--main)', w: 2.6}]});
    kv(kvb, [['RTTS', srtt == null ? '还没量过' : r1(srtt) + ' ms'], ['RTTD', srtt == null ? '—' : r1(rv) + ' ms'], ['RTO', r1(rto) + ' ms']]);
    say.innerHTML = note || '灰点是量到的样本，蓝线是 RTTS，紫红线是 RTO。';
  }
  $('[data-x="add"]', fig).addEventListener('click', () => {
    let note;
    if (srtt == null) { srtt = S; rv = S / 2; note = '第一次：RTTS = 样本 = ' + S + '，RTTD = 样本 / 2 = ' + S / 2 + '，RTO = ' + S + ' + 4 × ' + S / 2 + ' = ' + 3 * S + ' ms。'; }
    else { const d = Math.abs(srtt - S); rv = 0.75 * rv + 0.25 * d; srtt = 0.875 * srtt + 0.125 * S; note = '新样本 ' + S + '：RTTD = 3/4 × 旧 RTTD + 1/4 × |旧 RTTS − 样本| = ' + r1(rv) + '；RTTS = 7/8 × 旧 RTTS + 1/8 × ' + S + ' = ' + r1(srtt) + '。' + (d > 2 * rv ? ' 样本离平均很远，RTTD 一下子变大，RTO 留的余量也大了。' : ''); }
    rto = srtt + 4 * rv; P.push({r: S, srtt, rto}); draw(note);
  });
  $('[data-x="to"]', fig).addEventListener('click', () => { rto *= 2; P.push({r: null, srtt, rto}); draw('超时了：这一段要重传。按卡恩算法，等会儿收到的确认分不清是对哪一次的，<b>不拿它算样本</b>；RTO 直接<b>翻倍</b>成 ' + r1(rto) + ' ms。连着超时就一直翻倍。'); });
  $('[data-x="reset"]', fig).addEventListener('click', () => { P = []; srtt = null; rv = 0; rto = 1000; draw('还没量过往返时间：按 RFC 6298，RTO 先取 1 秒。'); });
  slider('rtS', v => v + ' ms', v => { S = v; });
  draw('还没量过往返时间：按 RFC 6298，RTO 先取 1 秒。');
});
