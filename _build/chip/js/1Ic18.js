/* ---------- 第十八章：状态机一拍一拍 ---------- */
dev('#fsmFig', fig => {
  const box = $('.fsm', fig), regs = $('#fsmR'), say = $('.say', fig);
  let pi = 0, c, last = null, start = 0, kind = '';
  btnRow($('[data-m]', fig), ['求和', '阶乘'], 0, i => { pi = i; reset(); });
  function reset(){ c = xcMulti(xcAsm(XPROGS[pi][1])); last = null; start = 0; draw(); say.textContent = '在 IF 状态，等着第一拍。'; }
  function draw(){
    box.innerHTML = '<div class="sigs">' + Object.keys(XSTATES).map(s => '<span class="' + (s === c.state ? 'on' : '') + '">' + s + '</span>').join('') + '</div>';
    regs.innerHTML = [['PC', h16(c.pc)], ['IR', h16(c.IR)], ['A', s16(c.A)], ['B', s16(c.B)], ['Y', s16(c.Y)], ['MDR', s16(c.MDR)], ['CNT', c.CNT]].concat([1, 2, 3, 4, 5, 6, 7].map(i => ['r' + i, s16(c.r[i])])).map(x => '<div><i>' + x[0] + '</i><b>' + x[1] + '</b></div>').join('');
  }
  function tick(){
    if (!c.run) return false;
    if (c.state === 'IF') { start = c.cycles; kind = xcDis(c.mem[c.pc], c.pc); }
    last = c.tick();
    return true;
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x;
    if (x === 're') return reset();
    if (x === 'tick') { if (tick()) say.innerHTML = '第 ' + c.cycles + ' 拍，状态 <b>' + last.st + '</b>：' + last.ops.join('，') + '。下一拍去 ' + c.state + '。'; }
    if (x === 'inst') { do { if (!tick()) break; } while (c.state !== 'IF' && c.run); say.innerHTML = '<b>' + kind + '</b> 用了 ' + (c.cycles - start) + ' 拍。到现在 ' + c.count + ' 条、' + c.cycles + ' 拍。'; }
    if (x === 'all') { while (tick()); say.textContent = '跑完了：输出 ' + xcOut(c) + '；' + c.count + ' 条指令、' + c.cycles + ' 拍，CPI = ' + (c.cycles / c.count).toFixed(2) + '。'; }
    if (!c.run && x !== 'all') say.innerHTML += ' 停机了。';
    draw();
  });
  reset();
});
