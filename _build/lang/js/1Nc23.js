/* ---------- 第二十三章：给冲突图涂色；寄存器前后 ---------- */
dev('#colorFig', fig => {
  const sel = $('select', fig), svg = $('svg', fig), say = $('.say', fig);
  const COL = ['var(--l2)', 'var(--l1)', 'var(--gold)'], NAMES = ['r1', 'r2', 'r3', '内存'];
  let G, pos, col;
  const reset = () => { G = LANG4.graphs[sel.value]; col = {}; const n = G.nodes.length;
    pos = {}; G.nodes.forEach((v, i) => { const a = -Math.PI / 2 + 2 * Math.PI * i / n; pos[v] = [260 + 190 * Math.cos(a), 180 + 145 * Math.sin(a)]; }); draw(); };
  const draw = () => {
    let h = '';
    const bad = new Set();
    G.edges.forEach(([a, b]) => { const same = col[a] !== undefined && col[a] === col[b] && col[a] < 3; if (same) { bad.add(a); bad.add(b); }
      h += '<line x1="' + pos[a][0] + '" y1="' + pos[a][1] + '" x2="' + pos[b][0] + '" y2="' + pos[b][1] + '" stroke="' + (same ? 'var(--red)' : 'var(--ink-3)') + '" stroke-width="' + (same ? 3 : 1.4) + '"/>'; });
    G.nodes.forEach(v => { const c = col[v], [x, y] = pos[v];
      h += '<circle data-v="' + v + '" cx="' + x + '" cy="' + y + '" r="22" fill="' + (c === undefined ? 'var(--card)' : c === 3 ? 'var(--paper-2)' : COL[c]) + '" stroke="' + (bad.has(v) ? 'var(--red)' : 'var(--main)') + '" stroke-width="' + (bad.has(v) ? 3 : 1.6) + '" stroke-dasharray="' + (c === 3 ? '4 3' : '') + '" style="cursor:pointer"/>';
      h += txt(x, y + 1, esc(v), {s: 12, w: true, halo: false, c: c !== undefined && c < 3 ? 'var(--paper)' : 'var(--ink)'}) + txt(x, y + 15, (c === undefined ? '' : NAMES[c]) + '（' + G.cost[v] + '）', {s: 9.5, halo: false, c: c !== undefined && c < 3 ? 'var(--paper)' : 'var(--ink-3)'}); });
    svg.innerHTML = h;
    const done = G.nodes.filter(v => col[v] !== undefined).length, mem = G.nodes.filter(v => col[v] === 3);
    say.textContent = bad.size ? '有连着线的两个点颜色一样（红线），不行。' : done < G.nodes.length ? '涂了 ' + done + ' / ' + G.nodes.length + ' 个。' : '涂完了，没有冲突！放进内存的 ' + mem.length + ' 个' + (mem.length ? '（' + mem.join('、') + '，代价合计 ' + mem.reduce((s, v) => s + G.cost[v], 0) + '）' : '') + '。主线的答案放进内存 ' + G.spilled.length + ' 个。';
  };
  svg.addEventListener('click', e => { const c = e.target.closest('[data-v]'); if (!c) return; const v = c.dataset.v; col[v] = col[v] === undefined ? 0 : (col[v] + 1) % 4; draw(); });
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'clear') { col = {}; draw(); return; }
    col = {}; G.nodes.forEach(v => { col[v] = G.reg[v] ? +G.reg[v][1] - 1 : 3; }); draw();
    say.textContent = '主线的分配：' + (Object.entries(G.reg).map(([v, r]) => v + '→' + r).join('，') || '没有放进寄存器的') + '；放进内存：' + (G.spilled.join('、') || '没有') + '。' + (G.pre.length ? '其中 ' + G.pre.join('、') + ' 是因为要跨过函数调用，放寄存器每次都得 PUSH、POP，不如直接放内存。' : '') + '同一个函数用线性扫描会溢出 ' + G.linear + ' 个。'; });
  sel.addEventListener('change', reset);
  reset();
});
dev('#regFig', fig => {
  const F = LANG4.fibasm, A = $('[data-k="a"]', fig), B = $('[data-k="b"]', fig), tb = $('[data-k="tbl"]', fig), say = $('.say', fig);
  const show = L => L.map(l => '<div>' + esc(l).replace(/(;.*)$/, '<span class="c">$1</span>').replace(/^([\w.$]+:)/, '<span class="lb">$1</span>') + '</div>').join('');
  A.innerHTML = show(F.before); B.innerHTML = show(F.after);
  const names = ['SAMPLE', 'PRIMES', 'IFWHILE', 'LOOP21', 'FLOW20'];
  tb.innerHTML = '<table class="gtab"><tr><th></th><th>第 17 步</th><th>第 21 步</th><th>第 23 步</th><th>剩下</th></tr>' + names.map(n => { const b = LANG4.bench[n]; return '<tr><th>' + n + '</th><td>' + b['17'].steps + '</td><td>' + b['21'].steps + '</td><td>' + b['23'].steps + '</td><td>' + Math.round(b['23'].steps / b['17'].steps * 100) + '%</td></tr>'; }).join('') + '</table>';
  const lw = L => L.filter(l => /^\s+(LW|SW)\b/.test(l)).length;
  say.textContent = 'fib 里读写内存的指令从 ' + lw(F.before) + ' 条降到 ' + lw(F.after) + ' 条。循环多的程序（PRIMES、LOOP21）效果最明显；SAMPLE 的时间多花在调用上，寄存器帮得不多。';
});
