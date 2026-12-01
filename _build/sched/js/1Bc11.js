/* ---------- 第十一章：信号量 ---------- */
dev('#semFig', fig => {
  const view = $('.semv', fig), say = $('.say', fig);
  let init = 3, S;
  btnRow($('[data-k="init"]', fig), ['0 个车位', '1 个车位', '2 个车位', '3 个车位'], 3, i => { init = i; reset(); draw(); });
  const reset = () => { S = {v: init, park: [], q: [], next: 1, msg: '牌子上写着 ' + init + '。'}; };
  function P(){
    const car = S.next++;
    S.v--;
    if (S.v < 0) { S.q.push(car); S.msg = car + ' 号车来了：牌子减一变成 ' + S.v + '，是负的，没位子，到门口排队。'; }
    else { S.park.push(car); S.msg = car + ' 号车来了：牌子减一变成 ' + S.v + '，开进去。'; }
  }
  function V(){
    if (!S.park.length) { S.msg = '停车场里没有车，没法“走一辆”。（真的信号量不管这个：V 多了，牌子就会比车位还多，这是程序写错了。）'; return; }
    const car = S.park.shift();
    S.v++;
    if (S.v <= 0 && S.q.length) { const w = S.q.shift(); S.park.push(w); S.msg = car + ' 号车开走：牌子加一变成 ' + S.v + '，不大于 0，说明有人在等，叫队头的 ' + w + ' 号车开进来。'; }
    else S.msg = car + ' 号车开走：牌子加一变成 ' + S.v + '。没人等。';
  }
  function draw(){
    const carH = n => '<span class="t" style="border-color:var(--l2)">🚗 ' + n + '</span>';
    view.innerHTML = '<div class="qline"><span class="k">牌子</span><b style="font-size:28px;font-family:var(--f-mono);color:' + (S.v < 0 ? 'var(--red)' : 'var(--main)') + '">' + S.v + '</b></div>' +
      '<div class="qline"><span class="k">停着的车</span>' + (S.park.map(carH).join('') || '—') + '</div>' +
      '<div class="qline"><span class="k">门口排队</span>' + (S.q.map(carH).join('') || '—') + '</div>';
    say.innerHTML = S.msg;
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x; if (x === 'p') P(); if (x === 'v') V(); if (x === 'reset') reset(); draw(); });
  reset(); draw();
});
dev('#precFig', fig => {
  const svg = $('svg', fig), code = $('.precode', fig);
  const G = [
    {n: '洗菜、切菜、炒菜', nodes: {'洗': [120, 105], '切': [320, 105], '炒': [520, 105]}, edges: [['洗', '切'], ['切', '炒']]},
    {n: '六个语句', nodes: {S1: [70, 105], S2: [210, 50], S3: [210, 160], S4: [370, 30], S5: [370, 110], S6: [560, 105]}, edges: [['S1', 'S2'], ['S1', 'S3'], ['S2', 'S4'], ['S2', 'S5'], ['S3', 'S6'], ['S4', 'S6'], ['S5', 'S6']]}
  ];
  let g = 0, sel = null;
  btnRow($('[data-k="g"]', fig), G.map(x => x.n), 0, i => { g = i; sel = null; draw(); });
  function draw(){
    const gr = G[g], names = 'abcdefghij';
    let h = '<defs><marker id="arP" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ink-3)"/></marker></defs>';
    gr.edges.forEach(([a, b], k) => { const A = gr.nodes[a], B = gr.nodes[b], dx = B[0] - A[0], dy = B[1] - A[1], d = Math.hypot(dx, dy); const x1 = A[0] + dx / d * 30, y1 = A[1] + dy / d * 22, x2 = B[0] - dx / d * 30, y2 = B[1] - dy / d * 22; const hot = sel === a || sel === b; h += '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" stroke="' + (hot ? 'var(--red)' : 'var(--ink-3)') + '" stroke-width="' + (hot ? 2.2 : 1.3) + '" marker-end="url(#arP)"/>' + txt((x1 + x2) / 2, (y1 + y2) / 2 - 5, names[k], {s: 12, c: hot ? 'var(--red)' : 'var(--ink-2)', w: 1, mono: 1}); });
    Object.entries(gr.nodes).forEach(([n, p]) => { const on = n === sel; h += '<g data-n="' + n + '" style="cursor:pointer"><rect x="' + (p[0] - 30) + '" y="' + (p[1] - 18) + '" width="60" height="36" rx="18" fill="' + (on ? 'var(--main)' : 'var(--card)') + '" stroke="var(--main)" stroke-width="1.5"/>' + txt(p[0], p[1] + 5, n, {s: 13, c: on ? 'var(--paper)' : 'var(--ink)', halo: false}) + '</g>'; });
    svg.innerHTML = h;
    const lines = ['semaphore ' + gr.edges.map((e, k) => names[k] + ' = 0').join(', ') + ';'];
    Object.keys(gr.nodes).forEach(n => {
      if (sel && n !== sel) return;
      const ins = gr.edges.map((e, k) => e[1] === n ? 'P(' + names[k] + ');' : '').filter(Boolean), outs = gr.edges.map((e, k) => e[0] === n ? 'V(' + names[k] + ');' : '').filter(Boolean);
      lines.push(n + '：' + ins.concat([n + ';']).concat(outs).join(' '));
    });
    code.textContent = lines.join('\n') + (sel ? '' : '\n（点一个结点只看它）');
  }
  svg.addEventListener('click', e => { const n = e.target.closest('[data-n]'); sel = n && n.dataset.n !== sel ? n.dataset.n : null; draw(); });
  draw();
});
