/* ---------- 第一章：进位接力 ---------- */
dev('#rippleFig', fig => {
  const A = $('#rpA'), B = $('#rpB'), bitsEl = $('.bits', fig), say = $('.say', fig);
  const PRE = [[32767, 1, '0111…1 + 1'], [65535, 1, '全是 1 再加 1'], [12345, 54321, '12345 + 54321'], [0, 0, '0 + 0']];
  $('[data-m]', fig).innerHTML = PRE.map((p, i) => '<button class="btn" data-p="' + i + '">' + p[2] + '</button>').join('');
  let res = null;
  const calc = () => { GT.n = 0; res = rippleG(wiresOf(u16(+A.value || 0)), wiresOf(u16(+B.value || 0))); };
  const row = (lab, ws, t, n, klass) => '<div class="binrow"><span class="lb">' + lab + '</span>' + Array.from({length: n}, (_, k) => { const i = n - 1 - k, w = ws[i]; if (!w) return '<b class="g"> </b>'; const ok = w[1] <= t; return (k && k % 4 === 0 ? '<b class="sp"></b>' : '') + '<b class="' + (ok ? klass(i, w) : 'x') + '" title="第 ' + i + ' 位，第 ' + w[1] + ' 个门以后稳定">' + (ok ? w[0] : '?') + '</b>'; }).join('') + '</div>';
  const draw = t => {
    if (!res) calc();
    const a = u16(+A.value || 0), b = u16(+B.value || 0);
    const cs = res.c.slice(1);
    const sum = valueOf(res.s), worst = Math.max(valueOf(res.s)[1], res.c[16][1]);
    bitsEl.innerHTML = binRow('A', a, 16) + binRow('B', b, 16) +
      row('进位', cs, t, 16, (i, w) => w[0] ? 'c' : '') + row('和', res.s, t, 16, (i, w) => w[0] ? 'on' : '');
    const ready = res.s.filter(w => w[1] <= t).length;
    say.innerHTML = '过了 <b>' + t + '</b> 个门：和已经算好 ' + ready + ' / 16 位。' + (t >= worst ? '全部算好：' + a + ' + ' + b + ' = ' + sum[0] + (a + b > 65535 ? '（只留 16 位，最左边的进位丢了）' : '') + '。' : '最左边那一位要等第 ' + worst + ' 个门。') + ' 一共用了 ' + GT.n + ' 个与非门。';
  };
  const get = slider('rpT', null, t => draw(t));
  [A, B].forEach(x => x.addEventListener('input', () => { calc(); draw(get()); }));
  $('[data-m]', fig).addEventListener('click', e => { const b = e.target.closest('[data-p]'); if (!b) return; const p = PRE[+b.dataset.p]; A.value = p[0]; B.value = p[1]; calc(); draw(get()); });
});
