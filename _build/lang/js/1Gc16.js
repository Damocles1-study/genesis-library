/* ---------- 第十六章：栈帧一层一层；调用约定排排队 ---------- */
dev('#frameFig', fig => {
  const P = LANG3.progs.FIB3, pr = xxAssemble(P.asm);
  const regs = $('[data-k="regs"]', fig), codeB = $('[data-k="code"]', fig), stackB = $('[data-k="stack"]', fig), say = $('.say', fig);
  const funs = Object.entries(pr.labels).filter(([n]) => /^f_[A-Za-z_]+$/.test(n)).map(([n, a]) => [n.slice(2), a]).sort((x, y) => x[1] - y[1]);
  const owner = a => { let r = '?'; funs.forEach(([n, x]) => { if (x <= a) r = n; }); return a >= (pr.labels.__puts || 1e9) ? '运行时' : r; };
  const hx = v => v.toString(16).toUpperCase().padStart(4, '0');
  let m, prevSP;
  const reset = () => { m = xxMachine(pr, pr.labels.start); prevSP = m.r[6]; draw('从 start 开始。栈指针 r6 = F000，栈是空的。'); };
  const draw = msg => {
    const cur = pr.where[m.pc];
    const lines = P.asm.split('\n');
    codeB.innerHTML = lines.map((l, i) => '<div' + (cur && !m.halted && cur.ln === i ? ' class="hi" data-cur="1"' : '') + '>' + esc(l).replace(/(;.*)$/, '<span class="c">$1</span>').replace(/^([\w.$]+:)/, '<span class="lb">$1</span>') + '</div>').join('');
    const c = $('[data-cur]', codeB); if (c) codeB.scrollTop = c.offsetTop - codeB.offsetTop - 80;
    regs.innerHTML = [['pc', hx(m.pc) + '（' + owner(m.pc) + '）'], ['r1', xxS(m.r[1])], ['r5 fp', hx(m.r[5])], ['r6 sp', hx(m.r[6])], ['r7 lr', hx(m.r[7])], ['已打印', m.out.trim() || '—'], ['执行了', m.steps + ' 条']].map(x => '<span>' + x[0] + ' = <b>' + esc(String(x[1])) + '</b></span>').join('');
    // 沿着帧指针链给栈上的格子做注释
    const note = {}, who = {};
    let fp = m.r[5], fn = owner(m.pc), guard = 0;
    while (fp && fp < 0xF000 && guard++ < 50) {
      const fr = P.frames[fn]; if (!fr) break;
      note[fp] = '旧的 fp'; note[fp + 1] = '返回地址 → 回到 ' + owner(m.mem[fp + 1]);
      fr.forEach(([n, o]) => { note[fp + o] = (o > 0 ? '参数 ' : '') + n; });
      for (let a = fp - P.fsize[fn]; a <= fp + 1 + fr.filter(([n, o]) => o > 0).length; a++) who[a] = fn + ' 的桌子（fp = ' + hx(fp) + '）';
      fn = owner(m.mem[fp + 1]); fp = m.mem[fp];
    }
    let h = '', last = '';
    for (let a = m.r[6]; a < 0xF000; a++) { if (who[a] !== last) { last = who[a]; h += '<div class="lb">' + esc(who[a] || '（压进去的参数 / 还没归属）') + '</div>'; }
      const v = /fp|返回/.test(note[a] || '') ? hx(m.mem[a]) : String(xxS(m.mem[a]));
      h += '<div><span class="a">' + hx(a) + '  </span>' + v.padStart(6) + '  <span class="c">' + esc(note[a] || '') + '</span></div>'; }
    stackB.innerHTML = h || '<div class="c">（栈是空的）</div>';
    say.textContent = msg;
  };
  const step = () => { const w = m.mem[m.pc], op = w >> 12; xxStep(m); return op; };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'reset') return reset();
    if (m.halted) return draw('程序已经停了，打出 ' + m.out.trim() + '。');
    if (b.dataset.x === 'step') { const it = pr.where[m.pc]; step(); return draw('执行了：' + (it ? it.l : '')); }
    let n = 0, op; do { op = step(); n++; } while (!m.halted && op !== 8 && !(op === 9) && n < 5000);
    draw(op === 8 ? '刚刚 CALL 进了 ' + owner(m.pc) + '（走了 ' + n + ' 条）。返回地址在 r7 里，它马上会被 PUSH 到新桌子上。' : op === 9 ? '刚刚 RET 回到了 ' + owner(m.pc) + '（走了 ' + n + ' 条）。被调用者的桌子已经撤掉，结果在 r1 = ' + xxS(m.r[1]) + '。' : '停机了。');
  });
  reset();
});
dev('#ccFig', fig => {
  const S = [['调用者：把参数从最后一个到第一个 PUSH 进栈', '参数要先准备好，被调用者一开始就要用。'],
    ['调用者：CALL f（返回地址自动放进 r7）', '参数压好了才能跳过去。'],
    ['被调用者：PUSH r7，存好返回地址', '一进来先存 r7，不然它再调用别人时会把 r7 盖掉。'],
    ['被调用者：PUSH r5，存好调用者的帧指针', '存好旧的 fp，才能改 r5。'],
    ['被调用者：MOV r5, r6，再把 r6 往下挪出局部变量的地方', '新桌子在旧的 fp 和返回地址的下面。'],
    ['被调用者：干活，把结果放进 r1', '桌子摆好了才能用局部变量。'],
    ['被调用者：MOV r6, r5；POP r5；POP r7；RET', '撤桌子的顺序和摆桌子正好相反。'],
    ['调用者：ADDI r6, r6, n 弹掉参数，从 r1 拿结果', '回到调用者以后，参数已经没用了。']];
  const ops = $('[data-k="ops"]', fig), done = $('[data-k="done"]', fig), say = $('.say', fig);
  let order, k;
  const reset = () => { order = S.map((_, i) => i); for (let i = order.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; } k = 0; draw(); say.textContent = '先点第一步。'; };
  const draw = () => { ops.innerHTML = order.filter(i => i >= k).map(i => '<button class="btn" data-s="' + i + '">' + esc(S[i][0]) + '</button>').join('') + (k === S.length ? '<button class="btn" data-x="again">再来一次</button>' : '');
    done.innerHTML = S.slice(0, k).map((s, i) => '<div>' + (i + 1) + '. ' + esc(s[0]) + '</div>').join('') || '<div class="c">（还没有）</div>'; };
  fig.addEventListener('click', e => { if (e.target.closest('[data-x="again"]')) return reset(); const b = e.target.closest('[data-s]'); if (!b) return;
    const i = +b.dataset.s; if (i === k) { k++; say.textContent = k === S.length ? '全对！这就是小芯的一次完整的调用。' : '对。' + S[i][1]; } else say.innerHTML = '<span class="err">还不是这一步。</span>' + esc(S[k][1]); draw(); });
  reset();
});
