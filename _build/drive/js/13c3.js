/* ---------- 第三章：激光雷达、RANSAC、多普勒 ---------- */
dev('#lidarFig', fig => {
  const svg = $('svg', fig), V = {x0: -10, y0: -10, x1: 130, y1: 95, W: 560, H: 420}, m = mapper(V);
  const cars = spawnCars(TOWN, 16, 11).map((c, i) => ({x: c.x, y: c.y, yaw: c.yaw, l: 4.5, w: 1.9, id: 'c' + i}));
  const ego = {x: 22, y: -1.75, yaw: 0, l: 4.5, w: 1.9};
  let res = .4, rmax = 100, drag = false;
  const base = townSVG(m, TOWN, {lanes: false});
  function draw(){
    const obs = TOWN.statics.concat(cars), n = Math.round(360 / res), hits = new Array(obs.length).fill(0), pts = [];
    for (let k = 0; k < n; k++) {
      const a = k * res * Math.PI / 180, dx = Math.cos(a), dy = Math.sin(a);
      let best = rmax, who = -1;
      obs.forEach((b, i) => { const t = rayBox(ego.x, ego.y, dx, dy, b); if (t < best) { best = t; who = i; } });
      if (who >= 0) hits[who]++;
      pts.push([ego.x + dx * best, ego.y + dy * best, who]);
    }
    let h = base + '<polygon points="' + pts.map(p => P(m, p)).join(' ') + '" fill="var(--ter)" opacity=".09"/>';
    h += '<circle cx="' + m.X(ego.x) + '" cy="' + m.Y(ego.y) + '" r="' + (rmax * m.k).toFixed(1) + '" fill="none" stroke="var(--ter)" stroke-dasharray="3 4" opacity=".5"/>';
    cars.forEach((c, i) => { const k = TOWN.statics.length + i; h += carSVG(m, c, hits[k] ? 'var(--paper-2)' : 'none', ''); if (!hits[k]) h += '<polygon points="' + polyStr(m, corners(c)) + '" fill="none" stroke="var(--ink-3)" stroke-dasharray="2 2"/>'; });
    pts.forEach(p => { if (p[2] >= 0) h += '<circle cx="' + m.X(p[0]).toFixed(1) + '" cy="' + m.Y(p[1]).toFixed(1) + '" r="1.3" fill="' + (p[2] >= TOWN.statics.length ? 'var(--main)' : 'var(--ter)') + '"/>'; });
    h += carSVG(m, ego, 'var(--main)');
    svg.innerHTML = h;
    const rows = cars.map((c, i) => [Math.hypot(c.x - ego.x, c.y - ego.y), c.id, hits[TOWN.statics.length + i]]).filter(r => r[0] < 130).sort((a, b) => a[0] - b[0]);
    $('.lidList', fig).innerHTML = rows.map(r => '<div' + (r[2] ? '' : ' style="color:var(--ink-3)"') + '>' + r[1].padEnd(4, ' ') + ' ' + r[0].toFixed(0).padStart(3, ' ') + ' 米 ' + String(r[2]).padStart(3, ' ') + ' 个点</div>').join('');
    const zero = rows.filter(r => r[0] < rmax && !r[2]).length;
    $('.say', fig).textContent = '这一层一圈 ' + n + ' 束。量程内有 ' + zero + ' 辆车一个点都没有（虚线框）：被楼或别的车挡住了，或者太远、两束激光之间漏过去了。';
  }
  onDrag(svg, p => { const w = m.inv(p[0], p[1]); if (Math.hypot(w[0] - ego.x, w[1] - ego.y) < 6) drag = true; else return false; },
    p => { const w = m.inv(p[0], p[1]); ego.x = clamp(w[0], -8, 128); ego.y = clamp(w[1], -8, 93); draw(); }, () => { drag = false; });
  slider('lidR', v => v.toFixed(1) + '°', v => { res = v; draw(); });
  slider('lidM', v => v + ' 米', v => { rmax = v; draw(); });
});

