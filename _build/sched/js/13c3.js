/* ---------- 第三章：进程 ---------- */
const hx4 = a => ('000' + (a >>> 0).toString(16).toUpperCase()).slice(-4);
dev('#baseFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig), row = $('.row', fig);
  const P = [{n: 'A', b: 0x1000}, {n: 'B', b: 0x2000}, {n: 'C', b: 0x3000}], L = 0x1000;
  let p = 1, va = 16;
  btnRow(row, P.map(x => '进程 ' + x.n), 1, i => { p = i; draw(); });
  function draw(){
    const X0 = 20, W = 600, lo = 0x1000, hi = 0x4800, sx = a => X0 + (a - lo) / (hi - lo) * W;
    let h = '';
    P.forEach((q, i) => { h += '<rect x="' + sx(q.b) + '" y="70" width="' + (sx(q.b + L) - sx(q.b)) + '" height="32" fill="' + JOBC[i] + '" opacity="' + (i === p ? .9 : .35) + '" stroke="var(--card)"/>' + txt((sx(q.b) + sx(q.b + L)) / 2, 91, '进程 ' + q.n + ' 的地', {s: 12, c: i === p ? 'var(--paper)' : 'var(--ink)', halo: false}); });
    h += '<rect x="' + sx(0x4000) + '" y="70" width="' + (sx(hi) - sx(0x4000)) + '" height="32" fill="var(--paper-2)" stroke="var(--rule)"/>' + txt((sx(0x4000) + sx(hi)) / 2, 91, '空着', {s: 11, c: 'var(--ink-3)'});
    [0x1000, 0x2000, 0x3000, 0x4000].forEach(a => h += txt(sx(a), 120, hx4(a), {s: 10.5, c: 'var(--ink-3)', mono: 1}));
    const q = P[p], bad = va >= L, pa = q.b + va;
    h += txt(sx(q.b), 22, '程序里写的地址 ' + hx4(va), {a: 'start', s: 12.5, w: 1, mono: 1});
    const x = sx(Math.min(pa, hi - 1));
    h += '<path d="M' + (sx(q.b) + 40) + ' 30 L' + x + ' 66" stroke="' + (bad ? 'var(--red)' : 'var(--l2)') + '" stroke-width="2" fill="none" marker-end="url(#ar3)"/>';
    h += '<defs><marker id="ar3" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="' + (bad ? 'var(--red)' : 'var(--l2)') + '"/></marker></defs>';
    svg.innerHTML = h;
    kv(kvb, [['基址', hx4(q.b)], ['界限', hx4(L)], ['程序里的地址', hx4(va)], ['物理地址', bad ? '（不给算）' : hx4(pa)]]);
    say.innerHTML = bad ? '<b style="color:var(--red)">越界！</b>' + hx4(va) + ' 不小于界限 ' + hx4(L) + '：要是照算，就是 ' + hx4(pa) + '，那是' + (pa >= 0x4000 ? '空着的地方' : '进程 ' + P[Math.floor(pa / L) - 1].n + ' 的地') + '。小芯不算了，举手喊内核，内核把进程 ' + q.n + ' 杀掉。' : '物理地址 = 基址 + 程序里的地址 = ' + hx4(q.b) + ' + ' + hx4(va) + ' = ' + hx4(pa) + '。进程 ' + q.n + ' 自己并不知道它住在 ' + hx4(q.b) + '。';
  }
  slider('bsV', v => hx4(v), v => { va = v; draw(); });
});
/* 状态机：states = {名字: [x, y, 是否在磁盘上]}；edges = [[从, 到, 事件]]；events = [[事件, 按钮字, 不能发生时的说明]] */
function stateMachine(fig, states, edges, events, start){
  const svg = $('svg', fig), say = $('.say', fig), row = $('.ev', fig);
  let cur = start, last = null;
  row.innerHTML = events.map(e => '<button class="btn" data-e="' + e[0] + '">' + e[1] + '</button>').join('') + '<button class="btn" data-e="_reset">重来</button>';
  function draw(){
    let h = '<defs><marker id="arS' + fig.id + '" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ink-3)"/></marker><marker id="arH' + fig.id + '" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--red)"/></marker></defs>';
    const disk = Object.values(states).filter(s => s[2]);
    if (disk.length) { const ys = disk.map(s => s[1]); h += '<rect x="6" y="' + (Math.min(...ys) - 34) + '" width="628" height="66" rx="8" fill="none" stroke="var(--ink-3)" stroke-dasharray="5 4"/>' + txt(14, Math.min(...ys) - 18, '在磁盘上（不在内存里）', {a: 'start', s: 11, c: 'var(--ink-3)'}); }
    edges.forEach(([a, b, ev, bend]) => {
      const A = states[a], B = states[b], dx = B[0] - A[0], dy = B[1] - A[1], d = Math.hypot(dx, dy), ux = dx / d, uy = dy / d;
      const x1 = A[0] + ux * 46, y1 = A[1] + uy * 20, x2 = B[0] - ux * 46, y2 = B[1] - uy * 20;
      const k = bend || 0, mx = (x1 + x2) / 2 - uy * k, my = (y1 + y2) / 2 + ux * k;
      const hot = last && last[0] === a && last[1] === b;
      h += '<path d="M' + x1 + ' ' + y1 + ' Q' + mx + ' ' + my + ' ' + x2 + ' ' + y2 + '" fill="none" stroke="' + (hot ? 'var(--red)' : 'var(--ink-3)') + '" stroke-width="' + (hot ? 2.4 : 1.3) + '" marker-end="url(#ar' + (hot ? 'H' : 'S') + fig.id + ')"/>';
      const lab = (events.find(e => e[0] === ev) || [0, ev])[1];
      h += txt((x1 + 2 * mx + x2) / 4, (y1 + 2 * my + y2) / 4 - 3, lab, {s: 10.5, c: hot ? 'var(--red)' : 'var(--ink-2)'});
    });
    Object.entries(states).forEach(([n, s]) => { const on = n === cur; h += '<rect x="' + (s[0] - 44) + '" y="' + (s[1] - 18) + '" width="88" height="36" rx="18" fill="' + (on ? 'var(--main)' : 'var(--card)') + '" stroke="var(--main)" stroke-width="1.5"/>' + txt(s[0], s[1] + 5, n, {s: 13, c: on ? 'var(--paper)' : 'var(--ink)', halo: false, w: on}); });
    svg.innerHTML = h;
  }
  row.addEventListener('click', e => {
    const b = e.target.closest('[data-e]'); if (!b) return;
    const ev = b.dataset.e;
    if (ev === '_reset') { cur = start; last = null; say.innerHTML = '进程回到“' + start + '”。'; draw(); return; }
    const ed = edges.find(x => x[0] === cur && x[2] === ev);
    const E = events.find(x => x[0] === ev);
    if (ed) { last = [cur, ed[1]]; say.innerHTML = '“' + cur + '” → “' + ed[1] + '”：' + (ed[4] || E[1] + '。'); cur = ed[1]; }
    else { last = null; say.innerHTML = '<b style="color:var(--red)">现在是“' + cur + '”，不能“' + E[1] + '”。</b>' + (typeof E[2] === 'function' ? E[2](cur) : E[2]); }
    draw();
  });
  draw();
  say.innerHTML = '进程现在是“' + start + '”。';
}
const EV5 = [
  ['admit', '卡片填好了', '只有新建的进程才需要填卡片。'],
  ['dispatch', '被选中上 CPU', c => c === '阻塞' ? '阻塞的进程在等东西，给它 CPU 也没用；要先等到东西，回到就绪。' : '只有就绪的进程才能被选中。'],
  ['timeout', '时间片到了', '只有正在运行的进程才有时间片可用完。'],
  ['wait', '要等磁盘', c => c === '就绪' ? '就绪的进程没在跑，没法发出“我要读磁盘”的请求：只有正在运行的进程能让自己阻塞。' : '只有正在运行的进程才会发出请求。'],
  ['wake', '磁盘好了', '只有在等东西的进程才会被叫醒。'],
  ['exit', '做完了', '只有正在运行的进程才能执行“我做完了”（被别人杀掉另说）。']
];
dev('#stateFig', fig => stateMachine(fig,
  {'新建': [60, 50], '就绪': [230, 50], '运行': [430, 50], '结束': [585, 50], '阻塞': [330, 185]},
  [['新建', '就绪', 'admit'], ['就绪', '运行', 'dispatch', -26, '调度程序选中了它，把它的寄存器从卡片里搬回 CPU。'], ['运行', '就绪', 'timeout', -26, '时间片用完，被请下来，回到队尾。'], ['运行', '阻塞', 'wait', 0, '它请内核读磁盘，在数据来之前什么也做不了，主动让出 CPU。'], ['阻塞', '就绪', 'wake', 0, '磁盘读好了，用中断叫醒它。它先回就绪队列排着。'], ['运行', '结束', 'exit', 0, '它执行了 exit。内核收回它的内存，卡片上写下退出码。']],
  EV5, '新建'));
