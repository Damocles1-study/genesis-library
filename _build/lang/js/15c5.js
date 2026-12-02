/* ---------- 第五章：移进还是归约；三种表比一比 ---------- */
const G_EXPR4 = parseGrammar("E -> E + T | E - T | T\nT -> T * F | T / F | F\nF -> ( E ) | n");
dev('#srFig', fig => {
  const T = lrTables(G_EXPR4, 'slr'), sel = $('select', fig), stB = $('[data-k="stack"]', fig), kvb = $('.kv', fig), say = $('.say', fig);
  let toks, vals, st, sy, sv, i, done, msg, good, bad;
  const reset = () => { const raw = sel.value.split(' '); toks = raw.map(t => /^\d+$/.test(t) ? 'n' : t).concat(['$']); vals = raw.map(t => /^\d+$/.test(t) ? +t : t).concat([null]);
    st = [0]; sy = []; sv = []; i = 0; done = false; good = bad = 0; msg = '栈是空的。你说：移进还是归约？'; draw(); };
  const act = () => T.action[st[st.length - 1]][toks[i]];
  const doIt = x => {
    if (x[0] === 's') { st.push(x[1]); sy.push(toks[i]); sv.push(vals[i]); i++; return '移进“' + (vals[i - 1]) + '”。'; }
    if (x[0] === 'r') { const A = x[1], r = x[2], n = r.length; const args = sv.slice(sv.length - n); st.splice(st.length - n); sy.splice(sy.length - n); sv.splice(sv.length - n);
      let v = args[0]; if (n === 3 && r[0] === '(') v = args[1]; else if (n === 3) { const a = args[0], b = args[2]; v = r[1] === '+' ? a + b : r[1] === '-' ? a - b : r[1] === '*' ? a * b : Math.trunc(a / b); }
      sy.push(A); sv.push(v); st.push(T.go[st[st.length - 1]][A]); return '归约：' + r.join(' ') + ' 合成 ' + A + '（值 ' + v + '）。'; }
    done = true; return '接受！整个算式合成了一个 E，值是 ' + sv[0] + '。';
  };
  const hint = () => { if (done) return ''; const x = act(); if (!x) return ''; const look = toks[i] === '$' ? '结束' : '“' + vals[i] + '”';
    if (x[0] === 's') return '下一个是' + look + '。';
    if (x[0] === 'r') return '下一个是' + look + '。';
    return ''; };
  const draw = () => {
    stB.innerHTML = sy.length ? sy.map((s, k) => '<span data-k="' + (/^[ETF]$/.test(s) ? 'kw' : s === 'n' ? 'num' : 'op') + '"' + (k === sy.length - 1 ? ' class="hi"' : '') + '>' + esc(s === 'n' ? sv[k] : s) + (/^[ETF]$/.test(s) ? '<small>' + sv[k] + '</small>' : '') + '</span>').join('') : '<span style="opacity:.5">（栈是空的）</span>';
    kv(kvb, [['剩下的', toks.slice(i).map((t, k) => t === '$' ? '结束' : vals[i + k]).join(' ')], ['猜对', good], ['猜错', bad]]);
    say.textContent = msg + (done ? '' : ' ' + hint());
  };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const w = b.dataset.x;
    if (w === 'reset') return reset();
    if (done) return;
    const x = act();
    if (!x) { msg = '表里这一格是空的：出错了。'; done = true; return draw(); }
    if (w === 's' || w === 'r') {
      const want = x[0] === 'acc' ? 'r' : x[0];
      if (w === want) { good++; msg = '对！' + doIt(x); }
      else { bad++; msg = w === 's' ? '不对。这时候该归约：表上写着按 ' + x[1] + ' -> ' + x[2].join(' ') + ' 归约。' + (x[1] === 'E' && toks[i] === '*' ? '' : '') : '不对。这时候该移进' + (toks[i] === '*' || toks[i] === '/' ? '：后面是乘除，要先让乘除合成，加减等一等。' : '：栈顶还凑不成该合成的配方。'); }
    } else if (w === 'auto') msg = doIt(x);
    else { let n = 0; while (!done && n++ < 200) { const y = act(); if (!y) { msg = '出错了。'; done = true; break; } msg = doIt(y); } }
    draw(); });
  sel.addEventListener('change', reset);
  reset();
});
const G_LVAL = parseGrammar("S -> L = R | R\nL -> * R | id\nR -> L");
const G_AMB = parseGrammar("E -> E + E | E * E | ( E ) | n");
const G_IF = parseGrammar("S -> if e S | if e S else S | other");
dev('#lrFig', fig => {
  const gs = [parseGrammar("E -> E + T | T\nT -> T * F | F\nF -> ( E ) | n"), G_LVAL, G_AMB, G_IF];
  const gSel = $('[data-k="g"]', fig), kSel = $('[data-k="kind"]', fig), stIn = $('[data-k="st"]', fig), cmp = $('[data-k="cmp"]', fig), items = $('[data-k="items"]', fig), say = $('.say', fig);
  let tabs;
  const WORD = {s: '移进', r: '归约', acc: '接受'};
  const build = () => { const G = gs[+gSel.value]; tabs = {slr: lrTables(G, 'slr'), lr1: lrTables(G, 'lr1'), lalr: lrTables(G, 'lalr')};
    cmp.innerHTML = '<table class="gtab"><tr><th></th><th>SLR</th><th>LALR</th><th>LR(1)</th></tr><tr><th>状态</th><td>' + tabs.slr.n + '</td><td>' + tabs.lalr.n + '</td><td>' + tabs.lr1.n + '</td></tr><tr><th>冲突</th>' + ['slr', 'lalr', 'lr1'].map(k => '<td' + (tabs[k].conflicts.length ? ' class="bad"' : '') + '>' + tabs[k].conflicts.length + '</td>').join('') + '</tr></table>';
    showState(); };
  const showState = () => { const t = tabs[kSel.value]; stIn.max = t.n - 1; let s = Math.max(0, Math.min(t.n - 1, +stIn.value || 0)); stIn.value = s;
    const I = [...t.states[s].values()];
    const lines = I.map(it => itemStr(kSel.value === 'slr' ? [it[0], it[1], it[2]] : it));
    const acts = Object.entries(t.action[s]).map(([a, x]) => a + '：' + WORD[x[0]] + (x[0] === 's' ? ' → ' + x[1] : x[0] === 'r' ? ' ' + x[1] + ' → ' + showProd(x[2]) : ''));
    const gos = Object.entries(t.go[s]).map(([A, j]) => A + ' → ' + j);
    const cf = t.conflicts.filter(c => c[0] === s);
    items.innerHTML = lines.map(l => '<div>' + esc(l) + '</div>').join('') + '<div class="c">动作：' + esc(acts.join('；') || '无') + (gos.length ? '　转移：' + esc(gos.join('；')) : '') + '</div>' + cf.map(c => '<div class="lb">冲突：看到 ' + esc(c[1]) + ' 时，' + WORD[c[2][0]] + '还是' + WORD[c[3][0]] + '？</div>').join('');
    const G = +gSel.value;
    say.textContent = G === 1 ? '左值文法：SLR 在一个状态里看到 = 时不知道该移进还是归约（FOLLOW(R) 里有 =）；LR(1) 的向前看符号更细，没有冲突；LALR 合并以后状态和 SLR 一样少，也没有冲突。翻翻 SLR 的各个状态，找到那个标红的冲突。'
      : G === 2 ? '二义的文法：三种方法都有冲突，因为同一个句子本来就有两棵树。yacc 用 %left 声明优先级来选一个动作。'
      : G === 3 ? '悬空的 else：冲突是“看到 else 时移进还是归约”。几乎所有语言都选移进：else 跟最近的 if。'
      : '分层的算式文法：SLR 就够用，没有冲突；LR(1) 状态多出不少，LALR 合并以后回到和 SLR 一样多。'; };
  gSel.addEventListener('change', () => { stIn.value = 0; build(); }); kSel.addEventListener('change', showState); stIn.addEventListener('input', showState);
  build();
});
