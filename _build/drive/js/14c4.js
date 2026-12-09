/* ---------- 第四章：外参误差、时间同步、去畸变 ---------- */
function imgFrame(W, H, label){ return '<rect x="0.5" y="0.5" width="' + (W - 1) + '" height="' + (H - 1) + '" fill="var(--paper-2)" stroke="var(--rule)"/>' + (label ? txt(8, 16, label, {s: 11, a: 'start', c: 'var(--ink-3)'}) : ''); }
dev('#extFig', fig => {
  const svg = $('svg', fig), F = 400, CX = 320, CY = 150, W = 640, H = 300;
  let ey = .5, et = 0, D = 20;
  const prj = (X, Y, Z) => [F * X / Z + CX, F * Y / Z + CY];
  function draw(){
    const xl = -.3, Yt = 1.45 - 1.6, Yb = 1.45;      // 车尾：横向 −1.25…0.65，高 0…1.6 米
    const corn = [[xl - .95, Yt], [xl + .95, Yt], [xl + .95, Yb], [xl - .95, Yb]].map(([X, Y]) => prj(X, Y, D));
    let h = imgFrame(W, H, '相机照片（局部）');
    h += '<polygon points="' + corn.map(p => p.map(v => v.toFixed(1)).join(',')).join(' ') + '" fill="var(--ter)" opacity=".25" stroke="var(--ter)" stroke-width="1.5"/>';
    const e = rad(ey), dx = et / 100;
    let sum = 0, n = 0;
    for (let i = 0; i < 6; i++) for (let j = 0; j < 3; j++) {
      const X = xl - .85 + 1.7 * i / 5, Y = 1.45 - (0.25 + 0.55 * j), Z = D;
      const t = prj(X, Y, Z);
      const X2 = Math.cos(e) * X + Math.sin(e) * Z + dx, Z2 = -Math.sin(e) * X + Math.cos(e) * Z;
      const q = prj(X2, Y, Z2);
      sum += Math.hypot(q[0] - t[0], q[1] - t[1]); n++;
      h += '<circle cx="' + t[0].toFixed(1) + '" cy="' + t[1].toFixed(1) + '" r="2" fill="var(--ink-3)"/>';
      h += '<circle cx="' + q[0].toFixed(1) + '" cy="' + q[1].toFixed(1) + '" r="3.2" fill="var(--main)"/>';
    }
    h += txt(CX, H - 14, '灰点：外参准确时的位置　橙点：带误差的外参投出来的位置', {s: 11.5, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    const lat = D * Math.tan(e) + dx;
    $('.say', fig).textContent = '照片上平均偏 ' + (sum / n).toFixed(1) + ' 像素（车尾在照片上宽约 ' + (F * 1.9 / D).toFixed(0) + ' 像素）。换到三维里，这些点横向偏了 ' + Math.abs(lat).toFixed(2) + ' 米。把距离拉远：旋转误差的像素偏移几乎不变，三维偏移却越来越大。';
  }
  slider('exY', v => v.toFixed(1) + '°', v => { ey = v; draw(); });
  slider('exT', v => v + ' 厘米', v => { et = v; draw(); });
  slider('exD', v => v + ' 米', v => { D = v; draw(); });
});

dev('#syncFig', fig => {
  const svg = $('svg', fig), F = 400, CX = 320, CY = 205;
  let dt = .05, w = .3, v = 10, interp = false;
  btnRow($('.btns', fig), ['不管时差', '按时间插值位姿'], 0, i => { interp = !!i; draw(); });
  const car = [[18, 2.5], [22.5, 2.5], [22.5, 4.4], [18, 4.4]];   // 世界系里一辆停着的车（自车 t=0 在原点朝 +x）
  function toBody(p, t){
    const th = w * t, x = w > 1e-6 ? v / w * Math.sin(th) : v * t, y = w > 1e-6 ? v / w * (1 - Math.cos(th)) : 0;
    const dx = p[0] - x, dy = p[1] - y, c = Math.cos(th), s = Math.sin(th);
    return [c * dx + s * dy, -s * dx + c * dy];
  }
  const prj = (b, z) => [F * (-b[1]) / (b[0] - 1.8) + CX, F * (1.45 - z) / (b[0] - 1.8) + CY];
  function draw(){
    let h = '';
    const T0 = 40, T1 = 600, X = ms => T0 + (ms + 50) / 250 * (T1 - T0);
    h += '<line x1="' + T0 + '" x2="' + T1 + '" y1="40" y2="40" stroke="var(--ink-3)"/>';
    for (let ms = -50; ms <= 200; ms += 50) h += '<line x1="' + X(ms) + '" x2="' + X(ms) + '" y1="36" y2="44" stroke="var(--ink-3)"/>' + txt(X(ms), 60, ms + ' ms', {s: 10.5, c: 'var(--ink-3)'});
    h += '<rect x="' + (X(0) - 5) + '" y="22" width="10" height="16" fill="var(--main)"/>' + txt(X(0), 16, '激光雷达', {s: 11, c: 'var(--main)'});
    h += '<rect x="' + (X(dt * 1000) - 5) + '" y="42" width="10" height="16" fill="var(--ter)"/>' + txt(X(dt * 1000), 76, '相机', {s: 11, c: 'var(--ter)'});
    const top = 90, Hh = 230;
    h += '<g transform="translate(0,' + top + ')">' + imgFrame(640, Hh, '相机在 t = Δ 拍的照片');
    const zs = [0.2, 0.7, 1.2, 1.6];
    const truePts = [], lidPts = [];
    car.forEach(p => zs.forEach(z => { truePts.push(prj(toBody(p, dt), z)); lidPts.push(prj(interp ? toBody(p, dt) : toBody(p, 0), z)); }));
    const cb = car.map(p => toBody(p, dt));
    const quad = (z0, z1) => [prj(cb[0], z0), prj(cb[3], z0), prj(cb[3], z1), prj(cb[0], z1)];
    h += '<polygon points="' + quad(0, 1.6).map(p => p[0].toFixed(1) + ',' + (p[1] - 105).toFixed(1)).join(' ') + '" fill="var(--ter)" opacity=".25" stroke="var(--ter)"/>';
    let sum = 0;
    lidPts.forEach((q, i) => { sum += Math.hypot(q[0] - truePts[i][0], q[1] - truePts[i][1]); h += '<circle cx="' + q[0].toFixed(1) + '" cy="' + (q[1] - 105).toFixed(1) + '" r="3" fill="var(--main)"/>'; });
    h += '</g>';
    svg.innerHTML = h;
    const avg = sum / lidPts.length;
    $('.say', fig).textContent = (interp ? '按两个时刻的位姿把激光点挪到相机拍照的时刻：' : '直接把 t = 0 的激光点当成 t = Δ 的：') + '平均偏 ' + avg.toFixed(1) + ' 像素。' + (!interp && w > 0 && dt > 0 ? '其中大部分来自转弯：Δ 时间里车头转了 ' + deg(w * dt).toFixed(1) + '°。' : '');
  }
  slider('syD', x => x + ' ms', x => { dt = x / 1000; draw(); });
  slider('syW', x => x.toFixed(2) + ' 弧度/秒', x => { w = x; draw(); });
  slider('syV', x => x + ' 米/秒', x => { v = x; draw(); });
});

dev('#deskewFig', fig => {
  const svg = $('svg', fig), m = mapper({x0: -24, y0: -13, x1: 24, y1: 13, W: 560, H: 300});
  let v = 10, fix = false;
  btnRow($('.btns', fig), ['不去畸变', '去畸变'], 0, i => { fix = !!i; draw(); });
  const room = {x: 0, y: 0, yaw: 0, l: 40, w: 24};
  function draw(){
    const T = .1, N = 720, pts = [];
    for (let k = 0; k < N; k++) {
      const t = k / N * T, a = Math.PI + 2 * Math.PI * k / N, ex = v * t;      // 车沿 +x 走；这一刻车在 (ex, 0)
      const dx = Math.cos(a), dy = Math.sin(a);
      let best = Infinity;
      [[20, null], [-20, null], [null, 12], [null, -12]].forEach(([wx, wy]) => {
        const tt = wx !== null ? (Math.abs(dx) < 1e-9 ? Infinity : (wx - ex) / dx) : (Math.abs(dy) < 1e-9 ? Infinity : wy / dy);
        if (tt > 0 && tt < best) best = tt;
      });
      const wpx = ex + dx * best, wpy = dy * best;
      const raw = [wpx - ex, wpy], fixed = [wpx - v * T, wpy];   // 原始：按自己那一刻的车身系；去畸变：统一到一圈结束时
      pts.push(fix ? fixed : raw);
    }
    let h = '<polygon points="' + polyStr(m, corners({x: -v * .1, y: 0, yaw: 0, l: 40, w: 24})) + '" fill="none" stroke="var(--ink-3)" stroke-width="5" opacity=".25"/>';
    pts.forEach(p => { h += '<circle cx="' + m.X(p[0]).toFixed(1) + '" cy="' + m.Y(p[1]).toFixed(1) + '" r="1.3" fill="var(--main)"/>'; });
    h += carSVG(m, {x: 0, y: 0, yaw: 0, l: 4.5, w: 1.9}, 'var(--ter)');
    h += txt(m.X(-21), m.Y(0), '一圈从这里开始 ↓', {s: 11, a: 'start', c: 'var(--ink-3)'});
    svg.innerHTML = h;
    void room;
    $('.say', fig).textContent = fix ? '每个点用扫到它那一刻的车位置变到世界系，再统一变到一圈结束时的车身系：四面墙重新对齐（灰色宽线是墙的真实位置）。' :
      '一圈 0.1 秒里车走了 ' + (v * .1).toFixed(1) + ' 米。后墙的点一半是一圈开始时扫的，一半是结束时扫的，中间裂开了一道 ' + (v * .1).toFixed(1) + ' 米的“接缝”；左右两面墙也被拉斜了。';
  }
  slider('dkV', x => x + ' 米/秒', x => { v = x; draw(); });
});
