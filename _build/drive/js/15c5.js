/* ---------- 第五章：L 形拟合、交并比、AP ---------- */
function polyArea(p){ let s = 0; for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i + 1) % p.length]; s += a[0] * b[1] - a[1] * b[0]; } return Math.abs(s) / 2; }
function clipPoly(subj, clip){   // Sutherland–Hodgman，clip 要逆时针
  let out = subj;
  for (let i = 0; i < clip.length && out.length; i++) {
    const A = clip[i], B = clip[(i + 1) % clip.length], inp = out; out = [];
    const side = p => (B[0] - A[0]) * (p[1] - A[1]) - (B[1] - A[1]) * (p[0] - A[0]);
    for (let j = 0; j < inp.length; j++) {
      const P1 = inp[j], P2 = inp[(j + 1) % inp.length], s1 = side(P1), s2 = side(P2);
      if (s1 >= 0) out.push(P1);
      if ((s1 >= 0) !== (s2 >= 0)) { const t = s1 / (s1 - s2); out.push([P1[0] + t * (P2[0] - P1[0]), P1[1] + t * (P2[1] - P1[1])]); }
    }
  }
  return out;
}
function iouBox(a, b){ const A = corners(a), B = corners(b), I = clipPoly(A, B), ia = I.length > 2 ? polyArea(I) : 0; return {iou: ia / (a.l * a.w + b.l * b.w - ia), inter: I}; }

