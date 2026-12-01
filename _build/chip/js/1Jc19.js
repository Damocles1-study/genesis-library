/* ---------- 第十九章：控制存储器（和主线 CM_SRC 一样） ---------- */
const XCMDS = ['M[PC]→IR', 'PC+1→PC', 'R[rs]→A', 'R[rt]→B', 'R[rd]→B', 'A op B→Y', 'A+imm6→Y', 'A+imm6→地址', 'M[Y]→MDR', 'B→M[Y]', 'Y→R[rd]', 'MDR→R[rd]', 'imm8→R[rd]', 'B拼imm8→R[rd]', '条件成立则PC+off9→PC', 'PC→R7', 'PC+off12→PC', 'A→PC', '16→CNT', 'A乘除B一拍', 'A浮点B→Y', '系统'];
const XMODES = ['顺序', '转移', '按操作码', '回取指', 'CNT不为0停这里'];
const XCM = [['IF', '顺序'], ['ID', '按操作码'], ['EX运算', '顺序'], ['WB运算', '回取指'], ['EX加立即数', '转移', 'WB运算'], ['EX取数地址', '顺序'], ['MEM读', '顺序'], ['WB取数', '回取指'], ['EX存数地址', '顺序'], ['MEM写', '回取指'], ['EX低位', '回取指'], ['EX高位', '顺序'], ['WB高位', '回取指'], ['EX分支', '回取指'], ['EX调用', '回取指'], ['EX返回', '回取指'], ['EX系统', '回取指'], ['EX乘除准备', '顺序'], ['EX乘除', 'CNT不为0停这里', 'WB运算'], ['EX浮点', '转移', 'WB运算']];
const XCMADDR = {}; XCM.forEach((r, i) => XCMADDR[r[0]] = i);
const XCMWORD = XCM.map(r => XCMDS.map(m => XSTATES[r[0]][0].includes(m) ? '1' : '0').join('') + pad(XMODES.indexOf(r[1]).toString(2), 3) + pad((r[2] ? XCMADDR[r[2]] : 0).toString(2), 5));
dev('#cmFig', fig => {
  const T = $('#cmT'), say = $('.say', fig);
  let c, upc, start, kind;
  function reset(){ c = xcMulti(xcAsm(P_FACT)); upc = 0; start = 0; kind = ''; draw(); say.textContent = '阶乘程序装好了；μPC 指着第 0 条（取指）。'; }
  function draw(){
    T.innerHTML = '<tr><th>地址</th><th>标号</th><th>22 个微命令</th><th>方式</th><th>下址</th></tr>' + XCMWORD.map((w, i) => '<tr' + (i === upc ? ' style="background:color-mix(in srgb,var(--gold) 30%,transparent)"' : '') + '><td>' + i + '</td><td class="n">' + XCM[i][0] + '</td><td class="mono" style="letter-spacing:.02em">' + w.slice(0, 22) + '</td><td class="mono">' + w.slice(22, 25) + '</td><td class="mono">' + w.slice(25) + '</td></tr>').join('');
  }
  function tick(){
    if (!c.run) return false;
    if (upc === 0) { c.count++; start = c.cycles; kind = xcDis(c.mem[c.pc], c.pc); }
    const w = XCMWORD[upc], cmds = XCMDS.filter((m, k) => w[k] === '1'), mode = XMODES[parseInt(w.slice(22, 25), 2)], na = parseInt(w.slice(25), 2);
    cmds.forEach(m => xcMicro(c, m)); c.cycles++;
    const was = upc;
    if (mode === '顺序') upc++; else if (mode === '转移') upc = na; else if (mode === '按操作码') upc = XCMADDR[XDISPATCH[c.IR >> 12]] || 0; else if (mode === '回取指') upc = 0; else upc = c.CNT ? upc : na;
    return {was, cmds, mode};
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x;
    if (x === 're') return reset();
    if (x === 'tick') { const r = tick(); if (r) say.innerHTML = '读第 ' + r.was + ' 条微指令（' + XCM[r.was][0] + '），发出：' + (r.cmds.join('，') || '无') + '；下址方式“' + r.mode + '”，下一拍读第 ' + upc + ' 条。'; }
    if (x === 'inst') { let r; do { r = tick(); } while (r && upc !== 0); say.innerHTML = '<b>' + kind + '</b> 的微程序走完了，用了 ' + (c.cycles - start) + ' 拍。到现在 ' + c.count + ' 条、' + c.cycles + ' 拍。'; }
    if (!c.run) say.innerHTML += ' 停机了，输出 ' + xcOut(c) + '。';
    draw();
  });
  reset();
});
