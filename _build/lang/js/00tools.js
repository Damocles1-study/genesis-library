/* ---------- 《翻译》全书共用的小工具：岛语的记号、文法工具、语法树的画法 ----------
   和主线 dao.py 用同一套规则（记号、FIRST/FOLLOW、LR 表），数字对得上。 */
const DAO_KW = new Set(['fn', 'var', 'if', 'else', 'while', 'return', 'break', 'continue', 'true', 'false', 'and', 'or', 'not', 'int', 'bool']);
const DAO_TWO = ['==', '!=', '<=', '>=', '->'];
const DAO_ONE = '+-*/%<>=(){}[],;:';
/* 切记号：返回 {toks:[{k, t, v, line, col, i, j}], err} ；k 是 kw/name/num/str/op/cmt/ws（cmt、ws 只在 keep 时返回） */
function daoLex(src, keep){
  const toks = []; let i = 0, line = 1, col = 1; const n = src.length;
  const push = (k, j, v) => { toks.push({k, t: src.slice(i, j), v, line, col, i, j}); for (let q = i; q < j; q++) { if (src[q] === '\n') { line++; col = 1; } else col++; } i = j; };
  while (i < n) {
    const c = src[i];
    if (/\s/.test(c)) { let j = i; while (j < n && /\s/.test(src[j])) j++; if (keep) push('ws', j); else push('_', j), toks.pop(); continue; }
    if (src.startsWith('//', i)) { let j = i; while (j < n && src[j] !== '\n') j++; if (keep) push('cmt', j); else push('_', j), toks.pop(); continue; }
    if (/[0-9]/.test(c)) {
      let j = i;
      if (/^0[xX]/.test(src.slice(i, i + 2))) { j += 2; while (j < n && /[0-9a-fA-F]/.test(src[j])) j++; if (j === i + 2) return {toks, err: '第 ' + line + ' 行第 ' + col + ' 列：0x 后面要有十六进制数字'}; }
      else while (j < n && /[0-9]/.test(src[j])) j++;
      if (j < n && /[A-Za-z_]/.test(src[j])) return {toks, err: '第 ' + line + ' 行第 ' + (col + j - i) + ' 列：数后面紧跟着字母“' + src[j] + '”'};
      push('num', j, parseInt(src.slice(i, j))); continue;
    }
    if (/[A-Za-z_]/.test(c)) { let j = i; while (j < n && /[A-Za-z0-9_]/.test(src[j])) j++; const w = src.slice(i, j); push(DAO_KW.has(w) ? 'kw' : 'name', j); continue; }
    if (c === "'") {
      const m = src.slice(i).match(/^'(\\[nt0\\'"]|[^'\\\n])'/);
      if (!m) return {toks, err: '第 ' + line + ' 行第 ' + col + ' 列：字符常量写错了'};
      const b = m[1]; push('num', i + m[0].length, b[0] === '\\' ? ({n: 10, t: 9, '0': 0}[b[1]] ?? b.charCodeAt(1)) : b.charCodeAt(0)); continue;
    }
    if (c === '"') { let j = i + 1; while (j < n && src[j] !== '"' && src[j] !== '\n') j++; if (j >= n || src[j] !== '"') return {toks, err: '第 ' + line + ' 行第 ' + col + ' 列：字符串没有结束'}; push('str', j + 1, src.slice(i + 1, j)); continue; }
    if (DAO_TWO.includes(src.slice(i, i + 2))) { push('op', i + 2); continue; }
    if (DAO_ONE.includes(c)) { push('op', i + 1); continue; }
    return {toks, err: '第 ' + line + ' 行第 ' + col + ' 列：不认识的字符“' + c + '”'};
  }
  return {toks, err: null};
}
const TOKNAME = {kw: '关键字', name: '名字', num: '数', str: '字符串', op: '符号', cmt: '注释', ws: '空白'};

/* ---------- 文法：每行“A -> x y | z”，ε 可以不写；第一行的左边是开始符号 ---------- */
function parseGrammar(text){
  const rules = new Map(); let start = null;
  text.split('\n').forEach(line => {
    if (!line.includes('->')) return;
    const [l, r] = line.split('->'); const A = l.trim(); if (!A) return;
    if (!start) start = A;
    if (!rules.has(A)) rules.set(A, []);
    r.split('|').forEach(a => rules.get(A).push(a.trim().split(/\s+/).filter(x => x && x !== 'ε')));
  });
  return {start, rules};
}
const gN = G => new Set(G.rules.keys());
const gT = G => { const N = gN(G), s = new Set(); G.rules.forEach(alts => alts.forEach(r => r.forEach(x => { if (!N.has(x)) s.add(x); }))); return [...s].sort(); };
const showProd = r => r.length ? r.join(' ') : 'ε';
function firstFollow(G){
  const N = gN(G), nul = new Set(), first = {}, follow = {};
  N.forEach(A => { first[A] = new Set(); follow[A] = new Set(); });
  follow[G.start].add('$');
  const firstSeq = seq => { const out = new Set(); for (const s of seq) { if (!N.has(s)) { out.add(s); return [out, false]; } first[s].forEach(x => out.add(x)); if (!nul.has(s)) return [out, false]; } return [out, true]; };
  let ch = true;
  const addAll = (dst, src) => { let c = false; src.forEach(x => { if (!dst.has(x)) { dst.add(x); c = true; } }); return c; };
  while (ch) {
    ch = false;
    G.rules.forEach((alts, A) => alts.forEach(r => {
      const [f, nl] = firstSeq(r);
      if (addAll(first[A], f)) ch = true;
      if (nl && !nul.has(A)) { nul.add(A); ch = true; }
      r.forEach((B, k) => { if (!N.has(B)) return; const [f2, n2] = firstSeq(r.slice(k + 1)); if (addAll(follow[B], f2)) ch = true; if (n2 && addAll(follow[B], follow[A])) ch = true; });
    }));
  }
  return {nul, first, follow, firstSeq};
}
function ll1Table(G){
  const {follow, firstSeq} = firstFollow(G); const cells = {}, conflicts = [];
  G.rules.forEach((alts, A) => { cells[A] = cells[A] || {}; alts.forEach(r => { const [f, nl] = firstSeq(r); const look = new Set(f); if (nl) follow[A].forEach(x => look.add(x));
    [...look].sort().forEach(a => { const c = cells[A][a] = cells[A][a] || []; if (c.length && !c.includes(r)) conflicts.push([A, a]); if (!c.includes(r)) c.push(r); }); }); });
  const M = {}; Object.keys(cells).forEach(A => { M[A] = {}; Object.keys(cells[A]).forEach(a => { const c = cells[A][a]; if (c.length === 1) M[A][a] = c[0]; else { c.multi = true; M[A][a] = c; } }); });
  return {M, conflicts};
}
/* ---------- LR：LR(0)/SLR 和 LR(1)/LALR，状态编号的顺序和 dao.py 一样 ---------- */
function lrTables(G0, kind){   // kind: 'slr' | 'lr1' | 'lalr'
  const S2 = G0.start + "'"; const rules = new Map([[S2, [[G0.start]]]]); G0.rules.forEach((v, k) => rules.set(k, v));
  const G = {start: S2, rules}; const N = gN(G); const syms = [...new Set([...N, ...gT(G)])].sort();
  const ff = firstFollow(G); const one = kind !== 'slr';
  const key = it => it[0] + '\u0001' + it[1].join(' ') + '\u0001' + it[2] + (one ? '\u0001' + it[3] : '');
  const clos = items => { const out = new Map(); const todo = []; items.forEach(it => { const k = key(it); if (!out.has(k)) { out.set(k, it); todo.push(it); } });
    while (todo.length) { const [A, r, d, a] = todo.pop(); if (d < r.length && N.has(r[d])) { let look = [null];
      if (one) { const [f, nl] = ff.firstSeq(r.slice(d + 1)); look = [...f]; if (nl) look.push(a); }
      G.rules.get(r[d]).forEach(r2 => look.forEach(b => { const it = [r[d], r2, 0, b]; const k = key(it); if (!out.has(k)) { out.set(k, it); todo.push(it); } })); } }
    return out; };
  const sig = I => [...I.keys()].sort().join('\u0002');
  const s0 = clos([[S2, [G0.start], 0, '$']]); const states = [s0], sigs = [sig(s0)], edges = []; const todo = [s0];
  while (todo.length) { const I = todo.shift(); const i = states.indexOf(I);
    syms.forEach(X => { const mv = []; I.forEach(([A, r, d, a]) => { if (d < r.length && r[d] === X) mv.push([A, r, d + 1, a]); }); if (!mv.length) return;
      const J = clos(mv); const sj = sig(J); let j = sigs.indexOf(sj); if (j < 0) { states.push(J); sigs.push(sj); todo.push(J); j = states.length - 1; } edges.push([i, X, j]); }); }
  let S = states, E = edges;
  if (kind === 'lalr') {
    const core = I => [...new Set([...I.values()].map(([A, r, d]) => A + '\u0001' + r.join(' ') + '\u0001' + d))].sort().join('\u0002');
    const cores = []; const rep = states.map(I => { const c = core(I); let k = cores.indexOf(c); if (k < 0) { cores.push(c); k = cores.length - 1; } return k; });
    const merged = cores.map(() => new Map()); states.forEach((I, k) => I.forEach((v, kk) => merged[rep[k]].set(kk, v)));
    S = merged; const seen = new Set(); E = []; edges.forEach(([i, X, j]) => { const k = rep[i] + ',' + X; if (!seen.has(k)) { seen.add(k); E.push([rep[i], X, rep[j]]); } });
  }
  const action = S.map(() => ({})), go = S.map(() => ({})), conflicts = [];
  const put = (i, a, x) => { const o = action[i][a]; if (o && JSON.stringify(o) !== JSON.stringify(x)) conflicts.push([i, a, o, x]); else action[i][a] = x; };
  E.forEach(([i, X, j]) => { if (N.has(X)) go[i][X] = j; else put(i, X, ['s', j]); });
  S.forEach((I, i) => [...I.values()].sort((p, q) => key(p) < key(q) ? -1 : 1).forEach(([A, r, d, a]) => { if (d !== r.length) return;
    const looks = one ? [a] : [...ff.follow[A]].sort();
    looks.forEach(b => put(i, b, A === S2 ? ['acc'] : ['r', A, r])); }));
  return {n: S.length, action, go, conflicts, states: S, G};
}
const itemStr = ([A, r, d, a]) => A + ' → ' + r.slice(0, d).join(' ') + ' · ' + r.slice(d).join(' ') + (a && a !== null ? '  , ' + a : '');

/* ---------- 画一棵树：tree = {t: 标签, k: [孩子], c: 类名} ---------- */
function drawTree(svg, tree, opt){
  opt = opt || {}; const dx = opt.dx || 46, dy = opt.dy || 50, r = opt.r || 15;
  let leaf = 0; const nodes = [], edges = []; let maxd = 0;
  const lay = (t, d) => { const me = {t, d}; maxd = Math.max(maxd, d); const kids = (t.k || []).map(k => lay(k, d + 1));
    me.x = kids.length ? (kids[0].x + kids[kids.length - 1].x) / 2 : leaf++; kids.forEach(k => edges.push([me, k])); nodes.push(me); return me; };
  lay(tree, 0);
  const W = Math.max(leaf * dx + 20, opt.minW || 200), H = (maxd + 1) * dy + 10;
  const X = n => 10 + dx / 2 + n.x * dx, Y = n => 22 + n.d * dy;
  svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H); svg.style.maxWidth = W + 'px';
  let h = edges.map(([a, b]) => '<line x1="' + X(a) + '" y1="' + Y(a) + '" x2="' + X(b) + '" y2="' + Y(b) + '" stroke="var(--ink-3)" stroke-width="1.3"/>').join('');
  nodes.forEach(n => { const leafy = !(n.t.k && n.t.k.length); const w = Math.max(2 * r, String(n.t.t).length * 8 + 12);
    h += '<rect x="' + (X(n) - w / 2) + '" y="' + (Y(n) - r) + '" width="' + w + '" height="' + 2 * r + '" rx="' + (leafy ? 4 : r) + '" fill="' + (n.t.c === 'hi' ? 'var(--hl)' : leafy ? 'var(--paper-2)' : 'var(--card)') + '" stroke="' + (leafy ? 'var(--ter)' : 'var(--main)') + '" stroke-width="1.4"/>' +
      txt(X(n), Y(n) + 5, esc(n.t.t), {s: 13, mono: true, halo: false, c: leafy ? 'var(--ter)' : 'var(--ink)'}); });
  svg.innerHTML = h;
}

