/* ---------- 第十章：带属性的语法树；继承属性往下传 ---------- */
dev('#attrFig', fig => {
  const inp = $('input', fig), svg = $('svg', fig), say = $('.say', fig);
  let order = [], k = 0, root = null;
  const build = () => {
    try { root = parseTreeLayered(inp.value); } catch (e) { svg.innerHTML = ''; say.innerHTML = '<span class="err">' + esc(e.message) + '</span>'; order = []; return false; }
    order = []; const post = n => { (n.k || []).forEach(post); if (n.k && n.k.length) order.push(n); }; post(root);
    order.forEach(n => { const c = n.k;
      if (n.t === 'F') { if (/^\d+$/.test(c[0].t)) { n.val = +c[0].t; n.code = c[0].t; } else if (c[0].t === '(') { n.val = c[1].val; n.code = c[1].code; } else { n.val = w16(-c[1].val); n.code = c[1].code + ' 负'; } }
      else if (c.length === 1) { n.val = c[0].val; n.code = c[0].code; }
      else { const a = c[0].val, b = c[2].val, o = c[1].t; if ((o === '/') && b === 0) throw new Error('除以 0');
        n.val = o === '+' ? w16(a + b) : o === '-' ? w16(a - b) : o === '*' ? w16(a * b) : Math.trunc(a / b); n.code = c[0].code + ' ' + c[2].code + ' ' + o; } });
    return true; };
  const draw = () => {
    if (!root) return;
    const done = new Set(order.slice(0, k));
    const conv = n => ({t: n.k && n.k.length ? (done.has(n) ? n.t + ' = ' + n.val : n.t) : n.t, k: (n.k || []).map(conv), c: order[k - 1] === n ? 'hi' : undefined});
    drawTree(svg, conv(root), {dx: 40, dy: 44, r: 13});
    const n = order[k - 1];
    say.innerHTML = !k ? '一共 ' + order.length + ' 个结点要算。点“算下一个结点”。' : '第 ' + k + ' / ' + order.length + ' 个：' + n.t + ' 的值是 <b>' + n.val + '</b>，后缀式是 <code>' + esc(n.code) + '</code>。' + (k === order.length ? '<br>全部算完：整个算式的值 ' + n.val + '，后缀式 <code>' + esc(n.code) + '</code>。' : '');
  };
  const reset = () => { k = 0; try { if (build()) draw(); } catch (e) { say.innerHTML = '<span class="err">' + esc(e.message) + '</span>'; } };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b || !order.length) return; k = b.dataset.x === 'all' ? order.length : (k < order.length ? k + 1 : 0); draw(); });
  inp.addEventListener('input', reset);
  reset();
});
dev('#inhFig', fig => {
  const sel = $('select', fig), svg = $('svg', fig), say = $('.say', fig);
  let k = 0;
  const build = () => {
    const parts = sel.value.split(/[\s,]+/).filter(Boolean); const ty = parts[0], names = parts.slice(1);
    const T = {name: 'T', kids: [{name: ty}]};
    let L = {name: 'L', kids: [{name: names[0]}], id: names[0]};
    const Ls = [L];
    for (let i = 1; i < names.length; i++) { L = {name: 'L', kids: [L, {name: ','}, {name: names[i]}], id: names[i]}; Ls.push(L); }
    const D = {name: 'D', kids: [T, L]};
    const steps = [{n: T, set: () => T.lab = 'T.type = ' + ty, msg: 'T 先算出综合属性：T.type = ' + ty + '。'},
      {n: L, set: () => L.lab = 'L.in = ' + ty, msg: 'D -> T L 的规则：L.in = T.type。类型从左边的兄弟传给 L（继承属性）。'}];
    for (let i = Ls.length - 1; i >= 0; i--) { const me = Ls[i];
      if (i < Ls.length - 1) steps.push({n: me, set: () => me.lab = 'L.in = ' + ty, msg: 'L -> L1 , id 的规则：L1.in = L.in。往下再传一层。'});
      steps.push({n: me.kids[me.kids.length - 1], set: () => me.kids[me.kids.length - 1].lab = me.id + ' : ' + ty, msg: '登记进符号表：' + me.id + ' 的类型是 ' + ty + '。'}); }
    return {D, steps};
  };
  let B = build();
  const draw = () => {
    const walk = n => ({t: n.lab || n.name, k: (n.kids || []).map(walk), c: k && B.steps[k - 1].n === n ? 'hi' : undefined});
    B = build(); B.steps.slice(0, k).forEach(s => s.set());
    drawTree(svg, walk(B.D), {dx: 70, dy: 48, r: 14});
    say.textContent = k ? '第 ' + k + ' / ' + B.steps.length + ' 步：' + B.steps[k - 1].msg : '点“下一步”。';
  };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; k = b.dataset.x === 'reset' ? 0 : (k < B.steps.length ? k + 1 : 0); draw(); });
  sel.addEventListener('change', () => { k = 0; draw(); });
  draw();
});
