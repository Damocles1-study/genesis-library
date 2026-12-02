/* ---------- 第二十章 ---------- */
dev('#sockFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const SV = ["s = socket.socket()", "s.bind(('10.0.0.1', 5000))", "s.listen()", "c, addr = s.accept()", "data = c.recv(1024)", "c.sendall(b'echo ' + data)", "data = c.recv(1024)", "c.close()"];
  const CL = ["s = socket.socket()", "s.connect(('10.0.0.1', 5000))", "s.sendall(b'hi')", "r = s.recv(1024)", "s.close()"];
  const SC = [
    [
      {s: 0, ss: '有了一部电话', say: '服务器向内核要了一个套接字。这时它还没有号码，也不会接任何东西。'},
      {s: 1, ss: '号码 10.0.0.1:5000', say: 'bind：占住 5000 号端口。别的程序再想占它，会报 Address already in use。'},
      {s: 2, ss: 'LISTEN', say: 'listen：从现在起，内核会替它完成别人发来的三次握手。'},
      {s: 3, ss: 'accept：<b>卡住，等人来</b>', sb: 1, say: 'accept 没有新连接可拿，程序就停在这一行（阻塞），什么也不干。'},
      {c: 0, cs: '有了一部电话', say: '客户也要了一个套接字。它不 bind，内核会随手给它一个临时端口。'},
      {c: 1, cs: 'ESTABLISHED（端口 50123）', ss: 'accept 返回：新套接字 c', pk: [['r', 'SYN'], ['l', 'SYN+ACK'], ['r', 'ACK']], say: 'connect 这一句里，内核发出 SYN、收到 SYN + ACK、回 ACK：三次握手。服务器的 accept 醒过来，返回一个<b>新的</b>套接字 c 和对方地址 (10.0.0.2, 50123)。原来的 s 还在听。'},
      {s: 4, ss: 'recv：<b>卡住，等数据</b>', sb: 1, say: '服务器想读，可是客户还没说话：recv 也停下来等。'},
      {c: 2, cs: '发了 hi', ss: "recv 返回 b'hi'", pk: [['r', "数据 'hi'"]], say: "客户 sendall 把 2 个字节交给内核，内核发出去。服务器的 recv 醒过来，拿到 b'hi'。"},
      {c: 3, cs: 'recv：<b>卡住，等回音</b>', cb: 1, say: '客户等回音。'},
      {s: 5, ss: '回了 echo hi', cs: "recv 返回 b'echo hi'", pk: [['l', "数据 'echo hi'"]], say: '服务器照着说回去，客户的 recv 醒过来。'},
      {c: 4, cs: 'FIN_WAIT_2 → TIME_WAIT', pk: [['r', 'FIN'], ['l', 'ACK']], say: '客户 close：内核发 FIN。（前两次挥手。）'},
      {s: 6, ss: "recv 返回 b''", say: "服务器又 recv，马上返回空的 b''：对方挂了。程序据此跳出循环。"},
      {s: 7, ss: 'CLOSED', pk: [['l', 'FIN'], ['r', 'ACK']], say: '服务器也 close：后两次挥手。客户那边进 TIME_WAIT 等一会儿。'}
    ],
    [
      {c: 0, cs: '有了一部电话', say: '这回服务器的程序还没运行，10.0.0.1 上没有谁在 5000 号端口听。'},
      {c: 1, cs: '<b style="color:var(--red)">ConnectionRefusedError</b>', pk: [['r', 'SYN'], ['l', 'RST']], say: '客户的 SYN 到了甲，甲的内核发现没人在听，回 RST。connect 马上失败，Python 抛出 ConnectionRefusedError（C 里是 ECONNREFUSED）。'}
    ]
  ];
  let sc = 0, k = 0;
  function draw(){
    let si = -1, ci = -1, ss = sc ? '（没运行）' : '还没开始', cs = '还没开始', sb = 0, cb = 0; const pks = [];
    SC[sc].slice(0, k).forEach((e, i) => { if (e.s != null) si = e.s; if (e.c != null) ci = e.c; if (e.ss) ss = e.ss; if (e.cs) cs = e.cs; if (e.pk) e.pk.forEach(p => pks.push(p)); if (e.sb) sb = 1; else if (e.ss) sb = 0; if (e.cb) cb = 1; else if (e.cs) cb = 0; });
    let h = txt(115, 18, '服务器 10.0.0.1', {s: 13, w: true}) + txt(525, 18, '客户 10.0.0.2', {s: 13, w: true});
    const code = (L, x, cur, blocked) => L.map((l, i) => '<rect x="' + (x - 4) + '" y="' + (30 + i * 24) + '" width="222" height="21" rx="3" fill="' + (i === cur ? (blocked ? 'var(--gold)' : 'var(--main)') : 'var(--paper-2)') + '" opacity="' + (i === cur ? 1 : 0.6) + '"/>' + txt(x, 45 + i * 24, l.replace(/</g, '&lt;'), {a: 'start', s: 10, mono: true, c: i === cur ? 'var(--paper)' : 'var(--ink-2)', halo: false})).join('');
    if (!sc) h += code(SV, 10, si, sb);
    h += code(CL, 418, ci, cb);
    h += txt(115, 240, ss, {s: 11, c: 'var(--ink-2)'}) + txt(525, 160, cs, {s: 11, c: 'var(--ink-2)'});
    h += '<defs><marker id="skA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ter)"/></marker></defs>';
    pks.slice(-10).forEach((p, i) => { const y = 36 + i * 28, x1 = p[0] === 'r' ? 400 : 240, x2 = p[0] === 'r' ? 240 : 400; h += '<path d="M' + x1 + ' ' + y + 'L' + x2 + ' ' + (y + 14) + '" stroke="var(--ter)" stroke-width="2" marker-end="url(#skA)"/>' + txt(320, y + 2, p[1], {s: 10, mono: true, c: 'var(--ter)'}); });
    h += txt(320, 320, '中间：网上走过的报文段（← 发给服务器，→ 发给客户）', {s: 10, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    say.innerHTML = k ? SC[sc][k - 1].say : '点“下一步”。黄色的行表示程序停在那里等（阻塞）。';
  }
  $$('[data-s]', fig).forEach(b => b.addEventListener('click', () => { sc = +b.dataset.s; k = 0; $$('[data-s]', fig).forEach(x => x.classList.toggle('on', x === b)); draw(); }));
  $('[data-x="step"]', fig).addEventListener('click', () => { k = Math.min(SC[sc].length, k + 1); draw(); });
  $('[data-x="reset"]', fig).addEventListener('click', () => { k = 0; draw(); });
  draw();
});
dev('#blockFig', fig => {
  const box = $('.qz', fig), say = $('.say', fig);
  const Q = [
    ['服务器调用 <code>accept()</code>，还没有人来连。', 1, '没有已完成握手的连接可拿，accept 一直等。'],
    ['服务器调用 <code>accept()</code>，已经有一个客户完成了握手、在队列里等着。', 0, '握手是内核做的，连接早就在已完成队列里了，accept 直接拿走。'],
    ['<code>recv(1024)</code>，接收缓存里已经有 10 个字节。', 0, '马上返回这 10 个字节，不会等凑够 1024。'],
    ['<code>recv(1024)</code>，对方什么也没发，连接好好的。', 1, '没有数据也没有 FIN，就一直等。'],
    ['<code>recv(1024)</code>，对方已经 close 了。', 0, "马上返回 0 字节（Python 是 b''），表示不会再有数据。"],
    ['<code>sendall</code> 一大块数据，对方的窗口是 0，本机的发送缓存也满了。', 1, '内核放不下了，send 等到对方窗口打开、缓存腾出地方。流量控制就是这样一路“压”回程序的。'],
    ['UDP 的 <code>sendto</code> 发一个小数据报，对方那台机器根本不存在。', 0, 'UDP 不握手、不等确认，交给内核就返回。'],
    ['<code>connect</code> 去一个被防火墙悄悄丢包的地址。', 1, '收不到 SYN + ACK 也收不到 RST，内核一遍遍重发 SYN，等很久（常见几十秒）才报超时。']
  ];
  const ans = Q.map(() => null);
  function draw(){
    box.innerHTML = Q.map((q, i) => '<div style="display:flex;flex-wrap:wrap;align-items:center;gap:6px;padding:6px 0;border-bottom:1px solid var(--rule)"><span style="flex:1 1 260px">' + (i + 1) + '. ' + q[0] + '</span>' + ['马上返回', '会卡住'].map((t, j) => '<button class="btn' + (ans[i] === j ? ' on' : '') + '" data-q="' + i + '" data-j="' + j + '"' + (ans[i] != null && j === q[1] ? ' style="border-color:var(--ter)"' : '') + '>' + t + '</button>').join('') + (ans[i] == null ? '' : '<b style="color:' + (ans[i] === q[1] ? 'var(--ter)' : 'var(--red)') + '">' + (ans[i] === q[1] ? '对' : '不对') + '</b>') + '</div>').join('');
    const n = ans.filter(a => a != null).length, ok = ans.filter((a, i) => a === Q[i][1]).length;
    if (n === Q.length) say.innerHTML += '<br><b>全部做完：对了 ' + ok + ' / ' + Q.length + '。</b>';
  }
  box.addEventListener('click', e => { const b = e.target.closest('[data-q]'); if (!b) return; const i = +b.dataset.q; ans[i] = +b.dataset.j; say.innerHTML = (ans[i] === Q[i][1] ? '对。' : '不对：' + (Q[i][1] ? '会卡住。' : '马上返回。')) + Q[i][2]; draw(); });
  draw();
});
