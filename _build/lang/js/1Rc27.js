/* ---------- 尾声：方格岛（岛语版，在网页里的小芯上跑）；全书地图 ---------- */
dev('#islandFig', fig => {
  const I = LANG4.island, mapBox = $('[data-k="map"]', fig), kvb = $('.kv', fig), say = $('.say', fig);
  $('[data-k="src"]', fig).innerHTML = daoHighlight(I.src);
  let prog = null, keys = '';
  const data = I.map.join('');
  const run = () => {
    if (!prog) prog = xxAssemble(I.asm);
    const m = xxMachine(prog, prog.labels.start);
    for (let i = 0; i < data.length; i++) m.mem[0x9000 + i] = data.charCodeAt(i);
    let q = 0;
    m.load = a => a === 0xFF00 ? (q < keys.length ? keys.charCodeAt(q++) : 0) : m.mem[a];
    xxRun(m, 5e6);
    return m;
  };
  const draw = () => {
    let m;
    try { m = run(); } catch (e) { say.innerHTML = '<span class="err">' + esc(e.message) + '</span>'; return; }
    const grid = [], mobs = []; let px = -1, py = -1;
    for (let y = 0; y < 10; y++) { let row = ''; for (let x = 0; x < 16; x++) { const c = String.fromCharCode(m.mem[0xF000 + y * 16 + x] || 32);
      if (c === '@') { px = x; py = y; row += '.'; } else if (c === 'o') { mobs.push([x, y]); row += '.'; } else row += c; } grid.push(row); }
    isleDraw(mapBox, grid, {px, py, mobs});
    const out = m.out.split('\n'), msg = out.length > 1 ? out[0] : '', nums = out[out.length - 1].trim().split(/\s+/);
    const over = /win|caught/.test(msg);
    kv(kvb, [['按了几个键', keys.length], ['砍到的木头', nums[1] || '0'], ['小芯执行了', m.steps + ' 条']]);
    say.textContent = /win/.test(msg) ? '赢了！小芯打出：' + msg + '。按“重来”再玩一局。' : /caught/.test(msg) ? '被团团抓住了。小芯打出：' + msg + '。按“撤销”退一步，或者“重来”。' : keys.length ? '每按一个键，小芯从头把这 ' + keys.length + ' 个键重新跑一遍（程序里没有“暂停等键”，读到 0 就结束），所以画面就是按完这些键以后的样子。' : '小芯跑完了开头：画出地图，读键盘读到 0，就停下了。按一个方向键开始。';
    fig._over = over;
  };
  const press = k => { if (fig._over) return; keys += k; draw(); };
  fig.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.k) press(b.dataset.k);
    else if (b.dataset.x === 'undo') { keys = keys.slice(0, -1); fig._over = false; draw(); }
    else if (b.dataset.x === 'reset') { keys = ''; fig._over = false; draw(); } });
  const KEYS = {ArrowUp: 'w', ArrowDown: 's', ArrowLeft: 'a', ArrowRight: 'd', w: 'w', a: 'a', s: 's', d: 'd', W: 'w', A: 'a', S: 's', D: 'd'};
  document.addEventListener('keydown', e => {
    const r = fig.getBoundingClientRect(); if (r.bottom < 0 || r.top > innerHeight) return;
    if (/INPUT|TEXTAREA|SELECT/.test((document.activeElement || {}).tagName || '')) return;
    const k = KEYS[e.key]; if (!k) return; e.preventDefault(); press(k);
  });
  draw();
});
dev('#bookMapFig', fig => {
  const list = $('[data-k="list"]', fig);
  const WHERE = ['所有编译器、解释器', '每个编译器的第一道；代码编辑器的高亮', 'flex、re2c、正则引擎', '语言规范、ANTLR', '手写的 GCC、clang、Go 的分析器', 'yacc、bison、Ruby 的 Prism', 'clang 和 Rust 的报错、代码格式化工具',
    '编辑器里的“跳到定义”', 'Java、TypeScript 的类型检查', 'OCaml、Haskell、Rust 的类型推断', 'yacc 的动作、计算器、配置语言', '早期的 Ruby、脚本语言', 'JavaScript、Python 的函数', 'CPython、JVM、Lua、WebAssembly',
    'LLVM IR、GCC 的 GIMPLE', '所有 if 和 while', 'C 的调用约定、调试器看栈', '每个后端', 'Java、Go、Python 的内存管理', 'LLVM 的 SimplifyCFG、InstCombine', '静态检查工具、优化的前提',
    'GCC 和 LLVM 的 -O2', 'LLVM、GCC、V8、HotSpot 的中间表示', '所有后端', '有序小核、GPU、DSP', 'V8、HotSpot、PyPy、CPython 3.13', 'GCC、Rust、Go 的构建', '把全书串起来'];
  const rows = chapList.map((c, i) => ({c, i}));
  const draw = p => {
    const sel = rows.filter(r => p === 0 ? true : chapPage[r.c.id] === p);
    list.innerHTML = '<table class="t"><tr><th>章</th><th>讲什么</th><th>真实世界里哪儿用</th><th>主线</th></tr>' + sel.map(({c, i}) => '<tr><td><a href="' + href(c.id) + '"><b>' + c.n + '</b> ' + c.t + '</a></td><td style="font-size:13px">' + c.s + '</td><td style="font-size:13px">' + WHERE[i] + '</td><td style="font-size:13px">第 ' + i + ' 步 · ' + MAIN_PART[i] + '</td></tr>').join('') + '</table>';
  };
  btnRow($('[data-k="part"]', fig), ['全部', '读', '懂', '写', '快'], 0, draw);
  draw(0);
});
