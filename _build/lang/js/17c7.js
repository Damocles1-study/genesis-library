/* ---------- 第七章：找户口；静态还是动态 ---------- */
/* 静态地给每个 Name 结点找到它的声明：返回 Map("行:列" → {name, kind, line, where}) */
function daoResolve(prog){
  const res = new Map(), scopes = [];
  const decl = (name, kind, line, where) => { scopes[scopes.length - 1].set(name, {name, kind, line, where}); };
  const look = (n) => { for (let i = scopes.length - 1; i >= 0; i--) if (scopes[i].has(n.id)) return scopes[i].get(n.id); return DAO_BUILTINS.includes(n.id) ? {name: n.id, kind: '自带函数', line: 0, where: '岛语自带'} : null; };
  const E = (e) => { if (!e) return; if (e.k === 'Name') res.set(e.line + ':' + e.col, look(e)); else ['l', 'r', 'e', 'fn', 'arr', 'idx'].forEach(k => e[k] && E(e[k])); if (e.args) e.args.forEach(E); };
  const B = (b, fnName, fresh) => { if (fresh !== false) scopes.push(new Map()); b.stmts.forEach(s => S(s, fnName)); if (fresh !== false) scopes.pop(); };
  const S = (s, fnName) => { switch (s.k) {
    case 'Var': E(s.init); decl(s.name, fnName ? '局部变量' : '全局变量', s.line, fnName ? '函数 ' + fnName + ' 里' + (scopes.length > 2 ? '（里面一层的块）' : '') : '全局'); break;
    case 'Fn': decl(s.name, '函数', s.line, fnName ? '函数 ' + fnName + ' 里' : '全局'); F(s); break;
    case 'Block': B(s, fnName); break; case 'If': E(s.cond); B(s.then, fnName); if (s.els) S(s.els, fnName); break;
    case 'While': E(s.cond); B(s.body, fnName); break; case 'Return': E(s.value); break;
    case 'Assign': E(s.target); E(s.value); break; case 'ExprStmt': E(s.expr); break; } };
  const F = f => { scopes.push(new Map()); f.params.forEach(p => decl(p, '参数', f.line, '函数 ' + f.name + ' 的参数')); B(f.body, f.name, false); scopes.pop(); };
  scopes.push(new Map());
  prog.decls.forEach(d => decl(d.name, d.k === 'Fn' ? '函数' : '全局变量', d.line, '全局'));
  prog.decls.forEach(d => d.k === 'Fn' ? F(d) : E(d.init));
  return res;
}
dev('#findFig', fig => {
  const SRC = 'var count = 0;\nfn add(n: int) {\n    var old = count;\n    count = old + n;\n}\nfn main() {\n    var i = 1;\n    while i <= 3 {\n        var i2 = i * i;\n        add(i2);\n        i = i + 1;\n    }\n    {\n        var i = 100;      // 里面这个 i 挡住了外面的 i\n        print(i);\n    }\n    print(count);\n}';
  const box = $('[data-k="code"]', fig), say = $('.say', fig);
  const res = daoResolve(daoParse(SRC));
  const toks = daoLex(SRC, true).toks;
  const draw = (pick) => {
    const target = pick ? res.get(pick) : null;
    let lines = [''], ln = 1;
    toks.forEach(t => { const parts = esc(t.t).split('\n'); parts.forEach((p, k) => { if (k) { lines.push(''); ln++; }
      if (t.k === 'name') lines[lines.length - 1] += '<span class="name" data-p="' + t.line + ':' + t.col + '" style="' + (pick === t.line + ':' + t.col ? 'outline:2px solid var(--main);' : '') + 'text-decoration:underline dotted">' + p + '</span>';
      else lines[lines.length - 1] += t.k === 'ws' ? p : '<span class="' + (t.k === 'op' ? '' : t.k) + '">' + p + '</span>'; }); });
    box.innerHTML = lines.map((l, k) => '<div style="' + (target && target.line === k + 1 ? 'background:var(--hl)' : '') + '"><span style="color:var(--ink-3);display:inline-block;width:2.2em">' + (k + 1) + '</span>' + l + '</div>').join('');
    if (!pick) { say.textContent = '点一个名字。'; return; }
    const nm = pick && toks.find(t => t.line + ':' + t.col === pick);
    say.textContent = !target ? '“' + nm.t + '”没有声明过！' : target.line ? '第 ' + nm.line + ' 行的“' + nm.t + '”：' + target.kind + '，第 ' + target.line + ' 行声明，住在' + target.where + '。' : '“' + nm.t + '”是岛语自带的函数，不用声明。';
  };
  box.addEventListener('click', e => { const s = e.target.closest('[data-p]'); if (s) draw(s.dataset.p); });
  draw(null);
});
dev('#dynFig', fig => {
  const ta = $('textarea', fig), s = $('[data-k="s"]', fig), d = $('[data-k="d"]', fig), say = $('.say', fig);
  const go = () => { let a, b; try { a = daoRun(ta.value).out; b = daoRun(ta.value, {dynamic: true}).out; } catch (e) { s.textContent = d.textContent = ''; say.innerHTML = '<span class="err">' + esc(e.message) + '</span>'; return; }
    s.textContent = a || '（空）'; d.textContent = b || '（空）'; say.textContent = a === b ? '这个程序两种作用域打出来一样。' : '不一样！同一个名字，按“写在哪儿”和按“从哪儿被调用”找到了不同的变量。'; };
  ta.addEventListener('input', go); go();
});
