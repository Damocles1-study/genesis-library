/* ---------- 第二十六章：小步和请求 ---------- */
dev('#stepFig', fig => {
  const TOTAL = 240, P = .02;
  const sim = (n, r) => {
    let read = 0, runs = 0, reverts = 0, bugs = 0; const per = [];
    for (let done = 0; done < TOTAL;) {
      const m = Math.min(n, TOTAL - done); let b = 0;
      for (let i = 0; i < m; i++) if (r() < P) b++;
      runs++; let cost = 0;
      if (b >= 3) { reverts++; cost += m; read += m; runs++; b = 0; for (let i = 0; i < m; i++) if (r() < P) b++; }
      while (b > 0) { cost += m; read += m; runs++; b--; bugs++; }
      per.push([m, cost]); done += m;
    }
    return {read, runs, reverts, bugs, per};
  };
  const svg = $('svg', fig), K = $('.kv', fig);
  let n = 40, last = null, seed = 3;
  const avg = {};
  const avgOf = m => { if (!avg[m]) { const r = rng(1000 + m); let s = 0, rv = 0; for (let k = 0; k < 200; k++) { const o = sim(m, r); s += o.read; rv += o.reverts; } avg[m] = [s / 200, rv / 200]; } return avg[m]; };
  const draw = () => {
    const W = 560, H = 150, L = 46, B = 128;
    const xs = []; for (let m = 10; m <= 240; m += 10) xs.push(m);
    const ys = xs.map(m => avgOf(m)[0]), ymax = Math.max(...ys) * 1.1;
    const X = m => L + (m - 10) / 230 * (W - L - 12), Y = v => B - v / ymax * (B - 12);
    let h = '<line x1="' + L + '" y1="' + B + '" x2="' + (W - 8) + '" y2="' + B + '" stroke="var(--rule)"/>';
    h += '<polyline fill="none" stroke="var(--main)" stroke-width="2" points="' + xs.map((m, i) => X(m) + ',' + Y(ys[i])).join(' ') + '"/>';
    h += '<line x1="' + X(n) + '" y1="10" x2="' + X(n) + '" y2="' + B + '" stroke="var(--ter)" stroke-dasharray="4 3"/>';
    h += txt(X(n), 10, '每步 ' + n + ' 行：平均读 ' + Math.round(avgOf(n)[0]) + ' 行', {s: 12, c: 'var(--ter)', a: X(n) > 380 ? 'end' : 'start'});
    [10, 60, 120, 180, 240].forEach(m => { h += txt(X(m), B + 14, m, {s: 11, c: 'var(--ink-3)'}); });
    h += txt(L - 4, Y(ymax / 1.1) + 4, Math.round(ymax / 1.1), {s: 11, c: 'var(--ink-3)', a: 'end'}) + txt(L - 4, B, '0', {s: 11, c: 'var(--ink-3)', a: 'end'});
    h += txt(W - 8, B - 4, '每一步的行数 →', {s: 11, c: 'var(--ink-3)', a: 'end'}) + txt(L + 4, 24, '为找错要读的行数（两百次平均）', {s: 11, c: 'var(--ink-3)', a: 'start'});
    svg.innerHTML = h;
    if (last) kv(K, [['这一遍埋下的错', last.bugs], ['跑了几次测试', last.runs], ['整步退回', last.reverts + ' 次'], ['为找错读的行数', last.read]]);
    else kv(K, [['平均读的行数', Math.round(avgOf(n)[0])], ['平均整步退回', avgOf(n)[1].toFixed(2) + ' 次']]);
  };
  slider('stepN', v => v + (v === 240 ? '（一口气写完）' : ''), v => { n = v; last = null; draw(); });
  $('[data-x=go]', fig).addEventListener('click', () => { last = sim(n, rng(seed++)); draw(); });
  $('[data-x=many]', fig).addEventListener('click', () => { last = null; draw(); });
});

dev('#promptFig', fig => {
  const C = [
    ['目标', '让小车沿着 A* 找到的路开过去，看它会不会撞墙。'],
    ['背景', '路由 carpath/plan.py 的 astar 给出，地图由 gridmap.py 读；计划在 docs/drive-plan.md。'],
    ['约束', '只用标准库；不改 plan.py、gridmap.py、web.py；不许改 tests/ 里已有的测试。'],
    ['完成标准', 'tests/test_drive.py 全过；python3 -m carpath drive grid.txt 印出“开了几步、到了吗、最大偏离、撞墙”。'],
    ['例子', '输出最后一行像这样：开了 102 步，到了吗：到了，最大偏离 0.54 格，撞墙：没有']
  ];
  const RISK = [
    ['不知道“开车”是指什么：动画？物理模拟？路径平滑？', 0],
    ['自己挑一个找路算法，甚至重写一个', 1],
    ['不知道该改哪些文件，到处找、到处改', 1],
    ['顺手装一个 numpy 或者画图的库', 2],
    ['觉得 plan.py 写得不好，顺便“优化”一下', 2],
    ['测试挂了就去改测试', 2],
    ['不知道什么时候算做完，要么做一半就停，要么停不下来', 3],
    ['不写测试，或者写了不跑', 3],
    ['输出格式随它高兴，以后的脚本、网页没法用', 4]
  ];
  const on = new Set();
  const bx = $('.pbtns', fig), q1 = $('.pq1', fig), q2 = $('.pq2', fig);
  bx.innerHTML = C.map((c, i) => '<button class="btn" data-i="' + i + '">+ ' + c[0] + '</button>').join('');
  const draw = () => {
    q1.textContent = on.size ? '给 carpath 加一个 drive 子命令。\n' + C.map((c, i) => on.has(i) ? c[0] + '：' + c[1] : '').filter(Boolean).join('\n') : '帮我加一个开车的功能。';
    const left = RISK.filter(r => !on.has(r[1]));
    q2.textContent = left.length ? left.map(r => '· ' + r[0]).join('\n') : '五样都写清楚了。剩下的，就交给计划模式和测试。';
  };
  bx.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; const i = +b.dataset.i; if (on.has(i)) on.delete(i); else on.add(i); b.classList.toggle('on', on.has(i)); draw(); });
  draw();
});
