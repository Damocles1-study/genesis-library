/* ---------- 第十八章：回收一步一步；四种回收比一比 ---------- */
dev('#gcFig', fig => {
  const sel = $('select', fig), svg = $('svg', fig), say = $('.say', fig);
  const POS = {A: [90, 90], B: [230, 90], C: [160, 180], D: [390, 90], E: [530, 90], F: [390, 190], G: [530, 190], H: [275, 180]};
  const EDGES = [['A', 'B'], ['B', 'C'], ['C', 'A'], ['D', 'E'], ['F', 'G'], ['G', 'F'], ['H', 'E']];
  let roots, mode, plan, k, freed, color, copied, rc, msg;
  const reach = () => { const seen = [], st = Object.values(roots).filter(Boolean); const out = n => EDGES.filter(e => e[0] === n).map(e => e[1]);
    if (mode === 'cp') { const q = st.slice(); q.forEach(n => { if (!seen.includes(n)) seen.push(n); }); for (let i = 0; i < seen.length; i++) out(seen[i]).forEach(m => { if (!seen.includes(m)) seen.push(m); }); return seen; }
    while (st.length) { const n = st.pop(); if (seen.includes(n)) continue; seen.push(n); out(n).slice().reverse().forEach(m => st.push(m)); } return seen; };
  const reset = (keepRoots) => { mode = sel.value; if (!keepRoots) roots = {x: 'A', y: 'D'}; k = 0; freed = new Set(); color = {}; copied = []; rc = {};
    if (mode === 'rc') { Object.keys(POS).forEach(n => rc[n] = 0); Object.values(roots).forEach(n => n && rc[n]++); EDGES.forEach(e => rc[e[1]]++); Object.keys(POS).forEach(n => { if (!rc[n]) { freed.add(n); EDGES.filter(e => e[0] === n).forEach(e => rc[e[1]]--); } }); msg = '引用计数下，每个对象上的数字是“有几个箭头指着我”。H 没有人指着，早就被收回了。点“y 不要了”。'; }
    else { plan = reach(); msg = mode === 'ms' ? '点“下一步”：从根 x、y 出发，一个一个打记号。' : '点“下一步”：从根出发，把够得着的一个一个搬到下面“新的一半”。'; }
    draw(); };
  const draw = () => {
    let h = '<defs><marker id="gcah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" fill="var(--ink-2)"/></marker></defs>';
    const R = 24;
    const line = (x1, y1, x2, y2, dim, bend) => { const dx = x2 - x1, dy = y2 - y1, L = Math.hypot(dx, dy), ux = dx / L, uy = dy / L; const b = bend || 0; const sx = x1 + ux * R, sy = y1 + uy * R, ex = x2 - ux * (R + 3), ey = y2 - uy * (R + 3), mx = (sx + ex) / 2 - uy * b, my = (sy + ey) / 2 + ux * b;
      return '<path d="M' + sx + ',' + sy + ' Q' + mx + ',' + my + ' ' + ex + ',' + ey + '" fill="none" stroke="var(--ink-2)" stroke-width="1.5" opacity="' + (dim ? .25 : 1) + '" marker-end="url(#gcah)"/>'; };
    Object.entries(roots).forEach(([r, n], i) => { const x = r === 'x' ? 90 : 390; h += '<rect x="' + (x - 18) + '" y="6" width="36" height="22" rx="4" fill="var(--paper-2)" stroke="var(--ter)"/>' + txt(x, 22, '根 ' + r, {s: 12, c: 'var(--ter)', halo: false}); if (n) h += line(x, 28 - R + 4, POS[n][0], POS[n][1], false); });
    EDGES.forEach(([a, b]) => { const two = EDGES.some(e => e[0] === b && e[1] === a); h += line(POS[a][0], POS[a][1], POS[b][0], POS[b][1], freed.has(a), two ? 14 : 0); });
    Object.entries(POS).forEach(([n, [x, y]]) => { const gone = freed.has(n), c = color[n];
      h += '<circle cx="' + x + '" cy="' + y + '" r="' + R + '" fill="' + (c === 'black' ? 'var(--ink-2)' : c === 'gray' ? 'var(--hl)' : 'var(--card)') + '" stroke="' + (gone ? 'var(--rule)' : 'var(--main)') + '" stroke-width="1.8" opacity="' + (gone ? .35 : 1) + '"/>';
      h += txt(x, y + 5, n, {s: 15, w: true, halo: false, c: c === 'black' ? 'var(--paper)' : 'var(--ink)'});
      if (gone) h += '<path d="M' + (x - 16) + ',' + (y - 16) + 'L' + (x + 16) + ',' + (y + 16) + 'M' + (x + 16) + ',' + (y - 16) + 'L' + (x - 16) + ',' + (y + 16) + '" stroke="var(--red)" stroke-width="2"/>';
      if (mode === 'rc') h += txt(x + 22, y - 18, String(Math.max(0, rc[n])), {s: 12, c: 'var(--red)', w: true}); });
    if (mode === 'cp') { h += txt(16, 262, '新的一半：', {s: 12, a: 'start', c: 'var(--ink-3)'}); copied.forEach((n, i) => { h += '<rect x="' + (92 + i * 46) + '" y="246" width="40" height="26" rx="4" fill="var(--hl)" stroke="var(--main)"/>' + txt(112 + i * 46, 264, n, {s: 13, w: true, halo: false}); }); }
    svg.innerHTML = h; say.textContent = msg;
  };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x;
    if (x === 'reset') return reset(false);
    if (x === 'drop') { if (!roots.y) return; if (mode === 'rc') { roots.y = null; const dec = n => { rc[n]--; if (rc[n] === 0) { freed.add(n); EDGES.filter(e => e[0] === n).forEach(e => dec(e[1])); } }; dec('D');
        msg = 'y 不要了：D 的计数变成 0，马上收回；D 指着的 E 也跟着变成 0，收回。可是 F 和 G 互相指着，计数都是 1，谁也够不着它们，却永远收不回：这就是环。'; draw(); return; }
      roots.y = null; reset(true); msg = 'y 不要了。现在只有根 x。点“下一步”重新回收。'; draw(); return; }
    if (mode === 'rc') { msg = '引用计数不用“回收一遍”：计数变成 0 的那一刻就收了。点“y 不要了”试试。'; draw(); return; }
    if (k < plan.length) { const n = plan[k++];
      if (mode === 'ms') { color[n] = 'black'; msg = '标记 ' + n + '（第 ' + k + ' 个）。' + (k === plan.length ? '能到达的都标完了，点“下一步”清除。' : ''); }
      else { copied.push(n); color[n] = 'gray'; msg = '把 ' + n + ' 搬到新的一半（第 ' + k + ' 个）。先搬根直接指着的，再按顺序检查每个搬过去的对象指着谁：宽度优先。'; } }
    else if (k === plan.length) { k++; Object.keys(POS).forEach(n => { if (!plan.includes(n)) freed.add(n); });
      msg = (mode === 'ms' ? '清除：扫一遍整个仓库，没记号的 ' : '旧的一半整个作废：没被搬走的 ') + [...freed].join('、') + ' 都收回了。' + (freed.has('F') ? 'F 和 G 虽然互相指着，但从根够不着，照样收回。' : ''); }
    draw(); });
  sel.addEventListener('change', () => reset(false));
  reset(false);
});
dev('#gcBarFig', fig => {
  const box = $('[data-k="bars"]', fig), say = $('.say', fig); let m = 'work';
  const draw = () => { const G = LANG3.gc, mx = Math.max(...G.map(g => g[m]));
    box.innerHTML = G.map(g => '<div><span>' + g.name + '</span><i class="' + (g.name === '分代' ? 't' : '') + '" style="width:' + (g[m] / mx * 100) + '%"></i><b>' + g[m] + '</b></div>').join('');
    const rc = G[0];
    say.textContent = m === 'work' ? '引用计数每次改指针都要加一减一，总的活最多；复制只搬活的，比标记—清除少；分代只回收新生区，最少。另外，引用计数在程序结束时还有 ' + rc.left + ' 个对象收不回来（环）。'
      : '引用计数一次最多只连锁收回 ' + rc.pause + ' 个对象，停顿最短；标记—清除要扫整个仓库，停得最久；分代每次只收一小块，停顿也很短。'; };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-m]'); if (!b) return; m = b.dataset.m; $$('[data-m]', fig).forEach(x => x.classList.toggle('on', x === b)); draw(); });
  draw();
});
