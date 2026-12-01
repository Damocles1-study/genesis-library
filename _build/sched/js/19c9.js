/* ---------- 第九章：竞态和临界区 ---------- */
dev('#petFig', fig => {
  const view = $('.petv', fig), say = $('.say', fig);
  /* 每一行：[文字, 种类]。种类：set 赋值（函数）、spin 条件成立就停在这行（函数）、cs 临界区、rem 剩余区 */
  const ALG = [
    {n: '轮流（单标志）', L: [['while (turn != 我) 等;', 'spin', (s, i) => s.turn !== i], ['临界区', 'cs'], ['turn = 对方;', 'set', (s, i) => { s.turn = 1 - i; }], ['剩余区', 'rem']], bad: 'aaaaa', badSay: 'A 用完把牌子翻给 B；可 B 不想进（打开了“B 不想进”），A 想再进一次，只能一直等：<b>空着也进不去</b>。'},
    {n: '先看再举手', L: [['while (flag[对方]) 等;', 'spin', (s, i) => s.flag[1 - i]], ['flag[我] = 1;', 'set', (s, i) => { s.flag[i] = 1; }], ['临界区', 'cs'], ['flag[我] = 0;', 'set', (s, i) => { s.flag[i] = 0; }], ['剩余区', 'rem']], bad: 'abab', badSay: 'A 看见 B 没举手，正要举手时被换下；B 也看见 A 没举手……两个人都举了手、都进了临界区：<b>忙也没等</b>。'},
    {n: '先举手再看', L: [['flag[我] = 1;', 'set', (s, i) => { s.flag[i] = 1; }], ['while (flag[对方]) 等;', 'spin', (s, i) => s.flag[1 - i]], ['临界区', 'cs'], ['flag[我] = 0;', 'set', (s, i) => { s.flag[i] = 0; }], ['剩余区', 'rem']], bad: 'abab', badSay: '两个人都先举了手，再互相看着等对方放下：<b>谁也进不去</b>，永远。'},
    {n: '彼得森', L: [['flag[我] = 1;', 'set', (s, i) => { s.flag[i] = 1; }], ['turn = 对方;', 'set', (s, i) => { s.turn = 1 - i; }], ['while (flag[对方] && turn == 对方) 等;', 'spin', (s, i) => s.flag[1 - i] && s.turn === 1 - i], ['临界区', 'cs'], ['flag[我] = 0;', 'set', (s, i) => { s.flag[i] = 0; }], ['剩余区', 'rem']], bad: 'ababab', badSay: '同样的坏顺序：两人都举了手，B 最后说的“你先请”，所以 A 进去、B 等。怎么排都不会两人同时在里面。'}
  ];
  let a = 3, S, lazy = false;
  btnRow($('[data-k="alg"]', fig), ALG.map(x => x.n), 3, i => { a = i; init(); draw(); });
  const init = () => { S = {pc: [0, 0], flag: [0, 0], turn: 0, cs: [0, 0], msg: '两个人都在最开头。'}; };
  function step(i){
    const L = ALG[a].L, line = L[S.pc[i]], who = 'AB'[i];
    if (line[1] === 'spin') { if (line[2](S, i)) { S.msg = who + ' 检查了一下：还不能进，留在这一行接着等。'; return; } S.msg = who + ' 检查通过。'; S.pc[i]++; return; }
    if (line[1] === 'set') { line[2](S, i); S.msg = who + ' 执行 ' + line[0]; S.pc[i]++; return; }
    if (line[1] === 'cs') { S.cs[i]++; S.msg = who + ' 在临界区里做完了事。'; S.pc[i]++; return; }
    if (line[1] === 'rem') { if (i === 1 && lazy) { S.msg = 'B 不想进，一直待在剩余区。'; return; } S.msg = who + ' 做完别的事，又想进了。'; S.pc[i] = 0; }
  }
  function draw(){
    const L = ALG[a].L, inCS = [0, 1].filter(i => L[S.pc[i]][1] === 'cs');
    const col = i => '<div><b>' + 'AB'[i] + '</b><ol>' + L.map((l, k) => '<li class="' + (S.pc[i] === k ? (l[1] === 'cs' ? 'k' : 'on') : '') + '">' + esc(l[0]) + '</li>').join('') + '</ol></div>';
    view.innerHTML = '<div class="sysview" style="grid-template-columns:1fr 1fr">' + col(0) + col(1) + '</div><div class="qline"><span class="k">共享变量</span><span class="t">flag[A] = ' + S.flag[0] + '</span><span class="t">flag[B] = ' + S.flag[1] + '</span><span class="t">turn = ' + 'AB'[S.turn] + '</span><span class="k" style="margin-left:1em">临界区里</span>' + (inCS.length ? inCS.map(i => '<span class="t" style="border-color:' + (inCS.length > 1 ? 'var(--red)' : 'var(--l1)') + '">' + 'AB'[i] + '</span>').join('') : '—') + '</div>';
    say.innerHTML = (inCS.length > 1 ? '<b style="color:var(--red)">两个人同时在临界区里！</b>' : '') + S.msg;
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x;
    if (x === 'a') step(0); if (x === 'b') step(1); if (x === 'reset') init();
    if (x === 'lazy') { lazy = !lazy; b.textContent = 'B 不想进：' + (lazy ? '开' : '关'); b.classList.toggle('on', lazy); }
    if (x === 'bad') { init(); if (a === 0) { lazy = true; const lb = $('[data-x="lazy"]', fig); lb.textContent = 'B 不想进：开'; lb.classList.add('on'); S.turn = 0; for (const c of ALG[a].bad) step(c === 'a' ? 0 : 1); } else for (const c of ALG[a].bad) step(c === 'a' ? 0 : 1); draw(); say.innerHTML += ' ' + ALG[a].badSay; return; }
    draw();
  });
  init(); draw();
});
