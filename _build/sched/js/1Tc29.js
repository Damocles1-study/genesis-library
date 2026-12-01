/* ---------- 第二十九章：方格岛是一个进程 ---------- */
/* 网页版的小内核：四个任务（方格岛主线程、团团线程、时钟、计算），按虚拟时间公平调度，
   键盘中断叫醒主线程，两个线程改地图前都要拿 7 号锁。数字是示意，规则和主线第 29 步相同。 */
dev('#islFig', fig => {
  const MAP0 = ['~~~~~~~~~~~~~~~~', '~~....TT..::~~~~', '~...T.....:::~~~', '~..##..@...::~~~'.replace('@', '.'), '~..###......~~~~', '~~..~~~.....T.~~', '~~..~~~..T....~~', '~~~.......##..~~', '~~~~~::....~~~~~', '~~~~~~~~~~~~~~~~'];
  const scr = $('.isle', fig), tbl = $('.isk', fig), tl = $('svg', fig), con = $('.icon', fig), say = $('.say', fig);
  const NAMES = ['island', "island'", 'clock', 'calc'], LABEL = ['方格岛（主线程）', '方格岛（团团线程）', '时钟', '计算'];
  const COL = ['var(--main)', 'var(--ter)', 'var(--l1)', 'var(--l3)'];
  const SLICE = 50, DT = 10, SLOT = 20, KEEP = 160;
  let S, timer = null, pol = 0, spd = 1;
  function init(){
    S = {T: 0, map: MAP0.map(r => r.split('')), px: 7, py: 3, mx: 12, my: 6, bag: 0, over: 0, caught: 0,
      tty: [], lock: -1, lockq: [], cur: -1, used: 0, sw: 0, ints: 0, tick: 0, out: [], hist: [], clockN: 0, msg: '点“开始”，再用方向键或下面的按钮走。',
      t: NAMES.map((n, i) => ({n, st: 'ready', vr: 0, cpu: 0, wait: 0, job: 0, lockNeed: false, wake: 0}))};
    S.t[0].st = 'read';                       // 主线程一开始就在等键盘
    S.t[1].st = 'sleep'; S.t[1].wake = 1500;   // 团团先睡 1500 拍
    S.t[2].st = 'sleep'; S.t[2].wake = 2000;
    S.t[3].job = 24000; S.t[3].since = -1;      // 计算一直要 CPU，而且最早排进就绪队列
    draw();
  }
  btnRow($('[data-k="pol"]', fig), ['公平调度（可抢占）', '先来先服务（不抢占）'], 0, i => { pol = i; init(); });
  btnRow($('[data-k="spd"]', fig), ['慢', '中', '快'], 1, i => { spd = [0.4, 1, 3][i]; });
  spd = 1;
  const open = (x, y) => S.map[y][x] === '.' || S.map[y][x] === ':';
  function walk(k){
    let x = S.px, y = S.py;
    if (k === 'w') y--; if (k === 's') y++; if (k === 'a') x--; if (k === 'd') x++;
    const c = S.map[y][x];
    if (c === '~') return;
    if (c === '#' || c === 'T') { S.map[y][x] = '.'; S.bag++; return; }
    S.px = x; S.py = y;
  }
  function chase(){
    let x = S.mx, y = S.my;
    if (x !== S.px) { const nx = x + (x < S.px ? 1 : -1); if (open(nx, y)) { S.mx = nx; return; } }
    if (y !== S.py) { const ny = y + (y < S.py ? 1 : -1); if (open(x, ny)) { S.my = ny; } }
  }
  function catchCheck(){ if (S.px === S.mx && S.py === S.my) { S.over = 1; S.caught = 1; S.msg = '团团追上你了！方格岛结束（第二层的任务：改成被追上扣一样东西）。'; } }
  function minvr(){ const r = S.t.filter(t => t.st === 'ready' || t.st === 'run'); return r.length ? Math.min(...r.map(t => t.vr)) : 0; }
  function wakeUp(i){ const t = S.t[i]; t.vr = Math.max(t.vr, minvr() - 3 * SLICE); t.st = 'ready'; }
  /* 一个任务开始干活前要不要锁、干多少 */
  function startJob(i){
    const t = S.t[i];
    if (i === 0) { t.job = 120; t.lockNeed = true; t.key = S.tty.shift(); }
    if (i === 1) { t.job = 150; t.lockNeed = true; }
    if (i === 2) { t.job = 20; t.lockNeed = false; }
  }
  function finish(i){
    const t = S.t[i];
    if (t.lockNeed && S.lock === i) { S.lock = -1; if (S.lockq.length) { const w = S.lockq.shift(); S.lock = w; wakeUp(w); } }
    if (i === 0) {
      if (!S.over) { if (t.key === 'q') { S.over = 1; S.msg = '你按了 q：两个线程都结束，主线程打印挖到几样。'; } else { walk(t.key); catchCheck(); } }
      if (S.over) t.st = 'done'; else if (S.tty.length) { startJob(0); t.st = 'ready'; } else t.st = 'read';
    } else if (i === 1) {
      if (S.over) { t.st = 'done'; return; }
      chase(); catchCheck();
      if (S.over) { t.st = 'done'; return; }
      t.st = 'sleep'; t.wake = S.T + 1500;
    } else if (i === 2) {
      S.clockN++; S.out.push('[钟]' + S.clockN);
      if (S.clockN >= 6) t.st = 'done'; else { t.st = 'sleep'; t.wake = S.T + 2000; }
    } else t.st = 'done';
  }
  function pick(){
    const r = S.t.map((t, i) => i).filter(i => S.t[i].st === 'ready');
    if (!r.length) return -1;
    if (pol === 1) return r.reduce((a, b) => (S.t[a].since || 0) <= (S.t[b].since || 0) ? a : b);
    return r.reduce((a, b) => S.t[b].vr < S.t[a].vr ? b : a);
  }
  function step(){
    // 到点的睡眠任务醒来；有按键时叫醒等键盘的主线程
    S.t.forEach((t, i) => {
      if (t.st === 'sleep' && S.T >= t.wake) { wakeUp(i); t.since = S.T; if (i !== 3) startJob(i); }
      if (t.st === 'read' && S.tty.length) { wakeUp(i); t.since = S.T; startJob(0); }
    });
    if (S.over && S.t[1].st === 'sleep') S.t[1].st = 'done';
    if (S.over && S.t[0].st === 'read') S.t[0].st = 'done';
    // 调度：当前的不能跑了，或者（可抢占时）用完时间片且有人虚拟时间更小
    let c = S.cur;
    if (c >= 0 && S.t[c].st !== 'run') c = -1;
    if (c >= 0 && pol === 0 && S.used >= SLICE) {
      const n = pick();
      if (n >= 0 && S.t[n].vr < S.t[c].vr) { S.t[c].st = 'ready'; S.t[c].since = S.T; c = -1; }
    }
    if (c < 0) {
      const n = pick();
      if (n >= 0) { if (n !== S.cur) S.sw++; c = n; S.t[n].st = 'run'; S.used = 0; }
    }
    S.cur = c;
    // 拿锁
    if (c >= 0) {
      const t = S.t[c];
      if (t.lockNeed && S.lock !== c) {
        if (S.lock < 0) S.lock = c;
        else { t.st = 'lock'; S.lockq.push(c); S.cur = c = -1; }
      }
    }
    if (c >= 0) {
      const t = S.t[c];
      t.cpu += DT; t.vr += DT; t.job -= DT; S.used += DT;
      if (t.job <= 0) { S.cur = -1; finish(c); }
    }
    S.t.forEach((t, i) => { if (t.st === 'ready' || t.st === 'lock') t.wait += DT; });
    S.hist.push(c);
    S.T += DT;
  }
  function frame(){
    const n = Math.max(1, Math.round(spd * 8));
    for (let k = 0; k < n; k++) step();
    draw();
    const all = S.t.every(t => t.st === 'done');
    if (all) { stop(); S.msg += ' 所有任务都结束了。'; draw(); }
  }
  function start(){ if (timer) return; timer = setInterval(frame, 50); fig.focus({preventScroll: true}); }
  function stop(){ if (timer) { clearInterval(timer); timer = null; } }
  function key(k){
    if (S.over) return;
    S.ints++;
    if (S.tty.length < 8) S.tty.push(k);
    if (!timer) start();
  }
  const ST = {ready: '就绪', run: '运行', sleep: '睡觉', read: '等键盘', lock: '等锁', done: '结束'};
  function draw(){
    scr.innerHTML = S.map.map((r, y) => r.map((c, x) => x === S.px && y === S.py ? '<i class="me">你</i>' : x === S.mx && y === S.my ? '<i class="mob">团</i>' : '<i data-t="' + c + '">' + (c === '#' ? '石' : c === 'T' ? '树' : '') + '</i>').join('')).join('');
    const mx = Math.max(1, ...S.t.map(t => t.cpu));
    tbl.innerHTML = '<table class="t tt"><thead><tr><th>任务</th><th>状态</th><th>用了 CPU</th><th>等 CPU</th><th>虚拟时间</th></tr></thead><tbody>' +
      S.t.map((t, i) => '<tr><td><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:' + COL[i] + ';margin-right:4px"></span>' + LABEL[i] + '</td><td style="white-space:nowrap">' + ST[t.st] + (S.lock === i ? ' 🔒' : '') + '</td><td>' + t.cpu + '</td><td>' + t.wait + '</td><td>' + (pol === 0 ? t.vr : '—') + '</td></tr>').join('') + '</tbody></table>';
    // 时间线：最近 KEEP 格，每格 SLOT 拍，谁在跑
    const per = SLOT / DT, h = S.hist, nslot = Math.floor(h.length / per), first = Math.max(0, nslot - KEEP);
    let s = '';
    for (let k = first; k < nslot; k++) {
      const seg = h.slice(k * per, k * per + per), cnt = {};
      seg.forEach(v => { cnt[v] = (cnt[v] || 0) + 1; });
      const who = +Object.keys(cnt).reduce((a, b) => cnt[b] > cnt[a] ? b : a);
      const x = 4 + (k - first) * 4;
      if (who >= 0) s += '<rect x="' + x + '" y="' + (6 + who * 11) + '" width="4" height="9" fill="' + COL[who] + '"/>';
    }
    LABEL.forEach((l, i) => { s += '<line x1="4" y1="' + (15.5 + i * 11) + '" x2="644" y2="' + (15.5 + i * 11) + '" stroke="var(--rule)" stroke-width=".5"/>'; });
    tl.innerHTML = s;
    con.textContent = '控制台：' + (S.out.join(' ') || '—') + (S.over ? '　挖到 ' + S.bag + ' 样' + (S.caught ? '，被追上了' : '') : '');
    say.innerHTML = '第 ' + S.T + ' 拍 · 挖到 ' + S.bag + ' 样 · 键盘中断 ' + S.ints + ' 次 · 上下文切换 ' + S.sw + ' 次 · 键盘缓冲区里还有 ' + S.tty.length + ' 个键<br>' + S.msg;
  }
  fig.setAttribute('tabindex', '0');
  fig.addEventListener('keydown', e => {
    const m = {ArrowUp: 'w', ArrowDown: 's', ArrowLeft: 'a', ArrowRight: 'd', w: 'w', a: 'a', s: 's', d: 'd', q: 'q'}[e.key];
    if (m) { e.preventDefault(); key(m); }
  });
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    const x = b.dataset.x;
    if (x === 'go') timer ? stop() : start();
    else if (x === 'reset') { stop(); init(); }
    else key(x);
    $('[data-x="go"]', fig).textContent = timer ? '暂停' : '开始';
  });
  new IntersectionObserver(es => es.forEach(en => { if (!en.isIntersecting) { stop(); const g = $('[data-x="go"]', fig); if (g) g.textContent = '开始'; } })).observe(fig);
  init();
});

