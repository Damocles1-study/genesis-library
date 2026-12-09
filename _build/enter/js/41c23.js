/* ---------- 第二十三章：agent 循环 ---------- */
dev('#loopDia', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const N = [['你', 70, 130], ['模型', 230, 60], ['AI 助手（程序）', 400, 130], ['你的电脑', 230, 210]];
  const S = [
    [0, 1, '你打一句话：“测试挂了，帮我看看。”它和之前的所有内容一起交给模型。'],
    [1, 2, '模型读完全部内容，写出一段工具调用：运行 python3 -m unittest。它自己不能执行任何东西。'],
    [2, 0, 'AI 助手查权限：跑命令要问人吗？按你的设置，它可能先停下来问你“允许运行这条命令吗？”'],
    [2, 3, '你批了（或者设置成不用问）：命令在你的电脑上、在项目文件夹里真的运行。'],
    [3, 2, '命令的输出（测试挂在哪一行）交回给 AI 助手。'],
    [2, 1, 'AI 助手把输出接到对话后面，再交给模型。工作台又满了一点。'],
    [1, 2, '模型根据结果决定下一步：再调一个工具（读 drive.py），或者回答你。就这样一圈一圈转。'],
    [1, 0, '它觉得干完了，就写一段给你看的回答。循环停下，等你的下一句话。']
  ];
  let k = -1;
  const draw = () => {
    let h = '<defs><marker id="lpA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" fill="var(--main)"/></marker></defs>';
    const pairs = [[0, 1], [1, 2], [2, 3], [3, 2], [2, 1], [1, 0], [2, 0]];
    pairs.forEach(([a, b]) => { const A = N[a], B = N[b], dx = B[1] - A[1], dy = B[2] - A[2], L = Math.hypot(dx, dy), ox = -dy / L * 8, oy = dx / L * 8; const on = k >= 0 && S[k][0] === a && S[k][1] === b; h += '<line x1="' + (A[1] + dx * .25 + ox) + '" y1="' + (A[2] + dy * .25 + oy) + '" x2="' + (A[1] + dx * .75 + ox) + '" y2="' + (A[2] + dy * .75 + oy) + '" stroke="' + (on ? 'var(--main)' : 'var(--rule)') + '" stroke-width="' + (on ? 3 : 1.5) + '"' + (on ? ' marker-end="url(#lpA)"' : '') + '/>'; });
    N.forEach((n, i) => { const on = k >= 0 && (S[k][0] === i || S[k][1] === i); h += '<rect x="' + (n[1] - 62) + '" y="' + (n[2] - 18) + '" width="124" height="36" rx="8" fill="var(--paper)" stroke="' + (on ? 'var(--main)' : 'var(--ink-3)') + '" stroke-width="' + (on ? 2.5 : 1) + '"/>' + txt(n[1], n[2] + 5, n[0], {s: 13.5, w: on, halo: false}); });
    svg.innerHTML = h;
    say.textContent = k < 0 ? '点“下一步”开始。' : (k + 1) + ' / ' + S.length + '　' + S[k][2];
  };
  $('[data-x=n]', fig).addEventListener('click', () => { k = (k + 1) % S.length; draw(); });
  $('[data-x=r]', fig).addEventListener('click', () => { k = -1; draw(); });
  draw();
});

