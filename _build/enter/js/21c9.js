/* ---------- 第九章：第一次存档 ---------- */
dev('#areaFig', fig => {
  const {w, sh} = cpWorld({todo: true});
  const R = () => repoAt(sh);
  gitPanel(fig, {world: w, shell: sh, areas: true, cls: 'short', empty: '（还没有仓库。先 git init）', ex: [['git status', 'git status'], ['git init', 'git init'], ['写 .gitignore', "printf '__pycache__/\\n.DS_Store\\n' > .gitignore"], ['git add .', 'git add .'], ['git commit', 'git commit -m "小车找路：第一版，广度优先"'], ['git log', 'git log --oneline']], tasks: [
    {t: '<code>git init</code>，把这个文件夹变成仓库', ok: () => !!R()},
    {t: '写一个 <code>.gitignore</code>，让 <code>__pycache__</code> 在工作区一栏变成灰色', ok: s => /__pycache__/.test((s.node(s.cwd + '/.gitignore') || {}).s || '')},
    {t: '<code>git add .</code>：暂存区一栏出现一排绿色的文件（里面没有 __pycache__）', ok: () => R() && Object.keys(R().index).length >= 6 && !Object.keys(R().index).some(k => /__pycache__/.test(k))},
    {t: '<code>git commit -m "…"</code> 存第一个档：提交图上出现第一个圆点', ok: () => R() && !!headHash(R())},
    {t: '用 <code>nano README.md</code>（或 <code>echo … &gt;&gt; README.md</code>）改一下 README，看它在工作区变黄', ok: s => { const r = R(); return r && headHash(r) && fileAt(s, 'README.md') !== treeOf(r, headHash(r))['README.md']; }},
    {t: '<code>git add README.md</code> 再 <code>git commit</code>：存第二个档，<code>git log --oneline</code> 看两行历史', ok: () => R() && Object.keys(R().objs).length >= 2}
  ]});
});
dev('#msgFig .mq', box => {
  const Q = [
    ['update', '找路：地图里没有起点时给出清楚的报错', 1, '“update”什么都没说：半年后你得一个个点开看。'],
    ['加 A* 找路，用曼哈顿距离当估计', '改代码', 0, '说清楚了做什么、关键选择是什么。'],
    ['修好 bug；顺便调了格式；README 加了几句；还没写完的新功能先放进来', '修好没有起点时程序直接崩溃的问题', 1, '左边一次塞了四件事，应该拆成几次提交。'],
    ['fix: 小车在终点附近来回打转', 'fix: fix', 0, '有类型前缀（fix:）很好，但后面要写清楚修了什么。'],
    ['WIP', '测试：给 A* 加上“看过的格子不比 BFS 多”的检查', 1, 'WIP（work in progress，进行中）只适合临时存档，正式提交前要改成真正的说明。'],
    ['地图读取：允许行末有多余空格（老地图编辑器会留空格）', '地图', 0, '第一句还写了“为什么”，这一点最难得。']
  ];
  let k = 0, right = 0;
  function draw(){
    if (k >= Q.length) { box.innerHTML = '<p>答完了：' + right + ' / ' + Q.length + '。好的说明 = 做了什么 + （需要时）为什么，一次只讲一件事。</p><button class="btn">再来一次</button>'; $('button', box).onclick = () => { k = 0; right = 0; draw(); }; return; }
    const q = Q[k];
    box.innerHTML = '<p style="margin:.2em 0 .5em;color:var(--ink-3);font-size:12.5px">第 ' + (k + 1) + ' / ' + Q.length + ' 题</p><div class="btns" style="flex-direction:column;align-items:stretch">' + [0, 1].map(i => '<button class="btn" data-i="' + i + '" style="text-align:left;font-family:var(--f-mono)">' + esc(q[i]) + '</button>').join('') + '</div><p class="msay" style="min-height:1.6em"></p>';
    $$('button', box).forEach(b => b.onclick = () => {
      const ok = +b.dataset.i === q[2]; if (ok) right++;
      b.style.borderColor = ok ? 'var(--ter)' : 'var(--red)';
      $('.msay', box).innerHTML = (ok ? '✓ ' : '✗ ') + esc(q[3]);
      $$('button', box).forEach(x => x.disabled = true);
      setTimeout(() => { k++; draw(); }, 1700);
    });
  }
  draw();
});
