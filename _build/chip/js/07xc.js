/* ---------- 第三部公用：小芯的汇编器、指令集模拟器、多周期控制器、流水线（和主线第 15—22 步一样） ---------- */
const XA = {ALUF: ['ADD', 'SUB', 'AND', 'OR', 'XOR', 'SHL', 'SHR', 'SAR'], MDF: ['MUL', 'MULH', 'DIV', 'REM'], CONDS: ['B', 'BEQ', 'BNE', 'BLT', 'BGE', 'BLO', 'BHS', 'BMI'], SYSF: ['HALT', 'EI', 'DI', 'IRET', 'MFE', 'MTE'], FPF: ['FADD', 'FSUB', 'FMUL'], TWO: ['SET', 'PUSH', 'POP']};
const sext = (v, n) => { v &= (1 << n) - 1; return v >> (n - 1) ? v - (1 << n) : v; };
function xcAsm(text){
  const err = (ln, m) => { throw new Error('第 ' + ln + ' 行：' + m); };
  const reg = (t, ln) => { t = t.trim().toLowerCase(); if (t === 'sp') return 6; if (t === 'lr') return 7; if (/^r[0-7]$/.test(t)) return +t[1]; err(ln, '“' + t + '”不是寄存器'); };
  const num = (t, L, ln) => {
    t = t.trim();
    for (const sg of ['+', '-']) { const k = t.lastIndexOf(sg); if (k > 0 && t[k - 1] !== "'") { const a = num(t.slice(0, k), L, ln), b = num(t.slice(k + 1), L, ln); return sg === '+' ? a + b : a - b; } }
    if (t.length === 3 && t[0] === "'" && t[2] === "'") return t.charCodeAt(1);
    if (t in L) return L[t];
    const v = Number(t); if (t === '' || isNaN(v)) err(ln, '不认识“' + t + '”'); return v;
  };
  const chk = (v, lo, hi, w, ln) => { if (v < lo || v > hi) err(ln, w + ' ' + v + ' 超出了 ' + lo + ' 到 ' + hi); return v; };
  const lines = text.split('\n').map((raw, i) => { let line = raw.split(';')[0].trim(), label = null; if (line.includes(':') && !line.startsWith('.')) { const k = line.indexOf(':'), h = line.slice(0, k).trim(); if (/^[A-Za-z_]\w*$/.test(h)) { label = h; line = line.slice(k + 1).trim(); } } return [i + 1, label, line, raw.trim()]; });
  const size = line => { if (!line) return 0; const w = line.split(/\s+/)[0].toUpperCase(); if (w === '.WORD') return line.slice(5).split(',').length; if (w === '.SPACE') return Number(line.split(/\s+/)[1]); if (w === '.STR') return line.slice(line.indexOf('"') + 1, line.lastIndexOf('"')).length + 1; return XA.TWO.includes(w) ? 2 : 1; };
  const L = {}; let pc = 0;
  lines.forEach(([ln, lab, line]) => { if (lab) L[lab] = pc; if (line.toUpperCase().startsWith('.ORG')) pc = num(line.split(/\s+/)[1], L, ln); else pc += size(line); });
  const enc = (line, pc, ln) => {
    const sp = line.indexOf(' '), m = (sp < 0 ? line : line.slice(0, sp)).toUpperCase(), args = sp < 0 ? [] : line.slice(sp + 1).split(',').map(x => x.trim());
    const R3 = (op, f) => [(op << 12) | reg(args[0], ln) << 9 | reg(args[1], ln) << 6 | reg(args[2], ln) << 3 | f];
    const memArg = a => { const k = a.indexOf('('); if (k < 0) err(ln, '要写成 偏移(寄存器)'); return [num(a.slice(0, k) || '0', L, ln), reg(a.slice(k + 1, a.indexOf(')')), ln)]; };
    if (XA.ALUF.includes(m)) return R3(0, XA.ALUF.indexOf(m));
    if (XA.MDF.includes(m)) return R3(1, XA.MDF.indexOf(m));
    if (XA.FPF.includes(m)) return R3(11, XA.FPF.indexOf(m));
    if (m === 'ADDI') { const imm = chk(num(args[2], L, ln), -32, 31, '立即数', ln); return [(2 << 12) | reg(args[0], ln) << 9 | reg(args[1], ln) << 6 | (imm & 63)]; }
    if (m === 'LW' || m === 'SW') { const [imm, rs] = memArg(args[1]); chk(imm, -32, 31, '偏移', ln); return [((m === 'LW' ? 3 : 4) << 12) | reg(args[0], ln) << 9 | rs << 6 | (imm & 63)]; }
    if (m === 'LLI' || m === 'LHI') { const imm = chk(num(args[1], L, ln), 0, 255, '立即数', ln); return [((m === 'LLI' ? 5 : 6) << 12) | reg(args[0], ln) << 9 | imm]; }
    if (XA.CONDS.includes(m)) { const off = chk(num(args[0], L, ln) - (pc + 1), -256, 255, '分支偏移', ln); return [(7 << 12) | XA.CONDS.indexOf(m) << 9 | (off & 511)]; }
    if (m === 'JAL' || m === 'CALL') { const off = chk(num(args[0], L, ln) - (pc + 1), -2048, 2047, '跳转偏移', ln); return [(8 << 12) | (off & 4095)]; }
    if (m === 'JR') return [(9 << 12) | reg(args[0], ln) << 6];
    if (m === 'RET') return [(9 << 12) | 7 << 6];
    if (XA.SYSF.includes(m)) return [(10 << 12) | XA.SYSF.indexOf(m) << 9 | (args.length ? reg(args[0], ln) : 0) << 6];
    if (m === 'NOP') return [0];
    if (m === 'MOV') return enc('ADD ' + args[0] + ', ' + args[1] + ', r0', pc, ln);
    if (m === 'CMP') return enc('SUB r0, ' + args[0] + ', ' + args[1], pc, ln);
    if (m === 'SET') { const v = num(args[1], L, ln) & 0xFFFF; return enc('LLI ' + args[0] + ', ' + (v & 255), pc, ln).concat(enc('LHI ' + args[0] + ', ' + (v >> 8), pc, ln)); }
    if (m === 'PUSH') return enc('ADDI r6, r6, -1', pc, ln).concat(enc('SW ' + args[0] + ', 0(r6)', pc, ln));
    if (m === 'POP') return enc('LW ' + args[0] + ', 0(r6)', pc, ln).concat(enc('ADDI r6, r6, 1', pc, ln));
    err(ln, '不认识的指令“' + m + '”');
  };
  const mem = {}, list = []; pc = 0;
  lines.forEach(([ln, lab, line, raw]) => {
    let words = []; const U = line.toUpperCase();
    if (!line) ; else if (U.startsWith('.ORG')) pc = num(line.split(/\s+/)[1], L, ln);
    else if (U.startsWith('.WORD')) words = line.slice(5).split(',').map(x => num(x, L, ln) & 0xFFFF);
    else if (U.startsWith('.SPACE')) words = new Array(Number(line.split(/\s+/)[1])).fill(0);
    else if (U.startsWith('.STR')) words = [...line.slice(line.indexOf('"') + 1, line.lastIndexOf('"'))].map(c => c.charCodeAt(0)).concat([0]);
    else words = enc(line, pc, ln);
    if (words.length || lab) list.push([pc, words, raw, ln]);
    words.forEach(w => { mem[pc] = w; pc++; });
  });
  return {mem, labels: L, list, start: L.start || 0};
}
function xcDis(w, pc){
  const op = w >> 12, rd = (w >> 9) & 7, rs = (w >> 6) & 7, rt = (w >> 3) & 7, fn = w & 7;
  if (w === 0) return 'NOP';
  if (op === 0) return XA.ALUF[fn] + ' r' + rd + ', r' + rs + ', r' + rt;
  if (op === 1) return XA.MDF[fn & 3] + ' r' + rd + ', r' + rs + ', r' + rt;
  if (op === 2) return 'ADDI r' + rd + ', r' + rs + ', ' + sext(w, 6);
  if (op === 3 || op === 4) return (op === 3 ? 'LW' : 'SW') + ' r' + rd + ', ' + sext(w, 6) + '(r' + rs + ')';
  if (op === 5 || op === 6) return (op === 5 ? 'LLI' : 'LHI') + ' r' + rd + ', ' + (w & 255);
  if (op === 7) return XA.CONDS[rd] + ' ' + h16(pc + 1 + sext(w, 9));
  if (op === 8) return 'JAL ' + h16(pc + 1 + sext(w, 12));
  if (op === 9) return 'JR r' + rs;
  if (op === 10) return (XA.SYSF[rd] || '?') + (rd === 4 || rd === 5 ? ' r' + rs : '');
  if (op === 11) return XA.FPF[fn % 3] + ' r' + rd + ', r' + rs + ', r' + rt;
  return '（不认识）';
}
const XCLASS = {0: '运算', 1: '乘除', 2: '运算', 3: '取数', 4: '存数', 5: '运算', 6: '运算', 7: '分支', 8: '跳转', 9: '跳转', 10: '系统', 11: '浮点'};
function xcMd(fn, x, y){
  const a = s16(x), b = s16(y);
  if (fn === 0) return u16(Number((BigInt(a) * BigInt(b)) & 0xFFFFn));
  if (fn === 1) return u16(Number(((BigInt(a) * BigInt(b)) >> 16n) & 0xFFFFn));
  if (b === 0) return fn === 2 ? 0xFFFF : u16(a);
  const q = Math.trunc(a / b);
  return fn === 2 ? u16(q) : u16(a - q * b);
}
const xcFp = (fn, x, y) => fn === 0 ? f2h(h2f(x) + h2f(y)) : fn === 1 ? f2h(h2f(x) - h2f(y)) : f2h(h2f(x) * h2f(y));
const xcCond = (f, cc) => [true, f.Z === 1, f.Z === 0, f.N !== f.V, f.N === f.V, f.C === 1, f.C === 0, f.N === 1][cc];
const nzf = v => ({N: (v >> 15) & 1, Z: +(v === 0), C: 0, V: 0});
function xcNew(prog){
  const m = new Uint16Array(65536); for (const a in prog.mem) m[a] = prog.mem[a];
  return {pc: prog.start, r: [0, 0, 0, 0, 0, 0, 0, 0], f: {N: 0, Z: 0, C: 0, V: 0}, mem: m, run: true, count: 0, out: [], mix: {}, ie: 0, epc: 0};
}
function xcStore(c, a, v){ if (a === 0xFFF0) c.out.push(String(s16(v))); else if (a === 0xFFF1) c.out.push(String.fromCharCode(v & 255)); else c.mem[a] = u16(v); }
const xcOut = c => c.out.map(x => x.length === 1 && isNaN(+x) ? x : x + ' ').join('').trim();
function xcStep(c){
  const pc = c.pc, w = c.mem[pc], op = w >> 12, rd = (w >> 9) & 7, rs = (w >> 6) & 7, rt = (w >> 3) & 7, fn = w & 7, r = c.r;
  let nxt = u16(pc + 1), res = null;
  const k = XCLASS[op] || '非法'; c.mix[k] = (c.mix[k] || 0) + 1; c.count++;
  if (op === 0) { const a = aluQ(fn, r[rs], r[rt]); res = a.r; c.f = a; }
  else if (op === 1) { res = xcMd(fn & 3, r[rs], r[rt]); c.f = nzf(res); }
  else if (op === 2) { const a = aluQ(0, r[rs], u16(sext(w, 6))); res = a.r; c.f = a; }
  else if (op === 3) res = c.mem[u16(r[rs] + sext(w, 6))];
  else if (op === 4) xcStore(c, u16(r[rs] + sext(w, 6)), r[rd]);
  else if (op === 5) res = w & 255;
  else if (op === 6) res = (r[rd] & 255) | ((w & 255) << 8);
  else if (op === 7) { if (xcCond(c.f, rd)) nxt = u16(pc + 1 + sext(w, 9)); }
  else if (op === 8) { r[7] = u16(pc + 1); nxt = u16(pc + 1 + sext(w, 12)); }
  else if (op === 9) nxt = r[rs];
  else if (op === 10) { if (rd === 0) c.run = false; else if (rd === 1) c.ie = 1; else if (rd === 2) c.ie = 0; else if (rd === 3) { nxt = c.epc; c.ie = 1; } }
  else if (op === 11) res = xcFp(fn % 3, r[rs], r[rt]);
  else { c.run = false; c.err = h16(pc) + ' 不认识的指令'; }
  if (res !== null && rd !== 0) r[rd] = u16(res);
  c.pc = nxt;
  return {pc, w, op};
}
const P_SUM = `; 把 data 开始的 10 个数加起来，打印出来
        SET r1, data       ; r1 指着第一个数
        LLI r2, 10         ; 还剩几个
        LLI r3, 0          ; 和
loop:   LW r4, 0(r1)
        ADD r3, r3, r4
        ADDI r1, r1, 1
        ADDI r2, r2, -1    ; 减到 0 时 Z = 1
        BNE loop
        SET r5, 0xFFF0     ; 往 FFF0 写一个数，就是打印它
        SW r3, 0(r5)
        HALT
data:   .word 1, 2, 3, 4, 5, 6, 7, 8, 9, 10`;
const P_FACT = `; 用递归算 7 的阶乘
        SET r6, 0xE000     ; 栈从 E000 往下长
        LLI r1, 7
        CALL fact
        SET r2, 0xFFF0
        SW r1, 0(r2)       ; 打印结果
        HALT
; fact：参数和结果都放在 r1
fact:   CMP r1, r0
        BNE more
        LLI r1, 1          ; fact(0) = 1
        RET
more:   PUSH r7            ; 记住回哪儿
        PUSH r1            ; 记住 n
        ADDI r1, r1, -1
        CALL fact          ; r1 = fact(n - 1)
        POP r2
        MUL r1, r1, r2     ; r1 = fact(n - 1) × n
        POP r7
        RET`;
