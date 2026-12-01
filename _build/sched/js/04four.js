/* ---------- 第四部封面：一次 read 的旅程 ---------- */
dev('#readFig', fig => {
  const view = $('.readv', fig), say = $('.say', fig);
  let k = 0, hit = false;
  const ST = () => [
    ['程序', '用户态：执行 SYS 17，r1 = 3（文件描述符），r2 = buf，r3 = 64。', 'c2'],
    ['文件描述符表', '内核查这个进程的描述符表：3 号指向系统打开文件表里的一项，那一项记着“读到第 200 个字了”和索引节点号。', 'c22'],
    ['索引节点', '第 200 个字在文件的第 200 ÷ 64 = 3 块。查索引节点的第 3 个直接块号：磁盘第 457 块。', 'c23'],
    ['块缓存', hit ? '块缓存里正好有第 457 块（命中）：直接抄 64 个字给程序，不用碰磁盘。旅程到此结束，程序马上接着跑。' : '块缓存里没有第 457 块（没命中）：要去磁盘读。', 'c24'],
    ['磁盘驱动', '驱动把“读第 457 块”放进磁盘请求队列，进程睡下（阻塞），CPU 给别人。', 'c25'],
    ['磁盘调度', '队列里还有别人的请求。按调度算法（比如最短寻道优先），先去离磁头最近的那一道。', 'c27'],
    ['磁盘', '磁头移到第 14 道（457 ÷ 32），等那一块转过来，读出 64 个字，通过 DMA 放进块缓存。', 'c27'],
    ['中断', '磁盘发中断。中断处理程序叫醒睡着的进程；内核把数据抄到 buf，r1 = 64。进程回到就绪队列，被调度后从 SYS 的下一条接着跑。', 'c26']
  ];
  function draw(){
    const S = ST(), n = hit ? 4 : S.length, cur = Math.min(k, n - 1);
    view.innerHTML = '<div class="qline" style="flex-wrap:wrap">' + S.slice(0, n).map((s, i) => '<a class="t" href="' + href(s[2]) + '" style="text-decoration:none;' + (i === cur ? 'border-color:var(--red);border-width:2.5px;' : i < cur ? 'background:color-mix(in srgb,var(--l1) 18%,var(--card));' : 'opacity:.55;') + '">' + (i + 1) + ' ' + s[0] + '</a>' + (i < n - 1 ? '<span>→</span>' : '')).join('') + '</div>';
    say.innerHTML = '第 ' + (cur + 1) + ' / ' + n + ' 站：' + S[cur][1];
    const b = $('[data-x="hit"]', fig); b.textContent = '要的块在缓存里：' + (hit ? '开' : '关'); b.classList.toggle('on', hit);
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x; if (x === 'next') k++; if (x === 'reset') k = 0; if (x === 'hit') { hit = !hit; k = 0; } draw(); });
  draw();
});
