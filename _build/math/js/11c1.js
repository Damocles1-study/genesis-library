/* ---------- 第一章：命题逻辑（和主线第 1 步同一套规则） ----------
   优先级：非 > 与 > 或 > 蕴涵 > 等价；蕴涵右结合。 */
const LOP = {'¬': '非', '~': '非', '!': '非', '非': '非', 'not': '非', '∧': '与', '&': '与', '与': '与', 'and': '与',
  '∨': '或', '|': '或', '或': '或', 'or': '或', '→': '则', '⇒': '则', '↔': '同', '⇔': '同'};
function lgTokens(s){
  const out = []; let i = 0;
  while (i < s.length) {
    const c = s[i];
    if (/\s/.test(c)) { i++; continue; }
    if (s.startsWith('<->', i)) { out.push('同'); i += 3; continue; }
    if (s.startsWith('->', i)) { out.push('则'); i += 2; continue; }
    if (c === '(' || c === ')' || c === '（' || c === '）') { out.push(c === '（' ? '(' : c === '）' ? ')' : c); i++; continue; }
    if (LOP[c]) { out.push(LOP[c]); i++; continue; }
    if (/[\p{L}\p{N}_]/u.test(c)) { let j = i; while (j < s.length && /[\p{L}\p{N}_]/u.test(s[j]) && !LOP[s[j]]) j++; const w = s.slice(i, j); out.push(LOP[w] || w); i = j; continue; }
    throw new Error('看不懂的字符：' + c);
  }
  return out;
}
function lgParse(s){
  const t = lgTokens(s); let p = 0;
  const peek = () => t[p], eat = x => { if (x && t[p] !== x) throw new Error('这里应该是 ' + x + '，却是 ' + (t[p] || '结尾')); return t[p++]; };
  const iff = () => { let a = imp(); while (peek() === '同') { eat(); a = ['同', a, imp()]; } return a; };
  const imp = () => { const a = dis(); if (peek() === '则') { eat(); return ['则', a, imp()]; } return a; };
  const dis = () => { let a = con(); while (peek() === '或') { eat(); a = ['或', a, con()]; } return a; };
  const con = () => { let a = neg(); while (peek() === '与') { eat(); a = ['与', a, neg()]; } return a; };
  const neg = () => {
    if (peek() === '非') { eat(); return ['非', neg()]; }
    if (peek() === '(') { eat('('); const a = iff(); eat(')'); return a; }
    const k = eat();
    if (k === undefined || ['与', '或', '则', '同', ')'].includes(k)) throw new Error('少了一个命题');
    if (k === '真' || k === 'T' || k === '1') return ['c', true];
    if (k === '假' || k === 'F' || k === '0') return ['c', false];
    return ['v', k];
  };
  const tree = iff(); if (p < t.length) throw new Error('多出来的：' + t[p]);
  return tree;
}
const lgNames = (tr, acc = []) => { if (tr[0] === 'v') { if (!acc.includes(tr[1])) acc.push(tr[1]); } else if (tr[0] !== 'c') tr.slice(1).forEach(x => lgNames(x, acc)); return acc; };
function lgVal(tr, env){
  switch (tr[0]) {
    case 'v': return env[tr[1]];
    case 'c': return tr[1];
    case '非': return !lgVal(tr[1], env);
  }
  const a = lgVal(tr[1], env), b = lgVal(tr[2], env);
  return tr[0] === '与' ? a && b : tr[0] === '或' ? a || b : tr[0] === '则' ? !a || b : a === b;
}
const lgShow = tr => tr[0] === 'v' ? tr[1] : tr[0] === 'c' ? (tr[1] ? '真' : '假') : tr[0] === '非' ? '¬' + (tr[1][0] === 'v' || tr[1][0] === 'c' || tr[1][0] === '非' ? lgShow(tr[1]) : '(' + lgShow(tr[1]) + ')') :
  '(' + lgShow(tr[1]) + ' ' + {'与': '∧', '或': '∨', '则': '→', '同': '↔'}[tr[0]] + ' ' + lgShow(tr[2]) + ')';
