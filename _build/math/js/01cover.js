/* ---------- 封面：摆算筹 ----------
   纵式（个位、百位……）：一到五是几根竖棍，六到九顶上一根横棍当五；横式（十位、千位……）反过来。零空着。 */
/* 画一位算筹：cx, cy 是这一格的中心，d 是数字，vert 为真是纵式。返回 SVG 字符串 */
function rodSvg(cx, cy, d, vert, o){
  o = o || {}; const L = o.L || 60, c = o.c || 'var(--main)', w = o.w || 6;
  let h = '';
  const line = (x1, y1, x2, y2) => { h += '<line x1="' + x1.toFixed(1) + '" y1="' + y1.toFixed(1) + '" x2="' + x2.toFixed(1) + '" y2="' + y2.toFixed(1) + '" stroke="' + c + '" stroke-width="' + w + '" stroke-linecap="round"/>'; };
  if (!d) return o.zero ? txt(cx, cy + 5, '空', {s: 12, c: 'var(--ink-3)'}) : '';
  const five = d > 5, n = five ? d - 5 : d, gap = L / 5.2;
  if (vert) {
    const top = cy - L / 2, bot = cy + L / 2, y0 = five ? top + gap * 1.2 : top;
    if (five) line(cx - L / 2.4, top, cx + L / 2.4, top);
    for (let i = 0; i < n; i++) { const x = cx + (i - (n - 1) / 2) * gap; line(x, y0, x, bot); }
  } else {
    const left = cx - L / 2.4, right = cx + L / 2.4, bot = cy + L / 2;
    for (let i = 0; i < n; i++) { const y = bot - i * gap; line(left, y, right, y); }
    if (five) line(cx, cy - L / 2, cx, bot - (n - 1) * gap - gap * 1.1);
  }
  return h;
}
dev('#coverFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const P = 4, NAMES = ['千位', '百位', '十位', '个位'];
  let n = 36, last = -1;
  function draw(){
    const ds = String(n).padStart(P, '0').split('').map(Number);
    let h = '';
    for (let i = 0; i < P; i++) {
      const place = P - 1 - i, vert = place % 2 === 0, cx = 92 + i * 152;
      h += '<rect x="' + (cx - 66) + '" y="34" width="132" height="132" rx="8" fill="' + (i === last ? 'var(--hl)' : 'var(--paper-2)') + '" stroke="var(--rule)"/>';
      h += rodSvg(cx, 100, ds[i], vert, {L: 70, zero: true});
      h += txt(cx, 24, NAMES[i] + ' · ' + (vert ? '纵式' : '横式'), {s: 12, c: 'var(--ink-3)'});
      h += '<g data-p="' + place + '" data-d="1" style="cursor:pointer"><rect x="' + (cx - 64) + '" y="174" width="60" height="28" rx="6" fill="var(--card)" stroke="var(--main)"/>' + txt(cx - 34, 193, '＋', {s: 16, c: 'var(--main)', w: true}) + '</g>';
      h += '<g data-p="' + place + '" data-d="-1" style="cursor:pointer"><rect x="' + (cx + 4) + '" y="174" width="60" height="28" rx="6" fill="var(--card)" stroke="var(--ter)"/>' + txt(cx + 34, 193, '－', {s: 16, c: 'var(--ter)', w: true}) + '</g>';
    }
    svg.innerHTML = h;
    kv(kvb, [['十进制', n], ['二进制', n.toString(2)], ['十六进制', n.toString(16).toUpperCase()], ['一共用了几根筹', ds.reduce((s, d) => s + (d > 5 ? d - 4 : d), 0) + ' 根']]);
    say.innerHTML = n === 0 ? '什么都不摆就是零。古人摆算筹时，零就是空一格；后来才有了写出来的“〇”。' :
      ds[0] === 0 && ds[1] === 0 && ds[2] === 0 ? '只有个位：竖着摆。点十位的“＋”，看横着的棍出来。' :
      String(n).includes('0') ? '中间有一位是 0，那一格空着。如果十位和个位都竖着摆，空一格就很容易看错；一竖一横交替，形状一变就知道换了一位。' :
      '六到九的那一根“五”和别的方向不一样：纵式里它是横的，横式里它是竖的，正好也一眼能认出来。';
  }
  svg.addEventListener('click', e => {
    const g = e.target.closest('g[data-p]'); if (!g) return;
    const p = +g.dataset.p, d = +g.dataset.d;
    n = clamp(n + d * 10 ** p, 0, 9999); last = P - 1 - p; draw();
  });
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    last = -1;
    if (b.dataset.x === 'rand') n = Math.floor(Math.random() * 9999) + 1;
    if (b.dataset.x === 'zero') n = 0;
    if (b.dataset.x === 'year') n = new Date().getFullYear();
    draw();
  });
  draw();
});
