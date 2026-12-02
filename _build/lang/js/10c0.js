/* ---------- 第零章：笔译还是同声传译；人肉编译 ---------- */
dev('#ciFig', fig => {
  const box = $('[data-k="bars"]', fig), say = $('.say', fig);
  slider('ciN', v => v + ' 次', n => {
    const comp = 10 + n * 1, intr = n * 4, mx = Math.max(comp, intr, 1);
    box.innerHTML = '<div><span>编译（笔译）</span><i style="width:' + (comp / mx * 100) + '%"></i><b>' + comp + ' 份</b></div>' +
      '<div><span>解释（同传）</span><i class="t" style="width:' + (intr / mx * 100) + '%"></i><b>' + intr + ' 份</b></div>';
    say.textContent = n < 4 ? '只跑 ' + n + ' 次，解释更省事：不用先花 10 份时间翻译。' : n === 4 ? '跑 4 次以后，两种做法差不多。' : '跑 ' + n + ' 次，编译划算多了：翻译的 10 份时间只花了一次。真实的电脑里，一个程序常常要跑成千上万次。';
  });
});
dev('#handFig', fig => {
  const SRC = ['start:  LLI r1, 2          ; r1 = 2', '        LLI r2, 3          ; r2 = 3', '        ADD r1, r1, r2     ; r1 = 2 + 3', '        LLI r2, 4          ; r2 = 4', '        MUL r1, r1, r2     ; r1 = (2 + 3) * 4',
    '        SET r3, x          ; r3 = x 的地址', '        SW  r1, 0(r3)      ; x = r1', '        LW  r1, 0(r3)      ; 读回 x', '        SET r3, 0xFFF0     ; r3 = 打印口的地址', '        SW  r1, 0(r3)      ; print(x)', '        HALT', 'x:      .word 0'].join('\n');
  const P = xxAssemble(SRC), code = $('[data-k="code"]', fig), regs = $('[data-k="regs"]', fig), say = $('.say', fig);
  let m, prev;
  const reset = () => { m = xxMachine(P, 0); prev = null; draw(); };
  const draw = () => {
    const cur = P.where[m.pc];
    code.innerHTML = P.items.map(it => '<div' + (!m.halted && it === cur ? ' class="hi"' : '') + '><span class="a">' + it.pc.toString(16).toUpperCase().padStart(4, '0') + '  </span>' + esc(it.raw.trim().replace(/^(\w+:)\s*/, '$1 ')).replace(/(;.*)$/, '<span class="c">$1</span>') + '</div>').join('');
    const xv = m.mem[P.labels.x];
    const cells = [['r1', m.r[1]], ['r2', m.r[2]], ['r3', '0x' + m.r[3].toString(16).toUpperCase()], ['内存 x', xv], ['打印', m.out.trim() || '—'], ['走了', m.steps + ' 条']];
    regs.innerHTML = cells.map((c, i) => '<span class="' + (prev && prev[i] !== String(c[1]) && i < 5 ? 'ch' : '') + '">' + c[0] + ' = <b>' + c[1] + '</b></span>').join('');
    prev = cells.map(c => String(c[1]));
    say.textContent = m.halted ? '停下了。小芯打出了 ' + m.out.trim() + '。注意 SET 一条汇编占两个字（两条机器指令）。' : '下一条：' + (cur ? cur.l : '');
  };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'reset') return reset();
    if (b.dataset.x === 'step' && !m.halted) { const it = P.where[m.pc]; const end = it.pc + it.words.length; while (!m.halted && m.pc < end && m.pc >= it.pc) xxStep(m); }
    if (b.dataset.x === 'run') xxRun(m);
    draw(); });
  reset();
});
