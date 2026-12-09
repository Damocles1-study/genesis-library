/* ---------- 第十六章：ssh ---------- */
dev('#sshFig', fig => {
  const {w, mac} = p3World({});
  const onLab = s => s.h.key === 'lab';
  const labKeys = () => { const n = loginShell(w, 'lab', 'root').node('/home/you/.ssh/authorized_keys'); return n ? n.s.trim() : ''; };
  term($('.tbox', fig), {world: w, shell: mac,
    ex: [['ssh you@192.168.64.5', 'ssh you@192.168.64.5'], ['yes', 'yes'], ['lab-pass', 'lab-pass'], ['hostname', 'hostname'], ['exit', 'exit'], ['ls -la ~/.ssh', 'ls -la ~/.ssh'], ['ssh-keygen -t ed25519 -C "my mac"', 'ssh-keygen -t ed25519 -C "my mac"'], ['（回车）', ''], ['ssh-copy-id you@192.168.64.5', 'ssh-copy-id you@192.168.64.5'], ['写 ~/.ssh/config', "printf 'Host lab\\n    HostName 192.168.64.5\\n    User you\\n' > ~/.ssh/config"], ['ssh lab', 'ssh lab'], ['ssh lab uptime', 'ssh lab uptime'], ['cat ~/.ssh/id_ed25519.pub', 'cat ~/.ssh/id_ed25519.pub']],
    tasks: [
      {t: '<code>ssh you@192.168.64.5</code>：第一次连，问指纹时输入 <code>yes</code>，再输 lab 的密码 <code>lab-pass</code>', ok: s => onLab(s)},
      {t: '在 lab 上敲 <code>hostname</code>，再 <code>exit</code> 回到 Mac', ok: (s, l) => !onLab(s) && /^\s*exit/.test(l)},
      {t: '<code>ssh-keygen -t ed25519 -C "my mac"</code>：三个问题都直接回车（真用的时候给钥匙设一个 passphrase）', ok: s => !!s.w.hosts.mac.root.c.Users.c.you.c['.ssh'].c['id_ed25519.pub']},
      {t: '<code>ssh-copy-id you@192.168.64.5</code>：把公钥装到 lab（最后一次输 lab 的密码）', ok: () => labKeys().length > 0},
      {t: '写好 <code>~/.ssh/config</code>（点按钮就行），然后 <code>ssh lab</code>：这次不问密码了', ok: (s, l) => onLab(s) && /^ssh\s+lab$/.test(mac._lastSsh || '')},
      {t: '<code>exit</code> 回来，<code>ssh lab uptime</code>：只跑一条命令，跑完自动回到 Mac', ok: (s, l, o) => !onLab(s) && /^\s*ssh\s+lab\s+uptime/.test(l) && /load average/.test(o)}
    ],
    onRun: (s, l) => { if (/^\s*ssh\s/.test(l)) mac._lastSsh = l.trim(); }
  });
});

