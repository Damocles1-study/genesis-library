/* ---------- 第十四章：死锁 ---------- */
dev('#ragFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  /* 每个场景：资源 [名字, 个数]；alloc[i][j] 进程 i 拿着资源 j 几个；req[i][j] 还要几个 */
  const SC = [
    {n: '三个人绕一圈', R: [['R1', 1], ['R2', 1], ['R3', 1]], alloc: [[1, 0, 0], [0, 1, 0], [0, 0, 1]], req: [[0, 1, 0], [0, 0, 1], [1, 0, 0]], s: '每类资源只有一个，P1 → R2 → P2 → R3 → P3 → R1 → P1 绕成一圈：一定死锁。'},
    {n: '有圈，但不死锁', R: [['R1', 2], ['R2', 1]], alloc: [[1, 0], [0, 1], [1, 0]], req: [[0, 1], [1, 0], [0, 0]], s: 'P1 → R2 → P2 → R1 → P1 也绕成一圈，可 R1 有两个，另一个在 P3 手里，P3 什么也不要，能做完、还回 R1。'},
    {n: '没有圈', R: [['R1', 1], ['R2', 1], ['R3', 1]], alloc: [[1, 0, 0], [0, 1, 0], [0, 0, 0]], req: [[0, 1, 0], [0, 0, 1], [0, 0, 0]], s: 'P1 等 P2，P2 等 R3（空着），没有圈。'}
  ];
  let k = 0, S;
  btnRow($('[data-k="sc"]', fig), SC.map(x => x.n), 0, i => { k = i; reset(); draw(); });
  function reset(){ const c = SC[k]; S = {alloc: c.alloc.map(r => r.slice()), req: c.req.map(r => r.slice()), done: c.alloc.map(() => false), msg: c.s}; }
  const avail = () => SC[k].R.map((r, j) => r[1] - S.alloc.reduce((s, a) => s + a[j], 0));
  function step(){
    const av = avail();
    const i = S.done.findIndex((d, i) => !d && S.req[i].every((x, j) => x <= av[j]));
    if (i < 0) { const left = S.done.map((d, i) => d ? '' : 'P' + (i + 1)).filter(Boolean); S.msg = left.length ? '找不到能做完的进程了：<b style="color:var(--red)">' + left.join('、') + ' 死锁</b>（图不能完全化简）。' : '所有边都消掉了：可以完全化简，没有死锁。'; return; }
    S.done[i] = true; S.alloc[i] = S.alloc[i].map(() => 0); S.req[i] = S.req[i].map(() => 0);
    S.msg = 'P' + (i + 1) + ' 要的东西现在都能给它：让它做完，把手里的资源全还回来，它的边都消掉。';
  }
  function draw(){
    const c = SC[k], np = c.alloc.length, nr = c.R.length;
    const px = i => 110 + i * (420 / Math.max(1, np - 1)), rx = j => 160 + j * (320 / Math.max(1, nr - 1));
    const PY = 50, RY = 175;
    let h = '<defs><marker id="arR" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ink-2)"/></marker><marker id="arQ" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--red)"/></marker></defs>';
    for (let i = 0; i < np; i++) for (let j = 0; j < nr; j++) {
      for (let a = 0; a < S.alloc[i][j]; a++) { const off = a * 8 - 4; h += '<line x1="' + (rx(j) + off) + '" y1="' + (RY - 22) + '" x2="' + (px(i) + off) + '" y2="' + (PY + 24) + '" stroke="var(--ink-2)" stroke-width="1.6" marker-end="url(#arR)"/>'; }
      for (let a = 0; a < S.req[i][j]; a++) { h += '<line x1="' + (px(i) + 10) + '" y1="' + (PY + 22) + '" x2="' + (rx(j) + 10) + '" y2="' + (RY - 24) + '" stroke="var(--red)" stroke-width="1.6" stroke-dasharray="5 3" marker-end="url(#arQ)"/>'; }
    }
    for (let i = 0; i < np; i++) h += '<circle cx="' + px(i) + '" cy="' + PY + '" r="22" fill="' + (S.done[i] ? 'var(--paper-2)' : 'var(--card)') + '" stroke="' + (S.done[i] ? 'var(--ink-3)' : 'var(--main)') + '" stroke-width="2"/>' + txt(px(i), PY + 5, 'P' + (i + 1), {s: 13, w: 1, c: S.done[i] ? 'var(--ink-3)' : 'var(--ink)'}) + (S.done[i] ? txt(px(i), PY - 28, '做完了', {s: 10.5, c: 'var(--ink-3)'}) : '');
    c.R.forEach((r, j) => { h += '<rect x="' + (rx(j) - 28) + '" y="' + (RY - 20) + '" width="56" height="40" rx="4" fill="var(--card)" stroke="var(--ter)" stroke-width="2"/>' + txt(rx(j), RY + 36, r[0] + '（' + r[1] + ' 个）', {s: 11.5}); for (let a = 0; a < r[1]; a++) h += '<circle cx="' + (rx(j) - (r[1] - 1) * 7 + a * 14) + '" cy="' + RY + '" r="4.5" fill="var(--ter)"/>'; });
    h += txt(10, 222, '实线：分给了谁　红虚线：在要', {a: 'start', s: 11, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    say.innerHTML = S.msg + ' 现在空着的：' + c.R.map((r, j) => r[0] + ' ' + avail()[j] + ' 个').join('，') + '。';
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; if (b.dataset.x === 'step') step(); else reset(); draw(); });
  reset(); draw();
});
