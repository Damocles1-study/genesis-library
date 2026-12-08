/* ---------- 第七章 · 函数依赖和范式 ---------- */
/* 函数依赖工具（和主线第 7 步同样的算法）：属性是单个大写字母，依赖是 [左边字符串, 右边字符串] */
const fdSet = s => new Set([...s]);
const fdStr = s => [...s].sort().join('');
const fdSub = (a, b) => [...a].every(x => b.has(x));
function fdClosure(X, F){ const c = fdSet(X); let ch = true; while (ch) { ch = false; F.forEach(([l, r]) => { if (fdSub(l, c) && ![...r].every(x => c.has(x))) { [...r].forEach(x => c.add(x)); ch = true; } }); } return c; }
function fdCombos(arr, n){ const out = []; const go = (i, cur) => { if (cur.length === n) { out.push(cur.slice()); return; } for (let j = i; j < arr.length; j++) { cur.push(arr[j]); go(j + 1, cur); cur.pop(); } }; go(0, []); return out; }
function fdKeys(R, F){
  const A = [...R].sort(), onlyL = A.filter(a => !F.some(([, r]) => r.includes(a))), rest = A.filter(a => !onlyL.includes(a)), found = [];
  for (let n = 0; n <= rest.length; n++) fdCombos(rest, n).forEach(ex => {
    const k = new Set(onlyL.concat(ex));
    if (found.some(f => fdSub(f, k))) return;
    if (A.every(a => fdClosure(k, F).has(a))) found.push(k);
  });
  return found.map(fdStr);
}
function fdMin(F){
  let G = []; F.forEach(([l, r]) => [...r].forEach(a => { const f = [fdStr(l), a]; if (!G.some(g => g[0] === f[0] && g[1] === f[1])) G.push(f); }));
  G = G.map(([l, r]) => { let L = [...l]; [...l].forEach(a => { if (L.length > 1 && fdClosure(L.filter(x => x !== a), G).has(r)) L = L.filter(x => x !== a); }); return [L.join(''), r]; });
  G = G.filter((f, i) => G.findIndex(g => g[0] === f[0] && g[1] === f[1]) === i);
  [...G].forEach(f => { const rest = G.filter(g => g !== f); if (fdClosure(f[0], rest).has(f[1])) G = rest; });
  return G;
}
function fdProject(F, sub){
  const S = [...sub].sort(), out = [];
  for (let n = 1; n < S.length; n++) fdCombos(S, n).forEach(l => { const c = fdClosure(l, F), r = S.filter(a => c.has(a) && !l.includes(a)); if (r.length) out.push([l.join(''), r.join('')]); });
  return out.length ? fdMin(out) : [];
}
const fdSuper = (X, R, F) => { const c = fdClosure(X, F); return [...R].every(a => c.has(a)); };
function fdBcnfBad(R, F){ return F.find(([l, r]) => ![...r].every(a => l.includes(a)) && !fdSuper(l, R, F)) || null; }
function fdNF(R, F){
  const keys = fdKeys(R, F), prime = new Set(keys.join('')), np = [...R].filter(a => !prime.has(a));
  if (!fdBcnfBad(R, F)) return [4, 'BCNF', ''];
  let bad3 = null;
  F.forEach(([l, r]) => [...r].forEach(a => { if (!bad3 && !l.includes(a) && !fdSuper(l, R, F) && !prime.has(a)) bad3 = l + '→' + a; }));
  if (!bad3) { const b = fdBcnfBad(R, F); return [3, '3NF', '不是 BCNF：' + b[0] + '→' + b[1] + ' 的左边不是超码']; }
  let bad2 = null;
  keys.forEach(k => { for (let n = 1; n < k.length; n++) fdCombos([...k], n).forEach(s => { const c = fdClosure(s, F); np.forEach(a => { if (!bad2 && c.has(a)) bad2 = s.join('') + '→' + a + '（' + a + ' 部分依赖于键 ' + k + '）'; }); }); });
  if (!bad2) return [2, '2NF', '不是 3NF：' + bad3 + '，非主属性传递依赖于键'];
  return [1, '1NF', '不是 2NF：' + bad2];
}
function fdBcnf(R, F){
  const out = [], todo = [fdStr(R)];
  while (todo.length) {
    const a = todo.pop(), f = fdProject(F, a), bad = fdBcnfBad(a, f);
    if (!bad) { out.push(a); continue; }
    const xp = [...fdClosure(bad[0], f)].filter(c => a.includes(c));
    todo.push(fdStr(xp), fdStr([...a].filter(c => !xp.includes(c) || bad[0].includes(c))));
  }
  return out;
}
function fdSynth(R, F){
  const G = fdMin(F), groups = new Map();
  G.forEach(([l, r]) => { if (!groups.has(l)) groups.set(l, fdSet(l)); groups.get(l).add(r); });
  let rels = [...groups.values()].map(fdStr);
  rels = rels.filter(r => !rels.some(o => o !== r && fdSub(r, fdSet(o)) && o.length > r.length));
  rels = rels.filter((r, i) => rels.indexOf(r) === i);
  const ks = fdKeys(R, F);
  if (!ks.some(k => rels.some(r => fdSub(k, fdSet(r))))) rels.push(ks[0]);
  return rels;
}
function fdLossless(R, parts, F){
  const A = [...R].sort(), tab = parts.map((p, i) => A.map(c => p.includes(c) ? 'a' : 'b' + i));
  let ch = true;
  while (ch) {
    ch = false;
    F.forEach(([l, r]) => {
      const li = [...l].map(c => A.indexOf(c));
      for (let i = 0; i < tab.length; i++) for (let j = i + 1; j < tab.length; j++) {
        if (!li.every(k => tab[i][k] === tab[j][k])) continue;
        [...r].forEach(c => { const k = A.indexOf(c), x = tab[i][k], y = tab[j][k]; if (x === y) return; const keep = x === 'a' ? x : y === 'a' ? y : (x < y ? x : y), old = keep === x ? y : x; tab.forEach(row => { if (row[k] === old) row[k] = keep; }); ch = true; });
      }
    });
  }
  return tab.some(row => row.every(v => v === 'a'));
}
function fdLost(F, parts){
  return F.filter(([l, r]) => { let z = fdSet(l); for (;;) { const n = z.size; parts.forEach(p => { const c = fdClosure([...z].filter(x => p.includes(x)), F); [...p].forEach(x => { if (c.has(x)) z.add(x); }); }); if (z.size === n) break; } return ![...r].every(a => z.has(a)); });
}
const fdText = F => F.map(([l, r]) => l + '→' + r).join('，');

