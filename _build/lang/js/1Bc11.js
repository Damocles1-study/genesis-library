/* ---------- 第十一章：解释器一步一步；编译时还是运行时 ---------- */
const fmtVal = v => Array.isArray(v) ? '[' + v.join(', ') + ']' : v && v.fn ? '函数 ' + v.fn.name : typeof v === 'boolean' ? (v ? 'true' : 'false') : String(v);
function envSnap(env){
  const out = [];
  for (let e = env; e; e = e.parent) { const vs = [...e.vars.entries()].filter(([k, v]) => !(v && v.fn && !e.parent)).map(([k, v]) => [k, fmtVal(v)]); out.push({tag: e.tag, vars: vs}); }
  return out;
}
function envHtml(snap){
  return snap.map((f, i) => '<div class="asm" style="margin:4px 0"><div class="c">' + esc(f.tag) + (i === 0 ? '（最里面）' : '') + '</div>' + (f.vars.length ? f.vars.map(([k, v]) => '<div>' + esc(k) + ' = ' + esc(v) + '</div>').join('') : '<div class="c">（空的）</div>') + '</div>').join('');
}
dev('#stepFig', fig => {
  const P = ['fn main() {\n    var sum = 0;\n    var i = 1;\n    while i <= 4 {\n        sum = sum + i;\n        i = i + 1;\n    }\n    print(sum);\n}',
    'fn fact(n: int) -> int {\n    if n <= 1 { return 1; }\n    return n * fact(n - 1);\n}\nfn main() {\n    print(fact(4));\n}',
    'var a: [int; 5];\nfn main() {\n    a[0] = 3; a[1] = 9; a[2] = 4; a[3] = 9; a[4] = 1;\n    var best = a[0];\n    var i = 1;\n    while i < 5 {\n        if a[i] > best { best = a[i]; }\n        i = i + 1;\n    }\n    print(best);\n}'];
  const sel = $('select', fig), code = $('[data-k="code"]', fig), envs = $('[data-k="envs"]', fig), out = $('[data-k="out"]', fig), say = $('.say', fig);
  let snaps = [], k = 0;
  const reset = () => { snaps = []; const src = P[+sel.value];
    const R = daoRun(src, {onStmt: (s, env, R) => { if (s.k !== 'Block' && snaps.length < 400) snaps.push({line: s.line, kind: s.k, env: envSnap(env), out: R.out}); }});
    snaps.push({line: 0, kind: 'end', env: envSnap(R.glob), out: R.out}); k = 0; draw(); };
  const NAMES = {Var: '声明一个变量', Assign: '赋值', If: 'if', While: '进入或继续 while', Return: 'return', ExprStmt: '调用'};
  const draw = () => { const s = snaps[k], src = P[+sel.value];
    code.innerHTML = daoHighlight(src, s.line || undefined);
    envs.innerHTML = envHtml(s.env);
    out.innerHTML = '<span>已经打印：<b>' + esc(s.out.trim() || '（还没有）') + '</b></span><span>第 ' + (k + 1) + ' / ' + snaps.length + ' 步</span>';
    say.textContent = s.kind === 'end' ? '程序结束了。函数的盒子都已经撤掉，只剩全局的。' : '正要执行第 ' + s.line + ' 行：' + (NAMES[s.kind] || s.kind) + '。现在有 ' + s.env.length + ' 层盒子。'; };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; if (b.dataset.x === 'reset') k = 0; else if (b.dataset.x === 'back') k = Math.max(0, k - 1); else k = Math.min(snaps.length - 1, k + 1); draw(); });
  sel.addEventListener('change', reset);
  reset();
});
dev('#whenFig', fig => {
  const Q = [
    ['用了一个没声明过的变量 total。', 'c', '第七章查户口时就发现了。'],
    ['var ok: bool = 3;', 'c', '第八章类型检查。'],
    ['print(10 / n);，运行到这里时 n 是 0。', 'r', '编译器不知道 n 会是几。'],
    ['a[i] = 1;，运行到这里时 i 是 7，可数组只有 5 格。', 'r', '下标也是算出来的。岛语的解释器会报错；第十七章编译到小芯以后，就不检查了。'],
    ['while 后面少写了一个右大括号。', 'c', '第一部的语法分析就发现了。'],
    ['一个函数自己调用自己，永远停不下来。', 'r', '运行时调用越来越深，解释器在 400 层时报“调用太深了”。一般来说，编译器没法判断程序会不会停（停机问题，《算筹》第六章）。'],
    ['fib(1, 2);，fib 只要一个参数。', 'c', '类型检查时比一比参数个数。'],
    ['写了 while true { }，程序卡住了。', 'r', '死循环；解释器跑到步数上限才停下。']
  ];
  let i = 0, right = 0, done = 0, answered = false;
  const q = $('[data-k="q"]', fig), exb = $('[data-k="ex"]', fig), kvb = $('.kv', fig);
  const show = () => { q.textContent = Q[i][0]; exb.textContent = ''; answered = false; kv(kvb, [['第', (i + 1) + ' / ' + Q.length + ' 题'], ['答对', right + ' / ' + done]]); };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-a]'); if (!b) return;
    if (answered) { i = (i + 1) % Q.length; if (!i) right = done = 0; return show(); }
    answered = true; done++; const ok = b.dataset.a === Q[i][1]; if (ok) right++;
    exb.innerHTML = (ok ? '<b style="color:var(--l1)">对。</b>' : '<b class="err">不对。</b>') + esc(Q[i][2]) + ' <small class="dim">（再点一下看下一题）</small>';
    kv(kvb, [['第', (i + 1) + ' / ' + Q.length + ' 题'], ['答对', right + ' / ' + done]]); });
  show();
});
