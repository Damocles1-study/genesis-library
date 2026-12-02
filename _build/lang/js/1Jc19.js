/* ---------- 第十九章：切成基本块；窥孔前后 ---------- */
/* 画一张控制流图：blocks = [{k, label, code: [行], succ: [块号]}] */
function cfgSvg(svg, blocks, opt){
  opt = opt || {}; const W = 250, LH = 17, X = 14;
  let y = 10; const pos = {};
  blocks.forEach(b => { const h = 22 + Math.max(1, b.code.length) * LH; pos[b.k] = {y, h}; y += h + 22; });
  const H = y + 4; let lane = 0;
  let s = '<defs><marker id="cfgah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" fill="var(--ink-2)"/></marker></defs>';
  blocks.forEach(b => { const p = pos[b.k]; const hi = opt.hi && opt.hi(b);
    s += '<rect x="' + X + '" y="' + p.y + '" width="' + W + '" height="' + p.h + '" rx="5" fill="' + (hi ? 'var(--hl)' : 'var(--card)') + '" stroke="var(--main)" stroke-width="1.4"/>';
    s += txt(X + 8, p.y + 15, 'B' + b.k + (b.label ? '（' + b.label + '）' : '') + (opt.note ? opt.note(b) : ''), {s: 12, a: 'start', w: true, c: 'var(--main)', halo: false});
    b.code.forEach((l, i) => { s += txt(X + 10, p.y + 31 + i * LH, esc(l.length > 30 ? l.slice(0, 29) + '…' : l), {s: 11.5, a: 'start', mono: true, halo: false}); });
    b.succ.forEach(t => { const q = pos[t];
      if (t === b.k + 1) s += '<path d="M' + (X + 40) + ',' + (p.y + p.h) + ' L' + (X + 40) + ',' + (q.y - 2) + '" stroke="var(--ink-2)" stroke-width="1.4" marker-end="url(#cfgah)"/>';
      else { lane++; const lx = X + W + 10 + (lane % 6) * 11, y1 = p.y + p.h - 8, y2 = q.y + 10, back = t <= b.k;
        s += '<path d="M' + (X + W) + ',' + y1 + ' L' + lx + ',' + y1 + ' L' + lx + ',' + y2 + ' L' + (X + W + 2) + ',' + y2 + '" fill="none" stroke="' + (back ? 'var(--red)' : 'var(--ink-2)') + '" stroke-width="1.4" marker-end="url(#cfgah)"/>'; } }); });
  const Wt = X + W + 10 + 6 * 11 + 10;
  svg.setAttribute('viewBox', '0 0 ' + Wt + ' ' + H); svg.style.maxWidth = Wt + 'px'; svg.style.width = '100%';
  svg.innerHTML = s;
}
dev('#leaderFig', fig => {
  const code = LANG3.cfgCode, codeB = $('[data-k="code"]', fig), svg = $('svg', fig), say = $('.say', fig);
  const rule1 = new Set([0]), rule2 = new Set(), rule3 = new Set();
  code.forEach((l, i) => { if (/:$/.test(l)) rule2.add(i); if (/^(goto|if|return)/.test(l) && i + 1 < code.length) rule3.add(i + 1); });
  let k = 0;
  const draw = () => {
    const lead = new Set([...(k >= 1 ? rule1 : []), ...(k >= 2 ? rule2 : []), ...(k >= 3 ? rule3 : [])]);
    const newly = k === 1 ? rule1 : k === 2 ? rule2 : k === 3 ? rule3 : new Set();
    codeB.innerHTML = code.map((l, i) => '<div' + (newly.has(i) ? ' class="hi"' : '') + '><span class="a">' + (lead.has(i) ? '★ ' : '  ') + String(i).padStart(2) + '  </span>' + (/:$/.test(l) ? '<span class="lb">' + esc(l) + '</span>' : '    ' + esc(l)) + '</div>').join('');
    if (k >= 4) cfgSvg(svg, LANG3.cfg); else { svg.innerHTML = ''; svg.setAttribute('viewBox', '0 0 10 10'); }
    say.textContent = ['点“下一条规则”。', '规则一：整个函数的第一行是首领。', '规则二：每个标号是首领，因为别处可能跳到这里。', '规则三：每条 goto、if、return 的下一行是首领。现在一共 ' + lead.size + ' 个首领（★）。', '从一个首领到下一个首领之前是一块，一共 ' + LANG3.cfg.length + ' 块。红色的箭头往回指：那是 while 循环。'][k];
  };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; k = b.dataset.x === 'reset' ? 0 : Math.min(4, k + 1); draw(); });
  draw();
});
dev('#peepFig', fig => {
  const codeB = $('[data-k="code"]', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const D = LANG3.peep;
  codeB.innerHTML = D.map(([t, l]) => '<div style="' + (t < 0 ? 'text-decoration:line-through;color:var(--red)' : t > 0 ? 'color:var(--l1)' : '') + '">' + (t < 0 ? '− ' : t > 0 ? '+ ' : '  ') + esc(l).replace(/(;.*)$/, '<span class="c">$1</span>') + '</div>').join('');
  const del = D.filter(x => x[0] < 0).length, add = D.filter(x => x[0] > 0).length;
  kv(kvb, [['删掉', del + ' 行'], ['新加', add + ' 行'], ['SAMPLE 在小芯上', LANG3.progs.SAMPLE.steps + ' → ' + LANG3.progs.SAMPLE.steps19 + ' 条']]);
  say.textContent = '看被删掉的那几行：有的是“刚存进去又读出来”，有的是“r4 里已经是这个地址了”，有的是“跳到紧挨着的下一行”。fib 被调用 276 次，每次省下几条，加起来就是几百条。';
});
