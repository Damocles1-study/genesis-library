/* ---------- 第八章：nano 和 vim ---------- */
dev('#nanoFig .tbox', el => {
  const {w, sh} = cpWorld();
  let before = null, cutOk = false;
  const todo = s => (s.node(s.cwd + '/TODO.md') || {}).s;
  w.on((k, d) => {
    if (k === 'ran' && /^\s*(nano|pico)\s+TODO\.md/.test(d.line)) before = (todo(d.sh) || '').trim().split('\n');
    if (k === 'edited' && before && before.length >= 3 && d.text) { const l = d.text.trim().split('\n'); if (l.length === before.length && l[l.length - 1] === before[0] && l[0] === before[1]) cutOk = true; }
  });
  term(el, {world: w, shell: sh, ex: [['nano TODO.md', 'nano TODO.md'], ['cat TODO.md', 'cat TODO.md'], ['ls', 'ls']], tasks: [
    {t: '用 <code>nano TODO.md</code> 打开（新文件也可以）', ok: (s, line) => /^\s*(nano|pico)\s+TODO\.md/.test(line)},
    {t: '写至少三行，<kbd>⌃X</kbd> → <kbd>Y</kbd> → 回车，把它存下来', ok: s => (todo(s) || '').trim().split('\n').length >= 3},
    {t: '<code>cat TODO.md</code> 确认真的存上了', ok: (s, line, o) => /^\s*cat\s+TODO\.md/.test(line) && o.trim().split('\n').length >= 3},
    {t: '再 <code>nano TODO.md</code>，用 <kbd>⌃K</kbd> 剪掉第一行，移到最后一行下面 <kbd>⌃U</kbd> 贴回来，存好', ok: () => cutOk}
  ]});
});
dev('#vimFig .tbox', el => {
  const {w, sh} = cpWorld({todo: true});
  let q0 = false, e37 = false, bang = false;
  w.on((k, d) => { if (k !== 'edited' || !d.ed || d.ed.kind !== 'vim') return; const e = d.ed; if (e.closedBy === 'q' && !e.e37) q0 = true; if (e.e37) e37 = true; if (e.e37 && e.closedBy === 'q!') bang = true; });
  term(el, {world: w, shell: sh, ex: [['vim TODO.md', 'vim TODO.md'], ['cat TODO.md', 'cat TODO.md']], tasks: [
    {t: '<code>vim TODO.md</code> 打开，什么都不改，<code>:q</code> 回车出来', ok: () => q0},
    {t: '再打开，按 <kbd>i</kbd> 随便加几个字，<kbd>esc</kbd>，试 <code>:q</code>：看它怎样拒绝你（E37）', ok: () => e37},
    {t: '接着用 <code>:q!</code> 不保存硬退出', ok: () => bang},
    {t: '<code>cat TODO.md</code> 看看：文件没变', ok: (s, line, o) => bang && /^\s*cat\s+TODO\.md/.test(line) && o === CP_TODO},
    {t: '最后一次：在文件末尾加一行 <code>- [ ] 学会 vim</code>（<kbd>G</kbd> 跳到最后一行，<kbd>o</kbd> 开新行），<code>:wq</code> 存好', ok: s => /学会 vim/.test((s.node(s.cwd + '/TODO.md') || {}).s || '')}
  ]});
});
