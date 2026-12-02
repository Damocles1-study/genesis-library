/* ---------- 第十七章：一条三地址码变几条；要几个寄存器 ---------- */
dev('#mapFig', fig => {
  const P = LANG3.progs.SAMPLE, sel = $('select', fig), tacB = $('[data-k="tac"]', fig), asmB = $('[data-k="asm"]', fig), say = $('.say', fig);
  const all = P.asm.split('\n');
  let groups = [], pick = 0;
  const build = () => {
    const fn = sel.value, a = all.indexOf('f_' + fn + ':'); let b = all.indexOf('f_' + fn + '.ret:', a) + 5;
    const lines = all.slice(a, b); groups = [{t: '（开头：摆桌子）', lines: []}];
    lines.forEach(l => { const m = l.match(/^\s+; (.*)$/);
      if (m) groups.push({t: m[1], lines: []});
      else if (/^f_\w+\.(L\d+):/.test(l)) groups.push({t: l.match(/\.(L\d+):/)[1] + ':', lines: [l], label: true});
      else if (/^f_\w+\.ret:/.test(l)) groups.push({t: '（结尾：撤桌子，回去）', lines: [l]});
      else groups[groups.length - 1].lines.push(l); });
    pick = 0; draw(); };
  const draw = () => {
    tacB.innerHTML = groups.map((g, i) => '<div data-g="' + i + '"' + (i === pick ? ' class="hi"' : '') + '>' + (g.label ? '<span class="lb">' + esc(g.t) + '</span>' : '    ' + esc(g.t)) + '</div>').join('');
    let h = ''; groups.forEach((g, i) => g.lines.forEach(l => { h += '<div' + (i === pick ? ' class="hi"' : '') + '>' + esc(l).replace(/(;.*)$/, '<span class="c">$1</span>').replace(/^([\w.$]+:)/, '<span class="lb">$1</span>') + '</div>'; }));
    asmB.innerHTML = h;
    const g = groups[pick], n = g.lines.filter(l => l.trim() && !/:$/.test(l.trim())).length;
    const words = g.lines.reduce((s, l) => s + (/^\s+(SET|PUSH|POP)\b/.test(l) ? 2 : /^\s+[A-Z]/.test(l) ? 1 : 0), 0);
    say.textContent = '“' + g.t + '”变成了 ' + n + ' 条汇编（' + words + ' 个字的机器码，SET、PUSH、POP 各占两个字）。一共 ' + groups.length + ' 组。';
    const hi = $('.hi', asmB.lastElementChild ? asmB : asmB); const first = asmB.querySelector('.hi'); if (first) asmB.scrollTop = first.offsetTop - asmB.offsetTop - 40;
  };
  tacB.addEventListener('click', e => { const d = e.target.closest('[data-g]'); if (!d) return; pick = +d.dataset.g; draw(); });
  sel.addEventListener('change', build);
  build();
});
dev('#suFig', fig => {
  const inp = $('input', fig), svg = $('svg', fig), good = $('[data-k="good"]', fig), bad = $('[data-k="bad"]', fig), say = $('.say', fig);
  const OPN = {'+': 'ADD', '-': 'SUB', '*': 'MUL', '/': 'DIV', '%': 'REM'};
  const draw = () => {
    let e; try { e = exprParse(inp.value); } catch (err) { svg.innerHTML = ''; good.innerHTML = bad.innerHTML = ''; say.innerHTML = '<span class="err">' + esc(err.message) + '</span>'; return; }
    const chk = n => { if (n.e) throw new Error('这个装置只认二元的 + − × ÷'); if (n.l) { if (!OPN[n.op]) throw new Error('只认 + − × ÷ %'); chk(n.l); chk(n.r); } };
    try { chk(e); } catch (err) { svg.innerHTML = ''; good.innerHTML = bad.innerHTML = ''; say.innerHTML = '<span class="err">' + esc(err.message) + '</span>'; return; }
    const lab = n => n.l ? (n.L = (a => a)(((x, y) => x === y ? x + 1 : Math.max(x, y))(lab(n.l), lab(n.r)))) : (n.L = 1);
    lab(e);
    const tree = n => ({t: (n.l ? n.op : n.num !== undefined ? n.num : n.name) + '  ' + n.L, k: n.l ? [tree(n.l), tree(n.r)] : []});
    drawTree(svg, tree(e), {dx: 56, dy: 46});
    let code = [], mx = 0;
    const gen = (n, b, smart) => { mx = Math.max(mx, b);
      if (!n.l) { code.push('LD  R' + b + ', ' + (n.num !== undefined ? n.num : n.name)); return; }
      if (!smart || n.l.L >= n.r.L) { gen(n.l, b, smart); gen(n.r, b + 1, smart); code.push(OPN[n.op] + ' R' + b + ', R' + b + ', R' + (b + 1)); }
      else { gen(n.r, b, smart); gen(n.l, b + 1, smart); code.push(OPN[n.op] + ' R' + b + ', R' + (b + 1) + ', R' + b); } };
    gen(e, 1, true); const g = code, gm = mx; code = []; mx = 0; gen(e, 1, false); const bd = code, bm = mx;
    good.innerHTML = g.map(l => '<div>' + esc(l) + '</div>').join(''); bad.innerHTML = bd.map(l => '<div>' + esc(l) + '</div>').join('');
    say.textContent = '根的编号是 ' + e.L + '：先算难的那边，用了 ' + gm + ' 个寄存器；总是先算左边，用了 ' + bm + ' 个。' + (bm > gm ? '少用了 ' + (bm - gm) + ' 个！' : '这个算式两种顺序一样多，试试 a + (b * (c - d))。');
  };
  inp.addEventListener('input', draw); draw();
});