/* ---------- 表达式：切记号 + 优先级爬山（和 dao.py 的 Parser.expr 同一套优先级） ---------- */
const DAO_BIN = {or: 1, and: 2, '==': 4, '!=': 4, '<': 4, '<=': 4, '>': 4, '>=': 4, '+': 5, '-': 5, '*': 6, '/': 6, '%': 6};
function exprParse(src, prec, rightAssoc){
  prec = prec || DAO_BIN; rightAssoc = rightAssoc || {};
  const lx = daoLex(src); if (lx.err) throw new Error(lx.err);
  const T = lx.toks; let i = 0;
  const peek = () => T[i] || {k: 'eof', t: ''};
  const isBin = t => (t.k === 'op' || t.k === 'kw') && prec[t.t] !== undefined;
  const expr = minp => { let l = unary(); while (isBin(peek()) && prec[peek().t] >= minp) { const op = T[i++].t, p = prec[op]; const r = expr(rightAssoc[op] ? p : p + 1); l = {op, l, r}; } return l; };
  const unary = () => { const t = peek(); if (t.t === '-') { i++; return {op: 'neg', e: unary()}; } if (t.t === 'not') { i++; return {op: 'not', e: expr(3)}; } return primary(); };
  const primary = () => { const t = peek();
    if (t.k === 'num') { i++; return {num: t.v}; }
    if (t.k === 'name') { i++; return {name: t.t}; }
    if (t.t === 'true' || t.t === 'false') { i++; return {num: t.t === 'true' ? 1 : 0, bool: true, name: t.t}; }
    if (t.t === '(') { i++; const e = expr(1); if (peek().t !== ')') throw new Error('少了右括号'); i++; return e; }
    throw new Error(t.t ? '这里应该是一个数、名字或左括号，却看到了“' + t.t + '”' : '算式没写完'); };
  const e = expr(1); if (i < T.length) throw new Error('多出来的“' + T[i].t + '”');
  return e;
}
const astTree = e => e.num !== undefined ? {t: e.bool ? e.name : String(e.num)} : e.name !== undefined ? {t: e.name} : e.e ? {t: e.op === 'neg' ? '负' : 'not', k: [astTree(e.e)]} : {t: e.op, k: [astTree(e.l), astTree(e.r)]};
const w16 = v => { v &= 0xFFFF; return v & 0x8000 ? v - 0x10000 : v; };
function exprEval(e, env){
  if (e.num !== undefined) return e.num;
  if (e.name !== undefined) { if (env && e.name in env) return env[e.name]; throw new Error('不知道 ' + e.name + ' 是多少'); }
  if (e.op === 'neg') return w16(-exprEval(e.e, env));
  if (e.op === 'not') return exprEval(e.e, env) ? 0 : 1;
  const a = exprEval(e.l, env);
  if (e.op === 'and') return a ? (exprEval(e.r, env) ? 1 : 0) : 0;
  if (e.op === 'or') return a ? 1 : (exprEval(e.r, env) ? 1 : 0);
  const b = exprEval(e.r, env);
  switch (e.op) { case '+': return w16(a + b); case '-': return w16(a - b); case '*': return w16(a * b);
    case '/': if (!b) throw new Error('除以 0'); return w16(Math.trunc(a / b)); case '%': if (!b) throw new Error('除以 0'); return w16(a - Math.trunc(a / b) * b);
    case '==': return +(a === b); case '!=': return +(a !== b); case '<': return +(a < b); case '<=': return +(a <= b); case '>': return +(a > b); case '>=': return +(a >= b); }
}
const exprStr = (e, ctx, prec) => { prec = prec || DAO_BIN; ctx = ctx || 0;
  if (e.num !== undefined) return e.bool ? e.name : String(e.num); if (e.name !== undefined) return e.name;
  if (e.e) { const p = e.op === 'not' ? 3 : 7; const s = (e.op === 'not' ? 'not ' : '-') + exprStr(e.e, p, prec); return p < ctx ? '(' + s + ')' : s; }
  const p = prec[e.op]; const s = exprStr(e.l, p, prec) + ' ' + e.op + ' ' + exprStr(e.r, p + 1, prec); return p < ctx ? '(' + s + ')' : s; };