/* 全书地图：每一章 → 主线一步 → 408 */
dev('#mapFig', fig => {
  const box = $('.mapv', fig);
  const ROWS = [
    ['c0', '管家和多道程序', '0 搬来小芯', '概述'], ['c1', '开机', '1 引导块和 kmain', '概述'], ['c2', '系统调用', '2 SYS 和用户态', '概述'],
    ['c3', '进程', '3 PCB 和分区', '进程'], ['c4', '上下文切换', '4 save/load、yield', '进程'], ['c5', '时钟中断', '5 时间片', '进程'],
    ['c6', '调度算法', '6 七种算法', '进程'], ['c7', '线程', '7 thread/join', '进程'], ['c8', '公平调度', '8 CFS', '进程'],
    ['c9', '竞态', '9 共享页', '进程'], ['c10', '锁', '10 XCHG 和睡眠锁', '进程'], ['c11', '信号量', '11 P/V', '进程'],
    ['c12', '经典问题', '12 生产者消费者', '进程'], ['c13', '管程和通信', '13 管道', '进程'], ['c14', '死锁', '14 等待图', '进程'],
    ['c15', '连续分配', '15 动态分区', '内存'], ['c16', '分页', '16 页表', '内存'], ['c17', '快表和多级页表', '17 快表', '内存'],
    ['c18', '分段和写时复制', '18 fork', '内存'], ['c19', '请求分页', '19 缺页', '内存'], ['c20', '页面置换', '20 四种置换', '内存'],
    ['c21', '工作集和抖动', '21 中级调度', '内存'], ['c22', '文件和目录', '22 内存文件系统', '文件'], ['c23', '分配和空闲', '23 磁盘文件系统', '文件'],
    ['c24', '缓存和日志', '24 块缓存和日志', '文件'], ['c25', '输入输出软件', '25 驱动和设备开关', 'I/O'], ['c26', '缓冲和假脱机', '26 键盘和打印', 'I/O'],
    ['c27', '磁盘调度', '27 六种算法', 'I/O'], ['c28', '外壳', '28 exec 和 sh', '文件 + 进程'], ['c29', '方格岛是一个进程', '29 一切合在一起', '全部']
  ];
  let f = 0;
  const K = ['全部', '概述', '进程', '内存', '文件', 'I/O'];
  btnRow($('[data-k="f"]', fig), K, 0, i => { f = i; draw(); });
  function draw(){
    const rs = ROWS.filter(r => !f || r[3].includes(K[f]));
    box.innerHTML = '<table class="t tt"><thead><tr><th>章</th><th>讲什么</th><th>主线</th><th>408 哪一块</th></tr></thead><tbody>' +
      rs.map(r => '<tr><td><a data-c="' + r[0] + '" href=".">' + r[0].slice(1) + '</a></td><td>' + r[1] + '</td><td>' + r[2] + '</td><td>' + r[3] + '</td></tr>').join('') + '</tbody></table>';
    $$('a[data-c]', box).forEach(a => { a.href = href(a.dataset.c); });
  }
  draw();
});
