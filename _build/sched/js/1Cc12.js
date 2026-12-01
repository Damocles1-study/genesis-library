/* ---------- 第十二章：经典同步问题 ---------- */
dev('#pcFig', fig => {
  const view = $('.pcv', fig), say = $('.say', fig);
  const N = 4;
  let wrong = false, S;
  const prog = () => ({
    p: [['烤一个面包', 'make'], wrong ? ['P(mutex)', 'P', 'mutex'] : ['P(empty)', 'P', 'empty'], wrong ? ['P(empty)', 'P', 'empty'] : ['P(mutex)', 'P', 'mutex'], ['放上柜台', 'put'], ['V(mutex)', 'V', 'mutex'], ['V(full)', 'V', 'full']],
    c: [['P(full)', 'P', 'full'], ['P(mutex)', 'P', 'mutex'], ['从柜台拿走', 'take'], ['V(mutex)', 'V', 'mutex'], ['V(empty)', 'V', 'empty'], ['吃掉', 'eat']]
  });
  let PR;
  const reset = () => { PR = prog(); S = {sem: {mutex: 1, empty: N, full: 0}, wait: {mutex: [], empty: [], full: []}, pc: {p: 0, c: 0}, blk: {p: null, c: null}, shelf: [], next: 1, hand: null, eaten: [], msg: '师傅和顾客都在第一行。'}; };
  const NAME = {p: '师傅', c: '顾客'};
  function step(w){
    if (S.blk[w]) { S.msg = NAME[w] + '在睡（等 ' + S.blk[w] + '），走不了。'; return; }
    const L = PR[w][S.pc[w]], nx = () => { S.pc[w] = (S.pc[w] + 1) % PR[w].length; };
    if (L[1] === 'P') { S.sem[L[2]]--; if (S.sem[L[2]] < 0) { S.blk[w] = L[2]; S.wait[L[2]].push(w); S.msg = NAME[w] + ' ' + L[0] + '：减成 ' + S.sem[L[2]] + '，睡下。'; } else { S.msg = NAME[w] + ' ' + L[0] + '：减成 ' + S.sem[L[2]] + '，通过。'; nx(); } return; }
    if (L[1] === 'V') { S.sem[L[2]]++; let m = NAME[w] + ' ' + L[0] + '：加成 ' + S.sem[L[2]] + '。'; if (S.sem[L[2]] <= 0 && S.wait[L[2]].length) { const o = S.wait[L[2]].shift(); S.blk[o] = null; S.pc[o] = (S.pc[o] + 1) % PR[o].length; m += '叫醒' + NAME[o] + '。'; } S.msg = m; nx(); return; }
    if (L[1] === 'make') { S.hand = S.next++; S.msg = '师傅烤好了 ' + S.hand + ' 号面包。'; }
    if (L[1] === 'put') { S.shelf.push(S.hand); S.msg = '师傅把 ' + S.hand + ' 号放上柜台。'; S.hand = null; }
    if (L[1] === 'take') { S.took = S.shelf.shift(); S.msg = '顾客拿走 ' + S.took + ' 号。'; }
    if (L[1] === 'eat') { S.eaten.push(S.took); S.msg = '顾客吃掉 ' + S.took + ' 号。'; }
    nx();
  }
  function draw(){
    const col = w => '<div><b>' + NAME[w] + (S.blk[w] ? '（睡着，等 ' + S.blk[w] + '）' : '') + '</b><ol>' + PR[w].map((l, k) => '<li class="' + (S.pc[w] === k ? (S.blk[w] ? 'k' : 'on') : '') + '">' + l[0] + '</li>').join('') + '</ol></div>';
    let shelf = ''; for (let i = 0; i < N; i++) shelf += '<span class="t" style="min-width:3em;text-align:center">' + (S.shelf[i] !== undefined ? '🍞' + S.shelf[i] : '　') + '</span>';
    view.innerHTML = '<div class="sysview" style="grid-template-columns:1fr 1fr">' + col('p') + col('c') + '</div>' +
      '<div class="qline"><span class="k">柜台</span>' + shelf + '</div><div class="qline"><span class="k">信号量</span>' + ['empty', 'full', 'mutex'].map(k => '<span class="t"' + (S.sem[k] < 0 ? ' style="border-color:var(--red)"' : '') + '>' + k + ' = ' + S.sem[k] + '</span>').join('') + '</div><div class="qline"><span class="k">吃掉了</span>' + (S.eaten.join(' ') || '—') + '</div>';
    say.innerHTML = (S.blk.p && S.blk.c ? '<b style="color:var(--red)">两个人都睡着了，谁也叫不醒谁：死锁。</b>' : '') + S.msg;
  }
  let seed = 7;
  const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x;
    if (x === 'p') step('p'); if (x === 'c') step('c'); if (x === 'reset') reset();
    if (x === 'auto') for (let i = 0; i < 20; i++) { const can = ['p', 'c'].filter(w => !S.blk[w]); if (!can.length) break; step(can[rnd() < .5 ? 0 : can.length - 1]); }
    if (x === 'wrong') { wrong = !wrong; b.textContent = '两个 P 换个顺序：' + (wrong ? '开' : '关'); b.classList.toggle('on', wrong); reset(); }
    draw();
  });
  reset(); draw();
});
dev('#philFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const STR = [['都先拿左边', 'left'], ['最多四人上桌', 'room'], ['按编号从小到大拿', 'order'], ['一次拿两根', 'both']];
  let st = 0, S, seed = 1;
  btnRow($('[data-k="s"]', fig), STR.map(x => x[0]), 0, i => { st = i; reset(); draw(); });
  const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
  const reset = () => { S = {fork: [-1, -1, -1, -1, -1], ph: [0, 0, 0, 0, 0], meals: [0, 0, 0, 0, 0], room: 4, steps: 0, dead: false, eatLeft: [0, 0, 0, 0, 0]}; };
  /* 每个哲学家的阶段：0 想 1 饿了（进门） 2 拿第一根 3 拿第二根 4 吃 */
  const first = i => { const l = i, r = (i + 1) % 5; return STR[st][1] === 'order' ? Math.min(l, r) : l; };
  const second = i => { const l = i, r = (i + 1) % 5; return STR[st][1] === 'order' ? Math.max(l, r) : r; };
  function canMove(i){
    const p = S.ph[i], k = STR[st][1];
    if (p === 1) return k === 'room' ? S.room > 0 : k === 'both' ? (S.fork[i] < 0 && S.fork[(i + 1) % 5] < 0) : S.fork[first(i)] < 0;
    if (p === 2) return S.fork[second(i)] < 0;
    return true;
  }
  function move(i){
    const p = S.ph[i], k = STR[st][1];
    if (p === 0) S.ph[i] = 1;
    else if (p === 1) {
      if (k === 'room') { S.room--; S.ph[i] = 5; }
      else if (k === 'both') { S.fork[i] = i; S.fork[(i + 1) % 5] = i; S.ph[i] = 4; S.eatLeft[i] = 2; }
      else { S.fork[first(i)] = i; S.ph[i] = 2; }
    }
    else if (p === 5) { if (S.fork[first(i)] < 0) { S.fork[first(i)] = i; S.ph[i] = 2; } }
    else if (p === 2) { S.fork[second(i)] = i; S.ph[i] = 4; S.eatLeft[i] = 2; }
    else if (p === 4) { if (--S.eatLeft[i] <= 0) { S.meals[i]++; S.fork[i] = -1; S.fork[(i + 1) % 5] = -1; if (k === 'room') S.room++; S.ph[i] = 0; } }
  }
  const able = i => S.ph[i] === 5 ? S.fork[first(i)] < 0 : canMove(i);
  function step(){
    const c = [0, 1, 2, 3, 4].filter(able);
    if (!c.length) { S.dead = true; return false; }
    move(c[Math.floor(rnd() * c.length)]); S.steps++; return true;
  }
  function draw(){
    const cx = 320, cy = 115, R = 80;
    let h = '<circle cx="' + cx + '" cy="' + cy + '" r="' + (R - 20) + '" fill="var(--paper-2)" stroke="var(--rule)"/>';
    const PHN = ['想', '饿', '拿着一根', '', '吃', '进门了'];
    for (let i = 0; i < 5; i++) {
      const a = -Math.PI / 2 + i * 2 * Math.PI / 5, x = cx + R * 1.25 * Math.cos(a), y = cy + R * 1.25 * Math.sin(a);
      const fa = a + Math.PI / 5, fx = cx + (R - 20) * Math.cos(fa), fy = cy + (R - 20) * Math.sin(fa), o = S.fork[(i + 1) % 5];
      const col = S.ph[i] === 4 ? 'var(--l1)' : S.ph[i] === 2 || S.ph[i] === 1 || S.ph[i] === 5 ? 'var(--ter)' : 'var(--card)';
      h += '<circle cx="' + x + '" cy="' + y + '" r="22" fill="' + col + '" stroke="var(--main)" stroke-width="1.5"/>' + txt(x, y + 1, '哲' + i, {s: 12, w: 1}) + txt(x, y + 15, PHN[S.ph[i]], {s: 9.5});
      h += '<line x1="' + (fx - 10 * Math.cos(fa)) + '" y1="' + (fy - 10 * Math.sin(fa)) + '" x2="' + (fx + 14 * Math.cos(fa)) + '" y2="' + (fy + 14 * Math.sin(fa)) + '" stroke="' + (o < 0 ? 'var(--ink-3)' : 'var(--red)') + '" stroke-width="4" stroke-linecap="round"/>' + txt(fx + 26 * Math.cos(fa), fy + 26 * Math.sin(fa) + 4, (i + 1) % 5 + (o >= 0 ? '←哲' + o : ''), {s: 9.5, c: 'var(--ink-3)'});
    }
    svg.innerHTML = h;
    kv(kvb, [['走了', S.steps + ' 步'], ['每人吃了', S.meals.join('、') + ' 次'], ['状态', S.dead ? '卡死了' : '还在动']]);
    say.innerHTML = S.dead ? '<b style="color:var(--red)">卡死了：</b>每个人都拿着一根筷子、在等另一根。（筷子是红色就是有人拿着，箭头指向拿着它的人。）' : STR[st][1] === 'left' ? '多跑几次“跑 300 步”，迟早会卡死：只要某一刻五个人都拿到了左手那根。' : '这种办法不会卡死。比一比每人吃的次数是不是差不多。';
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x;
    if (x === 'reset') reset(); if (x === 'one') step(); if (x === 'run') { if (S.dead) reset(); for (let i = 0; i < 300 && step(); i++); }
    draw(); });
  reset(); draw();
});