dev('#fdFig', box => {
  const EX = [
    ['大表 save', 'PHIKQ', 'P', 'P->H\nI->K\nPI->Q', 'P 名字 H 血量 I 物品 K 种类 Q 数量'],
    ['上课表', 'STC', 'T', 'T->C\nSC->T', 'S 学生 T 老师 C 课'],
    ['任务登记', 'PGLTWD', 'P', 'P->G\nG->L\nT->W\nPT->D', '第二层的典型题'],
    ['ABCDE', 'ABCDE', 'A', 'A->B\nB->C\nC->A\nBD->E', '第二层的例题'],
    ['ABCDEG', 'ABCDEG', 'AB', 'AB->C\nC->A\nBC->D\nACD->B\nD->EG\nBE->C\nCG->BD\nCE->AG', '教科书上的大例子'],
  ];
  const R = $('[data-k="R"]', box), X = $('[data-k="X"]', box), Ft = $('[data-k="F"]', box), out = $('[data-k="out"]', box);
  let note = EX[0][4];
  const go = () => {
    const rs = R.value.toUpperCase().replace(/[^A-Z]/g, ''), uniq = [...new Set(rs)].join('');
    if (!uniq) { out.innerHTML = '<p class="err">先填属性。</p>'; return; }
    if (uniq.length > 12) { out.innerHTML = '<p class="err">属性最多 12 个（求候选键要试很多种组合）。</p>'; return; }
    const F = [], bad = [];
    Ft.value.split(/\n|;|，|,(?=\s*[A-Z]+\s*-)/).map(s => s.trim()).filter(Boolean).forEach(s => {
      const m = s.toUpperCase().replace(/→/g, '->').match(/^([A-Z\s]+)-+>([A-Z\s]+)$/);
      if (!m) { bad.push(s); return; }
      const l = m[1].replace(/\s/g, ''), r = m[2].replace(/\s/g, '');
      if ([...l + r].some(c => !uniq.includes(c))) { bad.push(s + '（用了属性里没有的字母）'); return; }
      F.push([l, r]);
    });
    if (bad.length) { out.innerHTML = '<p class="err">看不懂：' + esc(bad.join('；')) + '。一行写一条，像 AB-&gt;C。</p>'; return; }
    const x = X.value.toUpperCase().replace(/[^A-Z]/g, '');
    const keys = fdKeys(uniq, F), prime = new Set(keys.join('')), nf = fdNF(uniq, F), mc = fdMin(F);
    const B = fdBcnf(uniq, F), S = fdSynth(uniq, F);
    const judge = parts => (fdLossless(uniq, parts, F) ? '<span class="ok">无损</span>' : '<span class="err">有损</span>') + '，' + (fdLost(F, parts).length ? '<span class="err">丢了依赖 ' + fdText(fdLost(F, parts)) + '</span>' : '<span class="ok">保持依赖</span>');
    out.innerHTML = '<table class="dbt"><tr><th>项</th><th>结果</th></tr>' +
      (note ? '<tr><td>说明</td><td>' + esc(note) + '</td></tr>' : '') +
      (x ? '<tr><td>' + x + '<sup>+</sup></td><td><code>' + fdStr(fdClosure(x, F)) + '</code>' + (fdSuper(x, uniq, F) ? '（是超码）' : '') + '</td></tr>' : '') +
      '<tr><td>候选键</td><td><code>' + keys.join('　') + '</code></td></tr>' +
      '<tr><td>主属性 / 非主属性</td><td><code>' + [...uniq].filter(a => prime.has(a)).join('') + '</code> / <code>' + ([...uniq].filter(a => !prime.has(a)).join('') || '（没有）') + '</code></td></tr>' +
      '<tr><td>最小覆盖</td><td><code>' + fdText(mc) + '</code></td></tr>' +
      '<tr><td>最高范式</td><td><b>' + nf[1] + '</b>' + (nf[2] ? '　' + esc(nf[2]) : '') + '</td></tr>' +
      '<tr><td>BCNF 分解</td><td><code>' + B.map(p => '(' + p + ')').join(' ') + '</code><br>' + judge(B) + '</td></tr>' +
      '<tr><td>3NF 合成</td><td><code>' + S.map(p => '(' + p + ')').join(' ') + '</code><br>' + judge(S) + '</td></tr></table>';
  };
  const exb = $('[data-k="ex"]', box);
  exb.innerHTML = EX.map((e, i) => '<button class="btn" data-i="' + i + '">' + e[0] + '</button>').join('');
  exb.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; const x = EX[+b.dataset.i]; R.value = x[1]; X.value = x[2]; Ft.value = x[3]; note = x[4]; go(); });
  [R, X, Ft].forEach(el => el.addEventListener('input', () => { note = ''; }));
  $('[data-x="go"]', box).addEventListener('click', go);
  go();
});

