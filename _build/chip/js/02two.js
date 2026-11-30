/* ---------- 第二部封面：如果一拍是一秒 ---------- */
dev('#pyrFig', fig => {
  const box = $('.pyr', fig), say = $('.say', fig);
  const L = [
    ['寄存器', '几百字节', 0.3, '就在 ALU 旁边，一拍以内。'],
    ['L1 Cache', '几十到一百多 KB', 1, '三四拍。CPU 要的数九成以上在这里找到。'],
    ['L2 / L3 Cache', '几 MB 到几十 MB', 5, '十几到几十拍。'],
    ['主存（DRAM）', '几 GB 到几十 GB', 100, '约一百纳秒，几百拍。'],
    ['固态硬盘', '几百 GB 到几 TB', 50000, '几十微秒。'],
    ['磁盘', '几 TB', 5000000, '几毫秒：寻道加等它转过来。']
  ];
  let human = false, cur = 3;
  btnRow($('[data-m]', fig), ['按真实时间', '一拍放大成一秒'], 0, i => { human = !!i; draw(); });
  const fmt = ns => {
    if (!human) return ns < 1 ? '不到 1 纳秒' : ns < 1000 ? ns + ' 纳秒' : ns < 1e6 ? ns / 1000 + ' 微秒' : ns / 1e6 + ' 毫秒';
    const s = ns / 0.3;
    return s < 60 ? Math.round(s) + ' 秒' : s < 3600 ? Math.round(s / 60) + ' 分钟' : s < 86400 ? (s / 3600).toFixed(1) + ' 小时' : s < 86400 * 365 ? Math.round(s / 86400) + ' 天' : (s / 86400 / 365).toFixed(1) + ' 年';
  };
  function draw(){
    box.innerHTML = '<div class="pyrw">' + L.map((x, i) => '<button data-i="' + i + '" class="' + (i === cur ? 'on' : '') + '" style="width:' + (30 + i * 14) + '%"><b>' + x[0] + '</b><small>' + fmt(x[2]) + '</small></button>').join('') + '</div>';
    const x = L[cur];
    say.innerHTML = '<b>' + x[0] + '</b>：大约 ' + x[1] + '；' + x[3] + (human ? '（假装 0.3 纳秒的一拍是一秒，它相当于要等 ' + fmt(x[2]) + '。）' : '');
  }
  box.addEventListener('click', e => { const b = e.target.closest('[data-i]'); if (b) { cur = +b.dataset.i; draw(); } });
  draw();
});
