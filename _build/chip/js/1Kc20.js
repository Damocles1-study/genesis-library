/* ---------- 第二十、二十一章：时空图 ---------- */
function pipeCols(p, n){ let m = 0; for (let i = 1; i <= n; i++) Object.keys(p.log[i] || {}).forEach(c => { if (+c > m) m = +c; }); return m; }
dev('#pipeFig', fig => {
  const T = $('table.pd', fig), box = $('.kv', fig), say = $('.say', fig);
  btnRow($('[data-m]', fig), XPROGS.map(x => x[0]), 0, i => draw(i));
  function draw(i){
    const prog = xcAsm(XPROGS[i][1]), p = xcPipe(prog, {keep: 16}).runAll(), ref = xcRun(prog);
    T.innerHTML = pipeTable(p, 16, pipeCols(p, 16));
    kv(box, [['指令', p.retired + ' 条'], ['拍数', p.cycle], ['CPI', (p.cycle / p.retired).toFixed(2)], ['等数据', p.stall + ' 拍'], ['作废', p.flushed + ' 条']]);
    say.textContent = '输出 ' + xcOut(p) + (xcOut(p) === xcOut(ref) && p.r.join() === ref.r.join() ? '，和标准答案一样。' : '，和标准答案不一样！');
  }
  draw(0);
});
dev('#fwdFig', fig => {
  const A = $('#fwA'), B = $('#fwB'), say = $('.say', fig);
  btnRow($('[data-m]', fig), XPROGS.map(x => x[0]), 0, i => draw(i));
  function draw(i){
    const prog = xcAsm(XPROGS[i][1]), a = xcPipe(prog, {keep: 12}).runAll(), b = xcPipe(prog, {keep: 12, forward: true}).runAll();
    A.innerHTML = pipeTable(a, 12, pipeCols(a, 12)); B.innerHTML = pipeTable(b, 12, pipeCols(b, 12));
    say.textContent = '整个程序：没有旁路 ' + a.cycle + ' 拍（CPI ' + (a.cycle / a.retired).toFixed(2) + '，等数据 ' + a.stall + ' 拍）；有旁路 ' + b.cycle + ' 拍（CPI ' + (b.cycle / b.retired).toFixed(2) + '，递了 ' + b.fwd + ' 次，取数—使用还等 ' + b.stall + ' 拍）。';
  }
  draw(0);
});
