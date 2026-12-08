/* ---------- 序章 ---------- */
/* 拆一条命令：用 shell 自己的词法，把一行字分成命令名、选项、参数、连接符 */
function splitCmd(line){
  const sh = new Shell(makeWorld());
  let toks; try { toks = sh.lex(line); } catch (e) { return null; }
  const out = []; let first = true;
  toks.forEach(t => {
    if (t.op) { out.push({k: 'op', w: t.op}); if (/^(\||;|&&|\|\||&)$/.test(t.op)) first = true; return; }
    if (first) { out.push({k: 'cmd', w: t.w}); first = false; }
    else if (/^--?[A-Za-z]/.test(t.w) && !t.q) out.push({k: 'opt', w: t.w});
    else out.push({k: 'arg', w: t.w, q: t.q});
  });
  return out;
}
const SPLIT_LAB = {cmd: ['命令名', 'var(--amber)'], opt: ['选项', 'var(--main)'], arg: ['参数', 'var(--blue)'], op: ['连接符', 'var(--ter)']};
const SPLIT_OP = {'|': '管道：把左边的输出交给右边（第四章）', '>': '重定向：把输出写进文件（第四章）', '>>': '追加到文件末尾（第四章）', '&&': '左边成功了才做右边', ';': '不管成败，接着做右边', '||': '左边失败了才做右边', '&': '放到后台去跑（第七章）', '2>': '把报错写进文件', '<': '从文件读进来'};
dev('#partsFig', fig => {
  const inp = $('.cmdin', fig), box = $('.split', fig);
  const EX = ['whoami', 'ls -la ~/Downloads', 'echo "你好 终端"', 'say -v Tingting 你好', 'grep -n ERROR server.log | wc -l', 'mkdir pdf && mv *.pdf pdf/'];
  $('.ex', fig).innerHTML = EX.map(e => '<button class="btn">' + esc(e) + '</button>').join('');
  $('.ex', fig).addEventListener('click', e => { const b = e.target.closest('button'); if (b) { inp.value = b.textContent; draw(); } });
  function draw(){
    const r = splitCmd(inp.value);
    if (!r) { box.innerHTML = '<p class="dim">引号没有配对：每个 " 或 \' 都要有另一半。</p>'; return; }
    if (!r.length) { box.innerHTML = ''; return; }
    box.innerHTML = '<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:flex-end">' + r.map(t => '<div style="text-align:center"><div style="font-family:var(--f-mono);font-size:16px;padding:3px 9px;border:2px solid ' + SPLIT_LAB[t.k][1] + ';border-radius:6px;background:var(--paper)">' + esc(t.w) + '</div><div style="font-size:12px;color:' + SPLIT_LAB[t.k][1] + '">' + SPLIT_LAB[t.k][0] + (t.q ? '（引号里算一个）' : '') + '</div></div>').join('') + '</div>' +
      (r.some(t => t.k === 'op') ? '<ul class="plain" style="font-size:14px;margin-top:10px">' + r.filter(t => t.k === 'op').map(t => '<li><code>' + esc(t.w) + '</code> ' + (SPLIT_OP[t.w] || '') + '</li>').join('') + '</ul>' : '') +
      (r.some(t => t.q) ? '<p class="note">引号的作用：把中间带空格的一串字当成<b>一个</b>参数。没有引号，<code>"你好 终端"</code> 会被拆成两个参数。</p>' : '');
  }
  inp.addEventListener('input', draw); draw();
});
dev('#t0Fig .tbox', el => term(el, {
  welcome: 'Last login: Mon Dec  8 10:31:07 on ttys000\n（这是网页里的模拟终端：点一下黑框就能打字）',
  ex: [['whoami', 'whoami'], ['date', 'date'], ['echo', 'echo 你好，终端'], ['say', 'say 你好'], ['打错一个', 'WhoAmI'], ['clear', 'clear'], ['help', 'help']],
  tasks: [
    {t: '输入 <code>whoami</code>，看看你是谁', ok: (s, l) => /^\s*whoami\s*$/.test(l)},
    {t: '用 <code>echo</code> 让它说一句话', ok: (s, l) => /^\s*echo\s+\S/.test(l)},
    {t: '故意打错一个命令（比如 <code>WhoAmI</code>），读一读报错', ok: (s, l, o) => /command not found/.test(o)},
    {t: '按 <kbd>↑</kbd> 把上一条命令翻出来，再回车执行一次', ok: (s) => s.hist.length >= 2 && s.hist[s.hist.length - 1] === s.hist[s.hist.length - 2]},
    {t: '用 <code>clear</code> 或 <kbd>control</kbd><kbd>L</kbd> 清屏', ok: (s, l) => /^\s*clear\s*$/.test(l)}
  ]
}));
