/* ---------- 第二十二章 · 两段锁和死锁 ---------- */
dev('#lockFig', box => {
  const SC = [
    ['先读后写', false, [['R', 'A'], ['R', 'B'], ['W', 'A', l => l.A - 5], ['W', 'B', l => l.B + 5]], [['R', 'B'], ['R', 'A'], ['W', 'B', l => l.B - 3], ['W', 'A', l => l.A + 3]],
      'T1：小格的 A 搬 5 块给 B；T2：B 搬 3 块给 A。两个人都先读两边再写。'],
    ['读就拿排他锁', true, [['R', 'A'], ['R', 'B'], ['W', 'A', l => l.A - 5], ['W', 'B', l => l.B + 5]], [['R', 'B'], ['R', 'A'], ['W', 'B', l => l.B - 3], ['W', 'A', l => l.A + 3]],
      '同样的两笔转账，可是读的时候就拿 X 锁（像 SELECT ... FOR UPDATE）。'],
    ['各改各的', false, [['R', 'A'], ['W', 'A', l => l.A - 1], ['R', 'C'], ['W', 'C', l => l.C + 1]], [['R', 'B'], ['W', 'B', l => l.B - 2], ['R', 'D'], ['W', 'D', l => l.D + 2]],
      'T1 只碰 A 和 C，T2 只碰 B 和 D，谁也不挡谁。']
  ];
  let sc = 0, S;
  const reset = () => {
    S = {db: {A: 20, B: 20, C: 20, D: 20}, pc: {1: 0, 2: 0}, L: {1: {}, 2: {}}, undo: {1: [], 2: []}, locks: {}, wait: {}, done: {}, log: [], msg: SC[sc][4], aborts: 0};
  };
  const prog = t => SC[sc][t + 1];
  const holders = (t, x, mode) => Object.entries(S.locks[x] || {}).filter(([u, m]) => +u !== t && (mode === 'X' || m === 'X')).map(([u]) => +u);
  const release = t => { Object.values(S.locks).forEach(h => delete h[t]); };
  const abort = t => {
    S.undo[t].reverse().forEach(([x, v]) => S.db[x] = v);
    release(t); S.pc[t] = 0; S.L[t] = {}; S.undo[t] = []; delete S.wait[t]; S.aborts++;
    S.log.push('撤销 T' + t);
  };
  const step = t => {
    if (S.done[t]) { S.msg = 'T' + t + ' 已经提交了。'; return; }
    const p = prog(t);
    if (S.pc[t] === p.length) {
      release(t); S.done[t] = true; S.log.push('C' + t);
      S.msg = 'T' + t + ' 提交，所有的锁一起放掉。'; delete S.wait[t];
      return;
    }
    const [a, x, f] = p[S.pc[t]], mode = a === 'R' && !SC[sc][1] ? 'S' : 'X';
    const h = S.locks[x] = S.locks[x] || {};
    const hs = holders(t, x, mode);
    if (hs.length) {
      S.wait[t] = hs;
      const E = new Map(); Object.entries(S.wait).forEach(([u, vs]) => vs.forEach(v => E.set(u + '>' + v, '')));
      const c = txnCycle([1, 2], E);
      if (c) { abort(2); S.msg = '死锁！T1 等 T2、T2 等 T1，等待图里有圈。撤销年轻的 T2：放开它的锁、改过的值改回去，它要从头再来。'; }
      else S.msg = 'T' + t + ' 要 ' + x + ' 的 ' + mode + ' 锁，可 T' + hs.join('、T') + ' 拿着 ' + (S.locks[x][hs[0]]) + ' 锁 → 等。';
      return;
    }
    delete S.wait[t];
    const had = h[t];
    if (h[t] !== 'X') h[t] = mode;
    if (a === 'R') S.L[t][x] = S.db[x]; else { S.undo[t].push([x, S.db[x]]); S.db[x] = f(S.L[t]); }
    S.pc[t]++;
    S.log.push(a + t + '(' + x + ')');
    S.msg = 'T' + t + (had === mode || had === 'X' ? ' 已经有 ' + x + ' 的锁，' : (had === 'S' && mode === 'X' ? ' 把 ' + x + ' 的 S 锁升级成 X 锁，' : ' 拿到 ' + x + ' 的 ' + mode + ' 锁，')) + (a === 'R' ? '读到 ' + x + ' = ' + S.L[t][x] + '。' : '把 ' + x + ' 写成 ' + S.db[x] + '。');
  };
  const draw = () => {
    $('[data-k="prog"]', box).innerHTML = [1, 2].map(t => 'T' + t + '：\n' + prog(t).map(([a, x], i) => {
      const mk = S.done[t] || i < S.pc[t] ? '✓' : i === S.pc[t] ? (S.wait[t] ? '⏳' : '▶') : ' ';
      return ' ' + mk + ' ' + (a === 'R' ? '读 ' : '写 ') + x;
    }).join('\n') + '\n ' + (S.done[t] ? '✓' : S.pc[t] === prog(t).length ? '▶' : ' ') + ' 提交').join('\n\n');
    const rows = Object.entries(S.locks).filter(([x, h]) => Object.keys(h).length).sort();
    $('[data-k="locks"]', box).innerHTML = '锁表\n' + (rows.length ? rows.map(([x, h]) => ' ' + x + '：' + Object.entries(h).map(([u, m]) => 'T' + u + ' ' + m).join('，')).join('\n') : ' （空）') +
      '\n\n在等\n' + (Object.keys(S.wait).length ? Object.entries(S.wait).map(([u, vs]) => ' T' + u + ' 等 T' + vs.join('、T')).join('\n') : ' （没有）') +
      '\n\n做过的\n ' + (S.log.join(' ') || '（还没有）');
    const E = new Map(); Object.entries(S.wait).forEach(([u, vs]) => vs.forEach(v => E.set(u + '>' + v, '')));
    $('[data-k="svg"]', box).innerHTML = txnGraph([1, 2], E, {id: 'lkf', H: 110, hi: cycleEdges(txnCycle([1, 2], E))}) + txt(180, 104, '等待图：箭头从等的人指向被等的人', {s: 11, c: 'var(--ink-3)'});
    const used = SC[sc] === SC[2] ? ['A', 'B', 'C', 'D'] : ['A', 'B'];
    kv($('[data-k="kv"]', box), used.map(x => [x, S.db[x]]).concat([['加起来', used.reduce((s, x) => s + S.db[x], 0)], ['撤销过', S.aborts + ' 次']]));
    $('.say', box).textContent = S.msg + (S.done[1] && S.done[2] ? ' 两个都提交了，木头总数没变。' : '');
  };
  btnRow($('[data-k="sc"]', box), SC.map(s => s[0]), 0, i => { sc = i; reset(); draw(); });
  box.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x; if (x === 'r') reset(); else step(+x); draw(); });
  reset(); draw();
});

