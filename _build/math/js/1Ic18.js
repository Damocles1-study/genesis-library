/* ---------- 第十八章：直方图变细、高尔顿板 ---------- */
function normPdf(x, m, s){ return Math.exp(-((x - m) ** 2) / (2 * s * s)) / (Math.sqrt(2 * Math.PI) * s); }
function normCdf(x){ /* 阿布拉莫维茨-斯特根的近似，误差 < 1e-7 */ const t = 1 / (1 + .2316419 * Math.abs(x)), d = .3989423 * Math.exp(-x * x / 2); const p = d * t * (.3193815 + t * (-.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return x > 0 ? 1 - p : p; }
dev('#histFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const R = rng(18), M = 140, S = 7, data = [];
  for (let i = 0; i < 2000; i++) { const u = 1 - R(), v = R(); data.push(M + S * Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v)); }
  let B = 5, lo = 133, hi = 147;
  const X0 = 30, X1 = 620, A = 110, Z = 170, xs = v => X0 + (v - A) / (Z - A) * (X1 - X0);
  function draw(){
    const a = Math.min(lo, hi), b = Math.max(lo, hi), bins = {};
    data.forEach(v => { const k = Math.floor((v - A) / B); bins[k] = (bins[k] || 0) + 1; });
    const peak = normPdf(M, M, S), Ymax = 200, sc = 180 / (peak * 1.15);
    let h = '<rect x="' + xs(a).toFixed(1) + '" y="10" width="' + (xs(b) - xs(a)).toFixed(1) + '" height="190" fill="var(--hl)"/>';
    Object.keys(bins).forEach(k => { const d = bins[k] / 2000 / B, x = xs(A + k * B), w = xs(A + (+k + 1) * B) - x; if (x < X0 - 1 || x > X1) return; h += '<rect x="' + x.toFixed(1) + '" y="' + (Ymax - d * sc).toFixed(1) + '" width="' + Math.max(1, w - 1).toFixed(1) + '" height="' + (d * sc).toFixed(1) + '" fill="var(--ter)" opacity=".7"/>'; });
    let p = ''; for (let v = A; v <= Z; v += .5) p += (v === A ? 'M' : 'L') + xs(v).toFixed(1) + ' ' + (Ymax - normPdf(v, M, S) * sc).toFixed(1);
    h += '<path d="' + p + '" fill="none" stroke="var(--red)" stroke-width="2"/><line x1="' + X0 + '" x2="' + X1 + '" y1="' + Ymax + '" y2="' + Ymax + '" stroke="var(--rule)"/>';
    for (let v = 110; v <= 170; v += 10) h += txt(xs(v), 216, v, {s: 11});
    h += txt(X1, 232, '身高（厘米）', {a: 'end', s: 11, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    const inside = data.filter(v => v >= a && v <= b).length / 2000, area = normCdf((b - M) / S) - normCdf((a - M) / S);
    say.innerHTML = a + ' 到 ' + b + ' 厘米之间：两千人里有 <b>' + (inside * 100).toFixed(1) + '%</b>，曲线下的面积是 ' + (area * 100).toFixed(1) + '%。' + (a === 133 && b === 147 ? '这正是平均 140 ± 1 个标准差（7 厘米），约 68%。' : a === 126 && b === 154 ? '平均 ± 2 个标准差，约 95%。' : '') + ' 每段 ' + B + ' 厘米：段越细，柱子越像曲线，但每段的人也越少、越参差。';
  }
  slider('hsB', v => v + ' 厘米', v => { B = v; draw(); });
  slider('hsL', v => v + ' 厘米', v => { lo = v; draw(); });
  slider('hsR', v => v + ' 厘米', v => { hi = v; draw(); });
});
dev('#galtonFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let N = 10, bins = [], total = 0, last = null;
  function draw(){
    const W = 600, X0 = 20, dx = W / (N + 1), rowH = 150 / N;
    let h = '';
    for (let r = 0; r < N; r++) for (let k = 0; k <= r; k++) { const x = X0 + W / 2 + (k - r / 2) * dx; h += '<circle cx="' + x.toFixed(1) + '" cy="' + (14 + r * rowH).toFixed(1) + '" r="3" fill="var(--ink-3)"/>'; }
    if (last) { let x = X0 + W / 2, pts = [[x, 4]]; last.forEach((s, r) => { x += (s ? .5 : -.5) * dx; pts.push([x, 14 + (r + .5) * rowH]); }); h += '<polyline points="' + pts.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="2"/>'; }
    const mx = Math.max(1, ...bins), base = 290, H = 110;
    for (let k = 0; k <= N; k++) {
      const x = X0 + W / 2 + (k - N / 2) * dx, hgt = (bins[k] || 0) / mx * H;
      h += '<rect x="' + (x - dx * .42).toFixed(1) + '" y="' + (base - hgt).toFixed(1) + '" width="' + (dx * .84).toFixed(1) + '" height="' + hgt.toFixed(1) + '" fill="var(--ter)" opacity=".8"/>';
      if (total) { let c = 1; for (let i = 1; i <= k; i++) c = c * (N - k + i) / i; const e = c / 2 ** N * total / mx * H; h += '<line x1="' + (x - dx * .45).toFixed(1) + '" x2="' + (x + dx * .45).toFixed(1) + '" y1="' + (base - e).toFixed(1) + '" y2="' + (base - e).toFixed(1) + '" stroke="var(--red)" stroke-width="2"/>'; }
    }
    svg.innerHTML = h;
    say.innerHTML = total ? '放了 ' + total + ' 个球。红线是算出来的（二项分布 B(' + N + ', 1/2)，中间那格的机会 C(' + N + ', ' + Math.floor(N / 2) + ')/2^' + N + ' 最大）。走到最边上要每次都往同一边弹，只有一条走法；走到中间的走法最多。' : '还没放球。';
  }
  slider('gtN', null, v => { N = v; bins = []; total = 0; last = null; draw(); });
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    const n = +b.dataset.x;
    if (!n) { bins = []; total = 0; last = null; draw(); return; }
    for (let t = 0; t < n; t++) { const s = Array.from({length: N}, () => Math.random() < .5 ? 1 : 0), k = s.reduce((a, c) => a + c, 0); bins[k] = (bins[k] || 0) + 1; total++; last = s; }
    draw();
  });
});
