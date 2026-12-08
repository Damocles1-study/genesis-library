/* ---------- 第二十一章 · 事务和调度 ---------- */
/* 调度工具（和主线第 21 步同规则），后面几章也用 */
function txnParse(text){
  const out = [];
  for (const tok of text.trim().split(/\s+/)) {
    if (!tok) continue;
    const m = tok.match(/^([RWCA])(\d+)(?:\((\w+)\))?$/i);
    if (!m) throw new Error('看不懂“' + tok + '”');
    const a = m[1].toUpperCase();
    if ((a === 'R' || a === 'W') && !m[3]) throw new Error('“' + tok + '”少了括号里的数据项');
    out.push([+m[2], a, m[3] || null]);
  }
  return out;
}
function txnText(s){ return s.map(([t, a, x]) => a + t + (x ? '(' + x + ')' : '')).join(' '); }
function txnIds(s){ return [...new Set(s.map(o => o[0]))].sort((a, b) => a - b); }
function txnEdges(s){
  const E = new Map();
  s.forEach(([ti, ai, xi], i) => s.slice(i + 1).forEach(([tj, aj, xj]) => {
    if (ti !== tj && xi && xi === xj && (ai === 'W' || aj === 'W') && 'RW'.includes(ai) && 'RW'.includes(aj)) {
      const k = ti + '>' + tj;
      if (!E.has(k)) E.set(k, ai + ti + '(' + xi + ') 在 ' + aj + tj + '(' + xj + ') 前面');
    }
  }));
  return E;
}
function txnCycle(nodes, E){
  const nxt = {}; nodes.forEach(n => nxt[n] = []);
  for (const k of E.keys()) { const [a, b] = k.split('>').map(Number); nxt[a].push(b); }
  const color = {}, st = [];
  const dfs = u => { color[u] = 1; st.push(u); for (const v of nxt[u].sort((a, b) => a - b)) { if (color[v] === 1) return st.slice(st.indexOf(v)).concat([v]); if (!color[v]) { const c = dfs(v); if (c) return c; } } color[u] = 2; st.pop(); return null; };
  for (const n of nodes) if (!color[n]) { const c = dfs(n); if (c) return c; }
  return null;
}
function txnTopo(nodes, E){
  const ind = {}; nodes.forEach(n => ind[n] = 0);
  const es = [...E.keys()].map(k => k.split('>').map(Number));
  es.forEach(([a, b]) => ind[b]++);
  const ready = nodes.filter(n => !ind[n]), out = [];
  while (ready.length) { ready.sort((a, b) => a - b); const u = ready.shift(); out.push(u); es.forEach(([a, b]) => { if (a === u && --ind[b] === 0) ready.push(b); }); }
  return out;
}
function txnReadsFrom(s){ const last = {}, rf = []; s.forEach(([t, a, x]) => { if (a === 'R') rf.push(t + ':' + x + ':' + (last[x] || 0)); else if (a === 'W') last[x] = t; }); return [rf.sort().join(','), JSON.stringify(Object.keys(last).sort().map(k => [k, last[k]]))]; }
function txnView(s){
  const ids = txnIds(s), [rf, fin] = txnReadsFrom(s);
  const perm = (a) => a.length <= 1 ? [a] : a.flatMap((x, i) => perm(a.slice(0, i).concat(a.slice(i + 1))).map(p => [x].concat(p)));
  for (const order of perm(ids)) { const ser = order.flatMap(t => s.filter(o => o[0] === t)); const [rf2, fin2] = txnReadsFrom(ser); if (rf === rf2 && fin === fin2) return order; }
  return null;
}
function txnRecov(s){
  const end = {}; s.forEach(([t, a], i) => { if (a === 'C' || a === 'A') end[t] = i; });
  const lastw = {}; let rec = true, casc = true, strict = true;
  s.forEach(([t, a, x], i) => {
    if ((a === 'R' || a === 'W') && lastw[x]) {
      const w = lastw[x];
      if (w !== t && (end[w] === undefined || end[w] > i)) {
        strict = false;
        if (a === 'R') { casc = false; if ((end[t] !== undefined && (end[w] === undefined || end[t] < end[w])) ) rec = false; }
      }
    }
    if (a === 'W') lastw[x] = t;
  });
  return strict ? '严格' : casc ? '无级联' : rec ? '可恢复' : '不可恢复';
}
/* 画事务之间的箭头：nodes 按圆周摆，双向的边弯开 */
function txnGraph(nodes, E, o){
  o = o || {}; const W = o.W || 360, H = o.H || 120, id = o.id || 'tg', hi = o.hi || new Set();
  const n = nodes.length, pos = {};
  nodes.forEach((t, i) => {
    if (n <= 2) pos[t] = [W / 2 + (i - (n - 1) / 2) * 180, H / 2];
    else { const ang = -Math.PI / 2 + i * 2 * Math.PI / n + (n === 4 ? Math.PI / 4 : 0); pos[t] = [W / 2 + Math.cos(ang) * (H / 2 - 30) * 1.25, H / 2 + Math.sin(ang) * (H / 2 - 30)]; }
  });
  let s = '<defs><marker id="' + id + 'A" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ink-2)"/></marker>' +
    '<marker id="' + id + 'B" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--red)"/></marker></defs>';
  for (const k of E.keys()) {
    const [a, b] = k.split('>').map(Number), [x1, y1] = pos[a], [x2, y2] = pos[b];
    const dx = x2 - x1, dy = y2 - y1, L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L, r = 20;
    const both = E.has(b + '>' + a), off = both ? 16 : 0, px = -uy * off, py = ux * off;
    const sx = x1 + ux * r + px, sy = y1 + uy * r + py, ex = x2 - ux * (r + 2) + px, ey = y2 - uy * (r + 2) + py;
    const red = hi.has(k);
    s += '<path d="M' + sx.toFixed(1) + ' ' + sy.toFixed(1) + ' Q' + ((sx + ex) / 2 + px).toFixed(1) + ' ' + ((sy + ey) / 2 + py).toFixed(1) + ' ' + ex.toFixed(1) + ' ' + ey.toFixed(1) + '" fill="none" stroke="' + (red ? 'var(--red)' : 'var(--ink-2)') + '" stroke-width="' + (red ? 2.2 : 1.5) + '" marker-end="url(#' + id + (red ? 'B' : 'A') + ')"/>';
  }
  nodes.forEach(t => { const [x, y] = pos[t]; s += '<circle cx="' + x + '" cy="' + y + '" r="19" fill="var(--card)" stroke="var(--main)" stroke-width="2"/>' + txt(x, y + 5, 'T' + t, {s: 15, w: 1, c: 'var(--main)'}); });
  if (o.label) nodes.forEach(t => { const [x, y] = pos[t]; s += txt(x, y + 36, o.label[t] || '', {s: 12, c: 'var(--ink-2)'}); });
  return s;
}
function cycleEdges(c){ const h = new Set(); if (c) for (let i = 0; i + 1 < c.length; i++) h.add(c[i] + '>' + c[i + 1]); return h; }

