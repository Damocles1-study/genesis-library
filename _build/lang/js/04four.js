/* ---------- 第四部封面：同一个程序，五种编译（数据来自 04data.js） ---------- */
dev('#coverFig4', fig => {
  const sel = $('select', fig), box = $('[data-k="bars"]', fig), say = $('.say', fig);
  let m = 'cycles';
  const NAME = {'17': '第 17 步 · 最笨', '19': '第 19 步 · 整理和窥孔', '21': '第 21 步 · 全局优化', '23': '第 23 步 · 寄存器', '24': '第 24 步 · 重排'};
  const draw = () => { const B = LANG4.bench[sel.value]; const ks = ['17', '19', '21', '23', '24']; const mx = Math.max(...ks.map(k => B[k][m]));
    box.innerHTML = ks.map(k => '<div><span style="font-size:12.5px">' + NAME[k] + '</span><i class="' + (k === '24' ? 't' : '') + '" style="width:' + (B[k][m] / mx * 100) + '%"></i><b>' + B[k][m] + '</b></div>').join('');
    const a = B['17'][m], b = B['24'][m];
    say.textContent = (m === 'cycles' ? '拍数' : m === 'steps' ? '指令条数' : '机器码') + '：从 ' + a + ' 到 ' + b + '，' + (a / b >= 1.15 ? '快了 ' + (a / b).toFixed(1) + ' 倍。' : '只少了 ' + Math.round((1 - b / a) * 100) + '%。') +
      (sel.value === 'SAMPLE' ? 'SAMPLE 的时间大多花在函数调用上（每次调用都要摆桌子、撤桌子，跳转还要白扔两拍），这几种优化管不着它；第二十一章第三层讲的“内联”才治得了。' : sel.value === 'LOOP21' ? '循环多、变量多的程序，全局优化和寄存器分配的效果最明显。' : ''); };
  sel.addEventListener('change', draw);
  fig.addEventListener('click', e => { const b = e.target.closest('[data-m]'); if (!b) return; m = b.dataset.m; $$('[data-m]', fig).forEach(x => x.classList.toggle('on', x === b)); draw(); });
  draw();
});
