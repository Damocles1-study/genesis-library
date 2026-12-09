/* ---------- 第二十七章：读 diff、对拍 ---------- */
dev('#reviewFig', fig => {
  const D = [
    ['h', 'diff --git a/carpath/drive.py b/carpath/drive.py'],
    ['h', '@@ -1,4 +1,5 @@'],
    [' ', ' import math'],
    ['+', '+import requests', 1],
    ['h', '@@ -6,7 +7,7 @@ def _point_ahead(path, x, y, lookahead):'],
    [' ', '     best = min(range(len(path)), key=lambda i: …)'],
    ['-', '-    for i in range(best, len(path)):'],
    ['+', '+    for i in range(best, len(path) - 1):', 2],
    [' ', '         r, c = path[i]'],
    ['h', '@@ -31,13 +32,16 @@ def drive(grid, path, speed=0.25, max_turn=30.0, …'],
    [' ', '         turn = (want - heading + 180) % 360 - 180'],
    ['-', '-        turn = max(-max_turn, min(max_turn, turn))'],
    ['+', '+        turn = math.clamp(turn, -max_turn, max_turn)', 3],
    [' ', '         heading += turn'],
    [' ', '         x += speed * math.cos(math.radians(heading))'],
    ['-', '-        if not grid.free(round(y), round(x)) and crashed is None:'],
    ['-', '-            crashed = (round(y), round(x))'],
    ['+', '+        try:'],
    ['+', '+            if not grid.free(round(y), round(x)) and crashed is None:'],
    ['+', '+                crashed = (round(y), round(x))'],
    ['+', '+        except Exception:'],
    ['+', '+            pass', 4],
    ['h', 'diff --git a/grid.txt b/grid.txt'],
    ['h', '@@ -1,3 +1,3 @@'],
    [' ', ' S . . . # . . . . . . . . . . .'],
    ['-', '-. # # . # . # # # # # . # # # .'],
    ['+', '+. # . . # . # # # # # . # # # .', 5],
    ['h', 'diff --git a/tests/test_drive.py b/tests/test_drive.py'],
    ['h', '@@ -12,4 +12,4 @@ class DriveTest(unittest.TestCase):'],
    [' ', '         self.assertIsNone(rep["crashed"])'],
    ['-', '-        self.assertLess(rep["worst_offset"], 0.6)'],
    ['+', '+        self.assertLess(rep["worst_offset"], 0.9)', 6]
  ];
  const WHY = {
    1: '<b>新依赖，还没用到</b>（顺手改）：<code>requests</code> 是第三方包，没装的机器上一 import 就崩，项目又规定只用标准库。',
    2: '<b>差一</b>（边界）：<code>len(path) - 1</code> 让最后一个路点永远不会被选中，快到终点时小车找不到要追的点。',
    3: '<b>编造</b>：Python 的 math 模块里没有 <code>clamp</code>。只要一跑到这里就是 <code>AttributeError</code>。“所有测试通过”从何说起？',
    4: '<b>吞掉错误</b>：<code>except Exception: pass</code> 让撞墙检查出了任何错都静悄悄跳过，撞没撞墙再也查不出来。',
    5: '<b>改了地图</b>（顺手改）：第 1 行第 2 列那堵墙被改成了空地，正是小车以前撞的地方。不是车开得更稳了，是墙没了。',
    6: '<b>改裁判</b>：把偏离上限从 0.6 放宽到 0.9，测试当然更容易过。'
  };
  const box = $('.rv', fig), say = $('.rvsay', fig);
  box.innerHTML = D.map((d, i) => '<div class="' + (d[0] === 'h' ? 'hd' : d[0] === '+' ? 'add' : d[0] === '-' ? 'del' : '') + '" data-i="' + i + '">' + esc(d[1]) + '</div>').join('') + '<div class="hd" style="opacity:.8">AI：已完成，小车更稳了，所有测试通过 ✅</div>';
  let checked = false;
  box.addEventListener('click', e => { const r = e.target.closest('[data-i]'); if (!r || checked || D[+r.dataset.i][0] === 'h') return; r.classList.toggle('pick'); });
  $('[data-x=chk]', fig).addEventListener('click', () => {
    checked = true; const found = new Set(); let wrong = 0;
    $$('[data-i]', box).forEach(r => { const d = D[+r.dataset.i], p = r.classList.contains('pick'); r.classList.remove('pick'); if (d[2] && p) { r.classList.add('hit'); found.add(d[2]); } else if (d[2]) r.classList.add('miss'); else if (p) wrong++; });
    say.innerHTML = '<li>找到 ' + found.size + ' / 6' + (wrong ? '，另外点了 ' + wrong + ' 行没问题的（看得仔细不是坏事）' : '') + '。绿色是你找到的，红色是漏掉的：</li>' + [1, 2, 3, 4, 5, 6].map(k => '<li>' + (found.has(k) ? '✓ ' : '✗ ') + WHY[k] + '</li>').join('') + '<li>还有那句“所有测试通过 ✅”：有第 3 个问题在，测试根本不可能通过。它没跑，或者没看结果（第六种错）。</li>';
  });
  $('[data-x=clr]', fig).addEventListener('click', () => { checked = false; $$('[data-i]', box).forEach(r => r.classList.remove('pick', 'hit', 'miss')); say.innerHTML = ''; });
});

