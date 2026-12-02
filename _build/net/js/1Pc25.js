/* ---------- 第二十五章 ---------- */
dev('#swarmFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig), lb = $('[data-x="leave"]', fig), runb = $('[data-x="run"]', fig);
  const NP = 6, K = 16, NAMES = ['小格', '豆子', '阿浪', '小满', '大程', '果果'];
  let mode = 'rare', leave = false, have, fresh, round, stuck, timer = null, R = rng(25);
  function reset(){ have = Array.from({length: NP}, () => new Set()); fresh = []; round = 0; stuck = false; R = rng(25); }
  const cnt = p => have.filter(h => h.has(p)).length;
  function step(){
    if (stuck || have.every(h => h.size === K)) return;
    round++;
    const got = Array(NP).fill(0), add = Array.from({length: NP}, () => new Set());
    const ups = [];
    if (!(leave && round > 4)) ups.push('S', 'S', 'S', 'S');
    for (let i = 0; i < NP; i++) ups.push(i);
    ups.sort(() => R() - 0.5);
    fresh = [];
    ups.forEach(u => {
      const src = u === 'S' ? [...Array(K).keys()] : [...have[u]];
      const cand = [...Array(NP).keys()].filter(j => j !== u && got[j] < 2 && src.some(p => !have[j].has(p) && !add[j].has(p)));
      if (!cand.length) return;
      const j = cand[Math.floor(R() * cand.length)];
      const need = src.filter(p => !have[j].has(p) && !add[j].has(p));
      const p = mode === 'rare' ? need.reduce((a, b) => (cnt(b) + [...add].filter(s => s.has(b)).length < cnt(a) + [...add].filter(s => s.has(a)).length ? b : a)) : need[Math.floor(R() * need.length)];
      add[j].add(p); got[j]++; fresh.push([j, p]);
    });
    add.forEach((s, j) => s.forEach(p => have[j].add(p)));
    if (!fresh.length) stuck = true;
  }
  function draw(){
    const X0 = 70, Y0 = 28, c = 30;
    let h = '';
    for (let p = 0; p < K; p++) h += txt(X0 + p * c + c / 2, 20, p + 1, {s: 10, c: 'var(--ink-3)'});
    for (let i = 0; i < NP; i++) {
      h += txt(X0 - 8, Y0 + i * 28 + 18, NAMES[i], {a: 'end', s: 11, w: true});
      for (let p = 0; p < K; p++) { const on = have[i].has(p), nw = fresh.some(f => f[0] === i && f[1] === p); h += '<rect x="' + (X0 + p * c + 2) + '" y="' + (Y0 + i * 28) + '" width="' + (c - 4) + '" height="24" rx="3" fill="' + (nw ? 'var(--gold)' : on ? 'var(--ter)' : 'var(--paper-2)') + '" stroke="var(--rule)"/>'; }
    }
    const y = Y0 + NP * 28 + 6;
    h += txt(X0 - 8, y + 14, '几人有', {a: 'end', s: 10, c: 'var(--ink-3)'});
    for (let p = 0; p < K; p++) { const n = cnt(p); h += txt(X0 + p * c + c / 2, y + 14, n, {s: 11, w: true, c: n ? 'var(--ink)' : 'var(--red)'}); }
    svg.innerHTML = h;
    const done = have.filter(x => x.size === K).length;
    say.innerHTML = '第 ' + round + ' 轮' + (leave && round > 4 ? '（服务器已下线）' : '') + '：' + done + ' 人收齐。黄色是这一轮刚收到的块。' + (stuck ? ' <b style="color:var(--red)">卡住了：' + [...Array(K).keys()].filter(p => !cnt(p)).length + ' 块谁手里都没有，服务器又走了，永远凑不齐。</b>' : done === NP ? ' 全部收齐！' : '');
    lb.classList.toggle('on', leave);
  }
  function stop(){ if (timer) { clearInterval(timer); timer = null; runb.textContent = '一直走'; } }
  $$('[data-m]', fig).forEach(b => b.addEventListener('click', () => { mode = b.dataset.m; $$('[data-m]', fig).forEach(x => x.classList.toggle('on', x === b)); stop(); reset(); draw(); }));
  lb.addEventListener('click', () => { leave = !leave; stop(); reset(); draw(); });
  $('[data-x="step"]', fig).addEventListener('click', () => { step(); draw(); });
  runb.addEventListener('click', () => { if (timer) return stop(); runb.textContent = '停'; timer = setInterval(() => { step(); draw(); if (stuck || have.every(x => x.size === K)) stop(); }, 450); });
  $('[data-x="reset"]', fig).addEventListener('click', () => { stop(); reset(); draw(); });
  reset(); draw();
});
dev('#p2pFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  let us = 30, u = 2, d = 20, N = 30;
  const F = 1000;   // Mb
  const cs = n => Math.max(n * F / us, F / d), pp = n => Math.max(F / us, F / d, n * F / (us + n * u));
  function draw(){
    const xs = Array.from({length: 101}, (_, i) => i), ymax = Math.max(cs(100), 100) * 1.08;
    plotLines(svg, {n: 101, ymax, xl: '人数 N（0—100）', yl: '秒', series: [{v: xs.map(n => n ? cs(n) : null), c: 'var(--main)', w: 2.6}, {v: xs.map(n => n ? pp(n) : null), c: 'var(--ter)', w: 2.6}], marks: [{x: N, t: 'N = ' + N, c: 'var(--ink-3)'}]});
    kv(kvb, [['都找服务器要', cs(N).toFixed(0) + ' 秒'], ['大家互相传（下界）', pp(N).toFixed(0) + ' 秒'], ['P2P 的上限 F/u', u ? (F / u).toFixed(0) + ' 秒' : '没有（大家都不上传）']]);
    say.innerHTML = '紫红线是客户—服务器，一直斜着往上；青色线是 P2P，人一多就趴平了。' + (u === 0 ? ' 现在每个对等方都不上传：P2P 就退化成了客户—服务器。' : '');
  }
  slider('ppS', v => v + ' Mbps', v => { us = v; draw(); });
  slider('ppU', v => v + ' Mbps', v => { u = v; draw(); });
  slider('ppD', v => v + ' Mbps', v => { d = v; draw(); });
  slider('ppN', v => v, v => { N = v; draw(); });
});
