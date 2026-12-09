/* ---------- 第六章：一格的一生、边开边画 ---------- */
function hexRGB(h){ h = (h || '').trim(); if (h[0] !== '#') return [128, 128, 128]; if (h.length === 4) h = '#' + h[1] + h[1] + h[2] + h[2] + h[3] + h[3]; return [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)); }
dev('#loFig', fig => {
  const svg = $('svg', fig), HIT = .85, MISS = -.4;
  let hist = [0], clampOn = true;
  const LIM = () => clampOn ? 4 : 1e9;
  btnRow($('.btns', fig), ['打中', '穿过', '打中 ×10', '穿过 ×10', '上下限：开', '重来'], -1, i => {
    const L = hist[hist.length - 1];
    if (i === 0) hist.push(clamp(L + HIT, -LIM(), LIM()));
    else if (i === 1) hist.push(clamp(L + MISS, -LIM(), LIM()));
    else if (i === 2) { let x = L; for (let k = 0; k < 10; k++) { x = clamp(x + HIT, -LIM(), LIM()); hist.push(x); } }
    else if (i === 3) { let x = L; for (let k = 0; k < 10; k++) { x = clamp(x + MISS, -LIM(), LIM()); hist.push(x); } }
    else if (i === 4) { clampOn = !clampOn; $$('.btns button', fig)[4].textContent = '上下限：' + (clampOn ? '开' : '关'); }
    else hist = [0];
    if (hist.length > 120) hist = hist.slice(-120);
    draw();
  });
  function draw(){
    const n = Math.max(hist.length, 20), lmax = Math.max(4.5, ...hist.map(Math.abs)) * 1.05;
    const X = i => 40 + i / (n - 1) * 500, Yl = l => 70 - l / lmax * 55, Yp = p => 210 - p * 80;
    let h = '<line x1="40" x2="540" y1="' + Yl(0) + '" y2="' + Yl(0) + '" stroke="var(--rule)"/>';
    h += '<rect x="40" y="' + Yl(.4) + '" width="500" height="' + (Yl(-.3) - Yl(.4)) + '" fill="var(--ink-3)" opacity=".12"/>';
    h += txt(36, Yl(0) + 4, 'l = 0', {s: 10.5, a: 'end', c: 'var(--ink-3)'}) + txt(544, Yl(.4) - 3, '有东西', {s: 10.5, a: 'start', c: 'var(--ink-3)'}) + txt(544, Yl(-.3) + 11, '空的', {s: 10.5, a: 'start', c: 'var(--ink-3)'});
    if (clampOn) h += '<line x1="40" x2="540" y1="' + Yl(4) + '" y2="' + Yl(4) + '" stroke="var(--red)" stroke-dasharray="3 3" opacity=".6"/><line x1="40" x2="540" y1="' + Yl(-4) + '" y2="' + Yl(-4) + '" stroke="var(--red)" stroke-dasharray="3 3" opacity=".6"/>';
    h += '<polyline points="' + hist.map((l, i) => X(i).toFixed(1) + ',' + Yl(l).toFixed(1)).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="2"/>';
    h += '<line x1="40" x2="540" y1="' + Yp(0) + '" y2="' + Yp(0) + '" stroke="var(--rule)"/><line x1="40" x2="540" y1="' + Yp(1) + '" y2="' + Yp(1) + '" stroke="var(--rule)" stroke-dasharray="2 3"/>';
    h += txt(36, Yp(0) + 4, 'p = 0', {s: 10.5, a: 'end', c: 'var(--ink-3)'}) + txt(36, Yp(1) + 4, '1', {s: 10.5, a: 'end', c: 'var(--ink-3)'});
    h += '<polyline points="' + hist.map((l, i) => X(i).toFixed(1) + ',' + Yp(1 / (1 + Math.exp(-l))).toFixed(1)).join(' ') + '" fill="none" stroke="var(--ter)" stroke-width="2"/>';
    svg.innerHTML = h;
    const L = hist[hist.length - 1], p = 1 / (1 + Math.exp(-L)), st = L > .4 ? '有东西' : L < -.3 ? '空的' : '不知道';
    const need = L > -.3 ? Math.ceil((L + .3) / .4 + 1e-9) : 0;
    $('.say', fig).textContent = '现在 l = ' + L.toFixed(2) + '，p = ' + p.toFixed(3) + '，算“' + st + '”。' + (need ? '还要连续穿过 ' + need + ' 次才会变成“空的”。' : '');
  }
  draw();
});

