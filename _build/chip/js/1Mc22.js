/* ---------- 第二十二章：一位和两位怎样猜 ---------- */
dev('#bpFig', fig => {
  const T = $('#bpT'), say = $('.say', fig);
  const PAT = [['循环 4 圈（TTTN 重复）', 'TTTNTTTNTTTNTTTN'], ['交替（TN 重复）', 'TNTNTNTNTNTNTNTN'], ['几乎总跳', 'TTTTTTTNTTTTTTTT'], ['随便（伪随机）', null]];
  btnRow($('[data-m]', fig), PAT.map(x => x[0]), 0, i => draw(i));
  function draw(i){
    let s = PAT[i][1];
    if (!s) { const r = rng(22); s = Array.from({length: 16}, () => r() < .5 ? 'T' : 'N').join(''); }
    let one = 0, two = 1, ok1 = 0, ok2 = 0;
    const r1 = [], r2 = [], c2 = [];
    [...s].forEach(ch => {
      const t = ch === 'T';
      const p1 = one === 1, p2 = two >= 2;
      r1.push([p1, p1 === t]); r2.push([p2, p2 === t]); c2.push(two);
      if (p1 === t) ok1++; if (p2 === t) ok2++;
      one = t ? 1 : 0; two = t ? Math.min(3, two + 1) : Math.max(0, two - 1);
    });
    const cell = x => '<td data-s="' + (x[1] ? 'D' : '×') + '">' + (x[0] ? 'T' : 'N') + '</td>';
    T.innerHTML = '<tr><td class="n">真的</td>' + [...s].map(ch => '<td><b>' + ch + '</b></td>').join('') + '</tr>' +
      '<tr><td class="n">一位猜</td>' + r1.map(cell).join('') + '</tr>' +
      '<tr><td class="n">两位的状态</td>' + c2.map(v => '<td>' + v + '</td>').join('') + '</tr>' +
      '<tr><td class="n">两位猜</td>' + r2.map(cell).join('') + '</tr>';
    say.textContent = '一位猜对 ' + ok1 + ' / 16，两位猜对 ' + ok2 + ' / 16（两位计数器从“弱不跳 1”开始）。' + (i === 1 ? '交替的样子会让两种都很惨，要靠看历史的预测器（第三层）。' : i === 3 ? '真的随便时，谁也猜不准，大约一半。' : '');
  }
  draw(0);
});
