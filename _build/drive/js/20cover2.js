/* ---------- 第二部封面：不确定性会长大，也会缩小 ---------- */
/* 一维卡尔曼（位置、速度两个状态）：第二部好几个装置都用它。x、y 两个方向互不相关时，二维的匀速卡尔曼正好拆成两个这样的一维 */
function kf1(q, dt){
  const F = [[1, dt], [0, 1]], Q = [[q * dt ** 3 / 3, q * dt ** 2 / 2], [q * dt ** 2 / 2, q * dt]];
  return {
    x: [0, 0], P: [[1, 0], [0, 25]],
    predict(){
      const [p, v] = this.x; this.x = [p + dt * v, v];
      const P = this.P, a = P[0][0] + dt * (P[1][0] + P[0][1]) + dt * dt * P[1][1], b = P[0][1] + dt * P[1][1], d = P[1][1];
      this.P = [[a + Q[0][0], b + Q[0][1]], [b + Q[1][0], d + Q[1][1]]];
    },
    update(z, r){
      const P = this.P, S = P[0][0] + r, k0 = P[0][0] / S, k1 = P[1][0] / S, y = z - this.x[0];
      this.x = [this.x[0] + k0 * y, this.x[1] + k1 * y];
      this.P = [[(1 - k0) * P[0][0], (1 - k0) * P[0][1]], [P[1][0] - k1 * P[0][0], P[1][1] - k1 * P[0][1]]];
      return y * y / S;
    }
  };
}
dev('#fogFig', fig => {
  const svg = $('svg', fig);
  let g = 2, on = true;
  btnRow($('.btns', fig), ['有卫星定位', '关掉卫星定位'], 0, i => { on = !i; draw(); });
  function draw(){
    const dt = .1, T = 60, sig = [], fixes = [];
    let P = .25;
    const qd = .08;                              // 航位推算每 0.1 秒多出来的方差（示意）
    for (let k = 0; k <= T / dt; k++) {
      const t = k * dt;
      P += qd * dt * (1 + t / 30);               // 越推越没把握，而且越来越快（朝向的误差会让位置误差加速长大）
      if (on && k > 0 && k % 50 === 0) { const R = g * g, K = P / (P + R); P = (1 - K) * P; fixes.push(k); }
      sig.push(Math.sqrt(P));
    }
    const W = 560, top = 18, H1 = 150, X = t => 44 + t / T * 500, Y = s => top + H1 - Math.min(s, 6) / 6 * H1;
    let h = '<rect x="44" y="' + top + '" width="500" height="' + H1 + '" fill="none" stroke="var(--rule)"/>';
    for (let s = 0; s <= 6; s += 2) h += '<line x1="44" x2="544" y1="' + Y(s) + '" y2="' + Y(s) + '" stroke="var(--rule)" stroke-width=".6"/>' + txt(40, Y(s) + 4, s + ' 米', {s: 10.5, a: 'end', c: 'var(--ink-3)', halo: false});
    h += '<polyline points="' + sig.map((s, k) => X(k * dt).toFixed(1) + ',' + Y(s).toFixed(1)).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="2"/>';
    fixes.forEach(k => { h += '<circle cx="' + X(k * dt) + '" cy="' + Y(sig[k]) + '" r="3.5" fill="var(--ter)"/>'; });
    h += txt(294, top + H1 + 18, '时间（秒）→  橙线：位置的不确定性（标准差）；蓝点：收到一次卫星定位', {s: 11, c: 'var(--ink-3)'});
    // 下面一条路：几个时刻的椭圆
    const ry = 270;
    h += '<rect x="20" y="' + (ry - 16) + '" width="530" height="32" fill="var(--road)" rx="3"/><line x1="20" x2="550" y1="' + ry + '" y2="' + ry + '" stroke="var(--lane)" stroke-dasharray="8 8"/>';
    [5, 15, 25, 35, 45, 55].forEach(t => {
      const k = Math.round(t / dt), x = X(t), r = Math.min(sig[k], 6) * 7;
      h += '<ellipse cx="' + x + '" cy="' + ry + '" rx="' + Math.max(r, 3) + '" ry="' + Math.max(r * .6, 2.5) + '" fill="var(--main)" fill-opacity=".14" stroke="var(--main)"/><rect x="' + (x - 6) + '" y="' + (ry - 3) + '" width="12" height="6" fill="var(--main)"/>' + txt(x, ry + 34, t + ' 秒', {s: 10.5, c: 'var(--ink-3)'});
    });
    svg.innerHTML = h;
    const mx = Math.max(...sig);
    $('.say', fig).textContent = on ? '每 5 秒一次卫星定位，误差 ' + g.toFixed(1) + ' 米：不确定性像锯齿一样，涨上去、压下来；最大 ' + mx.toFixed(1) + ' 米。卫星定位越不准，压得越少。' : '没有卫星定位：不确定性一直涨，60 秒后到了 ' + sig[sig.length - 1].toFixed(1) + ' 米，而且越涨越快。';
  }
  slider('fogG', v => (+v).toFixed(1) + ' 米', v => { g = +v; draw(); });
});
