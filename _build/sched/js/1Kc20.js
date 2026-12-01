/* ---------- 第二十章：页面置换 ---------- */
/* 按一串页号算：返回 {faults, rows, miss}（和主线的 refsim 一样） */
function refsimJS(refs, n, alg){
  let frames = [], order = [], use = {}, abit = {}, hand = 0, faults = 0;
  const rows = [], miss = [];
  refs.forEach((r, i) => {
    const hit = frames.includes(r);
    if (hit) { use[r] = i; abit[r] = 1; }
    else {
      faults++;
      if (frames.length < n) frames.push(r);
      else {
        let out;
        if (alg === 'FIFO') out = order.shift();
        else if (alg === 'LRU') out = frames.reduce((a, b) => use[b] < use[a] ? b : a);
        else if (alg === 'OPT') { const fut = refs.slice(i + 1); out = frames.reduce((a, b) => { const fa = fut.indexOf(a), fb = fut.indexOf(b); return (fb < 0 ? 1e9 : fb) > (fa < 0 ? 1e9 : fa) ? b : a; }); }
        const k = frames.indexOf(out); frames[k] = r; order = order.filter(x => x !== out);
      }
      order.push(r); use[r] = i; abit[r] = 1;
    }
    rows.push(frames.slice()); miss.push(!hit);
  });
  return {faults, rows, miss};
}
dev('#deskFig', fig => {
  const view = $('.deskv', fig), say = $('.say', fig);
  const REFS = [3, 1, 4, 1, 5, 2, 6, 5, 3, 5, 8, 9, 7, 9, 3, 2, 3, 8, 4, 6], N = 3;
  let S;
  const reset = () => { S = {i: 0, desk: [], faults: 0, log: [], need: false, last: {}}; advance(); };
  function advance(){
    while (S.i < REFS.length) {
      const r = REFS[S.i];
      if (S.desk.includes(r)) { S.last[r] = S.i; S.log.push('·'); S.i++; continue; }
      if (S.desk.length < N) { S.desk.push(r); S.last[r] = S.i; S.faults++; S.log.push('*'); S.i++; continue; }
      S.need = true; return;
    }
    S.need = false;
  }
  function choose(k){ if (!S.need) return; const r = REFS[S.i]; S.desk[k] = r; S.last[r] = S.i; S.faults++; S.log.push('*'); S.i++; S.need = false; advance(); }
  function draw(){
    const seq = REFS.map((r, i) => '<span class="t" style="' + (i === S.i ? 'border-color:var(--red);border-width:2.5px;' : '') + (i < S.i ? 'background:' + (S.log[i] === '*' ? 'color-mix(in srgb,var(--red) 22%,var(--card))' : 'color-mix(in srgb,var(--grn) 25%,var(--card))') : '') + '">' + r + '</span>').join('');
    const desk = S.desk.map((b, k) => '<button class="btn" data-k="' + k + '" style="min-width:4.2em;font-size:18px"' + (S.need ? '' : ' disabled') + '>📕 ' + b + '</button>').join('');
    view.innerHTML = '<div class="qline"><span class="k">要用的书</span>' + seq + '</div><div class="qline"><span class="k">书桌</span>' + desk + '</div>';
    const ref = n => refsimJS(REFS, N, n).faults;
    if (S.i >= REFS.length) say.innerHTML = '做完了！你一共缺了 <b>' + S.faults + '</b> 次（红色是缺）。比一比：先来先走 ' + ref('FIFO') + ' 次，最久没看的先走 ' + ref('LRU') + ' 次，看未来 ' + ref('OPT') + ' 次（不可能更少了）。';
    else say.innerHTML = '现在要用 <b>' + REFS[S.i] + '</b> 号书，桌上没有，桌子也满了。点桌上的一本，把它放回书架。已经缺了 ' + S.faults + ' 次。';
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-k]'); if (b) { choose(+b.dataset.k); draw(); return; }
    const x = e.target.closest('[data-x]'); if (!x) return;
    if (x.dataset.x === 'reset') reset();
    if (x.dataset.x === 'auto') { while (S.need) { const k = S.desk.reduce((a, bk, j) => S.last[bk] < S.last[S.desk[a]] ? j : a, 0); choose(k); } }
    draw();
  });
  reset(); draw();
});
dev('#eclkFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let S;
  const reset = () => { S = {pages: [{p: 'A', a: 1, m: 0}, {p: 'B', a: 1, m: 1}, {p: 'C', a: 0, m: 1}, {p: 'D', a: 1, m: 0}], hand: 0, next: 5, mark: -1, msg: '四个页框都满了。指针指着 A。'}; };
  const NEW = 'EFGHIJKL';
  $('[data-k="ref"]', fig).innerHTML = [0, 1, 2, 3].map(i => '<button class="btn" data-r="' + i + '">读第 ' + (i + 1) + ' 格</button><button class="btn" data-w="' + i + '">写第 ' + (i + 1) + ' 格</button>').join('');
  function evict(){
    const n = 4, P = S.pages, log = [];
    for (let round = 0; round < 4; round++) {
      const want = round % 2 === 0 ? '(0,0)' : '(0,1)';
      for (let k = 0; k < n; k++) {
        const i = (S.hand + k) % n, p = P[i];
        if (round % 2 === 0 ? (p.a === 0 && p.m === 0) : (p.a === 0 && p.m === 1)) {
          log.push('第 ' + (round + 1) + ' 轮找 ' + want + '：' + p.p + ' 正是，淘汰它' + (p.m ? '（改过，先写回磁盘）' : '（没改过，直接丢）') + '。');
          const nm = NEW[(S.next++ - 5) % NEW.length]; P[i] = {p: nm, a: 1, m: 0}; S.hand = (i + 1) % n; S.mark = i;
          S.msg = log.join(' ') + ' 新页 ' + nm + ' 放进这一格，指针指向下一格。'; return;
        }
        if (round % 2 === 1) p.a = 0;
      }
      log.push('第 ' + (round + 1) + ' 轮找 ' + want + '：扫了一圈没有' + (round % 2 === 1 ? '，顺手把所有访问位清成 0' : '') + '。');
    }
  }
  function draw(){
    const cx = 320, cy = 105, R = 72;
    let h = '<circle cx="' + cx + '" cy="' + cy + '" r="' + R + '" fill="none" stroke="var(--rule)" stroke-dasharray="4 4"/>';
    S.pages.forEach((p, i) => { const ang = -Math.PI / 2 + i * Math.PI / 2, x = cx + R * Math.cos(ang), y = cy + R * Math.sin(ang);
      h += '<rect x="' + (x - 34) + '" y="' + (y - 22) + '" width="68" height="44" rx="6" fill="' + (i === S.mark ? 'color-mix(in srgb,var(--l1) 30%,var(--card))' : 'var(--card)') + '" stroke="var(--main)" stroke-width="1.5"/>' + txt(x, y - 3, '第 ' + (i + 1) + ' 格：' + p.p, {s: 11.5, w: 1}) + txt(x, y + 14, '(' + p.a + ', ' + p.m + ')', {s: 12, mono: 1, c: p.a ? 'var(--red)' : 'var(--ink-2)'}); });
    const ang = -Math.PI / 2 + S.hand * Math.PI / 2;
    h += '<line x1="' + cx + '" y1="' + cy + '" x2="' + (cx + (R - 30) * Math.cos(ang)) + '" y2="' + (cy + (R - 30) * Math.sin(ang)) + '" stroke="var(--red)" stroke-width="3" stroke-linecap="round"/><circle cx="' + cx + '" cy="' + cy + '" r="4" fill="var(--red)"/>';
    h += txt(20, 200, '(访问位 A, 修改位 M)', {a: 'start', s: 11, c: 'var(--ink-3)'});
    svg.innerHTML = h; say.innerHTML = S.msg;
  }
  fig.addEventListener('click', e => {
    const r = e.target.closest('[data-r],[data-w]'); if (r) { const i = +(r.dataset.r || r.dataset.w), p = S.pages[i]; p.a = 1; if (r.dataset.w !== undefined) p.m = 1; S.mark = -1; S.msg = (r.dataset.w !== undefined ? '写' : '读') + '了 ' + p.p + '：硬件把它的 A 置 1' + (r.dataset.w !== undefined ? '，M 也置 1' : '') + '。'; draw(); return; }
    const x = e.target.closest('[data-x]'); if (!x) return; if (x.dataset.x === 'evict') evict(); else reset(); draw();
  });
  reset(); draw();
});
