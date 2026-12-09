/* ---------- 第二十五章：项目说明文件 ---------- */
dev('#rulesFig', fig => {
  const L = [
    ['跑测试：在项目根目录 `python3 -m unittest`', 1, '具体、能执行，它最常需要的一条。', '怎样跑'],
    ['只用 Python 标准库，不加依赖', 1, '它很难自己猜到，又很容易违反。', '规矩'],
    ['不要改 grid.txt', 1, '一条它会踩、你又在乎的禁令。', '规矩'],
    ['你是世界上最优秀的程序员，请认真工作', 0, '空话，没有任何它能照着做的信息，还占地方。', ''],
    ['写高质量、可维护的代码', 0, '太笼统。“函数不超过 40 行”“提交前跑测试”才是能照着做的。', ''],
    ['服务器 sudo 密码：Hunter2', -1, '密码绝不能写进去：它在 git 里，也会被发给 AI 服务商。', ''],
    ['carpath/plan.py 找路；gridmap.py 读地图；web.py 网页', 1, '一行就让它知道去哪儿找东西。', '结构'],
    ['grid.txt 的格子之间用空格隔开', 1, '踩过才知道的坑，写下来省它一次错。', '坑'],
    ['Mac 上是 Python 3.9，别用 match 语句', 1, '真实的坑：3.10 以后才有的写法在这里会报错。', '坑'],
    ['（把整个目录树 200 行贴进来）', 0, '太长。它自己会 ls、会搜。写关键的几个就够。', ''],
    ['今天先修 issue #7 的 bug', 0, '临时的事放在当次对话里，写进文件很快就过时了。', ''],
    ['提交信息用中文，一句话说清楚做了什么', 1, '团队习惯，它自己猜不到。', '规矩']
  ];
  const pick = $('.rpick', fig), file = $('.rfile', fig), say = $('.rsay', fig);
  pick.innerHTML = L.map((x, i) => '<label><input type="checkbox" data-i="' + i + '"><span>' + esc(x[0]).replace(/`([^`]+)`/g, '<code>$1</code>') + '<small></small></span></label>').join('');
  const draw = () => {
    const on = $$('input', pick).filter(c => c.checked).map(c => +c.dataset.i);
    const sec = {};
    on.forEach(i => { const k = L[i][3] || '其他'; (sec[k] = sec[k] || []).push(L[i][0]); });
    file.textContent = '# carpath\n\n小车在方格地图上找路。\n' + ['怎样跑', '结构', '规矩', '坑', '其他'].filter(k => sec[k]).map(k => '\n## ' + k + '\n' + sec[k].map(x => '- ' + x).join('\n')).join('\n');
  };
  pick.addEventListener('change', () => { $$('label', pick).forEach(l => { l.classList.remove('good', 'bad'); $('small', l).textContent = ''; }); say.textContent = ''; draw(); });
  $('[data-x=chk]', fig).addEventListener('click', () => {
    let good = 0, bad = 0, miss = 0;
    $$('label', pick).forEach((l, i) => {
      const c = $('input', l).checked, v = L[i][1];
      l.classList.toggle('good', v > 0 && c); l.classList.toggle('bad', (v <= 0 && c) || (v > 0 && !c));
      $('small', l).textContent = (v > 0 ? (c ? '✓ ' : '漏了：') : (c ? '✗ ' : '')) + ((v > 0 && !c) || c ? L[i][2] : '');
      if (v > 0 && c) good++; if (v <= 0 && c) bad++; if (v > 0 && !c) miss++;
    });
    const sec = $$('input', pick).some((c, i) => c.checked && L[i][1] < 0);
    say.textContent = sec ? '先把密码那一行去掉：这是唯一一条会真的出事的。' : bad ? '选对 ' + good + ' 条，多选了 ' + bad + ' 条没用的，漏了 ' + miss + ' 条。没用的那几条不会出事，但每次都占地方、冲淡了真正的规矩。' : miss ? '没有多余的，漏了 ' + miss + ' 条。' : '很好：短、具体、没有密码。这就是一份好用的项目说明。';
  });
  draw();
});

dev('#whereFig', fig => {
  const O = ['项目说明文件', '技能', '钩子', 'MCP', '子代理', 'worktree'];
  pickQuiz($('.wq', fig), [
    {q: '每次开工它都要知道：测试命令是 <code>python3 -m unittest</code>。', a: 0, ex: '每次都要、很短：写进 CLAUDE.md / AGENTS.md。'},
    {q: '绝对不许它执行任何带 <code>rm -rf</code> 的命令，哪怕它“觉得有必要”。', a: 2, ex: '必须强制的事，用钩子（或者设置里的 deny），不靠它自觉。'},
    {q: '一个月发布一次新版本：改版本号、写更新日志、打标签、推送，十几步。', a: 1, ex: '偶尔用、步骤多：写成技能，用到时才读进来。'},
    {q: '想让它直接查 GitHub 上的 issue 和 CI 结果。', a: 3, ex: '接外部工具和数据：MCP 服务器（只装可信的、权限最小的）。'},
    {q: '让它在整个仓库里找出所有调用 astar 的地方，但别把几十个文件都塞进当前对话。', a: 4, ex: '派子代理去搜，只把结论带回来。'},
    {q: '一个助手在写 drive 功能，你想同时让另一个助手修 README 的错别字。', a: 5, ex: '两件事、两条分支、两个文件夹：git worktree。'},
    {q: '每次它改完 .py 文件，都自动跑一遍格式化工具。', a: 2, ex: '“改完以后一定要做”：钩子（改文件之后触发）。'},
    {q: '项目里有个坑：地图文件的格子用空格隔开。', a: 0, ex: '人人都该知道的坑，一行写进项目说明文件。'}
  ], O);
});
