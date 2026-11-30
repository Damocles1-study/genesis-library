/* ---------- 第四章：桶形移位器 ---------- */
dev('#barrelFig', fig => {
  const stages = $('.stages', fig), say = $('.say', fig), amtBox = $('#brAmt');
  let kind = 0, amt = 5;
  const inp = bitRow($('#brIn'), {n: 16, val: 0b1000000010110011, labels: i => i, onChange: () => draw()});
  btnRow($('[data-k]', fig), ['左移', '逻辑右移（补 0）', '算术右移（补符号位）'], 0, i => { kind = i; draw(); });
  const drawAmt = () => { amtBox.innerHTML = '<span class="dim" style="font-size:13px;align-self:center">移几位：</span>' + [3, 2, 1, 0].map(k => '<button class="btn' + ((amt >> k) & 1 ? ' on' : '') + '" data-k="' + k + '">' + (1 << k) + '</button>').join('') + '<span style="align-self:center;font-family:var(--f-mono)">= ' + amt + '</span>'; };
  amtBox.addEventListener('click', e => { const b = e.target.closest('[data-k]'); if (!b) return; amt ^= 1 << +b.dataset.k; drawAmt(); draw(); });
  function draw(){
    let x = inp.get();
    const sign = (x >> 15) & 1;
    let h = binRow('输入', x, 16);
    let moved = 0;
    for (let k = 0; k < 4; k++) {
      const d = 1 << k;
      if (!((amt >> k) & 1)) { h += binRow('移 ' + d + '：不移', x, 16, () => 'g'); continue; }
      let y, fillMask = 0;
      if (kind === 0) { y = (x << d) & 0xFFFF; fillMask = (1 << d) - 1; }
      else { y = x >>> d; fillMask = ((1 << d) - 1) << (16 - d); if (kind === 2 && sign) y |= fillMask; }
      moved += d;
      x = y;
      h += binRow('移 ' + d + '：移', x, 16, i => (fillMask >> i) & 1 ? 'x' : 'c');
    }
    const r = aluQ([5, 6, 7][kind], inp.get(), amt).r;
    stages.innerHTML = h + binRow('结果', r, 16, i => (r >> i) & 1 ? 'on' : '');
    say.textContent = '移 ' + amt + ' 位 = ' + ([8, 4, 2, 1].filter(v => amt & v).join(' + ') || '0') + '，穿过 4 层（不移的那几层也要穿过，只是“选了不移”）。输入当有符号数是 ' + s16(inp.get()) + '，结果是 ' + s16(r) + (kind === 0 ? '；左移 ' + amt + ' 位相当于乘 ' + (1 << amt) + '（装不下的丢掉）' : kind === 2 ? '；算术右移相当于除以 ' + (1 << amt) + '，向负无穷取整' : '；当无符号数是 ' + inp.get() + ' → ' + r) + '。';
  }
  drawAmt(); draw();
});
