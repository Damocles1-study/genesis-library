/* ---------- 第零章：多少位才够；性能计算器 ---------- */
dev('#bitsFig', fig => {
  const say = $('.say', fig), box = $('.kv', fig);
  const big = n => { const v = 2n ** BigInt(n); const s = v.toString(); return s.length > 12 ? s.slice(0, 3) + '…（' + s.length + ' 位数）' : s.replace(/\B(?=(\d{3})+(?!\d))/g, ','); };
  const NOTE = {4: '小机用 4 位写内存的号码：16 格。', 8: '小机一格是 8 位：0 到 255。', 16: '小芯一格是 16 位，地址也是 16 位：65536 格。', 32: '老一点的电脑是 32 位：地址最多能编 4G 个字节。', 64: '你的 Mac 是 64 位：地址多到用不完（实际只用了 48 位左右）。'};
  slider('btN', null, n => {
    const hi = 2n ** BigInt(n - 1);
    kv(box, [['能摆出几种样子', big(n)], ['无符号：0 到', big(n) === '0' ? '0' : (2n ** BigInt(n) - 1n).toString().length > 12 ? '2^' + n + ' − 1' : (2n ** BigInt(n) - 1n).toString()], ['有符号（补码）', n > 40 ? '±2^' + (n - 1) : '−' + hi + ' 到 ' + (hi - 1n)], ['能编号的内存格', big(n)]]);
    say.textContent = NOTE[n] || '每多一位，样子就多一倍。';
  });
});
dev('#perfFig', fig => {
  const tbl = $('#pfT'), f = $('#pfF'), box = $('.kv', fig), say = $('.say', fig);
  const BASE = [['运算', 5000, 1], ['访存', 3000, 3], ['分支', 1500, 2], ['乘除', 500, 12]];
  let rows = BASE.map(r => r.slice());
  const draw = () => {
    tbl.innerHTML = '<tr><th>类别</th><th>条数</th><th>CPI</th></tr>' + rows.map((r, i) => '<tr><td>' + r[0] + '</td><td><input type="number" data-i="' + i + '" data-k="1" value="' + r[1] + '" min="0" style="width:6em"></td><td><input type="number" data-i="' + i + '" data-k="2" value="' + r[2] + '" min="0" step="0.5" style="width:4.5em"></td></tr>').join('');
    calc();
  };
  const calc = () => {
    const ic = rows.reduce((s, r) => s + r[1], 0), cyc = rows.reduce((s, r) => s + r[1] * r[2], 0), mhz = Math.max(1, +f.value || 1);
    const cpi = ic ? cyc / ic : 0, t = cyc / mhz;
    kv(box, [['指令条数', ic], ['平均 CPI', cpi.toFixed(3)], ['MIPS', cpi ? (mhz / cpi).toFixed(1) : '—'], ['执行时间', t.toFixed(1) + ' 微秒']]);
    const md = rows[3][1] * rows[3][2];
    say.textContent = '乘除类占了 ' + (cyc ? (md / cyc * 100).toFixed(1) : 0) + '% 的时钟周期。把它加速 s 倍，整体最多快 1 ÷ (1 − 这个比例) 倍。';
  };
  tbl.addEventListener('input', e => { const x = e.target; if (x.dataset.i === undefined) return; rows[+x.dataset.i][+x.dataset.k] = Math.max(0, +x.value || 0); calc(); });
  f.addEventListener('input', calc);
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    const before = rows.reduce((s, r) => s + r[1] * r[2], 0) / Math.max(1, +f.value);
    if (b.dataset.x === 'md') rows[3][2] = rows[3][2] / 2;
    if (b.dataset.x === 'clk') f.value = Math.round((+f.value || 100) * 1.5);
    if (b.dataset.x === 'reset') { rows = BASE.map(r => r.slice()); f.value = 100; }
    draw();
    const after = rows.reduce((s, r) => s + r[1] * r[2], 0) / Math.max(1, +f.value);
    if (b.dataset.x !== 'reset') say.textContent += '　这一下：从 ' + before.toFixed(1) + ' 微秒到 ' + after.toFixed(1) + ' 微秒，加速比 ' + (before / after).toFixed(2) + '。';
  });
  draw();
});
