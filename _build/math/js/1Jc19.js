/* ---------- 第十九章：跑很多局、平均的分布 ---------- */
dev('#lawFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let p = .5, runs = null;
  const N = 2000, X0 = 40, W = 580, xs = i => X0 + i / N * W;
  function draw(){
    let h = '<line x1="' + X0 + '" x2="' + (X0 + W) + '" y1="200" y2="200" stroke="var(--rule)"/><line x1="' + X0 + '" x2="' + X0 + '" y1="10" y2="200" stroke="var(--rule)"/>';
    h += '<line x1="' + X0 + '" x2="' + (X0 + W) + '" y1="' + (200 - p * 190) + '" y2="' + (200 - p * 190) + '" stroke="var(--ink-2)" stroke-dasharray="5 4"/>' + txt(X0 - 4, 200 - p * 190 + 4, p, {a: 'end', s: 11});
    h += txt(X0 - 4, 14, '1', {a: 'end', s: 11}) + txt(X0 - 4, 204, '0', {a: 'end', s: 11}) + txt(X0 + W, 216, N + ' 次', {a: 'end', s: 11, c: 'var(--ink-3)'});
    h += '<line x1="' + X0 + '" x2="' + (X0 + W) + '" y1="275" y2="275" stroke="var(--rule)"/>' + txt(X0 - 4, 279, '0', {a: 'end', s: 11}) + txt(X0, 234, '正面比“应有的”多几次', {a: 'start', s: 11, c: 'var(--ink-3)'});
    if (runs) {
      const maxd = Math.max(10, ...runs.map(r => Math.max(...r.d.map(Math.abs))));
      runs.forEach((r, k) => {
        const c = PAL[k % PAL.length];
        let a = '', b = '';
        for (let i = 1; i <= N; i += (i < 100 ? 1 : 5)) { a += (i === 1 ? 'M' : 'L') + xs(i).toFixed(1) + ' ' + (200 - r.f[i] * 190).toFixed(1); b += (i === 1 ? 'M' : 'L') + xs(i).toFixed(1) + ' ' + (275 - r.d[i] / maxd * 40).toFixed(1); }
        h += '<path d="' + a + '" fill="none" stroke="' + c + '" stroke-width="1.4"/><path d="' + b + '" fill="none" stroke="' + c + '" stroke-width="1.2"/>';
      });
      h += txt(X0 - 4, 239, '+' + Math.round(maxd), {a: 'end', s: 10}) + txt(X0 - 4, 318, '−' + Math.round(maxd), {a: 'end', s: 10});
    }
    svg.innerHTML = h;
    if (runs) { const f10 = runs.map(r => r.f[10].toFixed(1)), fN = runs.map(r => r.f[N].toFixed(3)), dN = runs.map(r => Math.round(r.d[N])); say.innerHTML = '扔 10 次时五个人的比例：' + f10.join('、') + '；扔 ' + N + ' 次时：' + fN.join('、') + '，都挤到了 ' + p + ' 附近。可是“多出来的次数”是 ' + dN.join('、') + '：并没有回到 0。'; }
    else say.innerHTML = '点按钮开始。';
  }
  slider('lwP', v => (v / 100).toFixed(2), v => { p = v / 100; runs = null; draw(); });
  $('[data-x="run"]', fig).addEventListener('click', () => {
    runs = Array.from({length: 5}, () => { const f = [0], d = [0]; let h = 0; for (let i = 1; i <= N; i++) { if (Math.random() < p) h++; f[i] = h / i; d[i] = h - p * i; } return {f, d}; });
    draw();
  });
  draw();
});
dev('#cltFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const D = [
    {t: '骰子（平的）', g: () => 1 + Math.floor(Math.random() * 6), m: 3.5, s: Math.sqrt(35 / 12), lo: 1, hi: 6},
    {t: '很歪的（指数）', g: () => -Math.log(1 - Math.random()), m: 1, s: 1, lo: 0, hi: 5},
    {t: '只有 0 和 1（掉苹果，0.1）', g: () => Math.random() < .1 ? 1 : 0, m: .1, s: Math.sqrt(.09), lo: 0, hi: 1},
    {t: '两头多', g: () => Math.random() < .5 ? Math.random() * .2 : .8 + Math.random() * .2, m: .5, s: Math.sqrt(.25 * .64 + .04 / 12 * 0 + 0.0033), lo: 0, hi: 1}
  ];
  let k = 0, n = 1;
  btnRow($('[data-k="dist"]', fig), D.map(d => d.t), 0, i => { k = i; draw(); });
  function draw(){
    const d = D[k], reps = 5000, avg = [];
    for (let t = 0; t < reps; t++) { let s = 0; for (let i = 0; i < n; i++) s += d.g(); avg.push(s / n); }
    const B = 40, lo = d.lo, hi = d.hi, bins = Array(B).fill(0);
    avg.forEach(v => { const b = Math.min(B - 1, Math.max(0, Math.floor((v - lo) / (hi - lo) * B))); bins[b]++; });
    const X0 = 30, W = 590, bw = W / B, sd = d.s / Math.sqrt(n), dens = bins.map(c => c / reps / ((hi - lo) / B));
    const peak = Math.max(...dens, normPdf(d.m, d.m, sd)), sc = 170 / peak;
    let h = '';
    dens.forEach((v, i) => { h += '<rect x="' + (X0 + i * bw).toFixed(1) + '" y="' + (190 - v * sc).toFixed(1) + '" width="' + (bw - 1).toFixed(1) + '" height="' + (v * sc).toFixed(1) + '" fill="var(--ter)" opacity=".75"/>'; });
    if (n > 1 || k === 0) { let p = ''; for (let i = 0; i <= 200; i++) { const x = lo + (hi - lo) * i / 200; p += (i ? 'L' : 'M') + (X0 + (x - lo) / (hi - lo) * W).toFixed(1) + ' ' + (190 - normPdf(x, d.m, sd) * sc).toFixed(1); } h += '<path d="' + p + '" fill="none" stroke="var(--red)" stroke-width="2"/>'; }
    h += '<line x1="' + X0 + '" x2="' + (X0 + W) + '" y1="190" y2="190" stroke="var(--rule)"/>' + txt(X0, 206, lo, {s: 11}) + txt(X0 + W, 206, hi, {s: 11});
    svg.innerHTML = h;
    const m = avg.reduce((a, b) => a + b, 0) / reps, s = Math.sqrt(avg.reduce((a, b) => a + (b - m) ** 2, 0) / reps);
    say.innerHTML = '每次平均 ' + n + ' 个数，重复五千次：这些平均数的平均 ' + m.toFixed(3) + '（原来的期望 ' + d.m + '），标准差 ' + s.toFixed(3) + '（理论 σ/√n = ' + sd.toFixed(3) + '）。' + (n === 1 ? '现在就是原来的分布。把滑块往右拖。' : n >= 30 ? '已经很像钟形了：不管原来多歪。' : '');
  }
  slider('ctN', null, v => { n = v; draw(); });
});