const P_SORT = `; 冒泡排序 8 个数，再一个一个打印
        SET r1, arr
        LLI r2, 7          ; 还要比几趟
outer:  MOV r3, r1         ; r3 指着这一次比的两个数
        MOV r4, r2         ; 这一趟比几次
inner:  LW r5, 0(r3)
        LW r7, 1(r3)
        CMP r7, r5
        BGE keep           ; 后一个不比前一个小：不换
        SW r7, 0(r3)
        SW r5, 1(r3)
keep:   ADDI r3, r3, 1
        ADDI r4, r4, -1
        BNE inner
        ADDI r2, r2, -1
        BNE outer
        LLI r2, 8
        SET r4, 0xFFF0
show:   LW r5, 0(r1)
        SW r5, 0(r4)
        ADDI r1, r1, 1
        ADDI r2, r2, -1
        BNE show
        HALT
arr:    .word 5, -3, 12, 0, 7, -8, 2, 9`;
const XPROGS = [['求和', P_SUM], ['阶乘', P_FACT], ['排序', P_SORT]];
function xcRun(prog, limit){ const c = xcNew(prog); let n = limit || 200000; while (c.run && n-- > 0) xcStep(c); return c; }

/* 多周期：状态表（和主线 STATES 一样） */
const XSTATES = {
  'IF': [['M[PC]→IR', 'PC+1→PC'], 'ID'], 'ID': [['R[rs]→A', 'R[rt]→B'], '按操作码'],
  'EX运算': [['A op B→Y'], 'WB运算'], 'WB运算': [['Y→R[rd]'], 'IF'], 'EX加立即数': [['A+imm6→Y'], 'WB运算'],
  'EX取数地址': [['A+imm6→地址'], 'MEM读'], 'MEM读': [['M[Y]→MDR'], 'WB取数'], 'WB取数': [['MDR→R[rd]'], 'IF'],
  'EX存数地址': [['R[rd]→B', 'A+imm6→地址'], 'MEM写'], 'MEM写': [['B→M[Y]'], 'IF'],
  'EX低位': [['imm8→R[rd]'], 'IF'], 'EX高位': [['R[rd]→B'], 'WB高位'], 'WB高位': [['B拼imm8→R[rd]'], 'IF'],
  'EX分支': [['条件成立则PC+off9→PC'], 'IF'], 'EX调用': [['PC→R7', 'PC+off12→PC'], 'IF'], 'EX返回': [['A→PC'], 'IF'], 'EX系统': [['系统'], 'IF'],
  'EX乘除准备': [['16→CNT'], 'EX乘除'], 'EX乘除': [['A乘除B一拍'], 'CNT不为0就再来'], 'EX浮点': [['A浮点B→Y'], 'WB运算']
};
const XDISPATCH = {0: 'EX运算', 1: 'EX乘除准备', 2: 'EX加立即数', 3: 'EX取数地址', 4: 'EX存数地址', 5: 'EX低位', 6: 'EX高位', 7: 'EX分支', 8: 'EX调用', 9: 'EX返回', 10: 'EX系统', 11: 'EX浮点'};
function xcMicro(c, m){
  const w = c.IR, rd = (w >> 9) & 7, rs = (w >> 6) & 7, rt = (w >> 3) & 7, fn = w & 7, set = (i, v) => { if (i) c.r[i] = u16(v); };
  switch (m) {
    case 'M[PC]→IR': c.IR = c.mem[c.pc]; break; case 'PC+1→PC': c.pc = u16(c.pc + 1); break;
    case 'R[rs]→A': c.A = c.r[rs]; break; case 'R[rt]→B': c.B = c.r[rt]; break; case 'R[rd]→B': c.B = c.r[rd]; break;
    case 'A op B→Y': { const a = aluQ(fn, c.A, c.B); c.Y = a.r; c.f = a; break; }
    case 'A+imm6→Y': { const a = aluQ(0, c.A, u16(sext(w, 6))); c.Y = a.r; c.f = a; break; }
    case 'A+imm6→地址': c.Y = u16(c.A + sext(w, 6)); break;
    case 'M[Y]→MDR': c.MDR = c.mem[c.Y]; break; case 'B→M[Y]': xcStore(c, c.Y, c.B); break;
    case 'Y→R[rd]': set(rd, c.Y); break; case 'MDR→R[rd]': set(rd, c.MDR); break; case 'imm8→R[rd]': set(rd, w & 255); break;
    case 'B拼imm8→R[rd]': set(rd, (c.B & 255) | ((w & 255) << 8)); break;
    case '条件成立则PC+off9→PC': if (xcCond(c.f, rd)) c.pc = u16(c.pc + sext(w, 9)); break;
    case 'PC→R7': set(7, c.pc); break; case 'PC+off12→PC': c.pc = u16(c.pc + sext(w, 12)); break; case 'A→PC': c.pc = c.A; break;
    case '16→CNT': c.CNT = 16; break;
    case 'A乘除B一拍': c.CNT--; if (!c.CNT) { c.Y = xcMd(fn & 3, c.A, c.B); c.f = nzf(c.Y); } break;
    case 'A浮点B→Y': c.Y = xcFp(fn % 3, c.A, c.B); break;
    case '系统': if (rd === 0) c.run = false; break;
  }
}
function xcMulti(prog){
  const c = xcNew(prog); Object.assign(c, {IR: 0, A: 0, B: 0, Y: 0, MDR: 0, CNT: 0, cycles: 0, state: 'IF'});
  c.tick = () => {
    const st = c.state; if (st === 'IF') c.count++;
    XSTATES[st][0].forEach(m => xcMicro(c, m)); c.cycles++;
    let nx = XSTATES[st][1];
    if (nx === '按操作码') nx = XDISPATCH[c.IR >> 12] || 'IF';
    else if (nx === 'CNT不为0就再来') nx = c.CNT ? st : 'WB运算';
    c.state = nx;
    return {st, ops: XSTATES[st][0]};
  };
  return c;
}

