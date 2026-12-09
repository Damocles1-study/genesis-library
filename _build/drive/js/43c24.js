/* ---------- 第二十四章：最近邻模仿、DAgger（网页简化版） ---------- */
function fwWorld(seed, pol, T = 30){
  // 跟车世界：前车偶尔急刹。pol(状态) → 加速度；状态 [车距, 自车速度, 前车速度]。每 0.1 秒一步，反应延迟 0.2 秒
  const r = rng(seed); let vc = 9 + r() * 5, gap = 15 + r() * 20, v = 8 + r() * 5, vl = vc;
  const ev = []; for (let t0 = 3 + r() * 6; t0 < T; t0 += 6 + r() * 8) ev.push([t0, 1 + r() * 1.5, 4 + r() * 3]);
  const buf = [0, 0], trace = [], visited = []; let hit = false;
  for (let k = 0; k < T * 10; k++) {
    const t = k / 10, s = [gap, v, vl];
    visited.push(s);
    buf.push(clamp(pol(s), -7, 2)); const a = buf.shift();
    const e = ev.find(e => t >= e[0] && t < e[0] + e[1]);
    vl = Math.max(0, vl + (e ? -e[2] : clamp(0.8 * (vc - vl), -2, 1.5)) * 0.1);
    v = Math.max(0, v + a * 0.1); gap += (vl - v) * 0.1;
    trace.push([t, gap, v, vl]);
    if (gap <= 0) { hit = true; break; }
  }
  return {hit, trace, visited};
}
const fwExpert = s => idmJS(s[1], 12, s[0], s[1] - s[2]);
function knnPolicy(D){
  // 最近邻：三个数按大致的尺度缩放后找最近的那条示范
  return s => { let best = 1e18, a = 0; for (const [x, y] of D) { const d = ((x[0] - s[0]) / 10) ** 2 + ((x[1] - s[1]) / 3) ** 2 + ((x[2] - s[2]) / 3) ** 2; if (d < best) { best = d; a = y; } } return a; };
}

dev('#bcFig', fig => {
  const svg = $('svg', fig);
  let nDemo = 3, D = [], round = 0, hist = [], mode = 0;
  const TEST = Array.from({length: 30}, (_, i) => 700 + i);
  function demos(){ D = []; for (let i = 0; i < nDemo; i++) fwWorld(100 + i, fwExpert).visited.forEach((s, k) => { if (k % 2 === 0) D.push([s, fwExpert(s)]); }); round = 0; hist = []; mode = 0; evalNow(); }
  function evalNow(){
    const pol = knnPolicy(D);
    const runs = TEST.map(sd => fwWorld(sd, pol)), ex = TEST.map(sd => fwWorld(sd, fwExpert));
    hist.push({round, mode, n: D.length, hits: runs.filter(r => r.hit).length});
    draw(runs, ex);
  }
  function addRound(byExpert){
    // 每一轮在新的场景（种子 300 + 20×轮次 起）上开：DAgger 由学生开、专家补标注；对照组由专家自己开同样多段
    const pol = byExpert ? fwExpert : knnPolicy(D);
    round++;
    for (let i = 0; i < nDemo; i++) fwWorld(300 + round * 20 + i, pol).visited.forEach((s, k) => { if (k % 2 === 0) D.push([s, fwExpert(s)]); });
    mode = byExpert ? 1 : 2; evalNow();
  }
  function draw(runs, ex){
    // 挑一段学生撞了的（没有就第一段）画车距随时间
    let j = runs.findIndex(r => r.hit); if (j < 0) j = 0;
    const X = t => 40 + t / 30 * 500, Y = g => 190 - Math.min(g, 40) / 40 * 160;
    let h = '<rect x="40" y="30" width="500" height="160" fill="none" stroke="var(--rule)"/><line x1="40" x2="540" y1="' + Y(0) + '" y2="' + Y(0) + '" stroke="var(--red)" stroke-dasharray="3 3"/>';
    const path = (tr, c, w) => '<polyline points="' + tr.map(p => X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1)).join(' ') + '" fill="none" stroke="' + c + '" stroke-width="' + w + '"/>';
    h += path(ex[j].trace, 'var(--ter)', 1.6) + path(runs[j].trace, 'var(--main)', 2);
    if (runs[j].hit) { const p = runs[j].trace[runs[j].trace.length - 1]; h += '<text x="' + X(p[0]) + '" y="' + (Y(0) - 6) + '" fill="var(--red)" font-size="13" text-anchor="middle">撞</text>'; }
    [0, 10, 20, 30].forEach(t => { h += txt(X(t), 206, t + ' 秒', {s: 10, c: 'var(--ink-3)', halo: false}); });
    [0, 20, 40].forEach(g => { h += txt(34, Y(g) + 4, g, {s: 10, a: 'end', c: 'var(--ink-3)', halo: false}); });
    h += txt(44, 22, '车距（米）：蓝 = 专家，橙 = 学生（第 ' + (j + 1) + ' 段测试）', {s: 11, a: 'start', c: 'var(--ink-3)', halo: false});
    svg.innerHTML = h;
    $('.tbl', fig).innerHTML = '<table class="t tt"><tr><th>轮次</th><th>数据量</th><th>30 段测试撞了几段</th></tr>' + hist.map(x => '<tr><td>' + (x.round ? (x.mode === 2 ? 'DAgger 第 ' + x.round + ' 轮' : '专家多开，第 ' + x.round + ' 轮') : '行为克隆') + '</td><td>' + x.n + '</td><td>' + x.hits + '</td></tr>').join('') + '<tr><td>专家自己</td><td>—</td><td>' + ex.filter(r => r.hit).length + '</td></tr></table>';
  }
  slider('bcN', v => v + ' 段', v => { nDemo = +v; demos(); });
  btnRow($('.btns', fig), ['DAgger 再来一轮', '对照：专家多开一轮', '从头开始'], -1, i => { if (i === 2) demos(); else if (hist.length > 1 && hist[hist.length - 1].mode !== (i ? 1 : 2)) { demos(); addRound(i === 1); } else addRound(i === 1); });
});
