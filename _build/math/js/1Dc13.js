/* ---------- 第十三章：钟面算术、物不知数、种子造岛 ---------- */
/* 和主线第 13 步同一个线性同余生成器、同一张造岛规则：同一个种子，网页和 Python 造出同一张岛 */
function makeIsland(seed){
  const m = 4294967296, a = 1664525, c = 1013904223;
  let x = ((Math.trunc(seed) % m) + m) % m;
  const rand = () => { x = (a * x + c) % m; return x / m; };
  const rows = [];
  for (let y = 0; y < 10; y++) {
    let row = '';
    for (let X = 0; X < 16; X++) {
      if (X === 0 || X === 15 || y === 0 || y === 9) { row += '~'; continue; }
      const d = ((X - 7.5) / 7) ** 2 + ((y - 4.5) / 4.2) ** 2, u = rand();
      if (u < d * 0.9) row += '~';
      else { const v = rand(); row += v < .7 ? '.' : v < .82 ? 'T' : v < .92 ? '#' : ':'; }
    }
    rows.push(row);
  }
  return rows;
}
dev('#clockFig', fig => {
  const svg = $('svg', fig), tab = $('[data-k="tab"]', fig), say = $('.say', fig);
  let n = 12, a = 23, b = 5, mul = false;
  btnRow($('[data-k="op"]', fig), ['加法', '乘法'], 0, i => { mul = i === 1; draw(); });
  const gcd = (p, q) => { while (q) [p, q] = [q, p % q]; return p; };
  function draw(){
    const r = mul ? (a * b) % n : (a + b) % n, P = k => [130 + 100 * Math.sin(k / n * 2 * Math.PI), 130 - 100 * Math.cos(k / n * 2 * Math.PI)];
    let h = '<circle cx="130" cy="130" r="112" fill="var(--card)" stroke="var(--ink-2)" stroke-width="2"/>';
    for (let k = 0; k < n; k++) { const [x, y] = P(k), on = k === r; h += '<circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="13" fill="' + (on ? 'var(--main)' : k === a % n ? 'color-mix(in srgb,var(--ter) 35%,var(--card))' : 'var(--paper-2)') + '"/>' + txt(x, y + 4.5, k, {s: 12, w: on, c: on ? 'var(--paper)' : 'var(--ink)', halo: false}); }
    const [hx, hy] = P(r); h += '<line x1="130" y1="130" x2="' + (130 + (hx - 130) * .72).toFixed(1) + '" y2="' + (130 + (hy - 130) * .72).toFixed(1) + '" stroke="var(--main)" stroke-width="4" stroke-linecap="round"/><circle cx="130" cy="130" r="5" fill="var(--main)"/>';
    svg.innerHTML = h;
    let t = '<table class="ttab"><tr><th>×</th>' + Array.from({length: n}, (_, j) => '<th>' + j + '</th>').join('') + '</tr>';
    for (let i = 0; i < n; i++) { const inv = gcd(i, n) === 1; t += '<tr' + (inv ? '' : ' style="opacity:.55"') + '><th>' + i + '</th>' + Array.from({length: n}, (_, j) => { const v = i * j % n; return '<td' + (v === 1 ? ' class="t" style="background:var(--hl)"' : '') + '>' + v + '</td>'; }).join('') + '</tr>'; }
    tab.innerHTML = t + '</table>';
    const invs = Array.from({length: n}, (_, i) => i).filter(i => gcd(i, n) === 1);
    say.innerHTML = a + (mul ? ' × ' : ' + ') + b + ' = ' + (mul ? a * b : a + b) + '，除以 ' + n + ' 余 <b>' + r + '</b>。' + (mul ? '' : '（先取余也一样：' + (a % n) + ' + ' + (b % n) + ' = ' + (a % n + b % n) + '，再取余还是 ' + r + '。）') + ' 乘法表里有 1 的行：' + invs.join('、') + (invs.length === n - 1 ? '：1 到 ' + (n - 1) + ' 全都有，因为 ' + n + ' 是质数。' : '：正好是和 ' + n + ' 没有公约数（除了 1）的那些。');
  }
  slider('ckN', null, v => { n = v; draw(); });
  slider('ckA', null, v => { a = v; draw(); });
  slider('ckB', null, v => { b = v; draw(); });
});
dev('#crtFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let r3 = 2, r5 = 3, r7 = 2;
  function draw(){
    let h = '', ans = -1;
    for (let k = 0; k < 105; k++) {
      const cx = 22 + (k % 15) * 40.5, cy = 22 + Math.floor(k / 15) * 32, a = k % 3 === r3, b = k % 5 === r5, c = k % 7 === r7;
      if (a && b && c) ans = k;
      h += '<rect x="' + (cx - 18) + '" y="' + (cy - 14) + '" width="36" height="28" rx="4" fill="' + (a && b && c ? 'var(--hl)' : 'var(--card)') + '" stroke="' + (a && b && c ? 'var(--main)' : 'var(--rule)') + '" stroke-width="' + (a && b && c ? 2 : 1) + '"/>' + txt(cx, cy + 1, k, {s: 11, halo: false, w: a && b && c});
      if (a) h += '<circle cx="' + (cx - 10) + '" cy="' + (cy + 9) + '" r="3" fill="var(--red)"/>';
      if (b) h += '<circle cx="' + cx + '" cy="' + (cy + 9) + '" r="3" fill="var(--ter)"/>';
      if (c) h += '<circle cx="' + (cx + 10) + '" cy="' + (cy + 9) + '" r="3" fill="var(--l2)"/>';
    }
    svg.innerHTML = h;
    say.innerHTML = '三个点都有的只有 <b>' + ans + '</b>。下一个答案是 ' + (ans + 105) + '，再下一个 ' + (ans + 210) + '……每隔 3 × 5 × 7 = 105 一个。红点每 3 格一个、青点每 5 格、蓝点每 7 格，三个“节拍”在 105 格里只碰头一次。';
  }
  slider('cr3', null, v => { r3 = v; draw(); });
  slider('cr5', null, v => { r5 = v; draw(); });
  slider('cr7', null, v => { r7 = v; draw(); });
});
dev('#seedFig', fig => {
  const inp = $('[data-k="seed"]', fig), map = $('[data-k="map"]', fig), say = $('.say', fig);
  const go = () => { const s = Math.trunc(+inp.value || 0), rows = makeIsland(s); isleDraw(map, isleGrid(rows), {}); const land = rows.join('').split('').filter(t => t !== '~').length; say.innerHTML = '种子 <b>' + s + '</b> 造的岛：陆地 ' + land + ' 格，树 ' + (rows.join('').split('T').length - 1) + ' 棵。（主线第 13 步用 Python 算同一个种子，会得到一模一样的岛。）'; };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; if (b.dataset.x === 'rand') inp.value = Math.floor(Math.random() * 100000); go(); });
  inp.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
  go();
});