dev('#rsyncFig', fig => {
  const SRC = ['carpath/', '  README.md', '  grid.txt', '  carpath/', '    plan.py', '    web.py', '  .git/', '    （几百个文件）'];
  const OPT = [['slash', '源后面加斜杠 /'], ['exg', '--exclude .git'], ['del', '--delete'], ['dry', '-n 演习']];
  const st = {slash: true, exg: true, del: false, dry: false};
  const pick = $('.rspick', fig);
  pick.innerHTML = OPT.map(o => '<button class="btn" data-k="' + o[0] + '">' + o[1] + '</button>').join('');
  const draw = () => {
    $$('button', pick).forEach(b => b.classList.toggle('on', st[b.dataset.k]));
    $('.rscmd', fig).textContent = '% rsync -av' + (st.dry ? 'n' : '') + (st.del ? ' --delete' : '') + (st.exg ? ' --exclude .git' : '') + ' carpath' + (st.slash ? '/' : '') + ' lab:carpath/';
    $('.rsa', fig).textContent = SRC.join('\n');
    const items = [['README.md', 1], ['grid.txt', 1], ['carpath/', 1], ['  plan.py', 2], ['  web.py', 2]].concat(st.exg ? [] : [['.git/', 1], ['  （几百个文件）', 2]]);
    const tag = (t, cls) => cls ? '<span class="' + cls + '">' + esc(t) + '</span>' : esc(t);
    const newCls = st.dry ? '' : 'add';
    let out = ['~/', '  carpath/'];
    if (st.slash) {
      // 内容倒进 lab:carpath/
      out.push('    README.md（旧的，被更新）');
      out.push('    ' + tag('old.txt', st.del && !st.dry ? 'del' : ''));
      items.filter(i => i[0] !== 'README.md').forEach(i => out.push('    ' + tag(i[0], newCls)));
    } else {
      out.push('    README.md（旧的，没动）', '    old.txt');
      out.push('    ' + tag('carpath/', newCls));
      items.forEach(i => out.push('      ' + tag(i[0], newCls)));
      if (st.del && !st.dry) { out[out.length - items.length - 3] = '    ' + tag('README.md', 'del'); out[out.length - items.length - 2] = '    ' + tag('old.txt', 'del'); }
    }
    $('.rsb', fig).innerHTML = out.map(l => l.startsWith('    ') || l.startsWith('  ') ? l : esc(l)).join('\n');
    let say = st.slash ? '源结尾有斜杠：把 <code>carpath</code> <b>里面的东西</b>放进 lab 的 <code>carpath/</code>，两边一一对应。这通常是你想要的。' : '源结尾没有斜杠：把 <code>carpath</code> <b>这个文件夹本身</b>放进 lab 的 <code>carpath/</code>，于是多了一层 <code>carpath/carpath/</code>。';
    if (st.del) say += st.slash ? ' 加了 <code>--delete</code>：lab 那边多出来的 <code>old.txt</code> 被删掉，两边一模一样。' : ' 加了 <code>--delete</code> 又没加斜杠：rsync 认为目标里只该有一个 <code>carpath/</code>，<span class="wr">原来的 README.md 和 old.txt 都被删了</span>。斜杠写错再加 --delete，是最常见的事故。';
    if (st.dry) say += ' 加了 <code>-n</code>：上面只是“会发生什么”的清单，什么都没真的传、真的删。先演习，看清楚了再去掉 <code>n</code>。';
    if (!st.exg) say += ' 没排除 <code>.git</code>：几百个仓库内部文件也传过去了，服务器上用不着它们。';
    $('.rssay', fig).innerHTML = say;
  };
  pick.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; st[b.dataset.k] = !st[b.dataset.k]; draw(); });
  draw();
});

dev('#keyWhereFig', fig => {
  const K = [
    ['~/.ssh/id_ed25519', '私钥', 'mac-no', '在你的 Mac 上，谁都不给。权限 600。'],
    ['~/.ssh/id_ed25519.pub', '公钥', 'mac-yes', '在你的 Mac 上生成，可以给任何人：装到服务器、贴到 GitHub 都行。'],
    ['~/.ssh/authorized_keys', '装着的锁', 'srv-yes', '在服务器上，每行一把公钥。里面都是公钥，被人看到不要紧，但不能让别人<b>改</b>（谁能写进一行，谁就能进来）。'],
    ['~/.ssh/known_hosts', '认识的服务器', 'mac-yes', '在你的 Mac 上，记着连过的机器的指纹。不是秘密，但会暴露你连过哪些地址。'],
    ['/etc/ssh/ssh_host_ed25519_key', '服务器的身份私钥', 'srv-no', '在服务器上，只有 root 能读。泄露了，别人就能冒充这台服务器。']
  ];
  const A = [['mac-no', '在 Mac 上 · 绝不给人'], ['mac-yes', '在 Mac 上 · 可以给人'], ['srv-yes', '在服务器上 · 看到没关系'], ['srv-no', '在服务器上 · 绝不给人']];
  $('.kgrid', fig).innerHTML = K.map((k, i) => '<div class="kc" data-i="' + i + '"><code>' + k[0] + '</code><div style="font-size:13px;color:var(--ink-3)">' + k[1] + '</div><div class="btns">' + A.map(a => '<button class="btn" data-a="' + a[0] + '" style="font-size:12px">' + a[1] + '</button>').join('') + '</div><p class="kw"></p></div>').join('');
  $('.kgrid', fig).addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    const c = b.closest('.kc'), k = K[+c.dataset.i], ok = b.dataset.a === k[2];
    c.className = 'kc ' + (ok ? 'ok' : 'bad');
    $('.kw', c).innerHTML = (ok ? '对。' : '不对：' + A.find(a => a[0] === k[2])[1] + '。') + k[3];
  });
});
