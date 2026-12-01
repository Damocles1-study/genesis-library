/* ---------- 第三章 ---------- */
dev('#stuffFig', fig => {
  const inp = $('#sfIn'), out = $('#sfOut'), kvb = $('.kv', fig), say = $('.say', fig);
  function draw(){
    const data = [...new TextEncoder().encode(inp.value)];
    let h = '<span class="fl" title="旗子">7E</span>', n = 0;
    data.forEach(x => {
      const hx = x.toString(16).toUpperCase().padStart(2, '0');
      if (x === 0x7E || x === 0x7D) { n++; h += '<span class="es" title="转义">7D</span><span class="es" title="原来是 ' + hx + '，异或 20">' + (x ^ 0x20).toString(16).toUpperCase() + '</span>'; }
      else h += '<span>' + hx + '</span>';
    });
    out.innerHTML = h + '<span class="fl" title="旗子">7E</span>';
    kv(kvb, [['数据', data.length + ' 字节'], ['线上', (data.length + n + 2) + ' 字节'], ['转义了', n + ' 个']]);
    say.innerHTML = n ? '键盘上的 <code>~</code> 正好就是 7E，<code>}</code> 正好就是 7D。它们前面都多了一个 7D，自己异或 20 变成 5E、5D。对方看到 7D，就把后面那个异或回去。' : '数据里没有 7E 和 7D，只在前后各加了一面旗子。一个汉字在 UTF-8 里是 3 个字节。';
  }
  inp.addEventListener('input', draw);
  $$('[data-a]', fig).forEach(b => b.addEventListener('click', () => { inp.value += b.dataset.a === '7E' ? '~' : '}'; draw(); }));
  $('[data-x="clr"]', fig).addEventListener('click', () => { inp.value = ''; draw(); });
  draw();
});
