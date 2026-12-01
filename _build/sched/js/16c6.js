/* ---------- 第六章：调度算法 ---------- */
/* 通用调度器（整数时间）。jobs = [{n, a 到达, b 运行, p 优先级（小的优先）}]
   alg：FCFS SJF SRTN HRRN PRIO（非抢占优先级） PPRIO（抢占优先级） RR MLFQ（三级，片 q、2q、4q）
   约定：同一时刻新到达的，排在刚用完时间片（或被抢占）的前面。 */
function sch(jobs, alg, q){
  const n = jobs.length, left = jobs.map(j => j.b), done = Array(n).fill(null), first = Array(n).fill(null), lv = Array(n).fill(0);
  const seen = new Set(), ready = [], segs = [];
  let t = 0, cur = -1, sl = 0, guard = 0;
  const arrive = () => jobs.map((j, i) => [j.a, i]).sort((x, y) => x[0] - y[0] || x[1] - y[1]).forEach(([a, i]) => { if (!seen.has(i) && a <= t) { seen.add(i); ready.push(i); } });
  const quant = i => alg === 'MLFQ' ? q * (1 << lv[i]) : q;
  const by = f => { let best = -1; ready.forEach(i => { if (best < 0 || f(i) < f(best)) best = i; }); return best; };
  while (done.includes(null) && guard++ < 5000) {
    arrive();
    if (cur >= 0) {
      let pre = false;
      if (alg === 'SRTN') pre = ready.some(i => left[i] < left[cur]);
      if (alg === 'PPRIO') pre = ready.some(i => jobs[i].p < jobs[cur].p);
      if (alg === 'MLFQ') pre = ready.some(i => lv[i] < lv[cur]);
      if (pre) { ready.push(cur); cur = -1; }
    }
    if (cur < 0) {
      if (!ready.length) { const g = segs[segs.length - 1]; if (g && g.j < 0 && g.b === t) g.b++; else segs.push({a: t, b: t + 1, j: -1}); t++; continue; }
      let k;
      if (alg === 'FCFS' || alg === 'RR') k = ready[0];
      else if (alg === 'SJF' || alg === 'SRTN') k = by(i => left[i] * 1e4 + jobs[i].a * 10 + i / 100);
      else if (alg === 'HRRN') k = by(i => -((t - jobs[i].a + jobs[i].b) / jobs[i].b) + i * 1e-6);
      else if (alg === 'PRIO' || alg === 'PPRIO') k = by(i => jobs[i].p * 1e4 + ready.indexOf(i));
      else k = by(i => lv[i] * 1e4 + ready.indexOf(i));
      ready.splice(ready.indexOf(k), 1); cur = k; sl = 0;
      if (first[k] === null) first[k] = t;
    }
    const g = segs[segs.length - 1];
    if (g && g.j === cur && g.b === t) g.b++; else segs.push({a: t, b: t + 1, j: cur});
    left[cur]--; sl++; t++;
    arrive();
    if (left[cur] === 0) { done[cur] = t; cur = -1; continue; }
    if ((alg === 'RR' || alg === 'MLFQ') && sl >= quant(cur)) { if (alg === 'MLFQ') lv[cur] = Math.min(2, lv[cur] + 1); ready.push(cur); cur = -1; }
  }
  return {segs, done, first, end: t};
}
const ALGS = [['FCFS', '先来先服务'], ['SJF', '短作业优先'], ['SRTN', '最短剩余时间'], ['HRRN', '高响应比'], ['PRIO', '优先级'], ['PPRIO', '抢占优先级'], ['RR', '时间片轮转'], ['MLFQ', '多级反馈队列']];
dev('#canteenFig', fig => {
  const tb = $('#ctT'), row = $('.row', fig), svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const kids = [{n: '小明', a: 0, b: 5, p: 1}, {n: '小红', a: 1, b: 1, p: 1}, {n: '小刚', a: 2, b: 3, p: 0}, {n: '小美', a: 3, b: 1, p: 1}, {n: '小亮', a: 4, b: 2, p: 1}];
  const RULES = [['FCFS', '先来先服务'], ['SJF', '短的先'], ['RR', '轮流（每次 1 分钟）'], ['PRIO', '比赛的先']];
  let r = 0;
  tb.innerHTML = '<tr><th>谁</th><th>第几分钟到</th><th>要几分钟</th><th>比赛</th></tr>' + kids.map((k, i) => '<tr><td><b style="color:' + JOBC[i] + '">' + k.n + '</b></td><td><input type="number" min="0" max="20" value="' + k.a + '" data-i="' + i + '" data-f="a" style="width:4em"></td><td><input type="number" min="1" max="10" value="' + k.b + '" data-i="' + i + '" data-f="b" style="width:4em"></td><td><input type="checkbox" data-i="' + i + '" data-f="p"' + (k.p ? '' : ' checked') + '></td></tr>').join('');
  btnRow(row, RULES.map(x => x[1]), 0, i => { r = i; draw(); });
  tb.addEventListener('input', e => { const x = e.target, i = +x.dataset.i, f = x.dataset.f; if (!f) return; if (f === 'p') kids[i].p = x.checked ? 0 : 1; else kids[i][f] = Math.max(f === 'b' ? 1 : 0, Math.min(f === 'b' ? 10 : 20, Math.round(+x.value) || 0)); draw(); });
  function draw(){
    const R = sch(kids, RULES[r][0], 1), X0 = 10, W = 620, sx = x => X0 + x / Math.max(R.end, 1) * W;
    let h = barRow(R.segs.map(g => ({a: g.a, b: g.b, j: g.j, t: g.j >= 0 ? kids[g.j].n.slice(1) : ''})), 14, 34, sx);
    for (let x = 0; x <= R.end; x++) h += txt(sx(x), 66, x, {s: 10.5, c: 'var(--ink-3)'});
    svg.innerHTML = h + txt(X0 + W, 84, '分钟', {a: 'end', s: 10.5, c: 'var(--ink-3)'});
    const waits = kids.map((k, i) => R.done[i] - k.a - k.b), resp = kids.map((k, i) => R.first[i] - k.a);
    kv(kvb, [['平均等了', (waits.reduce((a, b) => a + b, 0) / 5).toFixed(1) + ' 分钟'], ['等得最久', Math.max(...waits) + ' 分钟'], ['平均多久第一次轮到', (resp.reduce((a, b) => a + b, 0) / 5).toFixed(1) + ' 分钟']]);
    say.innerHTML = kids.map((k, i) => k.n + '等了 ' + waits[i]).join('，') + '（分钟）。';
  }
  draw();
});
dev('#algFig', fig => {
  const tb = $('#alT'), res = $('#alR'), row = $('.row', fig), svg = $('svg', fig), kvb = $('.kv', fig);
  const P = [{n: 'P1', a: 0, b: 4, p: 3}, {n: 'P2', a: 1, b: 3, p: 1}, {n: 'P3', a: 2, b: 1, p: 4}, {n: 'P4', a: 3, b: 5, p: 2}, {n: 'P5', a: 4, b: 2, p: 0}];
  let alg = 0, q = 2;
  tb.innerHTML = '<tr><th>进程</th><th>到达</th><th>运行</th><th>优先级</th></tr>' + P.map((p, i) => '<tr><td><b style="color:' + JOBC[i] + '">' + p.n + '</b></td>' + ['a', 'b', 'p'].map(f => '<td><input type="number" min="' + (f === 'b' ? 1 : 0) + '" max="30" value="' + p[f] + '" data-i="' + i + '" data-f="' + f + '" style="width:4em"></td>').join('') + '</tr>').join('');
  btnRow(row, ALGS.map(a => a[1]), 0, i => { alg = i; draw(); });
  tb.addEventListener('input', e => { const x = e.target; if (!x.dataset.f) return; P[+x.dataset.i][x.dataset.f] = Math.max(x.dataset.f === 'b' ? 1 : 0, Math.min(30, Math.round(+x.value) || 0)); draw(); });
  function draw(){
    const R = sch(P, ALGS[alg][0], q), X0 = 10, W = 620, sx = x => X0 + x / R.end * W;
    let h = barRow(R.segs.map(g => ({a: g.a, b: g.b, j: g.j, t: g.j >= 0 ? P[g.j].n : ''})), 10, 34, sx);
    const st = R.end > 40 ? 5 : R.end > 20 ? 2 : 1;
    for (let x = 0; x <= R.end; x += st) h += txt(sx(x), 62, x, {s: 10.5, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    let T = 0, Wt = 0, Wa = 0;
    res.innerHTML = '<tr><th>进程</th><th>完成</th><th>周转</th><th>带权周转</th><th>等待</th><th>第一次上 CPU</th></tr>' + P.map((p, i) => { const tt = R.done[i] - p.a, w = tt / p.b; T += tt; Wt += w; Wa += tt - p.b; return '<tr><td>' + p.n + '</td><td>' + R.done[i] + '</td><td>' + tt + '</td><td>' + (+w.toFixed(2)) + '</td><td>' + (tt - p.b) + '</td><td>' + R.first[i] + '</td></tr>'; }).join('');
    kv(kvb, [['平均周转', (+(T / P.length).toFixed(2)) + ''], ['平均带权周转', (+(Wt / P.length).toFixed(2)) + ''], ['平均等待', (+(Wa / P.length).toFixed(2)) + '']]);
  }
  slider('alQ', v => v, v => { q = v; draw(); });
});
dev('#mlfqFig', fig => {
  const view = $('.mlfqv', fig), svg = $('svg', fig), say = $('.say', fig);
  const Q = [1, 2, 4], NAMES = ['A', 'B', 'C'];
  const JOBS = [{a: 0, ph: [8]}, {a: 1, ph: [6]}, {a: 0, ph: [1, 3, 1, 3, 1, 3, 1, 3, 1]}];
  let S, boost = false;
  function init(){ S = {t: 0, q: [[], [], []], lv: [0, 0, 0], k: [0, 0, 0], left: JOBS.map(j => j.ph[0]), io: [], cur: -1, sl: 0, segs: [], done: [null, null, null], seen: new Set(), msg: '还没开始。'}; }
  function step(){
    if (!S.done.includes(null)) return false;
    const t = S.t, m = [];
    S.io = S.io.filter(x => { if (x.u <= t) { S.q[S.lv[x.j]].push(x.j); m.push(NAMES[x.j] + ' 等完 I/O，回到第 ' + (S.lv[x.j] + 1) + ' 级'); return false; } return true; });
    JOBS.forEach((j, i) => { if (!S.seen.has(i) && j.a <= t) { S.seen.add(i); S.q[0].push(i); m.push(NAMES[i] + ' 到达，进第 1 级'); } });
    if (boost && t > 0 && t % 10 === 0) { const all = S.q[1].concat(S.q[2]); S.q[1] = []; S.q[2] = []; S.q[0] = S.q[0].concat(all); S.lv = S.lv.map(() => 0); m.push('到第 ' + t + ' 个单位：全体提升到第 1 级'); }
    if (S.cur >= 0 && S.q.slice(0, S.lv[S.cur]).some(x => x.length)) { m.push(NAMES[S.cur] + ' 被更高一级的抢占，回第 ' + (S.lv[S.cur] + 1) + ' 级队尾'); S.q[S.lv[S.cur]].push(S.cur); S.cur = -1; }
    if (S.cur < 0) { const L = S.q.findIndex(x => x.length); if (L >= 0) { S.cur = S.q[L].shift(); S.sl = 0; } }
    const c = S.cur;
    if (c >= 0) {
      const g = S.segs[S.segs.length - 1]; if (g && g.j === c && g.b === t) g.b++; else S.segs.push({a: t, b: t + 1, j: c, t: NAMES[c]});
      S.left[c]--; S.sl++;
      if (S.left[c] === 0) {
        S.k[c]++;
        if (S.k[c] >= JOBS[c].ph.length) { S.done[c] = t + 1; m.push(NAMES[c] + ' 做完了'); }
        else { S.io.push({j: c, u: t + 1 + JOBS[c].ph[S.k[c]]}); S.k[c]++; S.left[c] = JOBS[c].ph[S.k[c]]; m.push(NAMES[c] + ' 没用满时间片就去等 I/O，留在第 ' + (S.lv[c] + 1) + ' 级'); }
        S.cur = -1;
      } else if (S.sl >= Q[S.lv[c]]) { S.lv[c] = Math.min(2, S.lv[c] + 1); S.q[S.lv[c]].push(c); m.push(NAMES[c] + ' 用满了时间片，降到第 ' + (S.lv[c] + 1) + ' 级'); S.cur = -1; }
    } else { const g = S.segs[S.segs.length - 1]; if (g && g.j < 0 && g.b === t) g.b++; else S.segs.push({a: t, b: t + 1, j: -1}); }
    S.t++;
    S.msg = '第 ' + t + '—' + (t + 1) + ' 单位：' + (c >= 0 ? NAMES[c] + ' 在跑。' : 'CPU 闲着。') + (m.length ? m.join('；') + '。' : '');
    return true;
  }
  function draw(){
    view.innerHTML = S.q.map((x, L) => '<div class="qline"><span class="k">第 ' + (L + 1) + ' 级（片 ' + Q[L] + '）</span>' + (x.map(j => '<span class="t" style="border-color:' + JOBC[j] + '">' + NAMES[j] + '</span>').join('') || '<span class="dim">空</span>') + '</div>').join('') +
      '<div class="qline"><span class="k">在跑</span>' + (S.cur >= 0 ? '<span class="t" style="border-color:' + JOBC[S.cur] + '">' + NAMES[S.cur] + '（第 ' + (S.lv[S.cur] + 1) + ' 级）</span>' : '—') + '<span class="k" style="margin-left:1em">等 I/O</span>' + (S.io.map(x => '<span class="t">' + NAMES[x.j] + '</span>').join('') || '—') + '</div>';
    const X0 = 10, W = 620, sx = x => X0 + x / 30 * W;
    let h = barRow(S.segs, 10, 30, sx);
    for (let x = 0; x <= 30; x += 5) h += txt(sx(x), 58, x, {s: 10.5, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    say.innerHTML = S.msg + (S.done.includes(null) ? '' : ' 全部做完：A 在 ' + S.done[0] + '、B 在 ' + S.done[1] + '、C 在 ' + S.done[2] + '。C 一直待在第 1 级，每次一醒来就能马上跑。');
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x;
    if (x === 'step') step(); if (x === 'run') { while (step()); } if (x === 'reset') init();
    if (x === 'boost') { boost = !boost; b.textContent = '每 10 单位全体提升：' + (boost ? '开' : '关'); b.classList.toggle('on', boost); init(); }
    draw(); });
  init(); draw();
});
dev('#tauFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig);
  let a = .5, t0 = 10;
  const go = () => {
    const xs = ($('#taS').value.match(/\d+(\.\d+)?/g) || []).map(Number).filter(x => x > 0).slice(0, 20);
    if (!xs.length) return;
    const tau = [t0]; xs.forEach((x, i) => tau.push(a * x + (1 - a) * tau[i]));
    const mx = Math.max(...xs, ...tau) * 1.15, X0 = 34, W = 590, n = xs.length, dx = W / (n + 1), sy = v => 150 - v / mx * 130;
    let h = '';
    xs.forEach((x, i) => { h += '<rect x="' + (X0 + (i + .7) * dx) + '" y="' + sy(x) + '" width="' + dx * .6 + '" height="' + (150 - sy(x)) + '" fill="var(--l2)" opacity=".55"/>' + txt(X0 + (i + 1) * dx, sy(x) - 4, x, {s: 10.5}); });
    h += '<polyline fill="none" stroke="var(--red)" stroke-width="2" points="' + tau.map((v, i) => (X0 + (i + 1) * dx - dx * 0) + ',' + sy(v)).join(' ') + '"/>';
    tau.forEach((v, i) => { h += '<circle cx="' + (X0 + (i + 1) * dx) + '" cy="' + sy(v) + '" r="3" fill="var(--red)"/>'; if (i <= n) h += txt(X0 + (i + 1) * dx, 164, i ? '第' + i + '段后' : 'τ₀', {s: 9.5, c: 'var(--ink-3)'}); });
    h += txt(X0, 14, '蓝：实际　红：猜的（每一段开始前的预测）', {a: 'start', s: 11, c: 'var(--ink-2)'});
    svg.innerHTML = h;
    const err = xs.reduce((s, x, i) => s + Math.abs(x - tau[i]), 0) / n;
    kv(kvb, [['平均猜错', err.toFixed(2)], ['下一段的预测', tau[n].toFixed(2)]]);
  };
  slider('taA', v => v, v => { a = v; go(); });
  slider('taT', v => v, v => { t0 = v; go(); });
  $('#taS').addEventListener('input', go);
});
