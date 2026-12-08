/* ---------- 第十二章：分支 ---------- */
dev('#brFig', fig => {
  const {w, sh} = cpWorld({git: 3});
  const proj = sh.home + '/projects/carpath';
  const R = () => { const f = findRepo(sh, proj); return f && f.repo; };
  const has = p => !!sh.node(proj + '/' + p);
  const astarC = () => { const r = R(); return r && Object.values(r.objs).find(c => /A\*/.test(c.msg)); };
  let sawGone = false;
  w.on(k => { if (k === 'git' && R() && R().head === 'main' && astarC() && !has('tests')) sawGone = true; });
  const p = gitPanel(fig, {world: w, shell: sh, cls: 'short',
    ex: [['git branch', 'git branch'], ['git status', 'git status'], ['git log --oneline --graph --all', 'git log --oneline --graph --all'], ['ls', 'ls']],
    tasks: [
      {t: '<code>git switch -c astar</code>：开一个新分支（提交图上多出一张 astar 便签）', ok: () => R() && (R().head === 'astar' || !!R().refs.astar || !!astarC())},
      {t: '<code>cd ..</code>，用 <code>curl -fLO</code> 下载第二版、<code>tar -xzf … --exclude carpath/README.md</code> 解压（命令见下面的主线第 12 步）：访达里出现 <code>tests</code>', ok: () => has('tests/test_plan.py')},
      {t: '回到 carpath，<code>python3 -m unittest</code>：四个测试都过', ok: (s, line, o) => /unittest/.test(line) && /\nOK/.test(o)},
      {t: '<code>git add .</code> 再 <code>git commit -m "加 A* 和测试"</code>：圆点长在 astar 上', ok: () => { const r = R(), c = astarC(); return r && c && r.refs.astar === c.h; }},
      {t: '<code>git switch main</code>：看访达，<code>tests</code> 消失了', ok: () => sawGone},
      {t: '<code>git merge astar</code>：快进（Fast-forward），<code>tests</code> 回来了', ok: () => { const r = R(), c = astarC(); return r && c && r.head === 'main' && r.refs.main === c.h && has('tests'); }},
      {t: '<code>git branch -d astar</code>：便签撕掉，提交还在', ok: () => { const r = R(), c = astarC(); return r && c && !r.refs.astar && r.refs.main === c.h; }}
    ]});
  const t = p.t;
  finderView($('.fbox', fig), w, {shell: t.sh, start: proj, follow: true});
});

