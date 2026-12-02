/* ---------- 第十五章：短路的跳转；回填一步一步 ---------- */
const NEGREL = {'<': '>=', '>=': '<', '>': '<=', '<=': '>', '==': '!=', '!=': '=='};
/* 和主线 TacGen2.cond 一样的跳转翻译：lt / lf 为 null 表示“掉下去” */
function jumpCode(e){
  const code = []; let n = 0; const L = () => 'L' + (++n);
  const ex = x => x.num !== undefined ? String(x.num) : x.name;
  const cond = (e, lt, lf) => {
    if (e.op && ['<', '<=', '>', '>=', '==', '!='].includes(e.op)) {
      if (e.l.op || e.r.op) throw new Error('比较的两边只能是名字或数');
      const a = ex(e.l), b = ex(e.r);
      if (lt && lf) { code.push({k: 'if', a, rel: e.op, b, to: lt}); code.push({k: 'goto', to: lf}); }
      else if (lt) code.push({k: 'if', a, rel: e.op, b, to: lt});
      else code.push({k: 'if', a, rel: NEGREL[e.op], b, to: lf});
    } else if (e.op === 'and') { if (lf) { cond(e.l, null, lf); cond(e.r, lt, lf); } else { const s = L(); cond(e.l, null, s); cond(e.r, lt, null); code.push({k: 'label', to: s}); } }
    else if (e.op === 'or') { if (lt) { cond(e.l, lt, null); cond(e.r, lt, lf); } else { const s = L(); cond(e.l, s, null); cond(e.r, null, lf); code.push({k: 'label', to: s}); } }
    else if (e.op === 'not') cond(e.e, lf, lt);
    else throw new Error('条件里只能有比较、and、or、not');
  };
  cond(e, null, '假');
  code.push({k: 'body', s: '（条件为真：执行 then 那一段）'}); code.push({k: 'goto', to: '完了'});
  code.push({k: 'label', to: '假'}); code.push({k: 'body', s: '（条件为假：执行 else 那一段）'}); code.push({k: 'label', to: '完了'});
  return code;
}
dev('#jumpFig', fig => {
  const inp = $('input', fig), varsB = $('[data-k="vars"]', fig), codeB = $('[data-k="code"]', fig), res = $('[data-k="res"]', fig), say = $('.say', fig);
  const vals = {a: 1, b: 2, c: 5, d: 3, e: 4, f: 6};
  const draw = () => {
    let e, code; try { e = exprParse(inp.value); code = jumpCode(e); } catch (err) { codeB.innerHTML = ''; res.innerHTML = ''; say.innerHTML = '<span class="err">' + esc(err.message) + '</span>'; return; }
    const names = [...new Set((inp.value.match(/[A-Za-z_]\w*/g) || []).filter(x => !['and', 'or', 'not', 'true', 'false'].includes(x)))];
    varsB.innerHTML = names.map(n => '<label style="font-family:var(--f-mono)">' + n + ' = <input type="number" data-n="' + n + '" value="' + (vals[n] ?? 0) + '" style="width:4em"></label>').join('');
    const lab = {}; code.forEach((c, i) => { if (c.k === 'label') lab[c.to] = i; });
    const env = {}; names.forEach(n => env[n] = vals[n] ?? 0);
    const val = x => /^-?\d+$/.test(x) ? +x : env[x];
    const hit = new Set(); let pc = 0, steps = 0, evals = 0, branch = '';
    while (pc < code.length && steps++ < 100) { hit.add(pc); const c = code[pc];
      if (c.k === 'if') { evals++; const A = val(c.a), B = val(c.b); const ok = {'<': A < B, '<=': A <= B, '>': A > B, '>=': A >= B, '==': A === B, '!=': A !== B}[c.rel]; pc = ok ? lab[c.to] : pc + 1; }
      else if (c.k === 'goto') pc = lab[c.to]; else { if (c.k === 'body') branch = c.s; pc++; } }
    codeB.innerHTML = code.map((c, i) => { const s = c.k === 'if' ? '    if ' + c.a + ' ' + c.rel + ' ' + c.b + ' goto ' + c.to : c.k === 'goto' ? '    goto ' + c.to : c.k === 'label' ? c.to + ':' : '    ' + c.s;
      return '<div' + (hit.has(i) ? ' class="hi"' : '') + '>' + (c.k === 'label' ? '<span class="lb">' + esc(s) + '</span>' : esc(s)) + '</div>'; }).join('');
    let truth; try { truth = exprEval(e, env); } catch (er) { truth = null; }
    const cmps = code.filter(c => c.k === 'if').length;
    res.innerHTML = '结果：<b>' + (truth ? '真' : '假') + '</b><br>' + esc(branch) + '<br>一共 ' + cmps + ' 个比较，实际算了 <b>' + evals + '</b> 个。';
    say.textContent = evals < cmps ? '有 ' + (cmps - evals) + ' 个比较根本没有执行：前面的结果已经决定了一切（短路）。' : '这一次每个比较都算了。改改数，看哪一个比较会被跳过。';
  };
  inp.addEventListener('input', draw);
  varsB.addEventListener('input', e => { const x = e.target.closest('[data-n]'); if (!x) return; vals[x.dataset.n] = +x.value; draw(); });
  draw();
});
/* 回填：和主线 backpatch_demo 同一个方案，记下每一步 */
function bpEvents(src){
  const e = exprParse(src); const code = [], ev = [];
  const ex = x => x.num !== undefined ? String(x.num) : x.name;
  const snap = msg => ev.push({code: code.map(c => c.slice()), msg});
  const B = e => {
    if (e.op === 'or') { const [t1, f1] = B(e.l); const m = 100 + code.length; const [t2, f2] = B(e.r); f1.forEach(q => code[q - 100][1] = m); snap('or：左边为假时去算右边，把左边的假出口 {' + f1.join(', ') + '} 填成 ' + m + '。'); return [t1.concat(t2), f2]; }
    if (e.op === 'and') { const [t1, f1] = B(e.l); const m = 100 + code.length; const [t2, f2] = B(e.r); t1.forEach(q => code[q - 100][1] = m); snap('and：左边为真时去算右边，把左边的真出口 {' + t1.join(', ') + '} 填成 ' + m + '。'); return [t2, f1.concat(f2)]; }
    if (e.op === 'not') { const [t, f] = B(e.e); snap('not：真出口和假出口对调。'); return [f, t]; }
    if (!['<', '<=', '>', '>=', '==', '!='].includes(e.op)) throw new Error('只能用比较、and、or、not');
    const i = 100 + code.length; code.push(['if ' + ex(e.l) + ' ' + e.op + ' ' + ex(e.r) + ' goto', null]); code.push(['goto', null]);
    snap('比较 ' + ex(e.l) + ' ' + e.op + ' ' + ex(e.r) + '：生成 ' + i + '（真就跳）和 ' + (i + 1) + '（假就跳），目标都先空着。'); return [[i], [i + 1]];
  };
  const [t, f] = B(e); snap('完成。真出口 truelist = {' + t.join(', ') + '}，假出口 falselist = {' + f.join(', ') + '}：交给外面的 if 或 while 去填。');
  return ev;
}
dev('#bpFig', fig => {
  const sel = $('select', fig), codeB = $('[data-k="code"]', fig), say = $('.say', fig);
  let ev = [], k = 0;
  const reset = () => { ev = bpEvents(sel.value); k = 0; draw(); };
  const draw = () => { const E = k ? ev[k - 1] : {code: [], msg: '点“下一步”。'};
    const prev = k > 1 ? ev[k - 2].code : [];
    codeB.innerHTML = E.code.map((c, i) => '<div' + (!prev[i] || prev[i][1] !== c[1] ? ' class="hi"' : '') + '><span class="a">' + (100 + i) + ':  </span>' + esc(c[0]) + ' ' + (c[1] === null ? '___' : c[1]) + '</div>').join('') || '<div class="c">（还没有）</div>';
    say.textContent = E.msg; };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; k = b.dataset.x === 'all' ? ev.length : (k < ev.length ? k + 1 : 0); draw(); });
  sel.addEventListener('change', reset);
  reset();
});
