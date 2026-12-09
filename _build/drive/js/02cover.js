/* ---------- 封面：一座小镇（车流 + 激光） ---------- */
const TOWN = buildTown();
dev('#heroFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const V = {x0: -12, y0: -12, x1: 132, y1: 132, W: 560, H: 560}, m = mapper(V);
  const cars = spawnCars(TOWN, 11, 7);
  const ego = cars[0]; ego.v = 8;
  let mode = 1, frame = 0;
  const base = townSVG(m, TOWN);
  btnRow($('.btns', fig), ['只看车', '激光', '激光 + 只留看见的'], mode, i => { mode = i; draw(); });
  function draw(){
    let h = base;
    const ex = ego.x + Math.cos(ego.yaw) * 1.2, ey = ego.y + Math.sin(ego.yaw) * 1.2;
    const obs = TOWN.statics.concat(cars.slice(1));
    const seen = new Set();
    if (mode) {
      const N = 180, pts = [];
      for (let k = 0; k < N; k++) {
        const a = ego.yaw + k / N * 2 * Math.PI, dx = Math.cos(a), dy = Math.sin(a);
        let best = 60, who = -1;
        obs.forEach((b, i) => { const t = rayBox(ex, ey, dx, dy, b); if (t < best) { best = t; who = i; } });
        if (who >= 0) seen.add(who);
        pts.push([ex + dx * best, ey + dy * best, who >= 0]);
      }
      h += '<polygon points="' + pts.map(p => P(m, p)).join(' ') + '" fill="var(--ter)" opacity=".10"/>';
      pts.forEach(p => { if (p[2]) h += '<circle cx="' + m.X(p[0]).toFixed(1) + '" cy="' + m.Y(p[1]).toFixed(1) + '" r="1.5" fill="var(--ter)"/>'; });
    }
    let nSeen = 0;
    cars.slice(1).forEach((c, i) => {
      const vis = seen.has(TOWN.statics.length + i);
      if (vis) nSeen++;
      if (mode === 2 && !vis) h += carSVG(m, c, 'none', '');
      else h += carSVG(m, c, vis || !mode ? 'var(--paper-2)' : 'var(--paper-2)', '');
    });
    h += carSVG(m, ego, 'var(--main)', '');
    svg.innerHTML = h;
    if (frame++ % 10 === 0) say.textContent = mode ? '自车周围 60 米内，这一刻被激光扫到的车：' + nSeen + ' 辆（一共 ' + (cars.length - 1) + ' 辆）。被楼或别的车挡住的，激光就看不见。' : '十辆车在路口随机转弯。自车是橙色的那辆。';
  }
  draw();
  whenVisible(svg, dt => { cars.forEach(c => stepCar(c, dt)); draw(); });
});
