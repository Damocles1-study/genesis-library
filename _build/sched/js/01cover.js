/* ---------- 封面：一台电脑的两秒钟 ----------
   一拍 = 1 毫秒。四个程序，调度用简化的公平调度（挑虚拟时间最少的），定时器每 4 毫秒响一次（Linux 常见的 250 Hz）。 */
dev('#coverFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const T = 2000, X0 = 64, W = 560, sx = t => X0 + t / T * W;
  const P = [
    {n: '浏览器', c: 'var(--l2)', w: 1024},
    {n: '音乐', c: 'var(--l1)', w: 1024},
    {n: '编辑器', c: 'var(--l3)', w: 1024},
    {n: '编译器', c: 'var(--ter)', w: 1024}
  ];
  let keys = [420, 1260];
  let sim = null, cur = T, timer = null;
  function simulate(){
    const st = P.map(() => ({vr: 0, ready: true, wake: 0, left: 0, need: 0}));
    /* 每个程序下一段要算多久、算完睡多久 */
    const next = [() => [30, 260], () => [3, 47], () => [0, 1e9], () => [400, 20]];
    st.forEach((s, i) => { const b = next[i](); s.left = b[0]; s.nap = b[1]; s.ready = b[0] > 0; s.wake = s.ready ? 0 : 1e9; });
    let k = 0; const kq = keys.slice().sort((a, b) => a - b);
    const seg = [], disk = [], cnt = {sw: 0, irq: 0, sys: 0, disk: 0, key: 0, idle: 0};
    let run = -1, slice = 0, last = -1;
    for (let t = 0; t < T; t++) {
      while (k < kq.length && kq[k] <= t) { cnt.key++; const s = st[2]; s.ready = true; s.left = 4; s.nap = 1e9; s.vr = Math.max(s.vr, Math.min(...st.map(x => x.vr)) - 6); k++; if (run >= 0 && run !== 2 && s.vr + 2 < st[run].vr) { run = -1; } }
      st.forEach((s, i) => { if (!s.ready && s.wake <= t) { s.ready = true; const b = next[i](); s.left = b[0]; s.nap = b[1]; s.vr = Math.max(s.vr, Math.min(...st.map(x => x.vr)) - 6); if (run >= 0 && i !== run && s.vr + 2 < st[run].vr) run = -1; } });
      if (t % 4 === 0) cnt.irq++;
      const nr = st.filter(s => s.ready).length;
      if (run >= 0 && (!st[run].ready || slice >= Math.max(4, 24 / nr))) run = -1;
      if (run < 0) {
        let best = -1; st.forEach((s, i) => { if (s.ready && (best < 0 || s.vr < st[best].vr)) best = i; });
        run = best; slice = 0;
        if (run >= 0 && run !== last) { cnt.sw++; last = run; }
      }
      if (run < 0) { cnt.idle++; if (seg.length && seg[seg.length - 1].p === -1) seg[seg.length - 1].b = t + 1; else seg.push({p: -1, a: t, b: t + 1}); continue; }
      const s = st[run];
      if (seg.length && seg[seg.length - 1].p === run) seg[seg.length - 1].b = t + 1; else seg.push({p: run, a: t, b: t + 1});
      s.vr += 1; s.left--; slice++;
      if (s.left <= 0) {
        cnt.sys++; s.ready = false; s.wake = t + s.nap;
        if (run === 1 && t % 500 < 50) { disk.push(t); cnt.disk++; }
        if (run === 3) { disk.push(t); cnt.disk++; }
        run = -1;
      }
    }
    return {seg, disk, cnt, kq};
  }
  const MEMEV = [[0, [0, 0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 3, 3, -1, -1, -1]], [700, [0, 0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 3, 3, -1]], [1500, [0, 0, 0, 0, 3, 1, 1, 2, 2, 3, 3, 3, 3, 3, 3, -1]]];
  const ROWS = [
    {y: 30, h: 46, k: 'CPU', t: '<b>CPU</b>：每一小段颜色是一个程序在跑。内核决定谁先、跑多久：第一部《轮》（<a data-c="c4" href="#c4">第四章</a>上下文切换、<a data-c="c5" href="#c5">第五章</a>时钟中断、<a data-c="c6" href="#c6">第六章</a>调度算法、<a data-c="c8" href="#c8">第八章</a>公平调度）。'},
    {y: 104, h: 30, k: '内存', t: '<b>内存</b>：16 个页框，颜色是分给了谁。编译器越用越多，内核要找空地、甚至把别人的页赶到磁盘上：第三部《页》（<a data-c="c16" href="three.html#c16">分页</a>、<a data-c="c20" href="three.html#c20">页面置换</a>）。'},
    {y: 160, h: 22, k: '磁盘', t: '<b>磁盘</b>：每个小三角是一次读盘请求。程序读完就睡，磁盘读好了用中断把它叫醒：第四部《盘》（<a data-c="c23" href="four.html#c23">文件放在哪些块</a>、<a data-c="c27" href="four.html#c27">磁盘调度</a>）。'},
    {y: 206, h: 22, k: '键盘', t: '<b>键盘</b>：你按一下键，键盘举手（中断），内核把字交给编辑器，编辑器马上醒来：第一部<a data-c="c2" href="#c2">第二章</a>和第四部<a data-c="c26" href="four.html#c26">缓冲</a>。'}
  ];
  function draw(){
    const s = sim; let h = '';
    ROWS.forEach(r => { h += txt(X0 - 8, r.y + r.h / 2 + 4, r.k, {a: 'end', s: 12.5, w: 1}); h += '<rect class="hit" data-r="' + r.k + '" x="0" y="' + (r.y - 6) + '" width="640" height="' + (r.h + 12) + '" fill="transparent" style="cursor:pointer"/>'; });
    s.seg.forEach(g => { if (g.a >= cur) return; const b = Math.min(g.b, cur); h += '<rect x="' + sx(g.a).toFixed(2) + '" y="30" width="' + Math.max(.4, sx(b) - sx(g.a)).toFixed(2) + '" height="46" fill="' + (g.p < 0 ? 'var(--paper-2)' : P[g.p].c) + '" pointer-events="none"/>'; });
    let mem = MEMEV[0][1]; MEMEV.forEach(e => { if (e[0] <= cur) mem = e[1]; });
    mem.forEach((o, i) => { h += '<rect x="' + (X0 + i * 35) + '" y="104" width="32" height="30" rx="3" fill="' + (o < 0 ? 'none' : P[o].c) + '" stroke="var(--rule)" pointer-events="none"/>'; });
    s.disk.forEach(t => { if (t < cur) h += '<path d="M' + sx(t).toFixed(1) + ' 162l-5 16h10z" fill="var(--ink-2)" pointer-events="none"/>'; });
    s.kq.forEach(t => { if (t < cur) h += '<rect x="' + (sx(t) - 6).toFixed(1) + '" y="208" width="12" height="16" rx="2" fill="var(--l3)" pointer-events="none"/>' + txt(sx(t), 220, '键', {s: 10, c: 'var(--paper)', halo: false}); });
    h += '<line x1="' + sx(cur) + '" x2="' + sx(cur) + '" y1="22" y2="236" stroke="var(--red)" stroke-width="1.5" pointer-events="none"/>';
    h += txt(X0, 246, '0 秒', {a: 'start', s: 11, c: 'var(--ink-3)'}) + txt(X0 + W, 246, '2 秒', {a: 'end', s: 11, c: 'var(--ink-3)'}) + txt(X0 + W / 2, 246, '1 秒', {s: 11, c: 'var(--ink-3)'});
    P.forEach((p, i) => { h += '<rect x="' + (X0 + i * 110) + '" y="6" width="12" height="12" fill="' + p.c + '"/>' + txt(X0 + i * 110 + 16, 16, p.n, {a: 'start', s: 12}); });
    svg.innerHTML = h;
    const f = cur / T, c = s.cnt;
    kv(kvb, [['过了', (cur / 1000).toFixed(2) + ' 秒'], ['换人', Math.round(c.sw * f) + ' 次'], ['时钟中断', Math.round(c.irq * f) + ' 次'], ['系统调用', '约 ' + Math.round(c.sys * f) + ' 次'], ['读盘', s.disk.filter(t => t < cur).length + ' 次'], ['CPU 闲着', Math.round(c.idle * f) + ' 毫秒']]);
  }
  function play(){ clearInterval(timer); cur = 0; timer = setInterval(() => { cur = Math.min(T, cur + 25); draw(); if (cur >= T) clearInterval(timer); }, 30); }
  sim = simulate(); draw();
  say.innerHTML = '编译器想一直算，可它每跑几毫秒就被请下去；音乐每 50 毫秒醒一次，每次只要 3 毫秒，几乎从来不用等。你按一个键，编辑器立刻插到最前面。这就是“调度”。';
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]');
    if (b) {
      const x = b.dataset.x;
      if (x === 'play') play();
      if (x === 'reset') { clearInterval(timer); keys = [420, 1260]; sim = simulate(); cur = T; draw(); }
      if (x === 'key') { const t = cur < T ? cur + 5 : Math.floor(200 + Math.random() * 1700); keys.push(t); sim = simulate(); draw(); say.innerHTML = '在 ' + (t / 1000).toFixed(2) + ' 秒按了一个键：看紫色的编辑器在那儿插进来一小段。'; }
      return;
    }
    const r = e.target.closest('[data-r]');
    if (r) { const row = ROWS.find(x => x.k === r.dataset.r); say.innerHTML = row.t; $$('a[data-c]', say).forEach(a => { const id = a.dataset.c; if (chapPage[id] > READY) { a.removeAttribute('href'); a.title = '写作中'; } else a.href = href(id); }); }
  });
});
