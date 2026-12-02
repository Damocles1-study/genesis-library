/* ---------- 第二十一章：优化前后；循环里哪些不变 ---------- */
dev('#optFig', fig => {
  const O = LANG4.opt, src = $('[data-k="src"]', fig), A = $('[data-k="a"]', fig), B = $('[data-k="b"]', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const lines = LANG4.island ? null : null;
  const fillSrc = 'fn fill(w: int, h: int) {\n    var y = 0;\n    while y < h {\n        var x = 0;\n        while x < w {\n            grid[y * w + x] = (w * h - (y * w + x)) % 7;\n            x = x + 1;\n        }\n        y = y + 1;\n    }\n}';
  src.innerHTML = daoHighlight(fillSrc);
  // 被挪到循环前面的：优化以后出现在第一个标号之前、或两个标号之间的“外层”的乘法
  const moved = new Set(); let depth = 0;
  O.after.forEach((l, i) => { if (/^L\d+:$/.test(l)) depth++; if (/ \* /.test(l) && i < O.after.indexOf('L3:')) moved.add(i); });
  A.innerHTML = tacHtml(O.before);
  B.innerHTML = O.after.map((l, i) => /:$/.test(l) ? '<div class="lb">' + esc(l) + '</div>' : '<div' + (moved.has(i) ? ' class="hi"' : '') + '>    ' + esc(l) + '</div>').join('');
  kv(kvb, Object.entries(O.stat).map(([k, v]) => [k, v + ' 处']).concat([['三地址码', O.before.length + ' → ' + O.after.length + ' 行'], ['小芯（LOOP21）', LANG4.bench.LOOP21['19'].steps + ' → ' + LANG4.bench.LOOP21['21'].steps + ' 条']]));
  say.textContent = 'w * h 和 y * w 被挪到了循环前面（高亮）：w * h 在两层循环里都不变，挪到了最外面；y * w 只在里层不变，挪到了里层循环前面。原来算了两遍的 y * w + x 也只算一遍了。';
});
dev('#invFig', fig => {
  const O = LANG4.opt.before, code = $('[data-k="code"]', fig), say = $('.say', fig);
  const a = O.indexOf('L3:'), b = O.indexOf('goto L3'); const L = O.slice(a, b + 1);
  const defined = new Set(L.map(l => (l.match(/^(\w+) = /) || [])[1]).filter(Boolean));
  const inv = new Set(); let ch = true;
  while (ch) { ch = false; L.forEach((l, i) => { const m = l.match(/^(\w+) = (\w+) (\S+) (\w+)$/); if (!m || inv.has(i) || m[3] === '/' || m[3] === '%') return;
    const ok = [m[2], m[4]].every(x => /^-?\d+$/.test(x) || !defined.has(x) || L.some((l2, j) => inv.has(j) && l2.startsWith(x + ' = '))); if (ok) { inv.add(i); ch = true; } }); }
  let pick = new Set(), checked = false;
  const draw = () => { code.innerHTML = L.map((l, i) => '<div data-i="' + i + '" style="' + (pick.has(i) ? 'background:var(--hl);' : '') + (checked && inv.has(i) ? 'outline:2px solid var(--l1);' : '') + (checked && pick.has(i) && !inv.has(i) ? 'outline:2px solid var(--red);' : '') + '">' + (/:$/.test(l) ? '<span class="lb">' + esc(l) + '</span>' : '    ' + esc(l)) + '</div>').join(''); };
  code.addEventListener('click', e => { const d = e.target.closest('[data-i]'); if (!d || checked) return; const i = +d.dataset.i; pick.has(i) ? pick.delete(i) : pick.add(i); draw(); });
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'reset') { pick = new Set(); checked = false; draw(); say.textContent = '点出你认为不变的行。'; return; }
    checked = true; draw(); const right = [...pick].filter(i => inv.has(i)).length, wrong = [...pick].filter(i => !inv.has(i)).length;
    say.textContent = '不变的一共 ' + inv.size + ' 行（绿框）：' + [...inv].map(i => L[i]).join('；') + '。你点对了 ' + right + ' 行' + (wrong ? '，点错了 ' + wrong + ' 行（红框）：用到了 x 或者用到了循环里算出来的临时变量，每一圈都不一样。' : '。'); });
  draw(); say.textContent = '点出你认为不变的行。';
});