dev('#conflictFig', fig => {
  const C = [
    {name: 'README 末尾各加一句', file: 'README.md',
      base: ['地图 grid.txt：`.` 空地，`#` 墙，`S` 起点，`G` 终点，格子之间用空格隔开。'],
      ours: ['主线：地图里没有起点要报错'], theirs: ['试验：换一张更大的地图'], tb: 'try',
      why: ['main 上的提交说明：“主线：README 写上起点检查”', 'try 上的提交说明：“试验：README 写上大地图”'],
      mine: ['主线：地图里没有起点要报错', '试验：换一张更大的地图'],
      best: 'both', say: {ours: '大地图那句丢了。两边说的是两件不相干的事，没理由扔掉一边。', theirs: '起点检查那句丢了。两边说的是两件不相干的事。', both: '对。两边各加了一句不相干的话，两句都留，只是要定个先后。', mine: '可以，这里自己写和“两边都要”结果一样。'}},
    {name: '同一个数改成了不同的值', file: 'carpath/drive.py', py: true,
      base: ['MAX_SPEED = 1.0'],
      ours: ['LOOKAHEAD = 1.5      # 往前看 1.5 格，转弯不冲出去'], theirs: ['LOOKAHEAD = 2.0      # 往前看 2 格，开得更顺'], tb: 'ai/smooth',
      why: ['main：“修好急转弯冲出路面：前视距离缩短到 1.5”', 'ai/smooth：“前视距离加大到 2.0，路线更平滑”'],
      mine: ['LOOKAHEAD = 1.5      # 往前看 1.5 格：2.0 在急转弯会冲出路面（见 main 上的修复）'],
      best: 'mine', say: {ours: '能跑，但 AI 那边想让路线更平滑的理由你还没回应。可以接受，最好在说明里写一句为什么不用 2.0。', theirs: '危险：main 上刚修好的“急转弯冲出去”又回来了。AI 不知道那次修复。', both: '不行：同一个名字赋值两次，后面那行会覆盖前面的，等于悄悄选了 2.0，还让人看不懂。', mine: '好。两边改的是同一个数，谁都不完全对时，自己定一个值并把理由写下来。真遇到这种事，最好跑一下测试或者让小车实际开一圈再定。'}},
    {name: '.gitignore 各加了几行', file: '.gitignore',
      base: ['__pycache__/', '.DS_Store'],
      ours: ['*.log', '.env'], theirs: ['.venv/', '*.log'], tb: 'setup',
      why: ['main：“忽略日志和密钥文件”', 'setup：“忽略虚拟环境和日志”'],
      mine: ['*.log', '.env', '.venv/'],
      best: 'mine', say: {ours: '.venv/ 没了，以后虚拟环境里几千个文件会出现在 git status 里。', theirs: '.env 没了：密钥文件可能被提交上去，这个最要紧。', both: '能用，但 *.log 出现了两次。不出错，只是不整齐。', mine: '好：两边的并起来，去掉重复的一行。'}}
  ];
  const pick = $('.cpick', fig), view = $('.cview', fig), act = $('.cact', fig), say = $('.csay', fig);
  let cur = 0, mode = null;
  pick.innerHTML = C.map((c, i) => '<button class="btn" data-i="' + i + '">' + esc(c.name) + '</button>').join('');
  act.innerHTML = [['ours', '留上面（我们的）'], ['theirs', '留下面（他们的）'], ['both', '两边都要'], ['mine', '自己写一个'], ['commit', '如果不改就提交上去']].map(a => '<button class="btn" data-a="' + a[0] + '">' + a[1] + '</button>').join('');
  const row = (s, c) => '<div' + (c ? ' class="' + c + '"' : '') + '>' + (s ? esc(s) : ' ') + '</div>';
  function draw(){
    const c = C[cur];
    $$('button', pick).forEach(b => b.classList.toggle('on', +b.dataset.i === cur));
    $$('button', act).forEach(b => b.classList.toggle('on', b.dataset.a === mode));
    let h = '<div style="color:var(--ink-3);padding:4px 10px">' + esc(c.file) + '</div>' + c.base.map(s => row(s)).join('');
    if (!mode || mode === 'commit') h += row('<<<<<<< HEAD', 'mk') + c.ours.map(s => row(s, 'o')).join('') + row('=======', 'mk') + c.theirs.map(s => row(s, 't')).join('') + row('>>>>>>> ' + c.tb, 'mk');
    else { const L = mode === 'ours' ? c.ours : mode === 'theirs' ? c.theirs : mode === 'both' ? c.ours.concat(c.theirs) : c.mine; h += L.map(s => row(s, 'n')).join(''); }
    view.innerHTML = h;
    if (!mode) say.innerHTML = '<span style="color:var(--blue)">■</span> 我们的（main）　<span style="color:var(--ter)">■</span> 他们的（' + esc(c.tb) + '）<br>' + c.why.map(esc).join('<br>');
    else if (mode === 'commit') say.innerHTML = c.py ? '提交上去以后，跑程序：<pre class="out" style="margin:.4em 0">  File "/Users/you/projects/carpath/carpath/drive.py", line 2\n    &lt;&lt;&lt;&lt;&lt;&lt;&lt; HEAD\n    ^\nSyntaxError: invalid syntax</pre>记号本身就是语法错误。提交前 <code>grep -rn \'&lt;&lt;&lt;&lt;&lt;&lt;&lt;\' .</code> 一下。' : '这个文件不是程序，不会报错，但 git 会把 <code>&lt;&lt;&lt;&lt;&lt;&lt;&lt; HEAD</code> 这几行当作正常内容存进去，以后每个人打开都看到一堆记号。' + (c.file === '.gitignore' ? '而且 <code>.gitignore</code> 会把 <code>=======</code> 当成一条规则。' : '');
    else say.innerHTML = (mode === c.best ? '<b style="color:var(--ter)">✓</b> ' : '') + esc(c.say[mode]) + ' 接下来：<code>git add ' + esc(c.file) + '</code>，等所有冲突文件都解决了再 <code>git commit</code>。';
  }
  pick.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; cur = +b.dataset.i; mode = null; draw(); });
  act.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; mode = b.dataset.a; draw(); });
  draw();
});

