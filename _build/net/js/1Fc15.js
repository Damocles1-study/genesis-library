/* ---------- 第十五章 ---------- */
dev('#udpLossFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let L = 10, J = 1;
  function go(){
    const got = [];
    for (let i = 0; i < 20; i++) { if (Math.random() * 100 < L) continue; got.push({i, t: i + J * 2.2 * Math.random()}); }
    got.sort((a, b) => a.t - b.t);
    const lost = 20 - got.length; let swaps = 0; for (let k = 1; k < got.length; k++) if (got[k].i < got[k - 1].i) swaps++;
    let h = txt(10, 22, '小格发出：', {a: 'start', s: 12, c: 'var(--ink-3)'}) + txt(10, 102, '豆子收到：', {a: 'start', s: 12, c: 'var(--ink-3)'});
    const ok = new Set(got.map(g => g.i));
    for (let i = 0; i < 20; i++) { const x = 20 + i * 30; h += '<rect x="' + x + '" y="30" width="26" height="26" rx="3" fill="' + (ok.has(i) ? 'var(--ter)' : 'var(--red)') + '"/>' + txt(x + 13, 48, i, {s: 12, c: 'var(--paper)', halo: false}); if (!ok.has(i)) h += txt(x + 13, 72, '丢', {s: 11, c: 'var(--red)'}); }
    got.forEach((g, k) => { const x = 20 + k * 30, bad = k > 0 && g.i < got[k - 1].i; h += '<rect x="' + x + '" y="110" width="26" height="26" rx="3" fill="' + (bad ? 'var(--gold)' : 'var(--ter)') + '"/>' + txt(x + 13, 128, g.i, {s: 12, c: 'var(--paper)', halo: false}); });
    svg.innerHTML = h;
    say.innerHTML = '豆子收到 <b>' + got.length + '</b> 条，丢了 ' + lost + ' 条' + (swaps ? '，有 ' + swaps + ' 处先后颠倒了（黄色）' : '，先后没乱') + '。UDP 什么都不告诉豆子：哪条丢了、为什么乱了，要靠程序自己看编号去发现。' + (L === 0 && J === 0 ? ' 现在路上又不丢又不乱：在家里的局域网里，UDP 多数时候就是这样。' : '');
  }
  $('[data-x="go"]', fig).addEventListener('click', go);
  slider('ulL', v => v + '%', v => { L = v; });
  slider('ulJ', v => ['一样快', '有一点快慢', '快慢差得多', '非常乱'][v], v => { J = v; });
  go();
});
dev('#udpHdrFig', fig => {
  const box = $('#uhBytes'), kvb = $('.kv', fig), say = $('.say', fig), inp = $('#uhD'), psb = $('[data-x="ps"]', fig);
  let PS = false;
  const hx = b => b.toString(16).padStart(2, '0');
  function draw(){
    const d = Array.from(new TextEncoder().encode(inp.value)), len = 8 + d.length;
    const pseudo = [10, 0, 0, 2, 10, 0, 0, 1, 0, 17, len >> 8, len & 255];
    const u = [0xc0, 0x01, 0x00, 0x07, len >> 8, len & 255, 0, 0].concat(d);
    const all = pseudo.concat(u); if (all.length % 2) all.push(0);
    let c = cksum16(all); if (c === 0) c = 0xFFFF;
    u[6] = c >> 8; u[7] = c & 255;
    const sp = (b, st, t) => '<span title="' + t + '" style="' + st + '">' + hx(b) + '</span>';
    let h = '';
    if (PS) pseudo.forEach((b, i) => { h += sp(b, 'border-style:dashed;opacity:.75', i < 4 ? '伪首部：源 IP' : i < 8 ? '伪首部：目的 IP' : i === 8 ? '伪首部：0' : i === 9 ? '伪首部：协议 17' : '伪首部：UDP 长度'); });
    u.forEach((b, i) => { const st = i < 2 ? 'background:var(--l2);color:var(--paper)' : i < 4 ? 'background:var(--l3);color:var(--paper)' : i < 6 ? 'background:var(--l1);color:var(--paper)' : i < 8 ? 'background:var(--main);color:var(--paper)' : ''; h += sp(b, st, i < 2 ? '源端口' : i < 4 ? '目的端口' : i < 6 ? '长度' : i < 8 ? '校验和' : '数据'); });
    if (PS && (pseudo.length + u.length) % 2) h += sp(0, 'border-style:dashed;opacity:.75', '补的 0');
    box.innerHTML = h;
    kv(kvb, [['源端口', 49153], ['目的端口', 7], ['长度', len + ' 字节（首部 8 + 数据 ' + d.length + '）'], ['校验和', '0x' + c.toString(16).toUpperCase().padStart(4, '0')]]);
    say.innerHTML = PS ? '虚线框是<b>伪首部</b>：10.0.0.2、10.0.0.1、00、17（0x11）、长度。它只拿来算校验和，不发出去' + ((pseudo.length + u.length) % 2 ? '；字节数是奇数，末尾临时补一个 00' : '') + '。' : (d.length > inp.value.length ? '汉字在 UTF-8 里一个占 3 个字节，所以数据比字数长。' : '蓝、紫、绿、紫红四格各 2 个字节，就是 UDP 的全部首部。');
    psb.classList.toggle('on', PS);
  }
  inp.addEventListener('input', draw);
  psb.addEventListener('click', () => { PS = !PS; draw(); });
  draw();
});
