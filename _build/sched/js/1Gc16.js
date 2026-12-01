/* ---------- 第十六章：分页 ---------- */
dev('#pagFig', fig => {
  const view = $('.pagv', fig), say = $('.say', fig);
  const PT = [
    {n: 'A', pt: {0x00: 0x10, 0x01: 0x11, 0x02: 0x12, 0x03: 0x13, 0xBC: 0x14, 0xBD: 0x15, 0xBE: 0x16, 0xBF: 0x17, 0xD0: 0x0E}},
    {n: 'B', pt: {0x00: 0x18, 0xBC: 0x19, 0xBD: 0x1A, 0xBE: 0x1B, 0xBF: 0x1C, 0xD0: 0x0E}}
  ];
  let p = 0, va = 0x105;
  btnRow($('[data-k="p"]', fig), PT.map(x => '进程 ' + x.n), 0, i => { p = i; draw(); });
  const h2 = v => ('0' + v.toString(16).toUpperCase()).slice(-2);
  function draw(){
    const P = PT[p], vpn = va >> 8, off = va & 255, f = P.pt[vpn];
    const rows = Object.keys(P.pt).map(Number).sort((a, b) => a - b).map(k => '<tr' + (k === vpn ? ' style="background:color-mix(in srgb,var(--l2) 20%,transparent)"' : '') + '><td>' + h2(k) + '</td><td>' + h2(P.pt[k]) + (P.pt[k] === 0x0E ? '（共享）' : '') + '</td></tr>').join('');
    view.innerHTML = '<div class="qline" style="font-size:18px;font-family:var(--f-mono)"><span class="k">地址</span><b style="color:var(--l2)">' + h2(vpn) + '</b><b style="color:var(--ter)">' + h2(off) + '</b><span class="k" style="margin-left:1em">页号</span><b style="color:var(--l2)">' + h2(vpn) + '</b><span class="k">偏移</span><b style="color:var(--ter)">' + h2(off) + '</b></div>' +
      '<div class="tbl"><table class="t" style="max-width:260px"><tr><th>页号</th><th>页框号</th></tr>' + rows + '</table></div>' +
      '<div class="qline" style="font-size:18px;font-family:var(--f-mono)"><span class="k">物理地址</span>' + (f === undefined ? '<b style="color:var(--red)">越界</b>' : '<b style="color:var(--l1)">' + h2(f) + '</b><b style="color:var(--ter)">' + h2(off) + '</b>') + '</div>';
    say.innerHTML = f === undefined ? '进程 ' + P.n + ' 的页表里没有第 ' + h2(vpn) + ' 页：小芯报“越界”，内核会把它杀掉（到第十九章，有的“不在”的页是可以调进来的）。' : '页号 ' + h2(vpn) + ' 查页表得页框 ' + h2(f) + '，偏移 ' + h2(off) + ' 原样拼在后面。' + (f === 0x0E ? '这是两个进程共用的那一页。' : '');
  }
  slider('pgV', v => ('000' + v.toString(16).toUpperCase()).slice(-4), v => { va = v; draw(); });
});
dev('#ptcFig', fig => {
  const kvb = $('.kv', fig), say = $('.say', fig);
  let L = 32, M = 30, K = 12;
  const sz = b => { const u = ['B', 'KB', 'MB', 'GB', 'TB', 'PB']; let i = 0, v = Math.pow(2, b); while (v >= 1024 && i < 5) { v /= 1024; i++; } return (+v.toFixed(2)) + ' ' + u[i]; };
  const go = () => {
    const off = K, vpn = Math.max(0, L - K), pfn = Math.max(0, M - K), bytes = Math.max(1, Math.ceil(pfn / 8)), tbl = vpn + Math.log2(bytes);
    kv(kvb, [['页内偏移', off + ' 位'], ['页号', vpn + ' 位'], ['物理块号', pfn + ' 位'], ['页表项至少', bytes + ' 字节'], ['页表项个数', '2^' + vpn], ['一张页表', sz(tbl)]]);
    say.innerHTML = tbl > 22 ? '一个进程一张这么大的页表，而且要连续放在内存里：太大了。下一章用多级页表解决。' : '页表不算大。';
  };
  slider('pcL', v => v + ' 位', v => { L = v; go(); });
  slider('pcM', v => sz(v), v => { M = v; go(); });
  slider('pcK', v => sz(v), v => { K = v; go(); });
});
