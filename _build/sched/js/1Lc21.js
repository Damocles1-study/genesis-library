/* ---------- 第二十一章：工作集和抖动 ---------- */
dev('#thrFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  /* 主线第 21 步跑出来的数：[进程数, 利用率, 缺页, 总拍数] */
  const D = [[[1, 90.5, 7, 2503], [2, 94.6, 14, 5689], [3, 95.3, 21, 8487], [4, 36.2, 144, 30182], [5, 36.5, 184, 38237], [6, 36.3, 222, 46089], [8, 35.1, 304, 62724]],
             [[1, 90.5, 7, 2503], [2, 94.6, 14, 5689], [3, 95.3, 21, 8487], [4, 95.6, 28, 10884], [6, 96.8, 42, 16749], [8, 97.6, 56, 22145]]];
  let m = 0;
  function draw(){
    const d = D[m], X0 = 50, W = 570, bw = W / 8;
    let h = '<line x1="' + X0 + '" y1="160" x2="' + (X0 + W) + '" y2="160" stroke="var(--rule)"/>';
    [0, 50, 100].forEach(v => h += txt(X0 - 6, 164 - v * 1.4, v + '%', {a: 'end', s: 10.5, c: 'var(--ink-3)'}));
    d.forEach(([n, u, f, T]) => { const x = X0 + (n - 1) * bw + 6, hh = u * 1.4; h += '<rect x="' + x + '" y="' + (160 - hh) + '" width="' + (bw - 12) + '" height="' + hh + '" rx="3" fill="' + (u < 60 ? 'var(--red)' : 'var(--l1)') + '"/>' + txt(x + (bw - 12) / 2, 152 - hh, u + '%', {s: 10.5}) + txt(x + (bw - 12) / 2, 178, n + ' 个', {s: 11}) + txt(x + (bw - 12) / 2, 194, '缺 ' + f, {s: 9.5, c: 'var(--ink-3)'}); });
    svg.innerHTML = h;
    say.innerHTML = m ? '工作集控制：工作集加起来超过 24 页的，后来的先挂起排队。利用率一直在 95% 以上，8 个进程 22145 拍做完。' : '不控制：3 个进程时工作集加起来 21 页，装得下；第 4 个进程一来就装不下了，利用率从 95% 掉到 36%，8 个进程要 62724 拍。';
  }
  $$('[data-m]', fig).forEach(b => b.addEventListener('click', () => { $$('[data-m]', fig).forEach(x => x.classList.toggle('on', x === b)); m = +b.dataset.m; draw(); }));
  draw();
});
dev('#wsFig', fig => {
  const view = $('.wsv', fig), svg = $('svg', fig);
  let t = 10, d = 5;
  const refs = () => ($('#wsS').value.match(/\d+/g) || []).map(Number).slice(0, 40);
  function draw(){
    const R = refs(); if (!R.length) return;
    const tt = Math.min(t, R.length), win = R.slice(Math.max(0, tt - d), tt), set = [...new Set(win)].sort((a, b) => a - b);
    view.innerHTML = '<div class="qline"><span class="k">页号串</span>' + R.map((r, i) => '<span class="t" style="' + (i >= tt - d && i < tt ? 'background:color-mix(in srgb,var(--l2) 25%,var(--card));' : '') + (i === tt - 1 ? 'border-color:var(--red);' : '') + '">' + r + '</span>').join('') + '</div><div class="qline"><span class="k">W(' + tt + ', ' + d + ')</span><b>{' + set.join(', ') + '}</b>，大小 ' + set.length + '</div>';
    const X0 = 30, W = 600, bw = W / R.length, sizes = R.map((_, i) => new Set(R.slice(Math.max(0, i + 1 - d), i + 1)).size), mx = Math.max(...sizes, 1);
    let h = '';
    sizes.forEach((s, i) => { h += '<rect x="' + (X0 + i * bw + 1) + '" y="' + (80 - s / mx * 66) + '" width="' + (bw - 2) + '" height="' + (s / mx * 66) + '" fill="' + (i === tt - 1 ? 'var(--red)' : 'var(--l2)') + '" opacity=".75"/>'; if (bw > 14) h += txt(X0 + i * bw + bw / 2, 94, i + 1, {s: 9, c: 'var(--ink-3)'}); });
    h += txt(X0 - 4, 18, mx, {a: 'end', s: 10, c: 'var(--ink-3)'});
    svg.innerHTML = h;
  }
  slider('wsT', v => v, v => { t = v; draw(); });
  slider('wsD', v => v, v => { d = v; draw(); });
  $('#wsS').addEventListener('input', draw);
});
