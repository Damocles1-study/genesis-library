/* ---------- 第十章：闭着眼睛开车、经纬度换成米 ---------- */
dev('#drFig', fig => {
  const svg = $('svg', fig);
  let bias = .5, scl = 2, fuse = false;
  const cars = spawnCars(TOWN, 1, 31), c = cars[0], dt = .05, truth = [];
  c.v = 8.5;
  let lastYaw = c.yaw;
  for (let k = 0; k < 1600; k++) {
    stepCar(c, dt);
    const yr = wrapA(c.yaw - lastYaw) / dt; lastYaw = c.yaw;
    truth.push([c.x, c.y, c.yaw, yr]);
  }
  const r = rng(4), noise = truth.map(() => [gaussR(r), gaussR(r)]);
  const gps = []; for (let k = 19; k < truth.length; k += 20) gps.push([k, truth[k][0] + gaussR(r) * 1.5, truth[k][1] + gaussR(r) * 1.5]);
  const xs = truth.map(p => p[0]), ys = truth.map(p => p[1]);
  const m = mapper({x0: Math.min(...xs) - 30, y0: Math.min(...ys) - 30, x1: Math.max(...xs) + 30, y1: Math.max(...ys) + 30, W: 560, H: 360});
  btnRow($('.btns', fig), ['只靠自己推', '融合卫星定位（不估零偏）', '融合并估零偏'], 0, i => { fuse = i; draw(); });
  function draw(){
    const b = rad(bias), s = 1 + scl / 100;
    // 航位推算 / 融合：一个简化的扩展卡尔曼，状态 (x, y, 朝向, 零偏)
    let x = truth[0][0], y = truth[0][1], th = truth[0][2], bh = 0;
    let Pm = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, .001, 0], [0, 0, 0, fuse === 2 ? 1e-4 : 0]];
    const est = [[x, y]], gk = {}; gps.forEach(g => gk[g[0]] = g);
    const v0 = 8.5;
    for (let k = 1; k < truth.length; k++) {
      const gyro = truth[k][3] + b + noise[k][0] * rad(.3), v = v0 * s;
      th += (gyro - bh) * dt; x += v * Math.cos(th) * dt; y += v * Math.sin(th) * dt;
      if (fuse) {
        const F = [[1, 0, -v * Math.sin(th) * dt, 0], [0, 1, v * Math.cos(th) * dt, 0], [0, 0, 1, -dt], [0, 0, 0, 1]];
        const FP = F.map(row => [0, 1, 2, 3].map(j => row.reduce((a, f, l) => a + f * Pm[l][j], 0)));
        Pm = FP.map(row => [0, 1, 2, 3].map(j => row.reduce((a, f, l) => a + f * F[j][l], 0)));
        Pm[0][0] += .02 * dt; Pm[1][1] += .02 * dt; Pm[2][2] += rad(.3) ** 2 * dt; if (fuse === 2) Pm[3][3] += 1e-9;
        if (gk[k]) {
          const R = 2.25, S = [[Pm[0][0] + R, Pm[0][1]], [Pm[1][0], Pm[1][1] + R]], det = S[0][0] * S[1][1] - S[0][1] * S[1][0];
          const Si = [[S[1][1] / det, -S[0][1] / det], [-S[1][0] / det, S[0][0] / det]];
          const K = [0, 1, 2, 3].map(i => [Pm[i][0] * Si[0][0] + Pm[i][1] * Si[1][0], Pm[i][0] * Si[0][1] + Pm[i][1] * Si[1][1]]);
          const yy = [gk[k][1] - x, gk[k][2] - y];
          x += K[0][0] * yy[0] + K[0][1] * yy[1]; y += K[1][0] * yy[0] + K[1][1] * yy[1];
          th += K[2][0] * yy[0] + K[2][1] * yy[1]; if (fuse === 2) bh += K[3][0] * yy[0] + K[3][1] * yy[1];
          const KH = [0, 1, 2, 3].map(i => [K[i][0], K[i][1], 0, 0]);
          Pm = Pm.map((row, i) => row.map((v_, j) => v_ - (KH[i][0] * Pm[0][j] + KH[i][1] * Pm[1][j])));
        }
      }
      est.push([x, y]);
    }
    let h = townSVG(m, TOWN, {lanes: false});
    h += '<polyline points="' + truth.map(p => P(m, p)).join(' ') + '" fill="none" stroke="var(--ink-3)" stroke-width="2"/>';
    if (fuse) gps.forEach(g => { h += '<circle cx="' + m.X(g[1]).toFixed(1) + '" cy="' + m.Y(g[2]).toFixed(1) + '" r="2.2" fill="var(--ter)" opacity=".7"/>'; });
    h += '<polyline points="' + est.map(p => P(m, p)).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="2"/>';
    svg.innerHTML = h;
    const e = est.map((p, k) => Math.hypot(p[0] - truth[k][0], p[1] - truth[k][1]));
    const mean = e.reduce((a, v) => a + v, 0) / e.length;
    $('.say', fig).textContent = '开了 80 秒：最后误差 ' + e[e.length - 1].toFixed(1) + ' 米，平均 ' + mean.toFixed(1) + ' 米。' + (fuse === 2 ? '估出的零偏 ' + deg(bh).toFixed(2) + '°/秒（设的是 ' + bias.toFixed(1) + '）。' : fuse === 1 ? '卫星定位把位置拉回来了，可零偏还在，每两次读数之间又歪出去一点。' : '');
  }
  slider('drB', v => (+v).toFixed(1) + '°/秒', v => { bias = +v; draw(); });
  slider('drS', v => (+v).toFixed(1) + '%', v => { scl = +v; draw(); });
});

