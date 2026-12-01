/* ---------- 第二十六章：缓冲和假脱机 ---------- */
dev('#bufFig', fig => {
  const svg = $('svg', fig), out = $('.kv', fig), N = 5;
  let mode = 1, T = 100, M = 20, C = 60;
  btnRow($('[data-k="b"]', fig), ['没有缓冲', '单缓冲', '双缓冲'], 1, i => { mode = i; draw(); });
  function plan(){
    const r = [];
    for (let i = 0; i < N; i++) {
      const p = r[i - 1], q = r[i - 2], b = {};
      if (mode === 0) {
        b.is = p ? p.ce : 0; b.ie = b.is + T; b.ms = b.me = b.ie; b.cs = b.ie; b.ce = b.cs + C;
      } else if (mode === 1) {
        b.is = p ? p.me : 0; b.ie = b.is + T;
        b.ms = Math.max(b.ie, p ? p.ce : 0); b.me = b.ms + M; b.cs = b.me; b.ce = b.cs + C;
      } else {
        b.is = Math.max(p ? p.ie : 0, q ? q.me : 0); b.ie = b.is + T;
        b.ms = Math.max(b.ie, p ? p.ce : 0); b.me = b.ms + M; b.cs = b.me; b.ce = b.cs + C;
      }
      r.push(b);
    }
    return r;
  }
  function draw(){
    const r = plan(), tot = r[N - 1].ce, x0 = 64, W = 640 - x0 - 8, sc = W / tot;
    const rows = [['设备输入', 'is', 'ie', 'var(--ter)'], ['传到用户区', 'ms', 'me', 'var(--l2)'], ['CPU 处理', 'cs', 'ce', 'var(--main)']];
    let s = '';
    rows.forEach((row, k) => {
      const y = 8 + k * 30;
      s += txt(x0 - 6, y + 15, row[0], {a: 'end', s: 12});
      s += '<line x1="' + x0 + '" y1="' + (y + 22) + '" x2="' + (x0 + W) + '" y2="' + (y + 22) + '" stroke="var(--rule)"/>';
      r.forEach((b, i) => {
        const a = b[row[1]], e = b[row[2]];
        if (e - a <= 0) return;
        const w = Math.max(1, (e - a) * sc);
        s += '<rect x="' + (x0 + a * sc).toFixed(1) + '" y="' + y + '" width="' + w.toFixed(1) + '" height="20" rx="3" fill="' + row[3] + '" opacity="' + (i % 2 ? .65 : 1) + '"/>';
        if (w > 12) s += txt(x0 + a * sc + w / 2, y + 15, i + 1, {s: 11, c: '#fff', halo: false});
      });
    });
    s += txt(x0, 104, '0', {s: 11, a: 'start', c: 'var(--ink-3)'}) + txt(x0 + W, 104, tot, {s: 11, a: 'end', c: 'var(--ink-3)'});
    svg.innerHTML = s;
    const busyD = N * T / tot, busyC = N * C / tot;
    const f = mode === 0 ? ['T + C', T + C] : mode === 1 ? ['max(C, T) + M', Math.max(C, T) + M] : ['max(C + M, T)', Math.max(C + M, T)];
    const gap = r[N - 1].is - r[N - 2].is;
    kv(out, [
      ['处理完 5 块', tot],
      ['稳定后每块（公式 ' + f[0] + '）', f[1]],
      ['时间线上量出来的每块', gap],
      ['设备忙的比例', Math.round(busyD * 100) + '%'],
      ['CPU 处理忙的比例', Math.round(busyC * 100) + '%']
    ]);
  }
  slider('bfT', v => v, v => { T = v; draw(); });
  slider('bfM', v => v, v => { M = v; draw(); });
  slider('bfC', v => v, v => { C = v; draw(); });
});