dev('#vertFig', fig => {
  const svg = $('svg', fig); let D = 20, N = 16;
  function draw(){
    const H0 = 1.9, sx = 520 / 105, sy = 26, ox = 20, gy = 190;
    const X = x => ox + x * sx, Y = z => gy - z * sy;
    let h = '<line x1="0" x2="560" y1="' + gy + '" y2="' + gy + '" stroke="var(--ink-3)"/>';
    h += '<rect x="' + (X(D) - 0) + '" y="' + Y(1.6) + '" width="' + (4.5 * sx) + '" height="' + (1.6 * sy) + '" fill="var(--ter)" opacity=".5"/>';
    let hitN = 0;
    for (let i = 0; i < N; i++) {
      const el = rad(-15 + 30 * i / (N - 1)), t = Math.tan(el);
      const zAt = H0 + t * D, hit = zAt >= 0 && zAt <= 1.6;
      if (hit) hitN++;
      let xe = 105, ze = H0 + t * 105;
      if (t < 0 && H0 + t * 105 < 0) { xe = -H0 / t; ze = 0; }
      if (hit) { xe = D; ze = zAt; }
      h += '<line x1="' + X(0) + '" y1="' + Y(H0) + '" x2="' + X(xe).toFixed(1) + '" y2="' + Y(Math.min(ze, 7)).toFixed(1) + '" stroke="' + (hit ? 'var(--main)' : 'var(--ink-3)') + '" stroke-width="' + (hit ? 1.6 : .6) + '" opacity="' + (hit ? 1 : .55) + '"/>';
    }
    h += '<rect x="' + (X(0) - 5) + '" y="' + (Y(H0) - 4) + '" width="10" height="8" fill="var(--main)"/>' + txt(X(0) + 4, Y(H0) - 10, '激光雷达（离地 1.9 米）', {s: 11, a: 'start'});
    h += txt(X(D) + 2.25 * sx, Y(1.6) - 6, D + ' 米', {s: 12, c: 'var(--ter)'});
    svg.innerHTML = h;
    const gap = D * Math.tan(rad(30 / (N - 1)));
    $('.say', fig).textContent = N + ' 线、相邻两线差 ' + (30 / (N - 1)).toFixed(2) + '°：在 ' + D + ' 米处两线相距约 ' + gap.toFixed(2) + ' 米，1.6 米高的车身上落了 ' + hitN + ' 条线。' + (hitN === 0 ? '一条都没有：这辆车在这一圈里完全“隐身”。' : '');
  }
  slider('vtD', v => v + ' 米', v => { D = v; draw(); });
  slider('vtN', v => v, v => { N = v; draw(); });
});

dev('#ransacFig', fig => {
  const svg = $('svg', fig), m = mapper({x0: 0, y0: 0, x1: 20, y1: 10.7, W: 560, H: 300});
  let out = .5, thr = .5, pts = [], best = null, trial = null, tries = 0;
  const TRUE = [0.25, 2.2];  // y = a x + b
  function gen(){
    const r = rng(42), n = 120, no = Math.round(n * out);
    pts = [];
    for (let i = 0; i < n - no; i++) { const x = r() * 20; pts.push([x, TRUE[0] * x + TRUE[1] + (r() - .5) * .5]); }
    for (let i = 0; i < no; i++) pts.push([r() * 20, r() * 10.5]);
    best = null; trial = null; tries = 0;
  }
  const inl = (a, b) => pts.filter(p => Math.abs(p[1] - p[0] * (b[1] - a[1]) / (b[0] - a[0] || 1e-9) - (a[1] - a[0] * (b[1] - a[1]) / (b[0] - a[0] || 1e-9))) / Math.sqrt(1 + ((b[1] - a[1]) / (b[0] - a[0] || 1e-9)) ** 2) < thr);
  const r2 = rng(7);
  function once(){ const a = pts[Math.floor(r2() * pts.length)], b = pts[Math.floor(r2() * pts.length)]; if (a === b) return; const I = inl(a, b); trial = {a, b, I}; tries++; if (!best || I.length > best.I.length) best = trial; }
  function line(a, b, col, w, dash){
    const k = (b[1] - a[1]) / (b[0] - a[0] || 1e-9), c = a[1] - k * a[0];
    return '<line x1="' + m.X(0) + '" y1="' + m.Y(c) + '" x2="' + m.X(20) + '" y2="' + m.Y(k * 20 + c) + '" stroke="' + col + '" stroke-width="' + w + '"' + (dash ? ' stroke-dasharray="' + dash + '"' : '') + '/>';
  }
  function draw(){
    let h = '';
    const bI = best ? new Set(best.I) : new Set();
    pts.forEach(p => { h += '<circle cx="' + m.X(p[0]).toFixed(1) + '" cy="' + m.Y(p[1]).toFixed(1) + '" r="3" fill="' + (bI.has(p) ? 'var(--ter)' : 'var(--ink-3)') + '" opacity=".8"/>'; });
    if (best) h += line(best.a, best.b, 'var(--ter)', 2.5);
    if (trial && trial !== best) { h += line(trial.a, trial.b, 'var(--main)', 1.5, '5 4'); }
    if (trial) [trial.a, trial.b].forEach(p => { h += '<circle cx="' + m.X(p[0]) + '" cy="' + m.Y(p[1]) + '" r="6" fill="none" stroke="var(--main)" stroke-width="2"/>'; });
    svg.innerHTML = h;
    $('.say', fig).textContent = tries ? '试了 ' + tries + ' 次。这一次挑的两点（橙圈）有 ' + trial.I.length + ' 个内点；目前最好的一次（蓝线）有 ' + best.I.length + ' 个内点，一共 ' + pts.length + ' 个点。' : '还没开始。乱点占 ' + Math.round(out * 100) + '%。';
  }
  btnRow($('.btns', fig), ['试一次', '试一百次', '重来'], -1, i => { if (i === 0) once(); else if (i === 1) for (let k = 0; k < 100; k++) once(); else { gen(); } draw(); });
  slider('rsO', v => v + '%', v => { out = v / 100; gen(); draw(); });
  slider('rsT', v => v.toFixed(1), v => { thr = v; if (best) { best.I = inl(best.a, best.b); if (trial) trial.I = inl(trial.a, trial.b); } draw(); });
});

