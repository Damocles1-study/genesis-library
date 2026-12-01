/* ---------- 第二章 ---------- */
const bpsStr = r => r >= 1e9 ? (r / 1e9).toFixed(2) + ' Gbps' : r >= 1e6 ? (r / 1e6).toFixed(2) + ' Mbps' : r >= 1e3 ? (r / 1e3).toFixed(1) + ' kbps' : Math.round(r) + ' bps';
dev('#shannonFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const WS = [[3e3, '3 千赫（电话线）'], [1e6, '1 兆赫'], [20e6, '20 兆赫（一个 Wi-Fi 信道）'], [80e6, '80 兆赫'], [160e6, '160 兆赫'], [250e6, '250 兆赫（六类网线）']];
  let W = 3e3, V = 2, N = 30;
  function draw(){
    const ny = 2 * W * Math.log2(V), sh = W * Math.log2(1 + Math.pow(10, N / 10)), real = Math.min(ny, sh), mx = Math.max(ny, sh);
    const bar = (y, v, c, name) => '<rect x="120" y="' + y + '" width="' + (v / mx * 480).toFixed(1) + '" height="30" fill="' + c + '"/>' + txt(112, y + 20, name, {a: 'end', s: 12}) + txt(126 + v / mx * 480 > 560 ? 116 + v / mx * 480 : 126 + v / mx * 480, y + 20, bpsStr(v), {a: 126 + v / mx * 480 > 560 ? 'end' : 'start', s: 12, w: true, c: 126 + v / mx * 480 > 560 ? 'var(--paper)' : 'var(--ink)', halo: 126 + v / mx * 480 <= 560});
    svg.innerHTML = bar(20, ny, 'var(--l2)', '奈奎斯特') + bar(64, sh, 'var(--l3)', '香农') + '<path d="M' + (120 + real / mx * 480).toFixed(1) + ' 12V104" stroke="var(--red)" stroke-width="2" stroke-dasharray="4 3"/>' + txt(120 + real / mx * 480, 124, '能达到的：' + bpsStr(real), {s: 12, c: 'var(--red)', w: true});
    kv(kvb, [['信噪比', N + ' 分贝 = ' + Math.round(Math.pow(10, N / 10)).toLocaleString() + ' 倍'], ['每一跳带', Math.log2(V) + ' 位'], ['卡在', ny < sh ? '档数（再多分几档）' : '噪声（档再多也没用）']]);
    say.innerHTML = ny < sh ? '现在卡在奈奎斯特：带宽和档数不够用，噪声还没到上限。把档数调多一点。' : '现在卡在香农：噪声太大，档分得再细也分不清。要么把带宽加大，要么让信号更强、噪声更小。';
  }
  slider('sfW', v => WS[v][1], v => { W = WS[v][0]; draw(); });
  slider('sfV', v => (2 ** v) + ' 档（每一跳 ' + v + ' 位）', v => { V = 2 ** v; draw(); });
  slider('sfN', v => v + ' 分贝', v => { N = v; draw(); });
});
dev('#mediaFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const M = [['双绞线（教室里）', 100e6, 100, 'var(--l2)', 2e8], ['光纤（北京到上海）', 1e9, 1.2e6, 'var(--ter)', 2e8], ['Wi-Fi（隔一堵墙）', 54e6, 30, 'var(--l1)', 3e8], ['同步卫星（一上一下）', 50e6, 7.2e7, 'var(--l3)', 3e8]];
  const SZ = [100, 1500, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9, 4e9];
  let S = 1e6;
  function draw(){
    const rows = M.map(m => { const tx = S * 8 / m[1], pr = m[2] / m[4]; return {m, tx, pr, tot: tx + pr}; });
    const mx = Math.max(...rows.map(r => r.tot)), X0 = 160, Wd = 400;
    let h = '';
    rows.forEach((r, i) => {
      const y = 12 + i * 44, a = r.tx / mx * Wd, b = r.pr / mx * Wd;
      h += txt(X0 - 8, y + 20, r.m[0], {a: 'end', s: 12});
      h += '<rect x="' + X0 + '" y="' + y + '" width="' + Math.max(.5, a).toFixed(1) + '" height="26" fill="' + r.m[3] + '"/>';
      h += '<rect x="' + (X0 + a).toFixed(1) + '" y="' + y + '" width="' + Math.max(.5, b).toFixed(1) + '" height="26" fill="' + r.m[3] + '" opacity=".4"/>';
      h += txt(X0 + a + b + 6, y + 18, fmtT(r.tot), {a: 'start', s: 12, w: true});
    });
    h += '<rect x="' + X0 + '" y="182" width="10" height="6" fill="var(--ink-3)"/>' + txt(X0 + 14, 188, '深色：发送（推上线）', {a: 'start', s: 11, c: 'var(--ink-3)'}) + '<rect x="' + (X0 + 170) + '" y="182" width="10" height="6" fill="var(--ink-3)" opacity=".4"/>' + txt(X0 + 184, 188, '浅色：传播（线里每秒 20 万千米，空中 30 万千米）', {a: 'start', s: 11, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    const best = rows.slice().sort((a, b) => a.tot - b.tot)[0];
    say.innerHTML = '最快的是<b>' + best.m[0] + '</b>。' + (S <= 1e4 ? '文件小，几乎全是在路上跑的时间：近的赢。' : '文件大，主要是一位一位推上线的时间：线快的赢。卫星那么远，文件大了也能追上来一点。');
  }
  slider('mfS', v => fmtB(SZ[v]), v => { S = SZ[v]; draw(); });
});
