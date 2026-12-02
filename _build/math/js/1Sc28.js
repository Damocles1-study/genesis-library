/* ---------- 尾声：聪明的团团（和主线第 28 步同一套规则）、全书地图 ---------- */
dev('#gameFig', fig => {
  const map = $('[data-k="map"]', fig), kvb = $('.kv', fig), say = $('.say', fig), grid = isleGrid(ISLAND);
  const ok = (x, y) => '.:'.includes(isleT(x, y));
  const WALKS = []; for (let y = 0; y < 10; y++) for (let x = 0; x < 16; x++) if (ok(x, y)) WALKS.push(x + ',' + y);
  const nb = k => { const [x, y] = k.split(',').map(Number); return NB4(x, y).filter(c => ok(c[0], c[1])).map(c => c + ''); };
  const NBK = {}; WALKS.forEach(k => NBK[k] = nb(k));
  const HOME = ME + '';
  function bfsNext(src, dst){ if (src === dst) return src; const prev = {[src]: null}, q = [src]; while (q.length) { const c = q.shift(); if (c === dst) break; NBK[c].forEach(n => { if (!(n in prev)) { prev[n] = c; q.push(n); } }); } if (!(dst in prev)) return src; let c = dst; while (prev[c] !== src) c = prev[c]; return c; }
  const P = k => k.split(',').map(Number), D = (a, b) => { const [x1, y1] = P(a), [x2, y2] = P(b); return Math.abs(x1 - x2) + Math.abs(y1 - y2); };
  let me, tuan, facing, state, belief, bag, turn, over, mind = false, seen = false;
  function reset(){ me = HOME; tuan = '13,7'; facing = [-1, 0]; state = '逛'; belief = {}; WALKS.forEach(k => belief[k] = k === me ? 1 : 0); bag = 0; turn = 0; over = null; seen = false; draw(); say.innerHTML = '出发！去树旁边挖 3 样东西，再回到家（蓝点出发的那一格）。'; }
  function draw(){
    const mx = Math.max(...Object.values(belief)), tp = P(tuan), mp = P(me);
    isleDraw(map, grid, {px: mp[0], py: mp[1], mobs: [tp], mark: (x, y) => { const k = x + ',' + y; let c = ''; if (k === HOME && k !== me) c = 'q'; if (mind && k in belief && k !== me && k !== tuan) { c += ' f' + Math.min(5, Math.floor(belief[k] / (mx || 1) * 5.99)); if (seesJ(tp, facing, [x, y])) c += ' hl'; } return c; }});
    kv(kvb, [['回合', turn], ['背包', bag + ' / 3'], ['团团的心情', state], ['团团看见你了吗', seen ? '看见了' : '没有']]);
  }
  function move(m){
    if (over) return;
    const [dx, dy] = {n: [0, -1], s: [0, 1], e: [1, 0], w: [-1, 0]}[m], [x, y] = P(me), nx = x + dx, ny = y + dy;
    let msg = '';
    if (isleT(nx, ny) === 'T') { if (Math.random() < .5) { bag++; msg = '挖到一样东西！'; } else msg = '挖了一下，什么也没有。'; }
    else if (ok(nx, ny)) me = nx + ',' + ny; else msg = '那边走不过去。';
    turn++;
    seen = seesJ(P(tuan), facing, P(me));
    state = seen ? '追' : '逛';
    const nb2 = {}; WALKS.forEach(k => nb2[k] = 0); WALKS.forEach(k => NBK[k].forEach(n => nb2[n] += belief[k] / NBK[k].length)); belief = nb2;
    if (seen) WALKS.forEach(k => belief[k] = k === me ? 1 : 0);
    const guess = WALKS.reduce((a, k) => belief[k] > belief[a] ? k : a, WALKS[0]);
    const chase = Math.random() < (state === '追' ? .8 : .3), step = chase ? bfsNext(tuan, seen ? me : guess) : NBK[tuan][Math.floor(Math.random() * NBK[tuan].length)];
    if (step !== tuan) { const a = P(tuan), b = P(step); facing = [b[0] - a[0], b[1] - a[1]]; }
    tuan = step;
    if (D(me, tuan) <= 1) over = 'lose';
    else if (bag >= 3 && me === HOME) over = 'win';
    draw();
    say.innerHTML = msg + (seen ? ' 团团看见你了，正在追！' : ' 团团没看见你，它猜你在 (' + guess + ')。') + (over === 'lose' ? ' <b style="color:var(--red)">被团团抓住了！</b>点“重来”再试。' : over === 'win' ? ' <b>平安回家，赢了！</b>用了 ' + turn + ' 回合。' : bag >= 3 ? ' 东西够了，快回家！' : '');
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-m],[data-x]'); if (!b) return; if (b.dataset.m) move(b.dataset.m); else if (b.dataset.x === 'reset') reset(); else { mind = !mind; b.classList.toggle('on', mind); draw(); } });
  map.tabIndex = 0;
  document.addEventListener('keydown', e => { const r = fig.getBoundingClientRect(); if (r.bottom < 0 || r.top > innerHeight) return; const m = {ArrowUp: 'n', ArrowDown: 's', ArrowLeft: 'w', ArrowRight: 'e'}[e.key]; if (m && document.activeElement && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) { e.preventDefault(); move(m); } });
  reset();
});
dev('#mapFig', fig => {
  const list = $('[data-k="list"]', fig);
  const WHERE = ['进制、补码、各门课的预备', '程序的 if、电路、SAT 求解器', '规格说明、测试和证明', '算法正确性、递归', '位集合、位图索引', '并查集、拓扑排序、数据库', '散列、可计算性', '词法分析、正则表达式、协议状态机',
    '复杂度估算、密码空间', '散列冲突、压缩极限', '复杂度递推、动态规划', '路由、着色、寄存器分配', '大整数、密码学', '散列、随机数、循环队列', 'HTTPS、签名',
    '模拟、随机算法', '垃圾邮件过滤、定位', '随机快排、散列、布隆过滤器', '排队、噪声、随机数生成', '采样、测试、性能测量', 'A/B 测试、调参', '网页排名、MCMC、语言模型',
    '图形、推荐、几何', '三维变换、AI 的矩阵运算', '电路、最小二乘、仿真', '图形拾取、计算几何', '网页排名、振动、主成分', '回归、压缩、推荐系统', '把全书串起来'];
  const rows = chapList.map((c, i) => ({c, i}));
  const draw = p => {
    const sel = rows.filter(r => p === 0 ? true : chapPage[r.c.id] === p);
    list.innerHTML = '<table class="t"><tr><th>章</th><th>讲什么</th><th>电脑里哪儿用</th><th>主线</th></tr>' + sel.map(({c, i}) => '<tr><td><a href="' + href(c.id) + '"><b>' + c.n + '</b> ' + c.t + '</a></td><td style="font-size:13px">' + c.s + '</td><td style="font-size:13px">' + WHERE[i] + '</td><td style="font-size:13px">第 ' + i + ' 步 · ' + MAIN_PART[i] + '</td></tr>').join('') + '</table>';
  };
  btnRow($('[data-k="part"]', fig), ['全部', '理', '数', '率', '阵'], 0, draw);
  draw(0);
});
