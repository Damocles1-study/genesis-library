/* ---------- 第二章：系统调用和中断 ---------- */
dev('#sysFig', fig => {
  const row = $('.row', fig), view = $('.sysview', fig), say = $('.say', fig);
  /* 每一步：[行号（-1 表示内核那一行）, 模式 u/k, 说明, 屏幕上多出来的字] */
  const PROGS = [
    {n: '问好', code: ['SET r1, msg', 'SYS 3', 'LLI r1, 0', 'SYS 0'], steps: [
      [0, 'u', '用户态：r1 = 那行字的地址。'],
      [1, 'u', '执行 SYS 3。'],
      [-1, 'k', '小芯切到内核态，记下“回来接着做第 3 行”，跳进内核。内核查表：3 号是 puts。从 r1 指的地方一个字一个字地读（每读一个都检查这个地址是不是它的），打印。', '你好！我在用户态。'],
      [2, 'u', '内核办完，切回用户态。程序从 SYS 的下一条接着跑。'],
      [3, 'u', '执行 SYS 0。'],
      [-1, 'k', '内核态：0 号是 exit。内核记下退出码 0，收回它的内存。这个程序结束了，CPU 交给别人。']]},
    {n: '想停机', code: ['HALT'], steps: [
      [0, 'u', '用户态：想执行 HALT。'],
      [-1, 'k', 'HALT 是特权指令，现在是用户态：小芯不执行它，而是举手，跳进内核。内核：用户态不许用特权指令。把这个程序杀掉。整台机器照常跑。']]},
    {n: '想碰设备', code: ['SET r1, 0xFFF1', "LLI r2, '!'", 'SW r2, 0(r1)', 'SYS 0'], steps: [
      [0, 'u', '用户态：r1 = FFF1（屏幕的地址）。'],
      [1, 'u', "r2 = '!'。"],
      [2, 'u', '想把 ! 直接写到屏幕上。'],
      [-1, 'k', '翻译地址时，小芯发现 FFF1 不属于这个程序：举手（异常），跳进内核。内核：段错误，杀掉。屏幕上什么也没出现。']]},
    {n: '按一个键', code: ['loop: ADDI r2, r2, -1', '      BNE loop', '      ……'], steps: [
      [0, 'u', '用户态：程序在一圈一圈地算。'],
      [1, 'u', '还在算……'],
      [0, 'u', '你按下了 A 键。'],
      [-1, 'k', '这条指令做完，小芯发现键盘举手了（中断）：切到内核态，跳进内核。内核从键盘读出 A，放进键盘缓冲区，等哪个程序来要（第二十六章）。'],
      [1, 'u', '回到被打断的地方，接着算。程序根本不知道刚才被打断过。']]}
  ];
  let p = 0, k = 0;
  btnRow(row, PROGS.map(x => x.n), 0, i => { p = i; k = 0; draw(); });
  function draw(){
    const P = PROGS[p], st = P.steps[Math.min(k, P.steps.length - 1)];
    let out = '';
    P.steps.slice(0, k + 1).forEach(s => { if (s[3]) out += s[3]; });
    const lines = P.code.map((c, i) => '<li class="' + (st[0] === i ? 'on' : '') + '">' + esc(c) + '</li>').join('') + (st[0] < 0 ? '<li class="k">内核在办事……</li>' : '');
    view.innerHTML = '<ol>' + lines + '</ol><div><div class="mode"><i class="u' + (st[1] === 'u' ? ' on' : '') + '"></i>用户态 <i class="k' + (st[1] === 'k' ? ' on' : '') + '"></i>内核态</div><div class="screen">' + (esc(out) || '（屏幕）') + '</div></div>';
    say.innerHTML = '第 ' + (Math.min(k, P.steps.length - 1) + 1) + ' / ' + P.steps.length + ' 步：' + st[2];
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; if (b.dataset.x === 'step') k = Math.min(k + 1, PROGS[p].steps.length - 1); else k = 0; draw(); });
  draw();
});
dev('#trapFig', fig => {
  const box = $('.trapq', fig), kvb = $('.kv', fig);
  const CAT = ['外中断', '陷入', '故障', '终止'];
  const Q = [
    ['定时器每 4 毫秒响一次', 0, '和当前指令无关：外中断。处理完回到被打断的指令的下一条。'],
    ['程序执行 SYS 3（puts）', 1, '有意的：陷入。回到 SYS 的下一条。'],
    ['访问的页不在内存里（缺页）', 2, '可以补救：内核把页调进来，再重新执行这一条。'],
    ['磁盘把一块数据读好了', 0, '设备完成了 I/O：外中断。'],
    ['调试器在这一行设了断点（执行到断点指令）', 1, '断点指令是有意放的：陷入。'],
    ['内存出了校验也纠不过来的错（硬件坏了）', 3, '不能补救：终止。'],
    ['你按下了一个键', 0, '外中断。'],
    ['用户态执行了 HALT', 2, '这一条出了错：硬件按“故障”报告，PC 停在这一条。内核判断没法补救，杀掉进程（有的教材把它归为“非法指令异常”，也属于异常）。'],
    ['程序在 Linux 上执行 svc #0 请求 write', 1, '陷入。'],
    ['整数除以 0（在会报这个错的处理器上，比如 x86）', 2, '按故障报告，PC 停在除法这一条；内核通常发 SIGFPE 信号，程序没处理就被杀掉。小芯和 ARM 的除法指令遇到除以 0 不报错，直接给一个约定的结果。']
  ];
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
});
