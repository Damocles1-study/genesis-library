/* ---------- 第八章：两条钟形曲线、跟一辆车 ---------- */
dev('#fuseFig', fig => {
  const svg = $('svg', fig);
  let sa = .5, sb = .3, a = 10.4, b = 9.8, drag = null;
  const X = v => 40 + (v - 7) / 6 * 490, Xi = px => 7 + (px - 40) / 490 * 6, base = 200;
  const pdf = (x, m, s) => Math.exp(-.5 * ((x - m) / s) ** 2) / (s * Math.sqrt(2 * Math.PI));
  function draw(){
    const va = sa * sa, vb = sb * sb, k = va / (va + vb), m = a + k * (b - a), s = Math.sqrt(va * vb / (va + vb));
    const top = Math.max(pdf(0, 0, Math.min(sa, sb, s)), .5), Y = p => base - p / top * 170;
    const curve = (mu, sd) => { let p = ''; for (let i = 0; i <= 200; i++) { const x = 7 + i * .03; p += (i ? ' ' : '') + X(x).toFixed(1) + ',' + Y(pdf(x, mu, sd)).toFixed(1); } return p; };
    let h = '<line x1="40" x2="530" y1="' + base + '" y2="' + base + '" stroke="var(--rule)"/>';
    for (let v = 7; v <= 13; v++) h += txt(X(v), base + 16, v + ' 米', {s: 10.5, c: 'var(--ink-3)', halo: false});
    h += '<polyline points="' + curve(a, sa) + '" fill="none" stroke="var(--main)" stroke-width="2"/>';
    h += '<polyline points="' + curve(b, sb) + '" fill="none" stroke="var(--ter)" stroke-width="2"/>';
    h += '<polyline points="' + curve(m, s) + '" fill="var(--ink)" fill-opacity=".08" stroke="var(--ink)" stroke-width="2.4"/>';
    h += '<circle class="hA" cx="' + X(a) + '" cy="' + Y(pdf(a, a, sa)) + '" r="7" fill="var(--paper)" stroke="var(--main)" stroke-width="2" style="cursor:grab"/>';
    h += '<circle class="hB" cx="' + X(b) + '" cy="' + Y(pdf(b, b, sb)) + '" r="7" fill="var(--paper)" stroke="var(--ter)" stroke-width="2" style="cursor:grab"/>';
    svg.innerHTML = h;
    $('.say', fig).textContent = '激光 ' + a.toFixed(2) + ' ± ' + sa.toFixed(2) + '，雷达 ' + b.toFixed(2) + ' ± ' + sb.toFixed(2) + ' → 合起来 ' + m.toFixed(2) + ' ± ' + s.toFixed(2) + ' 米。增益 K = ' + k.toFixed(2) + '：激光和雷达差的 ' + (b - a).toFixed(2) + ' 米，信了 ' + Math.round(k * 100) + '%。';
  }
  onDrag(svg, p => { const da = Math.abs(p[0] - X(a)), db = Math.abs(p[0] - X(b)); drag = da < db ? 'a' : 'b'; if (Math.min(da, db) > 30) return false; }, p => { const v = clamp(Xi(p[0]), 7.2, 12.8); if (drag === 'a') a = v; else b = v; draw(); }, () => { drag = null; });
  slider('fuA', v => (+v).toFixed(2) + ' 米', v => { sa = +v; draw(); });
  slider('fuB', v => (+v).toFixed(2) + ' 米', v => { sb = +v; draw(); });
});

