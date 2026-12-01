/* ---------- 第三部封面：连续放，还是一页一页放 ---------- */
dev('#vsFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const N = 32, EV = [['A', 8], ['B', 6], ['C', 7], ['D', 5], ['-B'], ['-D'], ['E', 9], ['F', 4], ['-A'], ['G', 10], ['H', 6]];
  let k, cont, pag, msg;
  const NAMES = 'ABCDEFGH';
  function reset(){ k = 0; cont = Array(N).fill(null); pag = Array(N).fill(null); msg = '内存空着。'; }
  function step(){
    if (k >= EV.length) return false;
    const e = EV[k++];
    if (e[0][0] === '-') { const n = e[0][1]; cont = cont.map(x => x === n ? null : x); pag = pag.map(x => x === n ? null : x); msg = n + ' 走了，它的格子空出来。'; return true; }
    const [n, sz] = e; let a = '', b = '';
    let run = 0, at = -1;
    for (let i = 0; i < N; i++) { run = cont[i] === null ? run + 1 : 0; if (run === sz) { at = i - sz + 1; break; } }
    if (at >= 0) { for (let i = at; i < at + sz; i++) cont[i] = n; a = '连续：放在第 ' + at + '—' + (at + sz - 1) + ' 格。'; }
    else { const free = cont.filter(x => x === null).length; a = '<b style="color:var(--red)">连续：放不下！</b>空格一共 ' + free + ' 个' + (free >= sz ? '，够，可是没有一段连着的有 ' + sz + ' 个' : '，不够') + '。'; }
    const free2 = pag.map((x, i) => x === null ? i : -1).filter(i => i >= 0);
    if (free2.length >= sz) { free2.slice(0, sz).forEach(i => pag[i] = n); b = '分页：分成 ' + sz + ' 页，放进任意 ' + sz + ' 个空格。'; }
    else b = '<b style="color:var(--red)">分页：也放不下</b>（空格总数不够）。';
    msg = n + ' 来了，要 ' + sz + ' 格。' + a + b; return true;
  }
  function draw(){
    const X0 = 64, cw = 17.5;
    const row = (arr, y, lab) => txt(X0 - 8, y + 16, lab, {a: 'end', s: 12}) + arr.map((x, i) => '<rect x="' + (X0 + i * cw) + '" y="' + y + '" width="' + (cw - 1.5) + '" height="24" rx="2" fill="' + (x ? JOBC[NAMES.indexOf(x) % JOBC.length] : 'var(--paper-2)') + '"/>' + (x ? txt(X0 + i * cw + cw / 2 - 1, y + 16, x, {s: 10, c: 'var(--paper)', halo: false}) : '')).join('');
    let h = row(cont, 18, '连续') + row(pag, 70, '分页');
    h += txt(X0, 120, '下一件事：' + (k < EV.length ? (EV[k][0][0] === '-' ? EV[k][0][1] + ' 要走' : EV[k][0] + ' 要来，要 ' + EV[k][1] + ' 格') : '没有了'), {a: 'start', s: 12, c: 'var(--ink-2)'});
    svg.innerHTML = h;
    say.innerHTML = msg;
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x; if (x === 'next') step(); if (x === 'all') while (step()); if (x === 'reset') reset(); draw(); });
  reset(); draw();
});
