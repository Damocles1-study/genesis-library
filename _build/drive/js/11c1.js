/* ---------- 第一章：坐标系 ---------- */
function axesSVG(m, x, y, yaw, len, col, lx, ly){
  const c = Math.cos(yaw), s = Math.sin(yaw);
  const ax = [x + c * len, y + s * len], ay = [x - s * len, y + c * len];
  return '<line x1="' + m.X(x) + '" y1="' + m.Y(y) + '" x2="' + m.X(ax[0]) + '" y2="' + m.Y(ax[1]) + '" stroke="' + col + '" stroke-width="2" marker-end="url(#arr1)"/>' +
    '<line x1="' + m.X(x) + '" y1="' + m.Y(y) + '" x2="' + m.X(ay[0]) + '" y2="' + m.Y(ay[1]) + '" stroke="' + col + '" stroke-width="2" stroke-dasharray="4 2" marker-end="url(#arr1)"/>' +
    txt(m.X(ax[0]) + 8 * c, m.Y(ax[1]) - 8 * s + 4, lx || 'x', {s: 12, c: col, w: 1}) + txt(m.X(ay[0]) - 8 * s, m.Y(ay[1]) - 8 * c + 4, ly || 'y', {s: 12, c: col, w: 1});
}
const ARR1 = '<defs><marker id="arr1" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs>';
dev('#frameFig', fig => {
  const svg = $('svg', fig), V = {x0: -4, y0: -4, x1: 52, y1: 32, W: 560, H: 360}, m = mapper(V);
  const ego = {x: 12, y: 8, yaw: rad(30), l: 4.5, w: 1.9}, tg = {x: 34, y: 20, yaw: rad(-10), l: 4.5, w: 1.9};
  let wrong = false, drag = null;
  btnRow($('.btns', fig), ['正确', '把 T 用反'], 0, i => { wrong = !!i; draw(); });
  const LID = [1.2, 0, 1.9], CAM = [1.8, 0, 1.45], Z = 0.8;
  function draw(){
    const c = Math.cos(ego.yaw), s = Math.sin(ego.yaw), dx = tg.x - ego.x, dy = tg.y - ego.y;
    const bu = c * dx + s * dy, bv = -s * dx + c * dy;               // 车身系
    const lu = bu - LID[0], lv = bv - LID[1], lz = Z - LID[2];       // 激光雷达系
    const cx = -bv, cy = -(Z - CAM[2]), cz = bu - CAM[0];             // 相机系（不考虑俯仰）
    const wx = ego.x + c * tg.x - s * tg.y, wy = ego.y + s * tg.x + c * tg.y; // 用反：把世界坐标当车身坐标变
    let h = ARR1;
    for (let gx = 0; gx <= 48; gx += 8) h += '<line x1="' + m.X(gx) + '" x2="' + m.X(gx) + '" y1="' + m.Y(-4) + '" y2="' + m.Y(32) + '" stroke="var(--rule)" stroke-width=".6"/>';
    for (let gy = 0; gy <= 32; gy += 8) h += '<line y1="' + m.Y(gy) + '" y2="' + m.Y(gy) + '" x1="' + m.X(-4) + '" x2="' + m.X(52) + '" stroke="var(--rule)" stroke-width=".6"/>';
    h += axesSVG(m, 0, 0, 0, 6, 'var(--ink-3)', 'x 东', 'y 北') + txt(m.X(0) + 4, m.Y(0) + 16, 'world', {s: 11, a: 'start', c: 'var(--ink-3)'});
    h += carSVG(m, ego, 'var(--main)') + axesSVG(m, ego.x, ego.y, ego.yaw, 5, 'var(--main)');
    h += carSVG(m, tg, 'var(--ter)');
    h += '<line x1="' + m.X(ego.x) + '" y1="' + m.Y(ego.y) + '" x2="' + m.X(tg.x) + '" y2="' + m.Y(tg.y) + '" stroke="var(--ink-3)" stroke-dasharray="3 3"/>';
    const hx = ego.x + c * 3.2, hy = ego.y + s * 3.2;
    h += '<circle cx="' + m.X(hx) + '" cy="' + m.Y(hy) + '" r="6" fill="var(--paper)" stroke="var(--main)" stroke-width="2"/>';
    if (wrong) {
      const inV = wx > V.x0 && wx < V.x1 && wy > V.y0 && wy < V.y1;
      if (inV) h += '<circle cx="' + m.X(wx) + '" cy="' + m.Y(wy) + '" r="7" fill="none" stroke="var(--red)" stroke-width="2.5"/>' + txt(m.X(wx), m.Y(wy) - 12, '用反以后', {s: 12, c: 'var(--red)'});
      else h += txt(m.X(46), m.Y(29), '用反后的点跑出画面了 →', {s: 12, c: 'var(--red)', a: 'end'});
    }
    svg.innerHTML = h;
    const f2 = v => (v >= 0 ? ' ' : '') + v.toFixed(2);
    $('.fco', fig).innerHTML = '<tr><th>坐标系</th><th>x</th><th>y</th><th>z</th><th>读法</th></tr>' +
      '<tr><td>世界系</td><td class="mono">' + f2(tg.x) + '</td><td class="mono">' + f2(tg.y) + '</td><td class="mono">' + f2(Z) + '</td><td>东、北、上</td></tr>' +
      '<tr><td>车身系</td><td class="mono">' + f2(bu) + '</td><td class="mono">' + f2(bv) + '</td><td class="mono">' + f2(Z) + '</td><td>前、左、上</td></tr>' +
      '<tr><td>激光雷达系</td><td class="mono">' + f2(lu) + '</td><td class="mono">' + f2(lv) + '</td><td class="mono">' + f2(lz) + '</td><td>前、左、上（原点高 1.9 米）</td></tr>' +
      '<tr><td>相机系</td><td class="mono">' + f2(cx) + '</td><td class="mono">' + f2(cy) + '</td><td class="mono">' + f2(cz) + '</td><td>右、下、前</td></tr>';
    const dist = Math.hypot(wx - tg.x, wy - tg.y);
    $('.say', fig).textContent = wrong ? '用反了：拿 T_world_base 去变世界系的点，结果离真实位置差了 ' + dist.toFixed(1) + ' 米，而且程序不会报任何错。' :
      '蓝车在自车的' + (bu > 0 ? '前' : '后') + '方 ' + Math.abs(bu).toFixed(1) + ' 米、' + (bv > 0 ? '左' : '右') + '边 ' + Math.abs(bv).toFixed(1) + ' 米。到了相机系，“左”变成了负的 x，“前”变成了 z。';
  }
  onDrag(svg, p => {
    const w = m.inv(p[0], p[1]), hx = ego.x + Math.cos(ego.yaw) * 3.2, hy = ego.y + Math.sin(ego.yaw) * 3.2;
    if (Math.hypot(w[0] - hx, w[1] - hy) < 1.6) drag = 'rot';
    else if (Math.hypot(w[0] - ego.x, w[1] - ego.y) < 2.6) drag = 'ego';
    else if (Math.hypot(w[0] - tg.x, w[1] - tg.y) < 2.6) drag = 'tg';
    else return false;
  }, p => {
    const w = m.inv(p[0], p[1]);
    if (drag === 'rot') ego.yaw = Math.atan2(w[1] - ego.y, w[0] - ego.x);
    else if (drag === 'ego') { ego.x = clamp(w[0], -2, 50); ego.y = clamp(w[1], -2, 30); }
    else if (drag === 'tg') { tg.x = clamp(w[0], -2, 50); tg.y = clamp(w[1], -2, 30); }
    draw();
  }, () => { drag = null; });
  draw();
});

