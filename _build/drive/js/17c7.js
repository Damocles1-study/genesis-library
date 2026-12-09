/* ---------- 第七章：网页里训练小网络、过拟合、热力图找峰 ---------- */
function gaussR(r){ let u = 0, v = 0; while (!u) u = r(); v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }
dev('#mlpFig', fig => {
  const cv = $('canvas', fig), ctx = cv.getContext('2d'), svg = $('svg', fig);
  let H = 8, LR = .015, net, data, losses, run = true, steps = 0;
  function makeData(){
    const r = rng(3), D = [];
    for (let i = 0; i < 200; i++) {
      const c = i % 2, t = r() * Math.PI;
      const x = c ? 1 - Math.cos(t) : Math.cos(t), y = c ? .5 - Math.sin(t) : Math.sin(t);
      D.push([x + gaussR(r) * .12, y + gaussR(r) * .12, c]);
    }
    return D;
  }
  function init(){
    const r = rng(11), g = () => gaussR(r);
    net = {W1: Array.from({length: H}, () => [g(), g()]), b1: new Array(H).fill(0), W2: Array.from({length: H}, () => g() / Math.sqrt(H)), b2: 0};
    const zeros = () => ({W1: Array.from({length: H}, () => [0, 0]), b1: new Array(H).fill(0), W2: new Array(H).fill(0), b2: 0});
    net.m = zeros(); net.v = zeros();
    net.t = 0; losses = []; steps = 0;
  }
  const nx = x => (x - .5) / 1.2, ny = y => (y - .25) / 1.0;
  function fwd(x, y){
    const h = new Array(H); let z = net.b2;
    for (let j = 0; j < H; j++) { const a = net.W1[j][0] * nx(x) + net.W1[j][1] * ny(y) + net.b1[j]; h[j] = a > 0 ? a : 0; z += net.W2[j] * h[j]; }
    return [1 / (1 + Math.exp(-z)), h];
  }
  function step(){
    const g = {W1: net.W1.map(() => [0, 0]), b1: new Array(H).fill(0), W2: new Array(H).fill(0), b2: 0};
    let L = 0;
    data.forEach(([x, y, c]) => {
      const [p, h] = fwd(x, y), d = (p - c) / data.length;
      L -= (c * Math.log(p + 1e-9) + (1 - c) * Math.log(1 - p + 1e-9)) / data.length;
      g.b2 += d;
      for (let j = 0; j < H; j++) { g.W2[j] += d * h[j]; if (h[j] > 0) { const dh = d * net.W2[j]; g.W1[j][0] += dh * nx(x); g.W1[j][1] += dh * ny(y); g.b1[j] += dh; } }
    });
    net.t++;
    const ad = (k, i, j) => {
      const gv = j === undefined ? (i === undefined ? g[k] : g[k][i]) : g[k][i][j];
      const get = o => j === undefined ? (i === undefined ? o[k] : o[k][i]) : o[k][i][j];
      const set = (o, v) => { if (j !== undefined) o[k][i][j] = v; else if (i !== undefined) o[k][i] = v; else o[k] = v; };
      const m = .9 * get(net.m) + .1 * gv, v = .999 * get(net.v) + .001 * gv * gv;
      set(net.m, m); set(net.v, v);
      const mh = m / (1 - Math.pow(.9, net.t)), vh = v / (1 - Math.pow(.999, net.t));
      set(net, get(net) - LR * mh / (Math.sqrt(vh) + 1e-8));
    };
    for (let j = 0; j < H; j++) { ad('W1', j, 0); ad('W1', j, 1); ad('b1', j); ad('W2', j); }
    ad('b2');
    losses.push(L); if (losses.length > 400) losses.shift();
    steps++;
    return L;
  }
  const X0 = -1.4, X1 = 2.4, Y0 = -1.2, Y1 = 1.7;
  function draw(){
    const W = cv.width, Hh = cv.height, cs = 8, a = hexRGB(cssv('--main')), b = hexRGB(cssv('--ter')), pp = hexRGB(cssv('--paper'));
    for (let py = 0; py < Hh; py += cs) for (let px = 0; px < W; px += cs) {
      const x = X0 + (px + cs / 2) / W * (X1 - X0), y = Y1 - (py + cs / 2) / Hh * (Y1 - Y0), p = fwd(x, y)[0];
      const c = p > .5 ? a : b, k = Math.abs(p - .5) * 1.3;
      ctx.fillStyle = 'rgb(' + c.map((v, i) => Math.round(pp[i] + (v - pp[i]) * k)).join(',') + ')';
      ctx.fillRect(px, py, cs, cs);
    }
    let ok = 0;
    data.forEach(([x, y, c]) => {
      const px = (x - X0) / (X1 - X0) * W, py = (Y1 - y) / (Y1 - Y0) * Hh, p = fwd(x, y)[0];
      if ((p > .5) === (c === 1)) ok++;
      ctx.beginPath(); ctx.arc(px, py, 3.2, 0, 7); ctx.fillStyle = c ? cssv('--main') : cssv('--ter'); ctx.fill(); ctx.strokeStyle = cssv('--paper'); ctx.lineWidth = 1; ctx.stroke();
    });
    const mx = Math.max(.75, ...losses);
    svg.innerHTML = '<rect x="30" y="8" width="262" height="110" fill="none" stroke="var(--rule)"/>' + (losses.length > 1 ? '<polyline points="' + losses.map((l, i) => (30 + i / 399 * 262).toFixed(1) + ',' + (118 - l / mx * 106).toFixed(1)).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="1.6"/>' : '') + txt(26, 16, mx.toFixed(2), {s: 10, a: 'end', c: 'var(--ink-3)', halo: false}) + txt(26, 120, '0', {s: 10, a: 'end', c: 'var(--ink-3)', halo: false}) + txt(160, 136, '损失（最近 400 步）', {s: 10.5, c: 'var(--ink-3)', halo: false});
    $('.say', fig).textContent = '第 ' + steps + ' 步，损失 ' + (losses.length ? losses[losses.length - 1].toFixed(3) : '—') + '，200 个点里分对 ' + ok + ' 个。参数一共 ' + (H * 4 + 1) + ' 个。' + (H <= 2 && steps > 300 ? '只有一两个隐藏单元，边界几乎是直的，弯月分不开。' : '');
  }
  data = makeData(); init();
  btnRow($('.btns', fig), ['训练', '暂停', '重来'], 0, i => { if (i === 0) run = true; else if (i === 1) run = false; else { init(); run = true; } draw(); });
  slider('mlH', v => v, v => { H = v; init(); draw(); });
  slider('mlL', v => (v / 1000).toFixed(3), v => { LR = v / 1000; });
  whenVisible(cv, () => { if (!run || steps > 3000) return; for (let k = 0; k < 4; k++) step(); draw(); });
});

dev('#fitFig', fig => {
  const svg = $('svg', fig);
  let d = 3, n = 14;
  const f = x => Math.sin(2.4 * x) + .3 * x;
  function data(){
    const r = rng(9), tr = [], va = [];
    for (let i = 0; i < n; i++) { const x = -1 + 2 * (i + r()) / n; tr.push([x, f(x) + gaussR(r) * .25]); }
    const r2 = rng(99);
    for (let i = 0; i < 30; i++) { const x = -1 + 2 * r2(); va.push([x, f(x) + gaussR(r2) * .25]); }
    return {tr, va};
  }
  const cheb = (x, k) => { let a = 1, b = x; if (k === 0) return 1; for (let i = 1; i < k; i++) { const c = 2 * x * b - a; a = b; b = c; } return b; };
  function fit(pts){
    const m = d + 1, A = Array.from({length: m}, () => new Array(m + 1).fill(0));
    pts.forEach(([x, y]) => { const ph = []; for (let k = 0; k < m; k++) ph.push(cheb(x, k)); for (let i = 0; i < m; i++) { for (let j = 0; j < m; j++) A[i][j] += ph[i] * ph[j]; A[i][m] += ph[i] * y; } });
    for (let i = 0; i < m; i++) A[i][i] += 1e-9;
    for (let i = 0; i < m; i++) {
      let p = i; for (let r = i + 1; r < m; r++) if (Math.abs(A[r][i]) > Math.abs(A[p][i])) p = r;
      [A[i], A[p]] = [A[p], A[i]];
      for (let r = 0; r < m; r++) if (r !== i) { const k = A[r][i] / A[i][i]; for (let c = i; c <= m; c++) A[r][c] -= k * A[i][c]; }
    }
    const w = A.map((row, i) => row[m] / row[i]);
    return x => w.reduce((s, wk, k) => s + wk * cheb(x, k), 0);
  }
  function draw(){
    const {tr, va} = data(), g = fit(tr);
    const X = x => 30 + (x + 1) / 2 * 330, Y = y => 130 - y * 70;
    const rmse = pts => Math.sqrt(pts.reduce((s, [x, y]) => s + (g(x) - y) ** 2, 0) / pts.length);
    let h = '<rect x="30" y="10" width="330" height="240" fill="none" stroke="var(--rule)"/>';
    let p1 = '', p2 = '';
    for (let i = 0; i <= 200; i++) { const x = -1 + 2 * i / 200; p1 += (i ? ' ' : '') + X(x).toFixed(1) + ',' + Y(f(x)).toFixed(1); p2 += (i ? ' ' : '') + X(x).toFixed(1) + ',' + clamp(Y(g(x)), 4, 256).toFixed(1); }
    h += '<polyline points="' + p1 + '" fill="none" stroke="var(--ink-3)" stroke-dasharray="4 3"/>';
    h += '<polyline points="' + p2 + '" fill="none" stroke="var(--main)" stroke-width="2"/>';
    va.forEach(([x, y]) => { h += '<circle cx="' + X(x).toFixed(1) + '" cy="' + Y(y).toFixed(1) + '" r="3" fill="none" stroke="var(--ter)" stroke-width="1.4"/>'; });
    tr.forEach(([x, y]) => { h += '<circle cx="' + X(x).toFixed(1) + '" cy="' + Y(y).toFixed(1) + '" r="3.4" fill="var(--ink-2)"/>'; });
    // 右边：训练误差和验证误差随次数变化
    const ex = [];
    for (let k = 0; k <= 15; k++) { const dd = d; d = k; const gg = fit(tr); d = dd; const e = pts => Math.sqrt(pts.reduce((s, [x, y]) => s + (gg(x) - y) ** 2, 0) / pts.length); ex.push([e(tr), Math.min(e(va), 3)]); }
    const GX = k => 390 + k / 15 * 160, GY = e => 240 - Math.min(e, 1.2) / 1.2 * 200;
    h += '<rect x="390" y="40" width="160" height="200" fill="none" stroke="var(--rule)"/>';
    h += '<polyline points="' + ex.map((e, k) => GX(k) + ',' + GY(e[0]).toFixed(1)).join(' ') + '" fill="none" stroke="var(--ink-2)" stroke-width="1.6"/>';
    h += '<polyline points="' + ex.map((e, k) => GX(k) + ',' + GY(e[1]).toFixed(1)).join(' ') + '" fill="none" stroke="var(--ter)" stroke-width="1.6"/>';
    h += '<line x1="' + GX(d) + '" x2="' + GX(d) + '" y1="40" y2="240" stroke="var(--main)" stroke-dasharray="3 3"/>';
    h += txt(470, 30, '误差随次数 d 变化', {s: 11}) + txt(392, 254, '0', {s: 10, a: 'start', c: 'var(--ink-3)', halo: false}) + txt(548, 254, '15', {s: 10, a: 'end', c: 'var(--ink-3)', halo: false});
    h += txt(400, 54, '— 训练', {s: 10.5, a: 'start', c: 'var(--ink-2)'}) + txt(400, 68, '— 验证', {s: 10.5, a: 'start', c: 'var(--ter)'});
    svg.innerHTML = h;
    const et = rmse(tr), ev = rmse(va);
    $('.say', fig).textContent = d + ' 次多项式（' + (d + 1) + ' 个参数）、' + n + ' 个训练点：训练误差 ' + et.toFixed(2) + '，验证误差 ' + (ev > 99 ? '很大' : ev.toFixed(2)) + '。' + (d + 1 >= n ? '参数和训练点一样多了：曲线可以穿过每一个训练点，训练误差接近 0，可在点和点之间乱扭。' : ev > et * 2 && d > 4 ? '训练误差还在降，验证误差已经上去了：这就是过拟合。' : d < 2 ? '曲线太简单，连训练点都拟合不好（欠拟合）。' : '');
  }
  slider('ftD', v => v, v => { d = v; draw(); });
  slider('ftN', v => v, v => { n = v; draw(); });
});

dev('#heatFig', fig => {
  const cv = $('canvas', fig), ctx = cv.getContext('2d'), GW = 64, GH = 40, CS = 8;
  const r = rng(17), GT = [], FAKE = [];
  for (let i = 0; i < 8; i++) GT.push([4 + r() * (GW - 8), 4 + r() * (GH - 8), .55 + r() * .45]);
  for (let i = 0; i < 4; i++) FAKE.push([4 + r() * (GW - 8), 4 + r() * (GH - 8), .3 + r() * .35]);
  const Hm = new Float32Array(GW * GH), rn = rng(5);
  for (let j = 0; j < GH; j++) for (let i = 0; i < GW; i++) {
    let v = 0;
    GT.concat(FAKE).forEach(([x, y, a]) => { v = Math.max(v, a * Math.exp(-((i + .5 - x) ** 2 + (j + .5 - y) ** 2) / (2 * 1.4 * 1.4))); });
    Hm[j * GW + i] = clamp(v + (rn() - .5) * .12, 0, 1);
  }
  let thr = .5, nms = true;
  btnRow($('.btns', fig), ['只留局部最大', '超过门槛的格子全算'], 0, i => { nms = !i; draw(); });
  function draw(){
    const a = hexRGB(cssv('--main')), pp = hexRGB(cssv('--paper'));
    for (let j = 0; j < GH; j++) for (let i = 0; i < GW; i++) { const v = Hm[j * GW + i]; ctx.fillStyle = 'rgb(' + a.map((c, k) => Math.round(pp[k] + (c - pp[k]) * v)).join(',') + ')'; ctx.fillRect(i * CS, j * CS, CS, CS); }
    const dets = [];
    for (let j = 0; j < GH; j++) for (let i = 0; i < GW; i++) {
      const v = Hm[j * GW + i]; if (v <= thr) continue;
      if (nms) { let mx = true; for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) { const ii = i + di, jj = j + dj; if (ii >= 0 && jj >= 0 && ii < GW && jj < GH && Hm[jj * GW + ii] > v) mx = false; } if (!mx) continue; }
      dets.push([i + .5, j + .5, v]);
    }
    dets.sort((p, q) => q[2] - p[2]);
    const used = GT.map(() => false); let tp = 0;
    dets.forEach(dd => { let bj = -1, bd = 2.5; GT.forEach((g, k) => { const dist = Math.hypot(dd[0] - g[0], dd[1] - g[1]); if (!used[k] && dist < bd) { bd = dist; bj = k; } }); if (bj >= 0) { used[bj] = true; tp++; dd.push(1); } else dd.push(0); });
    GT.forEach(([x, y]) => { ctx.beginPath(); ctx.arc(x * CS, y * CS, 12, 0, 7); ctx.strokeStyle = cssv('--ter'); ctx.lineWidth = 2; ctx.stroke(); });
    dets.forEach(([x, y, v, ok]) => { ctx.beginPath(); ctx.arc(x * CS, y * CS, 3, 0, 7); ctx.fillStyle = ok ? cssv('--ink') : cssv('--red'); ctx.fill(); });
    const fp = dets.length - tp;
    $('.say', fig).textContent = '门槛 ' + thr.toFixed(2) + '：检测 ' + dets.length + ' 个（黑点对、红点错），找到 ' + tp + ' / ' + GT.length + ' 辆车，误检 ' + fp + ' 个。' + (!nms && dets.length > GT.length * 2 ? '不做局部最大，同一辆车周围一圈格子都超过了门槛，每个都被当成一个检测：精确率一落千丈。' : '');
  }
  slider('htT', v => v.toFixed(2), v => { thr = v; draw(); });
});
