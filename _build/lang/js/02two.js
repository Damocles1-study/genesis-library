/* ---------- 第二部起共用：浏览器里的岛语（完整的分析器 + 树遍历解释器） ----------
   规则和主线 dao.py 的第 6、11、12 步一样：16 位整数、除法向零取整、print 打一个数和空格、puts 打一行。
   这里不做类型检查（第八、九章的装置另外演示），只查名字有没有声明。 */
const DAO_PREC = {or: 1, and: 2, '==': 4, '!=': 4, '<': 4, '<=': 4, '>': 4, '>=': 4, '+': 5, '-': 5, '*': 6, '/': 6, '%': 6};
function daoParse(src){
  const lx = daoLex(src); if (lx.err) throw new Error(lx.err);
  const T = lx.toks; let i = 0;
  const peek = (k) => T[i + (k || 0)] || {k: 'eof', t: '', line: T.length ? T[T.length - 1].line : 1, col: 0};
  const at = (...xs) => xs.includes(peek().t) && peek().k !== 'str';
  const fail = m => { const t = peek(); throw new Error('第 ' + t.line + ' 行第 ' + t.col + ' 列：' + m + (t.t ? '，却看到了“' + t.t + '”' : '，却到了末尾')); };
  const eat = (t, what) => { if (peek().t !== t || peek().k === 'str') fail('这里应该是' + (what || '“' + t + '”')); return T[i++]; };
  const name = what => { if (peek().k !== 'name') fail('这里应该是' + what); return T[i++]; };
  const type = () => { if (at('int', 'bool')) return T[i++].t;
    if (at('[')) { i++; eat('int'); if (at(';')) { i++; if (peek().k !== 'num') fail('这里应该是数组的长度'); const n = T[i++].v; eat(']'); return {arr: n}; } eat(']'); return {ref: 1}; }
    if (at('fn')) { i++; eat('('); while (!at(')')) { type(); if (!at(')')) eat(','); } eat(')'); if (at('->')) { i++; type(); } return {fn: 1}; }
    fail('这里应该是一个类型'); };
  const fndecl = () => { const t = eat('fn'); const nm = name('函数名').t; eat('('); const ps = [];
    while (!at(')')) { ps.push(name('参数名').t); if (at(':')) { i++; type(); } if (!at(')')) eat(',', '逗号或者右括号'); } eat(')'); if (at('->')) { i++; type(); }
    return {k: 'Fn', line: t.line, name: nm, params: ps, body: block()}; };
  const vardecl = () => { const t = eat('var'); const nm = name('变量名').t; let ty = null, init = null; if (at(':')) { i++; ty = type(); } if (at('=')) { i++; init = expr(1); } eat(';', '分号'); return {k: 'Var', line: t.line, name: nm, ty, init}; };
  const block = () => { const t = eat('{', '“{”'); const ss = []; while (!at('}') && peek().k !== 'eof') ss.push(stmt()); eat('}', '“}”'); return {k: 'Block', line: t.line, stmts: ss}; };
  const stmt = () => { const t = peek();
    if (at('var')) return vardecl(); if (at('fn')) return fndecl(); if (at('{')) return block();
    if (at('if')) { i++; const c = expr(1); const th = block(); let el = null; if (at('else')) { i++; el = at('if') ? stmt() : block(); } return {k: 'If', line: t.line, cond: c, then: th, els: el}; }
    if (at('while')) { i++; const c = expr(1); return {k: 'While', line: t.line, cond: c, body: block()}; }
    if (at('return')) { i++; const v = at(';') ? null : expr(1); eat(';', '分号'); return {k: 'Return', line: t.line, value: v}; }
    if (at('break', 'continue')) { i++; eat(';', '分号'); return {k: t.t === 'break' ? 'Break' : 'Continue', line: t.line}; }
    const e = expr(1);
    if (at('=')) { i++; if (e.k !== 'Name' && e.k !== 'Index') fail('等号左边只能是变量或数组的一格'); const v = expr(1); eat(';', '分号'); return {k: 'Assign', line: t.line, target: e, value: v}; }
    eat(';', '分号'); return {k: 'ExprStmt', line: t.line, expr: e}; };
  const expr = minp => { let l = unary(); while ((peek().k === 'op' || peek().k === 'kw') && DAO_PREC[peek().t] !== undefined && DAO_PREC[peek().t] >= minp) { const op = T[i++]; const r = expr(DAO_PREC[op.t] + 1); l = {k: 'Bin', line: op.line, op: op.t, l, r}; } return l; };
  const unary = () => { const t = peek(); if (at('not')) { i++; return {k: 'Un', line: t.line, op: 'not', e: expr(3)}; } if (at('-')) { i++; return {k: 'Un', line: t.line, op: '-', e: unary()}; } return postfix(); };
  const postfix = () => { let e = primary(); while (at('(', '[')) { const t = T[i++]; if (t.t === '(') { const as = []; while (!at(')')) { as.push(expr(1)); if (!at(')')) eat(',', '逗号或者右括号'); } i++; e = {k: 'Call', line: t.line, fn: e, args: as}; } else { const ix = expr(1); eat(']'); e = {k: 'Index', line: t.line, arr: e, idx: ix}; } } return e; };
  const primary = () => { const t = peek();
    if (t.k === 'num') { i++; return {k: 'Num', line: t.line, v: t.v}; } if (t.k === 'str') { i++; return {k: 'Str', line: t.line, v: t.v}; }
    if (at('true', 'false')) { i++; return {k: 'Bool', line: t.line, v: t.t === 'true'}; }
    if (t.k === 'name') { i++; return {k: 'Name', line: t.line, id: t.t, col: t.col}; }
    if (at('(')) { i++; const e = expr(1); eat(')', '右括号'); return e; }
    fail('这里应该是一个值（数、名字、括号……）'); };
  const decls = []; while (peek().k !== 'eof') { if (at('fn')) decls.push(fndecl()); else if (at('var')) decls.push(vardecl()); else fail('最外面只能写 fn 或 var'); }
  return {k: 'Program', decls};
}
const DAO_BUILTINS = ['print', 'putc', 'puts', 'new', 'peek', 'poke'];
/* 树遍历解释器。opt：{dynamic 动态作用域, limit 步数上限, onStmt(结点, 环境, 解释器) 每走一句调一次} */
function daoRun(src, opt){
  opt = opt || {};
  const prog = typeof src === 'string' ? daoParse(src) : src;
  const R = {out: '', steps: 0, calls: 0, depth: 0, maxDepth: 0, prog};
  const limit = opt.limit || 2e6;
  const w = v => { v &= 0xFFFF; return v & 0x8000 ? v - 0x10000 : v; };
  const mkEnv = (parent, tag) => ({vars: new Map(), parent, tag, id: (R.envN = (R.envN || 0) + 1)});
  const find = (env, n, line) => { for (let e = env; e; e = e.parent) if (e.vars.has(n)) return e; throw new Error('第 ' + line + ' 行：“' + n + '”没有声明过'); };
  const glob = mkEnv(null, '全局'); R.glob = glob;
  class Ret { constructor(v) { this.v = v; } }
  const BRK = {}, CNT = {};
  const call = (f, args, callerEnv, line) => {
    if (typeof f === 'string') { if (f === 'print') R.out += args[0] + ' '; else if (f === 'putc') R.out += String.fromCharCode(args[0] & 127); else if (f === 'puts') R.out += args[0] + '\n'; else if (f === 'new') return new Array(args[0]).fill(0); else if (f === 'peek') return 0; return null; }
    if (!f || !f.fn) throw new Error('第 ' + line + ' 行：这不是函数，不能调用');
    if (args.length !== f.fn.params.length) throw new Error('第 ' + line + ' 行：' + f.fn.name + ' 要 ' + f.fn.params.length + ' 个参数，给了 ' + args.length + ' 个');
    R.calls++; R.depth++; R.maxDepth = Math.max(R.maxDepth, R.depth);
    if (R.depth > 300) throw new Error('调用太深了（超过 300 层），是不是递归停不下来？');
    const env = mkEnv(opt.dynamic ? callerEnv : f.env, f.fn.name + ' 的这一次调用');
    f.fn.params.forEach((p, k) => env.vars.set(p, args[k]));
    let r = null;
    try { block(f.fn.body, env, false); } catch (e) { if (e instanceof Ret) r = e.v; else throw e; }
    R.depth--; return r;
  };
  const initVal = (v, env) => v.ty && v.ty.arr ? new Array(v.ty.arr).fill(0) : v.init ? ev(v.init, env) : (v.ty === 'bool' ? false : 0);
  const block = (b, env, nw) => { if (nw !== false) env = mkEnv(env, '块'); for (const s of b.stmts) st(s, env); };
  const st = (s, env) => {
    if (++R.steps > limit) throw new Error('走了 ' + limit + ' 步还没停，可能是死循环');
    if (opt.onStmt) opt.onStmt(s, env, R);
    switch (s.k) {
      case 'Var': env.vars.set(s.name, initVal(s, env)); break;
      case 'Fn': env.vars.set(s.name, {fn: s, env}); break;
      case 'Block': block(s, env); break;
      case 'If': if (ev(s.cond, env)) block(s.then, env); else if (s.els) { if (s.els.k === 'Block') block(s.els, env); else st(s.els, env); } break;
      case 'While': while (ev(s.cond, env)) { try { block(s.body, env); } catch (e) { if (e === BRK) break; if (e === CNT) continue; throw e; } } break;
      case 'Return': throw new Ret(s.value ? ev(s.value, env) : null);
      case 'Break': throw BRK; case 'Continue': throw CNT;
      case 'Assign': { const v = ev(s.value, env); const t = s.target; if (t.k === 'Name') find(env, t.id, s.line).vars.set(t.id, v); else { const a = ev(t.arr, env), ix = ev(t.idx, env); if (!(ix >= 0 && ix < a.length)) throw new Error('第 ' + s.line + ' 行：下标 ' + ix + ' 超出了数组（长 ' + a.length + '）'); a[ix] = v; } break; }
      case 'ExprStmt': ev(s.expr, env); break;
    }
  };
  const ev = (e, env) => { R.steps++;
    switch (e.k) {
      case 'Num': case 'Bool': case 'Str': return e.v;
      case 'Name': { for (let x = env; x; x = x.parent) if (x.vars.has(e.id)) return x.vars.get(e.id); if (DAO_BUILTINS.includes(e.id)) return e.id; throw new Error('第 ' + e.line + ' 行：“' + e.id + '”没有声明过'); }
      case 'Un': { const v = ev(e.e, env); return e.op === '-' ? w(-v) : !v; }
      case 'Bin': {
        if (e.op === 'and') return !!ev(e.l, env) && !!ev(e.r, env);
        if (e.op === 'or') return !!ev(e.l, env) || !!ev(e.r, env);
        const a = ev(e.l, env), b = ev(e.r, env);
        switch (e.op) { case '+': return w(a + b); case '-': return w(a - b); case '*': return w(Math.imul(a, b));
          case '/': case '%': { if (!b) throw new Error('第 ' + e.line + ' 行：除以 0'); const q = Math.trunc(a / b); return w(e.op === '/' ? q : a - q * b); }
          case '<': return a < b; case '<=': return a <= b; case '>': return a > b; case '>=': return a >= b; case '==': return a === b; case '!=': return a !== b; } }
      case 'Index': { const a = ev(e.arr, env), ix = ev(e.idx, env); if (!Array.isArray(a)) throw new Error('第 ' + e.line + ' 行：这不是数组'); if (!(ix >= 0 && ix < a.length)) throw new Error('第 ' + e.line + ' 行：下标 ' + ix + ' 超出了数组（长 ' + a.length + '）'); return a[ix]; }
      case 'Call': { const f = ev(e.fn, env); return call(f, e.args.map(a => ev(a, env)), env, e.line); }
    } };
  prog.decls.forEach(d => { if (d.k === 'Fn') glob.vars.set(d.name, {fn: d, env: glob}); });
  prog.decls.forEach(d => { if (d.k === 'Var') glob.vars.set(d.name, initVal(d, glob)); });
  R.call = (n, args) => call(glob.vars.get(n), args || [], glob, 0);
  if (opt.noMain) return R;
  if (!glob.vars.has('main')) throw new Error('没有 main 函数');
  call(glob.vars.get('main'), [], glob, 0);
  return R;
}
const DAO_PROGS = {
  fib: '// 斐波那契数\nfn fib(n: int) -> int {\n    if n < 2 { return n; }\n    return fib(n - 1) + fib(n - 2);\n}\n\nfn main() {\n    var i = 0;\n    while i < 10 {\n        print(fib(i));\n        i = i + 1;\n    }\n    puts("done");\n}',
  primes: '// 用筛法找出 100 以内的质数\nvar mark: [int; 100];\nfn main() {\n    var n = 2;\n    while n < 100 {\n        if mark[n] == 0 {\n            print(n);\n            var k = n * n;\n            while k < 100 { mark[k] = 1; k = k + n; }\n        }\n        n = n + 1;\n    }\n}',
  counter: '// 闭包：会数数的函数\nfn make_counter() -> fn() -> int {\n    var n = 0;\n    fn inc() -> int {\n        n = n + 1;\n        return n;\n    }\n    return inc;\n}\nfn main() {\n    var c1 = make_counter();\n    var c2 = make_counter();\n    print(c1()); print(c1()); print(c1());\n    print(c2());\n}',
  wrap: '// 16 位的整数会绕圈\nfn main() {\n    var x = 32767;\n    print(x + 1);\n    print(-7 / 2);\n    print(-7 % 2);\n    print(300 * 300);\n}',
  stars: '// 画一个三角形\nfn main() {\n    var i = 1;\n    while i <= 5 {\n        var j = 0;\n        while j < i { putc(\'*\'); j = j + 1; }\n        puts("");\n        i = i + 1;\n    }\n}'
};
/* 源代码着色：返回 HTML（行号可选） */
function daoHighlight(src, hiLine){
  const r = daoLex(src, true); let h = '';
  r.toks.forEach(t => { const s = esc(t.t); h += t.k === 'ws' ? s : '<span class="' + (t.k === 'op' ? '' : t.k) + '">' + s + '</span>'; });
  if (r.err) h += esc(src.slice(r.toks.length ? r.toks[r.toks.length - 1].j : 0));
  if (hiLine) { const lines = h.split('\n'); if (lines[hiLine - 1] !== undefined) lines[hiLine - 1] = '<span class="cur">' + lines[hiLine - 1] + '</span>'; h = lines.join('\n'); }
  return h;
}
dev('#coverFig2', fig => {
  const ta = $('textarea', fig), out = $('[data-k="out"]', fig), kvb = $('.kv', fig), say = $('.say', fig), sel = $('select', fig);
  const go = () => { let R; try { R = daoRun(ta.value, {dynamic: $('[data-k="dyn"]', fig).checked}); } catch (e) { out.textContent = ''; kvb.innerHTML = ''; say.innerHTML = '<span class="err">' + esc(e.message) + '</span>'; return; }
    out.textContent = R.out || '（什么也没打）'; kv(kvb, [['走过的结点', R.steps], ['调用函数', R.calls + ' 次'], ['最深', R.maxDepth + ' 层']]); say.textContent = '跑完了。'; };
  sel.addEventListener('change', () => { ta.value = DAO_PROGS[sel.value]; go(); });
  $('[data-x="run"]', fig).addEventListener('click', go);
  $('[data-k="dyn"]', fig).addEventListener('change', go);
  ta.value = DAO_PROGS.fib; go();
});
