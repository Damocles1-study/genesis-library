/* ---------- 第十八章：PID、四种横向控制 ---------- */
dev('#pidFig', fig => {
  const svg = $('svg', fig);
  let kp = .5, ki = 0, slope = 1;
  function draw(){
    const dt = .02, V = []; let v = 5, I = 0;
    for (let k = 0; k < 1500; k++) { const e = 10 - v; I += e * dt; const a = clamp(kp * e + ki * I, -6, 3); v += (a - slope) * dt; if (k % 10 === 0) V.push(v); }
    lineChart(svg, [{v: V, c: 'var(--main)'}, {v: V.map(() => 10), c: 'var(--ink-3)', dash: '4 3', w: 1}], {lo: 0, hi: 14, xl: [[0, '0 秒'], [50, '10 秒'], [100, '20 秒'], [149, '30 秒']], yf: x => x.toFixed(0)});
    const ov = Math.max(...V) - 10, last = V[V.length - 1];
    $('.say', fig).textContent = '30 秒后 ' + last.toFixed(2) + ' 米/秒' + (Math.abs(last - 10) > .05 ? '，还差 ' + (10 - last).toFixed(2) + (ki === 0 && slope ? '（只用比例：差值 × kp = 坡的拉力，' + (slope / kp).toFixed(2) + '）' : '') : '，追上了') + '；最多冲过头 ' + Math.max(0, ov).toFixed(2) + ' 米/秒。';
  }
  slider('pdP', v => (+v).toFixed(1), v => { kp = +v; draw(); });
  slider('pdI', v => (+v).toFixed(1), v => { ki = +v; draw(); });
  btnRow($('.btns', fig), ['上坡（一直往后拉 1 米/秒²）', '平路'], 0, i => { slope = i ? 0 : 1; draw(); });
});

