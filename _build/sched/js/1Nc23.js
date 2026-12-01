/* ---------- 第二十三章：分配和空闲空间 ---------- */
dev('#allocFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const M = ['连续', '隐式链接', 'FAT', '索引'];
  const OTHER = [0, 1, 2, 18, 19, 22, 23, 28, 35, 36];
  let m = 0, S;
  const reset = () => { S = {blocks: m === 0 ? [12, 13, 14, 15, 16, 17] : [3, 17, 9, 25, 31, 14], idx: 20, hl: [], msg: '一个 6 块的文件。灰色是别的文件占着的。'}; };
  btnRow($('[data-k="m"]', fig), M, 0, i => { m = i; reset(); draw(); });
  const used = () => new Set(OTHER.concat(S.blocks, m === 3 ? [S.idx] : []));
  function read(k){
    const b = S.blocks[k - 1];
    if (m === 0) { S.hl = [b]; S.msg = '连续：第 ' + k + ' 块就在 起始块 ' + S.blocks[0] + ' + ' + (k - 1) + ' = ' + b + '。读 1 次磁盘。'; }
    if (m === 1) { S.hl = S.blocks.slice(0, k); S.msg = '隐式链接：下一块的块号写在上一块的末尾，只能从第 1 块顺着读：' + S.hl.join(' → ') + '，读 ' + k + ' 次磁盘。'; }
    if (m === 2) { S.hl = [b]; S.msg = '显式链接（FAT）：“下一块是谁”都在内存里的 FAT 表上，在内存里顺着找 ' + (k - 1) + ' 步，查到第 ' + k + ' 块是 ' + b + '。只读 1 次磁盘。'; }
    if (m === 3) { S.hl = [S.idx, b]; S.msg = '索引：先读索引块 ' + S.idx + '，里面第 ' + k + ' 项是 ' + b + '，再读它：2 次磁盘（索引块已经在内存里的话，1 次）。'; }
  }
  function grow(){
    if (m === 0) { const nx = S.blocks[S.blocks.length - 1] + 1; if (used().has(nx)) { S.hl = [nx]; S.msg = '连续：后面一块（' + nx + '）被别的文件占了！要么整个文件搬到一段更长的空地上，要么写不进去。'; return; } }
    const u = used(); let f = 4; while (u.has(f)) f++;
    S.blocks.push(f); S.hl = [f];
    S.msg = m === 1 ? '隐式链接：随便找一块空的（' + f + '），在原来最后一块的末尾写上它的块号。' : m === 2 ? 'FAT：随便找一块空的（' + f + '），在 FAT 里把原来最后一块的“下一块”改成它。' : m === 3 ? '索引：随便找一块空的（' + f + '），在索引块里多写一项。' : '连续：后面正好空着，接上。';
  }
  function draw(){
    const u = used(), cw = 58, X0 = 30;
    let h = '';
    for (let i = 0; i < 40; i++) {
      const x = X0 + (i % 10) * cw, y = 10 + Math.floor(i / 10) * 34, mine = S.blocks.indexOf(i), isIdx = m === 3 && i === S.idx;
      const fill = S.hl.includes(i) ? 'color-mix(in srgb,var(--red) 35%,var(--card))' : mine >= 0 ? 'color-mix(in srgb,var(--l2) 30%,var(--card))' : isIdx ? 'color-mix(in srgb,var(--ter) 30%,var(--card))' : OTHER.includes(i) ? 'var(--paper-2)' : 'var(--card)';
      h += '<rect x="' + x + '" y="' + y + '" width="' + (cw - 4) + '" height="30" rx="3" fill="' + fill + '" stroke="var(--rule)"/>' + txt(x + 12, y + 12, i, {s: 9.5, c: 'var(--ink-3)'}) + (mine >= 0 ? txt(x + cw / 2, y + 22, '第' + (mine + 1) + '块', {s: 11}) : isIdx ? txt(x + cw / 2, y + 22, '索引', {s: 11}) : '');
    }
    if (m === 2) h += txt(X0, 154, 'FAT（内存里）：' + S.blocks.map((b, i) => b + '→' + (S.blocks[i + 1] !== undefined ? S.blocks[i + 1] : '完')).join('  '), {a: 'start', s: 11, c: 'var(--ink-2)'});
    if (m === 3) h += txt(X0, 154, '索引块 ' + S.idx + ' 里：' + S.blocks.join(', '), {a: 'start', s: 11, c: 'var(--ink-2)'});
    if (m === 1) h += txt(X0, 154, '目录里只记第一块 ' + S.blocks[0] + ' 和最后一块 ' + S.blocks[S.blocks.length - 1], {a: 'start', s: 11, c: 'var(--ink-2)'});
    if (m === 0) h += txt(X0, 154, '目录里记：起始块 ' + S.blocks[0] + '，长度 ' + S.blocks.length, {a: 'start', s: 11, c: 'var(--ink-2)'});
    svg.innerHTML = h; say.innerHTML = S.msg;
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x; if (x === 'r1') read(1); if (x === 'r5') read(5); if (x === 'grow') grow(); if (x === 'reset') reset(); draw(); });
  reset(); draw();
});
dev('#grpFig', fig => {
  const view = $('.grpv', fig), say = $('.say', fig);
  const N = 4;
  let S;
  function reset(){
    S = {stack: [0], disk: {}, given: [], msg: ''};
    for (let b = 22; b >= 10; b--) fr(b, true);
    S.msg = '空闲块 10—22 一共 13 块，已经按成组链接排好：超级块的栈里是第一组。';
  }
  function fr(b, quiet){
    if (S.stack.length === N) { S.disk[b] = S.stack.slice(); S.stack = [b]; if (!quiet) S.msg = '回收 ' + b + '：栈满了。把整个栈写进 ' + b + ' 号块（它成了新组长），栈里只剩 ' + b + '。'; }
    else { S.stack.push(b); if (!quiet) S.msg = '回收 ' + b + '：栈没满，压进栈。'; }
  }
  function alloc(){
    const b = S.stack.pop();
    if (!S.stack.length) {
      if (b === 0) { S.stack = [0]; S.msg = '<b style="color:var(--red)">没有空闲块了。</b>'; return; }
      S.stack = S.disk[b]; delete S.disk[b];
      S.msg = '分配：栈里只剩栈底的 ' + b + ' 号了，它是下一组的组长。先把它记着的下一组（' + S.stack.join('、') + '）读进栈，再把 ' + b + ' 分出去。';
    } else S.msg = '分配：从栈顶拿走 ' + b + ' 号。';
    S.given.push(b);
  }
  function draw(){
    const st = '<div class="qline"><span class="k">超级块的栈</span>' + S.stack.map((b, i) => '<span class="t"' + (i === 0 ? ' style="border-color:var(--ter)"' : '') + '>' + (b === 0 ? '0（没有下一组）' : b) + (i === 0 && b ? '（组长）' : '') + '</span>').join('') + '<span class="dim" style="font-size:12px">← 栈顶在右</span></div>';
    const chain = Object.entries(S.disk).map(([b, c]) => '<div class="qline"><span class="k">' + b + ' 号块记着</span>' + c.map(x => '<span class="t">' + (x === 0 ? '0' : x) + '</span>').join('') + '</div>').join('');
    view.innerHTML = st + chain + '<div class="qline"><span class="k">已分配</span>' + (S.given.join('、') || '—') + '</div>';
    say.innerHTML = S.msg;
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x; if (x === 'alloc') alloc(); if (x === 'free') { if (S.given.length) fr(S.given.pop()); else S.msg = '还没分配过。'; } if (x === 'reset') reset(); draw(); });
  reset(); draw();
});
