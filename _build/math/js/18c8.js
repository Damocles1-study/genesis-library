/* ---------- 第八章：挑和排、网格上的路 ---------- */
function permsOf(arr, k){ if (k === 0) return [[]]; const out = []; arr.forEach((x, i) => permsOf(arr.slice(0, i).concat(arr.slice(i + 1)), k - 1).forEach(p => out.push([x].concat(p)))); return out; }
function combsOf(arr, k){ if (k === 0) return [[]]; if (arr.length < k) return []; const [h, ...t] = arr; return combsOf(t, k - 1).map(c => [h].concat(c)).concat(combsOf(t, k)); }
const PAL = ['var(--main)', 'var(--ter)', 'var(--l2)', 'var(--l1)', 'var(--l3)', 'var(--gold)', 'var(--red)', 'var(--grn)'];
dev('#pickFig', fig => {
  const P = $('[data-k="p"]', fig), C = $('[data-k="c"]', fig), say = $('.say', fig), kR = $('#pkK');
  const IT = ['木', '石', '沙', '煤', '铁'];
  let n = 4, k = 2;
  function draw(){
    if (k > n) { k = n; kR.value = n; $('#pkKO').textContent = n; }
    kR.max = n;
    const items = IT.slice(0, n), cs = combsOf(items, k), key = a => a.slice().sort().join('');
    const idx = {}; cs.forEach((c, i) => idx[key(c)] = i);
    const ps = permsOf(items, k);
    const chip = (a, i) => '<i style="background:color-mix(in srgb,' + PAL[i % PAL.length] + ' 30%,var(--card));border-color:' + PAL[i % PAL.length] + '">' + a.join('') + '</i>';
    P.innerHTML = ps.map(p => chip(p, idx[key(p)])).join('');
    C.innerHTML = cs.map((c, i) => chip(c, i)).join('');
    let f = 1; for (let i = 2; i <= k; i++) f *= i;
    say.innerHTML = '排法 P(' + n + ', ' + k + ') = <b>' + ps.length + '</b>；挑法 C(' + n + ', ' + k + ') = <b>' + cs.length + '</b>。每一组被排成了 ' + k + '! = ' + f + ' 种顺序，所以 ' + ps.length + ' ÷ ' + f + ' = ' + cs.length + '。';
  }
  slider('pkN', null, v => { n = v; draw(); });
  slider('pkK', null, v => { k = v; draw(); });
});
dev('#gridFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let GW = 6, GH = 4, block = new Set(), path = null;
  const ok = (x, y) => x >= 0 && y >= 0 && x < GW && y < GH && !block.has(x + ',' + y);
  function tables(){
    const A = [], B = [];
    for (let y = 0; y < GH; y++) { A.push([]); for (let x = 0; x < GW; x++) A[y][x] = !ok(x, y) ? 0 : (x === 0 && y === 0) ? 1 : (x ? A[y][x - 1] : 0) + (y ? A[y - 1][x] : 0); }
    for (let y = GH - 1; y >= 0; y--) { B[y] = []; }
    for (let y = GH - 1; y >= 0; y--) for (let x = GW - 1; x >= 0; x--) B[y][x] = !ok(x, y) ? 0 : (x === GW - 1 && y === GH - 1) ? 1 : (x < GW - 1 ? B[y][x + 1] : 0) + (y < GH - 1 ? B[y + 1][x] : 0);
    return [A, B];
  }
  function draw(){
    const [A] = tables(), cw = Math.min(64, 600 / GW), ch = Math.min(44, 300 / GH), X0 = (640 - cw * GW) / 2, Y0 = 10;
    let h = '';
    for (let y = 0; y < GH; y++) for (let x = 0; x < GW; x++) {
      const b = block.has(x + ',' + y), onP = path && path.some(p => p[0] === x && p[1] === y);
      h += '<rect data-x="' + x + '" data-y="' + y + '" x="' + (X0 + x * cw + 1).toFixed(1) + '" y="' + (Y0 + y * ch + 1).toFixed(1) + '" width="' + (cw - 2).toFixed(1) + '" height="' + (ch - 2).toFixed(1) + '" rx="4" fill="' + (b ? 'var(--ink-3)' : onP ? 'color-mix(in srgb,var(--main) 30%,var(--card))' : 'var(--card)') + '" stroke="var(--rule)" style="cursor:pointer"/>';
      if (!b) h += txt(X0 + x * cw + cw / 2, Y0 + y * ch + ch / 2 + 5, A[y][x], {s: A[y][x] > 999 ? 11 : 14, w: x === GW - 1 && y === GH - 1, halo: false});
    }
    if (path) h += '<polyline points="' + path.map(p => (X0 + p[0] * cw + cw / 2).toFixed(1) + ',' + (Y0 + p[1] * ch + ch / 2).toFixed(1)).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="3" opacity=".7"/>';
    svg.setAttribute('viewBox', '0 0 640 ' + (GH * ch + 20));
    svg.innerHTML = h;
    const tot = A[GH - 1][GW - 1], m = GW - 1, n = GH - 1;
    let c = 1; for (let i = 1; i <= n; i++) c = c * (m + i) / i;
    say.innerHTML = '走到右下角一共 <b>' + tot + '</b> 条路。' + (block.size ? '放了 ' + block.size + ' 块石头；没有石头时是 C(' + (m + n) + ', ' + n + ') = ' + Math.round(c) + ' 条。' : '往右 ' + m + ' 步、往下 ' + n + ' 步：C(' + (m + n) + ', ' + n + ') = ' + Math.round(c) + '。') + (tot === 0 ? '路全被堵死了！' : '');
  }
  svg.addEventListener('click', e => { const r = e.target.closest('rect[data-x]'); if (!r) return; const x = +r.dataset.x, y = +r.dataset.y; if ((x === 0 && y === 0) || (x === GW - 1 && y === GH - 1)) return; const k = x + ',' + y; if (block.has(k)) block.delete(k); else block.add(k); path = null; draw(); });
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b || b.tagName === 'rect') return;
    if (b.dataset.x === 'clear') { block.clear(); path = null; draw(); return; }
    const [, B] = tables(); if (!B[0][0]) return;
    let x = 0, y = 0; path = [[0, 0]];
    while (x !== GW - 1 || y !== GH - 1) { const r = x < GW - 1 ? B[y][x + 1] : 0, d = y < GH - 1 ? B[y + 1][x] : 0; if (Math.random() * (r + d) < r) x++; else y++; path.push([x, y]); }
    draw();
  });
  slider('grW', null, v => { GW = v; block.clear(); path = null; draw(); });
  slider('grH', null, v => { GH = v; block.clear(); path = null; draw(); });
});
