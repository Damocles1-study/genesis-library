/* ---------- 第七章 权 ---------- */
dev('#permFig', fig => {
  let bits = [1, 1, 0, 1, 0, 0, 1, 0, 0]; // 644
  let isDir = false;
  const PRE = [['644', '普通文件'], ['755', '脚本、文件夹'], ['600', '私密文件'], ['700', '私密文件夹'], ['777', '谁都能改'], ['400', '只读的私钥']];
  const pre = $('.pmpre', fig), grid = $('.pmgrid', fig), out = $('.pmout', fig);
  pre.innerHTML = PRE.map(p => '<button class="btn" data-o="' + p[0] + '"><b class="mono">' + p[0] + '</b> <span class="dim" style="font-size:12px">' + p[1] + '</span></button>').join('') + '<label style="font-size:13px;margin-left:6px"><input type="checkbox" class="pmd"> 这是一个文件夹</label>';
  pre.addEventListener('click', e => { const b = e.target.closest('[data-o]'); if (!b) return; const o = b.dataset.o; bits = []; for (const ch of o) { const v = +ch; bits.push(v & 4 ? 1 : 0, v & 2 ? 1 : 0, v & 1 ? 1 : 0); } draw(); });
  $('.pmd', fig).addEventListener('change', e => { isDir = e.target.checked; draw(); });
  const L = 'rwx', WHO = ['主人（你）', '同组的人', '其他所有人'];
  function draw(){
    const oct = [0, 1, 2].map(g => bits[g * 3] * 4 + bits[g * 3 + 1] * 2 + bits[g * 3 + 2]).join('');
    const str = (isDir ? 'd' : '-') + bits.map((b, i) => b ? L[i % 3] : '-').join('');
    grid.innerHTML = '<div style="display:flex;gap:14px;flex-wrap:wrap;align-items:flex-end">' + [0, 1, 2].map(g => '<div><div class="dim" style="font-size:12px;margin-bottom:3px">' + WHO[g] + '</div><div class="perm">' + [0, 1, 2].map(k => '<button class="' + (bits[g * 3 + k] ? 'on' : '') + '" data-b="' + (g * 3 + k) + '" title="' + ['读', '写', '执行'][k] + '">' + (bits[g * 3 + k] ? L[k] : '-') + '</button>').join('') + '</div><div class="perm">' + [4, 2, 1].map((v, k) => '<span class="lab">' + (bits[g * 3 + k] ? v : 0) + '</span>').join('') + '</div><div style="text-align:center;font-family:var(--f-mono);font-size:22px;font-weight:700;color:var(--main)">' + oct[g] + '</div></div>').join('') + '</div>';
    const can = g => { const r = bits[g * 3], w = bits[g * 3 + 1], x = bits[g * 3 + 2]; if (isDir) return [r && '列出里面有什么', w && x && '在里面建、删、改名', x && '用 cd 进去'].filter(Boolean); return [r && '看内容', w && '修改', x && (r ? '运行它' : '运行它（但脚本要能读才能运行，所以实际上跑不了）')].filter(Boolean); };
    out.innerHTML = '<pre class="out">' + str + '   1 you  staff  220 Dec  8 10:31 ' + (isDir ? 'secrets' : 'run.sh') + '</pre><p style="margin:4px 0"><code>chmod ' + oct + ' ' + (isDir ? 'secrets' : 'run.sh') + '</code></p><ul class="plain" style="font-size:14px">' + [0, 1, 2].map(g => { const c = can(g); return '<li><b>' + WHO[g] + '</b>：' + (c.length ? c.join('、') : '什么都不能做') + '</li>'; }).join('') + '</ul>' +
      (oct === '777' ? '<p class="note" style="color:var(--main)">任何人都能改它、运行它。如果它是一个脚本，别人可以往里塞一行坏命令，等你下次运行时一起执行。</p>' : oct[2] !== '0' && bits[7] ? '<p class="note" style="color:var(--main)">其他所有人都能写。共享电脑或服务器上，这通常不是你想要的。</p>' : oct === '600' || oct === '400' ? '<p class="note">ssh 私钥要求就是这样：只有主人能读。权限再宽一点，ssh 会拒绝使用它（第十六章）。</p>' : '');
  }
  grid.addEventListener('click', e => { const b = e.target.closest('[data-b]'); if (b) { bits[+b.dataset.b] ^= 1; draw(); } });
  draw();
});

dev('#t7Fig .tbox', el => {
  const world = makeWorld(), sh = new Shell(world);
  const home = sh.node(sh.home);
  home.c['hello.sh'] = fnode('#!/bin/zsh\n# 我的第一个脚本\necho 你好，我是脚本\necho 我住在 $HOME\n', {mode: 'rw-r--r--'});
  sh.procs = [[1, '??', '/sbin/launchd'], [412, '??', '/System/Library/CoreServices/Finder.app'], [901, 'ttys000', '-zsh'], [3377, 'ttys001', 'python3 loop.py'], [3402, 'ttys001', '-zsh']];
  term(el, {world, shell: sh,
    ex: [['ls -l hello.sh', 'ls -l hello.sh'], ['./hello.sh', './hello.sh'], ['chmod +x', 'chmod +x hello.sh'], ['sudo whoami', 'sudo whoami'], ['ps aux', 'ps aux'], ['top', 'top'], ['kill 3377', 'kill 3377'], ['后台 sleep', 'sleep 100 &'], ['jobs', 'jobs']],
    tasks: [
      {t: '运行 <code>./hello.sh</code>，读一读为什么不行', ok: (s, l, o) => /permission denied/.test(o)},
      {t: '给它加上执行权限，用 <code>ls -l</code> 确认出现了 x', ok: (s, l, o) => /^\s*ls\s+-l/.test(l) && /rwx.*hello\.sh/.test(o)},
      {t: '再运行一次，看到“你好”', ok: (s, l, o) => /你好，我是脚本/.test(o)},
      {t: '用 <code>sudo whoami</code> 看看 sudo 借来的是谁的身份', ok: (s, l, o) => /^\s*root\s*$/m.test(o)},
      {t: '用 <code>ps aux</code> 找到那个 <code>loop.py</code> 的 PID，用 <code>kill</code> 停掉它', ok: s => !s.procs.some(r => /loop\.py/.test(r[2]))},
      {t: '用 <code>chmod 600</code> 把 <code>.zshrc</code> 改成只有自己能读写', ok: s => (s.node(s.home + '/.zshrc') || {}).mode === 'rw-------'}
    ]});
});
