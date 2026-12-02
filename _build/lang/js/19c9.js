/* ---------- 第九章：合一一步一步；猜类型 ---------- */
dev('#unifyFig', fig => {
  // 每个例子：程序、一串 [线索, 解出来以后的代换表, 说明]；和主线第 9 步推出的结果一致
  const EX = [
    {src: 'fn sq(x) { return x * x; }', steps: [
      ['x 的类型 = a，交回的类型 = b', {a: '?', b: '?'}, '先给不知道的都起代号。'],
      ['x * x 的左边：a = int', {a: 'int', b: '?'}, '乘号的左边要 int。'],
      ['x * x 的右边：a = int', {a: 'int', b: '?'}, '右边也是 x，a 已经是 int 了，对得上。'],
      ['return x * x：b = int', {a: 'int', b: 'int'}, '乘出来是 int，交回的就是 int。']], res: 'sq : fn(int) -> int'},
    {src: 'fn twice(f, x) { return f(f(x)); }', steps: [
      ['f : a，x : b，交回 c', {a: '?', b: '?', c: '?'}, '三个代号。'],
      ['f(x)：a = fn(b) -> d', {a: 'fn(b) -> d', b: '?', c: '?', d: '?'}, '调用 f：f 一定是一个函数，要 x 那样的东西，交回一个新代号 d。'],
      ['f(f(x))：a = fn(d) -> e', {a: 'fn(b) -> d', b: '?', c: '?', d: '?', e: '?'}, '再调用一次 f，这次给的是 d，交回 e。'],
      ['合一 fn(b) -> d 和 fn(d) -> e：b = d，d = e', {a: 'fn(b) -> b', b: '?', c: '?', d: 'b', e: 'b'}, 'f 只能有一个类型：参数对参数 b = d，返回对返回 d = e。'],
      ['return：c = e = b', {a: 'fn(b) -> b', b: '?', c: 'b', d: 'b', e: 'b'}, '交回的就是 b。b 一直没被说成具体的类型。']], res: 'twice : 对任何 b：fn(fn(b) -> b, b) -> b'},
    {src: 'fn id(x) { return x; }\nfn main() { print(id(7)); var t = id(true); }', steps: [
      ['id：x : a，交回 b', {a: '?', b: '?'}, '先推 id。'],
      ['return x：b = a', {a: '?', b: 'a'}, 'id 推完了：fn(a) -> a，a 没有被约束，泛化成“对任何 a”。'],
      ['main 里 id(7)：换一组新代号 a1，a1 = int', {a: '（任意）', a1: 'int'}, '每次用都换一组新代号（实例化）。'],
      ['main 里 id(true)：再换一组 a2，a2 = bool', {a: '（任意）', a1: 'int', a2: 'bool'}, '两次用各管各的，不打架。']], res: 'id : 对任何 a：fn(a) -> a'},
    {src: 'fn g(n) { if n { return n + 1; } return 0; }', steps: [
      ['n : a，交回 b', {a: '?', b: '?'}, '起代号。'],
      ['if n：a = bool', {a: 'bool', b: '?'}, 'if 的条件要 bool。'],
      ['n + 1 的左边：a = int', {a: 'bool', b: '?'}, '可是 a 已经是 bool 了：int 和 bool 对不上！'],
    ], res: '类型错误：第 1 行，“+”的左边：int 和 bool 对不上', bad: true}
  ];
  const sel = $('select', fig), code = $('[data-k="code"]', fig), clues = $('[data-k="clues"]', fig), sub = $('[data-k="sub"]', fig), say = $('.say', fig);
  let k = 0;
  const draw = () => { const E = EX[+sel.value];
    code.innerHTML = daoHighlight(E.src);
    clues.innerHTML = E.steps.slice(0, k).map((s, i) => '<div' + (i === k - 1 ? ' class="hi"' : '') + '>' + (i + 1) + '. ' + esc(s[0]) + '</div>').join('') || '<div class="c">（还没有线索）</div>';
    const m = k ? E.steps[k - 1][1] : {};
    sub.innerHTML = Object.entries(m).map(([a, t]) => '<div>' + a + ' = ' + esc(t) + '</div>').join('') || '<div class="c">—</div>';
    say.innerHTML = k ? esc(E.steps[k - 1][2]) + (k === E.steps.length ? '<br><b' + (E.bad ? ' class="err"' : '') + '>' + esc(E.res) + '</b>' : '') : '点“下一条线索”。'; };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const n = EX[+sel.value].steps.length; k = b.dataset.x === 'all' ? n : (k < n ? k + 1 : 0); draw(); });
  sel.addEventListener('change', () => { k = 0; draw(); });
  draw();
});
dev('#guessFig', fig => {
  const Q = [
    ['fn inc(x) { return x + 1; }', ['fn(int) -> int', '对任何 a：fn(a) -> a', 'fn(bool) -> int'], 0, '加号要 int。'],
    ['fn neg(b) { return not b; }', ['fn(int) -> int', 'fn(bool) -> bool', '对任何 a：fn(a) -> bool'], 1, 'not 要 bool，结果也是 bool。'],
    ['fn first(a, b) { return a; }', ['fn(int, int) -> int', '对任何 a、b：fn(a, b) -> a', '对任何 a：fn(a, a) -> a'], 1, 'b 根本没被用到，所以它可以是任何类型，而且不必和 a 一样。'],
    ['fn same(a, b) { return a == b; }', ['对任何 a：fn(a, a) -> bool', 'fn(int, int) -> int', '对任何 a、b：fn(a, b) -> bool'], 0, '== 要求两边一样，所以 a、b 是同一个代号；结果是 bool。（岛语的 == 只该用在 int 和 bool 上，推断器没有管这一点。）'],
    ['fn apply(f, x) { return f(x); }', ['fn(int, int) -> int', '对任何 a、b：fn(fn(a) -> b, a) -> b', '对任何 a：fn(a, a) -> a'], 1, 'f 收 x 那样的东西（a），交回某个东西（b），整个函数交回 b。'],
    ['fn loop(n) { while n > 0 { n = n - 1; } }', ['fn(int) -> int', 'fn(int) -> void', 'fn(bool) -> void'], 1, '没有 return 值，交回 void；n 和 0 比较、减 1，是 int。'],
    ['fn self(x) { return x(x); }', ['对任何 a：fn(a) -> a', 'fn(int) -> int', '类型错误：无限的类型'], 2, 'x 要等于 fn(x 的类型) -> …，自己套自己，出现检查不放行。']
  ];
  let i = 0, right = 0, done = 0, answered = false;
  const q = $('[data-k="q"]', fig), ops = $('[data-k="ops"]', fig), say = $('.say', fig), kvb = $('.kv', fig);
  const show = () => { q.innerHTML = daoHighlight(Q[i][0]); ops.innerHTML = Q[i][1].map((o, k) => '<button class="btn" data-o="' + k + '">' + esc(o) + '</button>').join('') ; say.textContent = ''; answered = false; kv(kvb, [['第', (i + 1) + ' / ' + Q.length + ' 题'], ['答对', right + ' / ' + done]]); };
  ops.addEventListener('click', e => { const b = e.target.closest('[data-o]'); if (!b) return;
    if (answered) { i = (i + 1) % Q.length; if (!i) right = done = 0; return show(); }
    answered = true; done++; const ok = +b.dataset.o === Q[i][2]; if (ok) right++;
    say.innerHTML = (ok ? '<b style="color:var(--l1)">对。</b>' : '<b class="err">不对，是“' + esc(Q[i][1][Q[i][2]]) + '”。</b>') + esc(Q[i][3]) + ' <small class="dim">（点任意一个按钮看下一题）</small>';
    kv(kvb, [['第', (i + 1) + ' / ' + Q.length + ' 题'], ['答对', right + ' / ' + done]]); });
  show();
});
