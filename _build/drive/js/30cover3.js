/* ---------- 第三部公用：车道图上的路线、自行车模型、纯追踪；封面装置 ---------- */
const WB = 2.7, MAXST = rad(35);
function townRoute(fromId, goal, turnCost){
  // 迪杰斯特拉：goal(lane) 为真即到达；代价 = 车道长度 + 转弯罚分
  const L = TOWN.lanes, dist = new Map([[fromId, 0]]), prev = new Map(), done = new Set();
  const pq = [[0, fromId]];
  while (pq.length) {
    pq.sort((a, b) => a[0] - b[0]);
    const [d, u] = pq.shift();
    if (done.has(u)) continue;
    done.add(u);
    if (goal(L[u])) { const path = [u]; while (path[0] !== fromId) path.unshift(prev.get(path[0])); return path; }
    for (const v of L[u].nexts) {
      const nd = d + L[u].length + ((turnCost || {})[v.kind === 'turn' ? v.turn : 'S'] || 0);
      if (nd < (dist.has(v.id) ? dist.get(v.id) : Infinity)) { dist.set(v.id, nd); prev.set(v.id, u); pq.push([nd, v.id]); }
    }
  }
  return null;
}
function pathPts(ids){ const out = []; ids.forEach(i => TOWN.lanes[i].pts.forEach(p => { const q = out[out.length - 1]; if (!q || Math.hypot(q[0] - p[0], q[1] - p[1]) > .3) out.push(p); })); return out; }
function polyCurv(P){ return P.map((p, i) => { if (i === 0 || i === P.length - 1) return 0; const a = P[i - 1], c = P[i + 1]; const h1 = Math.atan2(p[1] - a[1], p[0] - a[0]), h2 = Math.atan2(c[1] - p[1], c[0] - p[0]); return wrapA(h2 - h1) / Math.max(.5 * (Math.hypot(p[0] - a[0], p[1] - a[1]) + Math.hypot(c[0] - p[0], c[1] - p[1])), 1e-6); }); }
function speedProfile(P, vset, alat, adec){
  const k = polyCurv(P), v = k.map(kk => Math.min(vset, Math.sqrt(alat / Math.max(Math.abs(kk), 1e-6))));
  for (let i = v.length - 2; i >= 0; i--) { const ds = Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]); v[i] = Math.min(v[i], Math.sqrt(v[i + 1] ** 2 + 2 * adec * ds)); }
  v[v.length - 1] = 0;
  for (let i = v.length - 2; i >= Math.max(0, v.length - 30); i--) { const ds = Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]); v[i] = Math.min(v[i], Math.sqrt(v[i + 1] ** 2 + 2 * adec * ds)); }
  return v;
}
function bikeStep(c, dcmd, acmd, dt){
  c.q = c.q || []; c.q.push(dcmd);
  const n = Math.round((c.delay || 0) / dt); let d = 0;
  while (c.q.length > n) d = c.q.shift();
  if (c.q.length < n) d = c.delta || 0;
  d = clamp(d, -MAXST, MAXST);
  c.delta = (c.delta || 0) + clamp((d - (c.delta || 0)) * dt / .1, -rad(40) * dt, rad(40) * dt);
  c.v = Math.max(0, c.v + clamp(acmd, -6, 3) * dt);
  c.x += c.v * Math.cos(c.yaw) * dt; c.y += c.v * Math.sin(c.yaw) * dt;
  c.yaw = wrapA(c.yaw + c.v * Math.tan(c.delta) / WB * dt);
}
function nearestIdx(P, x, y, i0){ let bi = i0, bd = Infinity; for (let i = Math.max(0, i0 - 5); i < Math.min(P.length, i0 + 40); i++) { const d = Math.hypot(P[i][0] - x, P[i][1] - y); if (d < bd) { bd = d; bi = i; } } return bi; }
function latErr(P, i, x, y){ const j = Math.min(P.length - 1, i + 1), h = Math.atan2(P[j][1] - P[Math.max(0, j - 1)][1], P[j][0] - P[Math.max(0, j - 1)][0]); return -(x - P[i][0]) * Math.sin(h) + (y - P[i][1]) * Math.cos(h); }
function ppSteerJS(c, P, i, Ld){
  let j = i, acc = 0;
  while (j < P.length - 1 && acc < Ld) { acc += Math.hypot(P[j + 1][0] - P[j][0], P[j + 1][1] - P[j][1]); j++; }
  const al = wrapA(Math.atan2(P[j][1] - c.y, P[j][0] - c.x) - c.yaw);
  return Math.atan2(2 * WB * Math.sin(al), Ld);
}

