/* ---------- 第二十三章 ---------- */
dev('#urlFig', fig => {
  const inp = $('#urlIn'), kvb = $('.kv', fig), req = $('#urlReq'), say = $('.say', fig);
  function draw(){
    let u;
    try { u = new URL(inp.value.trim()); } catch (e) { kv(kvb, [['', '这不是一个完整的网址（要有 http:// 或 https:// 开头）']]); req.textContent = ''; say.innerHTML = ''; return; }
    const proto = u.protocol.replace(':', ''), def = {http: 80, https: 443, ftp: 21}[proto];
    const port = u.port || def, path = (u.pathname || '/') + u.search;
    kv(kvb, [['协议', proto], ['主机', u.hostname], ['端口', port + (u.port ? '' : '（没写，用默认的）')], ['路径', u.pathname || '/'], ['查询', u.search || '（没有）'], ['片段', u.hash || '（没有）']]);
    req.textContent = 'GET ' + path + ' HTTP/1.1\nHost: ' + u.host + '\n';
    say.innerHTML = '浏览器先用 DNS 把 <code>' + u.hostname + '</code> 换成地址，再连它的 ' + port + ' 号端口' + (proto === 'https' ? '，先做 TLS 握手（第二十六章）' : proto === 'http' ? '（不加密，路上的人能看到这几行字）' : '') + '，然后发上面这几行。' + (u.hash ? ' 注意 <code>' + u.hash + '</code> 没有发出去，它只告诉浏览器滚到页面的哪个位置。' : '');
  }
  inp.addEventListener('input', draw);
  draw();
});
dev('#httpFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let N = 10, R = 20, P = 5;
  function draw(){
    const batches = Math.ceil(N / P);
    const rows = [
      ['非持久，串行', Array.from({length: N + 1}, (_, i) => [['H', ''], ['Q', i ? '图 ' + i : 'HTML']]).flat()],
      ['非持久，' + P + ' 条并行', [['H', ''], ['Q', 'HTML']].concat(Array.from({length: batches}, (_, b) => { const k = Math.min(P, N - b * P); return [['H', '×' + k], ['Q', k + ' 张']]; }).flat())],
      ['持久，非流水线', [['H', ''], ['Q', 'HTML']].concat(Array.from({length: N}, (_, i) => ['Q', '图 ' + (i + 1)]))],
      ['持久，流水线', [['H', ''], ['Q', 'HTML'], ['Q', N + ' 张']]]
    ];
    const max = rows[0][1].length, X0 = 120, W = 640 - X0 - 10, u = W / max;
    let h = '';
    rows.forEach((r, i) => {
      const y = 18 + i * 50;
      h += txt(X0 - 8, y + 22, r[0], {a: 'end', s: 11, w: true});
      r[1].forEach((b, j) => { h += '<rect x="' + (X0 + j * u + 1) + '" y="' + (y + 6) + '" width="' + Math.max(1, u - 2) + '" height="26" rx="3" fill="' + (b[0] === 'H' ? 'var(--l2)' : 'var(--main)') + '"/>' + (u > 26 && b[1] ? txt(X0 + j * u + u / 2, y + 23, b[1], {s: 9, c: 'var(--paper)', halo: false}) : ''); });
      h += txt(X0 + r[1].length * u + 4, y + 23, r[1].length + ' RTT = ' + r[1].length * R + ' ms', {a: 'start', s: 10, c: 'var(--ink-2)'});
    });
    svg.innerHTML = h;
    say.innerHTML = '非持久串行 2(N+1) = ' + 2 * (N + 1) + ' 个往返；持久非流水线 N+2 = ' + (N + 2) + ' 个；流水线 3 个。往返时间越长，差别越大：' + R + ' ms 时，最快的比最慢的省了 ' + (2 * (N + 1) - 3) * R + ' ms。（这里没算 DNS、传输时间和慢开始。）';
  }
  slider('htN', v => v + ' 个', v => { N = v; draw(); });
  slider('htR', v => v + ' ms', v => { R = v; draw(); });
  slider('htP', v => v + ' 条', v => { P = v; draw(); });
});
