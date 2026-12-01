/* ---------- 封面：一句话，套了几层 ----------
   字节数按真实协议的最小首部算：TCP 20、IPv4 20、以太网 14 + 尾部 CRC 4，物理层再加 8 字节前导码。 */
dev('#coverFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const MSG = '一起挖矿吗', DATA = new TextEncoder().encode(MSG).length;
  const L = [
    {n: '应用层', h: 0, t: 0, c: 'var(--l1)', part: 4, w: '聊天程序把这句话交下来。它只管“说什么”，不管怎么送。', tag: '数据'},
    {n: '运输层', h: 20, t: 0, c: 'var(--l2)', part: 3, w: '套上 TCP 首部（20 字节）：两头的端口号（交给哪个程序）、第几个字节、确认到哪儿。', tag: 'TCP 首部'},
    {n: '网络层', h: 20, t: 0, c: 'var(--ter)', part: 2, w: '套上 IP 首部（20 字节）：从哪台电脑来、到哪台电脑去、最多再转几站（TTL）。', tag: 'IP 首部'},
    {n: '链路层', h: 14, t: 4, c: 'var(--main)', part: 1, w: '套上以太网首部（14 字节：下一站和这一站的网卡地址、里面装的是什么）和尾部 CRC（4 字节，检查有没有出错）。', tag: '以太网'},
    {n: '物理层', h: 8, t: 0, c: 'var(--l3)', part: 1, w: '前面加 8 字节前导码（让对方对好表），然后一位一位变成线上的电压。', tag: '前导码'}
  ];
  let k = 0;
  const bytesAt = i => DATA + L.slice(1, i + 1).reduce((s, x) => s + x.h + x.t, 0);
  function draw(){
    const total = bytesAt(4), X0 = 70, Wd = 560, sc = Wd / total;
    let h = '';
    for (let i = 0; i <= k; i++) {
      const y = 14 + i * 54, len = bytesAt(i), x0 = X0 + (Wd - len * sc) / 2;
      h += txt(X0 - 8, y + 22, L[i].n, {a: 'end', s: 12, w: true});
      let x = x0;
      for (let j = i; j >= 1; j--) { const w = L[j].h * sc; h += '<rect x="' + x.toFixed(1) + '" y="' + y + '" width="' + w.toFixed(1) + '" height="32" fill="' + L[j].c + '" stroke="var(--card)"/>'; if (w > 26) h += txt(x + w / 2, y + 20, L[j].h, {s: 11, c: 'var(--paper)', halo: false}); x += w; }
      const dw = DATA * sc;
      h += '<rect x="' + x.toFixed(1) + '" y="' + y + '" width="' + dw.toFixed(1) + '" height="32" fill="var(--l1)" stroke="var(--card)"/>' + txt(x + dw / 2, y + 20, i === 4 ? '……' : MSG, {s: 12, c: 'var(--paper)', halo: false});
      x += dw;
      for (let j = 1; j <= i; j++) if (L[j].t) { const w = L[j].t * sc; h += '<rect x="' + x.toFixed(1) + '" y="' + y + '" width="' + w.toFixed(1) + '" height="32" fill="' + L[j].c + '" stroke="var(--card)"/>'; x += w; }
      h += txt(x + 6, y + 21, len + ' 字节', {a: 'start', s: 11, c: 'var(--ink-3)'});
      if (i === 4) {
        let p = 'M' + x0.toFixed(1) + ' ' + (y + 46);
        for (let b = 0; b < 64; b++) { const v = ((b * 37) >> 2) & 1; p += 'H' + (x0 + b * (len * sc) / 64).toFixed(1) + 'V' + (y + (v ? 38 : 50)); }
        h += '<path d="' + p + '" fill="none" stroke="var(--l3)" stroke-width="1.4"/>';
      }
    }
    svg.innerHTML = h;
    const over = bytesAt(k) - DATA;
    kv(kvb, [['现在在', L[k].n], ['一共', bytesAt(k) + ' 字节'], ['话本身', DATA + ' 字节'], ['首部和尾部', over + ' 字节（' + (bytesAt(k) ? Math.round(over / bytesAt(k) * 100) : 0) + '%）']]);
    say.innerHTML = L[k].w + ' 这一层在<a href="' + PURL[L[k].part] + '">第' + CN[L[k].part - 1] + '部 · ' + PARTS[L[k].part - 1].k + '</a>。' + (k === 4 ? ' 在 100 Mbps 的网线上，这 ' + bytesAt(4) * 8 + ' 位要 ' + (bytesAt(4) * 8 / 100).toFixed(2) + ' 微秒才发完；对方收到以后，从下往上一层一层拆开。' : '');
  }
  $('[data-x="down"]', fig).addEventListener('click', () => { k = Math.min(4, k + 1); draw(); });
  $('[data-x="up"]', fig).addEventListener('click', () => { k = Math.max(0, k - 1); draw(); });
  $('[data-x="reset"]', fig).addEventListener('click', () => { k = 0; draw(); });
  svg.addEventListener('click', e => { const r = svg.getBoundingClientRect(), y = (e.clientY - r.top) / r.height * 300, i = Math.floor((y - 14) / 54); if (i >= 0 && i <= k) { say.innerHTML = '<b>' + L[i].n + '</b>：' + L[i].w + ' 在<a href="' + PURL[L[i].part] + '">第' + CN[L[i].part - 1] + '部</a>。'; } });
  draw();
});
