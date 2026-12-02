/* ---------- 第二章：数的状态机；正则变成自动机 ---------- */
/* 画一台状态机：S = [{x, y, name, acc}]，E = [[from, to, label]]，cur = 当前状态（可以是数组），hi = 刚走过的边的下标 */
function fsmSvg(S, E, cur, hi, o){
  o = o || {}; const R = o.R || 22; const curs = [].concat(cur === undefined || cur === null ? [] : cur);
  let h = '<defs><marker id="' + (o.id || 'ah') + '" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="var(--ink-2)"/></marker></defs>';
  const pair = {}; E.forEach(e => pair[e[0] + ',' + e[1]] = 1);
  E.forEach((e, k) => { const a = S[e[0]], b = S[e[1]]; const on = k === hi; const col = on ? 'var(--main)' : 'var(--ink-2)', w = on ? 2.6 : 1.4;
    if (e[0] === e[1]) { const cx = a.x, cy = a.y - R - 14; h += '<path d="M' + (a.x - 10) + ',' + (a.y - R + 3) + ' C' + (a.x - 30) + ',' + (cy - 22) + ' ' + (a.x + 30) + ',' + (cy - 22) + ' ' + (a.x + 10) + ',' + (a.y - R + 3) + '" fill="none" stroke="' + col + '" stroke-width="' + w + '" marker-end="url(#' + (o.id || 'ah') + ')"/>' + txt(cx, cy - 12, esc(e[2]), {s: 12, c: on ? 'var(--main)' : 'var(--ink-2)', mono: true}); return; }
    const dx = b.x - a.x, dy = b.y - a.y, L = Math.hypot(dx, dy), ux = dx / L, uy = dy / L; const bend = pair[e[1] + ',' + e[0]] ? 18 : (o.bend || 0);
    const x1 = a.x + ux * R, y1 = a.y + uy * R, x2 = b.x - ux * (R + 2), y2 = b.y - uy * (R + 2); const mx = (x1 + x2) / 2 - uy * bend, my = (y1 + y2) / 2 + ux * bend;
    h += '<path d="M' + x1.toFixed(1) + ',' + y1.toFixed(1) + ' Q' + mx.toFixed(1) + ',' + my.toFixed(1) + ' ' + x2.toFixed(1) + ',' + y2.toFixed(1) + '" fill="none" stroke="' + col + '" stroke-width="' + w + '" marker-end="url(#' + (o.id || 'ah') + ')"/>' +
      txt((x1 + x2) / 2 - uy * (bend + 10) * (bend ? 1 : 0.9), (y1 + y2) / 2 + ux * (bend + 10) * (bend ? 1 : 0.9) + 4, esc(e[2]), {s: 12, c: on ? 'var(--main)' : 'var(--ink-2)', mono: true}); });
  S.forEach((s, i) => { const on = curs.includes(i);
    h += '<circle cx="' + s.x + '" cy="' + s.y + '" r="' + R + '" fill="' + (on ? 'var(--hl)' : 'var(--card)') + '" stroke="' + (on ? 'var(--main)' : 'var(--ink-2)') + '" stroke-width="' + (on ? 2.4 : 1.5) + '"/>';
    if (s.acc) h += '<circle cx="' + s.x + '" cy="' + s.y + '" r="' + (R - 4) + '" fill="none" stroke="' + (on ? 'var(--main)' : 'var(--ink-2)') + '" stroke-width="1.2"/>';
    h += txt(s.x, s.y + 4, esc(s.name), {s: 12, halo: false});
    if (s.start) h += '<path d="M' + (s.x - R - 26) + ',' + s.y + ' L' + (s.x - R - 2) + ',' + s.y + '" stroke="var(--ink-2)" stroke-width="1.4" marker-end="url(#' + (o.id || 'ah') + ')"/>' + txt(s.x - R - 30, s.y - 8, '开始', {s: 11, c: 'var(--ink-3)'}); });
  return h;
}
dev('#numFig', fig => {
  const inp = $('input', fig), svg = $('svg', fig), say = $('.say', fig), exr = $('[data-k="ex"]', fig);
  const S = [{x: 70, y: 115, name: '起', start: 1}, {x: 230, y: 55, name: '0', acc: 1}, {x: 230, y: 185, name: '十进', acc: 1}, {x: 400, y: 55, name: '0x'}, {x: 565, y: 55, name: '十六', acc: 1}];
  const E = [[0, 1, '0'], [0, 2, '1-9'], [1, 2, '0-9'], [1, 3, 'x'], [2, 2, '0-9'], [3, 4, '0-9a-f'], [4, 4, '0-9a-f']];
  const go = (s, c) => { const d = /[0-9]/.test(c), hx = /[0-9a-fA-F]/.test(c);
    if (s === 0) return c === '0' ? [1, 0] : d ? [2, 1] : null; if (s === 1) return c === 'x' || c === 'X' ? [3, 3] : d ? [2, 2] : null;
    if (s === 2) return d ? [2, 4] : null; if (s === 3) return hx ? [4, 5] : null; if (s === 4) return hx ? [4, 6] : null; };
  exr.innerHTML = ['0x1F', '2026', '0', '0x', '12a', '007', '0xG1'].map(w => '<button class="btn" data-w="' + w + '">' + w + '</button>').join('');
  let st, k, hi, dead;
  const reset = () => { st = 0; k = 0; hi = -1; dead = false; draw(); };
  const draw = () => { svg.innerHTML = fsmSvg(S, E, dead ? null : st, hi, {id: 'numah'});
    const w = inp.value;
    if (dead) say.innerHTML = '读到第 ' + k + ' 个字“' + esc(w[k - 1]) + '”：没有写着它的箭头，<b>认不了</b>。';
    else if (k < w.length) say.textContent = k ? '已经读了“' + w.slice(0, k) + '”，现在在“' + S[st].name + '”。下一个字是“' + w[k] + '”。' : '站在“起”上，准备读“' + w + '”。';
    else say.innerHTML = '读完了，停在“' + S[st].name + '”上：' + (S[st].acc ? '双圈，<b>认得</b>，这是一个数。' : '单圈，<b>不认</b>（比如 0x 后面没有数字）。'); };
  fig.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.w) { inp.value = b.dataset.w; reset(); return; }
    if (b.dataset.x === 'reset') return reset();
    if (b.dataset.x === 'step') { const w = inp.value; if (dead || k >= w.length) return reset(); const r = go(st, w[k]); k++; if (!r) { dead = true; hi = -1; } else { st = r[0]; hi = r[1]; } draw(); } });
  inp.addEventListener('input', reset);
  reset();
});
/* 只有 a、b 两个字母的正则 → NFA（汤普森，和 dao.py 一样多一个总的开始状态）→ DFA（子集构造）→ 最小 DFA（摩尔算法） */
function rxABcompile(rx){
  let p = 0; const peek = () => rx[p], eat = () => rx[p++];
  const alt = () => { let t = cat(); while (peek() === '|') { eat(); t = ['alt', t, cat()]; } return t; };
  const cat = () => { let t = null; while (p < rx.length && peek() !== '|' && peek() !== ')') { const a = post(); t = t ? ['cat', t, a] : a; } return t || ['eps']; };
  const post = () => { let t = atom(); while ('*+?'.includes(peek() || '#')) { const c = eat(); t = c === '*' ? ['star', t] : c === '+' ? ['cat', t, ['star', t]] : ['alt', t, ['eps']]; } return t; };
  const atom = () => { const c = peek(); if (c === '(') { eat(); const t = alt(); if (peek() !== ')') throw new Error('少了右括号'); eat(); return t; } if (c === 'a' || c === 'b') { eat(); return ['chr', c]; } throw new Error(c === undefined ? '正则没写完' : '只能用 a、b 和 | * + ? ( )，“' + c + '”不行'); };
  const tree = alt(); if (p !== rx.length) throw new Error('多出来的“' + rx[p] + '”');
  const edges = []; const nw = () => { edges.push([]); return edges.length - 1; };
  const build = t => { const k = t[0];
    if (k === 'chr' || k === 'eps') { const a = nw(), b = nw(); edges[a].push([k === 'chr' ? t[1] : null, b]); return [a, b]; }
    if (k === 'cat') { const [a1, b1] = build(t[1]); const [a2, b2] = build(t[2]); edges[b1].push([null, a2]); return [a1, b2]; }
    if (k === 'alt') { const a = nw(), b = nw(); t.slice(1).forEach(s => { const [x, y] = build(s); edges[a].push([null, x]); edges[y].push([null, b]); }); return [a, b]; }
    const a = nw(), b = nw(); const [x, y] = build(t[1]); edges[a].push([null, x], [null, b]); edges[y].push([null, x], [null, b]); return [a, b]; };
  const start = nw(); const [a, b] = build(tree); edges[start].push([null, a]);
  const clo = set => { const st = [...set], seen = new Set(set); while (st.length) { const s = st.pop(); edges[s].forEach(([c, t]) => { if (c === null && !seen.has(t)) { seen.add(t); st.push(t); } }); } return [...seen].sort((x, y) => x - y); };
  const s0 = clo([start]); const ids = new Map([[s0.join(','), 0]]); const tr = [{}], acc = [], todo = [s0];
  while (todo.length) { const S = todo.pop(); const i = ids.get(S.join(',')); acc[i] = S.includes(b);
    ['a', 'b'].forEach(c => { const T = new Set(); S.forEach(s => edges[s].forEach(([cc, t]) => { if (cc === c) T.add(t); })); if (!T.size) return; const U = clo([...T]); const key = U.join(','); if (!ids.has(key)) { ids.set(key, tr.length); tr.push({}); todo.push(U); } tr[i][c] = ids.get(key); }); }
  const n = tr.length; let g = tr.map((_, i) => acc[i] ? 1 : 0);
  for (;;) { const sig = tr.map((t, i) => [g[i], t.a === undefined ? 'x' : g[t.a], t.b === undefined ? 'x' : g[t.b]].join('|')); const names = new Map(); const ng = sig.map(s => { if (!names.has(s)) names.set(s, names.size); return names.get(s); }); if (names.size === new Set(g).size) break; g = ng; }
  const order = new Map(); g.forEach(x => { if (!order.has(x)) order.set(x, order.size); });
  const mt = [...order.keys()].map(() => ({})), macc = [];
  tr.forEach((t, i) => { const gi = order.get(g[i]); ['a', 'b'].forEach(c => { if (t[c] !== undefined) mt[gi][c] = order.get(g[t[c]]); }); if (acc[i]) macc[gi] = true; });
  return {nfa: edges.length, dfa: n, min: mt.length, tr: mt, acc: macc};
}
dev('#rxFig', fig => {
  const inp = $('input', fig), w = $('[data-k="w"]', fig), svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const EX = ['(a|b)*abb', 'a(a|b)*', '(a|b)*bb(a|b)*', '(b*ab*a)*b*', '(ab|ba)+', 'a*b?a*'];
  let ex = 0, M = null;
  const draw = () => {
    try { M = rxABcompile(inp.value.replace(/\s/g, '')); } catch (e) { svg.innerHTML = ''; kvb.innerHTML = ''; say.innerHTML = '<span class="err">' + esc(e.message) + '</span>'; return; }
    kv(kvb, [['不确定的（NFA）', M.nfa + ' 个状态'], ['确定的（DFA）', M.dfa + ' 个'], ['最小的', M.min + ' 个']]);
    const n = M.min, cx = 260, cy = 160, R = n <= 2 ? 110 : Math.min(120, 40 + n * 14);
    const S = M.tr.map((_, i) => ({x: n === 1 ? cx : cx + R * Math.cos(Math.PI + 2 * Math.PI * i / n), y: n === 1 ? cy : cy + R * Math.sin(Math.PI + 2 * Math.PI * i / n) * 0.82, name: 'q' + i, acc: M.acc[i], start: i === 0}));
    const E = []; M.tr.forEach((t, i) => { const byT = {}; ['a', 'b'].forEach(c => { if (t[c] !== undefined) (byT[t[c]] = byT[t[c]] || []).push(c); }); Object.keys(byT).forEach(j => E.push([i, +j, byT[j].join(',')])); });
    const word = w.value.replace(/[^ab]/g, ''); let s = 0, path = [0], ok = true;
    for (const c of word) { const nx = M.tr[s][c]; if (nx === undefined) { ok = false; break; } s = nx; path.push(s); }
    svg.innerHTML = fsmSvg(S, E, ok ? s : null, -1, {id: 'rxah', R: 20});
    say.innerHTML = '“' + esc(word || '（空）') + '”：走过 ' + path.map(i => 'q' + i).join(' → ') + (ok ? (M.acc[s] ? '，停在双圈上，<b>认得</b>。' : '，停在单圈上，<b>不认</b>。') : '，然后没有路了，<b>不认</b>。');
  };
  inp.addEventListener('input', draw); w.addEventListener('input', draw);
  $('[data-ex]', fig).addEventListener('click', () => { ex = (ex + 1) % EX.length; inp.value = EX[ex]; draw(); });
  draw();
});