dev('#wdFig', box => {
  const TS = [5, 10, 15];
  let req = 2, hold = 0;
  const row = (k, cur, other) => TS.map((t, i) => '<button class="btn' + (i === cur ? ' on' : '') + '" data-' + k + '="' + i + '"' + (i === other ? ' disabled' : '') + '>T' + t + '</button>').join('');
  const MAIN = [['不加锁', 20.0, '255 批木头总数变了'], ['两段锁+找环', 83.5, '死锁 3107 次'], ['读就拿排他锁', 37.2, '死锁 118 次'], ['等待-死亡', 74.3, '撤销重来 5012 次'], ['受伤-等待', 37.6, '撤销重来 1225 次']];
  const draw = () => {
    $('[data-k="req"]', box).innerHTML = row('r', req, hold);
    $('[data-k="hold"]', box).innerHTML = row('h', hold, req);
    const a = TS[req], b = TS[hold], older = a < b;
    kv($('[data-k="kv"]', box), [['谁老', older ? 'T' + a + '（要锁的）' : 'T' + b + '（拿着锁的）'], ['等待-死亡', older ? 'T' + a + ' 等' : 'T' + a + ' 死：撤销重来，时间戳还是 ' + a], ['受伤-等待', older ? 'T' + b + ' 受伤：被撤销，T' + a + ' 拿到锁' : 'T' + a + ' 等']]);
    $('[data-k="bars"]', box).innerHTML = MAIN.map((m, i) => '<div><span>' + m[0] + '</span><i class="' + (i ? '' : 't') + '" style="width:' + (m[1] / 85 * 100) + '%"></i><b>' + m[1] + ' 拍</b></div>').join('') +
      '<p class="dim" style="font-size:13px;margin:4px 0 0">一批四个转账事务平均要走几拍才全部提交（主线第 22 步）。' + MAIN.map(m => m[0] + '：' + m[2]).join('；') + '。</p>';
    $('.say', box).textContent = older ? '要锁的比拿着锁的老。等待-死亡里老的可以等；受伤-等待里老的不等，直接把年轻的撤销。' : '要锁的比拿着锁的年轻。等待-死亡里年轻的不等，自己撤销；受伤-等待里年轻的可以等老的。两种办法都只让等待朝一个方向，所以不会绕成圈。';
  };
  box.addEventListener('click', e => { const b = e.target.closest('button'); if (!b || b.disabled) return; if (b.dataset.r) req = +b.dataset.r; if (b.dataset.h) hold = +b.dataset.h; draw(); });
  draw();
});