/* ---------- 小芯：汇编器和指令集模拟器（和 dao.py 第 0 步同一套编码） ---------- */
const XX_ALU = ['ADD', 'SUB', 'AND', 'OR', 'XOR', 'SHL', 'SHR', 'SAR'], XX_MD = ['MUL', 'MULH', 'DIV', 'REM'], XX_B = ['B', 'BEQ', 'BNE', 'BLT', 'BGE', 'BLO', 'BHS', 'BMI'];
function xxAssemble(text){
  const src = text.split('\n'); const labels = {}; let pc = 0; const items = [];
  const size = l => { const op = l.split(/\s+/)[0].toUpperCase(); return op === '.WORD' ? l.slice(5).split(',').length : op === '.SPACE' ? parseInt(l.split(/\s+/)[1]) : ['SET', 'PUSH', 'POP'].includes(op) ? 2 : 1; };
  src.forEach((raw, ln) => { let l = raw.split(';')[0].trim(); const m = l.match(/^([A-Za-z_.$][\w.$]*):(.*)$/); if (m) { labels[m[1]] = pc; l = m[2].trim(); } if (l) { items.push({pc, l, ln, raw}); pc += size(l); } });
  const R = t => { t = t.trim().toLowerCase(); if (t === 'sp') return 6; if (t === 'lr') return 7; if (t === 'fp') return 5; const m = t.match(/^r([0-7])$/); if (!m) throw new Error('“' + t + '”不是寄存器'); return +m[1]; };
  const V = t => { t = t.trim(); const m = t.match(/^(.+?)([+-])(\w+)$/); if (m && !/^'/.test(t)) return m[2] === '+' ? V(m[1]) + V(m[3]) : V(m[1]) - V(m[3]); if (/^'.'$/.test(t)) return t.charCodeAt(1); if (t in labels) return labels[t]; const v = Number(t); if (isNaN(v)) throw new Error('不认识“' + t + '”'); return v; };
  const mem = new Uint16Array(65536); const where = {};
  const enc = (l, pc) => { const sp = l.indexOf(' '); const op = (sp < 0 ? l : l.slice(0, sp)).toUpperCase(); const a = sp < 0 ? [] : l.slice(sp + 1).split(',').map(x => x.trim());
    const ma = s => { const k = s.indexOf('('); return [V(s.slice(0, k) || '0'), R(s.slice(k + 1, s.indexOf(')')))]; };
    if (XX_ALU.includes(op)) return [R(a[0]) << 9 | R(a[1]) << 6 | R(a[2]) << 3 | XX_ALU.indexOf(op)];
    if (XX_MD.includes(op)) return [1 << 12 | R(a[0]) << 9 | R(a[1]) << 6 | R(a[2]) << 3 | XX_MD.indexOf(op)];
    if (op === 'ADDI') return [2 << 12 | R(a[0]) << 9 | R(a[1]) << 6 | (V(a[2]) & 63)];
    if (op === 'LW' || op === 'SW') { const [im, rs] = ma(a[1]); return [(op === 'LW' ? 3 : 4) << 12 | R(a[0]) << 9 | rs << 6 | (im & 63)]; }
    if (op === 'LLI' || op === 'LHI') return [(op === 'LLI' ? 5 : 6) << 12 | R(a[0]) << 9 | (V(a[1]) & 255)];
    if (XX_B.includes(op)) return [7 << 12 | XX_B.indexOf(op) << 9 | ((V(a[0]) - pc - 1) & 511)];
    if (op === 'JAL' || op === 'CALL') return [8 << 12 | ((V(a[0]) - pc - 1) & 4095)];
    if (op === 'JR') return [9 << 12 | R(a[0]) << 6]; if (op === 'RET') return [9 << 12 | 7 << 6];
    if (op === 'HALT') return [10 << 12]; if (op === 'NOP') return [0];
    if (op === 'MOV') return enc('ADD ' + a[0] + ', ' + a[1] + ', r0', pc); if (op === 'CMP') return enc('SUB r0, ' + a[0] + ', ' + a[1], pc);
    if (op === 'SET') { const v = V(a[1]) & 0xFFFF; return enc('LLI ' + a[0] + ', ' + (v & 255), pc).concat(enc('LHI ' + a[0] + ', ' + (v >> 8), pc)); }
    if (op === 'PUSH') return enc('ADDI r6, r6, -1', pc).concat(enc('SW ' + a[0] + ', 0(r6)', pc));
    if (op === 'POP') return enc('LW ' + a[0] + ', 0(r6)', pc).concat(enc('ADDI r6, r6, 1', pc));
    if (op === '.WORD') return a.map(x => V(x) & 0xFFFF); if (op === '.SPACE') return new Array(V(a[0])).fill(0);
    throw new Error('不认识的指令“' + op + '”'); };
  items.forEach(it => { try { it.words = enc(it.l, it.pc); } catch (e) { throw new Error('第 ' + (it.ln + 1) + ' 行：' + e.message); } it.words.forEach((w, k) => { mem[it.pc + k] = w; where[it.pc + k] = it; }); });
  return {mem, labels, items, where, size: pc};
}
const xxS = v => (v & 0x8000) ? v - 0x10000 : v;
function xxDis(w){ const op = w >> 12, rd = (w >> 9) & 7, rs = (w >> 6) & 7, rt = (w >> 3) & 7, fn = w & 7; const s6 = (w & 63) >= 32 ? (w & 63) - 64 : (w & 63);
  if (!w) return 'NOP'; if (op === 0) return XX_ALU[fn] + ' r' + rd + ', r' + rs + ', r' + rt; if (op === 1) return XX_MD[fn & 3] + ' r' + rd + ', r' + rs + ', r' + rt;
  if (op === 2) return 'ADDI r' + rd + ', r' + rs + ', ' + s6; if (op === 3 || op === 4) return (op === 3 ? 'LW' : 'SW') + ' r' + rd + ', ' + s6 + '(r' + rs + ')';
  if (op === 5 || op === 6) return (op === 5 ? 'LLI' : 'LHI') + ' r' + rd + ', ' + (w & 255); if (op === 7) return XX_B[rd] + ' ' + (((w & 511) >= 256) ? (w & 511) - 512 : (w & 511));
  if (op === 8) return 'JAL'; if (op === 9) return 'JR r' + rs; if (op === 10) return 'HALT'; return '?'; }
function xxMachine(prog, start){ return {mem: prog.mem.slice(), r: [0, 0, 0, 0, 0, 0, 0xF000, 0], pc: start || 0, f: [0, 0, 0, 0], out: '', steps: 0, halted: false, prog}; }
function xxStep(m){
  const w = m.mem[m.pc], op = w >> 12, rd = (w >> 9) & 7, rs = (w >> 6) & 7, rt = (w >> 3) & 7, fn = w & 7, r = m.r;
  const s = (v, n) => { v &= (1 << n) - 1; return v >> (n - 1) ? v - (1 << n) : v; };
  let nx = (m.pc + 1) & 0xFFFF, res = null;
  const alu = (o, x, y) => { x &= 0xFFFF; y &= 0xFFFF; let v = 0, c = 0, q;
    if (o === 0) { q = x + y; c = q >> 16; q &= 0xFFFF; v = +((x >> 15) === (y >> 15) && (q >> 15) !== (x >> 15)); }
    else if (o === 1) { q = (x - y) & 0xFFFF; c = +(x < y); v = +((x >> 15) !== (y >> 15) && (q >> 15) !== (x >> 15)); }
    else if (o === 2) q = x & y; else if (o === 3) q = x | y; else if (o === 4) q = x ^ y; else if (o === 5) q = (x << (y & 15)) & 0xFFFF; else if (o === 6) q = x >> (y & 15); else q = (xxS(x) >> (y & 15)) & 0xFFFF;
    m.f = [(q >> 15) & 1, +(q === 0), c, v]; return q; };
  if (op === 0) res = alu(fn, r[rs], r[rt]);
  else if (op === 1) { const a = xxS(r[rs]), b = xxS(r[rt]); const f = fn & 3; if (f === 0) res = (a * b) & 0xFFFF; else if (f === 1) res = Math.floor(a * b / 65536) & 0xFFFF; else if (!b) res = f === 2 ? 0xFFFF : a & 0xFFFF; else { const q = Math.trunc(a / b); res = (f === 2 ? q : a - q * b) & 0xFFFF; } m.f = [(res >> 15) & 1, +(res === 0), 0, 0]; }
  else if (op === 2) res = alu(0, r[rs], s(w, 6) & 0xFFFF);
  else if (op === 3) { const a = (r[rs] + s(w, 6)) & 0xFFFF; res = m.load ? m.load(a) : m.mem[a]; }
  else if (op === 4) { const a = (r[rs] + s(w, 6)) & 0xFFFF; if (a === 0xFFF0) m.out += xxS(r[rd]) + ' '; else if (a === 0xFFF1) m.out += String.fromCharCode(r[rd] & 127); else m.mem[a] = r[rd]; }
  else if (op === 5) res = w & 255; else if (op === 6) res = (r[rd] & 255) | ((w & 255) << 8);
  else if (op === 7) { const [N, Z, C, V] = m.f; if ([true, Z === 1, Z === 0, N !== V, N === V, C === 1, C === 0, N === 1][rd]) nx = (m.pc + 1 + s(w, 9)) & 0xFFFF; }
  else if (op === 8) { r[7] = nx; nx = (m.pc + 1 + s(w, 12)) & 0xFFFF; }
  else if (op === 9) nx = r[rs];
  else if (op === 10) { m.halted = true; nx = m.pc; }
  else throw new Error('不认识的指令');
  if (res !== null && rd) r[rd] = res & 0xFFFF;
  m.pc = nx; m.steps++;
}
function xxRun(m, limit){ limit = limit || 200000; while (!m.halted && m.steps < limit) xxStep(m); return m; }