dev('#lshapeFig', fig => {
  const svg = $('svg', fig);
  const m = mapper({x0: -3, y0: -3.6, x1: 9.5, y1: 3.6, W: 360, H: 280});
  let view = 35, prior = false;
  btnRow($('.btns', fig), ['只包住看见的点', '尺寸先验'], 0, i => { prior = !!i; draw(); });
  function pts(){
    // 一辆车停在 (3, 0)，朝向随“看车的角度”变；激光雷达在原点，只看得见朝向它的两面
    const car = {x: 4.2, y: 0, yaw: rad(view), l: 4.5, w: 1.9}, c = corners(car), r = rng(5), P = [];
    for (let k = 0; k < 4; k++) {
      const a = c[k], b = c[(k + 1) % 4], mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
      const nx = b[1] - a[1], ny = -(b[0] - a[0]);
      if (nx * -mx + ny * -my <= 0) continue;          // 外法线背对激光雷达的那一面看不见
      const L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(2, Math.round(L / .22));
      for (let i = 0; i <= n; i++) { const t = i / n; P.push([a[0] + t * (b[0] - a[0]) + (r() - .5) * .06, a[1] + t * (b[1] - a[1]) + (r() - .5) * .06]); }
    }
    return {car, P};
  }
  function fit(P){
    const scores = [];
    let best = null;
    for (let d = 0; d < 90; d++) {
      const th = rad(d), e1 = [Math.cos(th), Math.sin(th)], e2 = [-Math.sin(th), Math.cos(th)];
      const c1 = P.map(p => p[0] * e1[0] + p[1] * e1[1]), c2 = P.map(p => p[0] * e2[0] + p[1] * e2[1]);
      const mn1 = Math.min(...c1), mx1 = Math.max(...c1), mn2 = Math.min(...c2), mx2 = Math.max(...c2);
      let s = 0;
      for (let i = 0; i < P.length; i++) { const d1 = Math.min(mx1 - c1[i], c1[i] - mn1), d2 = Math.min(mx2 - c2[i], c2[i] - mn2); s += 1 / Math.max(Math.min(d1, d2), .05); }
      scores.push(s);
      if (!best || s > best.s) best = {s, th, mn1, mx1, mn2, mx2, e1, e2};
    }
    return {best, scores};
  }
  function draw(){
    const {car, P} = pts(), {best: b, scores} = fit(P);
    let l = b.mx1 - b.mn1, w = b.mx2 - b.mn2, c1 = (b.mn1 + b.mx1) / 2, c2 = (b.mn2 + b.mx2) / 2, yaw = b.th;
    const thin = Math.min(l, w) < 1.2;
    if (prior) {   // 把看得见的边当成贴着的那两条边，往远离传感器的方向撑到 4.5 × 1.9
      // 看见的最长边超过 2.6 米，它就是车长；否则看见的只是车尾（或车头），它是车宽，车长在另一个方向
      const long1 = l >= w, big = Math.max(l, w);
      const along1Long = big >= 2.6 ? long1 : !long1;
      const L1 = along1Long ? 4.5 : 1.9, L2 = along1Long ? 1.9 : 4.5;
      const s1 = c1 > 0 ? 1 : -1, s2 = c2 > 0 ? 1 : -1;
      const n1 = s1 > 0 ? b.mn1 : b.mx1, n2 = s2 > 0 ? b.mn2 : b.mx2;
      c1 = n1 + s1 * L1 / 2; c2 = n2 + s2 * L2 / 2; l = L1; w = L2;
    }
    const box = {x: c1 * b.e1[0] + c2 * b.e2[0], y: c1 * b.e1[1] + c2 * b.e2[1], yaw, l, w};
    const io = iouBox(box, car).iou;
    let h = '<g>';
    h += '<polygon points="' + polyStr(m, corners(car)) + '" fill="none" stroke="var(--ter)" stroke-dasharray="4 3"/>';
    h += '<polygon points="' + polyStr(m, corners(box)) + '" fill="var(--main)" fill-opacity=".12" stroke="var(--main)" stroke-width="2"/>';
    P.forEach(p => { h += '<circle cx="' + m.X(p[0]).toFixed(1) + '" cy="' + m.Y(p[1]).toFixed(1) + '" r="2.4" fill="var(--main)"/>'; });
    h += '<rect x="' + (m.X(0) - 6) + '" y="' + (m.Y(0) - 4) + '" width="12" height="8" fill="var(--ink)"/>' + txt(m.X(0), m.Y(0) + 20, '激光雷达', {s: 11});
    h += '</g>';
    const gx = 370, gw = 180, gy = 40, gh = 180, mxS = Math.max(...scores);
    h += '<rect x="' + gx + '" y="' + gy + '" width="' + gw + '" height="' + gh + '" fill="var(--card)" stroke="var(--rule)"/>';
    h += '<polyline points="' + scores.map((s, i) => (gx + i / 89 * gw).toFixed(1) + ',' + (gy + gh - s / mxS * (gh - 10)).toFixed(1)).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="1.6"/>';
    const bi = Math.round(deg(b.th));
    h += '<line x1="' + (gx + bi / 89 * gw) + '" x2="' + (gx + bi / 89 * gw) + '" y1="' + gy + '" y2="' + (gy + gh) + '" stroke="var(--ter)" stroke-dasharray="3 3"/>';
    h += txt(gx + gw / 2, gy - 8, '贴合度随候选朝向的变化', {s: 11}) + txt(gx, gy + gh + 16, '0°', {s: 10.5, a: 'start', c: 'var(--ink-3)'}) + txt(gx + gw, gy + gh + 16, '90°', {s: 10.5, a: 'end', c: 'var(--ink-3)'});
    svg.innerHTML = h;
    $('.say', fig).textContent = '看见 ' + P.length + ' 个点。拟合出的框 ' + l.toFixed(1) + ' × ' + w.toFixed(1) + ' 米，和真车（蓝色虚线）的交并比 ' + io.toFixed(2) + '。' + (!thin ? '两个面都看得清，拟合得很好。' : prior ? '尺寸先验把框往看不见的那一边撑开了。' : '只看见一个面（或一个面看得很斜），框比真车小，中心偏向激光雷达这边。');
  }
  slider('lsA', v => v + '°', v => { view = v; draw(); });
});

