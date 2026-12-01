/* ---------- 第六章 ---------- */
/* 一根大家共用的线：和主线第 6 步同一套规矩。返回送成功的帧占的时间比例 */
function simBus(kind, n, load, seed, until){
  const SL = 51.2, TAU = SL / 2, F = 10 * SL, gap = n * F / load, r = rng(seed);
  const exp = m => -Math.log(1 - r()) * m;
  const q = [], on = []; let k = 0, now = 0, ok = 0;
  const tries = Array(n).fill(0);
  const at = (t, f) => { q.push([t, k++, f]); };
  const want = i => {
    if (now > until) return;
    if (kind !== 'aloha') { const heard = on.filter(t => t[1] + TAU <= now && now < t[2]); if (heard.length) { at(Math.max(...heard.map(t => t[2])), () => want(i)); return; } }
    const me = [i, now, now + F, false];
    on.forEach(t => { if (t[2] > now) t[3] = me[3] = true; });
    if (me[3] && kind === 'cd') { const stop = now + TAU; on.forEach(t => { if (t[3] && t[2] > stop) t[2] = stop; }); me[2] = stop; }
    on.push(me); at(me[2], () => done(me));
  };
  const done = t => {
    const j = on.indexOf(t); if (j >= 0) on.splice(j, 1);
    const i = t[0];
    if (t[3]) { tries[i] = Math.min(tries[i] + 1, 10); at(now + Math.floor(r() * 2 ** tries[i]) * SL, () => want(i)); }
    else { ok++; tries[i] = 0; at(now + exp(gap), () => want(i)); }
  };
  for (let i = 0; i < n; i++) at(exp(gap), () => want(i));
  let guard = 0;
  while (q.length && guard++ < 200000) { let m = 0; for (let x = 1; x < q.length; x++) if (q[x][0] < q[m][0] || (q[x][0] === q[m][0] && q[x][1] < q[m][1])) m = x; const e = q.splice(m, 1)[0]; if (e[0] > until) break; now = e[0]; e[2](); }
  return ok * F / until;
}
dev('#macFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const X0 = 50, W = 560, Y0 = 220, Hh = 190, GM = 4;
  const sx = g => X0 + g / GM * W, sy = s => Y0 - s * Hh;
  const GS = [0.25, 0.5, 1, 1.5, 2, 3, 4];
  const pts = {csma: GS.map(g => [g, simBus('csma', 5, g, 3, 120000)]), cd: GS.map(g => [g, simBus('cd', 5, g, 3, 120000)])};
  let G = 1;
  function draw(){
    let h = '<path d="M' + X0 + ' ' + (Y0 - Hh) + 'V' + Y0 + 'H' + (X0 + W) + '" stroke="var(--ink-3)" fill="none"/>';
    [0, 1, 2, 3, 4].forEach(g => { h += txt(sx(g), Y0 + 16, g, {s: 11, c: 'var(--ink-3)'}); });
    [0, .25, .5, .75, 1].forEach(s => { h += txt(X0 - 6, sy(s) + 4, Math.round(s * 100) + '%', {a: 'end', s: 10, c: 'var(--ink-3)'}); });
    const curve = f => { let p = ''; for (let i = 0; i <= 80; i++) { const g = i / 80 * GM; p += (i ? 'L' : 'M') + sx(g).toFixed(1) + ' ' + sy(f(g)).toFixed(1); } return p; };
    h += '<path d="' + curve(g => g * Math.exp(-2 * g)) + '" stroke="var(--l2)" fill="none" stroke-width="1.6"/>' + txt(sx(0.5), sy(.184) - 8, '纯 ALOHA', {s: 11, c: 'var(--l2)'});
    h += '<path d="' + curve(g => g * Math.exp(-g)) + '" stroke="var(--l1)" fill="none" stroke-width="1.6"/>' + txt(sx(1), sy(.368) - 8, '时隙 ALOHA', {s: 11, c: 'var(--l1)'});
    [['csma', 'var(--ter)', '先听后说'], ['cd', 'var(--main)', '边说边听']].forEach(([k, c, n]) => { let p = ''; pts[k].forEach((q, i) => { p += (i ? 'L' : 'M') + sx(q[0]).toFixed(1) + ' ' + sy(q[1]).toFixed(1); h += '<circle cx="' + sx(q[0]).toFixed(1) + '" cy="' + sy(q[1]).toFixed(1) + '" r="3.5" fill="' + c + '"/>'; }); h += '<path d="' + p + '" stroke="' + c + '" fill="none" stroke-dasharray="3 3"/>' + txt(sx(4) - 4, sy(pts[k][6][1]) - 8, n, {a: 'end', s: 11, c: c, w: true}); });
    h += '<path d="M' + sx(G).toFixed(1) + ' ' + (Y0 - Hh) + 'V' + Y0 + '" stroke="var(--red)" stroke-dasharray="4 3"/>';
    svg.innerHTML = h + txt(X0 + W, Y0 + 32, '大家想说的 ÷ 线能送的', {a: 'end', s: 11, c: 'var(--ink-3)'});
    const near = arr => arr.reduce((a, b) => Math.abs(b[0] - G) < Math.abs(a[0] - G) ? b : a)[1];
    kv(kvb, [['纯 ALOHA', Math.round(G * Math.exp(-2 * G) * 100) + '%'], ['时隙 ALOHA', Math.round(G * Math.exp(-G) * 100) + '%'], ['先听后说（模拟）', Math.round(near(pts.csma) * 100) + '%'], ['边说边听（模拟）', Math.round(near(pts.cd) * 100) + '%']]);
    say.innerHTML = G < 0.6 ? '不挤的时候，大家想说的都能说出去，四种差不多。' : 'ALOHA 越挤越糟：撞得太多，最后几乎什么都送不成。会听的两种挤了也不怕，边说边听的撞了马上停，浪费最少。';
  }
  slider('mcG', v => (v / 10).toFixed(1) + ' 倍', v => { G = v / 10; draw(); });
});
dev('#boFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let rounds = [];
  function draw(){
    let h = txt(60, 20, '第几次撞', {a: 'start', s: 11, c: 'var(--ink-3)'});
    rounds.forEach((r, i) => {
      const y = 36 + i * 26, R = 2 ** r.k, sc = Math.min(30, 480 / R);
      h += txt(54, y + 12, r.k, {a: 'end', s: 12, w: true});
      for (let j = 0; j < R && j < 64; j++) h += '<rect x="' + (64 + j * sc).toFixed(1) + '" y="' + y + '" width="' + (sc - 1).toFixed(1) + '" height="18" fill="var(--paper-2)" stroke="var(--rule)" stroke-width=".5"/>';
      [[r.a, 'var(--l2)', '甲'], [r.b, 'var(--l3)', '乙']].forEach(([v, c, n], z) => { h += '<rect x="' + (64 + v * sc).toFixed(1) + '" y="' + (y + z * 9) + '" width="' + (sc - 1).toFixed(1) + '" height="9" fill="' + c + '"/>'; });
      h += txt(64 + Math.min(R, 64) * sc + 8, y + 13, '甲等 ' + r.a + '，乙等 ' + r.b + (r.a === r.b ? '：又撞了' : '：错开了'), {a: 'start', s: 11, c: r.a === r.b ? 'var(--red)' : 'var(--ink)'});
    });
    svg.setAttribute('viewBox', '0 0 640 ' + Math.max(80, 50 + rounds.length * 26));
    svg.innerHTML = h;
  }
  $('[data-x="pick"]', fig).addEventListener('click', () => {
    const last = rounds[rounds.length - 1];
    if (last && last.a !== last.b) { say.innerHTML = '已经错开了，等得少的先说。点“重来”再试一回。'; return; }
    const k = Math.min(rounds.length + 1, 10), R = 2 ** k;
    rounds.push({k, a: Math.floor(Math.random() * R), b: Math.floor(Math.random() * R)});
    const r = rounds[rounds.length - 1];
    say.innerHTML = '第 ' + k + ' 次撞以后，从 0～' + (R - 1) + ' 里挑（一共 ' + R + ' 个数），挑到一样的可能是 1/' + R + '。' + (r.a === r.b ? ' 真不巧，又一样。再点一次。' : ' 错开了！');
    draw();
  });
  $('[data-x="reset"]', fig).addEventListener('click', () => { rounds = []; draw(); say.textContent = '两台机器刚撞了一次。点“各自挑一个数”。'; });
  $('[data-x="many"]', fig).addEventListener('click', () => {
    let tot = 0;
    for (let t = 0; t < 1000; t++) { let k = 1; for (;;) { const R = 2 ** Math.min(k, 10); if (Math.floor(Math.random() * R) !== Math.floor(Math.random() * R)) break; k++; } tot += k; }
    say.innerHTML = '试了一千回，平均要挑 <b>' + (tot / 1000).toFixed(2) + '</b> 次就能错开（算出来是 1 + 1/2 + 1/2·1/4 + … ≈ 1.63）。要是范围不翻倍，一直在 0、1 里挑，平均要 2 次；机器一多，就更难错开了。';
  });
  draw(); say.textContent = '两台机器刚撞了一次。点“各自挑一个数”。';
});
dev('#cdmaFig', fig => {
  const rows = $('.cdrows', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const C = [[1, 1, 1, 1], [1, -1, 1, -1], [1, 1, -1, -1], [1, -1, -1, 1]], NM = ['A', 'B', 'C', 'D'];
  const send = [1, 0, null, 1];
  const sgnTxt = v => v > 0 ? '+' + v : '' + v;
  function draw(){
    const sum = [0, 0, 0, 0];
    send.forEach((b, i) => { if (b === null) return; C[i].forEach((c, j) => sum[j] += b ? c : -c); });
    rows.innerHTML = C.map((c, i) => '<div class="row" style="align-items:center"><b style="min-width:2em">' + NM[i] + '</b><code style="min-width:9em">(' + c.map(sgnTxt).join(' ') + ')</code>' +
      ['发 1', '发 0', '不发'].map((t, k) => '<button class="btn' + ((k === 0 && send[i] === 1) || (k === 1 && send[i] === 0) || (k === 2 && send[i] === null) ? ' on' : '') + '" data-i="' + i + '" data-v="' + k + '">' + t + '</button>').join('') + '</div>').join('') +
      '<div class="row"><b style="min-width:2em">线上</b><code>(' + sum.map(sgnTxt).join(' ') + ')</code></div>';
    const dec = C.map(c => c.reduce((s, x, j) => s + x * sum[j], 0) / 4);
    kv(kvb, dec.map((d, i) => [NM[i] + ' 的内积', (d > 0 ? '+' : '') + d + (d === 1 ? '：发了 1' : d === -1 ? '：发了 0' : '：没发')]));
    say.innerHTML = '每个站的码片和别人的码片“正交”（对应相乘再加起来是 0），所以挑 A 的时候，B、C、D 的那份正好抵消，只剩 A 自己的。';
  }
  rows.addEventListener('click', e => { const b = e.target.closest('[data-i]'); if (!b) return; send[+b.dataset.i] = [1, 0, null][+b.dataset.v]; draw(); });
  draw();
});
