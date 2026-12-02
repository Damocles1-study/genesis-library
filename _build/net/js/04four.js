/* ---------- 第四部封面：打开一个网页，背后有几段对话 ---------- */
dev('#pageFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const C = {dns: 'var(--gold)', tcp: 'var(--l2)', tls: 'var(--l3)', http: 'var(--main)'};
  const L = {dns: 'DNS', tcp: 'TCP', tls: 'TLS', http: 'HTTP'};
  // [协议, 从 0=小格 1=本地 DNS 2=服务器, 到, 文字, 端口, 说明]
  const M = [
    ['dns', 0, 1, 'www.island.test 的地址是？', 'UDP 53', '先要把名字换成 IP 地址：问本地 DNS 服务器（第二十二章）。它要是没记着，还会去问根、顶级、权威。'],
    ['dns', 1, 0, '10.0.0.10', 'UDP 53', '拿到地址了。这一来一回用的是 UDP：一问一答，不用握手。'],
    ['tcp', 0, 2, 'SYN', 'TCP 443', '向 10.0.0.10 的 443 号端口打电话：三次握手（第十六章）。'],
    ['tcp', 2, 0, 'SYN+ACK', 'TCP 443', ''],
    ['tcp', 0, 2, 'ACK', 'TCP 443', '接通了。到这里已经花了两个往返（一个给 DNS，一个给握手）。'],
    ['tls', 0, 2, 'ClientHello + 我的公开数', 'TCP 443', 'https 要先商量好密钥（第二十六章）：小格送出自己的那一半。'],
    ['tls', 2, 0, 'ServerHello + 证书 + 签名 + 完成', 'TCP 443', '服务器送回它的那一半、它的证书，并签名证明证书是自己的。'],
    ['tls', 0, 2, '完成 + 加密的 GET /', 'TCP 443', '小格查过证书，算出密钥，马上就把加了密的请求发出去（TLS 1.3 只要一个往返）。'],
    ['http', 2, 0, '加密的 200 OK + 网页', 'TCP 443', '网页到了（第二十三章）。浏览器发现网页里还有三张图……'],
    ['http', 0, 2, 'GET 三张图（同一条连接）', 'TCP 443', '持久连接：不用重新握手，直接在同一条连接里接着要。'],
    ['http', 2, 0, '三张图', 'TCP 443', '页面画出来了。从按下回车到这里：DNS 1 个往返 + TCP 1 个 + TLS 1 个 + 网页 1 个 + 图片 1 个，一共约 5 个往返。']
  ];
  const X = [80, 320, 560], N = ['小格的浏览器', '本地 DNS', 'www.island.test'];
  let k = 0;
  function draw(){
    let h = '<defs><marker id="pgA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ink-2)"/></marker></defs>';
    X.forEach((x, i) => { h += txt(x, 18, N[i], {s: 12, w: true}) + '<path d="M' + x + ' 28V392" stroke="var(--rule)" stroke-width="2"/>'; });
    M.slice(0, k).forEach((m, i) => {
      const y = 44 + i * 32, x1 = X[m[1]], x2 = X[m[2]], c = C[m[0]];
      h += '<path d="M' + x1 + ' ' + y + 'L' + x2 + ' ' + (y + 16) + '" stroke="' + c + '" stroke-width="2.4" marker-end="url(#pgA)"/>';
      h += txt((x1 + x2) / 2, y + 4, m[3], {s: 11, c: c, w: true});
      h += txt(626, y + 12, L[m[0]], {a: 'end', s: 10, c: c, w: true});
    });
    svg.innerHTML = h;
    const n = M.slice(0, k);
    say.innerHTML = k ? (M[k - 1][5] || '') + ' <span style="color:var(--ink-3)">（第 ' + k + ' 条：' + M[k - 1][4] + '）</span>' + (k === M.length ? '<br>一共 ' + M.length + ' 条消息里，DNS ' + n.filter(m => m[0] === 'dns').length + ' 条走 UDP，其余都走 TCP。网页再大一些、图片再多一些，后面的往返会被拥塞窗口（第十九章）拉长。' : '') : '点“下一条”。';
  }
  $('[data-x="step"]', fig).addEventListener('click', () => { k = Math.min(M.length, k + 1); draw(); });
  $('[data-x="all"]', fig).addEventListener('click', () => { k = M.length; draw(); });
  $('[data-x="reset"]', fig).addEventListener('click', () => { k = 0; draw(); });
  draw();
});
