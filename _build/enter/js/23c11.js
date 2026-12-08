/* ---------- 第十一章：后悔药 ---------- */
dev('#undoFig', fig => {
  const U = [
    ['改坏了一个文件，还没 add', 'git restore 文件名', '工作区', 'bad', '你的改动会永远消失（它从没进过 git）。先 git diff 文件名 看一眼要丢的是什么。'],
    ['不小心 add 了不该 add 的文件', 'git restore --staged 文件名', '暂存区', 'ok', '只是从取景框里拿出来，文件本身一个字不动。'],
    ['刚提交，说明写错了 / 漏了一个文件（还没推到网上）', 'git add 漏的文件\ngit commit --amend -m "新说明"', '最近一次提交', 'mid', '旧的那次提交被替换，号码会变。推到网上以后别这样做。'],
    ['一个错误的提交，已经推到网上了', 'git revert 号码', '新增一次提交', 'ok', '历史只增不减，别人拉下来也不会乱。'],
    ['提交早了，想撤销提交、改动留着再加点东西', 'git reset --soft HEAD~1', '分支指向', 'ok', '改动原样留在暂存区，没有任何东西丢失。'],
    ['AI 改得一塌糊涂，全部不要了（都还没提交）', 'git status          # 先看\ngit restore .\ngit clean -n        # 看它新建了哪些文件\ngit clean -f', '工作区', 'bad', '所有没提交的改动和新文件都会消失。确认里面没有你自己的东西。'],
    ['AI 已经连着提交了好几次，想回到它动手之前（还没推）', 'git log --oneline   # 找到它动手前那一次\ngit reset --hard 号码', '分支 + 暂存区 + 工作区', 'mid', '那几次提交从历史里“消失”，但 reflog 里还找得回来；没提交的改动会丢。'],
    ['改到一半，要先去修别的急事', 'git stash -u\n# …修急事、提交…\ngit stash pop', '工作区收进抽屉', 'ok', '不丢东西。-u 连新建的文件一起收。'],
    ['用 reset --hard 回过头了，想回来', 'git reflog\ngit reset --hard HEAD@{1}', '分支指向', 'ok', '只要那次提交还在 reflog 里（默认几十天）就能找回。']
  ];
  const pick = $('.upick', fig), out = $('.uout', fig);
  pick.innerHTML = U.map((u, i) => '<button class="btn" data-i="' + i + '" style="text-align:left">' + esc(u[0]) + '</button>').join('');
  pick.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    $$('button', pick).forEach(x => x.classList.toggle('on', x === b));
    const u = U[+b.dataset.i];
    const tag = {ok: ['安全', 'var(--ter)'], mid: ['小心', 'var(--amber)'], bad: ['会丢东西', 'var(--red)']}[u[3]];
    out.innerHTML = '<pre class="sh" style="margin:.6em 0 .3em">' + u[1].split('\n').map(l => '<span class="p">%</span> ' + esc(l).replace(/(#.*)$/, '<span class="c">$1</span>')).join('\n') + '</pre><p style="margin:.2em 0"><b>动到：</b>' + esc(u[2]) + '　<b style="color:' + tag[1] + '">● ' + tag[0] + '</b>　' + esc(u[4]) + '</p>';
  });
  pick.querySelector('button').click();
});
dev('#t11Fig', fig => {
  const {w, sh} = cpWorld({git: 2});
  const R = () => repoAt(sh);
  let broke = false, lost = null, s1 = false;
  w.on((k, d) => {
    if (k === 'ran' && /reset\s+--hard/.test(d.line) && R()) { const r = R(), prev = r.reflog[1] && r.reflog[1].h, now = headHash(r); if (prev && prev !== now && ancestors(r.objs, prev).has(now)) lost = prev; }
  });
  gitPanel(fig, {world: w, shell: sh, cls: 'short', ex: [['弄坏地图', 'echo "临时：这一行不该提交" >> grid.txt'], ['跑一下', 'python3 -m carpath plan grid.txt'], ['git status', 'git status -s'], ['git log', 'git log --oneline'], ['git reflog', 'git reflog']], tasks: [
    {t: '弄坏地图，<code>python3 -m carpath plan grid.txt</code> 看它报错', ok: (s, line, o) => { if (/carpath plan/.test(line) && /ValueError/.test(o)) broke = true; return broke; }},
    {t: '用 <code>git restore grid.txt</code> 救回来，再跑一次：找到路了', ok: (s, line, o) => broke && /carpath plan/.test(line) && /路长 28 格/.test(o)},
    {t: '再弄坏一次，这回 <code>git commit -am "试试改地图"</code> 提交了它', ok: () => R() && Object.values(R().objs).some(c => /试试改地图/.test(c.msg) && !/Revert/.test(c.msg))},
    {t: '<code>git revert --no-edit HEAD</code>：提交图上往前长出一个“反做”的圆点', ok: () => R() && /Revert/.test(R().objs[headHash(R())].msg)},
    {t: '<code>git reset --hard HEAD~2</code>：分支标签被拨回去，最近两个圆点从 main 上“消失”', ok: () => { const r = R(); return r && lost && headHash(r) !== lost && !ancestors(r.objs, headHash(r)).has(lost); }},
    {t: '<code>git reflog</code> 找到 reset 之前的号码，<code>git reset --hard HEAD@{1}</code> 把它们找回来', ok: () => { const r = R(); return r && lost && headHash(r) === lost; }},
    {t: '改一下 README，<code>git stash</code>，看工作区变干净；再 <code>git stash pop</code> 拿回来', ok: (s, line, o) => /stash pop/.test(line) && /README/.test(o)}
  ]});
});
