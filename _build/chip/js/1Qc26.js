/* ---------- 第二十六章：DMA 借总线 ---------- */
dev('#dmaFig', fig => {
  const tl = $('.tl', fig), say = $('.say', fig);
  let mode = 1, u = 20;
  btnRow($('[data-m]', fig), ['停止 CPU 访存（成组）', '周期挪用', '交替访存'], 1, i => { mode = i; draw(); });
  function draw(){
    const T = 60, words = 10, first = 6, gap = 4, r = rng(26);
    const want = Array.from({length: T}, () => r() * 100 < u);
    const dmaAt = new Set(Array.from({length: words}, (_, k) => first + k * gap)), end = first + (words - 1) * gap;
    let cpu = '', dma = '', blocked = 0, used = 0;
    for (let t = 0; t < T; t++) {
      const busy = mode === 0 ? t >= first && t <= end : dmaAt.has(t);
      if (busy) dma += '<span class="seg t" style="left:' + t / T * 100 + '%;width:' + 100 / T + '%"></span>';
      if (want[t]) {
        const hit = mode === 2 ? false : busy;
        if (hit) blocked++; else used++;
        cpu += '<span class="seg' + (hit ? ' r' : '') + '" style="left:' + t / T * 100 + '%;width:' + 100 / T + '%"></span>';
      }
    }
    tl.innerHTML = '<div class="row"><b>CPU</b><div class="track">' + cpu + '</div></div><div class="row"><b>DMA</b><div class="track">' + dma + '</div></div><div class="axis"><span></span><div><span>0</span><span>30</span><span>60 拍</span></div></div>';
    say.textContent = '搬 ' + words + ' 个字（磁盘每 ' + gap + ' 拍送来一个）。CPU 想用总线 ' + (used + blocked) + ' 次，被挡住 ' + blocked + ' 次（红色）。' + (mode === 0 ? '成组传送：从第一个字到最后一个字，总线一直被 DMA 占着，中间的空隙也不给 CPU。' : mode === 1 ? '周期挪用：DMA 只在送字的那一拍占总线，CPU 只有正好撞上才要让。' : '交替访存：每拍前半给 CPU、后半给 DMA，谁也不挡谁（要求一拍够两次访存）。');
  }
  slider('dmU', x => x + '% 的拍', x => { u = x; draw(); });
});
