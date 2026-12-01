/* ---------- 第七章：线程 ---------- */
/* 分类小测验：Q = [[题目, 正确的类别号, 讲解]] */
function sortQuiz(box, kvb, CAT, Q){
  let right = 0, done = 0;
  box.innerHTML = Q.map((q, i) => '<div class="tq" data-i="' + i + '"><span>' + q[0] + '</span><span class="ops">' + CAT.map((c, k) => '<button data-k="' + k + '">' + c + '</button>').join('') + '</span><div class="ex">' + q[2] + '</div></div>').join('');
  const upd = () => kv(kvb, [['分好了', done + ' / ' + Q.length], ['第一次就对', right + ' 个']]);
  box.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    const row = b.closest('.tq'), q = Q[+row.dataset.i];
    if (row.classList.contains('shown')) return;
    const ok = +b.dataset.k === q[1];
    if (!row.dataset.tried) { row.dataset.tried = 1; if (ok) right++; }
    b.classList.add(ok ? 'right' : 'wrong');
    if (ok) { row.classList.add('shown'); done++; }
    upd();
  });
  upd();
}
dev('#threadFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const TS = [1, 2, 3, 4, 8, 16], CS = [1, 2, 4, 8];
  let t = 2, c = 0;
  btnRow($('[data-k="t"]', fig), TS.map(x => x + ' 个线程'), 2, i => { t = i; draw(); });
  btnRow($('[data-k="c"]', fig), CS.map(x => x + ' 个核'), 0, i => { c = i; draw(); });
  function draw(){
    const nt = TS[t], nc = CS[c], W0 = 1200, work = W0 / nt, mk = 4, q = 50, sw = 2;
    const start = nt * mk, rows = [];
    let end = start;
    for (let k = 0; k < nc; k++) {
      const mine = []; for (let i = k; i < nt; i += nc) mine.push({i, left: work});
      const segs = []; let tt = start, last = -1;
      if (k === 0) segs.push({a: 0, b: start, j: 5, t: start > 30 ? '建' : ''});
      while (mine.some(m => m.left > 0)) { for (const m of mine) { if (m.left <= 0) continue; if (last >= 0 && last !== m.i) { segs.push({a: tt, b: tt + sw, j: -1}); tt += sw; } const d = Math.min(q, m.left); segs.push({a: tt, b: tt + d, j: m.i % 5}); tt += d; m.left -= d; last = m.i; } }
      rows.push(segs); end = Math.max(end, tt);
    }
    const comb = nt * 3, total = end + comb;
    rows[0].push({a: end, b: end + comb, j: 5, t: comb > 30 ? '合' : ''});
    const X0 = 50, W = 580, sx = x => X0 + x / 1300 * W;
    let h = '';
    rows.forEach((r, k) => { h += barRow(r, 10 + k * 18, 14, sx, '核' + (k + 1)); });
    h += txt(sx(total), 10 + nc * 18 + 14, '做完：' + Math.round(total), {s: 11, c: 'var(--red)', a: total > 1100 ? 'end' : 'middle'}) + '<path d="M' + sx(total) + ' 6v' + (nc * 18 + 2) + '" stroke="var(--red)" stroke-dasharray="3 3"/>';
    svg.setAttribute('viewBox', '0 0 640 ' + (nc * 18 + 34));
    svg.innerHTML = h;
    const base = W0 + 4 + 3;
    kv(kvb, [['一共', Math.round(total) + ' 单位'], ['比一个线程快', (base / total).toFixed(2) + ' 倍'], ['同时在跑的最多', Math.min(nt, nc) + ' 个']]);
    say.innerHTML = nt > nc ? '线程比核多：一个核上的几个线程只能轮流，还要多花换人的时间（灰色缝隙）。' : nt === 1 ? '只有一个线程，有再多的核也用不上。' : '每个线程一个核，真的同时在算。可是开头建线程、最后把几份加起来（棕色）只能一个一个来：线程越多，这一段越长。';
  }
  draw();
});
dev('#shareFig', fig => sortQuiz($('.trapq', fig), $('.kv', fig), ['共享一份', '每个线程一份'], [
  ['程序的代码', 0, '大家执行同一份代码（可以执行不同的函数）。'],
  ['全局变量', 0, '在数据段里，所有线程看到的是同一个。所以要小心同时改（第九章）。'],
  ['用 malloc 申请的堆内存', 0, '堆在共享的地址空间里。'],
  ['打开的文件（文件描述符）', 0, '一个线程打开的文件，别的线程也能用这个编号去读写。'],
  ['栈', 1, '每个线程有自己的栈，放自己的局部变量和返回地址。主线里每个线程的栈顶隔开 256 个字。'],
  ['程序计数器 PC', 1, '各自执行到不同的地方。'],
  ['通用寄存器', 1, '换线程时要保存和恢复。'],
  ['线程号', 1, '每个线程一个；进程号（线程组号）是共享的。'],
  ['C 语言的 errno', 1, '每个线程一份（放在“线程局部存储”里），否则一个线程的错误码会被另一个线程盖掉。'],
  ['信号处理函数的设置', 0, '整个进程一套；但每个线程可以有自己的“屏蔽哪些信号”。']
]));
dev('#modelFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig), row = $('.row', fig);
  const M = [['多对一', [0, 0, 0, 0], 1], ['一对一', [0, 1, 2, 3], 4], ['多对多', [0, 1, 0, 1], 2]];
  let m = 0, blk = false;
  btnRow(row, M.map(x => x[0]), 0, i => { m = i; draw(); });
  function draw(){
    const [name, map, nk] = M[m], ux = i => 110 + i * 140, kx = k => nk === 1 ? 320 : nk === 2 ? 220 + k * 200 : 110 + k * 140, cx = i => 220 + i * 200;
    const blockedK = blk ? map[1] : -1;
    let h = txt(10, 30, '用户级', {a: 'start', s: 12, c: 'var(--ink-3)'}) + txt(10, 105, '内核级', {a: 'start', s: 12, c: 'var(--ink-3)'}) + txt(10, 175, 'CPU', {a: 'start', s: 12, c: 'var(--ink-3)'});
    const run = [];
    for (let k = 0; k < nk; k++) if (k !== blockedK) run.push(k);
    for (let i = 0; i < 4; i++) {
      let stuck = blk && (i === 1 || (map[i] === blockedK && (m === 0)));
      if (blk && m === 2 && i !== 1) stuck = false;
      const k = blk && m === 2 && i !== 1 ? (blockedK === 0 ? 1 : 0) : map[i];
      h += '<line x1="' + ux(i) + '" y1="42" x2="' + kx(k) + '" y2="88" stroke="' + (stuck ? 'var(--red)' : 'var(--ink-3)') + '"' + (stuck ? ' stroke-dasharray="4 3"' : '') + '/>';
      h += '<rect x="' + (ux(i) - 32) + '" y="16" width="64" height="26" rx="13" fill="' + (stuck ? 'var(--card)' : JOBC[i]) + '" stroke="' + (stuck ? 'var(--red)' : 'none') + '"/>' + txt(ux(i), 34, 'U' + (i + 1) + (stuck ? ' 停' : ''), {s: 12, c: stuck ? 'var(--red)' : 'var(--paper)', halo: false});
    }
    for (let k = 0; k < nk; k++) {
      const b = k === blockedK, cpu = run.indexOf(k);
      if (!b && cpu >= 0 && cpu < 2) h += '<line x1="' + kx(k) + '" y1="114" x2="' + cx(cpu) + '" y2="158" stroke="var(--main)" stroke-width="1.6"/>';
      h += '<rect x="' + (kx(k) - 34) + '" y="88" width="68" height="26" rx="4" fill="var(--card)" stroke="' + (b ? 'var(--red)' : 'var(--main)') + '" stroke-width="1.5"/>' + txt(kx(k), 106, 'K' + (k + 1) + (b ? ' 阻塞' : ''), {s: 12, c: b ? 'var(--red)' : 'var(--ink)'});
    }
    for (let i = 0; i < 2; i++) h += '<rect x="' + (cx(i) - 40) + '" y="158" width="80" height="28" rx="4" fill="var(--main)"/>' + txt(cx(i), 177, 'CPU ' + (i + 1), {s: 12, c: 'var(--paper)', halo: false});
    svg.innerHTML = h;
    const S = [
      ['四个用户线程挤在一个内核线程上：两个 CPU 只能用上一个，同一时刻只有一个用户线程在跑。线程库在用户态切换，很快。', 'U2 去读磁盘，内核把唯一的内核线程 K1 阻塞了：<b>四个用户线程全停</b>，第二个 CPU 本来就闲着。'],
      ['每个用户线程有自己的内核线程：两个 CPU 都能用上，内核在四个线程之间调度。代价是每个线程都要内核里的一份东西。', 'U2 去读磁盘，只有 K2 阻塞。U1、U3、U4 照样在两个 CPU 上跑。'],
      ['四个用户线程分到两个内核线程上，由运行时决定谁跑在哪个上面。两个 CPU 都能用上，内核线程又不太多。', 'U2 去读磁盘，K2 阻塞了；运行时把 U1、U3、U4 都挪到 K1 上，它们还能轮流跑，只是暂时只用一个 CPU。Go 这样的运行时会再补建一个内核线程。']
    ];
    say.innerHTML = '<b>' + name + '</b>：' + S[m][blk ? 1 : 0];
    const bb = $('[data-x="block"]', fig); bb.textContent = '让 2 号线程去读磁盘：' + (blk ? '开' : '关'); bb.classList.toggle('on', blk);
  }
  fig.addEventListener('click', e => { if (e.target.closest('[data-x="block"]')) { blk = !blk; draw(); } });
  draw();
});
