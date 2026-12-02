/* ---------- 第二十七章 ---------- */
dev('#gameFig', fig => {
  const boxA = $('.gmA', fig), boxB = $('.gmB', fig), kvb = $('.kv', fig), say = $('.say', fig), pad = $('.gmPad', fig);
  const sb = $('[data-x="start"]', fig), pb = $('[data-x="pred"]', fig);
  const MAP = ['~~~~~~~~~~~~~~~~', '~~....T...::~~~~', '~..T.....#..:~~~', '~....##.....T.~~', '~.T........#..:~', '~...:..T.......~', '~~..##.....T..~~', '~~~.....T....~~~', '~~~~~..::...~~~~', '~~~~~~~~~~~~~~~~'];
  const DIR = {w: [0, -1], a: [-1, 0], s: [0, 1], d: [1, 0]};
  let G, lat = [1, 150], pred = false, timer = null, t0 = 0, inq, views, pend, seqN, lastSee;
  function reset(){
    G = {grid: MAP.map(r => r.split('')), p: {1: {x: 2, y: 1, f: [1, 0], w: 0, home: [2, 1], last: 0}, 2: {x: 12, y: 6, f: [-1, 0], w: 0, home: [12, 6], last: 0}}, mob: [7, 4], n: 0, log: []};
    inq = []; views = {1: [], 2: []}; pend = {1: [], 2: []}; seqN = {1: 0, 2: 0}; lastSee = {1: null, 2: null};
    snap(0);
  }
  const free = (g, x, y) => y >= 0 && y < 10 && x >= 0 && x < 16 && '.:'.includes(g[y][x]);
  function act(pid, k){
    const p = G.p[pid];
    if (DIR[k]) { p.f = DIR[k]; const nx = p.x + p.f[0], ny = p.y + p.f[1], o = G.p[3 - pid]; if (free(G.grid, nx, ny) && !(nx === G.mob[0] && ny === G.mob[1]) && !(nx === o.x && ny === o.y)) { p.x = nx; p.y = ny; } }
    else if (k === 'f') { const tx = p.x + p.f[0], ty = p.y + p.f[1]; if (G.grid[ty] && G.grid[ty][tx] === 'T') { G.grid[ty][tx] = '.'; p.w++; G.log.push((pid === 1 ? '小格' : '豆子') + '砍了一棵树'); } }
  }
  function chase(){
    const goal = new Set([1, 2].map(i => G.p[i].x + ',' + G.p[i].y)), st = G.mob.join(','), prev = {[st]: null}, q = [st];
    while (q.length) {
      const c = q.shift();
      if (goal.has(c)) { let k = c; while (prev[k] && prev[k] !== st) k = prev[k]; return k.split(',').map(Number); }
      const [x, y] = c.split(',').map(Number);
      [[0, -1], [1, 0], [0, 1], [-1, 0]].forEach(([dx, dy]) => { const k = (x + dx) + ',' + (y + dy); if (!(k in prev) && (free(G.grid, x + dx, y + dy) || goal.has(k))) { prev[k] = c; q.push(k); } });
    }
    return G.mob;
  }
  function snap(now){
    const s = {grid: G.grid.map(r => r.join('')), p: JSON.parse(JSON.stringify(G.p)), mob: G.mob.slice(), n: G.n};
    [1, 2].forEach(pid => views[pid].push({at: now + lat[pid - 1], s}));
  }
  function tick(){
    const now = performance.now() - t0;
    inq.sort((a, b) => a.at - b.at);
    while (inq.length && inq[0].at <= now) { const e = inq.shift(); act(e.pid, e.k); G.p[e.pid].last = e.seq; }
    G.n++;
    if (G.n % 3 === 0) {
      G.mob = chase();
      [1, 2].forEach(pid => { const p = G.p[pid]; if (p.x === G.mob[0] && p.y === G.mob[1]) { const l = Math.ceil(p.w / 2); p.w -= l; p.x = p.home[0]; p.y = p.home[1]; G.mob = [7, 4]; G.log.push('团团抓住了' + (pid === 1 ? '小格' : '豆子') + '，抢走 ' + l + ' 块木头'); } });
    }
    snap(now);
    if (!G.grid.some(r => r.includes('T'))) stop('树全砍完了！');
  }
  function press(pid, k){
    if (!timer) return;
    const now = performance.now() - t0, seq = ++seqN[pid];
    inq.push({at: now + lat[pid - 1], pid, k, seq});
    pend[pid].push({seq, k, t: now});
  }
  function viewOf(pid, now){
    const v = views[pid]; let s = v[0].s;
    while (v.length > 1 && v[1].at <= now) v.shift();
    s = v[0].s;
    const me = Object.assign({}, s.p[pid]);
    pend[pid] = pend[pid].filter(e => e.seq > me.last);
    if (pred) pend[pid].forEach(e => { if (DIR[e.k]) { const nx = me.x + DIR[e.k][0], ny = me.y + DIR[e.k][1]; if (free(s.grid, nx, ny)) { me.x = nx; me.y = ny; } } });
    return {s, me};
  }
  function render(box, pid, now){
    const {s, me} = viewOf(pid, now), o = s.p[3 - pid];
    isleDraw(box, s.grid.map(r => r.split('')), {mobs: [s.mob]});
    const cell = (x, y) => box.querySelector('[data-x="' + x + '"][data-y="' + y + '"]');
    const a = cell(me.x, me.y), b = cell(o.x, o.y);
    if (b) { b.textContent = pid === 1 ? '豆' : '格'; b.className = 'duck'; }
    if (a) { a.textContent = pid === 1 ? '格' : '豆'; a.className = 'me'; }
    const key = me.x + ',' + me.y;
    if (lastSee[pid] !== key) { lastSee[pid] = key; return true; }
    return false;
  }
  let raf = null, delays = {1: [], 2: []};
  function loop(){
    const now = performance.now() - t0;
    [1, 2].forEach(pid => {
      const first = pend[pid][0];
      if (render(pid === 1 ? boxA : boxB, pid, now) && first) delays[pid].push(now - first.t);
    });
    const avg = pid => delays[pid].length ? Math.round(delays[pid].slice(-5).reduce((a, b) => a + b, 0) / Math.min(5, delays[pid].length)) + ' 毫秒' : '—';
    kv(kvb, [['拍', G.n], ['小格的木头', G.p[1].w], ['豆子的木头', G.p[2].w], ['小格按键到看见', avg(1)], ['豆子按键到看见', avg(2)]]);
    if (timer) raf = requestAnimationFrame(loop);
  }
  function start(){
    if (timer) return;
    reset(); t0 = performance.now(); delays = {1: [], 2: []};
    timer = setInterval(tick, 100); sb.textContent = '玩着呢（Esc 停）';
    say.innerHTML = '服务器每 100 毫秒走一拍。豆子的按键要先走 ' + lat[1] + ' 毫秒到服务器，画面再走 ' + lat[1] + ' 毫秒回来。';
    raf = requestAnimationFrame(loop);
  }
  function stop(msg){ if (timer) { clearInterval(timer); timer = null; } sb.textContent = '开始'; if (msg) say.innerHTML = msg + ' 小格 ' + G.p[1].w + ' 块，豆子 ' + G.p[2].w + ' 块。' + (G.log.length ? '（' + G.log.slice(-3).join('；') + '）' : ''); }
  const KEYS = {KeyW: [1, 'w'], KeyA: [1, 'a'], KeyS: [1, 's'], KeyD: [1, 'd'], KeyF: [1, 'f'], ArrowUp: [2, 'w'], ArrowLeft: [2, 'a'], ArrowDown: [2, 's'], ArrowRight: [2, 'd'], Enter: [2, 'f']};
  document.addEventListener('keydown', e => { if (!timer) return; if (e.key === 'Escape') return stop('停了。'); const m = KEYS[e.code]; if (!m || (e.target.closest && e.target.closest('input,textarea'))) return; e.preventDefault(); press(m[0], m[1]); });
  pad.innerHTML = [[1, '小格'], [2, '豆子']].map(([pid, n]) => '<span style="margin-right:12px"><b>' + n + '</b> ' + [['w', '↑'], ['a', '←'], ['s', '↓'], ['d', '→'], ['f', '砍']].map(([k, t]) => '<button class="btn" data-p="' + pid + '" data-k="' + k + '">' + t + '</button>').join('') + '</span>').join('');
  pad.addEventListener('click', e => { const b = e.target.closest('[data-k]'); if (b) press(+b.dataset.p, b.dataset.k); });
  sb.addEventListener('click', start);
  pb.addEventListener('click', () => { pred = !pred; delays = {1: [], 2: []}; pb.textContent = '预测：' + (pred ? '开' : '关'); pb.classList.toggle('on', pred); });
  $('[data-x="reset"]', fig).addEventListener('click', () => { stop(); reset(); render(boxA, 1, 0); render(boxB, 2, 0); say.innerHTML = '点“开始”。'; });
  slider('gmL', v => v + ' 毫秒（往返 ' + 2 * v + ' 毫秒）', v => { lat[1] = Math.max(1, v); });
  reset(); render(boxA, 1, 0); render(boxB, 2, 0); say.innerHTML = '点“开始”。两块屏幕都只画“收到的画面”：小格的几乎立刻更新，豆子的要晚一个往返。';
});
dev('#journeyFig', fig => {
  const list = $('.jList', fig), say = $('.say', fig);
  const LC = {应用: 'var(--main)', 运输: 'var(--l2)', 网络: 'var(--ter)', 链路: 'var(--gold)', 物理: 'var(--l3)'};
  const S = [
    ['应用', '浏览器拆开网址：协议 https、主机 www.island.test、端口 443、路径 /。', ['c23']],
    ['应用', '问 DNS：先查自己的缓存，没有就向本地服务器发查询（UDP 53）；本地服务器从根问到权威，拿到 10.0.0.10。', ['c22', 'c15']],
    ['网络', '要发一个 TCP 的 SYN。查本机转发表：10.0.0.10 不在自己的网里，交给网关（默认路由）。', ['c9']],
    ['网络', '网关的 MAC 地址是多少？查 ARP 缓存，没有就广播问一句。', ['c10']],
    ['链路', 'SYN 装进 IP 分组，IP 分组装进以太网帧（或 Wi-Fi 帧），帧尾带上 CRC。', ['c16', 'c8', 'c3', 'c4']],
    ['物理', '帧变成线上的电平或空中的电波：编码、调制，受带宽和噪声的上限管着。', ['c1', 'c2']],
    ['链路', '交换机按目的 MAC 地址把帧送出对的口；Wi-Fi 上大家先听后说、避免撞车。', ['c7', 'c6']],
    ['网络', '家里的路由器做 NAT：把私有地址和端口换成自己的公网地址和一个新端口。', ['c11']],
    ['网络', '一路上的路由器拆开旧信封、按最长前缀匹配查表、TTL 减一、套上新信封；这些表是 OSPF 和 BGP 商量出来的。', ['c9', 'c13', 'c14']],
    ['运输', '服务器回 SYN + ACK，小格回 ACK：连接建立。', ['c16']],
    ['应用', 'TLS 握手：交换公开数、查证书、算出会话密钥。', ['c26']],
    ['应用', '加密的 HTTP GET 发过去，服务器回 200 和网页。', ['c23']],
    ['运输', '网页比较大：TCP 一段一段送，丢了就重传；接收窗口和拥塞窗口管着快慢。', ['c17', 'c18', 'c19']],
    ['应用', '浏览器在同一条连接上接着取图片，页面画出来了。过一会儿没人用，四次挥手。', ['c23', 'c16']]
  ];
  let k = 0;
  const NAMES = {c1: '第一章', c2: '第二章', c3: '第三章', c4: '第四章', c6: '第六章', c7: '第七章', c8: '第八章', c9: '第九章', c10: '第十章', c11: '第十一章', c13: '第十三章', c14: '第十四章', c15: '第十五章', c16: '第十六章', c17: '第十七章', c18: '第十八章', c19: '第十九章', c22: '第二十二章', c23: '第二十三章', c26: '第二十六章'};
  function draw(){
    list.innerHTML = S.map((s, i) => '<div data-i="' + i + '" style="cursor:pointer;display:flex;gap:8px;align-items:flex-start;padding:6px 8px;margin:4px 0;border-radius:6px;background:var(--paper-2);border-left:6px solid ' + LC[s[0]] + ';' + (i < k ? '' : 'opacity:.35') + '"><b style="min-width:2.2em">' + (i + 1) + '</b><span style="flex:1"><b style="color:' + LC[s[0]] + '">' + s[0] + '层</b> ' + (i < k ? s[1] + ' <span style="font-size:13px">' + s[2].map(c => '<a href="' + href(c) + '">' + NAMES[c] + '</a>').join(' ') + '</span>' : '……') + '</span></div>').join('');
    say.innerHTML = k === S.length ? '十四步，五层都出场了。这一切通常不到一秒。' : '';
  }
  list.addEventListener('click', e => { if (e.target.closest('a')) return; const d = e.target.closest('[data-i]'); if (d) { k = Math.max(k, +d.dataset.i + 1); draw(); } });
  $('[data-x="next"]', fig).addEventListener('click', () => { k = Math.min(S.length, k + 1); draw(); });
  $('[data-x="all"]', fig).addEventListener('click', () => { k = S.length; draw(); });
  $('[data-x="reset"]', fig).addEventListener('click', () => { k = 0; draw(); });
  draw();
});