dev('#kfFig', fig => {
  const svg = $('svg', fig);
  let lq = 0, gap = false;
  // 一辆车沿小镇开 40 秒（和主线不是同一辆，规则一样）
  const cars = spawnCars(TOWN, 1, 23), c = cars[0];
  c.v = 8;
  const truth = [], dt = .1;
  for (let k = 0; k < 400; k++) { stepCar(c, dt); truth.push([c.x, c.y]); }
  const r = rng(8), meas = truth.map(p => [p[0] + gaussR(r) * .5, p[1] + gaussR(r) * .5]);
  const xs = truth.map(p => p[0]), ys = truth.map(p => p[1]);
  const m = mapper({x0: Math.min(...xs) - 6, y0: Math.min(...ys) - 6, x1: Math.max(...xs) + 6, y1: Math.max(...ys) + 6, W: 560, H: 320});
  // 找一个刚要转弯的时刻，断 3 秒
  let g0 = 150;
  for (let k = 40; k < 360; k++) { const a1 = Math.atan2(truth[k][1] - truth[k - 1][1], truth[k][0] - truth[k - 1][0]), a2 = Math.atan2(truth[k + 20][1] - truth[k + 19][1], truth[k + 20][0] - truth[k + 19][0]); if (Math.abs(wrapA(a2 - a1)) > 1) { g0 = k; break; } }
  btnRow($('.btns', fig), ['检测一直都有', '转弯前断 3 秒'], 0, i => { gap = !!i; draw(); });
  function draw(){
    const q = Math.pow(10, lq), fx_ = kf1(q, dt), fy_ = kf1(q, dt), R = .25;
    fx_.x = [meas[0][0], 0]; fy_.x = [meas[0][1], 0];
    const est = [[meas[0][0], meas[0][1], .5, .5]], nis = [];
    for (let k = 1; k < 400; k++) {
      fx_.predict(); fy_.predict();
      if (!(gap && k >= g0 && k < g0 + 30)) nis.push(fx_.update(meas[k][0], R) + fy_.update(meas[k][1], R));
      est.push([fx_.x[0], fy_.x[0], Math.sqrt(fx_.P[0][0]), Math.sqrt(fy_.P[0][0])]);
    }
    let h = '';
    h += '<polyline points="' + truth.map(p => P(m, p)).join(' ') + '" fill="none" stroke="var(--ink-3)" stroke-width="1"/>';
    meas.forEach((p, k) => { if (!(gap && k >= g0 && k < g0 + 30)) h += '<circle cx="' + m.X(p[0]).toFixed(1) + '" cy="' + m.Y(p[1]).toFixed(1) + '" r="1.5" fill="var(--ink-3)" opacity=".55"/>'; });
    h += '<polyline points="' + est.map(e => P(m, e)).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="2"/>';
    est.forEach((e, k) => { if (k % 10 === 0 || (gap && k >= g0 && k < g0 + 30 && k % 5 === 0)) h += '<ellipse cx="' + m.X(e[0]).toFixed(1) + '" cy="' + m.Y(e[1]).toFixed(1) + '" rx="' + Math.max(2, 2 * e[2] * m.k).toFixed(1) + '" ry="' + Math.max(2, 2 * e[3] * m.k).toFixed(1) + '" fill="var(--main)" fill-opacity=".1" stroke="var(--main)" stroke-width=".8"/>'; });
    if (gap) h += txt(m.X(truth[g0][0]), m.Y(truth[g0][1]) - 12, '从这里断 3 秒', {s: 11, c: 'var(--red)'});
    svg.innerHTML = h;
    let se = 0, n = 0, eg = 0;
    est.forEach((e, k) => { if (k >= 20) { se += (e[0] - truth[k][0]) ** 2 + (e[1] - truth[k][1]) ** 2; n++; } });
    if (gap) eg = Math.hypot(est[g0 + 29][0] - truth[g0 + 29][0], est[g0 + 29][1] - truth[g0 + 29][1]);
    const mn = nis.slice(20).reduce((s, v) => s + v, 0) / Math.max(1, nis.length - 20);
    $('.say', fig).textContent = 'q = ' + q.toFixed(2) + '：位置误差（均方根）' + Math.sqrt(se / n).toFixed(2) + ' 米，平均 NIS ' + mn.toFixed(1) + (mn > 4 ? '（太自信了）' : mn < 1.3 ? '（太谨慎了）' : '（差不多对）') + '。' + (gap ? '断了 3 秒，最后那一刻误差 ' + eg.toFixed(1) + ' 米，椭圆长得很大。' : '') + ' 网页里的数和主线不完全一样（车、随机数不同），规律一样。';
  }
  slider('kfQ', v => 'q = ' + Math.pow(10, +v).toFixed(2), v => { lq = +v; draw(); });
});