dev('#iouFig', fig => {
  const svg = $('svg', fig), m = mapper({x0: -6, y0: -4, x1: 8, y1: 3, W: 560, H: 280});
  const gt = {x: 0, y: 0, yaw: 0, l: 4.5, w: 1.9}, dt = {x: .5, y: 0, yaw: 0, l: 4.5, w: 1.9};
  let drag = null;
  btnRow($('.btns', fig), ['错开 0.5 米', '错开 1 米', '转 10°', '转 30°', '宽了 0.4 米'], -1, i => {
    Object.assign(dt, {x: 0, y: 0, yaw: 0, l: 4.5, w: 1.9});
    if (i === 0) dt.x = .5; else if (i === 1) dt.x = 1; else if (i === 2) dt.yaw = rad(10); else if (i === 3) dt.yaw = rad(30); else dt.w = 2.3;
    draw();
  });
  function draw(){
    const {iou, inter} = iouBox(dt, gt);
    let h = '<polygon points="' + polyStr(m, corners(gt)) + '" fill="var(--ter)" fill-opacity=".15" stroke="var(--ter)" stroke-width="2"/>';
    h += '<polygon points="' + polyStr(m, corners(dt)) + '" fill="var(--main)" fill-opacity=".12" stroke="var(--main)" stroke-width="2"/>';
    if (inter.length > 2) h += '<polygon points="' + polyStr(m, inter) + '" fill="var(--ink)" fill-opacity=".28"/>';
    const hx = dt.x + Math.cos(dt.yaw) * 3.1, hy = dt.y + Math.sin(dt.yaw) * 3.1;
    h += '<circle cx="' + m.X(hx) + '" cy="' + m.Y(hy) + '" r="7" fill="var(--paper)" stroke="var(--main)" stroke-width="2"/>';
    svg.innerHTML = h;
    const sh = Math.hypot(dt.x - gt.x, dt.y - gt.y), an = Math.abs(deg(wrapA(dt.yaw - gt.yaw)));
    $('.say', fig).innerHTML = '交并比 <b>' + iou.toFixed(2) + '</b>　（中心错开 ' + sh.toFixed(2) + ' 米，朝向差 ' + an.toFixed(0) + '°）　' + (iou >= .7 ? '按 KITTI 车的标准（≥ 0.7）算找对了。' : iou >= .5 ? '只有在阈值 0.5 下才算找对。' : '在常用的阈值下都算错。');
  }
  onDrag(svg, p => {
    const w = m.inv(p[0], p[1]), hx = dt.x + Math.cos(dt.yaw) * 3.1, hy = dt.y + Math.sin(dt.yaw) * 3.1;
    if (Math.hypot(w[0] - hx, w[1] - hy) < .7) drag = 'r'; else if (Math.hypot(w[0] - dt.x, w[1] - dt.y) < 2.4) drag = {ox: w[0] - dt.x, oy: w[1] - dt.y}; else return false;
  }, p => {
    const w = m.inv(p[0], p[1]);
    if (drag === 'r') dt.yaw = Math.atan2(w[1] - dt.y, w[0] - dt.x); else { dt.x = w[0] - drag.ox; dt.y = w[1] - drag.oy; }
    draw();
  }, () => { drag = null; });
  draw();
});