dev('#schedFig', box => {
  const T1 = [[1, 'R', 'A'], [1, 'W', 'A'], [1, 'R', 'B'], [1, 'W', 'B']], T2 = [[2, 'R', 'B'], [2, 'W', 'B']];
  const all = [];
  for (let i = 0; i < 6; i++) for (let j = i + 1; j < 6; j++) {          // T2 的两个动作放在第 i、j 个位置
    const s = []; let a = 0;
    for (let k = 0; k < 6; k++) s.push(k === i ? T2[0] : k === j ? T2[1] : T1[a++]);
    all.push(s);
  }
  const run = s => {   // 真的算一遍
    const db = {A: 12, B: 30}, L = {1: {}, 2: {}}, pc = {1: 0, 2: 0};
    const f = {1: [null, l => l.A - 5, null, l => l.B + 5], 2: [null, l => l.B - 3]};
    s.forEach(([t, a, x]) => { const st = f[t][pc[t]++]; if (a === 'R') L[t][x] = db[x]; else db[x] = st(L[t]); });
    return db;
  };
  let cur = 0;
  const draw = () => {
    $('[data-k="list"]', box).innerHTML = all.map((s, i) => { const r = run(s), ok = r.A === 7 && r.B === 32; return '<span data-i="' + i + '" style="cursor:pointer" class="' + (i === cur ? 'on' : ok ? 'hit' : 'miss') + '">' + (i + 1) + '</span>'; }).join('');
    const s = all[cur], r = run(s), E = txnEdges(s), c = txnCycle([1, 2], E), ok = r.A === 7 && r.B === 32;
    $('[data-k="sched"]', box).innerHTML = s.map(([t, a, x]) => '<span class="' + (t === 1 ? 'hi' : 'dim') + '">' + a + t + '(' + x + ')</span>').join('  ') + '\n' +
      s.map(([t, a, x]) => t === 1 ? (a === 'R' ? '小格读' + (x === 'A' ? '自己' : '豆子') : '小格写' + (x === 'A' ? '自己' : '豆子')) : (a === 'R' ? '豆子读自己' : '豆子写自己')).join(' → ');
    $('[data-k="svg"]', box).innerHTML = txnGraph([1, 2], E, {id: 'sch', hi: cycleEdges(c), label: {1: '小格给 5 块', 2: '豆子用 3 块'}});
    kv($('[data-k="kv"]', box), [['小格的木头', r.A + (r.A === 7 ? ' ✓' : '')], ['豆子的木头', r.B + (r.B === 32 ? ' ✓' : ' ✗（应该是 32）')], ['箭头', E.size ? [...E.keys()].map(k => 'T' + k.replace('>', '→T')).join('，') : '没有'], ['绕成圈了吗', c ? '是' : '没有']]);
    $('.say', box).innerHTML = (c ? '箭头绕成了圈：' : '没有圈：') + [...E.entries()].map(([k, why]) => why + '，所以 T' + k.replace('>', ' 要排在 T') + ' 前面').join('；') + '。' +
      (ok ? (c ? '' : '它和“' + (txnTopo([1, 2], E)[0] === 1 ? '小格先做完，豆子再做' : '豆子先做完，小格再做') + '”效果一样，结果对。') : (r.B === 27 ? '豆子按旧的 30 算，盖掉了小格加的 5 块。' : '小格按旧的 30 算，盖掉了豆子扣的 3 块。'));
  };
  box.addEventListener('click', e => { const sp = e.target.closest('[data-k="list"] span[data-i]'); if (!sp) return; cur = +sp.dataset.i; draw(); });
  draw();
});

