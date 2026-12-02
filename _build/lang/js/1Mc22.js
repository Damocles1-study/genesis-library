/* ---------- 第二十二章：改成 SSA；支配和边界 ---------- */
dev('#ssaFig', fig => {
  const S = LANG4.ssa, A = $('[data-k="a"]', fig), B = $('[data-k="b"]', fig), say = $('.say', fig);
  A.innerHTML = tacHtml(S.before);
  B.innerHTML = S.after.map(l => /:$/.test(l) ? '<div class="lb">' + esc(l) + '</div>' : '<div' + (/φ/.test(l) ? ' class="hi"' : '') + '>    ' + esc(l) + '</div>').join('');
  const n = S.after.filter(l => /φ/.test(l)).length;
  say.textContent = '一共 ' + n + ' 个 φ，都在循环头 L1 上：i、a、b 在循环前和循环里各被赋值一次。t、t1 这些临时变量只在一块里用，进循环头时不活跃，所以不用放 φ（剪枝的 SSA）。B0_、B2_ 是为了让每一块都有名字，自动加上的标号。';
});
dev('#domFig', fig => {
  const D = LANG4.dom, svg = $('svg', fig), say = $('.say', fig);
  const idom = D.idom, df = D.df;
  const dominates = (a, b) => { let x = b; for (let g = 0; g < 50; g++) { if (x === a) return true; const p = idom[x]; if (p === undefined || p === x) return x === a; x = p; } return false; };
  let pick = 2;
  const draw = () => {
    cfgSvg(svg, D.blocks, {hi: b => b.k !== pick && dominates(pick, b.k), note: b => (b.k === pick ? '  ← 选中' : df[pick].includes(b.k) ? '  ← 边界' : '') + (b.k ? '  idom=B' + idom[b.k] : '')});
    // 给边界的块画红框
    df[pick].forEach(k => { const rects = svg.querySelectorAll('rect'); const r = rects[k]; if (r) { r.setAttribute('stroke', 'var(--red)'); r.setAttribute('stroke-width', '3'); } });
    const dom = D.blocks.filter(b => b.k !== pick && dominates(pick, b.k)).map(b => 'B' + b.k);
    say.textContent = 'B' + pick + ' 支配：' + (dom.join('、') || '（没有别的块）') + '。支配边界：' + (df[pick].map(k => 'B' + k).join('、') || '空') + '。在 B' + pick + ' 里给变量赋值，φ 就放在边界上。点别的块试试。';
  };
  svg.addEventListener('click', e => { const r = e.target.closest('rect'); if (!r) return; const i = [...svg.querySelectorAll('rect')].indexOf(r); if (i >= 0) { pick = D.blocks[i].k; draw(); } });
  draw();
});
