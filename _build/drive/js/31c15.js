/* ---------- 第十五章：跟车、黄灯的两难 ---------- */
function idmJS(v, v0, gap, dv, T, s0, a, b){ T = T === undefined ? 1.5 : T; s0 = s0 === undefined ? 2 : s0; a = a || 1.5; b = b || 2; const ss = s0 + Math.max(0, v * T + v * dv / (2 * Math.sqrt(a * b))); return a * (1 - (v / v0) ** 4 - (ss / Math.max(gap, .1)) ** 2); }
dev('#idmFig', fig => {
  const svg = $('svg', fig);
  let T = 1.5, D = 0, lead = 6;
  btnRow($('.btns', fig), ['前车减速 6', '前车减速 8', '前车减速 9（比自车还猛）'], 0, i => { lead = [6, 8, 9][i]; draw(); });
  function sim(){
    const dt = .05; let xl = 40 + 4.5, vl = 15, xe = 0, ve = 15; const buf = new Array(Math.round(D / dt)).fill(0);
    const G = [], A = []; let hit = false, minG = 1e9, maxD = 0;
    for (let k = 0; k < 400; k++) {
      const t = k * dt, al = t >= 8 && vl > 0 ? -lead : 0, gap = xl - xe - 4.5;
      buf.push(idmJS(ve, 15, gap, ve - vl, T)); const a = clamp(buf.shift(), -8, 2);
      vl = Math.max(0, vl + al * dt); xl += vl * dt; ve = Math.max(0, ve + a * dt); xe += ve * dt;
      const g = xl - xe - 4.5; G.push(Math.max(g, 0)); A.push(-a); minG = Math.min(minG, g); maxD = Math.max(maxD, -a);
      if (g <= 0) { hit = true; break; }
    }
    return {G, A, hit, minG, maxD};
  }
  function draw(){
    const r = sim(), W = 520, X = i => 42 + i / 400 * (W - 52);
    const Yg = g => 20 + (1 - g / 45) * 110, Ya = a => 170 + (1 - (a + 2) / 10) * 110;
    let h = '';
    [0, 15, 30, 45].forEach(g => { h += '<line x1="42" x2="' + (W - 10) + '" y1="' + Yg(g) + '" y2="' + Yg(g) + '" stroke="var(--rule)"/>' + txt(38, Yg(g) + 4, g + ' 米', {s: 10, a: 'end', c: 'var(--ink-3)', halo: false}); });
    [-2, 0, 4, 8].forEach(a => { h += '<line x1="42" x2="' + (W - 10) + '" y1="' + Ya(a) + '" y2="' + Ya(a) + '" stroke="' + (a === 8 ? 'var(--red)' : 'var(--rule)') + '"' + (a === 8 ? ' stroke-dasharray="4 3"' : '') + '/>' + txt(38, Ya(a) + 4, a, {s: 10, a: 'end', c: 'var(--ink-3)', halo: false}); });
    h += txt(48, 16, '两车距离', {s: 11, a: 'start', c: 'var(--ink-3)'}) + txt(48, 166, '自车减速度（米/秒²）', {s: 11, a: 'start', c: 'var(--ink-3)'});
    h += '<line x1="' + X(160) + '" x2="' + X(160) + '" y1="18" y2="282" stroke="var(--ink-3)" stroke-dasharray="3 3"/>' + txt(X(160) + 4, 296, '第 8 秒前车刹车', {s: 10.5, a: 'start', c: 'var(--ink-3)', halo: false});
    h += '<polyline points="' + r.G.map((g, i) => X(i).toFixed(1) + ',' + Yg(g).toFixed(1)).join(' ') + '" fill="none" stroke="var(--ter)" stroke-width="2"/>';
    h += '<polyline points="' + r.A.map((a, i) => X(i).toFixed(1) + ',' + Ya(a).toFixed(1)).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="2"/>';
    if (r.hit) h += '<circle cx="' + X(r.G.length - 1) + '" cy="' + Yg(0) + '" r="7" fill="var(--red)"/>';
    svg.innerHTML = h;
    $('.say', fig).textContent = (r.hit ? '撞上了。' : '没撞，') + '最小车距 ' + Math.max(0, r.minG).toFixed(1) + ' 米，最大减速度 ' + r.maxD.toFixed(1) + ' 米/秒²' + (r.maxD >= 7.9 && !r.hit ? '：刹车踩满了，差一点。' : r.maxD > 5 && !r.hit ? '：刹得很急。' : '。');
  }
  slider('imT', v => (+v).toFixed(1) + ' 秒', v => { T = +v; draw(); });
  slider('imD', v => (+v).toFixed(1) + ' 秒', v => { D = +v; draw(); });
});

