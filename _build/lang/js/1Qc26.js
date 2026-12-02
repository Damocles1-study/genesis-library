/* ---------- 第二十六章：一步一步自举；小芯上的岛语词法分析器；坏编译器 ---------- */
function tDiagram(x, y, S, T, I, o) {
  // 横杠 [x, x+W]，竖杠在 stemX 处，宽 40；o: {W, stem (相对 x), dash, hi, name}
  o = o || {}; const W = o.W || 120, sx = x + (o.stem === undefined ? (W - 40) / 2 : o.stem);
  const st = 'fill="' + (o.hi ? 'color-mix(in srgb,var(--main) 14%,var(--card))' : 'var(--card)') + '" stroke="var(--main)" stroke-width="1.6"' + (o.dash ? ' stroke-dasharray="5 3"' : '');
  let h = '<path d="M' + x + ' ' + y + 'h' + W + 'v30h' + (-(x + W - sx - 40)) + 'v40h-40v-40h' + (-(sx - x)) + 'z" ' + st + '/>';
  h += txt(x + 22, y + 19, S, {s: 12.5, w: true}) + txt(x + W - 22, y + 19, T, {s: 12.5, w: true}) + txt(sx + 20, y + 54, I, {s: 12, c: 'var(--ter)', w: true});
  if (o.name) h += txt(x + W / 2, y - 6, o.name, {s: 11.5, c: 'var(--ink-3)'});
  return h;
}
function machineBox(x, y, label) {
  return '<path d="M' + (x - 6) + ' ' + y + 'h52l-8 26h-36z" fill="var(--paper-2)" stroke="var(--ink-3)" stroke-width="1.2"/>' + txt(x + 20, y + 40, label, {s: 11, c: 'var(--ink-3)'});
}
dev('#bootFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const STEPS = [
    {say: '第一个编译器 C0：主线的 dao.py。它读岛语、出小芯汇编（岛 → 小芯），自己是用 Python 写的，所以要放在 Python 解释器上跑。'},
    {say: '用岛语把编译器再写一遍，得到源程序 S（读岛语、出小芯，用岛语写）。虚线表示它还只是一堆源代码，没法跑。书里只写了其中词法分析器那一段（DAO_LEXER）。'},
    {say: '把 S 交给 C0 编译。C0 在 Python 上跑，读的是岛语、出的是小芯码，于是 S 被翻成了 C1：还是“读岛语、出小芯”，但它自己已经是小芯机器码了。主线第 26 步对词法分析器做的就是这一步。'},
    {say: '现在不需要 Python 了：把 S 交给在小芯上跑的 C1，再编译一次，得到 C2。'},
    {say: 'C1 是 C0 编出来的，C2 是 C1 编出来的。如果编译器是对的，C1 和 C2 应该一个字都不差（不动点）。一样，就说明自举成功，Python 版可以退休；不一样，就有地方错了。GCC 的三阶段自举比较的就是这样两份。'}];
  let k = 0;
  const draw = () => {
    let h = '';
    if (k === 0) { h += tDiagram(250, 60, '岛', '小芯', 'Python', {name: 'C0'}) + machineBox(290, 130, 'Python 解释器'); }
    else if (k === 1) { h += tDiagram(90, 60, '岛', '小芯', 'Python', {name: 'C0'}) + machineBox(130, 130, 'Python 解释器') + tDiagram(400, 60, '岛', '小芯', '岛', {name: 'S（源程序）', dash: true, hi: true}); }
    else {
      const second = k >= 3, comp = second ? 'C1' : 'C0', ci = second ? '小芯' : 'Python';
      h += tDiagram(30, 30, '岛', '小芯', '岛', {name: 'S', dash: true});
      h += tDiagram(70, 100, '岛', '小芯', ci, {W: 240, stem: 100, name: comp + '（编译 S 的编译器）'}) + machineBox(170, 170, second ? '小芯' : 'Python 解释器');
      h += tDiagram(230, 30, '岛', '小芯', '小芯', {name: second ? 'C2（结果）' : 'C1（结果）', hi: true});
      h += '<path d="M150 45 H222" stroke="var(--ink-3)" stroke-width="1.4" marker-end="url(#bootAr)" stroke-dasharray="4 3"/>';
      if (k === 4) h += tDiagram(470, 30, '岛', '小芯', '小芯', {name: 'C1'}) + txt(410, 52, '=', {s: 22, w: true, c: 'var(--l1)'}) + txt(530, 140, '一样吗？逐字比较', {s: 12.5, c: 'var(--l1)', w: true});
    }
    svg.innerHTML = '<defs><marker id="bootAr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ink-3)"/></marker></defs>' + h;
    say.textContent = '第 ' + (k + 1) + ' / ' + STEPS.length + ' 步：' + STEPS[k].say;
  };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; k = b.dataset.x === 'reset' ? 0 : Math.min(STEPS.length - 1, k + 1); draw(); });
  draw();
});
dev('#selfLexFig', fig => {
  const B = LANG4.boot, sel = $('select', fig), ta = $('textarea', fig), tbl = $('[data-k="tbl"]', fig), say = $('.say', fig);
  $('[data-k="size"]', fig).textContent = B.lexsize;
  let prog = null;
  const PROGS = {sample: LANG3.progs.SAMPLE.src, self: B.lexer, mine: '// 自己写一段试试\nvar s = "hi"; // 一个字符串\nfn f(x: int) -> int { return x * 0x10 + \'a\'; }'};
  const jsCount = src => { const r = daoLex(src, true); if (r.err) return {err: r.err}; const c = [0, 0, 0, 0, 0]; r.toks.forEach(t => { const i = {kw: 0, name: 0, num: 1, str: 2, op: 3, cmt: 4}[t.k]; if (i !== undefined) c[i]++; }); return {c}; };
  const go = () => {
    const src = ta.value;
    if (src.length > 0xF000 - 0x9000 - 1) { say.textContent = '太长了，小芯的内存放不下。'; return; }
    try { if (!prog) prog = xxAssemble(B.lexasm); } catch (e) { say.innerHTML = '<span class="err">' + esc(e.message) + '</span>'; return; }
    const m = xxMachine(prog, prog.labels.start);
    for (let i = 0; i < src.length; i++) m.mem[0x9000 + i] = src.charCodeAt(i);
    m.mem[0x9000 + src.length] = 0;
    xxRun(m, 3e6);
    const got = m.halted ? m.out.trim().split(/\s+/).map(Number) : null, J = jsCount(src);
    const names = ['名字', '数', '字符串', '符号', '注释'];
    tbl.innerHTML = '<table class="gtab"><tr><th></th>' + names.map(n => '<th>' + n + '</th>').join('') + '</tr><tr><th>小芯上的<br>岛语版</th>' + names.map((_, i) => '<td>' + (got ? got[i] : '—') + '</td>').join('') + '</tr><tr><th>第一章的<br>切法</th>' + names.map((_, i) => '<td>' + (J.c ? J.c[i] : '—') + '</td>').join('') + '</tr></table>';
    const same = got && J.c && got.every((v, i) => v === J.c[i]);
    say.innerHTML = (got ? '小芯执行了 ' + m.steps + ' 条指令。' : '小芯跑了 ' + m.steps + ' 条指令还没停（多半是字符串没有结束，它一直往后找引号）。') + (J.err ? '第一章的切法报错：' + esc(J.err) + '。岛语版不检查错误' + (got ? '：字符串没结束时它一直往后找引号，直到在内存别处碰巧遇到一个才停下，数出来的数就不可信了' : '') + '。这是简化版的代价。' : got ? (same ? '两边一样。' : '两边不一样：岛语版很简陋（比如不认识的字符也算符号），这也是一种差分测试。') : '');
  };
  sel.addEventListener('change', () => { ta.value = PROGS[sel.value]; go(); });
  fig.addEventListener('click', e => { if (e.target.closest('[data-x="go"]')) go(); });
  ta.value = PROGS.sample; go();
});
function tacRunCheck(lines, pin) {
  // 只认识这几种三地址码：if a != N goto L / return k / L:
  const lab = {}; lines.forEach((l, i) => { const m = l.match(/^(\w+):$/); if (m) lab[m[1]] = i; });
  for (let pc = 0, n = 0; pc < lines.length && n < 100; pc++, n++) {
    const l = lines[pc]; let m;
    if ((m = l.match(/^if (\w+) != (-?\d+) goto (\w+)$/))) { if (pin !== +m[2]) pc = lab[m[3]]; }
    else if ((m = l.match(/^return (-?\d+)$/))) return +m[1];
  }
  return null;
}
dev('#trustFig', fig => {
  const B = LANG4.boot, src = $('[data-k="src"]', fig), res = $('[data-k="res"]', fig), inp = $('input', fig), say = $('.say', fig);
  src.innerHTML = daoHighlight(B.login);
  let three = -1;
  const T3 = ['第一步：在编译器里加一段——“如果正在编译的是 login，就插入后门”。这就是主线的坏编译器。可是编译器的源程序里有这一段，有人读源码就会发现。',
    '第二步：再加一段——“如果正在编译的是编译器自己，就把第一步和第二步这两段代码也插进去”。用这个编译器把（干净的）编译器源码编译一遍，得到一个带着这两段本事的编译器二进制。',
    '第三步：把这两段从编译器的源程序里删掉，发布干净的源码。以后每个人用那个二进制编译干净的源码，得到的新编译器照样带着这两段本事；编译 login 照样插后门。源码里什么都看不出来。'];
  const tacTable = () => '<div class="grid2"><div><b style="font-size:13px">好编译器生成的 check</b><div class="asm">' + B.tacgood.map(l => '<div>' + esc(l) + '</div>').join('') + '</div></div><div><b style="font-size:13px">坏编译器生成的 check</b><div class="asm">' + B.tacbad.map((l, i) => '<div' + (i < B.tacbad.length - B.tacgood.length ? ' class="hi"' : '') + '>' + esc(l) + '</div>').join('') + '</div></div></div>';
  const tryPin = () => {
    const pin = parseInt(inp.value, 10);
    if (isNaN(pin)) { say.textContent = '输入一个数。'; return; }
    const g = tacRunCheck(B.tacgood, pin), b = tacRunCheck(B.tacbad, pin);
    res.innerHTML = '<div class="kv"><div>好编译器编译的程序<b>' + (g ? '进去了' : '进不去') + '</b></div><div>坏编译器编译的程序<b>' + (b ? '进去了' : '进不去') + '</b></div></div>';
    say.textContent = g === b ? '两个程序的反应一样。试试 4321。' : '同一份源程序，坏编译器编译的那个让 ' + pin + ' 进去了。源程序里没有这个数，只有看编译出来的代码才能发现（按“看三地址码”）。';
  };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'try') { three = -1; tryPin(); }
    else if (b.dataset.x === 'tac') { three = -1; res.innerHTML = tacTable(); say.textContent = '坏编译器在 check 的开头加了三行（高亮）。机器码里也一样多出了这几条，可谁会去读机器码呢？'; }
    else { three = (three + 1) % 3; res.innerHTML = '<ol class="plain">' + T3.map((t, i) => '<li' + (i === three ? ' style="font-weight:700"' : ' style="opacity:.55"') + '>' + t + '</li>').join('') + '</ol>'; say.textContent = three < 2 ? '再按一次看下一步。' : '这就是汤普森 1984 年描述的攻击。第三层讲人们怎样对付它。'; } });
  inp.addEventListener('keydown', e => { if (e.key === 'Enter') { three = -1; tryPin(); } });
  tryPin();
});
