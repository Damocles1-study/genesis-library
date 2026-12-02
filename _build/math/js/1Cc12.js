/* ---------- 第十二章：辗转相除、两只水桶 ---------- */
const gcdJ = (a, b) => { while (b) [a, b] = [b, a % b]; return a; };
dev('#euclidFig', fig => {
  const svg = $('svg', fig), steps = $('[data-k="steps"]', fig), say = $('.say', fig);
  let A = 36, B = 24;
  function draw(){
    const big = Math.max(A, B), small = Math.min(A, B), sc = Math.min(600 / big, 310 / small), W0 = big * sc, H0 = small * sc, X0 = (640 - W0) / 2, Y0 = 10;
    let x = 0, y = 0, w = big, h = small, k = 0, out = [], s = '';
    let a = big, b = small;
    while (b > 0) { out.push(a + ' = ' + Math.floor(a / b) + ' × ' + b + ' + ' + (a % b)); [a, b] = [b, a % b]; }
    const g = a;
    while (w > 0 && h > 0) {
      const c = 'var(' + ['--main', '--ter', '--l2', '--l1', '--l3', '--gold', '--red'][k % 7] + ')';
      if (w >= h) { const n = Math.floor(w / h); for (let i = 0; i < n; i++) s += '<rect x="' + (X0 + (x + i * h) * sc).toFixed(1) + '" y="' + (Y0 + y * sc).toFixed(1) + '" width="' + (h * sc).toFixed(1) + '" height="' + (h * sc).toFixed(1) + '" fill="' + c + '" opacity=".55" stroke="var(--card)" stroke-width="1.5"/>' + (h * sc > 22 ? txt(X0 + (x + i * h + h / 2) * sc, Y0 + (y + h / 2) * sc + 5, h, {s: 12, halo: false}) : ''); x += n * h; w -= n * h; }
      else { const n = Math.floor(h / w); for (let i = 0; i < n; i++) s += '<rect x="' + (X0 + x * sc).toFixed(1) + '" y="' + (Y0 + (y + i * w) * sc).toFixed(1) + '" width="' + (w * sc).toFixed(1) + '" height="' + (w * sc).toFixed(1) + '" fill="' + c + '" opacity=".55" stroke="var(--card)" stroke-width="1.5"/>' + (w * sc > 22 ? txt(X0 + (x + w / 2) * sc, Y0 + (y + i * w + w / 2) * sc + 5, w, {s: 12, halo: false}) : ''); y += n * w; h -= n * w; }
      k++;
    }
    for (let i = 0; i <= big / g && big / g <= 60; i++) s += '<line x1="' + (X0 + i * g * sc).toFixed(1) + '" y1="' + Y0 + '" x2="' + (X0 + i * g * sc).toFixed(1) + '" y2="' + (Y0 + H0).toFixed(1) + '" stroke="var(--ink)" stroke-width=".4" opacity=".25"/>';
    for (let i = 0; i <= small / g && small / g <= 60; i++) s += '<line x1="' + X0 + '" y1="' + (Y0 + i * g * sc).toFixed(1) + '" x2="' + (X0 + W0).toFixed(1) + '" y2="' + (Y0 + i * g * sc).toFixed(1) + '" stroke="var(--ink)" stroke-width=".4" opacity=".25"/>';
    s += '<rect x="' + X0.toFixed(1) + '" y="' + Y0 + '" width="' + W0.toFixed(1) + '" height="' + H0.toFixed(1) + '" fill="none" stroke="var(--ink-2)" stroke-width="2"/>';
    svg.setAttribute('viewBox', '0 0 640 ' + (H0 + 20).toFixed(0));
    svg.innerHTML = s;
    steps.innerHTML = out.join('<br>') || big + ' 和 ' + small;
    say.innerHTML = 'gcd(' + A + ', ' + B + ') = <b>' + g + '</b>，' + out.length + ' 步。细线画出了 ' + g + ' × ' + g + ' 的小方格：它能把每一个切下来的正方形都正好铺满。' + (g === 1 ? '最大公约数是 1：这两个数“互质”。' : '');
  }
  slider('euA', null, v => { A = v; draw(); });
  slider('euB', null, v => { B = v; draw(); });
});
dev('#jugFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig), ops = $('[data-k="ops"]', fig);
  const P = [[3, 5, 4], [4, 9, 6], [5, 8, 2], [6, 9, 4]];
  let A = 3, B = 5, goal = 4, a = 0, b = 0, n = 0, won = false;
  const OPS = [['装满左桶', (a, b) => [A, b]], ['装满右桶', (a, b) => [a, B]], ['倒空左桶', (a, b) => [0, b]], ['倒空右桶', (a, b) => [a, 0]],
    ['左桶倒进右桶', (a, b) => { const t = Math.min(a, B - b); return [a - t, b + t]; }], ['右桶倒进左桶', (a, b) => { const t = Math.min(b, A - a); return [a + t, b - t]; }]];
  btnRow($('[data-k="pick"]', fig), P.map(p => p[0] + ' 升和 ' + p[1] + ' 升量 ' + p[2] + ' 升'), 0, i => { [A, B, goal] = P[i]; reset(); });
  ops.innerHTML = OPS.map((o, i) => '<button class="btn" data-o="' + i + '">' + o[0] + '</button>').join('') + '<button class="btn pri" data-o="hint">提示一步</button><button class="btn" data-o="reset">重来</button>';
  function bfs(){ const prev = new Map([[a + ',' + b, null]]), q = [[a, b]]; while (q.length) { const [x, y] = q.shift(); if (x === goal || y === goal) { let k = x + ',' + y, first = null; while (prev.get(k)) { first = prev.get(k); k = first[0]; } return first ? first[1] : -1; } OPS.forEach((o, i) => { const t = o[1](x, y), key = t + ''; if (!prev.has(key)) { prev.set(key, [x + ',' + y, i]); q.push(t); } }); } return null; }
  function reset(){ a = b = n = 0; won = false; draw(); say.innerHTML = '两只桶都是空的。目标：某一只桶里正好 ' + goal + ' 升。gcd(' + A + ', ' + B + ') = ' + gcdJ(A, B) + '。'; }
  function bucket(x, cap, v, label){
    const H = 160, Wd = 90, sc = H / 9, top = 190 - cap * sc;
    let h = '<rect x="' + x + '" y="' + top.toFixed(1) + '" width="' + Wd + '" height="' + (cap * sc).toFixed(1) + '" fill="var(--card)" stroke="var(--ink-2)" stroke-width="2"/>';
    h += '<rect x="' + (x + 2) + '" y="' + (190 - v * sc).toFixed(1) + '" width="' + (Wd - 4) + '" height="' + (v * sc).toFixed(1) + '" fill="var(--l2)" opacity=".7"/>';
    for (let k = 1; k < cap; k++) h += '<line x1="' + x + '" x2="' + (x + 8) + '" y1="' + (190 - k * sc).toFixed(1) + '" y2="' + (190 - k * sc).toFixed(1) + '" stroke="var(--ink-3)"/>';
    h += txt(x + Wd / 2, 208, label + '（' + cap + ' 升）', {s: 12}) + txt(x + Wd / 2, Math.min(180, 190 - v * sc - 6).toFixed(1), v + ' 升', {s: 15, w: true, c: v === goal ? 'var(--red)' : 'var(--ink)'});
    return h;
  }
  function draw(){ svg.innerHTML = bucket(170, A, a, '左桶') + bucket(380, B, b, '右桶'); }
  ops.addEventListener('click', e => {
    const bt = e.target.closest('[data-o]'); if (!bt) return;
    const o = bt.dataset.o;
    if (o === 'reset') { reset(); return; }
    if (won) return;
    if (o === 'hint') { const i = bfs(); say.innerHTML = i === null ? '提示：怎么倒都不可能！两只桶里的水永远是 ' + gcdJ(A, B) + ' 的倍数，' + goal + ' 不是。' : '提示：下一步 <b>' + OPS[i][0] + '</b>。'; return; }
    [a, b] = OPS[+o][1](a, b); n++; draw();
    if (a === goal || b === goal) { won = true; say.innerHTML = '<b>量出来了！</b>用了 ' + n + ' 步。' ; return; }
    say.innerHTML = '第 ' + n + ' 步：左桶 ' + a + ' 升，右桶 ' + b + ' 升。';
  });
  reset();
});
