/* ---------- 第十六章：小芯模拟器 ---------- */
dev('#simFig', fig => {
  const src = $('#smSrc'), lst = $('#smLst'), regsEl = $('#smRegs'), fl = $('#smF'), out = $('#smOut'), say = $('.say', fig);
  let prog = null, cpu = null, rows = [];
  btnRow($('[data-m]', fig), XPROGS.map(x => x[0]), 0, i => { src.value = XPROGS[i][1]; build(); });
  function build(){
    try { prog = xcAsm(src.value); } catch (e) { prog = null; cpu = null; lst.innerHTML = ''; say.innerHTML = '<span style="color:var(--red)">汇编出错：' + esc(e.message) + '</span>'; return; }
    rows = prog.list; cpu = xcNew(prog);
    lst.innerHTML = rows.map(r => '<div data-pc="' + r[0] + '"><i>' + h16(r[0]) + '</i>  ' + pad(r[1].slice(0, 2).map(h16).join(' '), 9, ' ').replace(/^ +/, s => s) + '  ' + esc(r[2]) + '</div>').join('');
    say.textContent = '汇编好了：' + Object.keys(prog.mem).length + ' 个字。点“一条”或“跑完”。'; draw();
  }
  function draw(){
    if (!cpu) return;
    regsEl.innerHTML = cpu.r.map((v, i) => '<div><i>r' + i + '</i><b>' + s16(v) + '</b></div>').join('') + '<div><i>PC</i><b>' + h16(cpu.pc) + '</b></div>';
    fl.innerHTML = ['N', 'Z', 'C', 'V'].map(k => '<span class="lamp' + (cpu.f[k] ? ' on' : '') + '"><i>' + k + '</i></span>').join('');
    out.textContent = '输出：' + (xcOut(cpu) || '（还没有）');
    $$('div', lst).forEach(d => { const a = +d.dataset.pc, r = rows.find(x => x[0] === a); d.classList.toggle('cur', !!r && cpu.run && cpu.pc >= a && cpu.pc < a + Math.max(1, r[1].length)); });
    const c = $('.cur', lst); if (c) { const top = c.offsetTop - lst.offsetTop; if (top < lst.scrollTop || top > lst.scrollTop + lst.clientHeight - 20) lst.scrollTop = top - 40; }
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    const x = b.dataset.x;
    if (x === 'asm' || x === 'reset' || !cpu) { build(); if (x === 'asm' || x === 'reset') return; }
    if (!cpu) return;
    if (x === 'step' && cpu.run) { const s = xcStep(cpu); say.textContent = '做了 ' + h16(s.pc) + ' 处的 ' + xcDis(s.w, s.pc) + '。已经走了 ' + cpu.count + ' 条。' + (cpu.run ? '' : ' 停机了。'); }
    if (x === 'run') { let n = 100000; while (cpu.run && n-- > 0) xcStep(cpu); say.textContent = (cpu.run ? '跑了十万条还没停，可能是死循环。' : '停机了。') + '一共 ' + cpu.count + ' 条：' + Object.entries(cpu.mix).sort((a, b) => b[1] - a[1]).map(k => k[0] + ' ' + k[1]).join('，') + '。' + (cpu.err ? ' ' + cpu.err : ''); }
    draw();
  });
  src.value = P_SUM; build();
});