/* 主线同款的 AP：削平以后求台阶面积 */
function apOf(sc, tp, ng){
  const o = sc.map((s, i) => i).sort((a, b) => sc[b] - sc[a]);
  let T = 0, Fp = 0; const R = [], Pp = [];
  o.forEach(i => { if (tp[i]) T++; else Fp++; R.push(T / ng); Pp.push(T / (T + Fp)); });
  for (let i = Pp.length - 2; i >= 0; i--) Pp[i] = Math.max(Pp[i], Pp[i + 1]);
  let ap = 0, pr = 0; R.forEach((r, i) => { ap += (r - pr) * Pp[i]; pr = r; });
  return {ap, R, P: Pp};
}
dev('#apFig', fig => {
  const svg = $('svg', fig);
  const D = [[.97, .86], [.95, .78], [.93, .62], [.91, .81], [.88, .12], [.86, .73], [.82, .55], [.80, .91], [.77, .48], [.74, .0], [.70, .66], [.66, .58], [.61, .31], [.57, .70], [.52, .0], [.46, .52], [.40, .08], [.33, .44], [.25, .0], [.18, .61]];
  const NG = 12;
  let thr = .5, iouT = .5;
  btnRow($('.btns', fig), ['IoU ≥ 0.3', 'IoU ≥ 0.5', 'IoU ≥ 0.7'], 1, i => { iouT = [.3, .5, .7][i]; draw(); });
  function draw(){
    const tp = D.map(d => d[1] >= iouT);
    // 每个真值只能被认领一次：这里假定每个结果对应不同的真值（数据是这样造的），但最多 NG 个
    let cnt = 0; tp.forEach((t, i) => { if (t) { cnt++; if (cnt > NG) tp[i] = false; } });
    const {ap, R, P: Pr} = apOf(D.map(d => d[0]), tp, NG);
    const kept = D.map((d, i) => [d, tp[i]]).filter(x => x[0][0] >= thr);
    const T = kept.filter(x => x[1]).length, Fp = kept.length - T;
    $('.apList', fig).innerHTML = D.map((d, i) => '<div style="' + (d[0] < thr ? 'opacity:.4;' : '') + 'color:' + (tp[i] ? 'var(--ter)' : 'var(--red)') + '">' + (i + 1 + '').padStart(2, ' ') + '. 分数 ' + d[0].toFixed(2) + '  IoU ' + d[1].toFixed(2) + '  ' + (tp[i] ? '对' : '错') + '</div>').join('');
    const X = r => 34 + r * 250, Y = p => 230 - p * 210;
    let h = '<rect x="34" y="20" width="250" height="210" fill="none" stroke="var(--rule)"/>';
    let path = 'M' + X(0) + ',' + Y(Pr[0]);
    R.forEach((r, i) => { path += ' L' + X(r).toFixed(1) + ',' + Y(Pr[i]).toFixed(1); if (i < R.length - 1) path += ' L' + X(r).toFixed(1) + ',' + Y(Pr[i + 1]).toFixed(1); });
    h += '<path d="' + path + ' L' + X(R[R.length - 1]).toFixed(1) + ',' + Y(0) + ' L' + X(0) + ',' + Y(0) + 'Z" fill="var(--ter)" opacity=".18"/>';
    h += '<path d="' + path + '" fill="none" stroke="var(--ter)" stroke-width="2"/>';
    const rc = T / NG, pc = kept.length ? T / kept.length : 1;
    h += '<circle cx="' + X(rc) + '" cy="' + Y(pc) + '" r="5" fill="var(--main)"/>';
    h += txt(159, 252, '召回率', {s: 11, c: 'var(--ink-3)'}) + txt(14, 125, '精确率', {s: 11, c: 'var(--ink-3)'}).replace('<text', '<text transform="rotate(-90 14 125)"');
    h += txt(40, 36, 'AP = ' + ap.toFixed(3), {s: 13, a: 'start', w: 1, c: 'var(--ter)'});
    svg.innerHTML = h;
    $('.say', fig).textContent = '门槛 ' + thr.toFixed(2) + '：报出 ' + kept.length + ' 个，对 ' + T + ' 个、错 ' + Fp + ' 个，漏掉 ' + (NG - T) + ' 个真值。精确率 ' + pc.toFixed(2) + '，召回率 ' + rc.toFixed(2) + '（橙点）。AP 和门槛无关：它把所有门槛都考虑进去了。';
  }
  slider('apT', v => v.toFixed(2), v => { thr = v; draw(); });
});