dev('#splitFig', box => {
  const out = $('[data-k="out"]', box), say = $('.say', box);
  let big, P, I, V, mark;
  const reset = () => {
    big = FLAT.map(r => r.slice());
    P = ISLE_PLAYERS.map(r => [r[1], r[2]]); I = ISLE_ITEMS.map(r => [r[1], r[2]]);
    V = ISLE_INV.map(([p, i, q]) => [ISLE_PLAYERS.find(r => r[0] === p)[1], ISLE_ITEMS.find(r => r[0] === i)[1], q]);
    mark = {big: new Set(), P: new Set(), I: new Set(), V: new Set(), gone: ''};
  };
  const draw = () => {
    const hi = k => (r, i) => mark[k].has(i) ? 'hi' : '';
    out.innerHTML = '<div><h5>一张大表 save</h5>' + tableHtml(['名字', '血量', '物品', '种类', '数量'], big, {caption: big.length + ' 行', hi: hi('big')}) + '</div>' +
      '<div><h5>三张小表</h5>' + tableHtml(['名字', '血量'], P, {caption: 'players', hi: hi('P')}) + tableHtml(['物品', '种类'], I, {caption: 'items', hi: hi('I')}) + tableHtml(['名字', '物品', '数量'], V, {caption: 'inv', hi: hi('V'), limit: 20}) + '</div>';
  };
  const acts = [
    ['豆子改名叫“豆豆”', () => {
      big.forEach((r, i) => { if (r[0] === '豆子') { r[0] = '豆豆'; mark.big.add(i); } });
      P.forEach((r, i) => { if (r[0] === '豆子') { r[0] = '豆豆'; mark.P.add(i); } });
      V.forEach((r, i) => { if (r[0] === '豆子') { r[0] = '豆豆'; mark.V.add(i); } });
      say.innerHTML = '大表要改 ' + mark.big.size + ' 行，漏改一行就会同时有“豆子”和“豆豆”。小表里，名字只在 players 记了一次（这里 inv 用的是名字，所以也跟着改了 ' + mark.V.size + ' 行；真正的 inv 用编号 2，一行都不用改）。';
    }],
    ['新物品“铁锭”，还没人有', () => {
      I.push(['铁锭', '材料']); mark.I.add(I.length - 1);
      say.innerHTML = '小表：items 加一行就行。大表：每一行都得写一个人和一个数量，铁锭没人有，就<b>放不进去</b>；硬放的话，名字、血量、数量只好空着。';
    }],
    ['米粒吃掉了她的面包', () => {
      const i = big.findIndex(r => r[0] === '米粒' && r[2] === '面包'); big.splice(i, 1);
      const j = V.findIndex(r => r[0] === '米粒' && r[1] === '面包'); V.splice(j, 1);
      const k = I.findIndex(r => r[0] === '面包'); mark.I.add(k);
      say.innerHTML = '两边各删一行。可是大表里只有那一行提到面包，删掉以后，“面包是食物”这件事也<b>跟着没了</b>。小表里，面包还好好地在 items 里（亮着的那行）。';
    }],
  ];
  btnRow($('[data-k="acts"]', box), acts.map(a => a[0]).concat(['重来']), -1, i => { reset(); if (i < acts.length) acts[i][1](); else say.textContent = '恢复原样了。'; draw(); });
  reset(); draw();
  say.textContent = '点上面的按钮。每次点都会先恢复原样再做。';
});
