/* ---------- 第六章 境 ---------- */
dev('#lookFig', fig => {
  const DIRS = {
    '~/bin': ['carpath', 'python3'],
    '/opt/homebrew/bin': ['brew', 'python3', 'git', 'tree', 'rg', 'gh'],
    '/usr/local/bin': [],
    '/usr/bin': ['python3', 'git', 'grep', 'curl', 'ssh', 'which', 'zip', 'sudo'],
    '/bin': ['ls', 'cat', 'cp', 'mv', 'rm', 'pwd', 'echo', 'zsh', 'bash'],
    '/usr/sbin': ['chown', 'sysctl'],
    '/sbin': ['ping', 'mount']
  };
  const NOTE = {'~/bin': '你自己写的小命令（第七章）', '/opt/homebrew/bin': 'Homebrew 装的', '/usr/local/bin': '老式安装包常放这里（英特尔 Mac 的 Homebrew 也在这）', '/usr/bin': '系统自带', '/bin': '系统最基本的命令', '/usr/sbin': '系统管理用', '/sbin': '系统管理用'};
  let path = ['/opt/homebrew/bin', '/usr/local/bin', '/usr/bin', '/bin', '/usr/sbin', '/sbin'];
  let cmd = 'python3', timer = null, step = -1;
  const cb = $('.lkcmd', fig), box = $('.lkbox', fig), say = $('.lksay', fig);
  const CMDS = ['python3', 'git', 'ls', 'tree', 'carpath', 'ping', 'pyhton3'];
  btnRow(cb, CMDS, 0, i => { cmd = CMDS[i]; go(); });
  function draw(){
    const found = path.findIndex(d => DIRS[d].includes(cmd));
    box.innerHTML = '<div class="mono" style="font-size:12.5px;word-break:break-all;margin-bottom:8px;padding:6px 8px;background:var(--paper);border:1px solid var(--rule);border-radius:6px">PATH=' + path.map((d, i) => '<span style="color:' + (i === step ? 'var(--main)' : 'var(--ink)') + ';font-weight:' + (i === step ? 700 : 400) + '">' + esc(d) + '</span>').join('<span class="dim">:</span>') + '</div>' +
      path.map((d, i) => {
        const has = DIRS[d].includes(cmd), cur = i === step, done = step > i || (step === -2 && (found < 0 || i < found)), win = (step === -2 || step >= found) && i === found;
        return '<div style="display:flex;gap:8px;align-items:center;padding:5px 8px;margin:3px 0;border-radius:7px;border:1.5px solid ' + (win ? 'var(--ter)' : cur ? 'var(--main)' : 'var(--rule)') + ';background:' + (win ? 'color-mix(in srgb,var(--ter) 14%,var(--card))' : 'var(--card)') + ';opacity:' + ((step === -2 || step > found) && found >= 0 && i > found ? .45 : 1) + '">' +
          '<span style="flex:none;width:18px;text-align:center">' + (win ? '✓' : cur ? '🔍' : done && !has ? '✗' : '<span class="dim">' + (i + 1) + '</span>') + '</span>' +
          '<div style="flex:1;min-width:0"><div class="mono" style="font-size:13px">' + esc(d) + ' <span class="dim" style="font-family:var(--f-body);font-size:11.5px">' + NOTE[d] + '</span></div><div class="chips" style="margin-top:3px">' + (DIRS[d].length ? DIRS[d].map(c => '<span' + (c === cmd ? ' class="on"' : '') + '>' + c + '</span>').join('') : '<span class="dim" style="border:none">（空）</span>') + '</div></div>' +
          '<span style="flex:none;display:flex;gap:3px"><button class="btn" data-up="' + i + '" title="往前挪" ' + (i ? '' : 'disabled') + '>↑</button><button class="btn" data-dn="' + i + '" title="往后挪" ' + (i < path.length - 1 ? '' : 'disabled') + '>↓</button><button class="btn" data-rm="' + i + '" title="从 PATH 里去掉">✕</button></span></div>';
      }).join('') +
      '<div class="btns" style="margin-top:6px">' + Object.keys(DIRS).filter(d => !path.includes(d)).map(d => '<button class="btn" data-add="' + esc(d) + '">把 ' + esc(d) + ' 加到最前面</button>').join('') + '<button class="btn" data-reset="1">恢复</button></div>';
  }
  function finish(){
    const found = path.findIndex(d => DIRS[d].includes(cmd));
    const all = path.filter(d => DIRS[d].includes(cmd)).map(d => d.replace('~', '/Users/you') + '/' + cmd);
    say.innerHTML = found >= 0 ? '找到了：运行 <code>' + esc(all[0]) + '</code>。' + (all.length > 1 ? '<br><code>which -a ' + cmd + '</code> 会列出 ' + all.length + ' 个：' + all.map(a => '<code>' + esc(a) + '</code>').join('、') + '。排在后面的永远轮不到，除非你调整 PATH 的顺序。' : '') : '找遍了也没有：<code>zsh: command not found: ' + esc(cmd) + '</code>' + (cmd === 'pyhton3' ? '（其实是拼错了）' : cmd === 'carpath' ? '。它在 <code>~/bin</code> 里，可是 <code>~/bin</code> 不在 PATH 里。点上面“加到最前面”。' : cmd === 'tree' ? '' : '');
  }
  function go(){
    clearInterval(timer); step = 0; say.textContent = ''; draw();
    const found = path.findIndex(d => DIRS[d].includes(cmd));
    const end = found >= 0 ? found : path.length - 1;
    timer = setInterval(() => { if (step >= end) { clearInterval(timer); step = -2; draw(); finish(); return; } step++; draw(); }, 420);
  }
  box.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.up) { const i = +b.dataset.up; [path[i - 1], path[i]] = [path[i], path[i - 1]]; }
    else if (b.dataset.dn) { const i = +b.dataset.dn; [path[i + 1], path[i]] = [path[i], path[i + 1]]; }
    else if (b.dataset.rm) path.splice(+b.dataset.rm, 1);
    else if (b.dataset.add) path.unshift(b.dataset.add);
    else if (b.dataset.reset) path = ['/opt/homebrew/bin', '/usr/local/bin', '/usr/bin', '/bin', '/usr/sbin', '/sbin'];
    go();
  });
  go();
});

