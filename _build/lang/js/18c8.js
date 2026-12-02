/* ---------- 第八章：给语法树标类型；这一行对不对 ---------- */
dev('#typeTreeFig', fig => {
  const inp = $('input', fig), svg = $('svg', fig), say = $('.say', fig);
  const ENV = {a: 'int', b: 'bool', c: 'int', s: 'str'};
  const EX = ['a + c * 2 < 10 and b', 'a + b', 'not a < c', 'b == a > 3', '-(a - c) * 2 >= 0 or not b', 's * 2'];
  let ex = 0;
  const draw = () => {
    let e; try { e = exprParse(inp.value); } catch (err) { svg.innerHTML = ''; say.innerHTML = '<span class="err">' + esc(err.message) + '</span>'; return; }
    const errs = [];
    const ty = n => {
      if (n.num !== undefined) return {t: n.bool ? 'bool' : 'int', node: {t: (n.bool ? n.name : String(n.num)) + ' : ' + (n.bool ? 'bool' : 'int')}};
      if (n.name !== undefined) { const t = ENV[n.name]; if (!t) { errs.push(n.name + ' 没有声明过'); return {t: '?', node: {t: n.name + ' : ?', c: 'hi'}}; } return {t, node: {t: n.name + ' : ' + t}}; }
      if (n.e) { const a = ty(n.e); const want = n.op === 'not' ? 'bool' : 'int'; const bad = a.t !== want; if (bad) errs.push('“' + (n.op === 'not' ? 'not' : '负号') + '”要的是 ' + want + '，这里是 ' + a.t);
        return {t: want, node: {t: (n.op === 'not' ? 'not' : '负') + ' : ' + want, k: [a.node], c: bad ? 'hi' : undefined}}; }
      const a = ty(n.l), b = ty(n.r); let res, bad = false;
      if (n.op === 'and' || n.op === 'or') { res = 'bool'; bad = a.t !== 'bool' || b.t !== 'bool'; if (bad) errs.push('“' + n.op + '”两边都要是 bool，这里是 ' + a.t + ' 和 ' + b.t); }
      else if (n.op === '==' || n.op === '!=') { res = 'bool'; bad = a.t !== b.t || !['int', 'bool'].includes(a.t); if (bad) errs.push('“' + n.op + '”两边要是同样的 int 或 bool，这里是 ' + a.t + ' 和 ' + b.t); }
      else { res = ['<', '<=', '>', '>='].includes(n.op) ? 'bool' : 'int'; bad = a.t !== 'int' || b.t !== 'int'; if (bad) errs.push('“' + n.op + '”两边都要是 int，这里是 ' + a.t + ' 和 ' + b.t); }
      return {t: res, node: {t: n.op + ' : ' + res, k: [a.node, b.node], c: bad ? 'hi' : undefined}};
    };
    const r = ty(e);
    drawTree(svg, r.node, {dx: 66, dy: 48, r: 14});
    say.innerHTML = errs.length ? '<span class="err">有 ' + errs.length + ' 处类型错误</span>（高亮的结点）：' + errs.map(esc).join('；') + '。' : '通过！整个算式的类型是 <b>' + r.t + '</b>。' + (r.t !== 'bool' ? '（注意：它不能直接放进 if 的条件里。）' : '');
  };
  inp.addEventListener('input', draw);
  $('[data-ex]', fig).addEventListener('click', () => { ex = (ex + 1) % EX.length; inp.value = EX[ex]; draw(); });
  draw();
});
dev('#judgeFig', fig => {
  const Q = [
    ['var m = n * 2 + 1;', 1, '两边都是 int，m 推出来也是 int。'],
    ['if n { print(n); }', 0, 'if 的条件要是 bool，n 是 int。要写成 if n != 0。'],
    ['ok = n > 3 and ok;', 1, 'n > 3 是 bool，and 两边都是 bool，结果赋给 bool 的 ok。'],
    ['print(fib(ok));', 0, 'fib 要一个 int，这里给的是 bool。'],
    ['a[n] = a[n - 1] + 1;', 1, '下标是 int，取出来的一格也是 int。'],
    ['a = 5;', 0, '整个数组不能直接赋成一个数（岛语也不许整个数组赋值）。'],
    ['var f = fib; print(f(3));', 1, '函数也是值：f 的类型是 fn(int) -> int，可以调用。'],
    ['print(n == ok);', 0, '== 两边要是同样的类型，这里一个 int 一个 bool。'],
    ['var big = fib(n) > fib(n - 1) == ok;', 0, '比较不能连着写，分析器在语法这一步就拒绝了（第六章）；就算加上括号写成 (fib(n) > fib(n - 1)) == ok，那才能通过。'],
    ['puts(n);', 0, 'puts 要的是 str，这里是 int；打数要用 print。']
  ];
  let i = 0, right = 0, done = 0, answered = false;
  const q = $('[data-k="q"]', fig), exb = $('[data-k="ex"]', fig), kvb = $('.kv', fig);
  const show = () => { q.textContent = Q[i][0]; exb.textContent = ''; answered = false; kv(kvb, [['第', (i + 1) + ' / ' + Q.length + ' 题'], ['答对', right + ' / ' + done]]); };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-a]'); if (!b) return;
    if (answered) { i = (i + 1) % Q.length; if (i === 0) { right = done = 0; } show(); return; }
    answered = true; done++; const ok = +b.dataset.a === Q[i][1]; if (ok) right++;
    exb.innerHTML = (ok ? '<b style="color:var(--l1)">对。</b>' : '<b class="err">不对。</b>') + esc(Q[i][2]) + ' <small class="dim">（再点一下任意按钮看下一题）</small>';
    kv(kvb, [['第', (i + 1) + ' / ' + Q.length + ' 题'], ['答对', right + ' / ' + done]]); });
  show();
});
