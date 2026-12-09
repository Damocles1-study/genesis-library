/* ---------- 第十二章：地图匹配 ---------- */
dev('#mmFig', fig => {
  const svg = $('svg', fig), m = mapper({x0: -10, y0: -10, x1: 130, y1: 130, W: 400, H: 400});
  const ox = 80;
  // 车道索引：每米一个点
  const IDX = [];
  TOWN.lanes.forEach(l => { for (let s = 0; s < l.length; s += 1) { const [x, y, h] = lanePose(l, s); IDX.push([x, y, h, l.id]); } });
  const byId = {}; TOWN.lanes.forEach(l => byId[l.id] = l);
  const nxt = {}; TOWN.lanes.forEach(l => { const s = new Set([l.id]); l.nexts.forEach(n => { s.add(n.id); n.nexts.forEach(k => s.add(k.id)); }); nxt[l.id] = s; });
  // 一辆车开 90 秒，每秒一个读数
  const c = spawnCars(TOWN, 1, 12)[0]; c.v = 8;
  const truth = [];
  for (let k = 0; k < 900; k++) { stepCar(c, .1); if (k % 10 === 9) truth.push([c.x, c.y, c.yaw, c.lane.id]); }
  const trail = []; { const c2 = spawnCars(TOWN, 1, 12)[0]; c2.v = 8; for (let k = 0; k < 900; k++) { stepCar(c2, .1); trail.push([c2.x, c2.y]); } }
  let sig = 3, mode = 0;
  const noise = (() => { const r = rng(5); return truth.map(() => [gaussR(r), gaussR(r)]); })();
  btnRow($('.btns', fig), ['只看距离', '加上朝向', '隐马尔可夫 + 朝向'], 0, i => { mode = i; draw(); });
  const score = (p, h, useH) => IDX.map(q => Math.hypot(q[0] - p[0], q[1] - p[1]) + (useH ? 4 * Math.abs(Math.sin((q[2] - h) / 2)) * Math.max(1, sig) : 0));
  function nearest(p, h, useH){ const d = score(p, h, useH); let k = 0; d.forEach((v, i) => { if (v < d[k]) k = i; }); return IDX[k][3]; }
  function hmm(obs){
    const cands = obs.map(([p, h]) => { const d = score(p, h, true), best = {}; d.forEach((v, i) => { if (v < 3 * sig + 3) { const id = IDX[i][3]; if (!(id in best) || v < best[id]) best[id] = v; } }); if (!Object.keys(best).length) { let k = 0; d.forEach((v, i) => { if (v < d[k]) k = i; }); best[IDX[k][3]] = d[k]; } return Object.entries(best).map(([id, v]) => [+id, -((v / sig) ** 2) / 2]); });
    let V = cands[0].map(c => c[1]); const back = [];
    for (let t = 1; t < cands.length; t++) {
      const nv = [], bk = [];
      cands[t].forEach(([id, sc]) => { let b = -Infinity, bi = 0; cands[t - 1].forEach(([pid], i) => { const tr = pid === id ? 0 : nxt[pid].has(id) ? -1 : -Infinity; if (V[i] + tr > b) { b = V[i] + tr; bi = i; } }); nv.push(b + sc); bk.push(bi); });
      V = nv; back.push(bk);
    }
    let j = 0; V.forEach((v, i) => { if (v > V[j]) j = i; });
    const path = [cands[cands.length - 1][j][0]];
    for (let t = cands.length - 1; t > 0; t--) { j = back[t - 1][j]; path.push(cands[t - 1][j][0]); }
    return path.reverse();
  }
  function draw(){
    const obs = truth.map((t, k) => [[t[0] + noise[k][0] * sig, t[1] + noise[k][1] * sig], t[2] + noise[k][0] * .05]);
    const got = mode === 2 ? hmm(obs) : obs.map(([p, h]) => nearest(p, h, mode === 1));
    let ok = 0, h = '<g transform="translate(' + ox + ',0)">' + townSVG(m, TOWN, {lanes: true});
    h += '<polyline points="' + trail.map(p => P(m, p)).join(' ') + '" fill="none" stroke="var(--ink-3)" stroke-width="2.4" opacity=".6"/>';
    obs.forEach(([p], k) => { const good = got[k] === truth[k][3]; if (good) ok++; h += '<circle cx="' + m.X(p[0]).toFixed(1) + '" cy="' + m.Y(p[1]).toFixed(1) + '" r="' + (good ? 2.6 : 3.6) + '" fill="' + (good ? 'var(--ter)' : 'var(--red)') + '"/>'; });
    h += '</g>';
    svg.innerHTML = h;
    $('.say', fig).textContent = ['只看距离', '加上朝向', '隐马尔可夫 + 朝向'][mode] + '：' + obs.length + ' 个读数，配对 ' + ok + ' 个（' + Math.round(ok / obs.length * 100) + '%），红点是配错的。' + (mode === 0 && sig >= 2 ? '错的大多配到了对向车道上。' : '');
  }
  slider('mmS', v => (+v).toFixed(1) + ' 米', v => { sig = +v; draw(); });
});
