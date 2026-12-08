/* ---------- 第三章 读 ---------- */
dev('#errFig', fig => {
  // [整行, 谁, 对什么, 出了什么事, 白话, 下一步]
  const E = [
    ['cd: no such file or directory: Dowloads', 'cd', 'Dowloads', 'no such file or directory', '没有叫 Dowloads 的文件夹。', '多半拼错了（Downloads 少了个 n）。用 Tab 补全，补不出来就是不存在。'],
    ['zsh: command not found: pyhton3', 'zsh', 'pyhton3', 'command not found', 'shell 沿着 PATH 找遍了也没找到叫 pyhton3 的程序。', '先看拼写（python3）；拼写没错就是没装，或者装了但不在 PATH 里（第六章）。'],
    ['mkdir: /etc/carpath: Permission denied', 'mkdir', '/etc/carpath', 'Permission denied', '你没有在 /etc 里建东西的权限。', '问自己：真的要往系统文件夹里放吗？多半应该放在自己的家目录里。第七章讲权限和 sudo。'],
    ['rmdir: logs: Directory not empty', 'rmdir', 'logs', 'Directory not empty', 'rmdir 只删空文件夹，logs 里还有东西。', '先 ls logs 看看里面是什么，确定不要再 rm -r logs。'],
    ['mv: rename My to pdf/My: No such file or directory', 'mv', 'My', 'No such file or directory', 'mv 以为你要搬一个叫 My 的文件。', '文件名里有空格，被拆成了两个参数。用引号包起来："My Resume.pdf"。'],
    ['zsh: permission denied: ./run.sh', 'zsh', './run.sh', 'permission denied', '文件在，但它没有“可以运行”的权限。', 'chmod +x run.sh（第七章），或者用 sh run.sh 来跑。'],
    ['zsh: no matches found: *.jpeg', 'zsh', '*.jpeg', 'no matches found', '通配符一个文件也没匹配到，zsh 拒绝执行。', '看看文件到底是 .jpg 还是 .jpeg：ls 一下。'],
    ['FileNotFoundError: [Errno 2] No such file or directory: \'gird.txt\'', 'Python（FileNotFoundError）', 'gird.txt', 'No such file or directory', 'Python 程序想打开 gird.txt，没找到。', '拼写（grid.txt），以及你是不是站在对的文件夹里（pwd）。程序里的相对路径是从当前目录算的。'],
    ['ssh: connect to host 203.0.113.7 port 22: Connection refused', 'ssh', '203.0.113.7 port 22', 'Connection refused', '对方的机器在，但 22 号端口没人接。', '服务器上的 ssh 服务没开，或者防火墙挡了（第十六、十九章）。'],
    ['error: externally-managed-environment', 'pip', '（整个系统的 Python）', 'externally-managed-environment', 'Homebrew 的 Python 不许你往它身上直接装包。', '建一个虚拟环境再装（第二十章）。别加 --break-system-packages 硬来。']
  ];
  const ex = $('.eex', fig), out = $('.eout', fig);
  ex.innerHTML = E.map((e, i) => '<button class="btn" data-i="' + i + '">' + esc(e[1].split('（')[0]) + ' · ' + esc(e[3].slice(0, 18)) + '</button>').join('');
  function show(i){
    const e = E[i];
    $$('button', ex).forEach((b, j) => b.classList.toggle('on', j === i));
    let line = esc(e[0]);
    const mark = (s, c) => { const k = line.indexOf(esc(s)); if (k >= 0 && s) line = line.slice(0, k) + '<b style="color:' + c + ';text-decoration:underline;text-underline-offset:4px">' + esc(s) + '</b>' + line.slice(k + esc(s).length); };
    mark(e[3], 'var(--main)'); mark(e[2], 'var(--blue)'); mark(e[1].split('（')[0], 'var(--amber)');
    out.innerHTML = '<pre class="out" style="white-space:pre-wrap">' + line + '</pre>' +
      '<table class="t"><tr><td style="color:var(--amber)">谁</td><td>' + esc(e[1]) + '</td></tr><tr><td style="color:var(--blue)">对什么</td><td><code>' + esc(e[2]) + '</code></td></tr><tr><td style="color:var(--main)">出了什么事</td><td><code>' + esc(e[3]) + '</code></td></tr><tr><td>白话</td><td>' + esc(e[4]) + '</td></tr><tr><td>下一步</td><td>' + esc(e[5]) + '</td></tr></table>';
  }
  ex.addEventListener('click', e => { const b = e.target.closest('[data-i]'); if (b) show(+b.dataset.i); });
  show(0);
});

dev('#t3Fig .tbox', el => {
  const world = makeWorld(), sh = new Shell(world);
  sh.cwd = sh.home + '/Downloads';
  term(el, {world, shell: sh,
    ex: [['ls -l', 'ls -l'], ['head -n 3 sales.csv', 'head -n 3 sales.csv'], ['tail -n 3 server.log', 'tail -n 3 server.log'], ['wc -l server.log', 'wc -l server.log'], ['file photo.zip', 'file photo.zip'], ['cat photo.zip', 'cat photo.zip'], ['echo $?', 'echo $?'], ['man ls', 'man ls'], ['history', 'history']],
    tasks: [
      {t: '用 <code>head</code> 看 <code>sales.csv</code> 的表头和前两行', ok: (s, l) => /^\s*head\b.*sales\.csv/.test(l)},
      {t: '用 <code>tail</code> 看服务器日志最后 5 行', ok: (s, l) => /^\s*tail\b.*(-n\s*5|-5)\b.*server\.log|^\s*tail\b.*server\.log.*-n\s*5/.test(l)},
      {t: '数一数日志一共几行', ok: (s, l, o) => /^\s*wc\b.*-l.*server\.log/.test(l)},
      {t: '用 <code>file</code> 认一认 <code>photo.zip</code> 的真身', ok: (s, l, o) => /Zip archive/.test(o)},
      {t: '<code>cat</code> 一个不存在的文件，再用 <code>echo $?</code> 看退出码（应该是 1）', ok: (s, l, o) => /^\s*echo\s+\$\?\s*$/.test(l) && o.trim() === '1'},
      {t: '<code>man ls</code> 查一下 <code>-t</code> 是什么意思', ok: (s, l) => /^\s*man\s+ls\s*$/.test(l)}
    ]});
});