dev('#occFig', fig => {
  const cv = $('canvas', fig), ctx = cv.getContext('2d');
  const X0 = -12, Y0 = -12, SIZE = 144, RES = .5, N = SIZE / RES;
  const off = document.createElement('canvas'); off.width = N; off.height = N;
  const octx = off.getContext('2d'), img = octx.createImageData(N, N);
  let L, cars, ego, t, run = true, onlyStatic = false, acc = 0, frames = 0;
  function reset(){
    L = new Float32Array(N * N); cars = spawnCars(TOWN, 10, 21); ego = cars.shift(); ego.v = 8; t = 0; frames = 0; acc = 0;
  }
  reset();
  btnRow($('.btns', fig), ['开', '暂停', '重来', '车的点：画进地图', '车的点：去掉'], 0, i => {
    if (i === 0) run = true; else if (i === 1) run = false; else if (i === 2) reset(); else if (i === 3) onlyStatic = false; else onlyStatic = true;
    paint();
  });
  function scan(){
    const obs = TOWN.statics.map(b => [b, false]).concat(cars.map(c => [c, true]));
    const ox = ego.x + Math.cos(ego.yaw) * 1.2, oy = ego.y + Math.sin(ego.yaw) * 1.2;
    const free = new Uint8Array(N * N), hit = new Uint8Array(N * N);
    for (let k = 0; k < 360; k++) {
      const a = k * Math.PI / 180, dx = Math.cos(a), dy = Math.sin(a);
      let best = 60, isCar = false;
      obs.forEach(([b, c]) => { const r = rayBox(ox, oy, dx, dy, b); if (r < best) { best = r; isCar = c; } });
      if (onlyStatic && isCar) continue;
      const end = best < 60;
      for (let s = 0; s < best - (end ? RES : 0); s += RES / 2) {
        const i = Math.floor((ox + dx * s - X0) / RES), j = Math.floor((oy + dy * s - Y0) / RES);
        if (i >= 0 && j >= 0 && i < N && j < N) free[j * N + i] = 1;
      }
      if (end) { const i = Math.floor((ox + dx * best - X0) / RES), j = Math.floor((oy + dy * best - Y0) / RES); if (i >= 0 && j >= 0 && i < N && j < N) hit[j * N + i] = 1; }
    }
    for (let q = 0; q < N * N; q++) { if (hit[q]) L[q] = Math.min(4, L[q] + .85); else if (free[q]) L[q] = Math.max(-4, L[q] - .4); }
    frames++;
  }
  function paint(){
    const fr = hexRGB(cssv('--paper')), un = hexRGB(cssv('--ink-3')), oc = hexRGB(cssv('--ink'));
    let nf = 0, no = 0, nu = 0;
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
      const l = L[j * N + i], q = ((N - 1 - j) * N + i) * 4;
      let c;
      if (l > .4) { c = oc; no++; } else if (l < -.3) { c = fr; nf++; } else { c = un; nu++; }
      img.data[q] = c[0]; img.data[q + 1] = c[1]; img.data[q + 2] = c[2]; img.data[q + 3] = l > .4 || l < -.3 ? 255 : 90;
    }
    octx.putImageData(img, 0, 0);
    ctx.clearRect(0, 0, cv.width, cv.height);
    ctx.fillStyle = cssv('--paper-2'); ctx.fillRect(0, 0, cv.width, cv.height);
    ctx.imageSmoothingEnabled = false;
    const sc = Math.min(cv.width, cv.height) / N, offx = (cv.width - N * sc) / 2;
    ctx.drawImage(off, offx, 0, N * sc, N * sc);
    const toPx = (x, y) => [offx + (x - X0) / RES * sc, (N - (y - Y0) / RES) * sc];
    ctx.fillStyle = cssv('--ter'); ctx.globalAlpha = .55;
    cars.forEach(c => { const p = toPx(c.x, c.y); ctx.beginPath(); ctx.arc(p[0], p[1], 3, 0, 7); ctx.fill(); });
    ctx.globalAlpha = 1; ctx.fillStyle = cssv('--main');
    const e = toPx(ego.x, ego.y); ctx.beginPath(); ctx.arc(e[0], e[1], 5, 0, 7); ctx.fill();
    ctx.fillStyle = cssv('--ink'); ctx.font = '12px JetBrains Mono, monospace';
    ctx.fillText('t = ' + t.toFixed(1) + ' 秒', 8, 16);
    $('.say', fig).textContent = '更新了 ' + frames + ' 帧：空 ' + nf + ' 格，有东西 ' + no + ' 格，不知道 ' + nu + ' 格。' + (onlyStatic ? '打在车上的射线整束扔掉，地图里只剩楼的外墙，没有拖影（代价是车身后面的格子也没被更新）。' : '蓝点是别的车，它们开过的路面上会留下一串墨色的点，过一会儿才被洗掉。');
  }
  whenVisible(cv, dt => {
    if (!run) return;
    dt *= 1.5; t += dt; acc += dt;
    cars.forEach(c => stepCar(c, dt)); stepCar(ego, dt);
    if (acc >= .25) { acc = 0; scan(); paint(); }
  });
  scan(); paint();
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', paint);
});
