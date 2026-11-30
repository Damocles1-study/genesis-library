/* ---------- 第八章：寄存器堆 ---------- */
dev('#regFig', fig => {
  const A = $('#rgA'), B = $('#rgB'), W = $('#rgW'), V = $('#rgV'), regsEl = $('.regs', fig), box = $('.kv', fig), say = $('.say', fig);
  const opts = Array.from({length: 8}, (_, i) => '<option value="' + i + '">r' + i + '</option>').join('');
  A.innerHTML = B.innerHTML = W.innerHTML = opts; A.value = 1; B.value = 2; W.value = 3;
  let R = [0, 5, 7, 0, 0, 0, 0, 0], last = '';
  const rd = i => i === 0 ? 0 : R[i];
  function draw(){
    const a = +A.value, b = +B.value, w = +W.value;
    regsEl.innerHTML = R.map((v, i) => '<div class="' + (i === a || i === b ? 'rd ' : '') + (i === w ? 'wr' : '') + '"><i>r' + i + '</i><b>' + (i === 0 ? 0 : v) + '</b></div>').join('');
    const dec = Array.from({length: 8}, (_, k) => k === w ? 1 : 0).reverse().join('');
    kv(box, [['读口 A 送出', 'r' + a + ' = ' + rd(a)], ['读口 B 送出', 'r' + b + ' = ' + rd(b)], ['写口门口放着', 'r' + w + ' ← ' + (+V.value || 0)], ['译码器输出 r7…r0', dec]]);
    say.textContent = last || '还没到时钟沿：门口的数还没写进去。读口送出的都是现在寄存器里的数。';
  }
  [A, B, W, V].forEach(x => x.addEventListener('input', () => { last = ''; draw(); }));
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 're') { R = [0, 0, 0, 0, 0, 0, 0, 0]; last = '全部清零。'; draw(); return; }
    const w = +W.value, v = u16(+V.value || 0), before = rd(+A.value);
    if (w === 0) last = '时钟沿到了，可是写的是 r0：丢掉。r0 永远是 0。';
    else { R[w] = v; last = '时钟沿到了：r' + w + ' 变成 ' + v + '。' + (+A.value === w ? '读口 A 也在读 r' + w + '：时钟沿之前读到的是 ' + before + '（旧的），现在才是 ' + v + '。' : ''); }
    draw();
  });
  draw();
});
