/* ---------- 第六章：语法树和抽象语法树；改一改优先级 ---------- */
/* 按分层文法 E -> E (+|-) T | T，T -> T (*|/) F | F，F -> ( E ) | - F | n 建完整的语法树 */
function parseTreeLayered(src){
  const lx = daoLex(src); if (lx.err) throw new Error(lx.err);
  const T = lx.toks; let i = 0; const peek = () => T[i] || {t: ''};
  const leaf = t => ({t});
  const E = () => { let n = {t: 'E', k: [T_()]}; while (peek().t === '+' || peek().t === '-') { const o = T[i++].t; n = {t: 'E', k: [n, leaf(o), T_()]}; } return n; };
  const T_ = () => { let n = {t: 'T', k: [F()]}; while (peek().t === '*' || peek().t === '/') { const o = T[i++].t; n = {t: 'T', k: [n, leaf(o), F()]}; } return n; };
  const F = () => { const t = peek();
    if (t.k === 'num') { i++; return {t: 'F', k: [leaf(String(t.v))]}; }
    if (t.t === '(') { i++; const e = E(); if (peek().t !== ')') throw new Error('少了右括号'); i++; return {t: 'F', k: [leaf('('), e, leaf(')')]}; }
    if (t.t === '-') { i++; return {t: 'F', k: [leaf('-'), F()]}; }
    throw new Error(t.t ? '这里应该是数、左括号或负号，却看到了“' + t.t + '”' : '算式没写完'); };
  const r = E(); if (i < T.length) throw new Error('多出来的“' + T[i].t + '”（这个装置只认 + − * / 和括号）'); return r;
}
const countNodes = t => 1 + (t.k || []).reduce((s, c) => s + countNodes(c), 0);
dev('#astFig', fig => {
  const inp = $('input', fig), kvb = $('.kv', fig), pt = $('[data-k="pt"]', fig), ast = $('[data-k="ast"]', fig), say = $('.say', fig);
  const draw = () => {
    let P, A, v;
    try { P = parseTreeLayered(inp.value); const e = exprParse(inp.value); A = astTree(e); v = exprEval(e); } catch (e) { pt.innerHTML = ast.innerHTML = ''; kvb.innerHTML = ''; say.innerHTML = '<span class="err">' + esc(e.message) + '</span>'; return; }
    drawTree(pt, P, {dx: 34, dy: 40, r: 12}); drawTree(ast, A, {dx: 44, dy: 46});
    const np = countNodes(P), na = countNodes(A);
    kv(kvb, [['完整语法树', np + ' 个结点'], ['抽象语法树', na + ' 个结点'], ['结果', v]]);
    say.textContent = '剪掉了 ' + (np - na) + ' 个结点：一串 E、T、F 只是为了分层，括号只是为了分组。抽象语法树里的“负”是一元负号。';
  };
  inp.addEventListener('input', draw); draw();
});
dev('#precFig', fig => {
  const inp = $('input', fig), ctl = $('[data-k="ctl"]', fig), svg = $('svg', fig), say = $('.say', fig);
  const OPS = ['+', '-', '*', '/'], prec = {'+': 5, '-': 5, '*': 6, '/': 6}, right = {};
  ctl.innerHTML = OPS.map(o => '<label style="font-family:var(--f-mono)">' + o + ' <select data-o="' + o + '">' + [1, 2, 3, 4, 5, 6, 7, 8].map(n => '<option' + (n === prec[o] ? ' selected' : '') + '>' + n + '</option>').join('') + '</select> <select data-r="' + o + '"><option value="0">从左往右</option><option value="1">从右往左</option></select></label>').join('') + '<button class="btn" data-x="reset">恢复</button>';
  const draw = () => {
    const P = Object.assign({}, DAO_BIN, prec);
    let e; try { e = exprParse(inp.value, P, right); } catch (err) { svg.innerHTML = ''; say.innerHTML = '<span class="err">' + esc(err.message) + '</span>'; return; }
    drawTree(svg, astTree(e), {dx: 44, dy: 46});
    let v = '', std = ''; try { v = exprEval(e); std = exprEval(exprParse(inp.value)); } catch (err) { v = err.message; }
    const full = x => x.num !== undefined ? String(x.num) : x.name !== undefined ? x.name : x.e ? '-' + full(x.e) : '(' + full(x.l) + ' ' + x.op + ' ' + full(x.r) + ')';
    say.innerHTML = '按这张表，算式的意思是 <code>' + esc(full(e)) + '</code>，结果 <b>' + v + '</b>。' + (v === std ? '和平常的规矩一样。' : '平常的规矩（乘除 6 分、加减 5 分、都从左往右）算出来是 ' + std + '。');
  };
  ctl.addEventListener('change', e => { const s = e.target; if (s.dataset.o) prec[s.dataset.o] = +s.value; if (s.dataset.r) right[s.dataset.r] = s.value === '1'; draw(); });
  ctl.addEventListener('click', e => { if (!e.target.closest('[data-x]')) return; Object.assign(prec, {'+': 5, '-': 5, '*': 6, '/': 6}); OPS.forEach(o => delete right[o]); $$('select[data-o]', ctl).forEach(s => s.value = prec[s.dataset.o]); $$('select[data-r]', ctl).forEach(s => s.value = '0'); draw(); });
  inp.addEventListener('input', draw); draw();
});
