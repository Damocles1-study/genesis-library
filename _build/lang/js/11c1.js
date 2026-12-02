/* ---------- 第一章：切记号；一个字一个字往前看 ---------- */
const tokChips = toks => toks.map(t => '<span data-k="' + t.k + '">' + esc(t.t) + '<small>' + TOKNAME[t.k] + '</small></span>').join('');
const DAO_SAMPLE = '// 岛语的第一个程序：数一数斐波那契数\nfn fib(n: int) -> int {\n    if n < 2 { return n; }\n    return fib(n - 1) + fib(n - 2);\n}\n\nfn main() {\n    var i = 0;\n    while i < 10 {\n        print(fib(i));\n        i = i + 1;\n    }\n    puts("done");\n}';
dev('#lexFig', fig => {
  const ta = $('textarea', fig), box = $('[data-k="toks"]', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const EX0 = ta.value;
  const draw = () => {
    const r = daoLex(ta.value);
    box.innerHTML = tokChips(r.toks);
    const c = {}; r.toks.forEach(t => c[TOKNAME[t.k]] = (c[TOKNAME[t.k]] || 0) + 1);
    kv(kvb, [['记号', r.toks.length]].concat(Object.entries(c)));
    say.innerHTML = r.err ? '<span class="err">' + esc(r.err) + '</span>（前面切好的记号还在上面）' : '切完了，没有错误。空白和注释都扔掉了。';
  };
  ta.addEventListener('input', draw);
  fig.addEventListener('click', e => { const b = e.target.closest('[data-ex]'); if (!b) return; ta.value = b.dataset.ex === '0' ? EX0 : DAO_SAMPLE; draw(); });
  draw();
});
dev('#scanFig', fig => {
  const sel = $('select', fig), srcB = $('[data-k="src"]', fig), box = $('[data-k="toks"]', fig), say = $('.say', fig);
  let line, toks, p;
  const reset = () => { line = sel.value; toks = daoLex(line, true).toks; p = 0; draw(); };
  const draw = () => {
    const cur = toks.find(t => t.i < p && p <= t.j && t.k !== 'ws');
    let h = '';
    toks.forEach(t => { const done = t.j <= p && !(cur === t);
      for (let q = t.i; q < t.j; q++) {
        const ch = esc(line[q]); let cls = '';
        if (t.k !== 'ws' && (done || q < p)) cls = t.k;
        if (cur === t && q < p) cls += ' err';
        if (q === p) cls += ' cur';
        h += cls ? '<span class="' + cls.trim() + '">' + ch + '</span>' : ch; } });
    if (p >= line.length) h += '<span class="cur"> </span>';
    srcB.innerHTML = h;
    const got = toks.filter(t => t.k !== 'ws' && t.j <= p);
    box.innerHTML = tokChips(got);
    if (p === 0) { say.textContent = '手指放在第一个字上。点“看下一个字”。'; return; }
    const prev = toks.find(t => t.i < p && p <= t.j);
    const nextCh = p < line.length ? '“' + line[p] + '”' : '行尾';
    if (prev.k === 'ws') say.textContent = '空格只是分隔，扔掉。';
    else if (prev.j === p) say.textContent = '已经读了“' + prev.t + '”。下一个字是' + nextCh + '，接不上了，切下一个记号：' + prev.t + '（' + TOKNAME[prev.k] + (prev.k === 'name' && /^while|^if|^var/.test(prev.t) ? '，不在关键字名单上' : '') + '）。';
    else say.textContent = '正在读“' + line.slice(prev.i, p) + '”，下一个字' + nextCh + '还能接上，继续吃。';
  };
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; if (b.dataset.x === 'step') { if (p < line.length) p++; else p = 0; } else p = line.length; draw(); });
  sel.addEventListener('change', reset);
  reset();
});
