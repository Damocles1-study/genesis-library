/* ---------- 第二十四章：缓存、日志和崩溃 ---------- */
dev('#crashFig', fig => {
  const view = $('.crv', fig), say = $('.say', fig), rng = $('#crK');
  const W = {b: '位示图：第 31 块标成“用了”', d: '数据块 31：写进那句话', i: '档案卡 4：大小 9、数据在第 31 块', r: '目录 /home：加一行“日记 → 4”'};
  const MODES = [
    {n: '不用日志 · 顺序一', w: ['b', 'd', 'i', 'r']},
    {n: '不用日志 · 顺序二', w: ['i', 'r', 'd', 'b']},
    {n: '用日志', w: ['Lb', 'Ld', 'Li', 'Lr', 'C', 'b', 'd', 'i', 'r', 'X']}
  ];
  let m = 0, k = 2;
  btnRow($('[data-k="mode"]', fig), MODES.map(x => x.n), 0, i => { m = i; rng.max = MODES[m].w.length; if (k > MODES[m].w.length) { k = MODES[m].w.length; rng.value = k; } draw(); });
  const label = c => c[0] === 'L' ? '日志区：抄一份“' + W[c[1]].split('：')[0] + '”' : c === 'C' ? '日志开头：提交记录（4 块：位示图、31、档案卡、目录）' : c === 'X' ? '日志开头：清掉提交记录' : W[c];
  function judge(){
    const ws = MODES[m].w.slice(0, k);
    if (m === 2) {
      if (k < 5) return ['日志里没有提交记录：开机时什么也不重放。原来的位置一块都没改过，文件系统和断电前一模一样，只是“建日记”这件事没发生。', 'ok'];
      if (k < 10) return ['日志里有提交记录：开机时把日志里的 4 块照抄到原位置（已经写过的再写一遍也没关系）。文件建好了，内容完整。', 'ok'];
      return ['全部做完了，日志也清掉了。', 'ok'];
    }
    const has = c => ws.includes(c), p = [];
    if (has('i') && !has('b')) p.push('第 31 块有文件在用，位示图却说空着：以后会被分给别的文件，两个文件写到同一块上！');
    if (has('b') && !has('i')) p.push('第 31 块位示图说用了，可没有文件用它：这块丢了。');
    if (has('i') && !has('r')) p.push('4 号档案卡被占着，可没有目录指向它：孤儿文件（fsck 会把它放进 lost+found）。');
    if (has('r') && !has('i')) p.push('目录里的“日记”指向 4 号卡，可那张卡是空的。');
    if (has('i') && !has('d')) p.push('档案卡说内容在第 31 块，可第 31 块还没写：读出来的是磁盘上原来的垃圾。');
    if (!p.length) return [k === 0 ? '什么都还没写：文件不在，也没有问题。' : '四块都写完了：文件在，内容完整。', 'ok'];
    return ['开机检查发现：' + p.join(' '), 'bad'];
  }
  function draw(){
    const ws = MODES[m].w;
    view.innerHTML = '<ol class="plain" style="font-size:14px;line-height:1.7">' + ws.map((c, i) => '<li style="' + (i < k ? '' : 'opacity:.4') + '">' + (i < k ? '✓ ' : '　 ') + (i + 1) + '. ' + label(c) + (i === k - 1 ? ' <b style="color:var(--red)">← 写完这一次就断电了</b>' : '') + '</li>').join('') + '</ol>';
    const j = judge();
    say.innerHTML = (j[1] === 'bad' ? '<b style="color:var(--red)">出问题了。</b>' : '') + j[0];
  }
  rng.max = 4;
  slider('crK', v => v + ' 次', v => { k = v; draw(); });
});