/* 五段流水线（和主线第 20—22 步一样） */
function xcDecode(w, pc){
  const op = w >> 12, rd = (w >> 9) & 7, rs = (w >> 6) & 7, rt = (w >> 3) & 7, fn = w & 7;
  const d = {w, pc, op, rd, rs, rt, fn, ra: 0, rb: 0, dst: 0, rf: false, wf: false};
  if (op === 0 || op === 1 || op === 11) Object.assign(d, {ra: rs, rb: rt, dst: rd, wf: op !== 11});
  else if (op === 2) Object.assign(d, {ra: rs, dst: rd, wf: true});
  else if (op === 3) Object.assign(d, {ra: rs, dst: rd});
  else if (op === 4) Object.assign(d, {ra: rs, rb: rd});
  else if (op === 5) d.dst = rd; else if (op === 6) Object.assign(d, {rb: rd, dst: rd});
  else if (op === 7) d.rf = rd !== 0; else if (op === 8) d.dst = 7; else if (op === 9) d.ra = rs;
  d.src = [d.ra, d.rb].filter(x => x);
  return d;
}
function xcPipe(prog, opt){
  opt = opt || {}; const fw = !!opt.forward, mode = opt.bp || 'none', keep = opt.keep || 0;
  const p = xcNew(prog); Object.assign(p, {IFID: null, IDEX: null, EXMEM: null, MEMWB: null, cycle: 0, retired: 0, stall: 0, flushed: 0, halted: false, stop: false, seq: 0, log: {}, names: {}, branches: 0, miss: 0, fwd: 0, btb: {}});
  const note = (x, ch) => { if (x && x.id <= keep) (p.log[x.id] = p.log[x.id] || {})[p.cycle] = ch; };
  const predict = pc => { if (mode === 'none') return u16(pc + 1); const e = p.btb[pc % 16]; return e && e.tag === pc && e.ctr >= 2 ? e.target : u16(pc + 1); };
  const update = (d, taken, target) => { if (mode === 'none') return; const k = d.pc % 16; let e = p.btb[k]; if (!e || e.tag !== d.pc) { p.btb[k] = {tag: d.pc, target, ctr: taken ? 2 : 1}; return; } if (mode === '1bit') e.ctr = taken ? 3 : 0; else e.ctr = taken ? Math.min(3, e.ctr + 1) : Math.max(0, e.ctr - 1); if (taken) e.target = target; };
  const fwdv = (reg, v) => { let e = p.EXMEM; if (e && e.d.dst === reg && e.d.op !== 3) { p.fwd++; return e.res; } e = p.MEMWB; if (e && e.d.dst === reg) { p.fwd++; return e.res; } return v; };
  const exFlags = () => { if (!fw) return p.f; for (const e of [p.EXMEM, p.MEMWB]) if (e && e.flags) return e.flags; return p.f; };
  const hazard = d => { if (fw) { const o = p.IDEX; return !!(o && o.op === 3 && o.dst && d.src.includes(o.dst)); } for (const o of [p.IDEX, p.EXMEM && p.EXMEM.d]) if (o && o.dst && d.src.includes(o.dst)) return true; return !!(d.rf && p.IDEX && p.IDEX.wf); };
  p.tick = () => {
    p.cycle++;
    const wb = p.MEMWB; if (wb) { note(wb.d, 'W'); if (wb.d.dst && wb.res !== null) p.r[wb.d.dst] = u16(wb.res); if (wb.flags) p.f = wb.flags; p.retired++; if (wb.d.op === 10 && wb.d.rd === 0) p.halted = true; }
    const memwb = p.EXMEM; if (memwb) { note(memwb.d, 'M'); if (memwb.d.op === 3) memwb.res = p.mem[memwb.addr]; else if (memwb.d.op === 4) xcStore(p, memwb.addr, memwb.sd); }
    let exmem = null, redir = null; const d = p.IDEX;
    if (d) {
      note(d, 'X'); let a = d.va, b = d.vb; if (fw) { if (d.ra) a = fwdv(d.ra, a); if (d.rb) b = fwdv(d.rb, b); }
      const e = {d, res: null, flags: null, addr: 0, sd: b}, w = d.w; let nxt = u16(d.pc + 1);
      if (d.op === 0) { const r = aluQ(d.fn, a, b); e.res = r.r; e.flags = r; }
      else if (d.op === 1) { e.res = xcMd(d.fn & 3, a, b); e.flags = nzf(e.res); }
      else if (d.op === 2) { const r = aluQ(0, a, u16(sext(w, 6))); e.res = r.r; e.flags = r; }
      else if (d.op === 3 || d.op === 4) e.addr = u16(a + sext(w, 6));
      else if (d.op === 5) e.res = w & 255; else if (d.op === 6) e.res = (b & 255) | ((w & 255) << 8);
      else if (d.op === 7) { if (xcCond(exFlags(), d.rd)) nxt = u16(d.pc + 1 + sext(w, 9)); }
      else if (d.op === 8) { e.res = u16(d.pc + 1); nxt = u16(d.pc + 1 + sext(w, 12)); }
      else if (d.op === 9) nxt = a; else if (d.op === 11) e.res = xcFp(d.fn % 3, a, b);
      if (d.op >= 7 && d.op <= 9) { p.branches++; update(d, nxt !== u16(d.pc + 1), nxt); }
      exmem = e;
      if ((d.op === 10 && d.rd === 0) || d.op > 11) redir = 'halt';
      else if (nxt !== d.pred) { redir = nxt; if (d.op >= 7 && d.op <= 9) p.miss++; }
    }
    let idex = null, stall = false; const f = p.IFID;
    if (f) { const dd = xcDecode(f.w, f.pc); dd.pred = f.pred; dd.id = f.id; if (hazard(dd)) { note(dd, 'd'); p.stall++; stall = true; } else { note(dd, 'D'); dd.va = dd.ra ? p.r[dd.ra] : 0; dd.vb = dd.rb ? p.r[dd.rb] : 0; idex = dd; } }
    let ifid;
    if (stall) ifid = p.IFID; else if (p.stop) ifid = null;
    else { const pc = p.pc; p.seq++; ifid = {w: p.mem[pc], pc, pred: predict(pc), id: p.seq}; if (p.seq <= keep) p.names[p.seq] = [pc, xcDis(ifid.w, pc)]; note(ifid, 'F'); p.pc = ifid.pred; }
    if (redir !== null) { [ifid, idex].forEach(x => { if (x) { p.flushed++; note(x, '×'); } }); ifid = idex = null; if (redir === 'halt') p.stop = true; else p.pc = redir; }
    p.MEMWB = memwb; p.EXMEM = exmem; p.IDEX = idex; p.IFID = ifid;
  };
  p.runAll = (lim) => { let n = lim || 200000; while (!p.halted && n-- > 0) p.tick(); return p; };
  return p;
}
/* 时空图：画到 table.pd 里 */
function pipeTable(p, n, cycles){
  let h = '<tr><th></th>' + Array.from({length: cycles}, (_, c) => '<th>' + (c + 1) + '</th>').join('') + '</tr>';
  for (let i = 1; i <= n && p.names[i]; i++) {
    const [pc, t] = p.names[i];
    h += '<tr><td class="n">' + h16(pc) + ' ' + t + '</td>' + Array.from({length: cycles}, (_, c) => { const s = (p.log[i] || {})[c + 1] || ''; return '<td data-s="' + s + '">' + s + '</td>'; }).join('') + '</tr>';
  }
  return h;
}

