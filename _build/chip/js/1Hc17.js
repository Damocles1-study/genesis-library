/* ---------- 第十七章：一条指令走过哪些路（单周期数据通路示意） ---------- */
const XCTRL = {0: ['运算', 1, 0, 0, 0, 'ALU', 0, 0, 1], 1: ['乘除', 1, 0, 0, 0, '乘除', 0, 0, 1], 2: ['ADDI', 1, 1, 0, 0, 'ALU', 0, 0, 1], 3: ['LW', 1, 1, 1, 0, '内存', 0, 0, 0], 4: ['SW', 0, 1, 0, 1, '—', 0, 0, 0], 5: ['LLI', 1, 0, 0, 0, '立即数', 0, 0, 0], 6: ['LHI', 1, 0, 0, 0, '拼高位', 0, 0, 0], 7: ['B 系列', 0, 0, 0, 0, '—', 1, 0, 0], 8: ['JAL', 1, 0, 0, 0, 'PC+1', 0, 1, 0], 9: ['JR', 0, 0, 0, 0, '—', 0, 2, 0], 10: ['系统', 0, 0, 0, 0, '—', 0, 0, 0], 11: ['浮点', 1, 0, 0, 0, '浮点', 0, 0, 0]};
dev('#dpFig', fig => {
  const svg = $('#dpSvg'), sigs = $('.sigs', fig), say = $('.say', fig);
  const B = {pc: [20, 125, 50, 40, 'PC'], im: [95, 105, 90, 80, '指令存储器'], add: [95, 15, 90, 40, '下一条地址'], rf: [225, 95, 100, 100, '寄存器堆'], ext: [225, 225, 100, 34, '立即数扩展'], mux: [360, 150, 26, 60, '选'], alu: [415, 110, 70, 90, 'ALU'], dm: [520, 110, 95, 80, '数据存储器'], wb: [650, 115, 26, 90, '选']};
  const W = {pcim: 'M70 145 H95', pcadd: 'M45 125 V35 H95', addpc: 'M185 35 H205 V5 H10 V145 H20', imrf: 'M185 140 H225', imext: 'M200 140 V242 H225', rfalu: 'M325 125 H415', rfmux: 'M325 165 H360', extmux: 'M325 242 H345 V195 H360', muxalu: 'M386 180 H415', aludm: 'M485 150 H520', aluwb: 'M485 175 H500 V215 H640 V185 H650', dmwb: 'M615 150 H650', wbrf: 'M676 160 H700 V282 H210 V185 H225', imadd: 'M140 105 V55'};
  let prog, cpu, n = 0;
  const box = (k, on) => { const b = B[k]; return '<rect class="bx' + (on ? ' on' : '') + '" x="' + b[0] + '" y="' + b[1] + '" width="' + b[2] + '" height="' + b[3] + '" rx="5"/>' + txt(b[0] + b[2] / 2, b[1] + b[3] / 2 + 4, b[4], {s: b[2] < 40 ? 11 : 12}); };
  function draw(op){
    const c = op === undefined ? null : XCTRL[op];
    const u = new Set(), w = new Set();
    if (c) {
      ['pc', 'im', 'add'].forEach(x => u.add(x)); w.add('pcim'); w.add('pcadd'); w.add('addpc');
      const usesRF = op !== 5 && op !== 8 && op !== 10 && op !== 7;
      if (usesRF) { u.add('rf'); w.add('imrf'); }
      if (c[2] || op === 5 || op === 6) { u.add('ext'); w.add('imext'); }
      if ([0, 1, 2, 3, 4, 11].includes(op)) { u.add('alu'); u.add('mux'); w.add('rfalu'); w.add('muxalu'); w.add(c[2] ? 'extmux' : 'rfmux'); }
      if (op === 3 || op === 4) { u.add('dm'); w.add('aludm'); }
      if (c[1]) { u.add('wb'); w.add('wbrf'); w.add(op === 3 ? 'dmwb' : 'aluwb'); }
      if (op === 7 || op === 8) w.add('imadd');
    }
    svg.innerHTML = Object.keys(W).map(k => '<path class="w' + (w.has(k) ? ' on' : '') + '" d="' + W[k] + '"/>').join('') + Object.keys(B).map(k => box(k, u.has(k))).join('');
    const names = ['写寄存器', '第二个数用立即数', '读内存', '写内存', '写回选：' + (c ? c[5] : '—'), '条件分支', '跳转', '改标志'];
    sigs.innerHTML = names.map((t, i) => '<span class="' + (c && (i === 4 ? c[5] !== '—' : c[i + 1]) ? 'on' : '') + '">' + t + (c && i !== 4 && typeof c[i + 1] === 'number' ? ' = ' + c[i + 1] : '') + '</span>').join('');
  }
  function reset(){ prog = xcAsm(P_SUM); cpu = xcNew(prog); n = 0; draw(); say.textContent = '求和程序装好了。点“下一条”。'; }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 're' || !cpu.run) return reset();
    const s = xcStep(cpu); n++; draw(s.op);
    say.innerHTML = '第 ' + n + ' 拍：<b>' + xcDis(s.w, s.pc) + '</b>（' + XCTRL[s.op][0] + '）。' + (cpu.run ? '' : '停机了，求和的结果 ' + xcOut(cpu) + ' 已经打印。单周期：一条指令一拍。');
  });
  reset();
});
