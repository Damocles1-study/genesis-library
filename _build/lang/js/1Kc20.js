/* ---------- 第二十章：一轮一轮地传；三种分析的样子 ---------- */
function dfSolve(F, kind){
  const B = F.blocks, fwd = kind !== 'live';
  const defsOf = {}; B.forEach(b => b.ins.forEach((x, i) => x.d.forEach(v => (defsOf[v] = defsOf[v] || []).push(v + '@B' + b.k + '.' + i))));
  const allE = new Set(); B.forEach(b => b.ins.forEach(x => { if (x.e) allE.add(x.e[1] + ' ' + x.e[0] + ' ' + x.e[2]); }));
  const transfer = (b, inp) => { let cur = new Set(inp);
    if (kind === 'live') { for (let i = b.ins.length - 1; i >= 0; i--) { const x = b.ins[i]; x.d.forEach(v => cur.delete(v)); x.u.forEach(v => cur.add(v)); } return cur; }
    b.ins.forEach((x, i) => {
      if (kind === 'reach') x.d.forEach(v => { cur = new Set([...cur].filter(t => !t.startsWith(v + '@'))); cur.add(v + '@B' + b.k + '.' + i); });
      else { if (x.e) { const key = x.e[1] + ' ' + x.e[0] + ' ' + x.e[2]; if (!x.e.slice(1).includes(x.s.split(' = ')[0])) cur.add(key); }
        const d = x.s.includes(' = ') && !x.s.startsWith('if') ? x.s.split(' = ')[0] : null; if (d) cur = new Set([...cur].filter(e => !e.split(' ').filter((_, k) => k !== 1).includes(d))); } });
    return cur; };
  const init = kind === 'avail' ? allE : new Set();
  const entry = kind === 'reach' ? new Set(F.params.map(p => p + '@入口')) : new Set();
  const IN = {}, OUT = {}; B.forEach(b => { IN[b.k] = new Set(init); OUT[b.k] = new Set(init); });
  const hist = [{IN: JSON.parse(JSON.stringify(Object.fromEntries(B.map(b => [b.k, [...IN[b.k]]])))), OUT: Object.fromEntries(B.map(b => [b.k, [...OUT[b.k]]])), changed: []}];
  const meet = xs => { if (!xs.length) return new Set(); if (kind === 'avail') return new Set([...xs[0]].filter(e => xs.every(s => s.has(e)))); return new Set(xs.flatMap(s => [...s])); };
  const eq = (a, b) => a.size === b.size && [...a].every(x => b.has(x));
  let changed = true, rounds = 0;
  while (changed && rounds < 20) { changed = false; rounds++; const ch = [];
    (fwd ? B : B.slice().reverse()).forEach(b => {
      if (fwd) { const i = b.pred.length ? meet(b.pred.map(p => OUT[p])) : new Set(entry); const o = transfer(b, i); if (!eq(i, IN[b.k]) || !eq(o, OUT[b.k])) { IN[b.k] = i; OUT[b.k] = o; changed = true; ch.push(b.k); } }
      else { const o = b.succ.length ? meet(b.succ.map(s => IN[s])) : new Set(entry); const i = transfer(b, o); if (!eq(i, IN[b.k]) || !eq(o, OUT[b.k])) { IN[b.k] = i; OUT[b.k] = o; changed = true; ch.push(b.k); } } });
    hist.push({IN: Object.fromEntries(B.map(b => [b.k, [...IN[b.k]]])), OUT: Object.fromEntries(B.map(b => [b.k, [...OUT[b.k]]])), changed: ch}); }
  return {hist, rounds};
}
dev('#flowFig', fig => {
  const F = LANG3.flow, sel = $('select', fig), srcB = $('[data-k="src"]', fig), svg = $('svg', fig), say = $('.say', fig);
  srcB.innerHTML = daoHighlight(F.src);
  let R, k;
  const fmt = a => '{' + a.slice().sort().map(x => x.replace(/@B(\d+)\.(\d+)/, '@B$1')).join(', ') + '}';
  const reset = () => { R = dfSolve(F, sel.value); k = 0; draw(); };
  const draw = () => {
    const H = R.hist[k];
    const blocks = F.blocks.map(b => ({k: b.k, label: b.label, code: b.ins.map(x => x.s).concat(['IN  = ' + fmt(H.IN[b.k]), 'OUT = ' + fmt(H.OUT[b.k])]), succ: b.succ}));
    cfgSvg(svg, blocks, {hi: b => H.changed.includes(b.k)});
    const last = k === R.hist.length - 1;
    say.textContent = k === 0 ? '初值：' + (sel.value === 'avail' ? '可用表达式是“一定”类的问题，每块先猜“所有算式都可用”（全集），再往下收。' : '每块先猜空集。') + '点“再传一轮”。'
      : '第 ' + k + ' 轮：' + (H.changed.length ? '这一轮 B' + H.changed.join('、B') + ' 变了（高亮）。' : '这一轮谁也没变：到了不动点，停。') + (last ? '一共 ' + R.rounds + ' 轮。' : '');
  };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; k = b.dataset.x === 'reset' ? 0 : Math.min(R.hist.length - 1, k + 1); draw(); });
  sel.addEventListener('change', reset);
  reset();
});
dev('#dfQuizFig', fig => {
  const box = $('[data-k="tbl"]', fig), say = $('.say', fig);
  const A = [['活跃变量', ['倒着', '并', '空集']], ['到达定值', ['顺着', '并', '空集']], ['可用表达式', ['顺着', '交', '全集']]];
  const Q = [['往哪个方向传', ['顺着', '倒着']], ['几条路汇到一起时', ['并', '交']], ['开始时每块猜', ['空集', '全集']]];
  box.innerHTML = '<div class="tbl"><table class="t"><tr><th></th>' + Q.map(q => '<th>' + q[0] + '</th>').join('') + '</tr>' + A.map((a, i) => '<tr><td>' + a[0] + '</td>' + Q.map((q, j) => '<td><select data-i="' + i + '" data-j="' + j + '"><option value="">？</option>' + q[1].map(o => '<option>' + o + '</option>').join('') + '</select></td>').join('') + '</tr>').join('') + '</table></div>';
  const check = () => { let ok = 0, n = 0, msg = [];
    $$('select', box).forEach(s => { const i = +s.dataset.i, j = +s.dataset.j; if (!s.value) return; n++; const right = s.value === A[i][1][j]; s.style.color = right ? 'var(--l1)' : 'var(--red)'; if (right) ok++; else msg.push(A[i][0] + '：' + Q[j][0] + '应该是“' + A[i][1][j] + '”'); });
    say.textContent = n ? '选了 ' + n + ' 格，对了 ' + ok + ' 格。' + (msg.length ? msg[0] + '。' : ok === 9 ? '全对！记住：“可能”的问题用并、从空集长大；“一定”的问题用交、从全集往下收。' : '') : '每格选一个。'; };
  box.addEventListener('change', check); check();
});