dev('#t6Fig .tbox', el => {
  const world = makeWorld(), sh = new Shell(world);
  term(el, {world, shell: sh,
    ex: [['echo $HOME', 'echo $HOME'], ['name=小格', 'name=小格'], ['子 shell 看得到吗', 'zsh -c \'echo "孩子看到的：$name"\''], ['export name', 'export name'], ['PATH 拆开看', "echo $PATH | tr : '\\n'"], ['which -a python3', 'which -a python3'], ['brew install tree', 'brew install tree'], ['写进 .zshrc', 'echo \'alias ll="ls -la"\' >> ~/.zshrc'], ['source', 'source ~/.zshrc']],
    tasks: [
      {t: '给变量 <code>name</code> 赋值，再用 <code>echo</code> 把它印出来', ok: (s, l, o) => /^\s*echo\b.*\$\{?name/.test(l) && o.trim().length > 0},
      {t: '用 <code>zsh -c</code> 证明：没 export 的变量孩子看不到，export 之后看得到', ok: (s, l, o) => /zsh\s+-c/.test(l) && s.env.name !== undefined && /孩子看到的：\S/.test(o)},
      {t: '把 PATH 拆成一行一个印出来', ok: (s, l, o) => /\$PATH/.test(l) && /tr/.test(l) && /\n\/usr\/bin\n/.test('\n' + o)},
      {t: '用 Homebrew 装上 <code>tree</code>，再用 <code>which tree</code> 看它装在哪个文件夹', ok: (s, l, o) => /^\s*which\b.*tree/.test(l) && /\/opt\/homebrew\/bin\/tree/.test(o)},
      {t: '用 <code>&gt;&gt;</code> 往 <code>~/.zshrc</code> 里追加一个别名 <code>plan</code>，然后 <code>source</code> 它', ok: s => !!s.alias.plan && /alias plan=/.test((s.node(s.home + '/.zshrc') || {}).s || '')},
      {t: '试试把 PATH 弄坏：<code>export PATH=/nothing</code>，再 <code>ls</code>（然后用 <code>export PATH=/usr/bin:/bin</code> 救回来）', ok: (s, l, o) => /command not found: ls/.test(o)}
    ]});
});
