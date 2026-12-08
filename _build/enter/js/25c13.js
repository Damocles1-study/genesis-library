/* ---------- 第十三章：GitHub 和远程仓库 ---------- */
dev('#remoteFig', fig => {
  const {w, sh} = cpWorld({git: 4});
  const KEY = 'you/carpath', proj = sh.home + '/projects/carpath';
  const R = () => { const f = findRepo(sh, proj); return f && f.repo; };
  const GR = () => w.gh && w.gh.repos[KEY];
  let mateH = null, sawReject = false;
  const p = gitPanel(fig, {world: w, shell: sh, gh: KEY, cls: 'short',
    ex: [['brew install gh', 'brew install gh'], ['gh auth login', 'gh auth login'], ['gh repo create carpath --private --source=. --push', 'gh repo create carpath --private --source=. --push'], ['git remote -v', 'git remote -v'], ['git status', 'git status'], ['git log --oneline --graph --all', 'git log --oneline --graph --all']],
    tasks: [
      {t: '<code>brew install gh</code>：装上 GitHub 的命令行工具', ok: s => !!s.node('/opt/homebrew/bin/gh')},
      {t: '<code>gh auth login</code>：模拟器替你回答了四个问题；看到 Press Enter 时按一次回车（假装在浏览器里授权了）', ok: () => !!(w.gh && w.gh.authed)},
      {t: '<code>gh repo create carpath --private --source=. --push</code>：右下角的“GitHub”出现了你的文件', ok: () => !!(GR() && GR().refs.main)},
      {t: '<code>git remote -v</code>：看到 origin 指向哪里', ok: (s, line, o) => /^\s*git remote -v/.test(line) && /origin/.test(o)},
      {t: '点上面的“队友推了一次”；然后改一下 TODO.md（比如 <code>echo "- [ ] 写网页" &gt;&gt; TODO.md</code>），<code>git commit -am "…"</code>，<code>git push</code>：被拒绝', ok: (s, line, o) => { if (mateH && /^\s*git push/.test(line) && /rejected/.test(o)) sawReject = true; return sawReject; }},
      {t: '<code>git pull</code>（第一次会让你先设 <code>git config --global pull.rebase false</code>）：队友的提交合进来了', ok: () => { const r = R(); return r && mateH && r.objs[mateH] && ancestors(r.objs, r.refs.main).has(mateH) && r.objs[r.refs.main].parents.length === 2; }},
      {t: '再 <code>git push</code>：右下角的提交数和你本机一样了', ok: () => { const r = R(), g = GR(); return r && g && mateH && g.refs.main === r.refs.main && g.refs.main !== mateH; }}
    ]});
  const say = document.createElement('p'); say.className = 'msay'; say.style.cssText = 'min-height:1.4em;margin:.3em 0;color:var(--ink-3);font-size:13px';
  $('.mate', fig).after(say);
  $('.mate', fig).addEventListener('click', e => {
    if (!e.target.closest('button')) return;
    const g = GR();
    if (!g || !g.refs.main) { say.textContent = '先把仓库推到 GitHub 上（前三个任务），队友才有地方推。'; return; }
    const tree = g.objs[g.refs.main].tree;
    mateH = ghCommit(w, KEY, {'README.md': (tree['README.md'] || '') + '\n队友：顺手加了一句说明。\n'}, '队友：README 加一句', 'Mate <mate@example.com>');
    say.textContent = '队友在另一台电脑上提交并推了一次：GitHub 上多了一个提交，你本机还不知道。';
    p.redraw();
  });
});

dev('#keyFig', fig => {
  const K = [
    ['~/.ssh/id_ed25519', 0, '私钥。谁拿到它，谁就能以你的身份登录 GitHub 和你的服务器。'],
    ['~/.ssh/id_ed25519.pub', 1, '公钥，本来就是交给别人的“锁”。放进 GitHub 设置、服务器的 authorized_keys 都没问题。'],
    ['.env（里面写着 API_KEY=…）', 0, '密钥文件。它应该写进 .gitignore，再提供一个不含真值的 .env.example 告诉别人要填哪些项。'],
    ['carpath/plan.py', 1, '你的代码，就是要放上去的东西。'],
    ['myserver.pem（云服务器给你下载的）', 0, '也是私钥，只是换了个格式和名字。'],
    ['~/.zsh_history', 0, '你敲过的每一条命令，里面可能有你在命令行上输入过的令牌和密码。'],
    ['grid.txt', 1, '地图数据，没有秘密。'],
    ['config.json（里面有 "token": "ghp_…"）', 0, 'ghp_ 开头是 GitHub 的个人令牌。代码里要用的话，从环境变量读。'],
    ['.gitignore', 1, '它本身应该提交：让每个 clone 的人都忽略同样的文件。'],
    ['~/.git-credentials', 0, '如果你让 git 用明文保存过密码或令牌，就在这个文件里。Mac 上用钥匙串（osxkeychain）就不会有它。']
  ];
  const box = $('.kgrid', fig), say = $('.ksay', fig);
  let right = 0, done = 0;
  box.innerHTML = K.map((k, i) => '<div class="kc" data-i="' + i + '"><code>' + esc(k[0]) + '</code><div class="btns"><button class="btn" data-v="1">可以</button><button class="btn" data-v="0">绝不</button></div><p class="kw"></p></div>').join('');
  box.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    const c = b.closest('.kc'); if (c.classList.contains('ok') || c.classList.contains('bad')) return;
    const k = K[+c.dataset.i], ok = +b.dataset.v === k[1];
    c.classList.add(ok ? 'ok' : 'bad'); b.classList.add('on');
    $('.kw', c).innerHTML = (ok ? '✓ ' : '✗ ') + (k[1] ? '可以推上去。' : '<b>绝不上传。</b>') + esc(k[2]);
    done++; if (ok) right++;
    say.textContent = done === K.length ? '十个都看完了：答对 ' + right + ' 个。记法：不带 .pub 的钥匙、.pem、.env、带 token 的配置、命令历史，统统不进 git。' : '已看 ' + done + ' / ' + K.length + '，答对 ' + right + '。';
  });
});