dev('#driveFig', fig => {
  const svg = $('svg', fig), m = mapper({x0: -14, y0: -14, x1: 134, y1: 134, W: 420, H: 420}), ox = 70;
  const nodes = []; for (let i = 0; i < GRIDN; i++) for (let j = 0; j < GRIDN; j++) nodes.push([i, j]);
  let car, P, V, ids, idx, penal = false, trail, errMax, goalN, delay = 0, msg = '';
  const start = TOWN.roads.find(l => l.sn === '0,0' && l.en === '1,0');
  function reset(){ const [x, y, h] = lanePose(start, 2); car = {x, y, yaw: h, v: 0, delta: 0, q: [], delay}; P = null; trail = []; errMax = 0; ids = [start.id]; }
  reset();
  function plan(n){
    const here = TOWN.lanes.reduce((b, l) => { const d = Math.min(...l.pts.map(p => Math.hypot(p[0] - car.x, p[1] - car.y) + 3 * Math.abs(Math.sin((Math.atan2(l.pts[Math.min(l.pts.length - 1, 1)][1] - l.pts[0][1], l.pts[Math.min(l.pts.length - 1, 1)][0] - l.pts[0][0]) - car.yaw) / 2)))); return d < b[0] ? [d, l] : b; }, [Infinity, null])[1];
    const r = townRoute(here.id, l => l.kind === 'road' && l.en === n + '' && l.id !== here.id, penal ? {L: 60} : null);
    if (!r) { msg = '找不到路线。'; return; }
    ids = r; P = pathPts(r); V = speedProfile(P, 11, 2.5, 2.0); idx = nearestIdx(P, car.x, car.y, 0); goalN = n; errMax = 0; trail = [];
    const tn = r.map(i => TOWN.lanes[i]).filter(l => l.kind === 'turn').map(l => ({S: '直行', L: '左转', R: '右转'})[l.turn]);
    msg = '路线：' + r.length + ' 条车道、' + Math.round(r.reduce((s, i) => s + TOWN.lanes[i].length, 0)) + ' 米，路口依次' + (tn.length ? tn.join('、') : '（不过路口）') + '。';
  }
  onDrag(svg, p => { const q = m.inv(p[0] - ox, p[1]); const n = nodes.find(n => Math.hypot(n[0] * BLOCK - q[0], n[1] * BLOCK - q[1]) < 12); if (!n) return false; plan(n); }, () => {}, null);
  btnRow($('.btns', fig), ['不罚分', '左转加罚分（多算 60 米）', '回到起点'], 0, i => { if (i === 2) { reset(); msg = '回到起点了。点一个路口。'; return; } penal = i === 1; if (goalN) plan(goalN); });
  slider('drD', v => (+v).toFixed(2) + ' 秒', v => { delay = +v; car.delay = delay; });
  let integ = 0;
  function draw(){
    let h = '<g transform="translate(' + ox + ',0)">' + townSVG(m, TOWN, {lanes: false});
    if (P) h += '<polyline points="' + polyStr(m, P) + '" fill="none" stroke="var(--main)" stroke-width="4" opacity=".45"/>';
    if (trail.length > 1) h += '<polyline points="' + polyStr(m, trail) + '" fill="none" stroke="var(--ter)" stroke-width="1.6"/>';
    nodes.forEach(n => { h += '<circle cx="' + m.X(n[0] * BLOCK).toFixed(1) + '" cy="' + m.Y(n[1] * BLOCK).toFixed(1) + '" r="9" fill="none" stroke="var(--ink)" stroke-width="' + (goalN && goalN + '' === n + '' ? 3 : 1.4) + '" style="cursor:pointer"/>'; });
    h += carSVG(m, {x: car.x + Math.cos(car.yaw) * 1.35, y: car.y + Math.sin(car.yaw) * 1.35, yaw: car.yaw, l: 4.5, w: 1.9}, 'var(--main)');
    h += '</g>';
    svg.innerHTML = h;
    $('.say', fig).textContent = (msg || '点一个路口。') + (P ? ' 车速 ' + car.v.toFixed(1) + ' 米/秒，离路线最远 ' + errMax.toFixed(2) + ' 米' + (errMax > 1.5 ? '：在画龙。' : '。') : '');
  }
  whenVisible(svg, dt => {
    if (P && dt > 0) {
      const sub = 4;
      for (let k = 0; k < sub; k++) {
        const h = dt / sub;
        idx = nearestIdx(P, car.x, car.y, idx);
        if (idx >= P.length - 2 && car.v < .2) { P = null; msg += ' 到了。'; break; }
        const Ld = Math.max(3, .8 * car.v);
        const ev = V[Math.min(V.length - 1, idx + 3)] - car.v;
        integ = clamp(integ + ev * h, -3, 3);
        bikeStep(car, ppSteerJS(car, P, idx, Ld), 1.2 * ev + .3 * integ, h);
        errMax = Math.max(errMax, Math.abs(latErr(P, idx, car.x, car.y)));
        if (errMax > 6) { P = null; msg = '偏出车道太远，停下了。把延迟调小，再点一次路口。'; car.v = 0; break; }
      }
      if (P && (!trail.length || Math.hypot(trail[trail.length - 1][0] - car.x, trail[trail.length - 1][1] - car.y) > .8)) trail.push([car.x, car.y]);
    }
    draw();
  });
  draw();
});
