/* ---------- 第十四章：和别人一起改 ---------- */
/* 本书网站上的 test.yml：curl -fL --create-dirs -o .github/workflows/test.yml … */
const _curl14 = SH.cmds.curl;
SH.cmds.curl = function(a, x){
  const url = a.find(v => /^https?:/.test(v)) || '';
  if (url !== CP_URL + 'test.yml') return _curl14(a, x);
  const sh = x.sh, oi = a.indexOf('-o'), outP = oi >= 0 ? a[oi + 1] : a.some(v => /^-[a-zA-Z]*O/.test(v)) ? 'test.yml' : null;
  if (!outP) { x.out(CP_CI); return 0; }
  const meter = '  % Total    % Received % Xferd  Average Speed   Time    Time     Time  Current\n                                 Dload  Upload   Total   Spent    Left  Speed\n';
  const abs = sh.abs(outP), dir = P.dir(abs);
  if (!sh.node(dir)) {
    if (!a.includes('--create-dirs')) { x.err(meter + '  0     0    0     0    0     0      0      0 --:--:-- --:--:-- --:--:--     0Warning: Failed to open the file ' + outP + ': No such file or \nWarning: directory\n  0   242    0     0    0     0      0      0 --:--:-- --:--:-- --:--:--     0\ncurl: (23) Failure writing output to destination, passed 242 returned 4294967295\n'); return 23; }
    let d = '/'; dir.split('/').filter(Boolean).forEach(part => { const n = sh.node(d); if (!n.c[part]) n.c[part] = dnode({}, {owner: sh.user}); d = P.join(d, part); });
  }
  sh.writeFile(outP, CP_CI, false, s => x.err(s));
  x.err(meter + '100   242  100   242    0     0   1870      0 --:--:-- --:--:-- --:--:--  1876\n');
  return 0;
};

/* 队友的“提速”：估计值乘 3（加权 A*）。下面两段输出都是真跑出来的 */
const CP_FAST = CP_V2['carpath/plan.py'].replace('(ng + manhattan(nb, goal), ng, nb)', '(ng + 3 * manhattan(nb, goal), ng, nb)');
const CP_GRIDTEST = CP_V2['tests/test_plan.py'].replace('    def test_astar_looks_at_fewer_cells(self):', '    def test_astar_same_length_on_grid(self):\n        g = GridMap.load("grid.txt")\n        p1, _ = bfs(g, g.start, g.goal)\n        p2, _ = astar(g, g.start, g.goal)\n        self.assertEqual(len(p1), len(p2))\n\n    def test_astar_looks_at_fewer_cells(self):');
const CP_FAST_OUT = "S * * * # . . . . . . . . . . .\n. # # * # . # # # # # . # # # .\n. # * * . . # . . . # . . . # .\n. # * # # # # . # . # # # . # .\n. . * # . . . . # . . . # . . .\n# # * # . # # # # # # . # # # .\n. . * * * # . . . . # . . . # .\n. # # # * # . # # . # # # . # .\n. . . # * * * # * * * * # * * *\n# # . . . # * * * # # * * * # G\n算法 astar：路长 30 格，看过 34 个格子\n";
const CP_FAST_FAIL = '..F..\n======================================================================\nFAIL: test_astar_same_length_on_grid (tests.test_plan.PlanTest)\n----------------------------------------------------------------------\nTraceback (most recent call last):\n  File "/Users/you/projects/carpath/tests/test_plan.py", line 33, in test_astar_same_length_on_grid\n    self.assertEqual(len(p1), len(p2))\nAssertionError: 29 != 31\n\n----------------------------------------------------------------------\nRan 5 tests in 0.001s\n\nFAILED (failures=1)\n';
const CP_FIVE_OK = '.....\n----------------------------------------------------------------------\nRan 5 tests in 0.001s\n\nOK\n';
ghCI.rules.push(tree => {
  const fast = /3 \* manhattan/.test(tree['carpath/plan.py'] || ''), gridT = /test_astar_same_length_on_grid/.test(tree['tests/test_plan.py'] || '');
  if (fast && gridT) return {ok: false, why: 'FAILED test_astar_same_length_on_grid：AssertionError: 29 != 31'};
  return null;
});
const _py14 = SH.cmds.python3;
SH.cmds.python3 = SH.cmds.python = function(a, x){
  const sh = x.sh, plan = sh.node(sh.abs('carpath/plan.py')), test = sh.node(sh.abs('tests/test_plan.py'));
  const fast = plan && /3 \* manhattan/.test(plan.s), gridT = test && /test_astar_same_length_on_grid/.test(test.s);
  if (a[0] === '-m' && a[1] === 'carpath' && a[2] === 'plan' && fast && (a.includes('astar') || !a.includes('--algo'))) { const g = sh.node(sh.abs(a.slice(3).find(v => !v.startsWith('-') && v !== 'astar' && v !== 'bfs') || '')); if (g && g.s === CP_V1['grid.txt']) { x.out(CP_FAST_OUT); return 0; } }
  if (a[0] === '-m' && a[1] === 'unittest' && gridT) { if (fast) { x.err(CP_FAST_FAIL); return 1; } x.err(CP_FIVE_OK); return 0; }
  return _py14(a, x);
};

