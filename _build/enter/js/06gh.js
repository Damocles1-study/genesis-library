/* ===================== gh：GitHub 的命令行工具（模拟） =====================
   PR 和 issue 共用一套编号，和真 GitHub 一样。CI 是一个假的“跑测试”：
   仓库里有 .github/workflows/*.yml 才会跑；任何 .py 里出现 “# BUG” 就算测试没过。 */
function ghCI(tree){
  if (!Object.keys(tree).some(k => /^\.github\/workflows\/.+\.ya?ml$/.test(k))) return null;
  const hasTests = Object.keys(tree).some(k => /^tests\/test_.*\.py$/.test(k));
  const bad = Object.keys(tree).filter(k => /\.py$/.test(k) && /# BUG/.test(tree[k]));
  for (const f of ghCI.rules) { const r = f(tree); if (r) return Object.assign({name: 'test'}, r); }
  return {name: 'test', ok: hasTests && !bad.length, why: !hasTests ? '没有找到测试文件' : bad.length ? 'FAILED ' + bad[0] + '：测试没有通过' : 'Ran ' + Object.keys(tree).filter(k => /^tests\/test_.*\.py$/.test(k)).reduce((n, k) => n + (tree[k].match(/def test_/g) || []).length, 0) + ' tests … OK'};
}
ghCI.rules = [];
function ghNext(gr){ gr.nextN = (gr.nextN || 0) + 1; return gr.nextN; }
SH.cmds.gh = function(a, x){
  const sh = x.sh, w = gitWorld(sh.w), g = w.gh;
  const out = (s, c) => x.out(s, x.tty ? c : undefined), err = s => x.err(s);
  const sub = a[0], op = a[1];
  const opt = (...n) => { for (const k of n) { const i = a.indexOf(k); if (i >= 0) return a[i + 1]; const e = a.find(v => v.startsWith(k + '=')); if (e) return e.slice(k.length + 1); } return undefined; };
  const fl = f => a.includes(f);
  if (!sub || sub === '--help' || sub === 'help') { out('Work seamlessly with GitHub from the command line.\n\nUSAGE\n  gh <command> <subcommand> [flags]\n\n这本书里用到的：\n  auth     登录：gh auth login / gh auth status\n  repo     仓库：gh repo create / view / clone\n  pr       拉取请求：gh pr create / list / view / checks / merge / checkout\n  issue    问题：gh issue create / list\n  run      CI 运行记录：gh run list\n'); return 0; }
  if (sub === '--version') { out('gh version 2.96.0 (2026-07-02)\nhttps://github.com/cli/cli/releases/tag/v2.96.0\n'); return 0; }
  if (sub === 'auth') {
    if (op === 'status') { if (!g.authed) { err('You are not logged into any GitHub hosts. To log in, run: gh auth login\n'); return 1; } out('github.com\n  ✓ Logged in to github.com account ' + g.user + ' (keyring)\n  - Active account: true\n  - Git operations protocol: https\n  - Token: gho_************************************\n  - Token scopes: \'gist\', \'read:org\', \'repo\', \'workflow\'\n'); return 0; }
    if (op === 'logout') { g.authed = false; out('✓ Logged out of github.com account ' + g.user + '\n'); return 0; }
    if (op === 'login') {
      if (g.authed) { out('（已经登录过了：' + g.user + '。gh auth status 可以看）\n', 'dm'); return 0; }
      out('? Where do you use GitHub? '); out('GitHub.com\n', 'ex');
      out('? What is your preferred protocol for Git operations on this host? '); out('HTTPS\n', 'ex');
      out('? Authenticate Git with your GitHub credentials? '); out('Yes\n', 'ex');
      out('? How would you like to authenticate GitHub CLI? '); out('Login with a web browser\n', 'ex');
      out('\n! First copy your one-time code: '); out('8C3F-21A9\n', 'yl');
      sh.ask('Press Enter to open https://github.com/login/device in your browser... ', (s2, c2) => x.out(s2, c2), (line, o) => {
        o('（浏览器打开了 GitHub 的设备登录页：你在网页上登录、粘贴那串码、点 Authorize。模拟器替你点了）\n', 'dm');
        o('✓ Authentication complete.\n- gh config set -h github.com git_protocol https\n✓ Configured git protocol\n✓ Logged in as ' + g.user + '\n');
        g.authed = true; sh.status = 0; w.emit('gh', {}); w.emit('ran', {sh, line: 'gh auth login'});
      });
      return 0;
    }
    err('unknown command "' + op + '" for "gh auth"\n'); return 1;
  }
  if (!g.authed) { err('To get started with GitHub CLI, please run:  gh auth login\nAlternatively, populate the GH_TOKEN environment variable with a GitHub API authentication token.\n'); return 4; }
  const fr = findRepo(sh, sh.cwd), R = fr && fr.repo;
  const key = R && (ghKey(R.remotes.origin) || null);
  const gr = key && g.repos[key];
  const needRepo = () => { if (!R) { err('failed to run git: fatal: not a git repository (or any of the parent directories): .git\n'); return false; } if (!gr) { err('none of the git remotes configured for this repository point to a known GitHub host. To tell gh about a new GitHub host, please use `gh auth login`\n'); return false; } return true; };
  if (sub === 'repo') {
    if (op === 'create') {
      const name = a.slice(2).find(v => !v.startsWith('-')) || (fr ? P.base(fr.root) : null);
      if (!name) { err('must pass name argument when not running interactively\n'); return 1; }
      const k = name.includes('/') ? name : g.user + '/' + name;
      if (!fl('--public') && !fl('--private') && !fl('--internal')) { err('`--public`, `--private`, or `--internal` required when not running interactively\n'); return 1; }
      if (g.repos[k]) { err('GraphQL: Name already exists on this account (createRepository)\n'); return 1; }
      ghCreate(w, k, {private: fl('--private')});
      out('✓ Created repository ' + k + ' on GitHub\n  https://github.com/' + k + '\n');
      const src = opt('--source', '-s');
      if (src) {
        const sfr = findRepo(sh, sh.abs(src)); if (!sfr) { err('current directory is not a git repository. Run `git init` to initialize it\n'); return 1; }
        const url = 'https://github.com/' + k + '.git'; sfr.repo.remotes[opt('--remote', '-r') || 'origin'] = url; out('✓ Added remote ' + url + '\n');
        if (fl('--push')) { const R2 = sfr.repo, b = R2.head; if (R2.refs[b]) { copyObjs(R2.objs, g.repos[k].objs); g.repos[k].refs[b] = R2.refs[b]; R2.rrefs['origin/' + b] = R2.refs[b]; R2.tracking[b] = 'origin/' + b; out('✓ Pushed commits to ' + url + '\n'); } }
        w.emit('git', {sh, root: sfr.root, repo: sfr.repo});
      }
      w.emit('gh', {repo: k}); return 0;
    }
    if (op === 'view') { if (!needRepo()) return 1; if (fl('--web') || fl('-w')) { out('Opening https://github.com/' + key + ' in your browser.\n'); w.emit('open', {sh, url: 'https://github.com/' + key}); return 0; } const T = gr.refs.main ? gr.objs[gr.refs.main].tree : {}; out(key + '\n' + (T['README.md'] ? '\n' + T['README.md'] : 'This repository does not have a README\n')); return 0; }
    if (op === 'clone') return SH.cmds.git(['clone', 'https://github.com/' + (a[2].includes('/') ? a[2] : g.user + '/' + a[2]) + '.git'].concat(a.slice(3)), x);
    if (op === 'list') { Object.keys(g.repos).forEach(k => out(k + '\t' + (g.repos[k].public ? 'public' : 'private') + '\n')); return 0; }
    err('unknown command "' + op + '" for "gh repo"\n'); return 1;
  }
  if (sub === 'pr') {
    if (!needRepo()) return 1;
    const prs = gr.prs;
    const num = v => { const n = +String(v || '').replace(/^#/, ''); return prs.find(p => p.n === n); };
    const pick = () => { const v = a.slice(2).find(s => !s.startsWith('-') && /^#?\d+$/.test(s)); return v ? num(v) : prs.find(p => p.head === R.head && p.state === 'OPEN'); };
    const checks = p => { const ci = ghCI(gr.objs[gr.refs[p.head]] ? gr.objs[gr.refs[p.head]].tree : {}); return ci; };
    if (op === 'create') {
      const head = opt('--head', '-H') || R.head, base = opt('--base', '-B') || 'main';
      if (!gr.refs[head]) { err('aborted: you must first push the current branch to a remote, or use the --head flag\n'); return 1; }
      if (gr.refs[head] === gr.refs[base] || ancestors(gr.objs, gr.refs[base]).has(gr.refs[head])) { err('pull request create failed: GraphQL: No commits between ' + base + ' and ' + head + ' (createPullRequest)\n'); return 1; }
      if (prs.some(p => p.head === head && p.state === 'OPEN')) { err('a pull request for branch "' + head + '" into branch "' + base + '" already exists:\nhttps://github.com/' + key + '/pull/' + prs.find(p => p.head === head).n + '\n'); return 1; }
      const title = opt('--title', '-t'), body = opt('--body', '-b') || '';
      if (!title && !fl('--fill') && !fl('-f')) { err('must provide `--title` and `--body` (or `--fill`) when not running interactively\n'); return 1; }
      const p = {n: ghNext(gr), title: title || gr.objs[gr.refs[head]].msg.split('\n')[0], body, head, base, state: 'OPEN', author: g.user, comments: []};
      prs.push(p);
      out('\nCreating pull request for ' + head + ' into ' + base + ' in ' + key + '\n\n'); out('https://github.com/' + key + '/pull/' + p.n + '\n');
      w.emit('gh', {repo: key}); return 0;
    }
    if (op === 'list') { const open = prs.filter(p => p.state === 'OPEN'); if (!open.length) { out('no open pull requests in ' + key + '\n'); return 0; } out('\nShowing ' + open.length + ' of ' + open.length + ' open pull request' + (open.length > 1 ? 's' : '') + ' in ' + key + '\n\n'); out('ID  TITLE' + ' '.repeat(18) + 'BRANCH     CREATED AT\n', 'dm'); open.forEach(p => { out(('#' + p.n).padEnd(4), 'ex'); out(p.title.padEnd(22) + ' ' + p.head.padEnd(10) + ' about 1 minute ago\n'); }); return 0; }
    const p = pick(); if (!p) { err('no pull requests found for branch "' + R.head + '"\n'); return 1; }
    if (op === 'view') { const ci = checks(p); out(p.title + ' #' + p.n + '\n'); out((p.state === 'OPEN' ? 'Open' : p.state === 'MERGED' ? 'Merged' : 'Closed') + ' • ' + p.author + ' wants to merge commits into ' + p.base + ' from ' + p.head + '\n', p.state === 'OPEN' ? 'ex' : 'mg'); out('\n' + (p.body || 'No description provided') + '\n\n'); if (ci) out('Checks: ' + (ci.ok ? '1 passing' : '1 failing') + '\n', ci.ok ? 'ex' : 'er'); p.comments.forEach(c => out('\n' + c.who + ' commented:\n  ' + c.t + '\n', 'dm')); out('\nView this pull request on GitHub: https://github.com/' + key + '/pull/' + p.n + '\n', 'dm'); return 0; }
    if (op === 'checks') { const ci = checks(p); if (!ci) { err('no checks reported on the \'' + p.head + '\' branch\n'); return 1; } out(ci.ok ? 'All checks were successful\n' : 'Some checks were not successful\n'); out((ci.ok ? 'pass' : 'fail') + '\t' + ci.name + '\t' + (ci.ok ? '14s' : '12s') + '\t' + ci.why + '\n', ci.ok ? 'ex' : 'er'); return ci.ok ? 0 : 1; }
    if (op === 'checkout') { if (!R.refs[p.head]) { copyObjs(gr.objs, R.objs); R.rrefs['origin/' + p.head] = gr.refs[p.head]; } return SH.cmds.git(['switch', p.head], x); }
    if (op === 'comment') { p.comments.push({who: g.user, t: opt('--body', '-b') || ''}); out('https://github.com/' + key + '/pull/' + p.n + '#issuecomment-1\n'); w.emit('gh', {repo: key}); return 0; }
    if (op === 'close') { p.state = 'CLOSED'; out('✓ Closed pull request ' + key + '#' + p.n + ' (' + p.title + ')\n'); w.emit('gh', {repo: key}); return 0; }
    if (op === 'merge') {
      if (p.state !== 'OPEN') { err('Pull request ' + key + '#' + p.n + ' (' + p.title + ') was already merged\n'); return 1; }
      const ci = checks(p); if (ci && !ci.ok && !fl('--admin')) { err('X Pull request ' + key + '#' + p.n + ' is not mergeable: the base branch policy prohibits the merge.\nTo have the pull request merged after all the requirements have been met, add the `--auto` flag.\n（这个仓库开了“检查没过不许合并”的规矩：先把 CI 修好）\n'); return 1; }
      const how = fl('--squash') || fl('-s') ? 'squash' : fl('--rebase') || fl('-r') ? 'rebase' : 'merge';
      if (!fl('--merge') && !fl('-m') && how === 'merge') { err('--merge, --rebase, or --squash required when not running interactively\n'); return 1; }
      const bh = gr.refs[p.base], hh = gr.refs[p.head];
      const base = mergeBase(gr.objs, bh, hh);
      const m = mergeTrees(treeOf({objs: gr.objs}, base), gr.objs[bh].tree, gr.objs[hh].tree, p.head);
      if (m.bad.length) { err('X Pull request ' + key + '#' + p.n + ' is not mergeable: the merge commit cannot be cleanly created.\n（有冲突：在自己电脑上 git pull 把 main 合进分支、解决冲突、再推上去）\n'); return 1; }
      const fake = {objs: gr.objs, n: (gr.n = (gr.n || 100) + 1)};
      const h = how === 'squash' ? makeCommit(fake, m.tree, [bh], p.title + ' (#' + p.n + ')', g.user + ' <' + g.user + '@users.noreply.github.com>') : makeCommit(fake, m.tree, [bh, hh], 'Merge pull request #' + p.n + ' from ' + g.user + '/' + p.head + '\n\n' + p.title, g.user + ' <' + g.user + '@users.noreply.github.com>');
      gr.refs[p.base] = h; p.state = 'MERGED';
      const closes = [...(p.body || '').matchAll(/\b(close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#(\d+)/ig)].map(m => +m[2]);
      out('✓ ' + (how === 'squash' ? 'Squashed and merged' : 'Merged') + ' pull request ' + key + '#' + p.n + ' (' + p.title + ')\n', 'ex');
      if (fl('--delete-branch') || fl('-d')) { delete gr.refs[p.head]; out('✓ Deleted remote branch ' + p.head + '\n'); if (R.head === p.head) { SH.cmds.git(['switch', p.base], {sh, tty: x.tty, out: () => {}, err: () => {}}); } SH.cmds.git(['pull'], {sh, tty: x.tty, out: () => {}, err: () => {}}); if (R.refs[p.head] && p.head !== R.head) { delete R.refs[p.head]; out('✓ Deleted local branch ' + p.head + ' and switched to branch ' + R.head + '\n'); } delete R.rrefs['origin/' + p.head]; }
      closes.forEach(n => { const i = gr.issues.find(i => i.n === n && i.state === 'OPEN'); if (i) i.state = 'CLOSED'; });
      w.emit('gh', {repo: key}); w.emit('git', {sh, root: fr.root, repo: R}); return 0;
    }
    err('unknown command "' + op + '" for "gh pr"\n'); return 1;
  }
  if (sub === 'issue') {
    if (!needRepo()) return 1;
    if (op === 'create') { const title = opt('--title', '-t'); if (!title) { err('must provide `--title` and `--body` when not running interactively\n'); return 1; } const n = ghNext(gr); gr.issues.push({n, title, body: opt('--body', '-b') || '', state: 'OPEN'}); out('\nCreating issue in ' + key + '\n\nhttps://github.com/' + key + '/issues/' + n + '\n'); w.emit('gh', {repo: key}); return 0; }
    if (op === 'list') { const open = gr.issues.filter(i => i.state === 'OPEN'); if (!open.length) { out('no open issues in ' + key + '\n'); return 0; } out('\nShowing ' + open.length + ' of ' + open.length + ' open issue' + (open.length > 1 ? 's' : '') + ' in ' + key + '\n\n'); open.forEach(i => { out(('#' + i.n).padEnd(4), 'ex'); out(i.title + '\n'); }); return 0; }
    if (op === 'close') { const i = gr.issues.find(i => i.n === +String(a[2]).replace('#', '')); if (!i) { err('issue not found\n'); return 1; } i.state = 'CLOSED'; out('✓ Closed issue ' + key + '#' + i.n + ' (' + i.title + ')\n'); w.emit('gh', {repo: key}); return 0; }
    err('unknown command "' + op + '" for "gh issue"\n'); return 1;
  }
  if (sub === 'run') { if (!needRepo()) return 1; const rows = Object.keys(gr.refs).map(b => [b, ghCI(gr.objs[gr.refs[b]].tree)]).filter(r => r[1]); if (!rows.length) { out('no runs found\n'); return 0; } out('STATUS  TITLE' + ' '.repeat(20) + 'WORKFLOW  BRANCH\n', 'dm'); rows.forEach(([b, ci]) => { out(ci.ok ? '✓' : 'X', ci.ok ? 'ex' : 'er'); out('       ' + gr.objs[gr.refs[b]].msg.split('\n')[0].slice(0, 24).padEnd(25) + 'test      ' + b + '\n'); }); return 0; }
  err('unknown command "' + sub + '" for "gh"\n'); return 1;
};
SH.man.gh = 'gh 不是 Mac 自带的：brew install gh 装上。第一次用先 gh auth login。\n\ngh repo create 名字 --public --source=. --push   把当前仓库放上 GitHub\ngh pr create --title 标题 --body 说明            开一个拉取请求\ngh pr list / view / checks / merge              看、查、合并\ngh issue create / list                          记一个问题';

/* GitHub 网页的样子：仓库首页、PR 列表、检查结果 */
function ghView(box, world, key, opt){
  opt = opt || {};
  gitWorld(world);
  function draw(){
    const gr = world.gh.repos[key];
    if (!gr) { box.innerHTML = '<div class="ghpage"><div class="ghbar">🌐 github.com/' + esc(key) + '</div><div class="ghbody"><b>404</b> 这个仓库还不存在。' + (world.gh.authed ? '' : '（也还没登录 GitHub）') + '</div></div>'; return; }
    const br = Object.keys(gr.refs), mh = gr.refs.main, T = mh ? gr.objs[mh].tree : {};
    const n = mh ? ancestors(gr.objs, mh).size : 0;
    const top = [...new Set(Object.keys(T).map(k => k.split('/')[0] + (k.includes('/') ? '/' : '')))].sort((a, b) => (b.endsWith('/') - a.endsWith('/')) || a.localeCompare(b));
    const ci = mh ? ghCI(T) : null;
    let s = '<div class="ghpage"><div class="ghbar">🌐 github.com/' + esc(key) + ' <span style="margin-left:auto">' + (gr.public ? 'Public' : 'Private') + '</span></div><div class="ghbody">';
    if (!mh) s += '<p style="margin:0">空仓库。照着页面上的提示：<code>git remote add origin …</code> 再 <code>git push -u origin main</code>。</p>';
    else {
      s += '<div style="display:flex;gap:10px;flex-wrap:wrap;font-size:12.5px;color:var(--ink-2);margin-bottom:6px"><span>⑂ ' + br.length + ' branch' + (br.length > 1 ? 'es' : '') + '</span><span>⟲ ' + n + ' commits</span>' + (ci ? '<span class="chk ' + (ci.ok ? 'ok' : 'bad') + '">CI ' + (ci.ok ? '通过' : '没过') + '</span>' : '') + '</div>';
      s += '<div style="font-size:12.5px;margin-bottom:4px"><b>' + esc(gr.objs[mh].author.split(' <')[0]) + '</b> ' + esc(gr.objs[mh].msg.split('\n')[0]) + ' <code>' + short(mh) + '</code></div>';
      s += top.map(f => '<div class="ghfile"><span>' + (f.endsWith('/') ? '📁 ' : '📄 ') + esc(f) + '</span></div>').join('');
    }
    const prs = gr.prs.slice().reverse();
    if (prs.length) s += '<div style="margin-top:8px;font-weight:600">Pull requests</div>' + prs.map(p => { const c = gr.refs[p.head] ? ghCI(gr.objs[gr.refs[p.head]].tree) : null; return '<div class="pr"><span class="st ' + (p.state === 'MERGED' ? 'm' : p.state === 'CLOSED' ? 'c' : '') + '">' + (p.state === 'OPEN' ? 'Open' : p.state === 'MERGED' ? 'Merged' : 'Closed') + '</span> <b>#' + p.n + ' ' + esc(p.title) + '</b> <span style="font-size:12px;color:var(--ink-3)">' + esc(p.head) + ' → ' + esc(p.base) + '</span>' + (c && p.state === 'OPEN' ? '<div class="chk ' + (c.ok ? 'ok' : 'bad') + '">test · ' + esc(c.why) + '</div>' : '') + p.comments.map(m => '<div style="font-size:12.5px;color:var(--ink-2)">💬 ' + esc(m.who) + '：' + esc(m.t) + '</div>').join('') + '</div>'; }).join('');
    if (gr.issues.length) s += '<div style="margin-top:8px;font-weight:600">Issues</div>' + gr.issues.map(i => '<div style="font-size:13px">' + (i.state === 'OPEN' ? '🟢' : '🟣') + ' #' + i.n + ' ' + esc(i.title) + '</div>').join('');
    s += '</div></div>';
    box.innerHTML = s;
  }
  world.on(k => { if (k === 'gh' || k === 'git') draw(); });
  draw();
  return {draw};
}
/* 调试：网址后面加 ?debug 时把几个函数挂到 window 上，方便在浏览器控制台里试 */
if (/[?&]debug/.test(location.search)) window.__E = {makeWorld, Shell, term, gitGraph, ghView, ghCreate, ghCommit, findRepo, lineDiff, merge3, openEditor};