dev('#state7Fig', fig => stateMachine(fig,
  {'新建': [60, 50], '就绪': [230, 50], '运行': [430, 50], '结束': [585, 50], '阻塞': [330, 150], '就绪挂起': [170, 255, 1], '阻塞挂起': [440, 255, 1]},
  [['新建', '就绪', 'admit'], ['新建', '就绪挂起', 'suspend', 0, '内存紧张：新进程直接建在磁盘上。'], ['就绪', '运行', 'dispatch', -26], ['运行', '就绪', 'timeout', -26], ['运行', '阻塞', 'wait'], ['阻塞', '就绪', 'wake'], ['运行', '结束', 'exit'],
   ['就绪', '就绪挂起', 'suspend', -20, '中级调度：把它整个搬到磁盘的交换区，腾出内存。'], ['就绪挂起', '就绪', 'activate', -20, '激活：搬回内存，又可以被选中了。'],
   ['阻塞', '阻塞挂起', 'suspend', -20, '反正它还在等，先搬到磁盘上。'], ['阻塞挂起', '阻塞', 'activate', -20, '搬回内存，继续等。'],
   ['阻塞挂起', '就绪挂起', 'wake', 0, '在磁盘上等到了事件：变成就绪挂起，不必先搬回来。'], ['运行', '就绪挂起', 'suspend', 30, '运行中的进程也可以被直接挂起（比如被更高优先级的进程要走了内存）。']],
  EV5.concat([['suspend', '挂起', '这种状态下没有“挂起”这一步（已经在磁盘上，或者已经结束）。'], ['activate', '激活', '只有挂起的进程才需要激活。']]), '新建'));