dev('#phoneFig', fig => {
  const svg = $('svg', fig);
  slider('phLat', v => v + '°', lat => {
    const R = 6378137, perLat = rad(1e-5) * R, perLon = perLat * Math.cos(rad(lat));
    const X = d => 40 + d / 80 * 480, Y = v => 170 - v / 1.2 * 150;
    let h = '<line x1="40" x2="520" y1="170" y2="170" stroke="var(--rule)"/><line x1="40" x2="40" y1="20" y2="170" stroke="var(--rule)"/>';
    let p1 = '', p2 = '';
    for (let d = 0; d <= 80; d++) { p1 += (d ? ' ' : '') + X(d) + ',' + Y(perLat).toFixed(1); p2 += (d ? ' ' : '') + X(d) + ',' + Y(rad(1e-5) * R * Math.cos(rad(d))).toFixed(1); }
    h += '<polyline points="' + p1 + '" fill="none" stroke="var(--ter)" stroke-width="2" stroke-dasharray="5 3"/><polyline points="' + p2 + '" fill="none" stroke="var(--main)" stroke-width="2"/>';
    h += '<circle cx="' + X(lat) + '" cy="' + Y(perLon) + '" r="5" fill="var(--main)"/>';
    for (let d = 0; d <= 80; d += 20) h += txt(X(d), 186, d + '°', {s: 10.5, c: 'var(--ink-3)', halo: false});
    h += txt(46, 30, '0.00001° 有多少米', {s: 11, a: 'start', c: 'var(--ink-3)'}) + txt(500, Y(perLat) - 6, '纬度方向', {s: 11, a: 'end', c: 'var(--ter)'}) + txt(500, Y(perLon) + (lat > 60 ? -8 : 16), '经度方向', {s: 11, a: 'end', c: 'var(--main)'});
    svg.innerHTML = h;
    $('.say', fig).textContent = '北纬 ' + lat + '°：纬度差 0.00001° ≈ ' + perLat.toFixed(2) + ' 米，经度差 0.00001° ≈ ' + perLon.toFixed(2) + ' 米。经纬度保留 5 位小数，精度大约 1 米；手机导出常有 7 位，那是显示的位数，不是它真的有那么准。';
  });
});