dev('#orderFig', fig => {
  const svg = $('svg', fig), m = mapper({x0: -9, y0: -5, x1: 15, y1: 8, W: 560, H: 300});
  const shape = [[0, -.4], [2.4, -.4], [2.4, -1], [3.6, 0], [2.4, 1], [2.4, .4], [0, .4]];
  let th = 0, t = 0;
  const tf = (pts, f) => pts.map(f);
  function draw(){
    const c = Math.cos(th), s = Math.sin(th);
    const A = tf(shape, ([x, y]) => [c * x - s * y + t, s * x + c * y]);          // 先转再挪
    const B = tf(shape, ([x, y]) => [c * (x + t) - s * y, s * (x + t) + c * y]);  // 先挪再转
    let h = '<line x1="' + m.X(-9) + '" x2="' + m.X(15) + '" y1="' + m.Y(0) + '" y2="' + m.Y(0) + '" stroke="var(--rule)"/><line y1="' + m.Y(-5) + '" y2="' + m.Y(8) + '" x1="' + m.X(0) + '" x2="' + m.X(0) + '" stroke="var(--rule)"/>';
    h += '<polygon points="' + polyStr(m, shape) + '" fill="var(--paper-2)" stroke="var(--ink-3)"/>';
    h += '<polygon points="' + polyStr(m, A) + '" fill="var(--main)" opacity=".75"/>';
    h += '<polygon points="' + polyStr(m, B) + '" fill="var(--ter)" opacity=".6"/>';
    h += txt(m.X(0), m.Y(0) + 16, '原点（旋转中心）', {s: 11, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    const d = Math.hypot(A[0][0] - B[0][0], A[0][1] - B[0][1]);
    $('.say', fig).textContent = d < 1e-6 ? '两种顺序结果重合。' : '两个结果相距 ' + d.toFixed(2) + '。先挪再转时，挪出去的那一段也跟着绕原点转了。主线里 T_world_base · T_base_lidar 的顺序不能换，就是这个道理。';
  }
  slider('ordA', v => v + '°', v => { th = rad(v); draw(); });
  slider('ordT', v => v, v => { t = v; draw(); });
});
