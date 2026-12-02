/* ---------- 封面：一行岛语的旅程（记号 → 语法树 → 三地址码 → 汇编 → 机器码，最后在小芯上跑） ---------- */
dev('#coverFig', fig => {
  const inp = $('input', fig), view = $('[data-k="view"]', fig), say = $('.say', fig), st = $('.stages', fig);
  const EX = ['x = (2 + 3) * 4; print(x - 1);', 'a = 7; b = a * a - 1; print(b / 4);', 'print(1 + 2 * 3); print((1 + 2) * 3);', 'n = 1000; print(n % 7 + -n);'];
  let ex = 0, stage = 0;
  const STG = [['记号', '词法分析'], ['语法树', '语法分析'], ['三地址码', '中间代码'], ['汇编', '代码生成'], ['机器码', '汇编和运行']];
  st.innerHTML = STG.map((s, i) => '<button data-i="' + i + '"' + (i === stage ? ' class="on"' : '') + '>' + s[0] + '<small>' + s[1] + '</small></button>').join('');
  st.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; stage = +b.dataset.i; $$('button', st).forEach(x => x.classList.toggle('on', x === b)); draw(); });
  function compile(src){
    const stmts = src.split(';').map(s => s.trim()).filter(Boolean);
    const out = [];
    stmts.forEach(s => { let m = s.match(/^print\s*\((.*)\)$/);
      if (m) out.push({kind: 'print', e: exprParse(m[1])});
      else { m = s.match(/^([A-Za-z_]\w*)\s*=\s*(.+)$/); if (!m || /^(print|if|while|var|fn)$/.test(m[1])) throw new Error('看不懂“' + s + '”：封面只认“名字 = 算式”和“print(算式)”'); out.push({kind: 'set', name: m[1], e: exprParse(m[2])}); } });
    const chk = e => { if (e.op && !['+', '-', '*', '/', '%', 'neg'].includes(e.op)) throw new Error('封面的小编译器只认 + - * / % 和负号'); if (e.bool) throw new Error('封面只算整数'); if (e.l) { chk(e.l); chk(e.r); } if (e.e) chk(e.e); };
    out.forEach(s => chk(s.e));
    // 三地址码
    let tn = 0; const tac = [], vars = new Set();
    const gen = e => { if (e.num !== undefined) return String(e.num); if (e.name !== undefined) { if (!vars.has(e.name)) throw new Error(e.name + ' 还没有赋值就用了'); return e.name; }
      if (e.op === 'neg') { const a = gen(e.e); const t = 't' + (++tn); tac.push([t, '-', a]); return t; }
      const a = gen(e.l), b = gen(e.r); const t = 't' + (++tn); tac.push([t, a, e.op, b]); return t; };
    out.forEach(s => { const r = gen(s.e); if (s.kind === 'print') tac.push(['print', r]); else { tac.push([s.name, r]); vars.add(s.name); } });
    // 汇编：每个名字、每个临时变量都放在内存里（最笨、最老实的做法，第十七章就是这样开始的）
    const names = new Set(), A = ['start:'];
    const OPS = {'+': 'ADD', '-': 'SUB', '*': 'MUL', '/': 'DIV', '%': 'REM'};
    const load = (r, x) => { if (/^-?\d+$/.test(x)) { const v = +x; if (v >= 0 && v < 256) A.push('        LLI ' + r + ', ' + v + '     ; ' + r + ' = ' + v); else A.push('        SET ' + r + ', ' + v + '   ; ' + r + ' = ' + v); }
      else { names.add(x); A.push('        SET r3, ' + x); A.push('        LW  ' + r + ', 0(r3)    ; ' + r + ' = ' + x); } };
    const store = x => { names.add(x); A.push('        SET r3, ' + x); A.push('        SW  r1, 0(r3)    ; ' + x + ' = r1'); };
    tac.forEach(q => { A.push('                        ; ' + tacStr(q));
      if (q[0] === 'print') { load('r1', q[1]); A.push('        SET r3, 0xFFF0'); A.push('        SW  r1, 0(r3)    ; 打印 r1'); }
      else if (q.length === 4) { load('r1', q[1]); load('r2', q[3]); A.push('        ' + OPS[q[2]] + ' r1, r1, r2'); store(q[0]); }
      else if (q.length === 3) { load('r1', q[2]); A.push('        SUB r1, r0, r1   ; 变成相反数'); store(q[0]); }
      else { load('r1', q[1]); store(q[0]); } });
    A.push('        HALT'); [...names].forEach(n => A.push(n + ': .word 0'));
    return {stmts: out, tac, asm: A.join('\n')};
  }
  const tacStr = q => q[0] === 'print' ? 'print ' + q[1] : q.length === 4 ? q[0] + ' = ' + q[1] + ' ' + q[2] + ' ' + q[3] : q.length === 3 ? q[0] + ' = -' + q[2] : q[0] + ' = ' + q[1];
  const hx = v => (v >>> 0).toString(16).toUpperCase().padStart(4, '0');
  function draw(){
    const src = inp.value;
    const lx = daoLex(src);
    if (lx.err) { view.innerHTML = '<p class="err">' + esc(lx.err) + '</p>'; say.textContent = ''; return; }
    let C;
    try { C = compile(src); } catch (e) { view.innerHTML = (stage === 0 ? '<div class="toks">' + lx.toks.map(t => '<span data-k="' + t.k + '">' + esc(t.t) + '<small>' + TOKNAME[t.k] + '</small></span>').join('') + '</div>' : '') + '<p class="err">' + esc(e.message) + '</p>'; say.textContent = ''; return; }
    if (stage === 0) { view.innerHTML = '<div class="toks">' + lx.toks.map(t => '<span data-k="' + t.k + '">' + esc(t.t) + '<small>' + TOKNAME[t.k] + '</small></span>').join('') + '</div>';
      say.textContent = '一共 ' + lx.toks.length + ' 个记号。空格被扔掉了；“print”“x”是名字，“(2”被切成了“(”和“2”两个记号。'; }
    if (stage === 1) { view.innerHTML = '<div class="scroll-x"><svg class="tree"></svg></div>';
      const tree = {t: '程序', k: C.stmts.map(s => s.kind === 'print' ? {t: 'print', k: [astTree(s.e)]} : {t: '=', k: [{t: s.name}, astTree(s.e)]})};
      drawTree($('svg', view), tree); say.textContent = '括号不见了：先算什么、后算什么，已经画在树的形状里。乘号在加号下面，所以加法的结果先算出来。'; }
    if (stage === 2) { view.innerHTML = '<div class="asm">' + C.tac.map((q, i) => '<div><span class="a">' + String(i + 1).padStart(2) + '  </span>' + esc(tacStr(q)) + '</div>').join('') + '</div>';
      say.textContent = '每一行最多一个运算，长算式拆成一步一步，中间结果起个名字 t1、t2……这叫三地址码，第十四章细讲。'; }
    if (stage === 3) { view.innerHTML = '<div class="asm">' + esc(C.asm).split('\n').map(l => '<div>' + l.replace(/(;.*)$/, '<span class="c">$1</span>').replace(/^(\w+:)/, '<span class="lb">$1</span>') + '</div>').join('') + '</div>';
      say.textContent = '每一行三地址码变成几条小芯指令。这是最笨的翻译：每个中间结果都写回内存再读出来。第四部的优化会把它变短很多。'; }
    if (stage === 4) { let P; try { P = xxAssemble(C.asm); } catch (e) { view.innerHTML = '<p class="err">' + esc(e.message) + '</p>'; return; }
      const m = xxRun(xxMachine(P, P.labels.start));
      view.innerHTML = '<div class="asm">' + P.items.map(it => it.words.map((w, k) => '<div><span class="a">' + hx(it.pc + k) + '  </span>' + hx(w) + '  <span class="c">' + (k ? '' : esc(it.l)) + '</span></div>').join('')).join('') + '</div>' +
        '<div class="regs"><span>小芯打印：<b>' + esc(m.out.trim() || '（什么也没打）') + '</b></span><span>跑了 ' + m.steps + ' 条指令</span><span>机器码 ' + P.size + ' 个字</span></div>';
      let ok = ''; try { const env = {}; const want = []; C.stmts.forEach(s => { const v = exprEval(s.e, env); if (s.kind === 'print') want.push(v); else env[s.name] = v; }); ok = want.join(' ') === m.out.trim() ? '和直接算出来的一样。' : '咦，和直接算的不一样：' + want.join(' '); } catch (e) { ok = ''; }
      say.textContent = '左边是地址，中间是 16 位的机器码（十六进制），右边是它对应的汇编。小芯只认中间那一列。' + ok; }
  }
  inp.addEventListener('input', draw);
  $('[data-ex]', fig).addEventListener('click', () => { ex = (ex + 1) % EX.length; inp.value = EX[ex]; draw(); });
  draw();
});