dev('#ttFig', fig => {
  const inp = $('[data-k="in"]', fig), out = $('[data-k="out"]', fig), say = $('.say', fig);
  $('[data-k="keys"]', fig).innerHTML = ['¬', '∧', '∨', '→', '↔', '(', ')'].map(k => '<button class="btn" data-ins="' + k + '">' + k + '</button>').join('') + '<button class="btn pri" data-go>列表</button>';
  const EX = ['(草 | 沙) & ~团团', 'p -> q', '~(p & q) <-> (~p | ~q)', '((p -> q) & p) -> q', '((p -> q) & q) -> p', '(p -> q) & ~r', 'p & ~p'];
  $('[data-k="ex"]', fig).innerHTML = EX.map((e, i) => '<button class="btn" data-ex="' + i + '" style="font-size:13px">' + esc(e) + '</button>').join('');
  function go(){
    let tr;
    try { tr = lgParse(inp.value); } catch (err) { out.innerHTML = ''; say.innerHTML = '<span style="color:var(--red)">' + esc(err.message) + '</span>'; return; }
    const vs = lgNames(tr);
    if (vs.length > 6) { out.innerHTML = ''; say.textContent = '命题太多了（' + vs.length + ' 个，表要 ' + 2 ** vs.length + ' 行）。最多 6 个。'; return; }
    let h = '<table class="ttab"><tr>' + vs.map(v => '<th>' + esc(v) + '</th>').join('') + '<th>' + esc(lgShow(tr)) + '</th></tr>';
    let nT = 0; const R = 2 ** vs.length, mins = [];
    for (let r = 0; r < R; r++) {
      const env = {}; vs.forEach((v, i) => env[v] = !((r >> (vs.length - 1 - i)) & 1));
      const val = lgVal(tr, env); if (val) { nT++; mins.push(R - 1 - r); }
      h += '<tr' + (val ? ' class="hi"' : '') + '>' + vs.map(v => '<td class="' + (env[v] ? 't' : 'f') + '">' + (env[v] ? '真' : '假') + '</td>').join('') + '<td class="' + (val ? 't' : 'f') + '">' + (val ? '真' : '假') + '</td></tr>';
    }
    out.innerHTML = h + '</table>';
    say.innerHTML = nT === R ? '每一行都真：这是<b>永真式</b>（重言式）。' : nT === 0 ? '每一行都假：这是<b>矛盾式</b>。' :
      '有 ' + nT + ' 行真、' + (R - nT) + ' 行假：<b>可满足</b>，但不是永真。' + (depth() >= 2 ? ' 主析取范式的极小项编号（真记 1）：' + mins.sort((a, b) => a - b).map(m => 'm' + m).join(' ∨ ') + '。' : '');
  }
  const depth = () => +document.documentElement.dataset.depth || 1;
  fig.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.ins) { const s = inp.selectionStart ?? inp.value.length; inp.value = inp.value.slice(0, s) + b.dataset.ins + inp.value.slice(inp.selectionEnd ?? s); inp.focus(); inp.selectionStart = inp.selectionEnd = s + 1; }
    else if (b.hasAttribute('data-go')) go();
    else if (b.dataset.ex) { inp.value = EX[+b.dataset.ex]; go(); }
  });
  inp.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
  go();
});
dev('#kkFig', fig => {
  const PZ = [
    {n: ['甲', '乙'], s: ['“我们俩都是骗子。”', '“甲是骗子。”'], f: [a => !a[0] && !a[1], a => !a[0]]},
    {n: ['甲', '乙', '丙'], s: ['“乙是骗子。”', '“丙是骗子。”', '“甲和乙都是骗子。”'], f: [a => !a[1], a => !a[2], a => !a[0] && !a[1]]},
    {n: ['甲', '乙', '丙'], s: ['“乙和丙里至少有一个骑士。”', '“甲是骗子。”', '“乙是骗子。”'], f: [a => a[1] || a[2], a => !a[0], a => !a[1]]}
  ];
  const pzb = $('[data-k="pz"]', fig), ppl = $('[data-k="people"]', fig), say = $('.say', fig);
  let k = 0, me = [];
  btnRow(pzb, ['两个人', '三个人（一）', '三个人（二）'], 0, i => { k = i; me = PZ[k].n.map(() => true); draw(); });
  me = PZ[0].n.map(() => true);
  function draw(){
    const P = PZ[k];
    ppl.innerHTML = P.n.map((nm, i) => { const said = P.f[i](me), ok = said === me[i];
      return '<div style="display:flex;gap:10px;align-items:center;margin:8px 0;padding:6px 10px;border:1.5px solid ' + (ok ? 'var(--l1)' : 'var(--red)') + ';border-radius:8px;background:var(--card)">' +
        '<button class="btn' + (me[i] ? ' on' : '') + '" data-p="' + i + '" style="min-width:5.5em">' + nm + '：' + (me[i] ? '骑士' : '骗子') + '</button>' +
        '<span style="flex:1">' + nm + '说：' + P.s[i] + '<br><small class="dim">按你的猜法，这句话是<b>' + (said ? '真' : '假') + '</b>的；' + (me[i] ? '骑士' : '骗子') + '应该说' + (me[i] ? '真' : '假') + '话 → ' + (ok ? '<span style="color:var(--l1)">对得上</span>' : '<span style="color:var(--red)">对不上</span>') + '</small></span></div>'; }).join('');
    const all = P.n.every((_, i) => P.f[i](me) === me[i]);
    say.innerHTML = all ? '<b>全部对上了！</b>' + P.n.map((nm, i) => nm + '是' + (me[i] ? '骑士' : '骗子')).join('，') + '。' : '还有人对不上，换一换。';
  }
  ppl.addEventListener('click', e => { const b = e.target.closest('[data-p]'); if (!b) return; me[+b.dataset.p] = !me[+b.dataset.p]; draw(); });
  $('[data-x="solve"]', fig).addEventListener('click', () => {
    const P = PZ[k], n = P.n.length, rows = [];
    for (let m = 0; m < 2 ** n; m++) { const a = P.n.map((_, i) => !((m >> (n - 1 - i)) & 1)); const ok = P.n.every((_, i) => P.f[i](a) === a[i]); rows.push('<tr' + (ok ? ' class="hi"' : '') + '>' + a.map(x => '<td class="' + (x ? 't' : 'f') + '">' + (x ? '骑士' : '骗子') + '</td>').join('') + '<td>' + (ok ? '✓ 都对得上' : '✗') + '</td></tr>'); }
    say.innerHTML = '<div class="scroll-x"><table class="ttab"><tr>' + P.n.map(x => '<th>' + x + '</th>').join('') + '<th>每句话都对得上吗</th></tr>' + rows.join('') + '</table></div>只有一行全部对上：答案是唯一的。';
  });
  draw();
});
