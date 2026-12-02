/* ---------- 第四章：文氏图、地图上的集合 ---------- */
dev('#vennFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const C = [[250, 125, 'A 偶数'], [390, 125, 'B 3 的倍数'], [320, 205, 'C 小于 10']], RR = 92;
  const inA = n => n % 2 === 0, inB = n => n % 3 === 0, inC = n => n < 10;
  const reg = n => (inA(n) ? 4 : 0) + (inB(n) ? 2 : 0) + (inC(n) ? 1 : 0);
  const CEN = {4: [190, 100], 2: [450, 100], 1: [320, 262], 6: [320, 92], 5: [254, 190], 3: [386, 190], 7: [320, 160], 0: [575, 60]};
  const OPS = [['A', (a, b, c) => a], ['B', (a, b, c) => b], ['A ∪ B', (a, b, c) => a || b], ['A ∩ B', (a, b, c) => a && b], ['A − B', (a, b, c) => a && !b],
    ['A 的补', (a, b, c) => !a], ['A ⊕ B', (a, b, c) => a !== b], ['A ∩ B ∩ C', (a, b, c) => a && b && c], ['(A ∪ B) ∩ C', (a, b, c) => (a || b) && c], ['A′ ∩ B′ ∩ C′', (a, b, c) => !a && !b && !c]];
  let sel = r => OPS[3][1](!!(r & 4), !!(r & 2), !!(r & 1)), title = 'A ∩ B';
  function draw(){
    let defs = '<defs>';
    C.forEach((c, i) => { defs += '<clipPath id="vnc' + i + '"><circle cx="' + c[0] + '" cy="' + c[1] + '" r="' + RR + '"/></clipPath><mask id="vnm' + i + '"><rect x="0" y="0" width="640" height="300" fill="#fff"/><circle cx="' + c[0] + '" cy="' + c[1] + '" r="' + RR + '" fill="#000"/></mask>'; });
    let h = defs + '</defs><rect x="4" y="4" width="632" height="292" rx="10" fill="none" stroke="var(--rule)"/>' + txt(20, 24, '全集：1—30', {a: 'start', s: 12, c: 'var(--ink-3)'});
    for (let r = 0; r < 8; r++) {
      if (!sel(r)) continue;
      let g = '<rect x="4" y="4" width="632" height="292" fill="var(--main)" opacity=".28"/>';
      [4, 2, 1].forEach((bitv, i) => { g = '<g ' + ((r & bitv) ? 'clip-path="url(#vnc' + i + ')"' : 'mask="url(#vnm' + i + ')"') + '>' + g + '</g>'; });
      h += g;
    }
    C.forEach((c, i) => { h += '<circle cx="' + c[0] + '" cy="' + c[1] + '" r="' + RR + '" fill="none" stroke="' + ['var(--main)', 'var(--ter)', 'var(--l2)'][i] + '" stroke-width="2"/>'; });
    h += txt(150, 32, C[0][2], {s: 13, w: true, c: 'var(--main)'}) + txt(490, 32, C[1][2], {s: 13, w: true, c: 'var(--ter)'}) + txt(320, 296 - 4, C[2][2], {s: 13, w: true, c: 'var(--l2)'});
    for (let r = 0; r < 8; r++) {
      const ns = []; for (let n = 1; n <= 30; n++) if (reg(n) === r) ns.push(n);
      const [cx, cy] = CEN[r], per = r === 0 ? 2 : r === 4 ? 4 : 3;
      ns.forEach((n, j) => { const x = cx + ((j % per) - (Math.min(per, ns.length) - 1) / 2) * 24, y = cy + Math.floor(j / per) * 20 - (r === 0 ? 0 : Math.floor((ns.length - 1) / per) * 10); h += txt(x, y + 4, n, {s: 12.5, w: sel(r)}); });
    }
    svg.innerHTML = h;
    const res = []; for (let n = 1; n <= 30; n++) if (sel(reg(n))) res.push(n);
    say.innerHTML = '<b>' + title + '</b> = {' + res.join(', ') + '}，一共 ' + res.length + ' 个。';
  }
  btnRow($('[data-k="ops"]', fig), OPS.map(o => o[0]), 3, i => { const f = OPS[i][1]; sel = r => f(!!(r & 4), !!(r & 2), !!(r & 1)); title = OPS[i][0]; draw(); });
  svg.addEventListener('click', e => {
    const pt = svg.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY; const p = pt.matrixTransform(svg.getScreenCTM().inverse());
    const r = C.reduce((s, c, i) => s + (Math.hypot(p.x - c[0], p.y - c[1]) < RR ? [4, 2, 1][i] : 0), 0);
    sel = x => x === r; title = (r & 4 ? 'A' : 'A′') + ' ∩ ' + (r & 2 ? 'B' : 'B′') + ' ∩ ' + (r & 1 ? 'C' : 'C′');
    $$('[data-k="ops"] button', fig).forEach(b => b.classList.remove('on'));
    draw();
    say.innerHTML += '　这一块：' + (r & 4 ? '是偶数' : '不是偶数') + '，' + (r & 2 ? '是 3 的倍数' : '不是 3 的倍数') + '，' + (r & 1 ? '小于 10' : '不小于 10') + '。';
  });
  draw();
});
dev('#bsetFig', fig => {
  const map = $('[data-k="map"]', fig), bits = $('[data-k="bits"]', fig), say = $('.say', fig), grid = isleGrid(ISLAND);
  const near = (x, y) => Math.abs(x - ME[0]) + Math.abs(y - ME[1]) <= 4;
  const SETS = [['草', (x, y) => isleT(x, y) === '.'], ['沙', (x, y) => isleT(x, y) === ':'], ['树', (x, y) => isleT(x, y) === 'T'], ['石', (x, y) => isleT(x, y) === '#'],
    ['水', (x, y) => isleT(x, y) === '~'], ['岸边', (x, y) => isleT(x, y) !== '~' && NB4(x, y).some(n => isleT(...n) === '~')], ['近处', near]];
  const OPS = [['A ∪ B', (a, b) => a || b], ['A ∩ B', (a, b) => a && b], ['A − B', (a, b) => a && !b], ['A ⊕ B', (a, b) => a !== b], ['A 的补', (a, b) => !a]];
  let A = 0, B = 5, O = 1;
  btnRow($('[data-k="a"]', fig), SETS.map(s => s[0]), A, i => { A = i; draw(); });
  btnRow($('[data-k="b"]', fig), SETS.map(s => s[0]), B, i => { B = i; draw(); });
  btnRow($('[data-k="op"]', fig), OPS.map(o => o[0]), O, i => { O = i; draw(); });
  function draw(){
    const inR = (x, y) => OPS[O][1](SETS[A][1](x, y), SETS[B][1](x, y));
    isleDraw(map, grid, {px: ME[0], py: ME[1], mark: (x, y) => inR(x, y) ? 'hl' : 'ck'});
    let s = '', n = 0;
    for (let y = 0; y < 10; y++) for (let x = 0; x < 16; x++) { const v = inR(x, y); if (v) n++; if (y < 3) s += (v ? 1 : 0) + (x === 15 ? '\n' : x % 4 === 3 ? ' ' : ''); }
    bits.style.whiteSpace = 'pre'; bits.textContent = '第 0—2 行的开关（一共 160 个，这里只印头 48 个）：\n' + s.trim();
    const nm = OPS[O][0].replace('A', SETS[A][0]).replace('B', SETS[B][0]);
    say.innerHTML = '<b>' + nm + '</b>：' + n + ' 格。' + (O === 1 && n === 0 ? '交集是空集：没有一格同时在两个集合里。' : '') + (O === 4 ? '补集是相对于全集（160 格）说的。' : '');
  }
  draw();
});
