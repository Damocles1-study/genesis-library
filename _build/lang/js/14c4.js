/* ---------- 第四章：递归下降的小助手们；FIRST、FOLLOW 和 LL(1) 表 ---------- */
dev('#rdFig', fig => {
  const sel = $('select', fig), stackB = $('[data-k="stack"]', fig), toksB = $('[data-k="toks"]', fig), say = $('.say', fig);
  const NAME = {E: '算式', T: '项', F: '因子'};
  let ev, k, toks;
  const build = src => {
    toks = (src.match(/\d+|\S/g) || []).concat(['结束']); let i = 0; const out = []; const st = [];
    const snap = (msg) => out.push({st: st.slice(), i, msg});
    const peek = () => toks[i];
    const eat = () => { const t = toks[i++]; return t; };
    const fail = m => { snap('出错：' + m); throw 0; };
    const call = (f, fn) => { st.push(NAME[f]); snap('请“' + NAME[f] + '”助手来认。'); const v = fn(); st.pop(); snap('“' + NAME[f] + '”助手认完了，带着值 ' + v + ' 回去报告。'); return v; };
    const E = () => call('E', () => { let v = T(); while (peek() === '+' || peek() === '-') { const o = eat(); snap('看到“' + o + '”，收下。后面还有一个项。'); const r = T(); v = o === '+' ? v + r : v - r; snap('算一下：现在的值是 ' + v + '。'); } snap('下一个是“' + peek() + '”，不是 + 或 −，算式到这儿结束。'); return v; });
    const T = () => call('T', () => { let v = F(); while (peek() === '*' || peek() === '/') { const o = eat(); snap('看到“' + o + '”，收下。后面还有一个因子。'); const r = F(); v = o === '*' ? v * r : Math.trunc(v / r); snap('算一下：现在的值是 ' + v + '。'); } return v; });
    const F = () => call('F', () => { const t = peek();
      if (/^\d+$/.test(t)) { eat(); snap('下一个是数 ' + t + '，收下。'); return +t; }
      if (t === '(') { eat(); snap('下一个是左括号，收下。括号里是一个完整的算式。'); const v = E(); if (peek() !== ')') fail('这里应该是右括号，却看到了“' + peek() + '”'); eat(); snap('收下右括号。'); return v; }
      if (t === '-') { eat(); snap('下一个是负号，收下，再认一个因子。'); return -F(); }
      fail('因子助手看到“' + t + '”，它不是数、左括号或负号'); });
    snap('把记号交给“算式”助手。');
    try { const v = E(); if (peek() !== '结束') { snap('出错：算式认完了，后面还多出“' + peek() + '”'); } else snap('全部认完，结果是 ' + v + '。'); } catch (e) {}
    return out;
  };
  const reset = () => { ev = build(sel.value); k = 0; draw(); };
  const draw = () => { const e = ev[k];
    stackB.innerHTML = e.st.map((s, j) => '<span' + (j === e.st.length - 1 ? ' class="top"' : '') + '>' + s + '</span>').join('') || '<span style="opacity:.5">（空）</span>';
    toksB.innerHTML = toks.map((t, j) => '<span data-k="' + (j < e.i ? 'op' : /^\d+$/.test(t) ? 'num' : 'name') + '"' + (j === e.i ? ' class="hi"' : '') + ' style="' + (j < e.i ? 'opacity:.45' : '') + '">' + esc(t) + '</span>').join('');
    say.innerHTML = '第 ' + k + ' / ' + (ev.length - 1) + ' 步：' + esc(e.msg).replace(/^出错/, '<span class="err">出错</span>'); };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; if (b.dataset.x === 'step') k = k < ev.length - 1 ? k + 1 : 0; else k = ev.length - 1; draw(); });
  sel.addEventListener('change', reset);
  reset();
});
dev('#ffFig', fig => {
  const ta = $('textarea', fig), setsB = $('[data-k="sets"]', fig), tabB = $('[data-k="table"]', fig), inp = $('[data-k="in"]', fig), trB = $('[data-k="trace"]', fig), say = $('.say', fig);
  const GS = ["E -> E + T | T\nT -> T * F | F\nF -> ( E ) | n", "E -> T E'\nE' -> + T E' | ε\nT -> F T'\nT' -> * F T' | ε\nF -> ( E ) | n", "S -> if e then S | if e then S else S | other"];
  const IN = ['n + n * n', 'n + n * n', 'if e then if e then other else other'];
  const draw = () => {
    const G = parseGrammar(ta.value);
    if (!G.start) { setsB.innerHTML = tabB.innerHTML = trB.innerHTML = ''; say.textContent = '框里还没有文法。'; return; }
    const ff = firstFollow(G), {M, conflicts} = ll1Table(G), T = gT(G).concat(['$']);
    setsB.innerHTML = '<table class="gtab"><tr><th></th><th>可以为空</th><th>FIRST</th><th>FOLLOW</th></tr>' + [...G.rules.keys()].map(A => '<tr><th>' + esc(A) + '</th><td>' + (ff.nul.has(A) ? '是' : '') + '</td><td>{ ' + esc([...ff.first[A]].sort().join(', ')) + ' }</td><td>{ ' + esc([...ff.follow[A]].sort().join(', ')) + ' }</td></tr>').join('') + '</table>';
    tabB.innerHTML = '<table class="gtab"><tr><th></th>' + T.map(a => '<th>' + esc(a) + '</th>').join('') + '</tr>' + [...G.rules.keys()].map(A => '<tr><th>' + esc(A) + '</th>' + T.map(a => { const c = M[A][a]; if (!c) return '<td></td>'; if (c.multi) return '<td class="bad">' + c.map(r => esc(showProd(r))).join('<br>') + '</td>'; return '<td>' + esc(showProd(c)) + '</td>'; }).join('') + '</tr>').join('') + '</table>';
    // 表驱动分析
    let rows = '';
    if (!conflicts.length) {
      const toks = inp.value.trim().split(/\s+/).filter(Boolean).concat(['$']); const st = ['$', G.start]; let i = 0, n = 0, res = '';
      while (n++ < 200) { const top = st[st.length - 1], a = toks[i]; const row = '<tr><td>' + esc(st.slice().reverse().join(' ')) + '</td><td>' + esc(toks.slice(i).join(' ')) + '</td>';
        if (top === '$' && a === '$') { rows += row + '<td class="act">接受</td></tr>'; res = '接受'; break; }
        if (!G.rules.has(top)) { if (top !== a) { rows += row + '<td class="act">出错：要 ' + esc(top) + '，来的是 ' + esc(a) + '</td></tr>'; res = '出错'; break; } st.pop(); i++; rows += row + '<td class="act">匹配 ' + esc(a) + '</td></tr>'; }
        else { const r = M[top][a]; if (!r) { rows += row + '<td class="act">出错：' + esc(top) + ' 遇到 ' + esc(a) + ' 不知道怎么办</td></tr>'; res = '出错'; break; } st.pop(); for (let q = r.length - 1; q >= 0; q--) st.push(r[q]); rows += row + '<td class="act">' + esc(top) + ' → ' + esc(showProd(r)) + '</td></tr>'; } }
      trB.innerHTML = '<table class="trace"><tr><th>栈（左边是栈顶）</th><th>剩下的输入</th><th>动作</th></tr>' + rows + '</table>';
      say.textContent = '没有冲突，这是 LL(1) 文法。分析结果：' + res + '（' + (rows.split('<tr>').length - 1) + ' 步）。';
    } else { trB.innerHTML = ''; say.textContent = '有 ' + conflicts.length + ' 处冲突（红格）：看一眼下一个记号还选不出规则，所以不是 LL(1) 文法，表驱动的分析器没法用。' + (G.rules.get(G.start).some(r => r[0] === G.start) ? '原因是左递归。' : ''); }
  };
  ta.addEventListener('input', draw); inp.addEventListener('input', draw);
  fig.addEventListener('click', e => { const b = e.target.closest('[data-g]'); if (!b) return; ta.value = GS[+b.dataset.g]; inp.value = IN[+b.dataset.g]; draw(); });
  ta.value = GS[0]; draw();
});