/* ---------- 第三部封面：四种做法，跑同一个程序 ---------- */
dev('#fourFig', fig => {
  const box = $('.growbars', fig), say = $('.say', fig);
  let pi = 0;
  btnRow($('[data-m]', fig), XPROGS.map(x => x[0]), 0, i => { pi = i; draw(); });
  function draw(){
    const prog = xcAsm(XPROGS[pi][1]), iss = xcRun(prog), mc = xcMulti(prog);
    while (mc.run && mc.cycles < 1e6) mc.tick();
    const p1 = xcPipe(prog, {}).runAll(), p2 = xcPipe(prog, {forward: true, bp: '2bit'}).runAll();
    const hasMD = !!iss.mix['乘除'];
    const rows = [['单周期', iss.count, 578, '一拍做完一条，一拍要等最慢的乘法（578 级门）'], ['多周期（硬布线）', mc.cycles, 42, '一拍只做一步，乘法转 16 圈'], ['流水线，没有旁路', p1.cycle, 42, '五条叠着做，常常要等'], ['流水线 + 旁路 + 预测', p2.cycle, 42, '少等、少猜错']];
    const tmax = Math.max(...rows.map(r => r[1] * r[2]));
    box.innerHTML = rows.map(r => '<div class="gb"><span class="gn">' + r[0] + '</span><span class="gt"><i style="width:' + (r[1] * r[2] / tmax * 100) + '%"></i></span><span class="gv">' + r[1] + ' 拍 × ' + r[2] + ' = ' + r[1] * r[2] + ' 级门 · ' + r[3] + '</span></div>').join('');
    say.textContent = XPROGS[pi][0] + '：' + iss.count + ' 条指令，输出 ' + xcOut(iss) + '。四台机器的输出都一样，' + (hasMD ? '' : '这个程序里没有乘除，可是单周期的一拍还是要按乘法定；') + '时间 = 拍数 × 每拍多长。';
  }
  draw();
});