dev('#t12Fig', fig => {
  const {w, sh} = cpWorld({git: 3});
  const R = () => repoAt(sh);
  const readme = s => fileAt(s, 'README.md') || '';
  let sawConflict = false, sawStatus = false;
  w.on((k, d) => { if (k === 'ran' && /^\s*git merge\s+try/.test(d.line) && R() && R().merging) sawConflict = true; });
  const mergeC = () => { const r = R(); if (!r) return null; const c = r.objs[headHash(r)]; return c && c.parents.length === 2 ? c : null; };
  gitPanel(fig, {world: w, shell: sh, cls: 'short',
    ex: [['git switch -c try', 'git switch -c try'], ['echo "试验：换一张更大的地图" >> README.md', 'echo "试验：换一张更大的地图" >> README.md'], ['git commit -am "试验：README 写上大地图"', 'git commit -am "试验：README 写上大地图"'], ['git switch main', 'git switch main'], ['echo "主线：地图里没有起点要报错" >> README.md', 'echo "主线：地图里没有起点要报错" >> README.md'], ['git commit -am "主线：README 写上起点检查"', 'git commit -am "主线：README 写上起点检查"'], ['git merge try', 'git merge try'], ['git status', 'git status'], ['nano README.md', 'nano README.md'], ['git add README.md', 'git add README.md'], ['git commit', 'git commit'], ['git log --oneline --graph --all', 'git log --oneline --graph --all']],
    tasks: [
      {t: '开分支 try，往 README 末尾加一句，提交（可以点下面的按钮）', ok: () => { const r = R(); return r && r.refs.try && r.refs.try !== r.refs.main && /试验/.test(treeOf(r, r.refs.try)['README.md'] || ''); }},
      {t: '切回 main，也往 README 末尾加一句不一样的，提交：提交图分了叉', ok: () => { const r = R(); return r && r.refs.try && !ancestors(r.objs, r.refs.main).has(r.refs.try) && !ancestors(r.objs, r.refs.try).has(r.refs.main); }},
      {t: '<code>git merge try</code>：看到 CONFLICT', ok: () => sawConflict},
      {t: '<code>git status</code>：README.md 是 both modified', ok: (s, line, o) => { if (/^\s*git status/.test(line) && /both modified/.test(o)) sawStatus = true; return sawStatus; }},
      {t: '<code>nano README.md</code>，用 <kbd>⌃K</kbd> 剪掉三行记号（两句都留），存好', ok: s => sawConflict && !/^(<{7}|={7}|>{7})/m.test(readme(s)) && /试验/.test(readme(s)) && /主线/.test(readme(s))},
      {t: '<code>git add README.md</code>，<code>git commit</code>（编辑器里直接保存退出）：图上出现一个有两个父亲的圆点', ok: () => !!mergeC()},
      {t: '<code>git branch -d try</code>', ok: () => { const r = R(); return r && mergeC() && !r.refs.try; }}
    ]});
});