dev('#t14Fig', fig => {
  const {w, sh} = cpWorld({git: 4, gh: true});
  const KEY = 'you/carpath', proj = sh.home + '/projects/carpath';
  const R = () => { const f = findRepo(sh, proj); return f && f.repo; };
  const GR = () => w.gh.repos[KEY];
  const pr = () => GR().prs.find(p => p.head === 'ci');
  gitPanel(fig, {world: w, shell: sh, gh: KEY, cls: 'short',
    ex: [['gh issue create …', 'gh issue create --title "每次推送自动跑测试" --body "用 GitHub Actions 跑 python -m unittest"'], ['git switch -c ci', 'git switch -c ci'], ['curl … test.yml', 'curl -fL --create-dirs -o .github/workflows/test.yml ' + CP_URL + 'test.yml'], ['cat .github/workflows/test.yml', 'cat .github/workflows/test.yml'], ['git status', 'git status'], ['gh pr checks', 'gh pr checks'], ['gh issue list', 'gh issue list']],
    tasks: [
      {t: '<code>gh issue create --title "每次推送自动跑测试" --body "…"</code>：1 号 issue', ok: () => GR().issues.length >= 1},
      {t: '<code>git switch -c ci</code>，用 <code>curl -fL --create-dirs -o .github/workflows/test.yml …</code> 下载 CI 文件（可以点按钮），<code>cat</code> 看看', ok: s => !!s.node(proj + '/.github/workflows/test.yml')},
      {t: '<code>git add .github</code>，<code>git commit -m "加 CI：每次推送都跑测试"</code>', ok: () => { const r = R(); return r && r.refs.ci && /\.github\/workflows\/test\.yml/.test(Object.keys(treeOf(r, r.refs.ci)).join(' ')); }},
      {t: '<code>git push -u origin ci</code>：GitHub 上多了一个分支', ok: () => !!GR().refs.ci},
      {t: '<code>gh pr create --title "加 CI：每次推送都跑测试" --body "Closes #1"</code>', ok: () => !!pr()},
      {t: '<code>gh pr checks</code>：test 通过', ok: (s, line, o) => /^\s*gh pr checks/.test(line) && /pass/.test(o)},
      {t: '<code>gh pr merge --merge --delete-branch</code>：PR 合并，1 号 issue 自动关闭，你回到 main', ok: () => { const p = pr(); return p && p.state === 'MERGED' && GR().issues[0] && GR().issues[0].state === 'CLOSED' && R().head === 'main'; }}
    ]});
});