dev('#fuzzFig', fig => {
  const H = 10, W = 14;
  let wgt = 1, seed = 2026;
  const mk = r => { const g = []; for (let y = 0; y < H; y++) { const row = []; for (let x = 0; x < W; x++) row.push(r() < .2 ? 1 : 0); g.push(row); } g[0][0] = 0; g[H - 1][W - 1] = 0; return g; };
  const nb = (g, y, x) => [[-1, 0], [0, 1], [1, 0], [0, -1]].map(([a, b]) => [y + a, x + b]).filter(([a, b]) => a >= 0 && a < H && b >= 0 && b < W && !g[a][b]);
  const trace = (came, k) => { const p = [k]; while (came[p[p.length - 1]] !== null) p.push(came[p[p.length - 1]]); return p.reverse(); };
  const bfs = g => { const came = {'0,0': null}, q = [[0, 0]]; while (q.length) { const [y, x] = q.shift(), k = y + ',' + x; if (y === H - 1 && x === W - 1) return trace(came, k); nb(g, y, x).forEach(([a, b]) => { const kk = a + ',' + b; if (!(kk in came)) { came[kk] = k; q.push([a, b]); } }); } return null; };
  const astar = (g, w) => {
    const hh = (y, x) => w * ((H - 1 - y) + (W - 1 - x));
    const came = {'0,0': null}, cost = {'0,0': 0}, done = new Set(), heap = [[hh(0, 0), 0, 0, 0]];
    while (heap.length) {
      heap.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
      const [, gg, y, x] = heap.shift(), k = y + ',' + x;
      if (done.has(k)) continue; done.add(k);
      if (y === H - 1 && x === W - 1) return trace(came, k);
      nb(g, y, x).forEach(([a, b]) => { const kk = a + ',' + b, ng = gg + 1; if (ng < (cost[kk] ?? 1e9)) { cost[kk] = ng; came[kk] = k; heap.push([ng + hh(a, b), ng, a, b]); } });
    }
    return null;
  };
  const pic = (g, p1, p2, bad) => {
    const s = 6, on1 = new Set((p1 || []).map(String)), on2 = new Set((p2 || []).map(String));
    let h = '<svg viewBox="0 0 ' + W * s + ' ' + H * s + '"' + (bad ? ' class="bad"' : '') + '>';
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const k = y + ',' + x; const c = g[y][x] ? 'var(--ink-3)' : on2.has(k) && bad && !on1.has(k) ? 'var(--red)' : on1.has(k) ? 'var(--ter)' : 'transparent'; if (c !== 'transparent') h += '<rect x="' + x * s + '" y="' + y * s + '" width="' + s + '" height="' + s + '" fill="' + c + '"/>'; }
    return h + '</svg>';
  };
  const run = () => {
    const r = rng(seed); let none = 0, bad = 0, h = '';
    for (let i = 0; i < 100; i++) {
      const g = mk(r), p1 = bfs(g), p2 = astar(g, wgt);
      if (!p1) none++;
      const b = !!p1 && p1.length !== p2.length;
      if (b) bad++;
      h += pic(g, p1, p2, b);
    }
    $('.fz', fig).innerHTML = h;
    kv($('.kv', fig), [['地图', 100], ['根本没有路', none], ['两边路长不一样', bad], ['A*', wgt === 1 ? '正确的' : '估计 × 2']]);
  };
  fig.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.h) { wgt = +b.dataset.h; $$('[data-h]', fig).forEach(x => x.classList.toggle('on', x === b)); }
    if (b.dataset.x) seed++;
    run();
  });
  run();
});
