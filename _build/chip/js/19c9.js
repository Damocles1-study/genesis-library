/* ---------- 第九章：拼一块主存 ---------- */
dev('#memFig', fig => {
  const T = $('#mmT'), A = $('#mmA'), bitsEl = $('.bits', fig), say = $('.say', fig);
  /* 每种拼法：若干组，每组 {名字, 起, 止, 芯片, 片数, 片选说明} */
  const PLANS = [
    {k: '小芯的主存', note: '16 位地址、每格 16 位。高 3 位经 3-8 译码器选行，第 7 行再用 A12 分开内存和设备。', g: [0, 1, 2, 3, 4, 5, 6].map(r => ['R' + r, r << 13, (r << 13) | 0x1FFF, '8K × 8', 2, 'Y' + r]).concat([['E', 0xE000, 0xEFFF, '4K × 8', 2, 'Y7 且 A12 = 0'], ['设备', 0xF000, 0xFFFF, '—', 0, 'Y7 且 A12 = 1']]), bits: 16, inner: a => a >= 0xE000 ? 12 : 13},
    {k: '408 例题：ROM + RAM', note: '8 位数据。0000—1FFF 用一片 8K × 8 的 ROM；2000—3FFF 用 4K × 4 的 RAM，两片一组位扩展，两组字扩展。其余地址没接存储器。', g: [['ROM', 0, 0x1FFF, '8K × 8 ROM', 1, 'Y0'], ['RAM 第 0 组', 0x2000, 0x2FFF, '4K × 4', 2, 'Y1 且 A12 = 0'], ['RAM 第 1 组', 0x3000, 0x3FFF, '4K × 4', 2, 'Y1 且 A12 = 1']], bits: 8, inner: a => a < 0x2000 ? 13 : 12},
    {k: '线选法', note: '四根高位地址线 A15—A12 各直接接一片 4K × 8 的片选（低有效）：A15 = 0 时选第 3 片……地址不连续，而且两根同时为 0 会同时选中两片，编程时要避开。', g: [['片 0（A12 = 0）', 0xE000, 0xEFFF, '4K × 8', 1, 'A12'], ['片 1（A13 = 0）', 0xD000, 0xDFFF, '4K × 8', 1, 'A13'], ['片 2（A14 = 0）', 0xB000, 0xBFFF, '4K × 8', 1, 'A14'], ['片 3（A15 = 0）', 0x7000, 0x7FFF, '4K × 8', 1, 'A15']], bits: 8, inner: () => 12}
  ];
  let p = 0;
  btnRow($('[data-m]', fig), PLANS.map(x => x.k), 0, i => { p = i; draw(); });
  function draw(){
    const P = PLANS[p], a = parseInt(A.value, 16) & 0xFFFF;
    const hit = P.g.find(g => a >= g[1] && a <= g[2]);
    T.innerHTML = '<tr><th>组</th><th>地址范围</th><th>芯片</th><th>几片</th><th>片选</th></tr>' + P.g.map(g => '<tr' + (g === hit ? ' style="background:color-mix(in srgb,var(--main) 16%,transparent)"' : '') + '><td>' + g[0] + '</td><td class="mono">' + h16(g[1]) + '—' + h16(g[2]) + '</td><td>' + g[3] + '</td><td>' + (g[4] || '—') + '</td><td>' + g[5] + '</td></tr>').join('') + '<tr><td colspan="3">一共</td><td>' + P.g.reduce((s, g) => s + g[4], 0) + '</td><td></td></tr>';
    const k = P.inner(a);
    bitsEl.innerHTML = binRow('地址', a, 16, i => i >= k ? 'c' : 'on');
    say.innerHTML = P.note + '<br>地址 ' + h16(a) + '：橙色的高 ' + (16 - k) + ' 位拿去选片，绿色的低 ' + k + ' 位是片里的第几格（' + pad((a & ((1 << k) - 1)).toString(16).toUpperCase(), 4) + '）。' + (hit ? '点亮 <b>' + hit[0] + '</b>。' : '这个地址没有接存储器。');
  }
  A.addEventListener('input', draw);
  draw();
});
