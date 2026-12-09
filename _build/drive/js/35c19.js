/* ---------- 第十九章：场景仿真（和主线第 19 步同样的规则） ---------- */
function segHitsBox(p, q, b){
  const lo = [b.x - b.l / 2, b.y - b.w / 2], hi = [b.x + b.l / 2, b.y + b.w / 2]; let t0 = 0, t1 = 1;
  for (let k = 0; k < 2; k++) { const d = q[k] - p[k]; if (Math.abs(d) < 1e-9) { if (p[k] < lo[k] || p[k] > hi[k]) return false; continue; } let a = (lo[k] - p[k]) / d, c = (hi[k] - p[k]) / d; if (a > c) [a, c] = [c, a]; t0 = Math.max(t0, a); t1 = Math.min(t1, c); if (t0 > t1) return false; }
  return true;
}
function mkScene(kind, p){
  if (kind === 'cutin') { const [gap, dv] = p; return {v0: 12, ag: [{kind: 'car', x: gap + 4.5 + 24, y: 3.5, v: 12 - dv, l: 4.5, w: 1.9, vy: 0, mv(a, t, dt){ a.x += a.v * dt; if (t >= 2 && t <= 4) { a.y -= 1.75 * dt; a.vy = -1.75; } else a.vy = 0; }}]}; }
  if (kind === 'ghost') { const [D, v0] = p; const park = {kind: 'parked', x: 60, y: -2.6, v: 0, l: 4.5, w: 1.9, vy: 0}; const ped = {kind: 'ped', x: 62.85, y: -3.9, v: 0, l: .6, w: .6, vy: 0, go: false, mv(a, t, dt){ if (a.go && a.y < 6) { a.y += 1.4 * dt; a.vy = 1.4; } }}; return {v0, ag: [park, ped], trig(ego){ if (!ped.go && ped.x - ego.x <= D) ped.go = true; }}; }
  if (kind === 'brake') { const [dec, T] = p; return {v0: 14, ag: [{kind: 'car', x: 4.5 + T * 14, y: 0, v: 14, l: 4.5, w: 1.9, vy: 0, mv(a, t, dt){ if (t >= 3) a.v = Math.max(0, a.v - dec * dt); a.x += a.v * dt; }}]}; }
  const [v0, busy] = p; const ag = [{kind: 'stopped', x: 70, y: 0, v: 0, l: 4.5, w: 1.9, vy: 0}]; if (busy) ag.push({kind: 'car', x: -20, y: 3.5, v: 16, l: 4.5, w: 1.9, vy: 0}); return {v0, ag};
}
function polAcc(pol, ego, ag, vset){
  if (pol === 'const') return [0, ego.lane];
  if (pol === 'mimic') return [idmJS(ego.v, ag.some(a => a.kind === 'parked' && a.x - ego.x > 0 && a.x - ego.x < 45) ? 7 : vset, 1e9, 0), ego.lane];
  const eye = [ego.x + 1.5, ego.y]; let lg = Infinity, lv = 0, tl = ego.lane, vmax = vset;
  for (const a of ag) {
    if (a.kind === 'parked') { if (pol === 'careful' && a.x - ego.x > 0 && a.x - ego.x < 45) vmax = Math.min(vmax, 7); continue; }
    const dx = a.x - ego.x; if (dx < -4.5 || dx > 80) continue;
    if (ag.some(b => b !== a && b.kind === 'parked' && segHitsBox(eye, [a.x, a.y], b))) continue;
    let inl = Math.abs(a.y - ego.y) < (1.9 + a.w) / 2 + .3;
    if (pol === 'careful' && !inl) inl = Math.abs(a.y + a.vy * 1.5 - ego.y) < (1.9 + a.w) / 2 + .3;
    if (!inl || dx < 0) continue;
    const gap = dx - (4.5 + a.l) / 2;
    if (a.kind === 'stopped' && ego.lane === 0 && gap < 50) { if (ag.every(b => b === a || !(Math.abs(b.y - 3.5) < 1.5 && b.x - ego.x > -25 && b.x - ego.x < 30))) { tl = 1; continue; } }
    if (gap < lg) { lg = gap; lv = a.v; }
  }
  return [lg < Infinity ? idmJS(ego.v, vmax, lg, ego.v - lv) : idmJS(ego.v, vmax, 1e9, 0), tl];
}
function runScene(kind, p, pol, rec, delay){
  const S = mkScene(kind, p), dt = .05, ego = {x: 0, y: 0, v: S.v0, lane: 0}, buf = new Array(Math.round((delay === undefined ? .2 : delay) / dt)).fill(0);
  let hit = false, minT = Infinity, frames = [];
  for (let k = 0; k < 280; k++) {
    const t = k * dt; if (S.trig) S.trig(ego);
    const [acc, lane] = polAcc(pol, ego, S.ag, S.v0); ego.lane = lane;
    buf.push(acc); const a = clamp(buf.shift(), -8, 2);
    ego.v = Math.max(0, ego.v + a * dt); ego.x += ego.v * dt; ego.y += clamp(3.5 * ego.lane - ego.y, -1.2 * dt, 1.2 * dt);
    S.ag.forEach(g => { if (g.mv) g.mv(g, t, dt); else g.x += g.v * dt; });
    if (rec) frames.push({t, ego: {...ego}, ag: S.ag.map(g => ({...g}))});
    for (const g of S.ag) { const dx = g.x - ego.x, dy = g.y - ego.y; if (Math.abs(dx) < (4.5 + g.l) / 2 && Math.abs(dy) < (1.9 + g.w) / 2) hit = true; if (Math.abs(dy) < (1.9 + g.w) / 2 && dx > 0 && ego.v > g.v + .1) minT = Math.min(minT, Math.max(0, dx - (4.5 + g.l) / 2) / (ego.v - g.v)); }
    if (hit) break;
  }
  return {hit, minT, frames};
}
const SC_GRID = {cutin: {xs: [2, 6, 10, 15], ys: [2, 5, 8], xn: '切进来时的车距（米）', yn: '速度差（米/秒）'}, ghost: {xs: [12, 18, 24, 30, 40], ys: [8, 11, 14], xn: '人冒出来时离自车（米）', yn: '自车速度（米/秒）'}, brake: {xs: [4, 6, 8], ys: [.6, 1, 1.5], xn: '前车减速度（米/秒²）', yn: '时距（秒）'}, static: {xs: [10, 14], ys: [0, 1], xn: '自车速度（米/秒）', yn: '左车道有车（0 没有 1 有）'}};
const SC_NAME = {cutin: '加塞', ghost: '鬼探头', brake: '前车急刹', static: '静止车'}, POL_NAME = {const: '匀速（不管别人）', idm: 'IDM 跟车', careful: 'IDM + 小心'};

