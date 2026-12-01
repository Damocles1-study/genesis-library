/* ---------- 第八章 ---------- */
/* 互联网校验和（和主线第 4 步一样） */
function cksum16(bytes){ let s = 0; for (let i = 0; i < bytes.length; i += 2) { s += (bytes[i] << 8) | (bytes[i + 1] || 0); s = (s & 0xFFFF) + (s >>> 16); } return (~s) & 0xFFFF; }
dev('#fragFig', fig => {
  const svg = $('svg', fig), tab = $('.mtab', fig), say = $('.say', fig), dfb = $('[data-x="df"]', fig);
  let L = 4000, M = 1500, DF = false;
  function draw(){
    const data = L - 20, room = Math.floor((M - 20) / 8) * 8, X0 = 20, W = 600, sc = W / L;
    let h = '<rect x="' + X0 + '" y="14" width="' + (20 * sc).toFixed(1) + '" height="26" fill="var(--ter)"/><rect x="' + (X0 + 20 * sc).toFixed(1) + '" y="14" width="' + (data * sc).toFixed(1) + '" height="26" fill="var(--l1)"/>' + txt(X0, 56, '原来的分组：首部 20 + 数据 ' + data + ' 字节', {a: 'start', s: 11, c: 'var(--ink-3)'});
    let rows = '<tr><th>第几片</th><th>总长</th><th>数据</th><th>片偏移</th><th>MF</th></tr>';
    if (L <= M) { say.innerHTML = '分组不比 MTU 大，不用切。'; rows += '<tr><td>1</td><td>' + L + '</td><td>' + data + '</td><td>0</td><td>0</td></tr>'; }
    else if (DF) { say.innerHTML = '<b style="color:var(--red)">设了“不许分片”，路由器只能扔掉它</b>，并回一个 ICMP“需要分片，下一段 MTU 是 ' + M + '”。源主机收到后把包改小：这就是第三层讲的路径 MTU 发现。'; }
    else {
      const n = Math.ceil(data / room);
      for (let i = 0; i < n; i++) {
        const d = Math.min(room, data - i * room), x = X0 + (i * (room + 20) + i * 6) * sc * L / (L + n * 26);
        const w1 = 20 * sc, w2 = d * sc;
        h += '<rect x="' + (X0 + i * (W / n)).toFixed(1) + '" y="76" width="' + Math.max(2, w1).toFixed(1) + '" height="26" fill="var(--ter)"/><rect x="' + (X0 + i * (W / n) + w1).toFixed(1) + '" y="76" width="' + Math.max(2, Math.min(W / n - w1 - 4, w2)).toFixed(1) + '" height="26" fill="var(--l1)"/>';
        rows += '<tr><td>' + (i + 1) + '</td><td>' + (d + 20) + '</td><td>' + d + '</td><td>' + (i * room / 8) + '</td><td>' + (i < n - 1 ? 1 : 0) + '</td></tr>';
      }
      h += txt(X0, 122, '切成 ' + n + ' 片，每片都有自己的 20 字节首部', {a: 'start', s: 11, c: 'var(--ink-3)'});
      const over = n * 20 - 20;
      say.innerHTML = '每片最多装 ' + (M - 20) + ' 字节，往下取到 8 的倍数是 <b>' + room + '</b>。一共 ' + n + ' 片，多出了 ' + over + ' 字节的首部。' + ((M - 20) % 8 ? ' 注意 ' + (M - 20) + ' 不是 8 的倍数，所以每片少装了 ' + ((M - 20) % 8) + ' 字节。' : '') + ' 丢掉任何一片，整个分组都没用了。';
    }
    svg.innerHTML = h; tab.innerHTML = rows;
    dfb.classList.toggle('on', DF);
  }
  dfb.addEventListener('click', () => { DF = !DF; draw(); });
  slider('ffL', v => v + ' 字节', v => { L = v; draw(); });
  slider('ffM', v => v + ' 字节', v => { M = v; draw(); });
});
dev('#hdrFig', fig => {
  const box = $('#hfBytes'), kvb = $('.kv', fig), say = $('.say', fig);
  const H = [0x45, 0x00, 0x00, 0x20, 0x00, 0x07, 0x00, 0x00, 0x40, 0xFD, 0x00, 0x00, 0x0A, 0x00, 0x01, 0x0A, 0x0A, 0x00, 0x02, 0x14];
  const F = [[0, 1, '版本 + 首部长度', b => '版本 ' + (b[0] >> 4) + '，首部长 ' + (b[0] & 15) + ' × 4 = ' + (b[0] & 15) * 4 + ' 字节'], [1, 2, '区分服务', b => b[1]], [2, 4, '总长度', b => (b[2] << 8 | b[3]) + ' 字节'], [4, 6, '标识', b => (b[4] << 8 | b[5])], [6, 8, '标志 + 片偏移', b => 'DF ' + (b[6] >> 6 & 1) + '，MF ' + (b[6] >> 5 & 1) + '，片偏移 ' + ((b[6] & 31) << 8 | b[7])], [8, 9, 'TTL', b => b[8]], [9, 10, '协议', b => b[9] + (b[9] === 1 ? '（ICMP）' : b[9] === 6 ? '（TCP）' : b[9] === 17 ? '（UDP）' : '（实验用）')], [10, 12, '首部校验和', b => '0x' + (b[10] << 8 | b[11]).toString(16).toUpperCase().padStart(4, '0')], [12, 16, '源地址', b => b.slice(12, 16).join('.')], [16, 20, '目的地址', b => b.slice(16, 20).join('.')]];
  const COL = ['var(--l2)', 'var(--paper-2)', 'var(--l1)', 'var(--l3)', 'var(--l3)', 'var(--red)', 'var(--gold)', 'var(--main)', 'var(--ter)', 'var(--ter)'];
  let sel = 5;
  function draw(){
    H[10] = H[11] = 0; const c = cksum16(H); H[10] = c >> 8; H[11] = c & 255;
    box.innerHTML = H.map((x, i) => { const f = F.findIndex(q => i >= q[0] && i < q[1]); return '<span data-i="' + i + '" style="cursor:pointer;' + (f === sel ? 'background:' + COL[f] + ';color:var(--paper);border-color:' + COL[f] : '') + '">' + x.toString(16).toUpperCase().padStart(2, '0') + '</span>'; }).join('');
    const f = F[sel];
    kv(kvb, [['字段', f[2]], ['字节', '第 ' + (f[0] + 1) + (f[1] - f[0] > 1 ? '～' + f[1] : '') + ' 个'], ['读出来', f[3](H)]]);
    say.innerHTML = sel === 7 ? '校验和：把首部当成 10 个 16 位的数加起来（校验和那两格先当 0），进位绕回来加，最后取反。改一改 TTL，它马上跟着变。' : sel === 5 ? 'TTL 每过一台路由器减 1。改了 TTL，首部就变了，所以每一站都要重算校验和（看紫红的那两格）。' : '点别的字节看看。';
  }
  box.addEventListener('click', e => { const s = e.target.closest('[data-i]'); if (!s) return; const i = +s.dataset.i; sel = F.findIndex(q => i >= q[0] && i < q[1]); draw(); });
  slider('hfT', v => v, v => { H[8] = v; sel = sel === 7 ? 7 : 5; draw(); });
});
