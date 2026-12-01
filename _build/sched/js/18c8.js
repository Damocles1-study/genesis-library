/* ---------- 第八章：真实的调度器 ---------- */
const nwt = n => Math.round(1024 / Math.pow(1.25, n));
dev('#vrFig', fig => {
  const ctl = $('.vrctl', fig), svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const NAMES = ['A', 'B', 'C', 'D（打字）'], NICES = [-5, 0, 3, 5, 10, 19];
  const nice = [0, 0, 5, 0];
  let S, timer = null;
  ctl.innerHTML = NAMES.map((n, i) => '<label class="lab" style="margin-right:12px">' + n + ' 的 nice <select data-i="' + i + '">' + NICES.map(v => '<option' + (v === nice[i] ? ' selected' : '') + '>' + v + '</option>').join('') + '</select></label>').join('');
  const init = () => { S = {t: 0, vr: [0, 0, 0, 0], used: [0, 0, 0, 0], sleep: [0, 0, 0, 0], last: -1, waits: [], woke: -1}; };
  function step(){
    const minvr = Math.min(...S.vr.filter((v, i) => S.sleep[i] <= S.t));
    if (S.sleep[3] > 0 && S.sleep[3] <= S.t && S.woke < 0) { S.woke = S.t; S.vr[3] = Math.max(S.vr[3], minvr - 2); S.sleep[3] = 0; }
    let k = -1; S.vr.forEach((v, i) => { if (S.sleep[i] <= S.t && (k < 0 || v < S.vr[k])) k = i; });
    if (k === 3 && S.woke >= 0) { S.waits.push(S.t - S.woke); S.woke = -1; }
    S.vr[k] += 1024 / nwt(nice[k]); S.used[k]++; S.last = k; S.t++;
    if (k === 3) S.sleep[3] = S.t + 6;
  }
  function draw(){
    const mx = Math.max(...S.vr, 10), X0 = 90, W = 520;
    let h = '';
    S.vr.forEach((v, i) => { const y = 14 + i * 44, asleep = S.sleep[i] > S.t; h += txt(X0 - 8, y + 20, NAMES[i], {a: 'end', s: 12.5, w: S.last === i}) + '<rect x="' + X0 + '" y="' + (y + 4) + '" width="' + Math.max(1, v / mx * W) + '" height="24" rx="3" fill="' + JOBC[i] + '" opacity="' + (asleep ? .35 : .9) + '"' + (S.last === i ? ' stroke="var(--red)" stroke-width="2.5"' : '') + '/>' + txt(X0 + v / mx * W + 6, y + 21, v.toFixed(1) + (asleep ? '（在睡）' : ''), {a: 'start', s: 11.5}); });
    svg.innerHTML = h;
    const tot = S.used.reduce((a, b) => a + b, 0) || 1, aw = S.waits.length ? (S.waits.reduce((a, b) => a + b, 0) / S.waits.length).toFixed(1) : '—';
    kv(kvb, NAMES.map((n, i) => [n + ' 分到', (S.used[i] / tot * 100).toFixed(0) + '%（权重 ' + nwt(nice[i]) + '）']).concat([['D 醒来平均等', aw + ' 步']]));
    say.innerHTML = S.t ? '第 ' + S.t + ' 步：挑了虚拟时间最少的 ' + NAMES[S.last] + '（红框）。A、B、C 一直想算；D 每跑 1 步就睡 6 步，醒来时虚拟时间被抬到“最小值减 2”，所以一醒来几乎总是最矮的。' : '还没开始。';
  }
  ctl.addEventListener('change', e => { const s = e.target.closest('select'); if (!s) return; nice[+s.dataset.i] = +s.value; init(); draw(); });
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x; clearInterval(timer);
    if (x === 'step') { step(); draw(); } if (x === 'reset') { init(); draw(); }
    if (x === 'play') { let n = 0; timer = setInterval(() => { step(); draw(); if (++n >= 140) clearInterval(timer); }, 60); } });
  init(); draw();
});
dev('#invFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let inh = false;
  function draw(){
    /* 行：H、M、L；段：[行, 起, 止, 种类]，种类 r 在跑、w 等锁、c 拿着锁在跑 */
    const S = inh ? [['L', 0, 2, 'c'], ['H', 2, 2.15, 'r'], ['H', 2.15, 3, 'w'], ['L', 2.15, 3, 'c'], ['H', 3, 5, 'r'], ['M', 3, 5, 'w0'], ['M', 5, 11, 'r']]
      : [['L', 0, 2, 'c'], ['H', 2, 2.15, 'r'], ['H', 2.15, 10, 'w'], ['L', 2.15, 3, 'c'], ['M', 3, 9, 'r'], ['L', 9, 10, 'c'], ['H', 10, 12, 'r']];
    const ROW = {H: 0, M: 1, L: 2}, C = {H: 'var(--red)', M: 'var(--ter)', L: 'var(--l2)'}, X0 = 70, W = 550, sx = x => X0 + x / 13 * W;
    let h = '<defs><pattern id="hatchI" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="var(--card)"/><line x1="0" y1="0" x2="0" y2="6" stroke="var(--red)" stroke-width="2"/></pattern></defs>';
    ['H', 'M', 'L'].forEach((r, i) => h += txt(X0 - 8, 26 + i * 30, r + (r === 'H' ? '（高）' : r === 'M' ? '（中）' : '（低）'), {a: 'end', s: 12}));
    S.forEach(([r, a, b, k]) => { const y = 12 + ROW[r] * 30; if (k === 'w0') return; h += '<rect x="' + sx(a) + '" y="' + y + '" width="' + (sx(b) - sx(a)) + '" height="22" fill="' + (k === 'w' ? 'url(#hatchI)' : C[r]) + '"' + (k === 'c' ? ' stroke="var(--ink)" stroke-width="1.5"' : '') + '/>'; if (k === 'c' && sx(b) - sx(a) > 30) h += txt((sx(a) + sx(b)) / 2, y + 16, '拿着锁', {s: 10.5, c: 'var(--paper)', halo: false}); if (k === 'w' && sx(b) - sx(a) > 40) h += txt((sx(a) + sx(b)) / 2, y + 16, '等锁', {s: 11, c: 'var(--red)'}); });
    for (let x = 0; x <= 13; x++) h += txt(sx(x), 112, x, {s: 10.5, c: 'var(--ink-3)'});
    const hd = inh ? 5 : 12;
    h += '<path d="M' + sx(hd) + ' 8v84" stroke="var(--red)" stroke-dasharray="3 3"/>' + txt(sx(hd), 126, 'H 做完：' + hd, {s: 11, c: 'var(--red)'});
    svg.innerHTML = h;
    say.innerHTML = inh ? '2 时 H 去拿锁，发现在 L 手里：L 立刻<b>继承</b> H 的高优先级。3 时 M 到达，可它比现在的 L 低，抢不了。L 在 3 时用完锁、降回低优先级，H 马上拿到锁，5 时做完。M 等一会儿，不受多大影响。' : '2 时 H 去拿锁，锁在 L 手里，H 只好等。3 时 M 到达：它不用锁，可它比 L 优先，把 L 抢了，一算就是 6 个单位。L 拿着锁动不了，H 就一直等到 10。<b>中优先级的 M 实际上比高优先级的 H 先跑完</b>：这就是优先级反转。';
    const b = $('[data-x="inh"]', fig); b.textContent = '优先级继承：' + (inh ? '开' : '关'); b.classList.toggle('on', inh);
  }
  fig.addEventListener('click', e => { if (e.target.closest('[data-x="inh"]')) { inh = !inh; draw(); } });
  draw();
});