dev('#scnFig', fig => {
  const svg = $('svg', fig);
  let kind = 'ghost', pol = 'idm', px = 1, py = 1, res, fi = 0;
  const kinds = ['cutin', 'ghost', 'brake', 'static'], pols = ['const', 'idm', 'careful'];
  btnRow($('.btns', fig), kinds.map(k => SC_NAME[k]), 1, i => { kind = kinds[i]; px = Math.min(px, SC_GRID[kind].xs.length - 1); py = Math.min(py, SC_GRID[kind].ys.length - 1); run(); });
  btnRow($$('.btns', fig)[1], pols.map(k => POL_NAME[k]), 1, i => { pol = pols[i]; run(); });
  function run(){ const g = SC_GRID[kind]; res = runScene(kind, [g.xs[px], kind === 'static' ? !!g.ys[py] : g.ys[py]], pol, true); fi = 0; grid(); }
  function grid(){
    const g = SC_GRID[kind], box = $('.scgrid', fig);
    let h = '<div class="dim" style="font-size:12.5px">' + g.yn + ' ↓　' + g.xn + ' →　（点一格换参数；红 = 撞）</div><table class="t tt"><tr><th></th>' + g.xs.map(x => '<th>' + x + '</th>').join('') + '</tr>';
    g.ys.forEach((y, j) => { h += '<tr><th>' + y + '</th>' + g.xs.map((x, i) => { const r = runScene(kind, [x, kind === 'static' ? !!y : y], pol); return '<td data-i="' + i + '" data-j="' + j + '" style="cursor:pointer;text-align:center;' + (r.hit ? 'background:var(--red);color:var(--paper)' : '') + (i === px && j === py ? ';outline:2px solid var(--ink)' : '') + '">' + (r.hit ? '撞' : (isFinite(r.minT) ? r.minT.toFixed(1) + ' 秒' : '—')) + '</td>'; }).join('') + '</tr>'; });
    box.innerHTML = h + '</table><p class="dim" style="font-size:12.5px">没撞的格子写的是最小碰撞时间。</p>';
    $$('td[data-i]', box).forEach(td => td.onclick = () => { px = +td.dataset.i; py = +td.dataset.j; run(); });
  }
  function draw(){
    if (!res) return;
    const f = res.frames[Math.min(fi, res.frames.length - 1)], cx = f.ego.x + 20, X = x => 280 + (x - cx) * 6, Y = y => 110 - y * 12;
    let h = '<rect x="0" y="' + Y(5.25) + '" width="560" height="' + (Y(-1.75) - Y(5.25)) + '" fill="var(--road)" opacity=".2"/><line x1="0" x2="560" y1="' + Y(1.75) + '" y2="' + Y(1.75) + '" stroke="var(--lane)" stroke-dasharray="10 8"/><rect x="0" y="' + Y(-1.75) + '" width="560" height="' + (Y(-4.6) - Y(-1.75)) + '" fill="var(--paper-2)" opacity=".6"/>';
    const box = (x, y, l, w, c) => '<rect x="' + (X(x - l / 2)).toFixed(1) + '" y="' + Y(y + w / 2).toFixed(1) + '" width="' + (l * 6).toFixed(1) + '" height="' + (w * 12).toFixed(1) + '" fill="' + c + '"/>';
    f.ag.forEach(g => { h += box(g.x, g.y, g.l, g.w, g.kind === 'ped' ? 'var(--red)' : g.kind === 'parked' || g.kind === 'stopped' ? 'var(--ink-3)' : 'var(--ink-2)'); });
    h += box(f.ego.x, f.ego.y, 4.5, 1.9, 'var(--main)');
    const eye = [f.ego.x + 1.5, f.ego.y];
    f.ag.filter(g => g.kind === 'ped').forEach(g => { const hidden = f.ag.some(b => b.kind === 'parked' && segHitsBox(eye, [g.x, g.y], b)); h += '<line x1="' + X(eye[0]) + '" y1="' + Y(eye[1]) + '" x2="' + X(g.x) + '" y2="' + Y(g.y) + '" stroke="' + (hidden ? 'var(--ink-3)' : 'var(--red)') + '" stroke-dasharray="3 3"/>' + txt(X(g.x), Y(g.y) - 10, hidden ? '看不见' : '看见了', {s: 10.5, c: hidden ? 'var(--ink-3)' : 'var(--red)'}); });
    h += txt(10, 200, f.t.toFixed(1) + ' 秒　自车 ' + f.ego.v.toFixed(1) + ' 米/秒', {s: 12, a: 'start'});
    svg.innerHTML = h;
    $('.say', fig).textContent = SC_NAME[kind] + '，' + POL_NAME[pol] + '：' + (res.hit ? '撞了。' : '没撞，最小碰撞时间 ' + (isFinite(res.minT) ? res.minT.toFixed(1) + ' 秒' : '—') + '。');
  }
  whenVisible(svg, dt => { if (res) { fi = fi >= res.frames.length - 1 ? (fi + 1 > res.frames.length + 30 ? 0 : fi + 1) : fi + 1; draw(); } });
  run(); draw();
});
