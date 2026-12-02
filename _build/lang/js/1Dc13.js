/* ---------- 第十三章：编译成字节码再跑；字节码的账本 ----------
   一个和主线第 13 步同样风格的栈式字节码（变量按名字存取，方便看）。 */
function bcCompile(prog){
  const funs = {}, globals = new Set();
  prog.decls.forEach(d => { if (d.k === 'Fn') funs[d.name] = {name: d.name, params: d.params, code: []}; else globals.add(d.name); });
  const init = {name: '<全局>', params: [], code: []};
  let cur, loops;
  const emit = (op, arg) => { cur.code.push([op, arg]); return cur.code.length - 1; };
  const here = () => cur.code.length, patch = (at, t) => { cur.code[at][1] = t; };
  const OPS = {'+': 'ADD', '-': 'SUB', '*': 'MUL', '/': 'DIV', '%': 'MOD', '<': 'LT', '<=': 'LE', '>': 'GT', '>=': 'GE', '==': 'EQ', '!=': 'NE'};
  const E = e => { switch (e.k) {
    case 'Num': case 'Bool': case 'Str': emit('CONST', e.v); break;
    case 'Name': if (funs[e.id]) emit('CONST', '函数 ' + e.id); else emit(globals.has(e.id) && !cur.locals.has(e.id) ? 'GLOAD' : 'LOAD', e.id); break;
    case 'Un': E(e.e); emit(e.op === '-' ? 'NEG' : 'NOT'); break;
    case 'Bin': if (e.op === 'and' || e.op === 'or') { E(e.l); emit('DUP'); const j = emit(e.op === 'and' ? 'JF' : 'JT'); emit('POP'); E(e.r); patch(j, here()); } else { E(e.l); E(e.r); emit(OPS[e.op]); } break;
    case 'Index': E(e.arr); E(e.idx); emit('INDEX'); break;
    case 'Call': e.args.forEach(E); if (e.fn.k === 'Name' && funs[e.fn.id]) emit('CALL', [e.fn.id, e.args.length]); else if (e.fn.k === 'Name' && DAO_BUILTINS.includes(e.fn.id)) emit('BUILTIN', [e.fn.id, e.args.length]); else throw new Error('这个装置只会调用写在最外面的函数'); break;
  } };
  const store = n => emit(globals.has(n) && !cur.locals.has(n) ? 'GSTORE' : 'STORE', n);
  const S = s => { switch (s.k) {
    case 'Var': if (cur !== init) cur.locals.add(s.name); if (s.ty && s.ty.arr) { emit('CONST', s.ty.arr); emit('NEWARR'); } else if (s.init) E(s.init); else emit('CONST', 0); store(s.name); break;
    case 'Fn': throw new Error('这个装置不编译函数里的函数');
    case 'Block': s.stmts.forEach(S); break;
    case 'If': { E(s.cond); const j1 = emit('JF'); s.then.stmts.forEach(S); if (s.els) { const j2 = emit('JMP'); patch(j1, here()); S(s.els); patch(j2, here()); } else patch(j1, here()); break; }
    case 'While': { const top = here(); E(s.cond); const j = emit('JF'); loops.push([top, []]); s.body.stmts.forEach(S); emit('JMP', top); patch(j, here()); loops.pop()[1].forEach(b => patch(b, here())); break; }
    case 'Break': loops[loops.length - 1][1].push(emit('JMP')); break;
    case 'Continue': emit('JMP', loops[loops.length - 1][0]); break;
    case 'Return': if (s.value) { E(s.value); emit('RET'); } else emit('RET0'); break;
    case 'Assign': if (s.target.k === 'Name') { E(s.value); store(s.target.id); } else { E(s.target.arr); E(s.target.idx); E(s.value); emit('SETINDEX'); } break;
    case 'ExprStmt': E(s.expr); emit('POP'); break;
  } };
  cur = init; init.locals = new Set(); loops = [];
  prog.decls.forEach(d => { if (d.k === 'Var') S(d); });
  emit('RET0');
  prog.decls.forEach(d => { if (d.k === 'Fn') { cur = funs[d.name]; cur.locals = new Set(d.params); loops = []; d.body.stmts.forEach(S); emit('RET0'); } });
  return {init, funs};
}
const bcArg = (op, a) => a === undefined ? '' : Array.isArray(a) ? a[0] + ', ' + a[1] : typeof a === 'string' && op === 'CONST' ? JSON.stringify(a) : String(a);
/* 一步一步的虚拟机：frames = [{f, pc, loc: Map, stack}] */
function bcVM(P){
  const w = v => { v &= 0xFFFF; return v & 0x8000 ? v - 0x10000 : v; };
  const M = {glob: new Map(), out: '', count: 0, ops: {}, frames: [], done: false};
  const push = (f, args) => { const loc = new Map(); f.params.forEach((p, k) => loc.set(p, args[k])); M.frames.push({f, pc: 0, loc, stack: []}); };
  M.step = () => {
    const F = M.frames[M.frames.length - 1]; if (!F) { M.done = true; return; }
    const [op, arg] = F.f.code[F.pc++]; const st = F.stack; M.count++; M.ops[op] = (M.ops[op] || 0) + 1;
    const pop = () => st.pop();
    switch (op) {
      case 'CONST': st.push(arg); break; case 'LOAD': st.push(F.loc.get(arg)); break; case 'STORE': F.loc.set(arg, pop()); break;
      case 'GLOAD': st.push(M.glob.get(arg)); break; case 'GSTORE': M.glob.set(arg, pop()); break;
      case 'ADD': { const b = pop(); st.push(w(pop() + b)); break; } case 'SUB': { const b = pop(); st.push(w(pop() - b)); break; }
      case 'MUL': { const b = pop(); st.push(w(Math.imul(pop(), b))); break; }
      case 'DIV': case 'MOD': { const b = pop(), a = pop(); if (!b) throw new Error('除以 0'); const q = Math.trunc(a / b); st.push(w(op === 'DIV' ? q : a - q * b)); break; }
      case 'LT': { const b = pop(); st.push(pop() < b); break; } case 'LE': { const b = pop(); st.push(pop() <= b); break; }
      case 'GT': { const b = pop(); st.push(pop() > b); break; } case 'GE': { const b = pop(); st.push(pop() >= b); break; }
      case 'EQ': { const b = pop(); st.push(pop() === b); break; } case 'NE': { const b = pop(); st.push(pop() !== b); break; }
      case 'NEG': st.push(w(-pop())); break; case 'NOT': st.push(!pop()); break;
      case 'JMP': F.pc = arg; break; case 'JF': if (!pop()) F.pc = arg; break; case 'JT': if (pop()) F.pc = arg; break;
      case 'DUP': st.push(st[st.length - 1]); break; case 'POP': pop(); break;
      case 'NEWARR': st.push(new Array(pop()).fill(0)); break;
      case 'INDEX': { const i = pop(); st.push(pop()[i]); break; } case 'SETINDEX': { const v = pop(), i = pop(); pop()[i] = v; break; }
      case 'BUILTIN': { const args = st.splice(st.length - arg[1]); if (arg[0] === 'print') M.out += args[0] + ' '; else if (arg[0] === 'puts') M.out += args[0] + '\n'; else if (arg[0] === 'putc') M.out += String.fromCharCode(args[0] & 127); st.push(null); break; }
      case 'CALL': { const args = st.splice(st.length - arg[1]); if (M.frames.length > 300) throw new Error('调用太深了'); push(P.funs[arg[0]], args); break; }
      case 'RET': case 'RET0': { const v = op === 'RET' ? pop() : null; M.frames.pop(); const G = M.frames[M.frames.length - 1]; if (G) G.stack.push(v); else M.done = true; break; }
    }
  };
  M.start = (name) => { push(P.funs[name] || P.init, []); };
  // 先跑全局的初值
  push(P.init, []); while (M.frames.length) M.step(); M.done = false;
  M.count = 0; M.ops = {};
  return M;
}
dev('#bcFig', fig => {
  const PS = ['var x = 0;\nfn main() {\n    x = (2 + 3) * 4;\n    print(x);\n}',
    'fn main() {\n    var i = 0;\n    var s = 0;\n    while i < 4 {\n        s = s + i;\n        i = i + 1;\n    }\n    print(s);\n}',
    'fn main() {\n    var x = 5;\n    var y = 0;\n    if x > 3 and x < 10 { y = 1; } else { y = 2; }\n    print(y);\n}',
    'fn sq(n: int) -> int { return n * n; }\nfn main() {\n    print(sq(3) + sq(4));\n}'];
  const sel = $('select', fig), ta = $('textarea', fig), code = $('[data-k="code"]', fig), stack = $('[data-k="stack"]', fig), vars = $('[data-k="vars"]', fig), out = $('[data-k="out"]', fig), say = $('.say', fig);
  let P, M;
  const reset = () => { try { P = bcCompile(daoParse(ta.value)); if (!P.funs.main) throw new Error('没有 main 函数'); M = bcVM(P); M.start('main'); } catch (e) { code.innerHTML = ''; stack.innerHTML = ''; vars.innerHTML = ''; out.innerHTML = ''; say.innerHTML = '<span class="err">' + esc(e.message) + '</span>'; P = null; return; } draw(); };
  const draw = () => {
    const F = M.frames[M.frames.length - 1];
    const fns = [P.funs.main].concat(Object.values(P.funs).filter(f => f.name !== 'main'));
    code.innerHTML = fns.map(f => '<div class="lb">' + f.name + ':</div>' + f.code.map((c, i) => '<div' + (F && F.f === f && F.pc === i ? ' class="hi"' : '') + '><span class="a">' + String(i).padStart(3) + '  </span>' + c[0].padEnd(9) + ' ' + esc(bcArg(c[0], c[1])) + '</div>').join('')).join('');
    stack.innerHTML = F ? F.stack.map((v, i) => '<span' + (i === F.stack.length - 1 ? ' class="top"' : '') + '>' + esc(fmtVal(v)) + '</span>').join('') || '<span style="opacity:.5">（空）</span>' : '';
    const vv = []; M.glob.forEach((v, n) => vv.push('<span>全局 ' + esc(n) + ' = <b>' + esc(fmtVal(v)) + '</b></span>')); if (F) F.loc.forEach((v, n) => vv.push('<span>' + esc(F.f.name) + ' 的 ' + esc(n) + ' = <b>' + esc(fmtVal(v)) + '</b></span>'));
    vars.innerHTML = vv.join('') || '<span style="opacity:.5">（还没有）</span>';
    out.innerHTML = '<span>打印：<b>' + esc(M.out.trim() || '—') + '</b></span><span>执行了 ' + M.count + ' 条</span><span>调用深度 ' + M.frames.length + '</span>';
    say.textContent = M.done ? '跑完了。' : F ? '下一条：' + F.f.code[F.pc][0] + ' ' + bcArg(F.f.code[F.pc][0], F.f.code[F.pc][1]) : '';
  };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b || !P) return; const x = b.dataset.x;
    try { if (x === 'reset') return reset(); if (x === 'step' && !M.done) M.step(); if (x === 'run') { let n = 0; while (!M.done && n++ < 100000) M.step(); } } catch (err) { say.innerHTML = '<span class="err">' + esc(err.message) + '</span>'; return; }
    draw(); });
  sel.addEventListener('change', () => { ta.value = PS[+sel.value]; reset(); });
  ta.addEventListener('input', reset);
  ta.value = PS[0]; reset();
});
dev('#countFig', fig => {
  const box = $('[data-k="bars"]', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const SRC = n => 'fn fib(n: int) -> int {\n    if n < 2 { return n; }\n    return fib(n - 1) + fib(n - 2);\n}\nfn main() { print(fib(' + n + ')); }';
  slider('cntN', v => v, n => {
    const P = bcCompile(daoParse(SRC(n))); const M = bcVM(P); M.start('main'); while (!M.done) M.step();
    const R = daoRun(SRC(n));
    const ops = Object.entries(M.ops).sort((a, b) => b[1] - a[1]); const mx = ops[0][1];
    box.innerHTML = ops.map(([o, c]) => '<div><span style="font-family:var(--f-mono)">' + o + '</span><i style="width:' + (c / mx * 100) + '%"></i><b>' + c + '</b></div>').join('');
    kv(kvb, [['fib(' + n + ')', M.out.trim()], ['字节码一共', M.count + ' 条'], ['树遍历走的结点', R.steps + ' 个'], ['调用 fib', (R.calls - 1) + ' 次']]);
    say.textContent = '每调用一次 fib，大约要执行 ' + Math.round(M.count / Math.max(1, R.calls - 1)) + ' 条字节码。LOAD（读 n）最多：n 在函数里被用了好几次。n 每加 1，调用次数大约乘 1.6，这是斐波那契数自己的增长速度。';
  });
});
