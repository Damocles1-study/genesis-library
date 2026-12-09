/* ---------- 公用：小镇（和主线 minidrive.py 同一张图）、二维几何、画图的小工具 ---------- */
const BLOCK = 60, LANE_W = 3.5, JUNC = 7, GRIDN = 3;
const wrapA = a => { a = (a + Math.PI) % (2 * Math.PI); if (a < 0) a += 2 * Math.PI; return a - Math.PI; };
const deg = r => r * 180 / Math.PI, rad = d => d * Math.PI / 180;
const fx = (x, d) => (+x).toFixed(d === undefined ? 1 : d);
function mkLane(id, pts, kind, turn){
  const s = [0]; for (let i = 1; i < pts.length; i++) s.push(s[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  return {id, pts, kind, turn: turn || 'S', s, length: s[s.length - 1], nexts: []};
}
function lanePose(l, s){
  s = Math.max(0, Math.min(l.length, s));
  let k = 0; while (k < l.s.length - 2 && l.s[k + 1] <= s) k++;
  const a = l.pts[k], b = l.pts[k + 1], t = (s - l.s[k]) / Math.max(l.s[k + 1] - l.s[k], 1e-9);
  return [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), Math.atan2(b[1] - a[1], b[0] - a[0])];
}
function buildTown(){
  const lanes = [], roads = [];
  for (let i = 0; i < GRIDN - 1; i++) for (let j = 0; j < GRIDN; j++) roads.push([[i, j], [i + 1, j]]);
  for (let i = 0; i < GRIDN; i++) for (let j = 0; j < GRIDN - 1; j++) roads.push([[i, j], [i, j + 1]]);
  for (const [a, b] of roads) for (const [u, v] of [[a, b], [b, a]]) {
    const A = [u[0] * BLOCK, u[1] * BLOCK], B = [v[0] * BLOCK, v[1] * BLOCK];
    const L = Math.hypot(B[0] - A[0], B[1] - A[1]), d = [(B[0] - A[0]) / L, (B[1] - A[1]) / L], n = [d[1], -d[0]];
    const p0 = [A[0] + d[0] * JUNC + n[0] * LANE_W / 2, A[1] + d[1] * JUNC + n[1] * LANE_W / 2];
    const p1 = [B[0] - d[0] * JUNC + n[0] * LANE_W / 2, B[1] - d[1] * JUNC + n[1] * LANE_W / 2];
    const k = Math.round(Math.hypot(p1[0] - p0[0], p1[1] - p0[1])), pts = [];
    for (let i = 0; i <= k; i++) pts.push([p0[0] + (p1[0] - p0[0]) * i / k, p0[1] + (p1[1] - p0[1]) * i / k]);
    const ln = mkLane(lanes.length, pts, 'road'); ln.sn = u + ''; ln.en = v + ''; ln.dir = d; lanes.push(ln);
  }
  const R = lanes.slice();
  for (const li of R) for (const lo of R) {
    if (lo.sn !== li.en || lo.en === li.sn) continue;
    const p0 = li.pts[li.pts.length - 1], p2 = lo.pts[0], d = li.dir, e = lo.dir;
    const den = d[0] * e[1] - d[1] * e[0];
    let p1;
    if (Math.abs(den) < 1e-9) p1 = [(p0[0] + p2[0]) / 2, (p0[1] + p2[1]) / 2];
    else { const a = ((p2[0] - p0[0]) * e[1] - (p2[1] - p0[1]) * e[0]) / den; p1 = [p0[0] + a * d[0], p0[1] + a * d[1]]; }
    const approx = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
    const n = Math.max(4, Math.ceil(approx)), pts = [];
    for (let i = 0; i <= n; i++) { const t = i / n; pts.push([(1 - t) * (1 - t) * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) * (1 - t) * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]]); }
    const turn = Math.abs(den) < 1e-6 ? 'S' : (den > 0 ? 'L' : 'R');
    const cn = mkLane(lanes.length, pts, 'turn', turn); cn.nexts = [lo]; li.nexts.push(cn); lanes.push(cn);
  }
  const statics = [];
  for (let i = 0; i < GRIDN - 1; i++) for (let j = 0; j < GRIDN - 1; j++) statics.push({kind: 'building', x: (i + .5) * BLOCK, y: (j + .5) * BLOCK, yaw: 0, l: 34, w: 34, h: 12});
  return {lanes, roads: lanes.filter(l => l.kind === 'road'), statics};
}
/* 长方体的俯视四个角 */
function corners(b){ const c = Math.cos(b.yaw), s = Math.sin(b.yaw), dx = b.l / 2, dy = b.w / 2; return [[dx, dy], [-dx, dy], [-dx, -dy], [dx, -dy]].map(([u, v]) => [b.x + c * u - s * v, b.y + s * u + c * v]); }
/* 二维射线和一个旋转矩形求交：返回距离或 Infinity */
function rayBox(ox, oy, dx, dy, b){
  const c = Math.cos(b.yaw), s = Math.sin(b.yaw), px = ox - b.x, py = oy - b.y;
  const lx = c * px + s * py, ly = -s * px + c * py, ldx = c * dx + s * dy, ldy = -s * dx + c * dy;
  let tn = -Infinity, tf = Infinity;
  for (const [o, d, h] of [[lx, ldx, b.l / 2], [ly, ldy, b.w / 2]]) {
    if (Math.abs(d) < 1e-12) { if (Math.abs(o) > h) return Infinity; continue; }
    let t1 = (-h - o) / d, t2 = (h - o) / d; if (t1 > t2) [t1, t2] = [t2, t1];
    tn = Math.max(tn, t1); tf = Math.min(tf, t2);
  }
  if (tf < tn || tf < 0) return Infinity;
  return tn > 0 ? tn : tf;
}
/* 把世界坐标映射到 SVG：view = {x0, y0, x1, y1, W, H}，y 朝上 */
function mapper(v){ const sx = v.W / (v.x1 - v.x0), sy = v.H / (v.y1 - v.y0), k = Math.min(sx, sy); return {k, X: x => (x - v.x0) * k, Y: y => v.H - (y - v.y0) * k, inv: (px, py) => [px / k + v.x0, (v.H - py) / k + v.y0]}; }
const P = (m, p) => m.X(p[0]).toFixed(1) + ',' + m.Y(p[1]).toFixed(1);
function polyStr(m, pts){ return pts.map(p => P(m, p)).join(' '); }
/* 指针拖动：把屏幕坐标换成 SVG 坐标 */
function svgPt(svg, e){ const r = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal; return [(e.clientX - r.left) / r.width * vb.width + vb.x, (e.clientY - r.top) / r.height * vb.height + vb.y]; }
function onDrag(svg, start, move, end){
  let on = false;
  svg.addEventListener('pointerdown', e => { const p = svgPt(svg, e); if (start(p, e) !== false) { on = true; svg.setPointerCapture(e.pointerId); e.preventDefault(); } });
  svg.addEventListener('pointermove', e => { if (on) move(svgPt(svg, e), e); });
  const stop = e => { if (on) { on = false; if (end) end(e); } };
  svg.addEventListener('pointerup', stop); svg.addEventListener('pointercancel', stop);
}
/* 画一张小镇的底图（路面、车道线、楼） */
function townSVG(m, town, opt){
  opt = opt || {};
  let h = '';
  for (const l of town.roads) h += '<polyline points="' + polyStr(m, l.pts) + '" fill="none" stroke="var(--road)" stroke-width="' + (LANE_W * m.k).toFixed(1) + '" stroke-linecap="butt" opacity=".22"/>';
  for (const l of town.lanes) if (l.kind === 'turn') h += '<polyline points="' + polyStr(m, l.pts) + '" fill="none" stroke="var(--road)" stroke-width="' + (LANE_W * m.k).toFixed(1) + '" opacity=".12"/>';
  if (opt.lanes !== false) for (const l of town.lanes) h += '<polyline points="' + polyStr(m, l.pts) + '" fill="none" stroke="var(--lane)" stroke-width="' + (l.kind === 'turn' ? .8 : 1.1) + '" stroke-dasharray="' + (l.kind === 'turn' ? '2 3' : '') + '" opacity=".75"/>';
  for (const b of town.statics) h += '<polygon points="' + polyStr(m, corners(b)) + '" fill="var(--paper-2)" stroke="var(--ink-3)" stroke-width="1"/>';
  return h;
}
/* 一辆车（俯视）：车身 + 朝向的小三角 */
function carSVG(m, b, fill, label){
  const c = corners(b), nose = [[b.x + Math.cos(b.yaw) * b.l * .5, b.y + Math.sin(b.yaw) * b.l * .5]];
  let h = '<polygon points="' + polyStr(m, c) + '" fill="' + fill + '" stroke="var(--ink)" stroke-width=".8"/>';
  h += '<circle cx="' + m.X(nose[0][0]).toFixed(1) + '" cy="' + m.Y(nose[0][1]).toFixed(1) + '" r="1.6" fill="var(--ink)"/>';
  if (label) h += txt(m.X(b.x), m.Y(b.y) - b.l * m.k * .6 - 3, label, {s: 11});
  return h;
}
/* 小折线图：series = [{v:[...], c:'颜色', dash}], 横轴是下标 */
function lineChart(svg, series, o){
  o = o || {};
  const W = o.W || 520, H = o.H || 200, L = 42, R = 10, T = 10, B = 28;
  const n = Math.max(...series.map(s => s.v.length));
  const all = series.flatMap(s => s.v.filter(v => v !== null && isFinite(v)));
  const lo = o.lo !== undefined ? o.lo : Math.min(0, ...all), hi = o.hi !== undefined ? o.hi : Math.max(...all) * 1.08 || 1;
  const X = i => L + (W - L - R) * (n > 1 ? i / (n - 1) : 0), Y = v => T + (H - T - B) * (1 - (v - lo) / (hi - lo || 1));
  let h = '';
  for (let k = 0; k <= 4; k++) { const v = lo + (hi - lo) * k / 4; h += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(v).toFixed(1) + '" y2="' + Y(v).toFixed(1) + '" stroke="var(--rule)" stroke-width=".8"/>' + txt(L - 4, Y(v) + 4, (o.yf || (x => +x.toFixed(2)))(v), {s: 10.5, a: 'end', c: 'var(--ink-3)', halo: false}); }
  if (o.xl) o.xl.forEach(([i, t]) => { h += txt(X(i), H - 8, t, {s: 10.5, c: 'var(--ink-3)', halo: false}); });
  for (const s of series) {
    const pts = s.v.map((v, i) => v === null || !isFinite(v) ? null : X(i).toFixed(1) + ',' + Y(v).toFixed(1)).filter(Boolean);
    h += '<polyline points="' + pts.join(' ') + '" fill="none" stroke="' + s.c + '" stroke-width="' + (s.w || 2) + '"' + (s.dash ? ' stroke-dasharray="' + s.dash + '"' : '') + '/>';
    if (s.dot) s.v.forEach((v, i) => { if (v !== null && isFinite(v)) h += '<circle cx="' + X(i).toFixed(1) + '" cy="' + Y(v).toFixed(1) + '" r="2.6" fill="' + s.c + '"/>'; });
  }
  if (o.marks) o.marks.forEach(mk => { h += '<line x1="' + X(mk.x) + '" x2="' + X(mk.x) + '" y1="' + T + '" y2="' + (H - B) + '" stroke="' + (mk.c || 'var(--main)') + '" stroke-dasharray="3 3"/>' + txt(X(mk.x) + 4, T + 12, mk.t, {s: 10.5, a: 'start', c: mk.c || 'var(--main)'}); });
  svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
  svg.innerHTML = h;
  return {X, Y};
}
/* 简单的随机车流：车沿车道走，到路口随机挑一条 */
function spawnCars(town, n, seed){
  const r = rng(seed), cars = [], used = new Set();
  const order = town.roads.map((l, i) => i).sort(() => r() - .5);
  for (const i of order) { if (cars.length >= n) break; const ln = town.roads[i]; if (used.has(ln.id)) continue; used.add(ln.id); cars.push({lane: ln, s: 5 + r() * 30, v: 5 + r() * 5, l: 4.5, w: 1.9, r: rng(Math.floor(r() * 1e9))}); }
  cars.forEach(c => { [c.x, c.y, c.yaw] = lanePose(c.lane, c.s); });
  return cars;
}
function stepCar(c, dt){
  c.s += c.v * dt;
  while (c.s > c.lane.length) { c.s -= c.lane.length; const nx = c.lane.nexts; c.lane = nx.length > 1 ? nx[Math.floor(c.r() * nx.length)] : nx[0]; }
  [c.x, c.y, c.yaw] = lanePose(c.lane, c.s);
}
/* 只在看得见时才动的动画 */
function whenVisible(el, tick){
  let on = false, raf = 0, last = 0;
  const loop = t => { if (!on) return; const dt = last ? Math.min(.05, (t - last) / 1000) : 0; last = t; tick(dt); raf = requestAnimationFrame(loop); };
  const io = new IntersectionObserver(es => { es.forEach(e => { const v = e.isIntersecting; if (v && !on) { on = true; last = 0; raf = requestAnimationFrame(loop); } else if (!v && on) { on = false; cancelAnimationFrame(raf); } }); });
  io.observe(el);
  return () => { on = false; cancelAnimationFrame(raf); };
}
