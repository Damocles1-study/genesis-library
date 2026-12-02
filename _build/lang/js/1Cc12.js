/* ---------- 第十二章：闭包记住的盒子；先猜再跑 ---------- */
dev('#closureFig', fig => {
  const SRC = 'fn make_counter() -> fn() -> int {\n    var n = 0;\n    fn inc() -> int {\n        n = n + 1;\n        return n;\n    }\n    return inc;\n}\nfn main() {\n    var c1 = make_counter();\n    var c2 = make_counter();\n    print(c1());\n    print(c1());\n    print(c2());\n}';
  const code = $('[data-k="code"]', fig), envs = $('[data-k="envs"]', fig), kept = $('[data-k="kept"]', fig), out = $('[data-k="out"]', fig), say = $('.say', fig);
  const fv = v => v && v.fn ? '函数 ' + v.fn.name + (v.env.parent ? '（记住 ' + v.env.id + ' 号盒子）' : '') : fmtVal(v);
  const box = (e, label) => '<div class="asm" style="margin:4px 0"><div class="c">' + e.id + ' 号盒子 · ' + esc(e.tag) + (label || '') + '</div>' + ([...e.vars.entries()].filter(([k, v]) => !(v && v.fn && !e.parent)).map(([k, v]) => '<div>' + esc(k) + ' = ' + esc(fv(v)) + '</div>').join('') || '<div class="c">（空的）</div>') + '</div>';
  let snaps = [], k = 0;
  const snap = (env, R, line) => {
    const chain = []; for (let e = env; e; e = e.parent) chain.push(e);
    const caught = new Map(); const scan = e => { for (const v of e.vars.values()) if (v && v.fn && v.env.parent && !caught.has(v.env.id)) { caught.set(v.env.id, v.env); scan(v.env); } };
    chain.forEach(scan);
    return {line, out: R.out, envs: chain.map((e, i) => box(e, i === 0 ? '（最里面）' : '')).join(''), kept: [...caught.values()].map(e => box(e)).join('') || '<div class="c" style="font-size:13px">（还没有）</div>'};
  };
  const R = daoRun(SRC, {onStmt: (s, env, R) => { if (s.k !== 'Block') snaps.push(snap(env, R, s.line)); }});
  snaps.push(snap(R.glob, R, 0));
  const draw = () => { const s = snaps[k];
    code.innerHTML = daoHighlight(SRC, s.line || undefined); envs.innerHTML = s.envs; kept.innerHTML = s.kept;
    out.innerHTML = '<span>已经打印：<b>' + esc(s.out.trim() || '（还没有）') + '</b></span><span>第 ' + (k + 1) + ' / ' + snaps.length + ' 步</span>';
    say.textContent = !s.line ? '程序结束。打出 1 2 1：c1 的盒子里 n 数到了 2，c2 的盒子里 n 才是 1。' : s.line === 7 ? 'make_counter 马上要交回 inc 了。它这一次调用的盒子会被 inc 记住，所以不会被扔掉。' : s.line === 4 ? 'inc 正在给 n 加一：n 不在 inc 自己的盒子里，要往外找，找到的是它出生时的那个盒子。' : '正要执行第 ' + s.line + ' 行。'; };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; k = b.dataset.x === 'reset' ? 0 : b.dataset.x === 'back' ? Math.max(0, k - 1) : Math.min(snaps.length - 1, k + 1); draw(); });
  draw();
});
dev('#predictFig', fig => {
  const P = ['fn make_counter() -> fn() -> int {\n    var n = 0;\n    fn inc() -> int { n = n + 1; return n; }\n    return inc;\n}\nfn main() {\n    var a = make_counter();\n    var b = make_counter();\n    print(a()); print(b()); print(a()); print(a()); print(b());\n}',
    'fn make_adder(k: int) -> fn(int) -> int {\n    fn add(x: int) -> int { return x + k; }\n    return add;\n}\nfn main() {\n    var add10 = make_adder(10);\n    var add1 = make_adder(1);\n    print(add10(5));\n    print(add1(add10(5)));\n    print(make_adder(100)(add1(0)));\n}',
    'fn sq(x: int) -> int { return x * x; }\nfn neg(x: int) -> int { return -x; }\nfn twice(f: fn(int) -> int, x: int) -> int { return f(f(x)); }\nfn main() {\n    print(twice(sq, 2));\n    print(twice(neg, 7));\n    print(twice(sq, twice(sq, 2)));\n}',
    'var x = 1;\nfn outer() -> fn() -> int {\n    var x = 10;\n    fn inner() -> int {\n        x = x + 1;\n        return x;\n    }\n    return inner;\n}\nfn main() {\n    var f = outer();\n    print(f());\n    print(f());\n    print(x);\n}'];
  const sel = $('select', fig), code = $('[data-k="code"]', fig), g = $('[data-k="guess"]', fig), say = $('.say', fig);
  const show = () => { code.innerHTML = daoHighlight(P[+sel.value]); g.value = ''; say.textContent = ''; };
  $('[data-x="run"]', fig).addEventListener('click', () => { let r; try { r = daoRun(P[+sel.value]).out.trim(); } catch (e) { say.textContent = e.message; return; }
    const mine = g.value.trim().split(/[\s,，]+/).filter(Boolean).join(' ');
    say.innerHTML = '程序打出：<b>' + esc(r) + '</b>。' + (!mine ? '' : mine === r ? '<b style="color:var(--l1)">你猜对了！</b>' : '<span class="err">和你猜的“' + esc(mine) + '”不一样。</span>想一想每个闭包记住的是哪个盒子。'); });
  sel.addEventListener('change', show);
  show();
});
