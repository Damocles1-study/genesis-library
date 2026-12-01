/* ---------- 第十九章：请求分页 ---------- */
dev('#pfFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let k = 0, full = false;
  /* 每一步：[说明, 进程状态, 页表项（v、页框）, 高亮的部件] */
  const steps = () => [
    ['甲执行 LW r1, 0(r5)，要读地址 0300（第 03 页）。', '运行', [0, '—'], 'cpu'],
    ['小芯查页表：第 03 页的状态位是 0，“不在”。它不做这条指令，PC 留在原地，举手：缺页。', '运行', [0, '—'], 'pte'],
    ['内核接手：地址 0300 在甲的页表里，是合法的（只是不在），不是越界。', '运行', [0, '—'], 'kern'],
    full ? ['没有空页框了：按置换算法挑一页（比如乙的第 07 页）。它被改过（修改位 1），先写回交换区；把乙那一行改成“不在”，清掉快表里那一项。', '运行', [0, '—'], 'disk'] : ['有空页框：拿 2A 号页框。', '运行', [0, '—'], 'frame'],
    ['请磁盘把第 03 页读进 2A 号页框。磁盘要好几毫秒，甲先去睡觉（阻塞），CPU 交给乙。', '阻塞', [0, '—'], 'disk'],
    ['磁盘读好了，发一个中断。内核把页表这一行改成：状态位 1，页框 2A。', '阻塞', [1, '2A'], 'pte'],
    ['甲被叫醒，回到就绪队列排着。', '就绪', [1, '2A'], 'kern'],
    ['轮到甲：重新执行 LW r1, 0(r5)。这一次页表说“在 2A”，读到物理地址 2A00。缺页处理完了。', '运行', [1, '2A'], 'cpu']
  ];
  function draw(){
    const S = steps(), st = S[Math.min(k, S.length - 1)], on = n => st[3] === n;
    const box = (x, y, w, h, t, n, sub) => '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="6" fill="' + (on(n) ? 'color-mix(in srgb,var(--l2) 25%,var(--card))' : 'var(--card)') + '" stroke="' + (on(n) ? 'var(--l2)' : 'var(--rule)') + '" stroke-width="2"/>' + txt(x + w / 2, y + 22, t, {s: 13, w: 1}) + (sub ? txt(x + w / 2, y + 42, sub, {s: 11.5, c: 'var(--ink-2)'}) : '');
    let h = box(10, 20, 130, 60, 'CPU', 'cpu', '甲：' + st[1]);
    h += box(170, 20, 150, 60, '甲的页表 · 第 03 页', 'pte', '状态位 ' + st[2][0] + '　页框 ' + st[2][1]);
    h += box(350, 20, 130, 60, '内核', 'kern', '缺页处理程序');
    h += box(170, 100, 150, 56, '内存', 'frame', k >= 5 ? '2A 号页框：第 03 页' : '2A 号页框：空');
    h += box(350, 100, 130, 56, '磁盘', 'disk', full ? '交换区 + 程序文件' : '程序文件');
    h += box(510, 20, 120, 136, '', 'none', '');
    h += txt(570, 44, '第 ' + (Math.min(k, S.length - 1) + 1) + ' / ' + S.length + ' 步', {s: 12, c: 'var(--ink-3)'}) + txt(570, 90, st[1], {s: 20, w: 1, c: st[1] === '阻塞' ? 'var(--red)' : 'var(--l1)'}) + txt(570, 112, '甲的状态', {s: 11, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    say.innerHTML = st[0];
    const b = $('[data-x="full"]', fig); b.textContent = '内存满了：' + (full ? '开' : '关'); b.classList.toggle('on', full);
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x; if (x === 'next') k = Math.min(k + 1, steps().length - 1); if (x === 'reset') k = 0; if (x === 'full') { full = !full; k = 0; } draw(); });
  draw();
});
dev('#eatFig', fig => {
  const kvb = $('.kv', fig), say = $('.say', fig);
  slider('efP', v => '10 的 ' + v.toFixed(1) + ' 次方（约 ' + Math.round(Math.pow(10, v)).toLocaleString() + ' 次）', v => {
    const p = 1 / Math.pow(10, v), eat = (1 - p) * 100 + p * 8e6;
    kv(kvb, [['缺页率', p < 1e-3 ? p.toExponential(2) : (p * 100).toFixed(3) + '%'], ['平均每次访问', eat >= 1e4 ? (eat / 1000).toFixed(1) + ' 微秒' : eat.toFixed(1) + ' 纳秒'], ['比不缺页慢', (eat / 100).toFixed(2) + ' 倍']]);
    say.innerHTML = eat / 100 > 2 ? '缺页太多：一次缺页要等 8 毫秒，是访问内存的八万倍，偶尔几次就把平均时间拖垮了。' : eat / 100 > 1.1 ? '还是慢了一成以上。' : '缺页足够少，几乎感觉不到。这要靠程序的局部性。';
  });
});
