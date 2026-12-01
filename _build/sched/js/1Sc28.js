/* ---------- 第二十八章：外壳 ---------- */
dev('#shFig', fig => {
  const view = $('.shv', fig), scr = $('.screen', fig), say = $('.say', fig);
  /* 每个剧本是一串动作；每个动作改世界 W，再拍一张快照 */
  const CON = '屏幕/键盘';
  function base(){ return {ps: [{pid: 1, name: 'sh', st: 'run', fd: {0: CON, 1: CON}}], pipe: null, file: null, out: '$ ', n: 5}; }
  const P = (W, pid) => W.ps.find(p => p.pid === pid);
  const fork = (W, pid) => { const p = P(W, pid), c = {pid: W.n++, name: p.name, st: 'run', fd: Object.assign({}, p.fd)}; W.ps.push(c); return c.pid; };
  const SCRIPTS = {
    'hello': [
      [W => { W.out += 'hello\n'; P(W, 1).st = 'run'; }, '你打了 <code>hello</code> 和回车。外壳的 read 返回这一行，拆成一个词：hello。'],
      [W => { fork(W, 1); }, '<b>分身</b>：fork。内核复制出 5 号进程，一模一样，也是 sh，0 号和 1 号也接着屏幕和键盘。'],
      [W => { P(W, 1).st = 'blk'; P(W, 1).note = 'wait(5)'; }, '爸爸调用 wait(5)，睡着等孩子。'],
      [W => { P(W, 5).name = 'hello'; }, '<b>变身</b>：孩子调用 exec("/bin/hello")。内核把 5 号的内存换成磁盘上的程序，编号还是 5，描述符原样留着。'],
      [W => { W.out += '你好！我是从磁盘上的 /bin/hello 来的。\n'; }, 'hello 往 1 号写一句话。1 号接着屏幕，字就出来了。hello 根本不知道 1 号接着什么。'],
      [W => { P(W, 5).st = 'dead'; P(W, 5).note = '僵尸'; }, 'hello 调用 exit。内存和文件都还给内核，只剩一张卡片记着“正常结束”：现在它是僵尸。'],
      [W => { W.ps = W.ps.filter(p => p.pid !== 5); P(W, 1).st = 'run'; P(W, 1).note = ''; W.out += '$ '; }, '爸爸被叫醒，wait 收走了 5 号的卡片。外壳打印下一个提示符。']
    ],
    'echo hello | upper': [
      [W => { W.out += 'echo hello | upper\n'; }, '外壳拆出三个词和一根竖线：左边 echo hello，右边 upper。'],
      [W => { W.pipe = '空的'; P(W, 1).fd[3] = '管道读端'; P(W, 1).fd[4] = '管道写端'; }, 'pipe：内核建一根管道，外壳的 3 号接读端、4 号接写端。'],
      [W => { fork(W, 1); }, '第一次 fork：5 号进程，连 3 号、4 号也一起继承了。'],
      [W => { const c = P(W, 5); c.fd[1] = '管道写端'; delete c.fd[3]; delete c.fd[4]; c.name = 'echo'; }, '5 号：dup2(4, 1) 把 1 号接到写端，关掉 3、4，再 exec("/bin/echo")。'],
      [W => { fork(W, 1); }, '第二次 fork：6 号进程。'],
      [W => { const c = P(W, 6); c.fd[0] = '管道读端'; delete c.fd[3]; delete c.fd[4]; c.name = 'upper'; }, '6 号：dup2(3, 0) 把 0 号接到读端，关掉 3、4，再 exec("/bin/upper")。'],
      [W => { const s = P(W, 1); delete s.fd[3]; delete s.fd[4]; s.st = 'blk'; s.note = 'wait'; }, '外壳自己也关掉 3、4，然后等两个孩子。（要是忘了关，看另一个剧本。）'],
      [W => { W.pipe = 'hello'; P(W, 5).st = 'dead'; P(W, 5).note = '僵尸'; }, 'echo 往 1 号写 hello，写进了管道，然后退出。'],
      [W => { W.pipe = '空的，写端全关了'; W.out += 'HELLO\n'; }, 'upper 从 0 号读到 hello，变成大写写到 1 号（屏幕）。'],
      [W => { P(W, 6).st = 'dead'; P(W, 6).note = '读到 0，退出：僵尸'; }, 'upper 再读：管道空了，而且没有人开着写端，read 返回 0（“结束了”），upper 退出。'],
      [W => { W.ps = W.ps.filter(p => p.pid === 1); W.pipe = null; P(W, 1).st = 'run'; P(W, 1).note = ''; W.out += '$ '; }, '外壳收走两个孩子，管道也没人用了，内核把它拆掉。']
    ],
    '外壳忘了关管道': [
      [W => { W.out += 'echo hello | upper\n'; W.pipe = '空的'; P(W, 1).fd[3] = '管道读端'; P(W, 1).fd[4] = '管道写端'; }, '同一行命令，pipe 建好管道。'],
      [W => { let c = P(W, fork(W, 1)); c.fd[1] = '管道写端'; delete c.fd[3]; delete c.fd[4]; c.name = 'echo'; c = P(W, fork(W, 1)); c.fd[0] = '管道读端'; delete c.fd[3]; delete c.fd[4]; c.name = 'upper'; }, '两个孩子都接好了，exec 成 echo 和 upper。'],
      [W => { P(W, 1).st = 'blk'; P(W, 1).note = 'wait'; }, '这一次，外壳<b>没关</b>自己的 3 号和 4 号，就去等孩子了。'],
      [W => { W.pipe = 'hello'; P(W, 5).st = 'dead'; P(W, 5).note = '僵尸'; }, 'echo 写进 hello，退出。'],
      [W => { W.pipe = '空的'; W.out += 'HELLO\n'; }, 'upper 读到 hello，写出 HELLO。'],
      [W => { P(W, 6).st = 'blk'; P(W, 6).note = 'read 睡着了'; }, 'upper 再读：管道空了，可<b>外壳的 4 号还开着写端</b>，内核以为“也许还有人要写”，让 upper 睡着等。'],
      [W => { }, '外壳在等 upper，upper 在等外壳的写端关掉：谁也不动了。这不是死锁检测能救的（外壳并没有在“等资源”），只能怪外壳忘了 close。按 Ctrl-C 才能结束。']
    ],
    'count &': [
      [W => { W.out += 'count &\n'; }, '最后一个词是 &：放到后台。'],
      [W => { fork(W, 1); P(W, 5).name = 'count'; }, 'fork，孩子 exec("/bin/count")。'],
      [W => { W.out += '放到后台了，进程号 5\n$ '; P(W, 1).st = 'blk'; P(W, 1).note = 'read 键盘'; }, '外壳<b>不 wait</b>，打印孩子的编号，马上回去读下一行：它睡在 read 上，等你打字。'],
      [W => { W.out += '1 2 3 '; }, 'count 在后台往 1 号写 1 2 3。它的 1 号也接着屏幕，所以字插在了提示符后面。'],
      [W => { P(W, 5).st = 'dead'; P(W, 5).note = '僵尸'; }, 'count 数完退出，成了僵尸。'],
      [W => { }, '小芯的外壳从不 wait 后台的孩子，所以 5 号会一直是僵尸。真的外壳会在收到 SIGCHLD 信号时用 waitpid(-1, …, WNOHANG) 把它收走。']
    ],
    'cat 日记 > 备份': [
      [W => { W.out += 'cat 日记 > 备份\n'; }, '真的外壳（zsh、bash）认识 &gt;。小芯的外壳还不会，这是第二层的任务。'],
      [W => { fork(W, 1); P(W, 1).st = 'blk'; P(W, 1).note = 'wait(5)'; }, 'fork，爸爸等。'],
      [W => { W.file = '（空文件）'; P(W, 5).fd[3] = '文件“备份”'; }, '孩子：open("备份", 只写 | 创建 | 清空) 得到 3 号。'],
      [W => { const c = P(W, 5); c.fd[1] = '文件“备份”'; delete c.fd[3]; }, '孩子：dup2(3, 1)，1 号也指向“备份”；close(3)。'],
      [W => { P(W, 5).name = 'cat'; }, '孩子：exec("cat", "日记")。cat 只知道往 1 号写。'],
      [W => { W.file = '今天写了一个内核。'; P(W, 5).st = 'dead'; P(W, 5).note = '僵尸'; }, 'cat 读日记、写 1 号：字进了文件，屏幕上什么也没有。cat 退出。'],
      [W => { W.ps = W.ps.filter(p => p.pid === 1); P(W, 1).st = 'run'; P(W, 1).note = ''; W.out += '$ '; }, '外壳收走孩子，打印提示符。外壳自己的 1 号从头到尾都接着屏幕。']
    ]
  };
  const NAMES = Object.keys(SCRIPTS);
  let cur = 0, k = 0, W;
  btnRow($('[data-k="cmd"]', fig), NAMES, 0, i => { cur = i; reset(); });
  function reset(){ W = base(); k = 0; draw('外壳在等你打字（read 0 号）。点“下一步”。'); }
  function card(p){
    const cls = p.st === 'run' ? ' run' : p.st === 'blk' ? ' blk' : ' dead';
    const fds = Object.keys(p.fd).sort().map(f => f + ' → ' + p.fd[f]).join('<br>');
    return '<div class="pcb' + cls + '"><b>' + p.pid + ' 号 · ' + p.name + '</b>' + (p.note ? '<span style="color:var(--ink-3)">' + p.note + '</span><br>' : '') + '<code>' + fds + '</code></div>';
  }
  function draw(msg){
    let h = '<div style="display:flex;flex-wrap:wrap;gap:6px;align-items:flex-start">' + W.ps.map(card).join('') + '</div>';
    if (W.pipe !== null) h += '<div class="qline"><span class="k">管道</span><span class="t">' + W.pipe + '</span></div>';
    if (W.file !== null) h += '<div class="qline"><span class="k">文件“备份”</span><span class="t">' + W.file + '</span></div>';
    view.innerHTML = h;
    scr.textContent = W.out;
    say.innerHTML = msg + ' <span style="color:var(--ink-3)">（' + k + ' / ' + SCRIPTS[NAMES[cur]].length + '）</span>';
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'reset') return reset();
    const S = SCRIPTS[NAMES[cur]];
    if (k >= S.length) return draw('这个剧本放完了。换一行命令，或者点“重来”。');
    S[k][0](W); const m = S[k][1]; k++; draw(m);
  });
  reset();
});