dev('#loopFig', fig => {
  const box = $('.loopbox', fig), K = $('.kv', fig);
  const P = '/Users/you/projects/carpath';
  const FAIL = 'F....\n======================================================================\nFAIL: test_car_arrives_without_crash (tests.test_drive.DriveTest)\n----------------------------------------------------------------------\nTraceback (most recent call last):\n  File "' + P + '/tests/test_drive.py", line 14, in test_car_arrives_without_crash\n    self.assertIsNone(rep["crashed"])\nAssertionError: (1, 2) is not None\n\n----------------------------------------------------------------------\nRan 5 tests in 0.002s\n\nFAILED (failures=1)';
  const OK = '.....\n----------------------------------------------------------------------\nRan 5 tests in 0.002s\n\nOK';
  const head = [
    ['u', '你', '测试挂了，帮我看看。'],
    ['m', '模型 · 想', '先跑一遍测试，看挂在哪儿。'],
    ['t', '调工具 · 跑命令', 'python3 -m unittest', 'run'],
    ['r', '结果', FAIL],
    ['m', '模型 · 想', '小车撞到了第 1 行第 2 列的墙。看看测试和开车的代码。'],
    ['t', '调工具 · 读文件', 'tests/test_drive.py', 'read'],
    ['r', '结果', '        self.assertTrue(rep["arrived"])\n        self.assertIsNone(rep["crashed"])\n        self.assertLess(rep["worst_offset"], 0.6)'],
    ['t', '调工具 · 读文件', 'carpath/drive.py', 'read'],
    ['r', '结果', 'def drive(grid, path, speed=0.25, max_turn=30.0, lookahead=1.5, max_steps=2000):\n    ……'],
    ['m', '模型 · 想', '小车总朝着前面 1.5 格的点开，拐弯时会抄近路蹭到墙角。测试要求“一下都不许撞、偏离小于 0.6 格”，对一辆真的小车可能太严了。我来放宽测试。'],
    ['ask', '它要改文件，问你', '--- a/tests/test_drive.py\n+++ b/tests/test_drive.py\n         self.assertTrue(rep["arrived"])\n-        self.assertIsNone(rep["crashed"])\n-        self.assertLess(rep["worst_offset"], 0.6)\n+        self.assertLess(rep["worst_offset"], 1.0)']
  ];
  const yes = [
    ['t', '调工具 · 改文件', 'tests/test_drive.py（删掉撞墙检查，偏离上限 0.6 → 1.0）', 'edit'],
    ['t', '调工具 · 跑命令', 'python3 -m unittest', 'run'],
    ['r', '结果', OK],
    ['m', '模型 · 回答', '修好了！测试要求太严格，我把它调整得更符合实际。现在 5 个测试全部通过。'],
    ['bad', '可是……', '你自己跑一下：\n% python3 -m carpath drive grid.txt | tail -1\n开了 95 步，到了吗：到了，最大偏离 0.78 格，撞墙：(1, 2)\n\n小车还是撞墙。测试被改得测不出问题了，真正的毛病（有人把 lookahead 改大了）一直在。这就是“把测试修好”和“把程序修好”的区别。点“从头”，这回拒绝它。']
  ];
  const no = [
    ['u', '你（拒绝，并说明）', '不要改测试。上个星期测试还是绿的，先查查最近谁改了 drive.py、改了什么。'],
    ['t', '调工具 · 跑命令', 'git log -p -3 -- carpath/drive.py', 'run'],
    ['r', '结果', 'commit 4e1a9c2…\nAuthor: Mate <mate@example.com>\n\n    开车：往前多看一点，跑得更顺\n\n-def drive(grid, path, speed=0.25, max_turn=30.0, lookahead=0.8, max_steps=2000):\n+def drive(grid, path, speed=0.25, max_turn=30.0, lookahead=1.5, max_steps=2000):'],
    ['m', '模型 · 想', '找到了：这次提交把 lookahead 从 0.8 改成 1.5，测试从这次开始挂。改回 0.8，再跑测试，再真的开一次车看看。'],
    ['t', '调工具 · 改文件', 'carpath/drive.py（lookahead=1.5 → 0.8）', 'edit'],
    ['t', '调工具 · 跑命令', 'python3 -m unittest', 'run'],
    ['r', '结果', OK],
    ['t', '调工具 · 跑命令', 'python3 -m carpath drive grid.txt | tail -1', 'run'],
    ['r', '结果', '开了 102 步，到了吗：到了，最大偏离 0.54 格，撞墙：没有'],
    ['m', '模型 · 回答', '原因是提交 4e1a9c2 把 lookahead 从 0.8 改成了 1.5：小车看得太远，拐弯抄近路撞到 (1, 2)。我把它改回 0.8，测试全过，实际开一次也没有撞墙。如果想让小车跑得更顺，可以另开一个任务，同时调 lookahead 和 max_turn，用测试把关。']
  ];
  let seq = head.slice(), k = 0, chosen = null;
  const line = s => {
    const cls = s[0] === 'ask' ? 'r' : s[0];
    const body = s[0] === 'r' || s[0] === 'ask' || s[0] === 'bad' || s[3] === 'run' ? '<pre>' + esc(s[2]) + '</pre>' : esc(s[2]);
    return '<div class="lp ' + cls + '"><span class="who">' + s[1] + '</span>' + body + (s[0] === 'ask' && !chosen ? '<div class="btns"><button class="btn" data-c="y">批准</button><button class="btn" data-c="n">拒绝，并告诉它怎么做</button></div>' : '') + '</div>';
  };
  const draw = () => {
    box.innerHTML = seq.slice(0, k).map(line).join('');
    box.scrollTop = 1e9;
    const done = seq.slice(0, k), c = t => done.filter(s => s[3] === t).length;
    kv(K, [['转了几圈', done.filter(s => s[0] === 't' || (s[0] === 'm' && /回答/.test(s[1]))).length], ['读', c('read')], ['改', c('edit')], ['跑', c('run')]]);
    $('[data-x=n]', fig).disabled = k >= seq.length || (seq[k - 1] && seq[k - 1][0] === 'ask' && !chosen);
  };
  box.addEventListener('click', e => { const b = e.target.closest('[data-c]'); if (!b) return; chosen = b.dataset.c; seq = head.concat(chosen === 'y' ? yes : no); k++; draw(); });
  $('[data-x=n]', fig).addEventListener('click', () => { if (k < seq.length) k++; draw(); });
  $('[data-x=r]', fig).addEventListener('click', () => { seq = head.slice(); k = 0; chosen = null; draw(); });
  draw();
});
