/* ---------- 第十八章 ---------- */
dev('#flowFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig), pb = $('[data-x="play"]', fig);
  let S = 800, R = 300, B = 16, stallAt = -1, run = null;
  const DT = 0.02, N = 300, D = 3;   // 每格 0.02 秒，跑 6 秒；单程 3 格（往返 0.12 秒）
  function sim(){
    const sent = [], wnd = [], fill = [], probe = [];
    let tot = 0, rcvd = 0, read = 0, lastProbe = -99, zeroSince = -1;
    const A = [], W = [];
    for (let t = 0; t < N; t++) {
      const arr = t >= D ? sent[t - D] : 0; rcvd += arr;
      const rr = (stallAt >= 0 && t >= stallAt && t < stallAt + 50) ? 0 : R * DT;
      read += Math.min(rr, rcvd - read);
      const free = B - (rcvd - read); A.push(rcvd); W.push(free); fill.push(rcvd - read); wnd.push(free);
      const ka = t >= D ? A[t - D] : 0, kw = t >= D ? W[t - D] : B;
      const can = Math.max(0, ka + kw - tot), s = Math.min(S * DT, can);
      sent.push(s); tot += s;
      if (kw <= 0.001 && can <= 0.001) { if (zeroSince < 0) zeroSince = t; if (t - zeroSince >= 10 && t - lastProbe >= 10) { probe.push(t); lastProbe = t; } } else zeroSince = -1;
    }
    return {sent, wnd, fill, probe};
  }
  let R0 = sim(), k = N;
  function draw(){
    const r = R0, cx = 20, cw = 100, cy = 30, ch = 200, f = r.fill[k - 1] || 0;
    let h = '<rect x="' + cx + '" y="' + cy + '" width="' + cw + '" height="' + ch + '" fill="none" stroke="var(--ink-3)" stroke-width="2"/>';
    const fh = ch * f / B; h += '<rect x="' + (cx + 2) + '" y="' + (cy + ch - fh) + '" width="' + (cw - 4) + '" height="' + fh + '" fill="var(--l2)" opacity=".75"/>';
    h += txt(cx + cw / 2, 20, '豆子的杯子', {s: 12, w: true}) + txt(cx + cw / 2, cy + ch + 20, f.toFixed(1) + ' / ' + B + ' KB', {s: 11, mono: true});
    const X0 = 170, X1 = 630, x = t => X0 + (X1 - X0) * t / (N - 1);
    const pane = (y0, y1, v, max, c, lab, unit) => {
      let p = '<path d="M' + X0 + ' ' + y0 + 'V' + y1 + 'H' + X1 + '" stroke="var(--ink-3)" fill="none"/>' + txt(X0 + 4, y0 + 10, lab, {a: 'start', s: 11, c: c, w: true}) + txt(X0 - 6, y0 + 4, max + unit, {a: 'end', s: 10, c: 'var(--ink-3)'}) + txt(X0 - 6, y1, '0', {a: 'end', s: 10, c: 'var(--ink-3)'});
      let d = ''; for (let t = 0; t < k; t++) d += (t ? 'L' : 'M') + x(t).toFixed(1) + ' ' + (y1 - (y1 - y0) * Math.min(1, v[t] / max)).toFixed(1);
      return p + '<path d="' + d + '" fill="none" stroke="' + c + '" stroke-width="2"/>';
    };
    h += pane(20, 112, r.sent.map(s => s / DT), S, 'var(--main)', '小格发的速度', ' KB/s');
    h += pane(136, 228, r.wnd, B, 'var(--ter)', '豆子回的窗口', ' KB');
    h += txt((X0 + X1) / 2, 252, '时间（6 秒）', {s: 11, c: 'var(--ink-3)'});
    if (stallAt >= 0) h += '<rect x="' + x(stallAt) + '" y="20" width="' + (x(stallAt + 50) - x(stallAt)) + '" height="208" fill="var(--red)" opacity=".08"/>';
    r.probe.filter(t => t < k).forEach(t => { h += '<circle cx="' + x(t) + '" cy="228" r="4" fill="var(--gold)"/>'; });
    svg.innerHTML = h;
    const zero = r.wnd.slice(0, k).some(w => w <= 0.001);
    if (k >= N) say.innerHTML = (S > R ? '小格比豆子快，杯子很快就满了，' + (zero ? '窗口掉到 0，' : '') + '之后小格只能跟着豆子的速度（约 ' + R + ' KB/s）发：发得快没用，收得慢说了算。' : '豆子读得比小格发得快，杯子一直是空的，窗口一直开着，小格想发多快就多快。') + (r.probe.length ? ' 黄点是窗口为 0 时小格发的探测。' : '') + (stallAt >= 0 ? ' 红色那 1 秒豆子的程序卡住了：杯子满了，窗口变 0，小格停下；豆子一恢复，窗口打开，小格马上接着发。' : '');
  }
  function play(){ if (run) cancelAnimationFrame(run); k = 1; const step = () => { k = Math.min(N, k + 2); draw(); if (k < N) run = requestAnimationFrame(step); else run = null; }; run = requestAnimationFrame(step); }
  const redo = () => { R0 = sim(); k = N; draw(); };
  pb.addEventListener('click', () => { R0 = sim(); play(); });
  $('[data-x="stall"]', fig).addEventListener('click', () => { stallAt = stallAt >= 0 ? -1 : 100; R0 = sim(); play(); });
  slider('flS', v => v + ' KB/s', v => { S = v; redo(); });
  slider('flR', v => v + ' KB/s', v => { R = v; redo(); });
  slider('flB', v => v + ' KB', v => { B = v; redo(); });
});
dev('#sendWinFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  let una = 1, nxt = 1, W = 500, note = '';
  function draw(){
    const P3 = una + W, cell = 30, X0 = 20;
    let h = '';
    for (let i = 0; i < 20; i++) {
      const b = 1 + i * 100, x = X0 + i * cell;
      const c = b < una ? 'var(--paper-2)' : b < nxt ? 'var(--gold)' : b < P3 ? 'var(--ter)' : 'var(--card)';
      h += '<rect x="' + x + '" y="30" width="' + (cell - 2) + '" height="34" fill="' + c + '" stroke="var(--rule)"/>';
      if (i % 2 === 0) h += txt(x + 2, 22, b, {a: 'start', s: 9, mono: true, c: 'var(--ink-3)'});
    }
    const px = b => X0 + (b - 1) / 100 * cell - 1;
    const ptr = (b, t, y, c) => '<path d="M' + px(b) + ' 26V' + (y - 10) + '" stroke="' + c + '" stroke-width="2"/>' + txt(px(b), y, t, {s: 11, c: c, w: true});
    h += ptr(una, 'P1 ' + una, 84, 'var(--l2)') + ptr(nxt, 'P2 ' + nxt, nxt === una ? 100 : 100, 'var(--main)') + ptr(Math.min(P3, 2001), 'P3 ' + P3, 116, 'var(--ter)');
    svg.innerHTML = h;
    kv(kvb, [['已确认', '1～' + (una - 1)], ['已发未确认', nxt > una ? una + '～' + (nxt - 1) + '（' + (nxt - una) + ' 字节）' : '没有'], ['可以发', P3 > nxt ? nxt + '～' + (P3 - 1) + '（' + (P3 - nxt) + ' 字节）' : '0 字节'], ['窗口', W + ' 字节']]);
    say.innerHTML = note || '灰：已发已确认；黄：已发未确认（在途）；绿：允许发还没发；白：不许发。';
  }
  $('[data-x="send"]', fig).addEventListener('click', () => { if (nxt + 100 <= una + W && nxt < 2001) { nxt += 100; note = '发出 ' + (nxt - 100) + '～' + (nxt - 1) + '。P2 往右挪了一格。'; } else note = '<b>可用窗口不够了</b>：在途的已经和窗口一样多。只能等确认来了、窗口往右滑。' + (W === 0 ? ' 窗口是 0：启动坚持计时器，到点发 1 字节的探测。' : ''); draw(); });
  $('[data-x="ack"]', fig).addEventListener('click', () => { if (una < nxt) { una += 100; note = '收到 ack = ' + una + '：P1 往右挪，P3 = P1 + 窗口 也跟着往右，窗口“滑”了过去。'; } else note = '没有在途的数据，没什么可确认的。'; draw(); });
  $('[data-x="reset"]', fig).addEventListener('click', () => { una = nxt = 1; note = ''; draw(); });
  slider('swW', v => v + ' 字节', v => { W = v; note = una + W < nxt ? '<b style="color:var(--red)">P3 跑到了 P2 左边</b>：对方把窗口缩到比在途的还小了，标准不建议这样做（“缩窗口”）。' : v === 0 ? '窗口变成 0：发送方停下。' : ''; draw(); });
});
