/* ---------- 第二章：针孔相机 ---------- */
const cssv = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim() || '#888';
dev('#pinFig', fig => {
  const svg = $('svg', fig); let Z = 10, F = 400, Hh = 1.6;
  function draw(){
    const ox = 150, oy = 120, sx = 360 / 60;               // 小孔在 (150,120)；物体按距离摆在右边
    const objX = ox + Z * sx, objTop = oy - Hh * 22;          // 物体竖着画，高度放大 22 倍便于看
    const h = F * Hh / Z;                                    // 像的高度（像素）
    const fx = ox - F / 1200 * 110;                          // 成像面离小孔的距离随焦距变
    const ih = (oy - objTop) * (ox - fx) / (objX - ox);       // 成像面上像的长度（画面单位）
    let g = '<line x1="10" x2="550" y1="' + oy + '" y2="' + oy + '" stroke="var(--rule)" stroke-dasharray="4 4"/>';
    g += '<rect x="' + (fx - 4) + '" y="40" width="4" height="160" fill="var(--ink-3)" opacity=".5"/>' + txt(fx - 2, 216, '成像面', {s: 11, c: 'var(--ink-3)'});
    g += '<rect x="' + (ox - 2) + '" y="40" width="4" height="' + (oy - 44) + '" fill="var(--ink)"/><rect x="' + (ox - 2) + '" y="' + (oy + 4) + '" width="4" height="' + (196 - oy) + '" fill="var(--ink)"/>' + txt(ox, 32, '小孔', {s: 11});
    g += '<line x1="' + objX + '" x2="' + objX + '" y1="' + oy + '" y2="' + objTop + '" stroke="var(--ter)" stroke-width="6" stroke-linecap="round"/>';
    g += '<line x1="' + objX + '" y1="' + objTop + '" x2="' + (fx - 2) + '" y2="' + (oy + ih) + '" stroke="var(--main)" stroke-width="1.2"/>';
    g += '<line x1="' + objX + '" y1="' + oy + '" x2="' + (fx - 2) + '" y2="' + oy + '" stroke="var(--main)" stroke-width="1.2"/>';
    g += '<line x1="' + (fx - 2) + '" x2="' + (fx - 2) + '" y1="' + oy + '" y2="' + (oy + ih) + '" stroke="var(--main)" stroke-width="5" stroke-linecap="round"/>';
    g += txt(objX, objTop - 8, 'H = ' + Hh.toFixed(1) + ' 米', {s: 12, c: 'var(--ter)'}) + txt((ox + objX) / 2, oy + 18, 'Z = ' + Z + ' 米', {s: 12});
    g += txt((fx + ox) / 2, oy - 8, 'f', {s: 12, c: 'var(--ink-3)'});
    svg.innerHTML = g;
    $('.say', fig).textContent = '像高 h = f·H/Z = ' + F + ' × ' + Hh.toFixed(1) + ' ÷ ' + Z + ' = ' + h.toFixed(1) + ' 像素。' + (h < 10 ? '不到 10 个像素，检测器很难认出它了。' : '');
  }
  slider('pinZ', v => v + ' 米', v => { Z = v; draw(); });
  slider('pinF', v => v, v => { F = v; draw(); });
  slider('pinH', v => v.toFixed(1) + ' 米', v => { Hh = v; draw(); });
});

