/* ---------- 第二部 部末：毕业考 ---------- */
dev('#exam2Fig', fig => {
  const {w, sh} = cpWorld({git: 4, gh: true});
  const KEY = 'you/carpath', root = sh.home + '/projects/carpath';
  const q = {sh, tty: false, out: () => {}, err: e => console.warn(e)};
  const G = (...a) => SH.cmds.git(a, q);
  const node = rel => sh.node(root + '/' + rel);
  const R = () => { const f = findRepo(sh, root); return f && f.repo; };
  // 一个旧分支：改了 README 第三行
  const L3 = '小车在方格地图上找路。我的第一个 git 项目。';
  G('switch', '-c', 'old-try'); node('README.md').s = node('README.md').s.replace(L3, '小车在方格地图上找最短的路。'); G('commit', '-am', 'README：说清楚找的是最短路');
  G('switch', 'main'); node('README.md').s = node('README.md').s.replace(L3, '小车在方格地图上找路，会用广度优先和 A*。'); G('commit', '-am', 'README：写上两种算法');
  G('push');
  // 同事在 GitHub 上推了一个新文件
  const mateH = ghCommit(w, KEY, {'docs/notes.md': '# 笔记\n\n- 地图越大，A* 省下的格子越多。\n'}, '笔记：A* 和地图大小', 'Mate <mate@example.com>');
  // 手快提交的调试代码（还没推）
  node('carpath/plan.py').s = node('carpath/plan.py').s.replace('        seen += 1\n        if cur == goal:\n            return _trace(came, goal), seen\n        for nb in grid.neighbors(cur):\n            if nb not in came:', '        seen += 1\n        print("调试：", cur)\n        if cur == goal:\n            return _trace(came, goal), seen\n        for nb in grid.neighbors(cur):\n            if nb not in came:');
  G('commit', '-am', '调试：临时打印');
  // 改坏了还没提交的地图
  node('grid.txt').s += '坏 掉 的 一 行\n';
  const oldTry = R().refs['old-try'];
  let fixH = null;
  w.on(k => { const r = R(); if (k === 'git' && r && r.refs['fix-readme']) { const c = r.objs[r.refs['fix-readme']]; if (c && c.parents[0] && treeOf(r, c.h)['README.md'] !== treeOf(r, c.parents[0])['README.md']) fixH = c.h; } });
  gitPanel(fig, {world: w, shell: sh, gh: KEY, cls: 'short',
    title: '朋友的 MacBook — carpath — zsh',
    welcome: '（毕业考：没有提示按钮。先 git status、git log --oneline --graph --all 看看现在是什么状况）',
    tasks: [
      {t: '有一个文件改坏了、还没提交：找出是哪个，把它恢复成存档里的样子', ok: s => { const g = node('grid.txt'); return g && !/坏 掉/.test(g.s); }},
      {t: '最近一次提交“调试：临时打印”不该有（还没推出去）：把它从 main 上去掉，里面的改动也不要', ok: () => { const r = R(); const p = treeOf(r, headHash(r))['carpath/plan.py'] || ''; const wv = node('carpath/plan.py'); return !/调试/.test(p) && wv && !/调试/.test(wv.s); }},
      {t: '在新分支 <code>fix-readme</code> 上，往 README 末尾加一行（随便写什么），提交', ok: () => !!fixH},
      {t: '把 <code>fix-readme</code> 合进 main', ok: () => { const r = R(); return fixH && r.head === 'main' && ancestors(r.objs, r.refs.main).has(fixH); }},
      {t: '再把旧分支 <code>old-try</code> 合进 main（它和 main 改了同一行：两句话合成一句你满意的），完成合并', ok: () => { const r = R(); const rd = node('README.md'); return r.head === 'main' && !r.merging && ancestors(r.objs, r.refs.main).has(oldTry) && rd && !/^(<{7}|={7}|>{7})/m.test(rd.s); }},
      {t: '推到 GitHub。（同事已经推过东西了。）最后 GitHub 上的 main 要和你本机的一样，同事的 <code>docs/notes.md</code> 也要在', ok: () => { const r = R(), g = w.gh.repos[KEY]; return g.refs.main === r.refs.main && ancestors(r.objs, r.refs.main).has(mateH) && ancestors(r.objs, r.refs.main).has(oldTry) && !!fixH && ancestors(r.objs, r.refs.main).has(fixH); }}
    ]});
});