dev('#fsmFig', fig => {
  const svg = $('svg', fig);
  let ty = 10, yl = 3;
  function sim(){
    const dt = .05, line = 150, bOK = 3; let x = 0, v = 13, dec = null, passed = false, log = [], st = '巡航', X = [], S = [];
    for (let k = 0; k < 900; k++) {
      const t = k * dt, cyc = 43, u = ((t - ty + 20) % cyc + cyc) % cyc, ls = u < 20 ? 'g' : u < 20 + yl ? 'y' : 'r';
      const gl = line - x; let stop = false;
      if (!passed && gl > 0) { if (ls === 'r') { stop = true; dec = null; } else if (ls === 'y') { if (dec === null) dec = v * v / (2 * bOK) < gl; stop = dec; } else dec = null; }
      const a = clamp(stop ? idmJS(v, 13, gl - 1, v) : idmJS(v, 13, 1e9, 0), -8, 2);
      let ns = stop ? (v < .3 ? '停车等灯' : '减速停车') : (st === '停车等灯' || (st === '起步' && v < 5)) ? '起步' : '巡航';
      if (ns !== st) { log.push([t, ns]); st = ns; }
      v = Math.max(0, v + a * dt); x += v * dt;
      if (x > line && !passed) { passed = true; log.push([t, '过停止线（灯：' + ({g: '绿', y: '黄', r: '红'})[ls] + '）']); }
      X.push(x); S.push(ls);
    }
    return {log, X, S};
  }
  function draw(){
    const r = sim(), sx = x => 20 + x / 200 * 520;
    const v0 = 13, zoneA = v0 * v0 / (2 * 3), zoneB = v0 * yl;           // 停不住：离线 < zoneA；过不去：离线 > zoneB
    let h = '<rect x="20" y="60" width="520" height="34" fill="var(--road)" opacity=".25"/>';
    if (zoneA > zoneB) h += '<rect x="' + sx(150 - zoneA) + '" y="60" width="' + (sx(150 - zoneB) - sx(150 - zoneA)) + '" height="34" fill="var(--main)" opacity=".25"/>' + txt((sx(150 - zoneA) + sx(150 - zoneB)) / 2, 54, '两难区', {s: 11, c: 'var(--main)'});
    h += '<line x1="' + sx(150) + '" x2="' + sx(150) + '" y1="56" y2="98" stroke="var(--ink)" stroke-width="3"/>';
    const k0 = Math.round(ty / .05), xy = r.X[Math.min(r.X.length - 1, k0)];
    h += '<rect x="' + (sx(xy) - 9) + '" y="70" width="18" height="12" fill="var(--ter)"/>' + txt(sx(xy), 112, '变黄那一刻', {s: 10.5, c: 'var(--ter)'});
    [0, 50, 100, 150, 200].forEach(x => { h += txt(sx(x), 130, x + ' 米', {s: 10, c: 'var(--ink-3)', halo: false}); });
    r.log.slice(0, 5).forEach(([t, s], i) => { h += txt(24, 156 + i * 15, t.toFixed(1) + ' 秒　' + s, {s: 11.5, a: 'start'}); });
    svg.innerHTML = h;
    const gl = 150 - xy;
    $('.say', fig).textContent = '变黄时离停止线 ' + gl.toFixed(1) + ' 米：按 3 米/秒² 停车要 ' + zoneA.toFixed(1) + ' 米，' + yl + ' 秒黄灯能开 ' + zoneB.toFixed(1) + ' 米。' + (gl < 0 ? '已经过线了。' : gl >= zoneA ? '停得住，停。' : gl <= zoneB ? '停不住，但黄灯内能过去，过。' : '在两难区里：停不住，黄灯内也过不去。延长黄灯或者提前减速才能消掉它。');
  }
  slider('fsY', v => (+v).toFixed(1) + ' 秒', v => { ty = +v; draw(); });
  slider('fsL', v => (+v).toFixed(1) + ' 秒', v => { yl = +v; draw(); });
});
