/* ---------- 第三部封面：从岛语到小芯（数据来自 03data.js：主线第 17 步的真实输出） ---------- */
const asmHtml = (text, hi) => esc(text).split('\n').map((l, i) => '<div' + (hi && hi(i, l) ? ' class="hi"' : '') + '>' + l.replace(/(;.*)$/, '<span class="c">$1</span>').replace(/^([\w.$]+:)/, '<span class="lb">$1</span>') + '</div>').join('');
const tacHtml = lines => lines.map(l => /:$/.test(l) ? '<div class="lb">' + esc(l) + '</div>' : '<div>    ' + esc(l) + '</div>').join('');
dev('#coverFig3', fig => {
  const sel = $('select', fig), st = $('.stages', fig), view = $('[data-k="view"]', fig), say = $('.say', fig);
  const STG = [['源程序', '岛语'], ['三地址码', '第十四、十五章'], ['小芯汇编', '第十七章'], ['在小芯上跑', '机器码']];
  let stage = 0;
  st.innerHTML = STG.map((s, i) => '<button data-i="' + i + '"' + (i ? '' : ' class="on"') + '>' + s[0] + '<small>' + s[1] + '</small></button>').join('');
  st.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; stage = +b.dataset.i; $$('button', st).forEach(x => x.classList.toggle('on', x === b)); draw(); });
  const draw = () => {
    const P = LANG3.progs[sel.value];
    if (stage === 0) { view.innerHTML = '<div class="src">' + daoHighlight(P.src) + '</div>'; say.textContent = '源程序 ' + P.src.split('\n').length + ' 行。'; }
    if (stage === 1) { const fs = Object.keys(P.tac).filter(f => f !== '__init' || P.tac[f].length > 1); view.innerHTML = fs.map(f => '<div class="asm"><div class="lb">fn ' + esc(f) + '</div>' + tacHtml(P.tac[f]) + '</div>').join('');
      say.textContent = '三地址码一共 ' + fs.reduce((s, f) => s + P.tac[f].filter(l => !/:$/.test(l)).length, 0) + ' 条。每条最多一个运算；if 和 while 变成了标号和跳转。'; }
    if (stage === 2) { const n = P.asm.split('\n').filter(l => l.split(';')[0].trim() && !/^\s*$/.test(l)).length; view.innerHTML = '<div class="asm" style="max-height:28em;overflow:auto">' + asmHtml(P.asm) + '</div>';
      say.textContent = '汇编一共约 ' + n + ' 行（不算注释），装进小芯是 ' + P.size + ' 个字。灰色的注释是它对应的那一条三地址码。'; }
    if (stage === 3) { let m; try { const pr = xxAssemble(P.asm); m = xxRun(xxMachine(pr, pr.labels.start), 2e6); } catch (e) { view.innerHTML = '<p class="err">' + esc(e.message) + '</p>'; return; }
      view.innerHTML = '<pre class="out">' + esc(m.out) + '</pre><div class="regs"><span>小芯执行了 <b>' + m.steps + '</b> 条指令</span><span>机器码 ' + P.size + ' 个字</span><span>' + (m.halted ? '已经停机' : '还没停') + '</span></div>';
      say.textContent = '这是网页里的小芯跑出来的。主线的 Python 小芯跑的是 ' + P.steps + ' 条，' + (P.steps === m.steps ? '一模一样。' : '不一样？那就是哪里写错了。') + '第四部的优化会让这个数小很多。'; }
  };
  sel.addEventListener('change', draw);
  draw();
});