dev('#prFig', fig => {
  const {w, sh} = cpWorld({git: 5, gh: true});
  const KEY = 'you/carpath', proj = sh.home + '/projects/carpath';
  const GR = () => w.gh.repos[KEY];
  let mp = null, sawFast = false, sawFail = false, sawBlocked = false;
  const say = document.createElement('p'); say.style.cssText = 'min-height:1.4em;margin:.3em 0;color:var(--ink-3);font-size:13px';
  const p = gitPanel(fig, {world: w, shell: sh, gh: KEY, cls: 'short',
    ex: [['gh pr list', 'gh pr list'], ['gh pr view 3', 'gh pr view 3'], ['gh pr checks 3', 'gh pr checks 3'], ['gh pr checkout 3', 'gh pr checkout 3'], ['python3 -m unittest', 'python3 -m unittest'], ['carpath plan grid.txt --algo astar', 'carpath plan grid.txt --algo astar'], ['git pull', 'git pull']],
    tasks: [
      {t: '点“队友开了一个 PR”，然后 <code>gh pr list</code>、<code>gh pr view 3</code> 读它的说明', ok: (s, line) => !!mp && /^\s*gh pr view/.test(line)},
      {t: '<code>gh pr checks 3</code>：CI 是绿的', ok: (s, line, o) => !!mp && /^\s*gh pr checks/.test(line) && /pass/.test(o)},
      {t: '<code>gh pr checkout 3</code> 把它拿到本机，<code>python3 -m unittest</code>：本机也全过', ok: (s, line, o) => s.node(proj + '/carpath/plan.py') && /3 \* manhattan/.test(s.node(proj + '/carpath/plan.py').s) && /unittest/.test(line) && /\nOK/.test(o)},
      {t: '亲自跑一下 <code>carpath plan grid.txt --algo astar</code>：路长是多少？以前是 28', ok: (s, line, o) => { if (/路长 30 格/.test(o)) sawFast = true; return sawFast; }},
      {t: '<code>gh pr comment 3 --body "…"</code> 告诉队友你发现了什么', ok: () => mp && mp.comments.length > 0},
      {t: '点“队友补了一个测试”，然后 <code>gh pr checks 3</code> 或者 <code>git pull</code> 再 <code>python3 -m unittest</code>：红了', ok: (s, line, o) => { if (/FAIL|fail/.test(o) && /29 != 31|test_astar_same_length_on_grid/.test(o)) sawFail = true; return sawFail; }},
      {t: '试试 <code>gh pr merge 3 --merge</code>：被挡住了。最后 <code>gh pr close 3</code>', ok: (s, line, o) => { if (/not mergeable/.test(o)) sawBlocked = true; return sawBlocked && mp && mp.state === 'CLOSED'; }}
    ]});
  $('.mates', fig).after(say);
  $('.mates', fig).addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    const g = GR();
    if (b.dataset.m === 'pr') {
      if (mp) { say.textContent = 'PR 已经开好了：3 号。'; return; }
      g.refs['mate/faster'] = g.refs.main;
      ghCommit(w, KEY, {'carpath/plan.py': CP_FAST}, 'A* 提速：估计值乘 3', 'Mate <mate@example.com>', 'mate/faster');
      mp = {n: ghNext(g), title: 'A* 提速：看过的格子从 84 降到 34', body: '把估计值乘 3，A* 更“着急”地往终点冲，看的格子少了一大半。测试全部通过。', head: 'mate/faster', base: 'main', state: 'OPEN', author: 'mate', comments: []};
      g.prs.push(mp); w.emit('gh', {repo: KEY});
      say.textContent = '队友开了 3 号 PR：只改了 plan.py 里的一行。';
    } else {
      if (!mp) { say.textContent = '先点“队友开了一个 PR”。'; return; }
      if (/same_length_on_grid/.test(g.objs[g.refs['mate/faster']].tree['tests/test_plan.py'] || '')) { say.textContent = '测试已经补上了。'; return; }
      ghCommit(w, KEY, {'tests/test_plan.py': CP_GRIDTEST}, '测试：在 grid.txt 上 A* 和 BFS 的路要一样长', 'Mate <mate@example.com>', 'mate/faster');
      mp.comments.push({who: 'mate', t: '你说得对，我补了一个测试，在真地图上比路长。'});
      w.emit('gh', {repo: KEY});
      say.textContent = '队友往 mate/faster 上推了一个新测试：在 grid.txt 上比较两种算法的路长。';
    }
    p.redraw();
  });
});
