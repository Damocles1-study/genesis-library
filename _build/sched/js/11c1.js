/* ---------- 第一章：开机 ---------- */
dev('#bootFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  /* 每一步：[谁在跑, 说明, 内存里有哪些段] */
  const REG = {rom: [0x0000, 0x0100, 'ROM', 'var(--ter)'], kern: [0x0100, 0x1000, '内核', 'var(--main)'], init: [0x1000, 0x1018, 'init', 'var(--l2)'], user: [0x1000, 0xF000, '用户区', 'var(--l1)'], dev: [0xF000, 0x10000, '屏幕和设备', 'var(--ink-3)']};
  const GOOD = [
    ['（没人）', '还没通电：内存里全是 0（真的内存刚通电时是乱的，反正不能用）。只有 ROM 里刻着引导程序。', ['rom']],
    ['ROM 引导程序', '上电：PC = 0000，CPU 从 ROM 的第一条指令开始。', ['rom']],
    ['ROM 引导程序', '读磁盘第 0 块（引导块），看第一个字：是 XK（584B），暗号对上了。', ['rom']],
    ['ROM 引导程序', '引导块说：init 在第 1 块，24 个字，放到 1000。一块一块搬进来。', ['rom', 'init']],
    ['ROM 引导程序', '执行 SYS 255：跳进内核。引导程序到这里就没用了。', ['rom', 'init']],
    ['内核 kmain()', '内核画出内存地图：自己的地盘、用户区、屏幕和设备。用户程序以后碰不到内核的地盘和设备。', ['rom', 'kern', 'user', 'dev', 'init']],
    ['内核', '为 init 建一张进程卡片（第三章），切到用户态，让它跑。以后的程序都是它的子孙。', ['rom', 'kern', 'user', 'dev', 'init']]
  ];
  let k = 0, bad = false;
  function draw(){
    const steps = bad ? GOOD.slice(0, 3).concat([['ROM 引导程序', '第一个字不是 XK！引导程序在屏幕上打一个问号，执行 HALT 停下来。', ['rom']]]) : GOOD;
    k = Math.min(k, steps.length - 1);
    const st = steps[k], X0 = 10, W = 620, sx = a => X0 + a / 0x10000 * W;
    let h = '<rect x="' + X0 + '" y="30" width="' + W + '" height="40" fill="var(--paper-2)" stroke="var(--rule)"/>';
    st[2].forEach(r => { const g = REG[r], w = Math.max(3, sx(g[1]) - sx(g[0])); h += '<rect x="' + sx(g[0]).toFixed(1) + '" y="30" width="' + w.toFixed(1) + '" height="40" fill="' + g[3] + '" opacity="' + (r === 'user' ? .35 : .9) + '"/>'; if (r !== 'init') h += txt(sx(g[0]) + w / 2, 92, g[2], {s: 12}); });
    if (st[2].includes('init')) h += '<path d="M' + sx(0x1000) + ' 28l-5 -9h10z" fill="var(--l2)"/>' + txt(sx(0x1000) + 4, 14, 'init 在 1000', {a: 'start', s: 11.5, c: 'var(--l2)'});
    [0, 0x4000, 0x8000, 0xC000, 0xFFFF].forEach(a => h += txt(sx(a), 112, hx4(a), {s: 10.5, c: 'var(--ink-3)', a: a ? (a === 0xFFFF ? 'end' : 'middle') : 'start', mono: 1}));
    svg.innerHTML = h;
    kv(kvb, [['第几步', (k + 1) + ' / ' + steps.length], ['谁在跑', st[0]], ['CPU 的模式', k >= 6 && !bad ? '用户态（init）' : '内核态']]);
    say.innerHTML = st[1] + (bad && k === 3 ? ' <b>屏幕上：?</b>' : '');
  }
  const hx4 = a => ('000' + a.toString(16).toUpperCase()).slice(-4);
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x; if (x === 'next') k++; if (x === 'reset') { k = 0; bad = false; } if (x === 'bad') { k = 0; bad = true; } draw(); });
  draw();
});
dev('#kernFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig), row = $('.row', fig);
  const PARTS = ['进程间通信', '调度', '内存管理', '文件系统', '设备驱动', '网络协议栈'];
  /* 每种结构：哪些在内核里；读一次文件要跨几次边界；说明 */
  const KINDS = [
    {n: '宏内核', in: [0, 1, 2, 3, 4, 5], cross: 2, s: '程序 → 内核（文件系统 → 驱动 → 磁盘）→ 程序：进出一次。Linux 就是这样。'},
    {n: '微内核', in: [0, 1, 2], cross: 8, s: '程序 → 内核 → 文件系统服务器 → 内核 → 驱动服务器 → 内核 → 文件系统服务器 → 内核 → 程序：每传一次消息都要进出内核。可是驱动崩了，只要重启那个服务器。'},
    {n: '混合（XNU）', in: [0, 1, 2, 3, 4, 5], cross: 2, s: 'XNU 的底子是 Mach 微内核，可文件系统、网络、驱动都放回了内核态（BSD 层和驱动框架），所以读文件也只进出一次。Windows NT 也类似。'},
    {n: '外核', in: [], cross: 2, s: '内核只管“这块磁盘、这个页框归谁”，并负责保护；文件系统写在程序自己链接的“库操作系统”里。程序可以按自己的需要摆放数据，但每个程序都要带一套。'}
  ];
  let cur = 0;
  btnRow(row, KINDS.map(k => k.n), 0, i => { cur = i; draw(); });
  function draw(){
    const K = KINDS[cur];
    let h = '<rect x="0" y="120" width="640" height="88" rx="6" fill="color-mix(in srgb,var(--main) 16%,var(--card))" stroke="var(--main)"/>' + txt(10, 140, '内核态', {a: 'start', s: 12, c: 'var(--main)', w: 1}) + txt(10, 22, '用户态', {a: 'start', s: 12, c: 'var(--ink-3)', w: 1});
    h += '<line x1="0" x2="640" y1="114" y2="114" stroke="var(--red)" stroke-dasharray="5 4"/>';
    h += '<rect x="20" y="40" width="80" height="40" rx="5" fill="var(--l2)"/>' + txt(60, 65, '你的程序', {s: 12, c: 'var(--paper)', halo: false});
    PARTS.forEach((p, i) => {
      const inK = K.in.includes(i), x = 120 + i * 85, y = inK ? 150 : 40;
      h += '<rect x="' + x + '" y="' + y + '" width="78" height="40" rx="5" fill="var(--card)" stroke="' + (inK ? 'var(--main)' : 'var(--ter)') + '" stroke-width="1.5"/>' + txt(x + 39, y + 25, p, {s: 11.5});
    });
    if (cur === 3) h += '<rect x="120" y="86" width="500" height="20" rx="4" fill="none" stroke="var(--ter)" stroke-dasharray="3 3"/>' + txt(370, 100, '库操作系统（链接进每个程序）', {s: 11, c: 'var(--ter)'}) + '<rect x="200" y="150" width="340" height="40" rx="5" fill="var(--card)" stroke="var(--main)"/>' + txt(370, 175, '只分配和保护：页框、磁盘块、CPU 时间', {s: 12});
    svg.innerHTML = h;
    kv(kvb, [['在内核态的部件', cur === 3 ? '几乎没有' : K.in.length + ' 个'], ['读一次文件跨边界', K.cross + ' 次']]);
    say.innerHTML = K.s;
  }
  draw();
});
