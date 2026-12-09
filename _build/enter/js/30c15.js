/* ---------- 第十五章：Linux 和虚拟机 ---------- */
dev('#limaFig', fig => {
  const w = makeWorld(); w.hosts.mac.tunnels = [];
  const isVM = s => s.h.key === 'vm';
  term($('.tbox', fig), {world: w, cls: 'short',
    ex: [['brew install lima', 'brew install lima'], ['limactl start', 'limactl start'], ['lima', 'lima'], ['uname -a', 'uname -a'], ['cat /etc/os-release', 'cat /etc/os-release'], ['echo $SHELL', 'echo $SHELL'], ['sudo apt update', 'sudo apt update'], ['sudo apt install tree', 'sudo apt install tree'], ['tree /etc/ssh', 'tree /etc/ssh'], ['exit', 'exit'], ['limactl list', 'limactl list'], ['limactl stop', 'limactl stop']],
    tasks: [
      {t: '<code>brew install lima</code>：装上 Lima', ok: s => !!s.w.hosts.mac.root.c.opt.c.homebrew.c.bin.c.limactl},
      {t: '<code>limactl start</code>：开一台叫 default 的 Ubuntu', ok: s => !!(s.w.hosts.vm && s.w.hosts.vm.up)},
      {t: '<code>lima</code>：进去。提示符变成了 <code>you@lima-default:~$</code>', ok: s => isVM(s)},
      {t: '在 Linux 里 <code>uname -a</code> 和 <code>cat /etc/os-release</code>：确认是 Linux、是 Ubuntu 24.04、芯片是 aarch64', ok: (s, l, o) => isVM(s) && /Ubuntu 24\.04/.test(o)},
      {t: '<code>sudo apt update</code>，再 <code>sudo apt install tree</code>，最后 <code>tree /etc/ssh</code>', ok: (s, l, o) => isVM(s) && /^\s*tree\s/.test(l) && /directories/.test(o)},
      {t: '<code>exit</code> 回到 Mac，<code>limactl list</code> 看它还在跑；<code>limactl stop</code> 关掉', ok: s => !isVM(s) && s.w.hosts.vm && s.w.hosts.vm.started && !s.w.hosts.vm.up}
    ]});
});
SH.cmds.tree0 = SH.cmds.tree;
SH.cmds.tree = function(a, x){ if (x.sh.h.style !== 'mac' && !x.sh.h.pkgs.has('tree')) { x.err('Command \'tree\' not found, but can be installed with:\n\nsudo apt install tree\n'); return 127; } return SH.cmds.tree0(a, x); };

dev('#osDiffFig', fig => {
  const D = [
    ['echo $SHELL', '/bin/zsh', '/bin/bash', '两边默认的 shell 不同。日常敲命令几乎没差别；写脚本时，开头的 <code>#!/bin/bash</code> 或 <code>#!/bin/zsh</code> 决定用哪个（第七章）。'],
    ['ls /', 'Applications  Library  System  Users  Volumes\nbin  cores  dev  etc  home  opt  private  sbin  tmp  usr  var', 'bin   dev  home  lost+found  mnt  proc  run   srv  tmp  var\nboot  etc  lib   media       opt  root  sbin  sys  usr', '根目录长得不一样：Mac 的人住在 <code>/Users</code>，Linux 的人住在 <code>/home</code>；Linux 的 <code>/proc</code>、<code>/sys</code> 是内核“假装”成文件的信息。'],
    ['touch A.txt a.txt; ls', 'A.txt', 'A.txt  a.txt', 'Mac 的硬盘默认<b>不分</b>大小写，第二个 touch 碰到的还是同一个文件；Linux 分大小写，是两个文件。代码里文件名大小写写错，在 Mac 上不出事，到 Linux 上才出事。'],
    ["sed -i 's/a/b/' x.txt", 'sed: 1: "x.txt\n": extra characters at the end of x command', '（没有输出：直接改好了）', 'Mac 的 sed 来自 BSD，<code>-i</code> 后面必须跟一个备份后缀（不要备份就写空字符串 <code>\'\'</code>），于是它把 <code>\'s/a/b/\'</code> 当成了后缀、把文件名当成了命令；Linux 的 GNU sed 不用。第五章讲过。'],
    ['python3 --version', 'Python 3.9.6', 'Python 3.12.3', '两边系统自带的 Python 版本不同。在 Mac 上能跑的代码，用了新版本才有的写法就不能在老版本上跑，反过来也可能。第二十章讲怎样各管各的。'],
    ['brew install tree', '🍺  /opt/homebrew/Cellar/tree/2.2.1: 9 files, 182.6KB', 'Command \'brew\' not found（Ubuntu 上用 sudo apt install tree）', '装软件的工具不同：Mac 用 Homebrew，Ubuntu 用 apt。'],
    ['date -d yesterday', 'date: illegal option -- d\nusage: date [-jnRu] [-I[date|hours|minutes|seconds|ns]] [-f input_fmt]\n            …', 'Mon Dec  8 07:41:02 UTC 2026', '同名的小工具，参数各家不一样：Linux 的 date、stat、sed 是 GNU 写的，Mac 的来自 BSD。网上的命令照抄到 Mac 上报 <code>illegal option</code>，多半就是这个原因。写给两边都要跑的脚本，少用花哨的参数。'],
    ['systemctl status ssh', 'zsh: command not found: systemctl', '● ssh.service - OpenBSD Secure Shell server\n     Loaded: loaded (/usr/lib/systemd/system/ssh.service; enabled; preset: enabled)\n     Active: active (running)', 'Linux 用 systemd 管“一直在后台跑的服务”（第十八章）；Mac 上对应的东西叫 launchd，命令是 <code>launchctl</code>。']
  ];
  const pick = $('.dpick', fig), m = $('.dmac', fig), l = $('.dlin', fig), say = $('.dsay', fig);
  pick.innerHTML = D.map((d, i) => '<button class="btn" data-i="' + i + '"><code>' + esc(d[0]) + '</code></button>').join('');
  const show = i => { const d = D[i]; $$('button', pick).forEach((b, k) => b.classList.toggle('on', k === i)); m.textContent = '% ' + d[0] + '\n' + d[1]; l.textContent = '$ ' + d[0] + '\n' + d[2]; say.innerHTML = d[3]; };
  pick.addEventListener('click', e => { const b = e.target.closest('button'); if (b) show(+b.dataset.i); });
  show(0);
});