dev('#precFig', box => {
  const EX = [['第一层的例子', 'R2(B) R1(A) W1(A) R1(B) W1(B) W2(B) C1 C2'], ['典型题', 'R1(A) R2(B) W2(A) R3(A) W1(B) W3(C) R2(C) C1 C2 C3'],
    ['盲写', 'R1(A) W2(A) W1(A) W3(A) C1 C2 C3'], ['可串行化', 'R1(A) W1(A) R2(A) W2(A) R1(B) W1(B) R2(B) W2(B) C1 C2'],
    ['不可恢复', 'W1(A) R2(A) C2 C1'], ['四个事务', 'R1(A) W2(B) R3(B) W3(C) R4(C) W4(A) C1 C2 C3 C4']];
  const inp = $('[data-k="in"]', box);
  btnRow($('[data-k="ex"]', box), EX.map(e => e[0]), 0, i => { inp.value = EX[i][1]; draw(); });
  inp.value = EX[0][1];
  const draw = () => {
    let s;
    try { s = txnParse(inp.value); } catch (e) { $('.say', box).textContent = e.message; return; }
    const ids = txnIds(s);
    if (ids.length > 4) { $('.say', box).textContent = '最多四个事务。'; return; }
    if (!ids.length) { $('.say', box).textContent = '写一个调度试试。'; return; }
    const E = txnEdges(s), c = txnCycle(ids, E);
    $('[data-k="svg"]', box).innerHTML = txnGraph(ids, E, {id: 'prc', H: 230, hi: cycleEdges(c)});
    const v = c ? txnView(s) : null;
    kv($('[data-k="kv"]', box), [['冲突可串行化', c ? '否' : '是'], ['等价的串行顺序', c ? (v ? '（视图等价）' + v.map(t => 'T' + t).join(' → ') : '没有') : txnTopo(ids, E).map(t => 'T' + t).join(' → ')], ['视图可串行化', c ? (v ? '是' : '否') : '是'], ['可恢复性', txnRecov(s)]]);
    $('.say', box).innerHTML = (E.size ? [...E.entries()].map(([k, why]) => '<b>T' + k.replace('>', ' → T') + '</b>：' + esc(why)).join('；') : '没有冲突的动作。') +
      (c ? '。<b>红色</b>是一个环：' + c.map(t => 'T' + t).join(' → ') + '。' : '。');
  };
  inp.addEventListener('input', draw);
  draw();
});
