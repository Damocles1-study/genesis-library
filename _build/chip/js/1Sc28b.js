/* ---------- 第二十八章：方格岛（小芯版）：一条指令一拍的模拟器 + 屏幕、键盘、定时器、DMA、中断 ---------- */
dev('#islandFig', fig => {
  const map = $('#isMap'), box = $('.kv', fig), say = $('.say', fig);
  const IMG = ISLAND_ROWS.join('').split('').map(ch => ch.charCodeAt(0));
  const SRC = P_ISLAND, SLOW = 120;   // 浏览器里每帧跑很多条：定时器的节拍放慢 120 倍，团团大约一秒走一步
  let c = null, S = null, raf = 0;
  function boot(){
    const prog = xcAsm(SRC); c = xcNew(prog); c.efl = c.f; c.bagAt = prog.labels.bag;
    S = {keyq: [], kie: 0, period: 0, ticks: 0, pend: 0, dma: {src: 0, dst: 0, n: 0, on: false, irq: 0, pos: 0, next: 0, done: 0}, ints: [0, 0, 0], steps: 0};
    say.textContent = '开机了：DMA 正在从磁盘搬地图……';
    if (!raf) raf = requestAnimationFrame(loop);
  }
  function step(){
    S.ticks++; S.steps++;
    if (S.period && S.ticks % (S.period * SLOW) === 0) S.pend |= 1;
    const d = S.dma;
    if (d.on && S.ticks >= d.next) { c.mem[u16(d.dst + d.pos)] = IMG[d.pos] || 0; d.pos++; d.next = S.ticks + 3; if (d.pos >= d.n) { d.on = false; d.done = 1; if (d.irq) S.pend |= 4; } }
    if (c.ie && S.pend) { const n = [0, 1, 2].find(k => (S.pend >> k) & 1); S.pend &= ~(1 << n); c.epc = c.pc; c.efl = c.f; c.ie = 0; c.pc = c.mem[8 + n]; S.ints[n]++; }
    c.mem[0xFF00] = S.keyq[0] || 0; c.mem[0xFF01] = (S.keyq.length ? 1 : 0) | (S.kie << 1); c.mem[0xFF23] = (d.on ? 8 : 0) | (d.done ? 16 : 0);
    const w = c.mem[c.pc], op = w >> 12, rd = (w >> 9) & 7, rs = (w >> 6) & 7, addr = u16(c.r[rs] + sext(w, 6)), val = c.r[rd];
    xcStep(c);
    if (op === 3 && addr === 0xFF00) S.keyq.shift();
    if (op === 4) {
      if (addr === 0xFF01) S.kie = (val >> 1) & 1;
      else if (addr === 0xFF10) S.period = val;
      else if (addr >= 0xFF20 && addr <= 0xFF22) d[['src', 'dst', 'n'][addr - 0xFF20]] = val;
      else if (addr === 0xFF23 && (val & 1)) Object.assign(d, {on: true, done: 0, pos: 0, irq: (val >> 2) & 1, next: S.ticks + 40});
    }
    if (op === 10 && rd === 3) c.f = c.efl;
  }
  function draw(){
    const grid = [], mobs = []; let px = -1, py = -1;
    for (let y = 0; y < 10; y++) { const row = []; for (let x = 0; x < 16; x++) { const v = c.mem[0xF000 + y * 16 + x]; let ch = v ? String.fromCharCode(v) : '~'; if (ch === '@') { px = x; py = y; ch = '.'; } else if (ch === 'o') { mobs.push([x, y]); ch = '.'; } row.push(ch); } grid.push(row); }
    if (mobs.length && px < 0) { px = mobs[0][0]; py = mobs[0][1]; }
    isleDraw(map, grid, {px, py, mobs});
    kv(box, [['已经跑了', S.steps.toLocaleString() + ' 条指令'], ['中断', '定时器 ' + S.ints[0] + ' · 键盘 ' + S.ints[1] + ' · DMA ' + S.ints[2]], ['背包', c.mem[c.bagAt] + ' 样']]);
  }
  function loop(){
    raf = 0;
    if (!c) return;
    let n = 2500;
    while (c.run && n-- > 0) step();
    draw();
    if (!c.run) { const o = xcOut(c).split(' '); say.textContent = '游戏结束：挖到 ' + o[0] + ' 样，' + (o[1] === '1' ? '被团团追上了！' : '团团没追上你。') + '一共跑了 ' + S.steps.toLocaleString() + ' 条指令。点“开机”再来一局。'; return; }
    if (S.dma.done && S.ints[2] && say.textContent.indexOf('搬地图') > 0) say.textContent = '地图到了！用方向键或下面的按钮走；碰到石头和树就挖。';
    raf = requestAnimationFrame(loop);
  }
  const press = ch => { if (!c || !c.run) return; S.keyq.push(ch.charCodeAt(0)); if (S.kie) S.pend |= 2; };
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x],[data-k]'); if (!b) return;
    if (b.dataset.x === 'boot') boot(); else if (b.dataset.x === 'q') press('q'); else if (b.dataset.k) press(b.dataset.k);
  });
  document.addEventListener('keydown', e => {
    if (!c || !c.run) return;
    const r = fig.getBoundingClientRect(); if (r.bottom < 0 || r.top > innerHeight) return;
    const k = {ArrowUp: 'w', ArrowDown: 's', ArrowLeft: 'a', ArrowRight: 'd', w: 'w', a: 'a', s: 's', d: 'd', q: 'q'}[e.key];
    if (k) { e.preventDefault(); press(k); }
  });
  const g = ISLAND_ROWS.map(r => r.split(''));
  isleDraw(map, g, {px: 7, py: 3, mobs: [[13, 6]]});
  say.textContent = '还没开机。上面是磁盘第 0 块里存的地图（你和团团是示意）。';
});
