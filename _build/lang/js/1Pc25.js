/* ---------- 第二十五章：把字节码翻成 JavaScript；猜类型，猜错了退回去 ----------
   和主线第 25 步同一个办法：先算出每条字节码前栈有多深，栈格子就成了固定的变量 s0、s1……，
   跳转目标切成块，用 for(;;) + switch(b) 跳。 */
function bcDepths(f) {
  const EFF = {CONST: 1, LOAD: 1, GLOAD: 1, STORE: -1, GSTORE: -1, NEG: 0, NOT: 0, JMP: 0, JF: -1, JT: -1, DUP: 1, POP: -1, NEWARR: 0, INDEX: -1, SETINDEX: -3, RET: -1, RET0: 0};
  const D = new Array(f.code.length), work = [[0, 0]];
  while (work.length) {
    const [pc, d] = work.pop(); if (pc >= f.code.length || D[pc] !== undefined) continue; D[pc] = d;
    const [op, a] = f.code[pc];
    let e = op in EFF ? EFF[op] : (op === 'CALL' || op === 'BUILTIN') ? 1 - a[1] : -1;
    if (op === 'RET' || op === 'RET0') continue;
    if (op === 'JMP') { work.push([a, d]); continue; }
    if (op === 'JF' || op === 'JT') work.push([a, d + e]);
    work.push([pc + 1, d + e]);
  }
  return D;
}
function bcToJs(f) {
  const D = bcDepths(f), C = f.code, lead = new Set([0]);
  C.forEach(([op, a], i) => { if (op === 'JMP' || op === 'JF' || op === 'JT') { lead.add(a); lead.add(i + 1); } });
  const W = x => '((' + x + ') << 16 >> 16)', L = n => 'l_' + n, S = k => 's' + k;
  const lines = [], locals = new Set(f.params); let maxd = 0;
  C.forEach(([op, a]) => { if (op === 'STORE' || op === 'LOAD') locals.add(a); });
  const BIN = {ADD: '+', SUB: '-', LT: '<', LE: '<=', GT: '>', GE: '>=', EQ: '===', NE: '!=='};
  C.forEach(([op, a], i) => {
    if (D[i] === undefined) return;          // 走不到的字节码不翻
    if (lead.has(i)) lines.push('    case ' + i + ':');
    const d = D[i], t = S(d - 1), u = S(d - 2); maxd = Math.max(maxd, d + 1);
    let s;
    switch (op) {
      case 'CONST': if (typeof a === 'string' && a.startsWith('函数')) throw new Error('这个装置不翻把函数当值用的程序'); s = S(d) + ' = ' + JSON.stringify(a); break;
      case 'LOAD': s = S(d) + ' = ' + L(a); break;
      case 'GLOAD': s = S(d) + ' = G.' + a; break;
      case 'STORE': s = L(a) + ' = ' + t; break;
      case 'GSTORE': s = 'G.' + a + ' = ' + t; break;
      case 'MUL': s = u + ' = Math.imul(' + u + ', ' + t + ') << 16 >> 16'; break;
      case 'DIV': case 'MOD': s = 'if (!' + t + ') throw new Error("除以 0"); ' + u + ' = ' + (op === 'DIV' ? W('Math.trunc(' + u + ' / ' + t + ')') : W(u + ' % ' + t)); break;
      case 'NEG': s = t + ' = ' + W('-' + t); break;
      case 'NOT': s = t + ' = !' + t; break;
      case 'JMP': s = 'b = ' + a + '; continue'; break;
      case 'JF': s = 'if (!' + t + ') { b = ' + a + '; continue; }'; break;
      case 'JT': s = 'if (' + t + ') { b = ' + a + '; continue; }'; break;
      case 'DUP': s = S(d) + ' = ' + t; break;
      case 'POP': s = '// 扔掉 ' + t; break;
      case 'NEWARR': s = t + ' = new Array(' + t + ').fill(0)'; break;
      case 'INDEX': s = u + ' = ' + u + '[' + t + ']'; break;
      case 'SETINDEX': s = S(d - 3) + '[' + u + '] = ' + t; break;
      case 'BUILTIN': { const args = Array.from({length: a[1]}, (_, k) => S(d - a[1] + k)); s = S(d - a[1]) + ' = OUT.' + a[0] + '(' + args.join(', ') + ')'; break; }
      case 'CALL': { const args = Array.from({length: a[1]}, (_, k) => S(d - a[1] + k)); s = S(d - a[1]) + ' = F.' + a[0] + '(' + args.join(', ') + ')'; break; }
      case 'RET': s = 'return ' + t; break;
      case 'RET0': s = 'return null'; break;
      default: s = BIN[op] ? u + ' = ' + (/[<>=!]/.test(BIN[op]) ? u + ' ' + BIN[op] + ' ' + t : W(u + ' ' + BIN[op] + ' ' + t)) : '// ?' + op;
    }
    lines.push('      ' + s + (/[}]$/.test(s) || /^\/\//.test(s) ? '' : ';'));
  });
  const ps = f.params.map(L), ls = [...locals].filter(x => !f.params.includes(x)).map(L);
  const vars = ['b = 0'].concat(ls.map(x => x + ' = 0'), Array.from({length: maxd}, (_, k) => S(k)));
  return 'function jit_' + f.name + '(' + ps.join(', ') + ') {\n  let ' + vars.join(', ') + ';\n  for (;;) switch (b) {\n' + lines.join('\n') + '\n  }\n}';
}
function bcJit(P) {
  const G = {}, F = {}, OUT = {text: '', print: v => { OUT.text += v + ' '; return null; }, puts: v => { OUT.text += v + '\n'; return null; }, putc: v => { OUT.text += String.fromCharCode(v & 127); return null; }};
  const all = Object.values(P.funs).concat([P.init]);
  const src = {};
  all.forEach(f => { src[f.name] = bcToJs(f); });
  Object.values(P.funs).forEach(f => { F[f.name] = new Function('G', 'F', 'OUT', src[f.name] + '\nreturn jit_' + f.name + ';')(G, F, OUT); });
  return {F, G, OUT, src};
}
dev('#jitFig', fig => {
  const bc = $('[data-k="bc"]', fig), js = $('[data-k="js"]', fig), box = $('[data-k="bars"]', fig), say = $('.say', fig);
  const SRC = n => 'fn fib(n: int) -> int {\n    if n < 2 { return n; }\n    return fib(n - 1) + fib(n - 2);\n}\nfn main() { print(fib(' + n + ')); }';
  const P0 = bcCompile(daoParse(SRC(20))), f = P0.funs.fib;
  bc.innerHTML = f.code.map((c, i) => '<div><span class="a">' + String(i).padStart(3) + '  </span>' + c[0].padEnd(9) + ' ' + esc(bcArg(c[0], c[1])) + '</div>').join('');
  js.innerHTML = bcToJs(f).split('\n').map(l => '<div>' + esc(l).replace(/(\/\/.*)$/, '<span class="c">$1</span>').replace(/^(\s*case \d+:)/, '<span class="lb">$1</span>') + '</div>').join('');
  const getN = slider('jitN', v => v, () => { box.innerHTML = ''; say.textContent = '按“跑一次”。n 大一点差距更明显（n = 24 时树遍历要好几秒）。'; });
  const time = fn => { const t = performance.now(); const r = fn(); return [performance.now() - t, r]; };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x="go"]'); if (!b) return;
    const n = getN(); say.textContent = '在算……'; box.innerHTML = '';
    setTimeout(() => {
      try {
        const src = SRC(n);
        const [t1, r1] = time(() => daoRun(src, {limit: 2e7}).out.trim());
        const P = bcCompile(daoParse(src));
        const [t2, r2] = time(() => { const M = bcVM(P); M.start('main'); while (!M.done) M.step(); return M.out.trim(); });
        const [tc, J] = time(() => bcJit(P));
        const [t3, r3] = time(() => { J.OUT.text = ''; J.F.main(); return J.OUT.text.trim(); });
        const fibJs = k => k < 2 ? k : fibJs(k - 1) + fibJs(k - 2);
        const [t4] = time(() => fibJs(n));
        const rows = [['树遍历解释器', t1, r1], ['字节码虚拟机', t2, r2], ['翻成 JavaScript', t3 + tc, r3], ['直接写 JavaScript', t4, '']], mx = Math.max(...rows.map(r => r[1]));
        box.innerHTML = '<div class="hbars">' + rows.map((r, i) => '<div><span>' + r[0] + '</span><i class="' + ['', 't', 'g', ''][i] + '" style="width:' + (r[1] / mx * 100).toFixed(1) + '%"></i><b>' + (r[1] < 10 ? r[1].toFixed(1) : Math.round(r[1])) + ' ms</b></div>').join('') + '</div>';
        say.textContent = 'fib(' + n + ') = ' + r3 + '，三种办法算出来' + (r1 === r2 && r2 === r3 ? '一样' : '不一样（出错了）') + '。翻成 JavaScript 那一行里，翻译加上浏览器编译花了 ' + tc.toFixed(1) + ' ms。浏览器的 JavaScript 引擎自己也是即时编译的：它看到 jit_fib 很热，又把它编成了机器码。不同电脑、每次运行的时间都不一样，看倍数就好。';
      } catch (err) { say.innerHTML = '<span class="err">' + esc(err.message) + '</span>'; }
    }, 30);
  });
});
dev('#icFig', fig => {
  const st = $('[data-k="st"]', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const HOT = 300, C_INT = 10, C_COMP = 500, C_FAST = 1;
  let S;
  const reset = () => { S = {mode: 'interp', calls: 0, hot: 0, cost: 0, naive: 0, comps: 0, deopts: 0, seen: new Set(), log: '还没有调用。'}; draw(); };
  const MODES = {interp: '解释执行（数着热度）', fast: '编译好的快代码（猜：都是整数）', generic: '编译好的通用代码（整数、字符串都会）'};
  const draw = () => {
    st.innerHTML = Object.entries(MODES).map(([k, v]) => '<span class="tag' + (S.mode === k ? ' on' : '') + '">' + v + '</span>').join('<span>→</span>');
    kv(kvb, [['调用次数', S.calls], ['热度', S.mode === 'interp' ? S.hot + ' / ' + HOT : '—'], ['编译了', S.comps + ' 次'], ['去优化', S.deopts + ' 次'], ['花的时间', S.cost], ['一直解释要花', S.naive]]);
    say.textContent = S.log;
  };
  const call = type => {
    S.calls++; S.naive += C_INT; S.seen.add(type);
    if (S.mode === 'fast' && type !== 'int') { S.mode = 'interp'; S.hot = 0; S.deopts++; S.cost += C_INT; S.ev = true; S.log = '守卫发现 a 不是整数！去优化：退回解释器。它记住了“这里会来字符串”，下次热了会编译成通用代码。'; return; }
    if (S.mode === 'interp') {
      S.cost += C_INT; S.hot++;
      if (S.hot >= HOT) { S.comps++; S.cost += C_COMP; S.mode = S.seen.size > 1 ? 'generic' : 'fast'; S.ev = true; S.log = S.mode === 'fast' ? '热了！到目前为止只见过整数，于是编译成“只会整数加法”的快代码，前面加一个守卫。' : '又热了。这次见过两种类型，编译成通用代码：慢一点，但不会再退回去。'; }
      else S.log = '解释执行中，热度 ' + S.hot + ' / ' + HOT + '。';
      return;
    }
    S.cost += S.mode === 'fast' ? C_FAST : 3;
    if (!S.ev) S.log = S.mode === 'fast' ? '跑的是快代码，每次只花 1。' : '跑的是通用代码，每次花 3。';
  };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'reset') return reset();
    S.ev = false;
    if (b.dataset.x === 'int') { for (let i = 0; i < 100; i++) call('int'); } else call('str');
    draw(); });
  reset();
});
