/* ---------- 第二十三章：综合分数、换一批题 ---------- */
dev('#pdmsFig', fig => {
  const P = {'匀速（不管别人）': [0.59, 0.77, 0.57, 1.00], 'IDM 跟车': [0.96, 0.79, 0.96, 0.74], 'IDM + 小心': [0.973, 0.78, 0.97, 0.72], '一直慢慢挪': [0.993, 0.46, 0.98, 0.02]};
  let nc = 1, ep = .8, tt = 1, c = 1;
  const names = Object.keys(P);
  btnRow($('.btns', fig), names, -1, i => { const v = P[names[i]]; $('#pdNC').value = v[0]; $('#pdEP').value = v[1]; $('#pdTT').value = v[2]; $('#pdC').value = v[3]; ['pdNC', 'pdEP', 'pdTT', 'pdC'].forEach(id => $('#' + id).dispatchEvent(new Event('input'))); });
  function draw(){
    const s = nc * (5 * ep + 5 * tt + 2 * c) / 12;
    $('.eqv', fig).innerHTML = '综合分数 = 不撞 ' + nc.toFixed(2) + ' × 不出界 1 × (5 × ' + ep.toFixed(2) + ' + 5 × ' + tt.toFixed(2) + ' + 2 × ' + c.toFixed(2) + ') ÷ 12 = <b>' + s.toFixed(3) + '</b>';
    $('.say', fig).textContent = '一段一段算的时候，“不撞”只有 0 和 1：撞了，这一段就是 0 分，前进得再多也没用。这里把它当成多段的平均（不撞的比例）来演示，只是近似：真正的平均分要一段一段算完再平均。';
  }
  slider('pdNC', v => (+v).toFixed(2), v => { nc = +v; draw(); });
  slider('pdEP', v => (+v).toFixed(2), v => { ep = +v; draw(); });
  slider('pdTT', v => (+v).toFixed(2), v => { tt = +v; draw(); });
  slider('pdC', v => (+v).toFixed(2), v => { c = +v; draw(); });
});

dev('#ciFig', fig => {
  const svg = $('svg', fig);
  let N = 50, p = 0.03;
  function draw(){
    const r = rng(N * 7 + Math.round(p * 1000)), M = [];
    for (let k = 0; k < 400; k++) { let h = 0; for (let i = 0; i < N; i++) if (r() < p) h++; M.push(h / N); }
    const bins = new Array(26).fill(0); M.forEach(m => bins[Math.min(25, Math.floor(m / 0.01))]++);
    const mx = Math.max(...bins);
    let h = '';
    bins.forEach((b, i) => { h += '<rect x="' + (40 + i * 19) + '" y="' + (190 - b / mx * 160) + '" width="17" height="' + (b / mx * 160) + '" fill="var(--ter)" opacity=".75"/>'; });
    const X = v => 40 + v / 0.01 * 19;
    h += '<line x1="' + X(p) + '" x2="' + X(p) + '" y1="22" y2="192" stroke="var(--main)" stroke-width="2"/>' + txt(X(p) + 4, 20, '真实 ' + (p * 100).toFixed(0) + '%', {s: 11, a: 'start', c: 'var(--main)'});
    [0, 5, 10, 15, 20, 25].forEach(v => { h += txt(X(v / 100), 208, v + '%', {s: 10, c: 'var(--ink-3)', halo: false}); });
    h += txt(290, 226, '一次评测量到的撞车比例（重复考 400 次）', {s: 11, c: 'var(--ink-3)', halo: false});
    svg.innerHTML = h;
    const s = [...M].sort((a, b) => a - b), lo = s[10], hi = s[389], zero = M.filter(m => m === 0).length;
    $('.say', fig).textContent = '每次考 ' + N + ' 个场景：量到的撞车比例 95% 落在 ' + (lo * 100).toFixed(1) + '% 到 ' + (hi * 100).toFixed(1) + '% 之间；有 ' + zero + ' 次一个都没撞（' + (zero / 4).toFixed(0) + '%）。场景越多，柱子越窄。';
  }
  slider('ciN', v => v + ' 个', v => { N = +v; draw(); });
  slider('ciP', v => (v * 100).toFixed(0) + '%', v => { p = +v; draw(); });
});
