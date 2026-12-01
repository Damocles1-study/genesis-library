/* ---------- 第十八章：分段、共享和保护 ---------- */
dev('#cowFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let S;
  function reset(){ S = {forked: false, pt: {p: [0, 1, 2, 3], c: null}, ro: {p: [0, 0, 0, 0], c: null}, frames: [{n: 1}, {n: 1}, {n: 1}, {n: 1}], copies: 0, msg: '一个进程，4 页数据，各占一个页框。'}; }
  function fork(){
    if (S.forked) { S.msg = '这个演示只 fork 一次。'; return; }
    S.forked = true; S.pt.c = S.pt.p.slice(); S.ro.p = [1, 1, 1, 1]; S.ro.c = [1, 1, 1, 1];
    S.frames.forEach(f => f.n++);
    S.msg = 'fork：只复制页表。孩子的 4 行指向同样的 4 个页框；父子两边都临时标成只读（锁头），每个页框的引用计数变成 2。一个页框也没多占。';
  }
  function write(who, k){
    if (who === 'c' && !S.forked) { S.msg = '还没有孩子，先点 fork。'; return; }
    const pt = S.pt[who], ro = S.ro[who], f = pt[k], name = who === 'p' ? '父亲' : '孩子';
    if (!ro[k]) { S.msg = name + '写第 ' + k + ' 页：这一页可以写，直接写，不用内核插手。'; return; }
    if (S.frames[f].n > 1) {
      S.frames[f].n--; S.frames.push({n: 1}); pt[k] = S.frames.length - 1; ro[k] = 0; S.copies++;
      S.msg = name + '写第 ' + k + ' 页：小芯报“写保护”。内核一看是写时复制、引用计数 2：给' + name + '复印一个新页框（' + pt[k] + ' 号），改成能写，再把那条写指令重做一遍。';
    } else { ro[k] = 0; S.msg = name + '写第 ' + k + ' 页：报“写保护”。可这个页框只剩' + name + '自己在用（计数 1），不用复制，直接改成能写。'; }
  }
  function draw(){
    const fx = i => 125 + i * 50, used = S.frames.filter(f => f.n > 0).length;
    let h = '';
    const pt = (who, x, lab) => {
      if (!S.pt[who]) return '';
      let s = txt(x + 40, 16, lab, {s: 12, w: 1});
      S.pt[who].forEach((f, k) => { const y = 26 + k * 36; s += '<rect x="' + x + '" y="' + y + '" width="80" height="28" rx="3" fill="var(--card)" stroke="var(--rule)"/>' + txt(x + 24, y + 19, '第 ' + k + ' 页', {s: 11}) + (S.ro[who][k] ? txt(x + 64, y + 19, '🔒', {s: 12, halo: false}) : '');
        const tx = fx(f) + 20, ty = 165, sx0 = who === 'p' ? x + 80 : x;
        s += '<path d="M' + sx0 + ' ' + (y + 14) + ' C ' + (who === 'p' ? sx0 + 40 : sx0 - 40) + ' ' + (y + 14) + ', ' + tx + ' ' + (ty - 40) + ', ' + tx + ' ' + ty + '" fill="none" stroke="' + (who === 'p' ? 'var(--l2)' : 'var(--ter)') + '" stroke-width="1.4" opacity=".8"/>'; });
      return s;
    };
    S.frames.forEach((f, i) => { if (!f.n) return; h += '<rect x="' + fx(i) + '" y="165" width="40" height="40" rx="4" fill="' + (f.n > 1 ? 'color-mix(in srgb,var(--l1) 35%,var(--card))' : 'var(--card)') + '" stroke="var(--main)" stroke-width="1.5"/>' + txt(fx(i) + 20, 183, i + '号', {s: 11}) + txt(fx(i) + 20, 198, '计数 ' + f.n, {s: 9.5, c: 'var(--ink-3)'}); });
    h += txt(fx(0) - 8, 190, '页框', {a: 'end', s: 12, c: 'var(--ink-3)'}); h += '' + txt(0, 0, '', {a: 'start', s: 12, c: 'var(--ink-3)'});
    h += pt('p', 20, '父亲的页表') + pt('c', 540, '孩子的页表');
    svg.innerHTML = h;
    say.innerHTML = S.msg + ' 现在一共占 ' + used + ' 个页框，真的复制了 ' + S.copies + ' 页。';
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x],[data-w]'); if (!b) return; if (b.dataset.x === 'fork') fork(); else if (b.dataset.x === 'reset') reset(); else write(b.dataset.w[0], +b.dataset.w[1]); draw(); });
  reset(); draw();
});
