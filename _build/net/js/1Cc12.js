/* ---------- 第十二章 ---------- */
/* 画一张路由器的图：P = {名字: [x, y]}，E = [[甲, 乙, 线上的字]]；opt = {sel, cut:Set('甲-乙'), hi:Set('甲-乙'), r, click(名字), eclick(甲, 乙)} */
function netDraw(svg, P, E, opt){
  opt = opt || {};
  const key = (a, b) => a < b ? a + '-' + b : b + '-' + a, r = opt.r || 22;
  let h = '';
  E.forEach(([a, b, lab]) => {
    const k = key(a, b), cut = opt.cut && opt.cut.has(k), hi = opt.hi && opt.hi.has(k);
    const [x1, y1] = P[a], [x2, y2] = P[b];
    h += '<g data-e="' + a + '|' + b + '" style="cursor:' + (opt.eclick ? 'pointer' : 'default') + '"><path d="M' + x1 + ' ' + y1 + 'L' + x2 + ' ' + y2 + '" stroke="transparent" stroke-width="16"/><path d="M' + x1 + ' ' + y1 + 'L' + x2 + ' ' + y2 + '" stroke="' + (cut ? 'var(--red)' : hi ? 'var(--main)' : 'var(--rule)') + '" stroke-width="' + (hi ? 5 : 2.5) + '"' + (cut ? ' stroke-dasharray="5 5"' : '') + '/>';
    if (lab !== undefined && lab !== '') h += txt((x1 + x2) / 2, (y1 + y2) / 2 - 5, lab, {s: 12, w: true, c: cut ? 'var(--red)' : 'var(--ink-2)'});
    if (cut) h += txt((x1 + x2) / 2, (y1 + y2) / 2 + 14, '✕', {s: 14, c: 'var(--red)', w: true});
    h += '</g>';
  });
  Object.keys(P).forEach(n => {
    const [x, y] = P[n], s = opt.sel === n;
    h += '<g data-n="' + n + '" style="cursor:' + (opt.click ? 'pointer' : 'default') + '"><circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="' + (s ? 'var(--main)' : 'var(--card)') + '" stroke="var(--ink-2)" stroke-width="1.5"/>' + txt(x, y + 5, n, {s: 14, w: true, c: s ? 'var(--paper)' : 'var(--ink)', halo: false}) + '</g>';
  });
  svg.innerHTML = h;
  if (!svg._nd) { svg._nd = 1; svg.addEventListener('click', e => { const g = e.target.closest('[data-n]'), q = e.target.closest('[data-e]'); if (g && svg._o.click) svg._o.click(g.dataset.n); else if (q && svg._o.eclick) { const [a, b] = q.dataset.e.split('|'); svg._o.eclick(a, b); } }); }
  svg._o = opt;
}
dev('#ripFig', fig => {
  const svg = $('svg', fig), tab = $('.mtab', fig), say = $('.say', fig);
  const P = {A: [90, 60], B: [260, 40], C: [430, 60], D: [520, 160], E: [230, 160]};
  const E = [['A', 'B'], ['B', 'C'], ['C', 'D'], ['A', 'E'], ['E', 'D'], ['B', 'E']];
  const nb = n => E.filter(e => e.includes(n)).map(e => e[0] === n ? e[1] : e[0]);
  let T, rounds, sel = 'A', fresh = {};
  const reset = () => { T = {}; Object.keys(P).forEach(n => T[n] = {[n]: [0, n]}); rounds = 0; fresh = {}; };
  function draw(){
    netDraw(svg, P, E, {sel, click: n => { sel = n; draw(); }});
    const t = T[sel];
    tab.innerHTML = '<tr><th>' + sel + ' 的表：目的</th><th>距离</th><th>下一跳</th></tr>' + Object.keys(P).map(d => t[d] ? '<tr' + (fresh[sel] && fresh[sel].has(d) ? ' class="new"' : '') + '><td>' + d + '</td><td>' + t[d][0] + '</td><td>' + t[d][1] + '</td></tr>' : '<tr><td>' + d + '</td><td colspan="2">还不知道</td></tr>').join('');
    const known = Object.keys(P).every(n => Object.keys(T[n]).length === 5);
    say.innerHTML = '已经念了 ' + rounds + ' 轮。' + (known ? '每台都知道了到所有人的最短距离：网里最远的两台隔 2 跳，所以 2 轮就够了，再念也不会变。' : '黄底的是这一轮刚学到或改了的。');
  }
  $('[data-x="round"]', fig).addEventListener('click', () => {
    const snap = JSON.parse(JSON.stringify(T)); fresh = {};
    Object.keys(P).forEach(n => { fresh[n] = new Set(); nb(n).forEach(m => { Object.entries(snap[m]).forEach(([d, [c]]) => { const cur = T[n][d], v = c + 1; if (!cur || v < cur[0]) { T[n][d] = [v, m]; fresh[n].add(d); } }); }); });
    rounds++; draw();
  });
  $('[data-x="reset"]', fig).addEventListener('click', () => { reset(); draw(); });
  reset(); draw();
});
dev('#ctiFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig), pb = $('[data-x="poison"]', fig);
  let T, cut, poison = false, hist;
  const reset = () => { T = {A: {C: [2, 'B']}, B: {C: [1, 'C']}}; cut = false; hist = [[2, 1]]; };
  function draw(){
    const X0 = 70, W = 540, sx = i => X0 + i * W / 16, sy = v => 140 - v * 7.5;
    let h = '<path d="M' + X0 + ' 20V140H' + (X0 + W) + '" stroke="var(--ink-3)" fill="none"/>' + txt(X0 - 6, sy(16) + 4, '16', {a: 'end', s: 10, c: 'var(--red)'}) + txt(X0 - 6, sy(0) + 4, '0', {a: 'end', s: 10, c: 'var(--ink-3)'}) + '<path d="M' + X0 + ' ' + sy(16) + 'H' + (X0 + W) + '" stroke="var(--red)" stroke-dasharray="3 3"/>';
    [[0, 'var(--l2)', '甲到丙'], [1, 'var(--main)', '乙到丙']].forEach(([k, c, n]) => { let p = ''; hist.forEach((v, i) => { p += (i ? 'L' : 'M') + sx(i).toFixed(1) + ' ' + sy(v[k]).toFixed(1); h += '<circle cx="' + sx(i).toFixed(1) + '" cy="' + sy(v[k]).toFixed(1) + '" r="3" fill="' + c + '"/>'; }); h += '<path d="' + p + '" stroke="' + c + '" fill="none" stroke-width="2"/>' + txt(sx(hist.length - 1) + 8, sy(hist[hist.length - 1][k]) + (k ? 14 : -4), n + ' ' + hist[hist.length - 1][k], {a: 'start', s: 11, c, w: true}); });
    h += txt(X0 + W, 160, '第几轮', {a: 'end', s: 10, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    pb.textContent = '毒性逆转：' + (poison ? '开' : '关'); pb.classList.toggle('on', poison);
    const [a, b] = hist[hist.length - 1];
    say.innerHTML = !cut ? '现在乙离丙 1 步，甲经过乙离丙 2 步。先点“剪断乙—丙”。' : (a >= 16 && b >= 16) ? '两个都到 16 了：终于知道丙到不了。' + (poison ? '毒性逆转下，甲从一开始就告诉乙“我到丙是 16”，乙没上当。' : '一共念了 ' + (hist.length - 1) + ' 轮；RIP 每 30 秒一轮，就是好几分钟。') : '乙以为甲还有路（其实甲是经过乙的），甲又以为乙有路：互相骗，每一轮都要多数几步。';
  }
  $('[data-x="cut"]', fig).addEventListener('click', () => { if (cut) return; cut = true; T.B.C = [16, 'C']; hist.push([T.A.C[0], 16]); draw(); });
  $('[data-x="round"]', fig).addEventListener('click', () => {
    if (!cut || hist.length > 16) { draw(); return; }
    const vA = (poison && T.A.C[1] === 'B') ? 16 : T.A.C[0];          // 先是甲念给乙听
    const nb = Math.min(16, vA + 1);
    if (T.B.C[1] === 'A' || nb < T.B.C[0]) T.B.C = [nb, 'A'];
    const vB = (poison && T.B.C[1] === 'A') ? 16 : T.B.C[0];          // 再是乙念给甲听
    const na = Math.min(16, vB + 1);
    if (T.A.C[1] === 'B' || na < T.A.C[0]) T.A.C = [na, 'B'];
    hist.push([T.A.C[0], T.B.C[0]]); draw();
  });
  pb.addEventListener('click', () => { poison = !poison; reset(); draw(); });
  $('[data-x="reset"]', fig).addEventListener('click', () => { reset(); draw(); });
  reset(); draw();
});
