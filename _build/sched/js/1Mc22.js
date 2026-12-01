/* ---------- 第二十二章：文件和目录 ---------- */
dev('#fdFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let S;
  const reset = () => { S = {procs: [{n: '甲', fds: {}}, {n: '乙', fds: {}}], oft: [], msg: '还没有人打开文件。日记是 5 号卡，内容“今天写了一个内核。”'}; };
  const TEXT = '今天写了一个内核。';
  function open(p){ S.oft.push({off: 0, ref: 1}); const fd = 3 + Object.keys(S.procs[p].fds).length; S.procs[p].fds[fd] = S.oft.length - 1; S.msg = S.procs[p].n + ' open("/home/日记")：系统打开文件表加一行（位置 0），' + S.procs[p].n + '的 ' + fd + ' 号指向它。'; }
  function read(p){ const P = S.procs[p]; const fd = Object.keys(P.fds)[0]; if (fd === undefined) { S.msg = P.n + '还没打开文件。'; return; } const e = S.oft[P.fds[fd]]; const got = TEXT.slice(e.off, e.off + 4); e.off = Math.min(TEXT.length, e.off + 4); S.msg = P.n + '读 ' + fd + ' 号的 4 个字：“' + got + '”。打开文件表那一行的位置变成 ' + e.off + (e.ref > 1 ? '，和共用这一行的人一起变了。' : '。'); }
  function fork(){ const A = S.procs[0]; if (!Object.keys(A.fds).length) { S.msg = '甲还没打开文件，先打开再 fork 更有意思。'; return; } if (S.procs[2]) { S.msg = '已经有孩子了。'; return; } const kid = {n: '甲的孩子', fds: Object.assign({}, A.fds)}; Object.values(kid.fds).forEach(i => S.oft[i].ref++); S.procs.push(kid); S.msg = 'fork：孩子抄了一份甲的描述符表，指向打开文件表里的同一行（引用数变成 ' + S.oft[Object.values(kid.fds)[0]].ref + '）。'; }
  function draw(){
    let h = '<defs><marker id="arF" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ink-3)"/></marker></defs>';
    h += txt(80, 14, '文件描述符表', {s: 11.5, c: 'var(--ink-3)'}) + txt(330, 14, '系统打开文件表', {s: 11.5, c: 'var(--ink-3)'}) + txt(565, 14, '档案卡', {s: 11.5, c: 'var(--ink-3)'});
    h += '<rect x="510" y="80" width="110" height="60" rx="6" fill="var(--card)" stroke="var(--ter)" stroke-width="2"/>' + txt(565, 104, '5 号卡 · 日记', {s: 12, w: 1}) + txt(565, 124, '9 个字', {s: 11, c: 'var(--ink-2)'});
    S.oft.forEach((e, i) => { const y = 30 + i * 50; h += '<rect x="270" y="' + y + '" width="120" height="40" rx="5" fill="var(--card)" stroke="var(--main)" stroke-width="1.5"/>' + txt(330, y + 17, '位置 ' + e.off, {s: 12}) + txt(330, y + 33, '引用 ' + e.ref + '　卡 5', {s: 10.5, c: 'var(--ink-3)'}) + '<line x1="390" y1="' + (y + 20) + '" x2="508" y2="110" stroke="var(--ink-3)" marker-end="url(#arF)"/>'; });
    S.procs.forEach((p, pi) => { const y = 30 + pi * 60; h += '<rect x="20" y="' + y + '" width="120" height="48" rx="5" fill="var(--card)" stroke="var(--rule)"/>' + txt(80, y + 14, p.n, {s: 11.5, w: 1}); const fds = Object.entries(p.fds); h += txt(80, y + 32, '0 键盘　1 屏幕' + (fds.length ? '' : ''), {s: 9.5, c: 'var(--ink-3)'});
      fds.forEach(([fd, i]) => { h += txt(132, y + 44, fd + ' →', {a: 'end', s: 11, c: 'var(--l2)'}) + '<line x1="140" y1="' + (y + 40) + '" x2="268" y2="' + (50 + i * 50) + '" stroke="var(--l2)" marker-end="url(#arF)"/>'; }); });
    svg.innerHTML = h; say.innerHTML = S.msg;
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x;
    if (x === 'openA') open(0); if (x === 'openB') open(1); if (x === 'readA') read(0); if (x === 'readC') { if (S.procs[2]) read(2); else S.msg = '还没有孩子。'; } if (x === 'fork') fork(); if (x === 'reset') reset(); draw(); });
  reset(); draw();
});
dev('#isqFig', fig => {
  const kvb = $('.kv', fig);
  slider('isN', v => Math.round(Math.pow(10, v)).toLocaleString() + ' 条', v => {
    const N = Math.round(Math.pow(10, v));
    kv(kvb, [['顺序文件', '约 ' + Math.round(N / 2).toLocaleString() + ' 次'], ['一级索引顺序', '约 ' + Math.round(Math.sqrt(N)).toLocaleString() + ' 次'], ['两级索引顺序', '约 ' + Math.round(1.5 * Math.cbrt(N)).toLocaleString() + ' 次']]);
  });
});
