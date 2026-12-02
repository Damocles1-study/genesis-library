/* ---------- 第十五章：扔骰子、扔豆子算 π ---------- */
/* 画一组频率柱和概率横线：labels、freq（0—1）、prob（0—1）*/
function barsVsProb(svg, labels, freq, prob, o){
  o = o || {}; const n = labels.length, W = 600, X0 = 30, bw = W / n, top = Math.max(...prob, ...freq, 0.01) * 1.15, H = 170, Y0 = 190;
  let h = '<line x1="' + X0 + '" y1="' + Y0 + '" x2="' + (X0 + W) + '" y2="' + Y0 + '" stroke="var(--rule)"/>';
  labels.forEach((l, i) => {
    const x = X0 + i * bw, fh = freq[i] / top * H, ph = prob[i] / top * H;
    h += '<rect x="' + (x + bw * .18).toFixed(1) + '" y="' + (Y0 - fh).toFixed(1) + '" width="' + (bw * .64).toFixed(1) + '" height="' + fh.toFixed(1) + '" rx="2" fill="var(--ter)" opacity=".75"/>';
    h += '<line x1="' + (x + bw * .08).toFixed(1) + '" x2="' + (x + bw * .92).toFixed(1) + '" y1="' + (Y0 - ph).toFixed(1) + '" y2="' + (Y0 - ph).toFixed(1) + '" stroke="var(--main)" stroke-width="2.5"/>';
    h += txt(x + bw / 2, Y0 + 16, l, {s: 12});
  });
  if (o.legend !== false) h += '<rect x="' + (X0 + 4) + '" y="6" width="12" height="10" fill="var(--ter)" opacity=".75"/>' + txt(X0 + 22, 15, '扔出来的频率', {a: 'start', s: 11}) + '<line x1="' + (X0 + 110) + '" x2="' + (X0 + 130) + '" y1="11" y2="11" stroke="var(--main)" stroke-width="2.5"/>' + txt(X0 + 136, 15, '算出来的概率', {a: 'start', s: 11});
  svg.innerHTML = h;
}
dev('#diceFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let two = false, cnt = {}, total = 0;
  const lab = () => two ? Array.from({length: 11}, (_, i) => i + 2) : [1, 2, 3, 4, 5, 6];
  const prob = s => two ? (6 - Math.abs(s - 7)) / 36 : 1 / 6;
  function draw(){
    const L = lab();
    barsVsProb(svg, L, L.map(s => total ? (cnt[s] || 0) / total : 0), L.map(prob));
    if (!total) { say.innerHTML = '还没扔。'; return; }
    const worst = L.reduce((m, s) => Math.max(m, Math.abs((cnt[s] || 0) / total - prob(s))), 0);
    say.innerHTML = '扔了 ' + total.toLocaleString() + ' 次。' + (two ? '和是 7 的频率 ' + ((cnt[7] || 0) / total).toFixed(3) + '（概率 1/6 ≈ 0.167），和是 2 的频率 ' + ((cnt[2] || 0) / total).toFixed(3) + '（概率 1/36 ≈ 0.028）。' : '出 6 的频率 ' + ((cnt[6] || 0) / total).toFixed(3) + '（概率 ≈ 0.167）。') + '频率和概率最多差 ' + worst.toFixed(3) + '。';
  }
  btnRow($('[data-k="mode"]', fig), ['一个骰子', '两个骰子（看点数和）'], 0, i => { two = i === 1; cnt = {}; total = 0; draw(); });
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-n]'); if (!b) return;
    const n = +b.dataset.n;
    if (!n) { cnt = {}; total = 0; draw(); return; }
    for (let k = 0; k < n; k++) { const s = (1 + Math.floor(Math.random() * 6)) + (two ? 1 + Math.floor(Math.random() * 6) : 0); cnt[s] = (cnt[s] || 0) + 1; }
    total += n; draw();
  });
  draw();
});
dev('#piFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  let pts = [], hit = 0, total = 0, hist = [];
  const S = 270, X0 = 10, Y0 = 10;
  function draw(){
    let h = '<rect x="' + X0 + '" y="' + Y0 + '" width="' + S + '" height="' + S + '" fill="var(--card)" stroke="var(--ink-2)"/><path d="M' + X0 + ' ' + Y0 + ' A' + S + ' ' + S + ' 0 0 1 ' + (X0 + S) + ' ' + (Y0 + S) + '" fill="none" stroke="var(--main)" stroke-width="1.5"/>';
    h += '<path d="M' + X0 + ' ' + (Y0 + S) + ' L' + X0 + ' ' + Y0 + ' A' + S + ' ' + S + ' 0 0 1 ' + (X0 + S) + ' ' + (Y0 + S) + ' Z" fill="color-mix(in srgb,var(--main) 10%,transparent)"/>';
    pts.slice(-3000).forEach(([x, y]) => { const inn = x * x + y * y <= 1; h += '<circle cx="' + (X0 + x * S).toFixed(1) + '" cy="' + (Y0 + S - y * S).toFixed(1) + '" r="1.6" fill="' + (inn ? 'var(--red)' : 'var(--ter)') + '"/>'; });
    const GX = 310, GW = 320, GY = 20, GH = 250;
    h += '<line x1="' + GX + '" y1="' + (GY + GH / 2) + '" x2="' + (GX + GW) + '" y2="' + (GY + GH / 2) + '" stroke="var(--main)" stroke-dasharray="4 3"/>' + txt(GX + GW, GY + GH / 2 - 5, 'π = 3.14159…', {a: 'end', s: 11, c: 'var(--main)'});
    if (hist.length > 1) { const maxN = Math.log10(hist[hist.length - 1][0]); h += '<polyline fill="none" stroke="var(--ink-2)" stroke-width="1.5" points="' + hist.map(([n, e]) => (GX + Math.log10(n) / Math.max(1, maxN) * GW).toFixed(1) + ',' + (GY + GH / 2 - Math.max(-1, Math.min(1, (e - Math.PI) / .5)) * GH / 2).toFixed(1)).join(' ') + '"/>'; }
    h += txt(GX, GY + GH + 14, '扔的个数（对数刻度）→', {a: 'start', s: 11, c: 'var(--ink-3)'}) + txt(GX, GY - 6, '估计值（上下各 0.5）', {a: 'start', s: 11, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    const est = total ? 4 * hit / total : 0;
    kv(kvb, [['扔了', total.toLocaleString() + ' 颗'], ['落在圆里', hit.toLocaleString() + ' 颗'], ['估计的 π', total ? est.toFixed(4) : '—'], ['误差', total ? Math.abs(est - Math.PI).toFixed(4) : '—']]);
    say.innerHTML = total ? '4 × ' + hit + ' ÷ ' + total + ' = ' + est.toFixed(4) + '。' + (total >= 10000 ? '扔了一万多颗，也只准到小数点后两位左右：误差大约按 1 ÷ √扔的个数 缩小。' : '多扔一些。') : '还没扔。';
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-n]'); if (!b) return;
    const n = +b.dataset.n;
    if (!n) { pts = []; hit = total = 0; hist = []; draw(); return; }
    for (let k = 0; k < n; k++) { const x = Math.random(), y = Math.random(); pts.push([x, y]); if (x * x + y * y <= 1) hit++; total++; if ((total & (total - 1)) === 0 || total % 500 === 0) hist.push([total, 4 * hit / total]); }
    if (pts.length > 3000) pts = pts.slice(-3000);
    draw();
  });
  draw();
});