dev('#dopFig', fig => {
  const svg = $('svg', fig), m = mapper({x0: -4, y0: -14, x1: 44, y1: 14, W: 560, H: 300});
  const ego = {x: 0, y: 0, yaw: 0, l: 4.5, w: 1.9}, tg = {x: 26, y: 5, yaw: Math.PI, l: 4.5, w: 1.9}, vel = [-10, 0];
  let drag = null;
  function draw(){
    const dx = tg.x - ego.x, dy = tg.y - ego.y, r = Math.hypot(dx, dy), ux = dx / r, uy = dy / r;
    const vr = vel[0] * ux + vel[1] * uy, sp = Math.hypot(vel[0], vel[1]);
    tg.yaw = Math.atan2(vel[1], vel[0]);
    let h = ARR1;
    h += '<polygon points="' + P(m, [0, 0]) + ' ' + P(m, [44 * Math.cos(rad(60)), 44 * Math.sin(rad(60))]) + ' ' + P(m, [44 * Math.cos(rad(-60)), 44 * Math.sin(rad(-60))]) + '" fill="var(--ter)" opacity=".07"/>';
    h += '<line x1="' + m.X(0) + '" y1="' + m.Y(0) + '" x2="' + m.X(tg.x) + '" y2="' + m.Y(tg.y) + '" stroke="var(--ink-3)" stroke-dasharray="4 3"/>';
    h += carSVG(m, ego, 'var(--main)') + carSVG(m, tg, 'var(--ter)');
    const s = .6, tip = [tg.x + vel[0] * s, tg.y + vel[1] * s];
    h += '<line x1="' + m.X(tg.x) + '" y1="' + m.Y(tg.y) + '" x2="' + m.X(tip[0]) + '" y2="' + m.Y(tip[1]) + '" stroke="var(--ink)" stroke-width="2" marker-end="url(#arr1)"/>';
    const rp = [tg.x + vr * ux * s, tg.y + vr * uy * s];
    h += '<line x1="' + m.X(tg.x) + '" y1="' + m.Y(tg.y) + '" x2="' + m.X(rp[0]) + '" y2="' + m.Y(rp[1]) + '" stroke="var(--red)" stroke-width="3.5" opacity=".8"/>';
    h += '<line x1="' + m.X(rp[0]) + '" y1="' + m.Y(rp[1]) + '" x2="' + m.X(tip[0]) + '" y2="' + m.Y(tip[1]) + '" stroke="var(--ink-3)" stroke-dasharray="2 2"/>';
    h += '<circle cx="' + m.X(tip[0]) + '" cy="' + m.Y(tip[1]) + '" r="6" fill="var(--paper)" stroke="var(--ink)" stroke-width="2"/>';
    h += txt(m.X(0) + 10, m.Y(0) + 26, '雷达看 ±60°', {s: 11, a: 'start', c: 'var(--ter)'});
    svg.innerHTML = h;
    const fd = 2 * -vr * 77e9 / 3e8;
    $('.say', fig).innerHTML = '距离 ' + r.toFixed(1) + ' 米，车速 ' + sp.toFixed(1) + ' 米/秒，雷达测到的径向速度 <b style="color:var(--red)">' + vr.toFixed(1) + '</b> 米/秒（红线）' + (vr < 0 ? '，在靠近' : vr > 0 ? '，在远离' : '') + '；77 GHz 时多普勒频移约 ' + Math.abs(fd).toFixed(0) + ' 赫兹。' + (sp > 2 && Math.abs(vr) < sp * .2 ? '它开得不慢，雷达却几乎测不出它在动。' : '');
  }
  onDrag(svg, p => {
    const w = m.inv(p[0], p[1]), tip = [tg.x + vel[0] * .6, tg.y + vel[1] * .6];
    if (Math.hypot(w[0] - tip[0], w[1] - tip[1]) < 1.8) drag = 'v'; else if (Math.hypot(w[0] - tg.x, w[1] - tg.y) < 3) drag = 'p'; else return false;
  }, p => {
    const w = m.inv(p[0], p[1]);
    if (drag === 'v') { vel[0] = clamp((w[0] - tg.x) / .6, -25, 25); vel[1] = clamp((w[1] - tg.y) / .6, -25, 25); }
    else { tg.x = clamp(w[0], 4, 42); tg.y = clamp(w[1], -12, 12); }
    draw();
  }, () => { drag = null; });
  draw();
});
