/* ---------- 第四章 管 ---------- */
/* 把一行按顶层的 | 切开（引号里的 | 不算） */
function splitPipe(line){
  const segs = []; let cur = '', q = null;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (q) { cur += ch; if (ch === q) q = null; continue; }
    if (ch === '"' || ch === "'") { q = ch; cur += ch; continue; }
    if (ch === '\\') { cur += ch + (line[i + 1] || ''); i++; continue; }
    if (ch === '|' && line[i + 1] !== '|' && line[i - 1] !== '|') { segs.push(cur.trim()); cur = ''; continue; }
    cur += ch;
  }
  segs.push(cur.trim());
  return segs.filter(s => s);
}
dev('#pipeFig', fig => {
  const EX = [
    'tail -n +2 sales.csv | cut -d, -f2 | sort | uniq -c | sort -nr',
    'grep ERROR server.log | wc -l',
    'grep -v INFO server.log | cut -c 10- | sort',
    'cat sales.csv | cut -d, -f3 | tail -n +2 | sort -n | tail -n 1',
    'ls ~/Pictures/trip | head -n 3',
    'echo "b a c a b a" | tr " " "\\n" | sort | uniq -c',
    'grep apple sales.csv | tee apples.csv | wc -l'
  ];
  const inp = $('.pin', fig), flow = $('.pflow', fig);
  $('.pex', fig).innerHTML = EX.map(e => '<button class="btn" style="font-family:var(--f-mono);font-size:12px">' + esc(e) + '</button>').join('');
  $('.pex', fig).addEventListener('click', e => { const b = e.target.closest('button'); if (b) { inp.value = b.textContent; draw(); } });
  const runPrefix = segs => {
    const sh = new Shell(makeWorld()); sh.cwd = sh.home + '/Downloads';
    let o = '', er = '';
    sh.run(segs.join(' | '), (s, c) => { if (c === 'er') er += s; else if (c !== 'dm') o += s; });
    return {o, er, code: sh.status};
  };
  const show = s => { const L = s.split('\n'); if (L[L.length - 1] === '') L.pop(); return L.length > 14 ? esc(L.slice(0, 12).join('\n')) + '\n<span style="opacity:.6">……还有 ' + (L.length - 12) + ' 行</span>' : esc(L.join('\n')); };
  function draw(){
    const segs = splitPipe(inp.value);
    if (!segs.length) { flow.innerHTML = ''; return; }
    let html = '';
    for (let k = 0; k < segs.length; k++) {
      const r = runPrefix(segs.slice(0, k + 1));
      const n = (r.o.match(/\n/g) || []).length;
      html += '<div class="st on" style="display:inline-block;text-align:left;min-width:0">' + (k ? '<span style="color:var(--ter)">| </span>' : '') + esc(segs[k]) + '</div>';
      html += '<div style="display:flex;gap:8px;align-items:stretch;margin:4px 0 10px 14px"><div style="width:6px;border-radius:3px;background:linear-gradient(var(--ter),var(--rule));flex:none"></div><div style="flex:1;min-width:0"><div class="dim" style="font-size:12px;margin-bottom:2px">' + (k === segs.length - 1 ? '最后印到屏幕上的' : '流进下一段的') + '：' + n + ' 行' + (r.er ? '　<span style="color:var(--main)">（还有报错，走 2 号管子，不流进下一段）</span>' : '') + '</div><div class="stream">' + (show(r.o) || '<span style="opacity:.6">（空）</span>') + (r.er ? '\n<span style="color:#ff8a8a">' + esc(r.er.trim()) + '</span>' : '') + '</div></div></div>';
    }
    flow.innerHTML = html;
  }
  inp.addEventListener('input', draw); draw();
});

dev('#t4Fig .tbox', el => {
  const world = makeWorld(), sh = new Shell(world);
  sh.cwd = sh.home + '/Downloads';
  term(el, {world, shell: sh,
    ex: [['cat sales.csv', 'cat sales.csv'], ['日志里几行 ERROR', 'grep ERROR server.log | wc -l'], ['卖得最多的一笔', 'tail -n +2 sales.csv | sort -t, -k3 -n | tail -n 1'], ['存一份 ERROR', 'grep ERROR server.log > errors.txt'], ['追加 WARN', 'grep WARN server.log >> errors.txt'], ['cat errors.txt', 'cat errors.txt'], ['ls nope 2> /dev/null', 'ls nope 2> /dev/null; echo $?']],
    tasks: [
      {t: '日志 <code>server.log</code> 里有几行 ERROR？（用 <code>|</code> 接 <code>wc -l</code>）', ok: (s, l, o) => /\|/.test(l) && /wc/.test(l) && o.trim() === '3'},
      {t: '把所有 ERROR 行存进 <code>errors.txt</code>', ok: s => { const n = s.node(s.home + '/Downloads/errors.txt'); return n && /ERROR/.test(n.s); }},
      {t: '用 <code>&gt;&gt;</code> 把 WARN 行追加进同一个文件（ERROR 还要在）', ok: s => { const n = s.node(s.home + '/Downloads/errors.txt'); return n && /ERROR/.test(n.s) && /WARN/.test(n.s); }},
      {t: '数一数 <code>sales.csv</code> 里每种水果出现几次', ok: (s, l, o) => /uniq\s+-c/.test(l) && /apple/.test(o)},
      {t: '<code>ls</code> 一个不存在的文件，用 <code>2&gt; /dev/null</code> 让报错消失', ok: (s, l, o) => /2>\s*\/dev\/null/.test(l) && !/No such/.test(o)}
    ]});
});
