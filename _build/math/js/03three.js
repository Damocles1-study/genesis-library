/* ---------- 第三部封面：你能假装随机吗 ---------- */
function runStats(s){ let longest = s.length ? 1 : 0, cur = 1, sw = 0; for (let i = 1; i < s.length; i++) { if (s[i] === s[i - 1]) { cur++; longest = Math.max(longest, cur); } else { cur = 1; sw++; } } return {longest, sw, heads: s.filter(x => x).length}; }
dev('#fakeFig', fig => {
  const meB = $('[data-k="me"]', fig), pcB = $('[data-k="pc"]', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const N = 50; let me = [], pc = null;
  const show = s => s.map(x => x ? '<b style="color:var(--main)">正</b>' : '<span style="color:var(--ter)">反</span>').join('');
  function draw(){
    meB.innerHTML = '你编的（' + me.length + ' / ' + N + '）：' + (show(me) || '……');
    if (me.length < N) { pcB.innerHTML = '电脑真扔的：点满 50 次以后出现'; kv(kvb, []); say.innerHTML = ''; return; }
    if (!pc) pc = Array.from({length: N}, () => Math.random() < .5 ? 1 : 0);
    pcB.innerHTML = '电脑真扔的：' + show(pc);
    const a = runStats(me), b = runStats(pc);
    kv(kvb, [['你：最长连着一样', a.longest + ' 次'], ['电脑：最长连着一样', b.longest + ' 次'], ['你：换面', a.sw + ' 次'], ['电脑：换面', b.sw + ' 次'], ['你：正面', a.heads], ['电脑：正面', b.heads]]);
    say.innerHTML = '真扔 50 次，最长的“连着一样”平均约 6 次（连到 5 次以上的机会约八成），换面的次数平均约 24.5 次。' + (a.longest <= 3 ? '你最长只连了 ' + a.longest + ' 次：太“匀”了，一看就是人编的。' : a.sw > 30 ? '你换面 ' + a.sw + ' 次，换得太勤了。' : '你编得挺像！') + ' 人总觉得“刚出了三次正面，该出反面了”，其实硬币不记得上一次。';
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    const x = b.dataset.x;
    if (x === 'reset') { me = []; pc = null; }
    else if (x === 'undo') { me.pop(); pc = null; }
    else if (x === 'auto') { while (me.length < N) { const last = me[me.length - 1]; me.push(me.length && Math.random() < .68 ? 1 - last : (Math.random() < .5 ? 1 : 0)); } }
    else if (me.length < N) me.push(+x);
    draw();
  });
  draw();
});
