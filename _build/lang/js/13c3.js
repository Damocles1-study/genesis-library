/* ---------- 第三章：一步一步推导；数语法树 ---------- */
dev('#deriveFig', fig => {
  const RULES = {E: [['E', '+', 'T'], ['T']], T: [['T', '*', 'F'], ['F']], F: [['(', 'E', ')'], ['n']]};
  const sel = $('select', fig), formB = $('[data-k="form"]', fig), rulesB = $('[data-k="rules"]', fig), svg = $('svg', fig), say = $('.say', fig);
  let hist;
  // 句型里每个符号带着它在树里的结点
  const reset = () => { const root = {t: 'E', k: null}; hist = [[{s: 'E', node: root}]]; hist.root = root; hist.trees = [JSON.stringify(root)]; draw(); };
  const form = () => hist[hist.length - 1];
  const draw = () => {
    const f = form(), target = sel.value.split(' ');
    const k = f.findIndex(x => RULES[x.s]);
    formB.innerHTML = f.map((x, i) => i === k ? '<b style="background:var(--hl);padding:0 3px">' + x.s + '</b>' : x.s).join(' ') + (hist.length > 1 ? '　<small class="dim">（第 ' + (hist.length - 1) + ' 步）</small>' : '');
    const tree = JSON.parse(hist.trees[hist.trees.length - 1]);
    const conv = n => ({t: n.t, k: n.k ? n.k.map(conv) : [], c: undefined});
    drawTree(svg, conv(tree), {dx: 40, dy: 42, r: 13});
    // 能不能走到目标：左边的终结符前缀要对上，终结符个数不能超过目标
    const pre = []; for (const x of f) { if (RULES[x.s]) break; pre.push(x.s); }
    const bad = pre.some((s, i) => s !== target[i]) || f.filter(x => !RULES[x.s]).length > target.length || f.length > target.length + 2 && f.every(x => RULES[x.s]);
    if (k < 0) { rulesB.innerHTML = ''; say.innerHTML = f.map(x => x.s).join(' ') === sel.value ? '推导完成！一共 ' + (hist.length - 1) + ' 步，树的叶子从左往右读就是目标句子。' : '没有非终结符了，可是得到的不是目标句子。退一步试试。'; return; }
    rulesB.innerHTML = RULES[f[k].s].map((r, i) => '<button class="btn" data-r="' + i + '">' + f[k].s + ' -&gt; ' + esc(r.join(' ')) + '</button>').join('');
    say.textContent = bad ? '这条路走不到目标了（左边已经换出来的记号对不上，或者记号太多）。点“退一步”。' : '目标：' + sel.value + '。把高亮的 ' + f[k].s + ' 换掉。';
  };
  fig.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.x === 'reset') return reset();
    if (b.dataset.x === 'undo') { if (hist.length > 1) { hist.pop(); hist.trees.pop(); } return draw(); }
    if (b.dataset.r !== undefined) {
      const f = form(), k = f.findIndex(x => RULES[x.s]); const r = RULES[f[k].s][+b.dataset.r];
      const tree = JSON.parse(hist.trees[hist.trees.length - 1]);
      // 找到树里第 k 个“还没展开的非终结符”（按从左到右）：就是句型里最左的那个
      let found = null; const walk = n => { if (found) return; if (n.k === null) { found = n; return; } if (n.k) n.k.forEach(walk); };
      walk(tree); found.k = r.map(s => ({t: s, k: RULES[s] ? null : []}));
      const nf = f.slice(0, k).concat(r.map(s => ({s}))).concat(f.slice(k + 1));
      hist.push(nf); hist.trees.push(JSON.stringify(tree)); draw(); } });
  sel.addEventListener('change', reset);
  reset();
});
dev('#ambFig', fig => {
  const inp = $('input', fig), list = $('[data-k="list"]', fig), say = $('.say', fig);
  const all = (nums, ops, i, j) => { if (i === j) return [{v: nums[i], s: String(nums[i])}];
    const out = []; for (let k = i; k < j; k++) { const L = all(nums, ops, i, k), R = all(nums, ops, k + 1, j);
      L.forEach(a => R.forEach(b => { const o = ops[k]; out.push({v: o === '+' ? a.v + b.v : o === '-' ? a.v - b.v : a.v * b.v, s: '(' + a.s + ' ' + (o === '*' ? '×' : o === '-' ? '−' : '+') + ' ' + b.s + ')', l: a, r: b, o}); })); }
    return out; };
  const draw = () => {
    const toks = inp.value.match(/\d+|[-+*]|\S/g) || [];
    const nums = [], ops = [];
    for (let i = 0; i < toks.length; i++) { if (i % 2 === 0) { if (!/^\d+$/.test(toks[i])) { say.innerHTML = '<span class="err">第 ' + (i + 1) + ' 个应该是数</span>'; list.innerHTML = ''; return; } nums.push(+toks[i]); } else { if (!/^[-+*]$/.test(toks[i])) { say.innerHTML = '<span class="err">只认 + − *</span>'; list.innerHTML = ''; return; } ops.push(toks[i]); } }
    if (!nums.length || nums.length !== ops.length + 1) { say.innerHTML = '<span class="err">算式没写完</span>'; list.innerHTML = ''; return; }
    if (ops.length > 5) { say.innerHTML = '<span class="err">最多 5 个运算符（再多树就太多了：6 个运算符有 132 棵）</span>'; list.innerHTML = ''; return; }
    const trees = all(nums, ops, 0, nums.length - 1);
    let right; try { right = exprEval(exprParse(inp.value)); } catch (e) { right = null; }
    // “规矩”选中的那一棵：按优先级爬山建出来再写成加满括号的样子
    let rs = ''; try { const pe = exprParse(inp.value); const full = e => e.num !== undefined ? String(e.num) : '(' + full(e.l) + ' ' + (e.op === '*' ? '×' : e.op === '-' ? '−' : '+') + ' ' + full(e.r) + ')'; rs = full(pe); } catch (e) {}
    const vals = new Set(trees.map(t => t.v));
    list.innerHTML = '<div class="tbl"><table class="t"><tr><th></th><th>加满括号</th><th>结果</th></tr>' + trees.map(t => '<tr' + (t.s === rs ? ' style="background:var(--hl)"' : '') + '><td>' + (t.s === rs ? '✓' : '') + '</td><td><code>' + t.s + '</code></td><td>' + t.v + '</td></tr>').join('') + '</table></div>';
    say.textContent = '一共 ' + trees.length + ' 棵语法树，算出 ' + vals.size + ' 种不同的结果。' + (vals.size > 1 ? '二义文法让同一个算式有好几种意思；分层文法只认打勾的那一棵（结果 ' + right + '）。' : '这个算式碰巧怎样加括号结果都一样（全是加法或全是乘法时就会这样），可树还是不一样。');
  };
  inp.addEventListener('input', draw);
  draw();
});
