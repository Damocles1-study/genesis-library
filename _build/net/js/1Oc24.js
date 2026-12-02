/* ---------- 第二十四章 ---------- */
dev('#mailFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig), wb = $('[data-x="web"]', fig), ib = $('[data-x="imap"]', fig);
  let web = false, imap = false, k = 0;
  const X = [55, 210, 380, 560];
  function seg(){
    return [
      [0, 1, web ? 'HTTPS' : 'SMTP', web ? 'TCP 443' : 'TCP 587', web ? '小格在浏览器里写信、点“发送”：浏览器把信用 HTTPS 交给网页邮箱的服务器。' : '小格的邮件程序把信用 SMTP 交给自己的邮局 mail.sky.test（提交邮件常用 587 端口）。'],
      [1, 2, 'SMTP', 'TCP 25', 'mail.sky.test 查 DNS：island.test 的 MX 是 mail.island.test，地址 10.0.0.11。然后用 SMTP 把信送过去，放进 doudou 的信箱。服务器之间永远是 SMTP。'],
      [2, 3, imap ? 'IMAP' : 'POP3', imap ? 'TCP 143' : 'TCP 110', imap ? '豆子的邮件程序用 IMAP 看信：信留在服务器上，手机和电脑看到的一样。' : '豆子的邮件程序用 POP3 把信取回自己的电脑（主线里取完还 DELE 删掉了服务器上的那份）。']
    ];
  }
  function draw(){
    const N = ['小格', 'mail.sky.test', 'mail.island.test', '豆子'];
    let h = '<defs><marker id="mlA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ink-2)"/></marker></defs>';
    X.forEach((x, i) => { h += '<rect x="' + (x - 52) + '" y="70" width="104" height="40" rx="7" fill="' + (i === 0 || i === 3 ? 'var(--l2)' : 'var(--main)') + '"/>' + txt(x, 95, N[i], {s: 12, c: 'var(--paper)', halo: false, w: true}); });
    h += txt(X[1], 130, '小格的邮局', {s: 10, c: 'var(--ink-3)'}) + txt(X[2], 130, '豆子的邮局', {s: 10, c: 'var(--ink-3)'});
    seg().slice(0, k).forEach(s => {
      const x1 = X[s[0]] + 52, x2 = X[s[1]] - 52, dir = s[2] === 'POP3' || s[2] === 'IMAP';
      h += '<path d="M' + x1 + ' 90L' + (x2 - 4) + ' 90" stroke="var(--ter)" stroke-width="3" marker-end="url(#mlA)"/>' + txt((x1 + x2) / 2, 60, s[2], {s: 13, c: 'var(--ter)', w: true}) + txt((x1 + x2) / 2, 150, s[3], {s: 10, mono: true, c: 'var(--ink-3)'}) + txt((x1 + x2) / 2, 166, dir ? '拉（豆子去取）' : '推（送过去）', {s: 10, c: 'var(--ink-3)'});
    });
    if (k >= 2) h += txt(X[2] - 20, 190, '……2 段里：先查 DNS 的 MX 记录', {s: 10, c: 'var(--gold)'});
    svg.innerHTML = h;
    say.innerHTML = k ? seg()[k - 1][4] : '点“下一段”。';
    wb.classList.toggle('on', web); ib.classList.toggle('on', imap);
  }
  $('[data-x="step"]', fig).addEventListener('click', () => { k = Math.min(3, k + 1); draw(); });
  $('[data-x="reset"]', fig).addEventListener('click', () => { k = 0; draw(); });
  wb.addEventListener('click', () => { web = !web; draw(); });
  ib.addEventListener('click', () => { imap = !imap; draw(); });
  draw();
});
dev('#b64Fig', fig => {
  const inp = $('#b64In'), box = $('#b64Box'), kvb = $('.kv', fig), say = $('.say', fig);
  const AL = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  function draw(){
    const b = Array.from(new TextEncoder().encode(inp.value));
    let html = '', out = '';
    for (let i = 0; i < b.length; i += 3) {
      const g = b.slice(i, i + 3), bits = g.map(x => x.toString(2).padStart(8, '0')).join('').padEnd(Math.ceil(g.length * 8 / 6) * 6, '0');
      const six = bits.match(/.{6}/g), chars = six.map(s => AL[parseInt(s, 2)]).concat(Array(3 - g.length).fill('='));
      out += chars.join('');
      html += '<div style="display:inline-block;margin:4px 10px 4px 0;vertical-align:top;font-family:IBM Plex Mono,monospace;font-size:12px"><div>' + g.map(x => '<span style="background:var(--l2);color:var(--paper);padding:0 3px;margin-right:2px;border-radius:2px">' + x.toString(16).padStart(2, '0') + '</span>').join('') + '</div><div style="color:var(--ink-3)">' + six.join(' ') + '</div><div style="font-size:15px"><b>' + chars.map(c => c === '=' ? '<span style="color:var(--red)">=</span>' : c).join(' ') + '</b></div></div>';
    }
    box.innerHTML = html || '<span style="color:var(--ink-3)">（输入点什么）</span>';
    kv(kvb, [['字节', b.length], ['base64', out || '—'], ['长度', out.length + ' = 4 × ⌈' + b.length + ' / 3⌉']]);
    say.innerHTML = b.length % 3 ? '最后一组只有 ' + (b.length % 3) + ' 个字节，补 0 凑满 6 位，末尾加 ' + (3 - b.length % 3) + ' 个“=”。' : '字节数正好是 3 的倍数，没有“=”。' + (b.length > inp.value.length ? ' 汉字在 UTF-8 里一个占 3 个字节。' : '');
  }
  inp.addEventListener('input', draw);
  draw();
});
