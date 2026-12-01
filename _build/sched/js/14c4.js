/* ---------- 第四章：上下文切换 ---------- */
dev('#ctxFig', fig => {
  const view = $('.ctxv', fig), say = $('.say', fig);
  let S;
  const init = () => { S = {cur: 'A', cpu: {pc: 0x1000, r1: 0}, card: {A: {pc: 0x1000, r1: 0}, B: {pc: 0x2000, r1: 101}}, out: {A: [], B: []}, forget: S ? S.forget : false, msg: '进程 A 在 CPU 上。'}; };
  init();
  function run(){
    for (let k = 0; k < 3; k++) {
      if (S.cur === 'A') S.cpu.r1 += 1; else S.cpu.r1 -= 1;
      S.cpu.pc += 3;
      S.out[S.cur].push(S.cpu.r1);
    }
    S.msg = '进程 ' + S.cur + ' 跑了一会儿，打印了三个数。它的“做到哪儿”和 r1 都在 CPU 里。';
  }
  function sw(){
    const old = S.cur, nw = old === 'A' ? 'B' : 'A';
    if (!S.forget) { S.card[old] = {pc: S.cpu.pc, r1: S.cpu.r1}; S.msg = '① 把 ' + old + ' 的 PC 和 r1 抄进 ' + old + ' 的卡片；② 把 ' + nw + ' 卡片里的抄回 CPU。'; }
    else S.msg = '<b style="color:var(--red)">忘了存！</b>' + old + ' 的寄存器没抄进卡片，直接被 ' + nw + ' 的盖掉了。等再轮到 ' + old + '，它只能从卡片上那份旧的接着做：会把打过的数再打一遍。';
    S.cpu = {pc: S.card[nw].pc, r1: S.card[nw].r1};
    S.cur = nw;
  }
  function card(n){ const c = S.card[n]; return '<div class="pcb' + (S.cur === n ? ' run' : '') + '"><b>进程 ' + n + ' 的卡片</b>PC <code>' + hx4(c.pc) + '</code><br>r1 <code>' + c.r1 + '</code><br>状态：' + (S.cur === n ? '运行' : '就绪') + '</div>'; }
  function draw(){
    view.innerHTML = '<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:flex-start">' +
      '<div class="pcb" style="border-color:var(--main);border-width:2.5px"><b style="color:var(--main)">CPU（正在跑 ' + S.cur + '）</b>PC <code>' + hx4(S.cpu.pc) + '</code><br>r1 <code>' + S.cpu.r1 + '</code></div>' + card('A') + card('B') + '</div>' +
      '<div class="screen" style="margin-top:8px">A 打印：' + (S.out.A.join(' ') || '—') + '\nB 打印：' + (S.out.B.join(' ') || '—') + '</div>';
    say.innerHTML = S.msg;
    $('[data-x="forget"]', fig).textContent = '忘了存：' + (S.forget ? '开' : '关');
    $('[data-x="forget"]', fig).classList.toggle('on', S.forget);
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x; if (x === 'run') run(); if (x === 'sw') sw(); if (x === 'forget') S.forget = !S.forget; if (x === 'reset') init(); draw(); });
  draw();
});
dev('#costFig', fig => {
  const kvb = $('.kv', fig), say = $('.say', fig);
  let q = 4000, s = 2, c = 20;
  const go = () => {
    const per = q + s + c, eff = q / per;
    kv(kvb, [['用户程序占', (eff * 100).toFixed(2) + '%'], ['切换直接占', (s / per * 100).toFixed(2) + '%'], ['“变冷”占', (c / per * 100).toFixed(2) + '%'], ['每秒切换', Math.round(1e6 / per) + ' 次']]);
    say.innerHTML = eff < .9 ? '时间片太短了：十分之一以上的时间花在换人上。' : eff > .995 ? '几乎没有浪费。可时间片这么长，一个交互程序要等很久才轮到（下一章）。' : '常见的取值：Linux 的时间片在几毫秒左右，切换的浪费不到百分之一。';
  };
  slider('cfQ', v => v >= 1000 ? (v / 1000) + ' 毫秒' : v + ' 微秒', v => { q = v; go(); });
  slider('cfS', v => v + ' 微秒', v => { s = v; go(); });
  slider('cfC', v => v + ' 微秒', v => { c = v; go(); });
});
