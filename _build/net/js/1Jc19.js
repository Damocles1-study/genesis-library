/* ---------- 第十九章 ---------- */
dev('#cwndFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig), tb = $('[data-x="tahoe"]', fig);
  let T0 = 16, R = [], tahoe = false, note = '';
  const nxt = r => { if (r.ev === 'to') { const t = Math.max(Math.floor(r.c / 2), 2); return {c: 1, t}; } if (r.ev === 'dup') { const t = Math.max(Math.floor(r.c / 2), 2); return {c: tahoe ? 1 : t, t}; } return r.c < r.t ? {c: Math.min(2 * r.c, r.t), t: r.t} : {c: r.c + 1, t: r.t}; };
  const reset = () => { R = [{c: 1, t: T0}]; note = '第 1 轮：窗口 1，门限 ' + T0 + '。'; };
  function draw(){
    const n = Math.max(20, R.length), ymax = Math.max(20, ...R.map(r => Math.max(r.c, r.t))) * 1.18;
    const {X, Y} = plotLines(svg, {W: 640, H: 240, n: n + 1, ymax, xl: '传输轮次', yl: '段', yf: v => Math.round(v), series: [{v: [null].concat(R.map(r => r.t)), c: 'var(--ter)', dash: '6 4', step: true, w: 1.8}, {v: [null].concat(R.map(r => r.c)), c: 'var(--main)', dot: true, w: 2.4}], marks: R.map((r, i) => r.ev ? {x: i + 1, t: r.ev === 'to' ? '超时' : '3 个重复确认', c: r.ev === 'to' ? 'var(--red)' : 'var(--gold)'} : null).filter(Boolean)});
    let h = svg.innerHTML;
    R.forEach((r, i) => { if (n <= 30) h += txt(X(i + 1), Y(Math.min(r.c, ymax)) - 8, r.c, {s: 10, c: 'var(--main)', w: true}); });
    svg.innerHTML = h;
    const last = R[R.length - 1], tot = R.reduce((s, r) => s + r.c, 0);
    kv(kvb, [['第几轮', R.length], ['cwnd', last.c], ['ssthresh', last.t], ['阶段', last.c < last.t ? '慢开始' : '拥塞避免'], ['一共发了', tot + ' 段']]);
    say.innerHTML = note;
  }
  const step = () => { const r = nxt(R[R.length - 1]); const was = R[R.length - 1]; R.push(r); note = '第 ' + R.length + ' 轮：' + (was.ev === 'to' ? '上一轮超时：门限 = ' + was.c + ' ÷ 2 = ' + r.t + '，窗口回到 1，重新慢开始。' : was.ev === 'dup' ? '上一轮收到三个重复确认：门限 = ' + was.c + ' ÷ 2 = ' + r.t + '，' + (tahoe ? '旧算法（Tahoe）也回到 1。' : '窗口直接等于新门限 ' + r.t + '（快恢复），接着拥塞避免。') : was.c < was.t ? (r.c === r.t && 2 * was.c > was.t ? '翻倍会越过门限 ' + r.t + '，只涨到门限。' : '慢开始，翻倍成 ' + r.c + '。') : '拥塞避免，加 1 成 ' + r.c + '。'); };
  $('[data-x="next"]', fig).addEventListener('click', () => { step(); draw(); });
  $('[data-x="to"]', fig).addEventListener('click', () => { R[R.length - 1].ev = 'to'; step(); draw(); });
  $('[data-x="dup"]', fig).addEventListener('click', () => { R[R.length - 1].ev = 'dup'; step(); draw(); });
  $('[data-x="reset"]', fig).addEventListener('click', () => { reset(); draw(); });
  tb.addEventListener('click', () => { tahoe = !tahoe; tb.classList.toggle('on', tahoe); reset(); draw(); });
  $('[data-x="ex"]', fig).addEventListener('click', () => {
    tahoe = false; tb.classList.remove('on'); T0 = 16; $('#cwT').value = 16; $('#cwTO').textContent = '16'; reset();
    while (R.length < 11) step();
    R[10].ev = 'to'; step();
    while (R[R.length - 1].c !== 14) step();
    R[R.length - 1].ev = 'dup'; step(); step(); step();
    note = '第二层大题的剧本：第 11 轮（窗口 22）超时，门限变 11；第 16 轮只涨到 11；第 19 轮（窗口 14）收到三个重复确认，门限 7，第 20 轮窗口 7。';
    draw();
  });
  slider('cwT', v => v + ' 段', v => { T0 = v; reset(); draw(); });
});
dev('#fairFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let M = 'aimd', S = 85;
  function draw(steps){
    const C = 100, X0 = 50, Y0 = 280, Z = 260, px = v => X0 + Z * v / C, py = v => Y0 - Z * v / C;
    let x = 40 * S / 100, y = 40 * (1 - S / 100);
    const P = [[x, y]];
    for (let i = 0; i < steps; i++) {
      if (x + y <= C) { if (M === 'mimd') { x *= 1.15; y *= 1.15; } else { x += 4; y += 4; } }
      else { if (M === 'aiad') { x = Math.max(0, x - 6); y = Math.max(0, y - 6); } else { x *= 0.5; y *= 0.5; } }
      P.push([x, y]);
    }
    let h = '<path d="M' + X0 + ' ' + (Y0 - Z) + 'V' + Y0 + 'H' + (X0 + Z) + '" stroke="var(--ink-3)" fill="none"/>';
    h += '<path d="M' + px(0) + ' ' + py(C) + 'L' + px(C) + ' ' + py(0) + '" stroke="var(--main)" stroke-width="2"/>' + txt(px(C) - 4, py(0) - 8, '容量', {a: 'end', s: 11, c: 'var(--main)'});
    h += '<path d="M' + px(0) + ' ' + py(0) + 'L' + px(C) + ' ' + py(C) + '" stroke="var(--ter)" stroke-dasharray="5 4"/>' + txt(px(C) - 4, py(C) + 14, '一人一半', {a: 'end', s: 11, c: 'var(--ter)'});
    h += txt(X0 + Z / 2, Y0 + 16, '甲的速度 →', {s: 11, c: 'var(--ink-3)'}) + txt(X0 - 8, Y0 - Z + 4, '乙', {a: 'end', s: 11, c: 'var(--ink-3)'});
    let d = ''; P.forEach((p, i) => { d += (i ? 'L' : 'M') + px(Math.min(p[0], 130)).toFixed(1) + ' ' + py(Math.min(p[1], 130)).toFixed(1); });
    h += '<path d="' + d + '" fill="none" stroke="var(--l2)" stroke-width="1.6"/>';
    P.forEach((p, i) => { h += '<circle cx="' + px(Math.min(p[0], 130)).toFixed(1) + '" cy="' + py(Math.min(p[1], 130)).toFixed(1) + '" r="' + (i === 0 || i === P.length - 1 ? 4.5 : 2.4) + '" fill="' + (i === 0 ? 'var(--gold)' : i === P.length - 1 ? 'var(--red)' : 'var(--l2)') + '"/>'; });
    const L = P.slice(-6), ax = L.reduce((s, p) => s + p[0], 0) / L.length, ay = L.reduce((s, p) => s + p[1], 0) / L.length, sh = ax / (ax + ay);
    h += txt(360, 60, '起点（黄）：甲占 ' + S + '%', {a: 'start', s: 12}) + (steps ? txt(360, 84, '最后几步（红）：甲平均占 ' + Math.round(sh * 100) + '%', {a: 'start', s: 12, w: true}) + txt(360, 108, '平均用掉容量的 ' + Math.round((ax + ay)) + '%', {a: 'start', s: 12}) : '');
    svg.innerHTML = h;
    say.innerHTML = !steps ? '点“走 30 步”。' : M === 'aimd' ? '每次减半，离“一人一半”的线就近一点（乘法减小让两人按比例缩，往原点方向走）；加法增大让两人一起往右上走，平行于那条线。几个来回以后就贴着“一人一半”在容量附近来回。' : M === 'aiad' ? '加一样多、减一样多：轨迹一直平行于“一人一半”的线来回走，<b>差距永远不变</b>。起点不公平，就一直不公平。' : '乘也乘一样的倍数：轨迹沿着从原点出发的直线来回，<b>比例永远不变</b>。也收敛不到公平。';
  }
  $$('[data-m]', fig).forEach(b => b.addEventListener('click', () => { M = b.dataset.m; $$('[data-m]', fig).forEach(x => x.classList.toggle('on', x === b)); draw(30); }));
  $('[data-x="go"]', fig).addEventListener('click', () => draw(30));
  slider('faS', v => v + '%', v => { S = v; draw(0); });
});
