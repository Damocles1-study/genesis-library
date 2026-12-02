/* ---------- 第二十四章：流水线的气泡；拍数总表 ---------- */
function schedTimeline(lines) {
  // 按主线第 24 步的计时规矩：读了马上用多等 1 拍，真的跳了多扔 2 拍；SET 是两条
  const rows = []; let c = 0, prevLoad = null;
  lines.filter(l => !/:\s*$/.test(l)).forEach(l => {
    const code = l.replace(/;.*$/, '').trim(), op = code.split(/\s+/)[0];
    const regs = (code.slice(op.length).match(/\br\d\b/g) || []);
    const noDest = /^(SW|CMP|B\w*|JR|JAL)$/.test(op);
    const uses = noDest ? regs : regs.slice(1), dest = noDest ? null : regs[0];
    if (prevLoad && uses.includes(prevLoad)) { rows.push({bub: '读了马上用：等 ' + prevLoad, c}); c++; }
    rows.push({t: code, c, n: op === 'SET' ? 2 : 1}); c += op === 'SET' ? 2 : 1;
    prevLoad = op === 'LW' ? dest : null;
    if (op === 'B') { rows.push({bub: '跳了白扔', c, n: 2}); c += 2; }
  });
  return {rows, total: c};
}
dev('#pipeFig', fig => {
  const box = $('[data-k="tl"]', fig), say = $('.say', fig);
  const draw = v => {
    const T = schedTimeline(LANG4.sched[v]), N = T.total;
    let h = '<table class="gtab tl"><tr><th>指令</th>' + Array.from({length: N}, (_, i) => '<th>' + (i + 1) + '</th>').join('') + '</tr>';
    T.rows.forEach(r => {
      h += '<tr' + (r.bub ? ' class="bub"' : '') + '><td class="ins">' + esc(r.bub || r.t) + '</td>';
      for (let i = 0; i < N; i++) { const on = i >= r.c && i < r.c + (r.n || 1); h += '<td' + (on ? ' class="' + (r.bub ? 'bad' : 'on') + '"' : '') + '></td>'; }
      h += '</tr>';
    });
    box.innerHTML = h + '</table>';
    const bub = T.rows.filter(r => r.bub && /读/.test(r.bub)).length;
    say.textContent = (v === 'before' ? '重排以前' : '重排以后') + '：一圈 ' + T.total + ' 拍，其中“读了马上用”的气泡 ' + bub + ' 个、跳回循环头白扔 2 拍。' + (v === 'after' ? '主线把 LLI r7, 7 挪到了第一个 LW 后面，填上一个气泡；最后一个 LW 后面没有能挪过来的指令，只好等。（SET 是两条指令，占两拍。）' : '点“重排以后”看看。');
  };
  $$('.stages button', fig).forEach(b => b.addEventListener('click', () => { $$('.stages button', fig).forEach(x => x.classList.toggle('on', x === b)); draw(b.dataset.v); }));
  draw('before');
});
dev('#cycFig', fig => {
  const box = $('[data-k="bars"]', fig), say = $('.say', fig);
  const names = ['SAMPLE', 'PRIMES', 'IFWHILE', 'LOOP21', 'FLOW20'];
  const mx = Math.max(...names.map(n => LANG4.bench[n]['23'].cycles));
  let h = '';
  names.forEach(n => {
    ['23', '24'].forEach(k => { const b = LANG4.bench[n][k], w = x => (x / mx * 100).toFixed(2) + '%';
      h += '<div><span>' + (k === '23' ? n : '　重排以后') + '</span><span class="stk"><i style="width:' + w(b.steps) + '"></i><i class="t" style="width:' + w(b.stalls) + '"></i><i class="g" style="width:' + w(b.flush) + '"></i></span><span>' + b.cycles + '</span></div>'; });
  });
  box.innerHTML = '<div class="hbars">' + h + '</div><p class="note"><span class="sw" style="background:var(--main)"></span>执行指令　<span class="sw" style="background:var(--ter)"></span>读了马上用　<span class="sw" style="background:var(--gold)"></span>跳了白扔</p>';
  const saved = names.map(n => LANG4.bench[n]['23'].cycles - LANG4.bench[n]['24'].cycles), tot = saved.reduce((a, b) => a + b, 0);
  say.textContent = '重排一共省了 ' + tot + ' 拍（' + names.map((n, i) => n + ' ' + saved[i]).join('，') + '）。只有绿色那段能被调度消掉；金色的“跳了白扔”要靠别的办法：少跳几次（循环展开）、或者让硬件猜（《芯》第二十二章）。';
});
