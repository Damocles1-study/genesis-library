/* ---------- 第十章：diff 阅读器 ---------- */
dev('#diffFig', fig => {
  const D = [
    {k: 'README 改一行', intro: '主线第 10 步：README 第三行加了一句话。', lines: [
      ['f', 'diff --git a/README.md b/README.md', '比较的是 README.md。a/ 是旧的一边，b/ 是新的一边。'],
      ['f', 'index 74ad0d4..b918308 100644', '旧内容和新内容的号码（前七位）。100644 表示普通文件。'],
      ['f', '--- a/README.md', '以 - 开头的行属于旧版本。'],
      ['f', '+++ b/README.md', '以 + 开头的行属于新版本。'],
      ['h', '@@ -1,6 +1,6 @@', '这一块：旧文件第 1 行起的 6 行，对应新文件第 1 行起的 6 行。'],
      [' ', ' # carpath', '没变的上下文：帮你认出位置。'],
      [' ', ' ', '空行也是上下文。'],
      ['-', '-小车在方格地图上找路。', '旧的第三行，被删掉了……'],
      ['+', '+小车在方格地图上找路。我的第一个 git 项目。', '……换成了这一行。一红一绿紧挨着，就是“改了一行”。'],
      [' ', ' ', '上下文。'],
      [' ', '     python3 -m carpath plan grid.txt', '上下文。前面有五个空格：一个是 diff 的“没变”标记，四个是文件里本来的缩进。'],
      [' ', ' ', '上下文（默认前后各留 3 行）。']]},
    {k: '加 A* 找路', intro: '主线第 12 步：plan.py 加了第二个找路算法。只截了开头两块。', lines: [
      ['f', 'diff --git a/carpath/plan.py b/carpath/plan.py', '比较的是 carpath/plan.py。'],
      ['f', 'index c863b6f..8eb0146 100644', ''],
      ['f', '--- a/carpath/plan.py', ''],
      ['f', '+++ b/carpath/plan.py', ''],
      ['h', '@@ -1,4 +1,5 @@', '第一块：旧的 4 行变成新的 5 行，多了一行。'],
      ['-', '-"""找路：广度优先，一圈一圈往外找。都返回 (路径, 看过几个格子)。"""', '文件开头的说明被改了……'],
      ['+', '+"""找路：广度优先（一圈一圈往外找）和 A*（先找离终点近的）。都返回 (路径, 看过几个格子)。"""', '……说明里加上了 A*。'],
      ['+', '+import heapq', '新加的一行：A* 要用 Python 自带的“堆”来挑下一个格子。'],
      [' ', ' from collections import deque', '上下文。'],
      [' ', ' ', ''], [' ', ' ', ''],
      ['h', '@@ -25,4 +26,31 @@ def bfs(grid, start, goal):', '第二块：旧文件第 25 行起 4 行，变成新文件第 26 行起 31 行。@@ 后面的 def bfs 是 git 顺手告诉你：这块改动在哪个函数附近。'],
      [' ', '     return None, seen', '上下文：bfs 函数的最后一行。'],
      [' ', ' ', ''], [' ', ' ', ''],
      ['-', '-ALGOS = {"bfs": bfs}', '旧的算法表只有 bfs……'],
      ['+', '+def manhattan(a, b):', '新加了一个函数：两个格子之间的“曼哈顿距离”（横着走几格 + 竖着走几格）。'],
      ['+', '+    return abs(a[0] - b[0]) + abs(a[1] - b[1])', ''],
      ['+', '+', ''], ['+', '+', ''],
      ['+', '+def astar(grid, start, goal):', '新的 A* 函数开始了（下面还有二十多行，这里省略）。'],
      ['+', '+    …', '（省略）'],
      ['+', '+ALGOS = {"bfs": bfs, "astar": astar}', '算法表里加上了 astar。和上面红色那行对照着看：这就是“改”。']]},
    {k: '.gitignore 变长', intro: '同一次提交里，.gitignore 多了四行。只加不删，所以全是绿的。', lines: [
      ['f', 'diff --git a/.gitignore b/.gitignore', ''],
      ['f', 'index 64777da..c515b91 100644', ''],
      ['f', '--- a/.gitignore', ''],
      ['f', '+++ b/.gitignore', ''],
      ['h', '@@ -1,2 +1,6 @@', '旧文件 2 行，新文件 6 行。'],
      [' ', ' __pycache__/', '原来就有。'],
      ['+', '+*.pyc', 'Python 编译出来的文件。'],
      ['+', '+.venv/', 'Python 虚拟环境（第二十章）。'],
      [' ', ' .DS_Store', '原来就有。注意它在中间：diff 会把新加的行插在正确的位置。'],
      ['+', '+*.log', '所有日志文件。'],
      ['+', '+.env', '放密码和密钥的文件。这一行最要紧。']]},
    {k: 'AI 的“顺手”①：测试被放松', intro: '你让 AI“让测试通过”。它真的改了代码吗？看这一段。', lines: [
      ['f', 'diff --git a/tests/test_plan.py b/tests/test_plan.py', '注意文件名：它改的是<b>测试</b>，不是找路的代码。'],
      ['f', '--- a/tests/test_plan.py', ''],
      ['f', '+++ b/tests/test_plan.py', ''],
      ['h', '@@ -14,7 +14,7 @@ class PlanTest(unittest.TestCase):', ''],
      [' ', '         path, _ = bfs(self.g, self.g.start, self.g.goal)', ''],
      [' ', '         self.assertEqual(path[0], self.g.start)', ''],
      [' ', '         self.assertEqual(path[-1], self.g.goal)', ''],
      ['-', '-        self.assertEqual(len(path) - 1, 6)', '原来的检查：最短路必须正好是 6 步。'],
      ['+', '+        self.assertTrue(len(path) > 0)', '<b>换成了：只要有路就行。</b>测试当然通过了，可是“找的是不是最短路”再也没人检查。这是 AI 改代码时最常见、也最危险的一种“修好了”。'],
      [' ', ' ', ''],
      [' ', '     def test_astar_same_length(self):', ''],
      [' ', '         p1, _ = bfs(self.g, self.g.start, self.g.goal)', '']]},
    {k: 'AI 的“顺手”②：报错被吞掉', intro: '你说“地图写错时程序崩溃了，修一下”。它这样修：', lines: [
      ['f', 'diff --git a/carpath/__main__.py b/carpath/__main__.py', ''],
      ['f', '--- a/carpath/__main__.py', ''],
      ['f', '+++ b/carpath/__main__.py', ''],
      ['h', '@@ -16,10 +16,6 @@ def main(argv=None):', '旧的 10 行变成 6 行：删的比加的多，要格外留神。'],
      [' ', '     args = ap.parse_args(argv)', ''],
      [' ', '     try:', ''],
      [' ', '         grid = GridMap.load(args.map)', ''],
      ['-', '-    except FileNotFoundError:', '原来只接住“文件找不到”这一种错……'],
      ['-', '-        print("找不到地图文件：%s" % args.map, file=sys.stderr)', '……并告诉用户哪个文件找不到……'],
      ['-', '-        return 2', '……返回 2（失败）。'],
      ['-', '-    if grid.start is None or grid.goal is None:', '原来还检查地图里有没有起点和终点……'],
      ['-', '-        print("地图里要有一个 S 和一个 G", file=sys.stderr)', ''],
      ['-', '-        return 2', '这个检查被整个删掉了。'],
      ['+', '+    except Exception:', '<b>现在接住所有错误</b>……'],
      ['+', '+        return 0', '<b>……然后一声不吭地返回 0（成功）。</b>程序确实不崩溃了，但地图写错时它什么也不说，退出码还说一切正常（第三章）。好的修法是给出清楚的报错，而不是把报错藏起来。'],
      [' ', '     path, seen = ALGOS[args.algo](grid, grid.start, grid.goal)', '']]}
  ];
  const pick = $('.dpick', fig), view = $('.dview', fig), say = $('.dsay', fig);
  const def = {f: '文件头：说明在比较哪个文件。', h: '一块改动的位置。', ' ': '没变的上下文。', '-': '删掉的行。', '+': '新加的行。'};
  let cur = 0;
  function draw(){
    const d = D[cur];
    $$('button', pick).forEach((b, i) => b.classList.toggle('on', i === cur));
    view.innerHTML = '<p style="margin:.2em 0 .4em;font-size:13px">' + d.intro + '</p><div class="dlines">' + d.lines.map((l, i) => '<div data-i="' + i + '" class="' + ({f: 'f', h: 'h', '-': 'r', '+': 'a', ' ': ''}[l[0]]) + '" style="cursor:pointer">' + esc(l[1]) + '</div>').join('') + '</div>';
    say.innerHTML = '<span style="color:var(--ink-3)">点上面任意一行。</span>';
  }
  pick.innerHTML = D.map((d, i) => '<button class="btn" data-i="' + i + '">' + esc(d.k) + '</button>').join('');
  pick.addEventListener('click', e => { const b = e.target.closest('button'); if (b) { cur = +b.dataset.i; draw(); } });
  view.addEventListener('click', e => { const r = e.target.closest('[data-i]'); if (!r) return; const l = D[cur].lines[+r.dataset.i]; $$('.dlines>div', view).forEach(x => x.style.outline = ''); r.style.outline = '2px solid var(--amber)'; say.innerHTML = '<b>' + ({f: '文件头', h: '块头', ' ': '上下文', '-': '删掉', '+': '加上'}[l[0]]) + '</b>　' + (l[2] || def[l[0]]); });
  draw();
});
dev('#t10Fig', fig => {
  const {w, sh} = cpWorld({git: 1});
  const R = () => repoAt(sh);
  let sawUn = false, sawEmpty = false, sawStaged = false;
  gitPanel(fig, {world: w, shell: sh, areas: true, cls: 'short', ex: [['改 README', 'sed -i "" "s/找路。$/找路。我的第一个 git 项目。/" README.md'], ['git diff', 'git diff'], ['git add', 'git add README.md'], ['--staged', 'git diff --staged'], ['git status', 'git status']], tasks: [
    {t: '改一下 README（nano，或者点“改 README”按钮），然后 <code>git diff</code>：看到一红一绿', ok: (s, line, o) => { if (/^\s*git diff\s*$/.test(line) && /\n\+/.test(o)) sawUn = true; return sawUn; }},
    {t: '<code>git add README.md</code> 以后再 <code>git diff</code>：什么都没有了', ok: (s, line, o) => { if (sawUn && /^\s*git diff\s*$/.test(line) && !o.trim() && R() && R().index['README.md'] !== treeOf(R(), headHash(R()))['README.md']) sawEmpty = true; return sawEmpty; }},
    {t: '<code>git diff --staged</code>：改动在这里', ok: (s, line, o) => { if (/^\s*git diff --(staged|cached)/.test(line) && /\n\+/.test(o)) sawStaged = true; return sawStaged; }},
    {t: '提交它，然后 <code>git show --stat</code> 看这次提交的清单', ok: (s, line, o) => /^\s*git show/.test(line) && /1 file changed/.test(o) && Object.keys(R().objs).length >= 2},
    {t: '<code>echo hi &gt; debug.log</code> 建一个日志，<code>git status</code> 看它出现在“未跟踪”里', ok: (s, line, o) => /^\s*git status/.test(line) && /debug\.log/.test(o)},
    {t: '<code>echo "*.log" &gt;&gt; .gitignore</code>，再 <code>git status</code>：debug.log 不见了，.gitignore 变成“已修改”', ok: (s, line, o) => /^\s*git status/.test(line) && !/debug\.log/.test(o) && /\.gitignore/.test(o) && !!s.node(s.cwd + '/debug.log')}
  ]});
});
