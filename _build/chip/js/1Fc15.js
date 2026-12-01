/* ---------- 第十五章：拼一条指令 ---------- */
dev('#encFig', fig => {
  const M = $('#enM'), F = $('#enF'), fmt = $('#enFmt'), H = $('#enH'), say = $('.say', fig);
  const LIST = [];
  XA.ALUF.forEach((m, i) => LIST.push([m, 'R', 0, i])); XA.MDF.forEach((m, i) => LIST.push([m, 'R', 1, i])); XA.FPF.forEach((m, i) => LIST.push([m, 'R', 11, i]));
  LIST.push(['ADDI', 'I', 2], ['LW', 'M', 3], ['SW', 'M', 4], ['LLI', 'L', 5], ['LHI', 'L', 6]);
  XA.CONDS.forEach((m, i) => LIST.push([m, 'B', 7, i])); LIST.push(['JAL', 'J', 8], ['JR', 'JR', 9]);
  XA.SYSF.forEach((m, i) => LIST.push([m, 'S', 10, i]));
  M.innerHTML = LIST.map((x, i) => '<option value="' + i + '">' + x[0] + '</option>').join('');
  const regSel = (id, v) => '<select data-f="' + id + '">' + [0, 1, 2, 3, 4, 5, 6, 7].map(i => '<option' + (i === v ? ' selected' : '') + '>' + i + '</option>').join('') + '</select>';
  const numIn = (id, v, lo, hi) => '<input type="number" data-f="' + id + '" value="' + v + '" min="' + lo + '" max="' + hi + '" style="width:5em">';
  function fields(){
    const k = LIST[+M.value][1];
    const h = {R: 'rd ' + regSel('rd', 3) + ' rs ' + regSel('rs', 1) + ' rt ' + regSel('rt', 2), I: 'rd ' + regSel('rd', 1) + ' rs ' + regSel('rs', 1) + ' 立即数 ' + numIn('imm', -1, -32, 31), M: 'rd ' + regSel('rd', 4) + ' 偏移 ' + numIn('imm', 0, -32, 31) + ' (rs ' + regSel('rs', 1) + ')', L: 'rd ' + regSel('rd', 2) + ' 立即数 ' + numIn('imm', 10, 0, 255), B: '偏移 ' + numIn('imm', -5, -256, 255), J: '偏移 ' + numIn('imm', 7, -2048, 2047), JR: 'rs ' + regSel('rs', 7), S: 'rs ' + regSel('rs', 1)}[k];
    F.innerHTML = h; draw();
  }
  const g = n => { const e = $('[data-f="' + n + '"]', F); return e ? +e.value : 0; };
  const seg = (bits, n, cls, name) => '<span class="' + cls + '" style="flex:' + n + '"><b>' + bits + '</b><small>' + name + '</small></span>';
  function draw(){
    const x = LIST[+M.value], k = x[1], op = x[2];
    const B = (v, n) => { const m = 2 ** n; return pad((((v % m) + m) % m).toString(2), n); };
    let w, h, text;
    if (k === 'R') { w = op << 12 | g('rd') << 9 | g('rs') << 6 | g('rt') << 3 | x[3]; h = seg(B(op, 4), 4, 'f0', '操作码') + seg(B(g('rd'), 3), 3, 'f1', 'rd') + seg(B(g('rs'), 3), 3, 'f2', 'rs') + seg(B(g('rt'), 3), 3, 'f3', 'rt') + seg(B(x[3], 3), 3, 'f4', '功能'); text = x[0] + ' r' + g('rd') + ', r' + g('rs') + ', r' + g('rt'); }
    else if (k === 'I' || k === 'M') { const imm = Math.max(-32, Math.min(31, g('imm'))); w = op << 12 | g('rd') << 9 | g('rs') << 6 | (imm & 63); h = seg(B(op, 4), 4, 'f0', '操作码') + seg(B(g('rd'), 3), 3, 'f1', 'rd') + seg(B(g('rs'), 3), 3, 'f2', 'rs') + seg(B(imm, 6), 6, 'f4', '立即数 ' + imm); text = k === 'I' ? 'ADDI r' + g('rd') + ', r' + g('rs') + ', ' + imm : x[0] + ' r' + g('rd') + ', ' + imm + '(r' + g('rs') + ')'; }
    else if (k === 'L') { const imm = Math.max(0, Math.min(255, g('imm'))); w = op << 12 | g('rd') << 9 | imm; h = seg(B(op, 4), 4, 'f0', '操作码') + seg(B(g('rd'), 3), 3, 'f1', 'rd') + seg('0', 1, '', '') + seg(B(imm, 8), 8, 'f4', '立即数 ' + imm); text = x[0] + ' r' + g('rd') + ', ' + imm; }
    else if (k === 'B') { const off = Math.max(-256, Math.min(255, g('imm'))); w = 7 << 12 | x[3] << 9 | (off & 511); h = seg('0111', 4, 'f0', '操作码') + seg(B(x[3], 3), 3, 'f1', '条件 ' + x[0]) + seg(B(off, 9), 9, 'f4', '偏移 ' + off); text = x[0] + '（下一条 ' + (off >= 0 ? '+ ' : '− ') + Math.abs(off) + '）'; }
    else if (k === 'J') { const off = Math.max(-2048, Math.min(2047, g('imm'))); w = 8 << 12 | (off & 4095); h = seg('1000', 4, 'f0', '操作码') + seg(B(off, 12), 12, 'f4', '偏移 ' + off); text = 'JAL（下一条 ' + (off >= 0 ? '+ ' : '− ') + Math.abs(off) + '，r7 ← 下一条）'; }
    else if (k === 'JR') { w = 9 << 12 | g('rs') << 6; h = seg('1001', 4, 'f0', '操作码') + seg('000', 3, '', '') + seg(B(g('rs'), 3), 3, 'f2', 'rs') + seg('000000', 6, '', ''); text = 'JR r' + g('rs'); }
    else { w = 10 << 12 | x[3] << 9 | (x[3] >= 4 ? g('rs') << 6 : 0); h = seg('1010', 4, 'f0', '操作码') + seg(B(x[3], 3), 3, 'f1', '功能 ' + x[0]) + seg(B(x[3] >= 4 ? g('rs') : 0, 3), 3, 'f2', 'rs') + seg('000000', 6, '', ''); text = x[0] + (x[3] >= 4 ? ' r' + g('rs') : ''); }
    fmt.innerHTML = h;
    say.innerHTML = '<b>' + text + '</b> = 十六进制 <b class="mono">' + h16(w) + '</b>。' + (k === 'B' || k === 'J' ? '跳转写的是距离：从下一条的地址往前或往后数。' : k === 'L' ? '8 位放不下的大数，要用 LLI 加 LHI 两条（汇编里写 SET）。' : '');
  }
  function back(){ const w = parseInt(H.value, 16); if (isNaN(w)) return; say.innerHTML = '机器码 <b class="mono">' + h16(w) + '</b>（' + grp(b16(w), 4) + '）放在第 0 格时是：<b>' + xcDis(w & 0xFFFF, 0) + '</b>。最左边 4 位 ' + b16(w >> 12, 4) + ' 是操作码 ' + (w >> 12) + '。'; }
  M.addEventListener('change', fields); F.addEventListener('input', draw); H.addEventListener('input', back);
  M.value = 0; fields();
});
