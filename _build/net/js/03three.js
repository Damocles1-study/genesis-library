/* ---------- 第三部封面：分组到了，交给谁 ---------- */
dev('#portFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const APPS = [
    {n: '浏览器（第一个标签）', p: 'TCP 52100', k: 'tcp', port: 52100, peer: '203.0.113.5:443'},
    {n: '浏览器（第二个标签）', p: 'TCP 52101', k: 'tcp', port: 52101, peer: '203.0.113.5:443'},
    {n: '聊天服务器', p: 'TCP 5000（在听）', k: 'tcp', port: 5000, peer: null},
    {n: '游戏', p: 'UDP 25565', k: 'udp', port: 25565, peer: null}
  ];
  const PK = [
    {t: 'TCP', s: '203.0.113.5:443', d: 52101, a: 1, why: '两个标签连的是同一台服务器的同一个 443 端口，靠<b>本机这一头的端口号</b>区分：52101 是第二个标签。TCP 连接由四样东西认出来：源 IP、源端口、目的 IP、目的端口。'},
    {t: 'UDP', s: '198.51.100.7:25565', d: 25565, a: 3, why: 'UDP 25565：交给游戏。UDP 只看目的端口，谁发来的都交给同一个套接字。'},
    {t: 'TCP', s: '10.0.0.9:50311', d: 5000, a: 2, why: '有人来连 5000 号端口，这是一个新连接的 SYN：交给在 5000 号端口“听”着的聊天服务器，内核给它新开一个连接。'},
    {t: 'UDP', s: '10.0.0.9:50999', d: 9999, a: -1, why: '9999 号端口没人在听。UDP 的话，内核扔掉它并回一张 ICMP“端口不可达”（第十章）；要是 TCP，就回一个 RST（第十六章）。'},
    {t: 'TCP', s: '203.0.113.5:443', d: 52100, a: 0, why: '回到第一个标签。'},
    {t: 'TCP', s: '10.0.0.9:50311', d: 25565, a: -1, why: '这是 <b>TCP</b> 的 25565，游戏开的是 <b>UDP</b> 的 25565。TCP 和 UDP 的端口是两套号码，互不相干：没人在听，回 RST。'}
  ];
  let k = 0, score = 0, wrong = null;
  function draw(){
    let h = '<rect x="250" y="10" width="380" height="230" rx="10" fill="var(--card)" stroke="var(--ink-3)"/>' + txt(440, 30, '小格的电脑 10.0.0.2', {s: 13, w: true});
    APPS.forEach((a, i) => {
      const y = 46 + i * 48, hit = k < PK.length && wrong === i;
      h += '<g data-a="' + i + '" style="cursor:pointer"><rect x="270" y="' + y + '" width="340" height="38" rx="6" fill="' + (hit ? 'var(--red)' : a.k === 'udp' ? 'var(--ter)' : 'var(--main)') + '" opacity=".92"/>' + txt(285, y + 17, a.n, {a: 'start', s: 13, c: 'var(--paper)', halo: false, w: true}) + txt(285, y + 32, a.p + (a.peer ? ' ↔ ' + a.peer : ''), {a: 'start', s: 11, c: 'var(--paper)', halo: false, mono: true}) + '</g>';
    });
    if (k < PK.length) {
      const p = PK[k];
      h += '<rect x="10" y="90" width="220" height="64" rx="6" fill="var(--paper-2)" stroke="var(--ink-3)"/>' + txt(120, 110, '第 ' + (k + 1) + ' 个分组：' + p.t, {s: 13, w: true}) + txt(120, 128, '从 ' + p.s, {s: 11, mono: true}) + txt(120, 145, '到 10.0.0.2:' + p.d, {s: 11, mono: true});
      h += '<path d="M232 122H262" stroke="var(--ink-3)" stroke-width="2" marker-end="url(#pfA)"/><defs><marker id="pfA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ink-3)"/></marker></defs>';
    } else h += txt(120, 122, '全部交完了：' + score + ' / ' + PK.length, {s: 15, w: true});
    svg.innerHTML = h;
  }
  function pick(i){
    if (k >= PK.length) return;
    const p = PK[k];
    if (i === p.a) { score += wrong === null ? 1 : 0; say.innerHTML = '对。' + p.why; k++; wrong = null; }
    else { wrong = i < 0 ? null : i; say.innerHTML = '再想想：这是 <b>' + p.t + '</b>、目的端口 <b>' + p.d + '</b>' + (p.t === 'TCP' ? '，还要看它是从哪儿来的' : '') + '。'; }
    if (k >= PK.length) say.innerHTML += ' <br>这件“看端口交给程序”的事叫<b>分用</b>；反过来，好几个程序的数据从同一块网卡发出去，叫<b>复用</b>。';
    draw();
  }
  svg.addEventListener('click', e => { const g = e.target.closest('[data-a]'); if (g) pick(+g.dataset.a); });
  $('[data-x="none"]', fig).addEventListener('click', () => pick(-1));
  $('[data-x="reset"]', fig).addEventListener('click', () => { k = 0; score = 0; wrong = null; say.innerHTML = ''; draw(); });
  say.innerHTML = '先看第一个分组从哪儿来、到哪个端口。';
  draw();
});