dev('#camFig', fig => {
  const cv = $('canvas', fig), ctx = cv.getContext('2d'), mini = $('svg.mini', fig);
  const town = TOWN, cars = spawnCars(town, 14, 3).map(c => ({x: c.x, y: c.y, yaw: c.yaw, l: 4.5, w: 1.9, h: 1.6, kind: 'car'}));
  const trees = [];
  town.roads.forEach((l, i) => { if (i % 3 === 0) { const [x, y, yaw] = lanePose(l, l.length / 2); trees.push({x: x + Math.sin(yaw) * 3.4, y: y - Math.cos(yaw) * 3.4, yaw: 0, l: .6, w: .6, h: 5, kind: 'tree'}); } });
  const blds = town.statics.map(b => Object.assign({}, b, {kind: 'building'}));
  const ego = {x: 10, y: -1.75, yaw: 0, l: 4.5, w: 1.9};
  let F = 400, K1 = 0, PITCH = rad(4), boxes = true, grid = false;
  const W = 640, Hc = 400, CX = 320, CY = 200;
  function toCam(p){
    const c = Math.cos(ego.yaw), s = Math.sin(ego.yaw), dx = p[0] - ego.x, dy = p[1] - ego.y;
    const f = c * dx + s * dy - 1.8, v = -s * dx + c * dy, h = p[2] - 1.45;
    return [-v, -f * Math.sin(PITCH) - h * Math.cos(PITCH), f * Math.cos(PITCH) - h * Math.sin(PITCH)];
  }
  function px(q){ let x = q[0] / q[2], y = q[1] / q[2]; const r2 = x * x + y * y, k = 1 + K1 * r2 + 0.02 * (K1 ? 1 : 0) * r2 * r2; x *= k; y *= k; return [F * x + CX, F * y + CY]; }
  function clipNear(poly, zn){
    const out = [];
    for (let i = 0; i < poly.length; i++) {
      const a = poly[i], b = poly[(i + 1) % poly.length], ia = a[2] >= zn, ib = b[2] >= zn;
      if (ia) out.push(a);
      if (ia !== ib) { const t = (zn - a[2]) / (b[2] - a[2]); out.push([a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), zn]); }
    }
    return out;
  }
  function boxFaces(b){
    const c = corners(b), lo = c.map(p => [p[0], p[1], 0]), hi = c.map(p => [p[0], p[1], b.h]);
    const fs = [[hi[0], hi[1], hi[2], hi[3], 1.0]];
    for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; fs.push([lo[i], lo[j], hi[j], hi[i], .72 + .12 * Math.cos(b.yaw + i * Math.PI / 2 - 0.6)]); }
    return fs;
  }
  function draw(){
    const C = {sky: cssv('--paper'), gnd: cssv('--paper-2'), road: cssv('--road'), lane: cssv('--lane'), bld: cssv('--ink-3'), car: cssv('--ter'), tree: cssv('--grn'), box: cssv('--main'), ink: cssv('--ink')};
    ctx.clearRect(0, 0, W, Hc);
    const hz = CY - F * Math.tan(PITCH);
    ctx.fillStyle = C.sky; ctx.fillRect(0, 0, W, Hc);
    ctx.fillStyle = C.gnd; ctx.fillRect(0, Math.max(0, hz), W, Hc);
    // 路面：每条车道每 1 米一个四边形
    ctx.globalAlpha = .35; ctx.fillStyle = C.road;
    town.lanes.forEach(l => {
      for (let k = 0; k < l.pts.length - 1; k++) {
        const a = l.pts[k], b = l.pts[k + 1], d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / d * LANE_W / 2, ny = (b[0] - a[0]) / d * LANE_W / 2;
        const q = clipNear([[a[0] + nx, a[1] + ny, 0], [b[0] + nx, b[1] + ny, 0], [b[0] - nx, b[1] - ny, 0], [a[0] - nx, a[1] - ny, 0]].map(toCam), .3);
        if (q.length < 3) continue;
        ctx.beginPath(); q.map(px).forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.fill();
      }
    });
    ctx.globalAlpha = 1;
    // 车道中心线：画成小点
    ctx.fillStyle = C.lane;
    town.roads.forEach(l => l.pts.forEach((p, i) => { if (i % 3) return; const q = toCam([p[0], p[1], 0]); if (q[2] < .5 || q[2] > 120) return; const u = px(q); if (u[0] < 0 || u[0] > W || u[1] < 0 || u[1] > Hc) return; ctx.fillRect(u[0] - 1, u[1] - .5, 2, 1.2); }));
    // 实心的楼、树、车：远的先画
    const faces = [];
    [[blds, C.bld], [trees, C.tree], [cars, C.car]].forEach(([arr, col]) => arr.forEach(b => boxFaces(b).forEach(f => {
      const q = f.slice(0, 4).map(toCam), cz = q.reduce((s, p) => s + Math.hypot(p[0], p[1], p[2]), 0) / 4;
      faces.push({q, cz, col, sh: f[4]});
    })));
    faces.sort((a, b) => b.cz - a.cz);
    faces.forEach(f => {
      const q = clipNear(f.q, .3); if (q.length < 3 || f.cz > 160) return;
      ctx.beginPath(); q.map(px).forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath();
      ctx.fillStyle = f.col; ctx.globalAlpha = .35 + .55 * f.sh; ctx.fill(); ctx.globalAlpha = .5; ctx.strokeStyle = C.ink; ctx.lineWidth = .5; ctx.stroke(); ctx.globalAlpha = 1;
    });
    let nIn = 0, info = [];
    if (boxes) {
      ctx.strokeStyle = C.box; ctx.lineWidth = 1.6;
      cars.forEach(b => {
        const c = corners(b), P3 = c.map(p => [p[0], p[1], 0]).concat(c.map(p => [p[0], p[1], b.h])).map(toCam);
        if (P3.some(q => q[2] < .5)) return;
        const U = P3.map(px);
        if (U.every(u => u[0] < 0 || u[0] > W || u[1] < 0 || u[1] > Hc)) return;
        nIn++;
        const E = [[0, 1], [1, 2], [2, 3], [3, 0], [4, 5], [5, 6], [6, 7], [7, 4], [0, 4], [1, 5], [2, 6], [3, 7]];
        ctx.beginPath(); E.forEach(([i, j]) => { ctx.moveTo(U[i][0], U[i][1]); ctx.lineTo(U[j][0], U[j][1]); }); ctx.stroke();
        const d = Math.hypot(b.x - ego.x, b.y - ego.y), top = Math.min(...U.map(u => u[1])), bot = Math.max(...U.map(u => u[1]));
        info.push([d, bot - top]);
      });
    }
    if (grid) {
      ctx.strokeStyle = C.ink; ctx.globalAlpha = .35; ctx.lineWidth = 1;
      for (let gx = -1; gx <= 1.001; gx += .2) { ctx.beginPath(); for (let k = 0; k <= 40; k++) { const gy = -.65 + 1.3 * k / 40, u = px([gx, gy, 1]); k ? ctx.lineTo(u[0], u[1]) : ctx.moveTo(u[0], u[1]); } ctx.stroke(); }
      for (let gy = -.6; gy <= .601; gy += .2) { ctx.beginPath(); for (let k = 0; k <= 40; k++) { const gx = -1 + 2 * k / 40, u = px([gx, gy, 1]); k ? ctx.lineTo(u[0], u[1]) : ctx.moveTo(u[0], u[1]); } ctx.stroke(); }
      ctx.globalAlpha = 1;
    }
    ctx.fillStyle = C.ink; ctx.font = '12px JetBrains Mono, monospace';
    ctx.fillText('f=' + F + '  k1=' + K1.toFixed(2) + '  视场角 ' + deg(2 * Math.atan(CX / F)).toFixed(0) + '°', 8, 16);
    info.sort((a, b) => a[0] - b[0]);
    $('.say', fig).textContent = boxes ? (nIn ? '画面里有 ' + nIn + ' 辆车的三维框。最近的一辆 ' + info[0][0].toFixed(0) + ' 米、框高约 ' + info[0][1].toFixed(0) + ' 像素' + (info.length > 1 ? '；最远的 ' + info[info.length - 1][0].toFixed(0) + ' 米、只有约 ' + info[info.length - 1][1].toFixed(0) + ' 像素' : '') + '。' : '画面里没有车。在左边的小图里把车转向有车的方向。') : '打开“三维框”看每辆车的框。';
    drawMini();
  }
  const mv = {x0: -10, y0: -10, x1: 130, y1: 130, W: 300, H: 300}, mm = mapper(mv), mbase = townSVG(mm, town, {lanes: false});
  function drawMini(){
    const half = Math.atan(CX / F), R = 70;
    const a1 = ego.yaw - half, a2 = ego.yaw + half;
    let h = mbase + '<polygon points="' + P(mm, [ego.x, ego.y]) + ' ' + P(mm, [ego.x + R * Math.cos(a1), ego.y + R * Math.sin(a1)]) + ' ' + P(mm, [ego.x + R * Math.cos(a2), ego.y + R * Math.sin(a2)]) + '" fill="var(--main)" opacity=".15"/>';
    cars.forEach(c => { h += carSVG(mm, c, 'var(--ter)'); });
    trees.forEach(t => { h += '<circle cx="' + mm.X(t.x) + '" cy="' + mm.Y(t.y) + '" r="2" fill="var(--grn)"/>'; });
    h += carSVG(mm, ego, 'var(--main)');
    const hx = ego.x + Math.cos(ego.yaw) * 9, hy = ego.y + Math.sin(ego.yaw) * 9;
    h += '<circle cx="' + mm.X(hx) + '" cy="' + mm.Y(hy) + '" r="6" fill="var(--paper)" stroke="var(--main)" stroke-width="2"/>';
    mini.innerHTML = h;
  }
  let drag = null;
  onDrag(mini, p => {
    const w = mm.inv(p[0], p[1]), hx = ego.x + Math.cos(ego.yaw) * 9, hy = ego.y + Math.sin(ego.yaw) * 9;
    if (Math.hypot(w[0] - hx, w[1] - hy) < 5) drag = 'rot'; else if (Math.hypot(w[0] - ego.x, w[1] - ego.y) < 8) drag = 'move'; else return false;
  }, p => {
    const w = mm.inv(p[0], p[1]);
    if (drag === 'rot') ego.yaw = Math.atan2(w[1] - ego.y, w[0] - ego.x);
    else { ego.x = clamp(w[0], -8, 128); ego.y = clamp(w[1], -8, 128); }
    draw();
  }, () => { drag = null; });
  btnRow($('.opt', fig), ['三维框', '畸变网格', '都不要'], 0, i => { boxes = i === 0; grid = i === 1; draw(); });
  slider('camF', v => v, v => { F = v; draw(); });
  slider('camK', v => v.toFixed(2), v => { K1 = v; draw(); });
  slider('camP', v => v + '°', v => { PITCH = rad(v); draw(); });
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', draw);
});