dev('#ctlFig', fig => {
  const svg = $('svg', fig);
  const a = TOWN.roads.find(l => l.sn === '0,0' && l.en === '1,0');
  const ids = townRoute(a.id, l => l.kind === 'road' && l.sn === '2,1' && l.en === '2,2');
  const P = pathPts(ids), V = speedProfile(P, 12, 2.5, 2.0).map((v, i, arr) => i > arr.length - 30 ? Math.max(v, 3) : v);
  const hd = P.map((p, i) => { const j = Math.min(P.length - 1, i + 1), k = Math.max(0, j - 1); return Math.atan2(P[j][1] - P[k][1], P[j][0] - P[k][0]); });
  const kap = polyCurv(P).map((_, i, K) => { let s = 0, n = 0; for (let j = i - 2; j <= i + 2; j++) if (K[j] !== undefined) { s += K[j]; n++; } return s / n; });
  let mode = 0, delay = 0, Ld = 0;   // Ld = 0 表示前视 = 0.8 × 速度
  const m = mapper({x0: -14, y0: -14, x1: 134, y1: 134, W: 300, H: 300});
  btnRow($('.btns', fig), ['纯追踪', 'Stanley', '模型预测控制', '模型预测（模型里有延迟）'], 0, i => { mode = i; draw(); });
  function mpcK(v){
    const dt = .1, A = [[1, v * dt], [0, 1]], B = [0, v * dt / WB], Q = [1, 2], R = 4;
    let Pm = [[Q[0], 0], [0, Q[1]]], K = [0, 0];
    for (let n = 0; n < 20; n++) {
      const PB = [Pm[0][0] * B[0] + Pm[0][1] * B[1], Pm[1][0] * B[0] + Pm[1][1] * B[1]], s = R + B[0] * PB[0] + B[1] * PB[1];
      const PA = [[Pm[0][0] * A[0][0] + Pm[0][1] * A[1][0], Pm[0][0] * A[0][1] + Pm[0][1] * A[1][1]], [Pm[1][0] * A[0][0] + Pm[1][1] * A[1][0], Pm[1][0] * A[0][1] + Pm[1][1] * A[1][1]]];
      K = [(B[0] * PA[0][0] + B[1] * PA[1][0]) / s, (B[0] * PA[0][1] + B[1] * PA[1][1]) / s];
      const ABK = [[A[0][0] - B[0] * K[0], A[0][1] - B[0] * K[1]], [A[1][0] - B[1] * K[0], A[1][1] - B[1] * K[1]]];
      const N = [[0, 0], [0, 0]];
      for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) { let t = 0; for (let k = 0; k < 2; k++) for (let l = 0; l < 2; l++) t += A[k][i] * Pm[k][l] * ABK[l][j]; N[i][j] = (i === j ? Q[i] : 0) + t; }
      Pm = N;
    }
    return K;
  }
  function run(){
    const dt = .02, car = {x: P[0][0], y: P[0][1], yaw: hd[0], v: V[0], delta: 0, q: [], delay};
    let i = 0, I = 0, errs = [], tr = [], fail = false;
    for (let k = 0; k < 6000; k++) {
      i = nearestIdx(P, car.x, car.y, i);
      if (i >= P.length - 3) break;
      const e = latErr(P, i, car.x, car.y);
      let d;
      if (mode === 0) d = ppSteerJS(car, P, i, Ld || Math.max(3, .8 * car.v));
      else if (mode === 1) { const fx_ = car.x + WB * Math.cos(car.yaw), fy_ = car.y + WB * Math.sin(car.yaw), j = nearestIdx(P, fx_, fy_, i); d = wrapA(hd[j] - car.yaw) - Math.atan2(1.5 * latErr(P, j, fx_, fy_), car.v + 1); }
      else {
        let g = {x: car.x, y: car.y, yaw: car.yaw}, gi = i;
        if (mode === 3) { let gd = car.delta; car.q.forEach(qd => { gd += (clamp(qd, -MAXST, MAXST) - gd) * dt / .1; g.x += car.v * Math.cos(g.yaw) * dt; g.y += car.v * Math.sin(g.yaw) * dt; g.yaw = wrapA(g.yaw + car.v * Math.tan(gd) / WB * dt); }); gi = nearestIdx(P, g.x, g.y, i); }
        const ge = latErr(P, gi, g.x, g.y), K = mpcK(Math.max(car.v, 1)), j = Math.min(P.length - 1, gi + Math.round(Math.max(car.v, 1) * .3));
        d = Math.atan(WB * kap[j]) - (K[0] * ge + K[1] * wrapA(g.yaw - hd[gi]));
      }
      const ev = V[Math.min(V.length - 1, i + 4)] - car.v; I = clamp(I + ev * dt, -5, 5);
      bikeStep(car, d, ev + .3 * I, dt);
      errs.push(e); if (k % 5 === 0) tr.push([car.x, car.y]);
      if (Math.abs(e) > 4) { fail = true; break; }
    }
    return {errs, tr, fail};
  }
  function draw(){
    const r = run(), ox = 0;
    let h = townSVG(m, TOWN, {lanes: false}) + '<polyline points="' + polyStr(m, P) + '" fill="none" stroke="var(--ink-3)" stroke-width="2" stroke-dasharray="4 3"/>';
    h += '<polyline points="' + polyStr(m, r.tr) + '" fill="none" stroke="var(--main)" stroke-width="1.8"/>';
    // 右边：横向误差随时间
    const n = r.errs.length, X = i => 316 + i / Math.max(n, 1) * 230, Y = e => 150 - clamp(e, -2, 2) * 60;
    h += '<line x1="316" x2="546" y1="150" y2="150" stroke="var(--rule)"/><line x1="316" x2="546" y1="' + Y(1) + '" y2="' + Y(1) + '" stroke="var(--rule)" stroke-dasharray="3 3"/><line x1="316" x2="546" y1="' + Y(-1) + '" y2="' + Y(-1) + '" stroke="var(--rule)" stroke-dasharray="3 3"/>';
    h += txt(312, Y(1) + 4, '+1 米', {s: 10, a: 'end', c: 'var(--ink-3)', halo: false}) + txt(312, Y(-1) + 4, '−1 米', {s: 10, a: 'end', c: 'var(--ink-3)', halo: false}) + txt(431, 20, '横向误差（左正右负）', {s: 11, c: 'var(--ink-3)'});
    let pts = ''; for (let i = 0; i < n; i += 4) pts += X(i).toFixed(1) + ',' + Y(r.errs[i]).toFixed(1) + ' ';
    h += '<polyline points="' + pts + '" fill="none" stroke="var(--main)" stroke-width="1.4"/>';
    svg.innerHTML = h;
    const rms = Math.sqrt(r.errs.reduce((s, e) => s + e * e, 0) / Math.max(n, 1)), mx = Math.max(...r.errs.map(Math.abs));
    $('.say', fig).textContent = ['纯追踪', 'Stanley', '模型预测控制', '模型预测（模型里有延迟）'][mode] + '，方向盘延迟 ' + delay.toFixed(2) + ' 秒：' + (r.fail ? '偏出 4 米以上，停了。' : '横向误差均方根 ' + rms.toFixed(2) + ' 米，最大 ' + mx.toFixed(2) + ' 米。') + ' 网页里的数和主线略有不同（参考速度和细节不完全一样），规律一样。';
  }
  slider('ctD', v => (+v).toFixed(2) + ' 秒', v => { delay = +v; draw(); });
  slider('ctL', v => +v ? v + ' 米' : '0.8 × 车速', v => { Ld = +v; draw(); });
});
