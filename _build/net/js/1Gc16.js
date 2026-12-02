/* ---------- 第十六章 ---------- */
dev('#hsFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const R = 1, L = 0;   // R：乙 → 甲；L：甲 → 乙
  const S = [
    [
      {d: R, f: 'SYN', n: 'seq=1000', a: ['SYN_SENT', 'SYN_RCVD'], s: '乙：“我想连你，我从 1000 号编起。”SYN 不带数据，却要用掉一个序号。'},
      {d: L, f: 'SYN+ACK', n: 'seq=6000 ack=1001', a: ['ESTABLISHED', 'SYN_RCVD'], s: '甲：“1000 收到，下一个要 1001；我从 6000 号编起。”乙收到它，就认为连上了。'},
      {d: R, f: 'ACK', n: 'seq=1001 ack=6001', a: ['ESTABLISHED', 'ESTABLISHED'], s: '乙：“6000 也收到，下一个要 6001。”甲收到第三次握手，也连上了。这一段不带数据，不用掉序号。'},
      {d: R, f: 'ACK 数据 27 字节', n: 'seq=1001 ack=6001', a: ['ESTABLISHED', 'ESTABLISHED'], s: '乙发“你好，甲！我是乙。”：9 个汉字和标点，UTF-8 里一共 27 个字节，占 1001～1027 号。'},
      {d: L, f: 'ACK', n: 'seq=6001 ack=1028', a: ['ESTABLISHED', 'ESTABLISHED'], s: '甲：“下一个要 1028。”甲没发过数据，它的序号还停在 6001。'},
      {d: R, f: 'FIN+ACK', n: 'seq=1028 ack=6001', a: ['FIN_WAIT_1', 'CLOSE_WAIT'], s: '乙：“我说完了。”FIN 也用掉一个序号（1028）。甲进入 CLOSE_WAIT：等自己的程序也说“关”。'},
      {d: L, f: 'ACK', n: 'seq=6001 ack=1029', a: ['FIN_WAIT_2', 'CLOSE_WAIT'], s: '甲：“知道了。”现在是<b>半关闭</b>：乙不再说话，甲还可以继续发。'},
      {d: L, f: 'FIN+ACK', n: 'seq=6001 ack=1029', a: ['TIME_WAIT', 'LAST_ACK'], s: '甲也说完了：“我也说完了。”'},
      {d: R, f: 'ACK', n: 'seq=1029 ack=6002', a: ['TIME_WAIT', 'CLOSED'], s: '乙：“知道了，拜拜。”甲收到就关了。乙进 TIME_WAIT，还要等两个 MSL。'},
      {d: -1, a: ['CLOSED', 'CLOSED'], s: '等了 2MSL，没有再收到甲的 FIN，乙也关了。整条连接一共走了 9 个报文段。'}
    ],
    [
      {d: R, f: 'SYN', n: 'seq=1000', a: ['SYN_SENT', 'SYN_RCVD'], s: '乙发 SYN，同时开始计时。'},
      {d: L, f: 'SYN+ACK', n: 'seq=6000 ack=1001', x: 1, a: ['SYN_SENT', 'SYN_RCVD'], s: '甲的 SYN + ACK 在路上丢了。乙什么也没收到，甲也不知道丢了。'},
      {d: R, f: 'SYN（重发）', n: 'seq=1000', a: ['SYN_SENT', 'SYN_RCVD'], s: '乙的计时器到点了：再发一遍 SYN，序号还是 1000（真实系统里每重发一次，等的时间翻倍）。'},
      {d: L, f: 'SYN+ACK（重发）', n: 'seq=6000 ack=1001', a: ['ESTABLISHED', 'SYN_RCVD'], s: '甲认出这是同一个连接的 SYN，把 SYN + ACK 再发一遍。'},
      {d: R, f: 'ACK', n: 'seq=1001 ack=6001', a: ['ESTABLISHED', 'ESTABLISHED'], s: '接通了，只是晚了一个超时时间。丢了一段并不要紧，要紧的是两边都有计时器、都会重发。'}
    ],
    [
      {d: R, f: 'FIN+ACK', n: 'seq=1028 ack=6001', a: ['FIN_WAIT_1', 'CLOSE_WAIT'], s: '（前面的握手和数据省略。）乙：“我说完了。”'},
      {d: L, f: 'ACK', n: 'seq=6001 ack=1029', a: ['FIN_WAIT_2', 'CLOSE_WAIT'], s: '甲：“知道了。”'},
      {d: L, f: 'FIN+ACK', n: 'seq=6001 ack=1029', a: ['TIME_WAIT', 'LAST_ACK'], s: '甲：“我也说完了。”甲开始计时，等最后的 ACK。'},
      {d: R, f: 'ACK', n: 'seq=1029 ack=6002', x: 1, a: ['TIME_WAIT', 'LAST_ACK'], s: '乙的“拜拜”丢了！要是乙这时已经走了……'},
      {d: L, f: 'FIN+ACK（重发）', n: 'seq=6001 ack=1029', a: ['TIME_WAIT', 'LAST_ACK'], s: '甲没等到 ACK，重发 FIN。'},
      {d: R, f: 'ACK（再回一次）', n: 'seq=1029 ack=6002', a: ['TIME_WAIT', 'CLOSED'], s: '幸好乙还在 TIME_WAIT，能再回一次 ACK，并把 2MSL 重新算起。甲这才关上。'},
      {d: -1, a: ['CLOSED', 'CLOSED'], s: '要是乙不等就直接关了，重发的 FIN 到来时，乙会回一个 RST，甲那边就会报“连接被重置”，而不是正常关闭。这就是 TIME_WAIT 的第一个用处。'}
    ],
    [
      {d: R, f: 'SYN', n: 'seq=1000（去 81 号端口）', a: ['SYN_SENT', 'CLOSED'], s: '乙去连甲的 81 号端口，那里没有程序在听。'},
      {d: L, f: 'RST+ACK', n: 'seq=0 ack=1001', a: ['CLOSED', 'CLOSED'], s: '甲的内核直接回 RST：“没有这个人。”乙的程序立刻得到“连接被拒绝”（主线输出里的 refused）。要是中间有防火墙把 SYN 悄悄扔了，乙就只能一遍遍重发 SYN，过很久才报“超时”。'}
    ]
  ];
  let sc = 0, k = 0;
  function draw(){
    const ev = S[sc], XL = 140, XR = 500, Y0 = 52, DY = 32;
    let st = sc === 2 ? ['ESTABLISHED', 'ESTABLISHED'] : ['CLOSED', 'LISTEN'];
    let h = txt(XL, 18, '乙 10.0.0.2', {s: 13, w: true}) + txt(XR, 18, '甲 10.0.0.1', {s: 13, w: true});
    h += '<path d="M' + XL + ' 26V392M' + XR + ' 26V392" stroke="var(--rule)" stroke-width="2"/>';
    h += txt(XL - 10, 40, st[0], {a: 'end', s: 10, mono: true, c: 'var(--ink-3)'}) + txt(XR + 10, 40, st[1], {a: 'start', s: 10, mono: true, c: 'var(--ink-3)'});
    h += '<defs><marker id="hsA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ink-2)"/></marker></defs>';
    ev.slice(0, k).forEach((e, i) => {
      const y = Y0 + i * DY;
      if (e.d >= 0) {
        const x1 = e.d === R ? XL : XR, x2 = e.d === R ? XR : XL, y2 = y + 22;
        const c = e.x ? 'var(--red)' : e.f.startsWith('RST') ? 'var(--gold)' : e.f.includes('SYN') ? 'var(--l2)' : e.f.includes('FIN') ? 'var(--main)' : 'var(--ter)';
        if (e.x) { const xm = (x1 + x2) / 2; h += '<path d="M' + x1 + ' ' + y + 'L' + xm + ' ' + (y + 11) + '" stroke="' + c + '" stroke-width="2.4" stroke-dasharray="5 3"/>' + txt(xm, y + 16, '✕ 丢了', {s: 12, c: 'var(--red)', w: true}); }
        else h += '<path d="M' + x1 + ' ' + y + 'L' + x2 + ' ' + y2 + '" stroke="' + c + '" stroke-width="2.4" marker-end="url(#hsA)"/>';
        h += txt((x1 + x2) / 2, y + (e.x ? 2 : 6), e.f + '  ' + e.n, {s: 11, mono: true, c: c, w: true});
      }
      h += txt(XL - 10, y + 24, e.a[0], {a: 'end', s: 10, mono: true, c: i === k - 1 ? 'var(--ink)' : 'var(--ink-3)'}) + txt(XR + 10, y + 24, e.a[1], {a: 'start', s: 10, mono: true, c: i === k - 1 ? 'var(--ink)' : 'var(--ink-3)'});
    });
    svg.innerHTML = h;
    say.innerHTML = k ? ev[k - 1].s : (sc === 2 ? '这个剧本从挥手开始。点“下一步”。' : '甲的程序已经在 80 号端口“听”着（LISTEN）。点“下一步”。');
  }
  $$('[data-s]', fig).forEach(b => b.addEventListener('click', () => { sc = +b.dataset.s; k = 0; $$('[data-s]', fig).forEach(x => x.classList.toggle('on', x === b)); draw(); }));
  $('[data-x="step"]', fig).addEventListener('click', () => { k = Math.min(S[sc].length, k + 1); draw(); });
  $('[data-x="reset"]', fig).addEventListener('click', () => { k = 0; draw(); });
  draw();
});
dev('#tcpHdrFig', fig => {
  const row = $('#thFlags'), box = $('#thBytes'), kvb = $('.kv', fig), say = $('.say', fig);
  const F = ['URG', 'ACK', 'PSH', 'RST', 'SYN', 'FIN'];
  let on = new Set(['SYN']);
  row.innerHTML = F.map(f => '<button class="btn" data-f="' + f + '">' + f + '</button>').join('');
  const MEAN = {'SYN': '第一次握手：客户发起连接。', 'ACK SYN': '第二次握手：服务器同意，同时确认对方的序号。', 'ACK': '最常见的一种：纯确认，或第三次握手。握手以后，每个报文段的 ACK 位都是 1。', 'ACK PSH': '带数据的报文段，请对方尽快交给应用。', 'ACK FIN': '挥手：我说完了（顺便确认对方）。', 'ACK FIN PSH': '最后一段数据和“我说完了”一起发。', 'RST': '重置：没有这个连接，或者出了错，立刻断开。', 'ACK RST': '重置，同时确认（对没人听的端口发来的 SYN，常这样回）。', 'ACK URG': '紧急数据。标准里有，今天几乎没有程序用。', 'ACK PSH URG': '紧急数据，也带 PSH。几乎见不到。', 'FIN': '正常的 TCP 里，FIN 总和 ACK 一起出现。只有 FIN 的报文段，多半是端口扫描器在试探。', 'FIN SYN': '不合法：又要建立又要结束。扫描器会故意发这种奇怪的组合，看对方怎么反应。', '': '一个旗子都没有：正常连接里不会出现（扫描器叫它 NULL 扫描）。'};
  function draw(){
    let b = 0; F.forEach((f, i) => { if (on.has(f)) b |= 1 << (5 - i); });
    const key = F.filter(f => on.has(f)).sort().join(' ');
    const ackn = on.has('ACK') ? 6001 : 0, seq = on.has('SYN') && !on.has('ACK') ? 1000 : on.has('SYN') ? 6000 : 1001;
    const H = [0xC3, 0x50, 0x00, 0x50, seq >>> 24, seq >> 16 & 255, seq >> 8 & 255, seq & 255, ackn >>> 24, ackn >> 16 & 255, ackn >> 8 & 255, ackn & 255, 0x50, b, 0xFF, 0xFF, -1, -1, 0, 0];
    box.innerHTML = H.map((x, i) => '<span title="' + (i < 2 ? '源端口' : i < 4 ? '目的端口' : i < 8 ? '序号' : i < 12 ? '确认号' : i === 12 ? '数据偏移' : i === 13 ? '控制位' : i < 16 ? '窗口' : i < 18 ? '校验和' : '紧急指针') + '" style="' + (i === 13 ? 'background:var(--main);color:var(--paper);border-color:var(--main)' : i === 12 ? 'background:var(--l2);color:var(--paper)' : '') + '">' + (x < 0 ? '··' : x.toString(16).toUpperCase().padStart(2, '0')) + '</span>').join('');
    kv(kvb, [['第 14 字节', '0x' + b.toString(16).toUpperCase().padStart(2, '0') + ' = ' + b.toString(2).padStart(6, '0') + '（URG ACK PSH RST SYN FIN）'], ['序号', seq], ['确认号', on.has('ACK') ? ackn : '0（ACK 没竖，不看它）'], ['首部长度', '5 × 4 = 20 字节']]);
    say.innerHTML = MEAN[key] || '这种组合在正常的连接里很少见。';
    $$('[data-f]', row).forEach(x => x.classList.toggle('on', on.has(x.dataset.f)));
  }
  row.addEventListener('click', e => { const t = e.target.closest('[data-f]'); if (!t) return; const f = t.dataset.f; on.has(f) ? on.delete(f) : on.add(f); draw(); });
  draw();
});
