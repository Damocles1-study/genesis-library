/* ===================== 终端里的编辑器：nano（Mac 上其实是 pico）和 vim =====================
   命令只负责设 sh._edit = {kind, path, text, title, done(text|null, out)}，
   term() 看到它就在终端上盖一层编辑器，关掉以后再接着显示提示符。 */
function editFile(sh, x, kind, a){
  const t = a.filter(v => !v.startsWith('-') && !v.startsWith('+'))[0];
  if (!t) { if (kind === 'vim') { sh._edit = {kind, path: null, text: '', title: '[No Name]', done: () => {}}; return 0; } sh._edit = {kind, path: null, text: '', title: 'New Buffer', done: () => {}}; return 0; }
  const p = sh.abs(t), n = sh.node(p);
  if (n && n.t === 'd') { x.err(kind === 'vim' ? '"' + t + '" is a directory\n' : t + ' is a directory\n'); return 1; }
  const d = sh.node(P.dir(p)); if (!d) { x.err(kind === 'vim' ? '"' + t + '" E212: Can\'t open file for writing\n' : '[ Directory \'' + P.dir(p) + '\' does not exist ]\n'); return 1; }
  sh._edit = {kind, path: p, text: n ? n.s : '', isNew: !n, title: t, readonly: n && !sh.canWrite(n), done: (text, out) => {
    if (text === null) return;
    const r = sh.writeFile(p, text, false, out); return r;
  }};
  return 0;
}
SH.cmds.nano = SH.cmds.pico = (a, x) => editFile(x.sh, x, 'nano', a);
SH.cmds.vim = SH.cmds.vi = (a, x) => editFile(x.sh, x, 'vim', a);
SH.man.nano = '在 Mac 上 /usr/bin/nano 其实是 pico（UW PICO 5.09）。\n\n  ^O   保存（WriteOut）       ^X   退出（有改动会问要不要存）\n  ^K   剪下这一行             ^U   贴回来\n  ^W   找字                   ^G   帮助\n\n^ 表示按住 control 键。';
SH.man.vim = 'VIM(1)\n\n  i 进入插入模式（左下角出现 -- INSERT --），esc 回到普通模式\n  普通模式下：h j k l 左下上右，x 删一个字，dd 删一行，u 撤销\n  :w 保存   :q 退出   :wq 保存并退出   :q! 不保存硬退\n\n真 vim 能做的事多得多：vimtutor 是自带的半小时教程。';

function openEditor(win, ed, close){
  const ov = document.createElement('div');
  ov.className = 'edov ' + ed.kind;
  win.appendChild(ov);
  // nano 像真的一样，文件末尾的换行后面还有一个空行，光标可以走到那里
  let L = ed.kind === 'nano' ? (ed.text || '').split('\n') : (ed.text || '').replace(/\n$/, '').split('\n'); if (!ed.text) L = [''];
  let r = 0, c = 0, dirty = false, clip = [], msg = '', mode = 'n', cmd = '', undo = [];
  const lines = () => { const t = L.join('\n'); return ed.kind === 'nano' ? (t && !t.endsWith('\n') ? t + '\n' : t) : t + '\n'; };
  const nLines = () => ed.kind === 'nano' && L[L.length - 1] === '' ? L.length - 1 : L.length;
  const nl = ed.text ? L.length : 0;
  if (ed.kind === 'nano') msg = ed.isNew ? '[ New file ]' : ed.path ? '[ Read ' + nLines() + ' line' + (nLines() === 1 ? '' : 's') + ' ]' : '';
  else msg = ed.path ? '"' + ed.title + '"' + (ed.isNew ? ' [New]' : ' ' + L.length + 'L, ' + (ed.text || '').length + 'B') : '';
  const ta = document.createElement('textarea'); ta.className = 'edkey'; ta.setAttribute('autocapitalize', 'off'); ta.setAttribute('autocomplete', 'off'); ta.setAttribute('spellcheck', 'false'); ta.setAttribute('aria-label', '编辑器：在这里按键');
  function draw(){
    const rows = L.map((l, i) => {
      let s = '';
      if (i === r) { const cc = Math.min(c, l.length); s = esc(l.slice(0, cc)) + '<span class="cur">' + (esc(l[cc] || ' ')) + '</span>' + esc(l.slice(cc + 1)); }
      else s = esc(l) || '';
      return '<div>' + (s || '&nbsp;') + '</div>';
    }).join('') + (ed.kind === 'vim' ? '<div class="tl">~</div>'.repeat(Math.max(0, 8 - L.length)) : '');
    if (ed.kind === 'nano') {
      ov.innerHTML = '<div class="edtop"><span>UW PICO 5.09</span><span>' + (ed.path ? 'File: ' + esc(ed.title) : 'New Buffer') + '</span><span>' + (dirty ? 'Modified' : '') + '</span></div><div class="edbody">' + rows + '</div><div class="edmsg">' + esc(msg) + '</div>' +
        (mode === 'ask' ? '<div class="edask">Save modified buffer (ANSWERING "No" will DESTROY CHANGES) ? <button data-k="y">Y Yes</button> <button data-k="n">N No</button> <button data-k="c">^C Cancel</button></div>' :
         mode === 'name' ? '<div class="edask">File Name to write : <b>' + esc(ed.title || '') + '</b> <button data-k="enter">回车 确定</button> <button data-k="c">^C Cancel</button></div>' :
        '<div class="edkeys"><button data-k="^G"><b>^G</b> Get Help</button><button data-k="^O"><b>^O</b> WriteOut</button><button data-k="^R"><b>^R</b> Read File</button><button data-k="^Y"><b>^Y</b> Prev Pg</button><button data-k="^K"><b>^K</b> Cut Text</button><button data-k="^C"><b>^C</b> Cur Pos</button><button data-k="^X"><b>^X</b> Exit</button><button data-k="^J"><b>^J</b> Justify</button><button data-k="^W"><b>^W</b> Where is</button><button data-k="^V"><b>^V</b> Next Pg</button><button data-k="^U"><b>^U</b> UnCut Text</button><button data-k="^T"><b>^T</b> To Spell</button></div>');
    } else {
      const st = mode === 'c' ? ':' + esc(cmd) + '<span class="cur"> </span>' : mode === 'i' ? '<b>-- INSERT --</b>' : esc(msg);
      ov.innerHTML = '<div class="edbody">' + rows + '</div><div class="edst"><span>' + st + '</span><span>' + (r + 1) + ',' + (c + 1) + '</span></div><div class="edkeys vk"><button data-k="Escape">esc</button><button data-k="i">i</button><button data-k=":">:</button><button data-k="h">h</button><button data-k="j">j</button><button data-k="k">k</button><button data-k="l">l</button><button data-k="x">x</button><button data-k="dd">dd</button><button data-k="u">u</button><button data-k="Enter">回车</button></div>';
    }
    ov.appendChild(ta);
    setTimeout(() => ta.focus({preventScroll: true}), 0);
  }
  function finish(text){ ov.remove(); close(text); }
  function snap(){ undo.push([L.slice(), r, c]); if (undo.length > 100) undo.shift(); }
  function ins(s){ const l = L[r]; c = Math.min(c, l.length); L[r] = l.slice(0, c) + s + l.slice(c); c += s.length; dirty = true; }
  function enter(){ const l = L[r]; c = Math.min(c, l.length); L.splice(r + 1, 0, l.slice(c)); L[r] = l.slice(0, c); r++; c = 0; dirty = true; }
  function back(){ if (c > 0) { const l = L[r]; c = Math.min(c, l.length); L[r] = l.slice(0, c - 1) + l.slice(c); c--; } else if (r > 0) { c = L[r - 1].length; L[r - 1] += L[r]; L.splice(r, 1); r--; } dirty = true; }
  function move(k){ if (k === 'ArrowUp' || k === 'k') r = Math.max(0, r - 1); if (k === 'ArrowDown' || k === 'j') r = Math.min(L.length - 1, r + 1); if (k === 'ArrowLeft' || k === 'h') c = Math.max(0, Math.min(c, L[r].length) - 1); if (k === 'ArrowRight' || k === 'l') c = Math.min(L[r].length - (mode === 'n' && ed.kind === 'vim' ? 1 : 0), c + 1); c = Math.max(0, c); }
  function save(){ if (ed.readonly) { msg = ed.kind === 'vim' ? 'E45: \'readonly\' option is set (add ! to override)' : '[ Error writing ' + ed.title + ': Permission denied ]'; return false; } if (!ed.path && ed.kind === 'vim') { msg = 'E32: No file name'; return false; } dirty = false; const s = lines(); ed.saved = s; msg = ed.kind === 'nano' ? '[ Wrote ' + nLines() + ' line' + (nLines() === 1 ? '' : 's') + ' ]' : '"' + ed.title + '" ' + (ed.isNew ? '[New] ' : '') + L.length + 'L, ' + s.length + 'B written'; if (ed.path && ed.kind !== 'commit') { /* 先存下来，退出时一起交给命令 */ } return true; }
  function nanoKey(k){
    msg = '';
    if (mode === 'ask') { if (k === 'y' || k === 'Y') { mode = 'name'; } else if (k === 'n' || k === 'N') return finish(ed.saved !== undefined ? ed.saved : null); else if (k === 'c' || k === '^C') { mode = 'e'; msg = '[ Cancelled ]'; } return draw(); }
    if (mode === 'name') { if (k === 'enter' || k === 'Enter') { save(); if (ed.afterName === 'stay') { ed.afterName = null; mode = 'e'; return draw(); } return finish(ed.saved); } if (k === 'c' || k === '^C') { mode = 'e'; msg = '[ Cancelled ]'; } return draw(); }
    if (k === '^X') { ed.closedBy = dirty ? 'ask' : 'x'; if (dirty) { mode = 'ask'; return draw(); } return finish(ed.saved !== undefined ? ed.saved : null); }
    if (k === '^O') { mode = 'name'; ed.afterName = 'stay'; return draw(); }
    if (k === '^K') { snap(); clip = [L[r]]; if (L.length > 1) L.splice(r, 1); else L[0] = ''; r = Math.min(r, L.length - 1); c = 0; dirty = true; }
    else if (k === '^U') { if (clip.length) { L.splice(r, 0, ...clip); r += clip.length; c = 0; dirty = true; } }
    else if (k === '^G') msg = '帮助：^ 表示按住 control。^O 保存，^X 退出，^K 剪一行，^U 贴回，^W 找字。';
    else if (k === '^C') msg = '[ line ' + (r + 1) + '/' + L.length + ', col ' + (c + 1) + ' ]';
    else if (/^\^/.test(k)) msg = '[ 模拟器没做 ' + k + '：书里只用 ^O 和 ^X ]';
    else if (k === 'Enter') enter(); else if (k === 'Backspace') back(); else if (/^Arrow/.test(k)) move(k);
    else if (k.length === 1) ins(k);
    draw();
  }
  function vimKey(k){
    if (mode === 'i') { if (k === 'Escape') { mode = 'n'; c = Math.max(0, c - 1); msg = ''; } else if (k === 'Enter') enter(); else if (k === 'Backspace') back(); else if (/^Arrow/.test(k)) move(k); else if (k.length === 1) ins(k); return draw(); }
    if (mode === 'c') {
      if (k === 'Escape') { mode = 'n'; cmd = ''; return draw(); }
      if (k === 'Backspace') { if (!cmd) mode = 'n'; cmd = cmd.slice(0, -1); return draw(); }
      if (k === 'Enter') {
        const q = cmd.trim(); mode = 'n'; cmd = ''; ed.closedBy = q;
        if (q === 'w') save();
        else if (q === 'q') { if (dirty) { msg = 'E37: No write since last change (add ! to override)'; ed.e37 = true; } else return finish(ed.saved !== undefined ? ed.saved : null); }
        else if (q === 'q!') return finish(ed.saved !== undefined ? ed.saved : null);
        else if (q === 'wq' || q === 'x' || q === 'wq!') { if (save()) return finish(ed.saved); }
        else if (/^\d+$/.test(q)) { r = Math.min(L.length - 1, Math.max(0, +q - 1)); c = 0; }
        else if (q === 'help') msg = '模拟器：i 写字、esc 停、:wq 存了走、:q! 不存走';
        else msg = 'E492: Not an editor command: ' + q;
        return draw();
      }
      if (k.length === 1) cmd += k; return draw();
    }
    msg = msg && /^E|written|"/.test(msg) && k !== 'Escape' ? msg : '';
    if (k === 'i') { snap(); mode = 'i'; } else if (k === 'a') { snap(); mode = 'i'; c = Math.min(L[r].length, c + 1); } else if (k === 'A') { snap(); mode = 'i'; c = L[r].length; }
    else if (k === 'o') { snap(); L.splice(r + 1, 0, ''); r++; c = 0; mode = 'i'; dirty = true; } else if (k === 'O') { snap(); L.splice(r, 0, ''); c = 0; mode = 'i'; dirty = true; }
    else if (k === ':') { mode = 'c'; cmd = ''; }
    else if (k === 'x') { snap(); const l = L[r]; if (l) { L[r] = l.slice(0, c) + l.slice(c + 1); c = Math.min(c, Math.max(0, L[r].length - 1)); dirty = true; } }
    else if (k === 'dd' || (k === 'd' && ov._d)) { snap(); clip = [L[r]]; if (L.length > 1) L.splice(r, 1); else L[0] = ''; r = Math.min(r, L.length - 1); c = 0; dirty = true; ov._d = false; }
    else if (k === 'd') { ov._d = true; return; }
    else if (k === 'p') { if (clip.length) { snap(); L.splice(r + 1, 0, ...clip); r++; c = 0; dirty = true; } }
    else if (k === 'u') { const u = undo.pop(); if (u) { [L, r, c] = [u[0], u[1], u[2]]; msg = '1 change; before #' + (undo.length + 1); } else msg = 'Already at oldest change'; }
    else if (k === 'G') { r = L.length - 1; c = 0; } else if (k === '0') c = 0; else if (k === '$') c = Math.max(0, L[r].length - 1);
    else if ('hjkl'.includes(k) || /^Arrow/.test(k)) move(k);
    else if (k === 'Escape') { ov._d = false; }
    else if (k.length === 1 && k !== ' ') { /* 普通模式下乱按：和真 vim 一样，多数键都“有意思”，这里只是不理 */ msg = '（普通模式下 ' + k + ' 不是写字。要写字先按 i）'; }
    if (k !== 'd') ov._d = false;
    draw();
  }
  const key = k => (ed.kind === 'nano' ? nanoKey : vimKey)(k);
  ta.addEventListener('keydown', e => {
    let k = e.key;
    if (e.ctrlKey && /^[a-z]$/i.test(k)) k = '^' + k.toUpperCase();
    else if (e.metaKey) return;
    else if (k === 'Tab') k = '    ';
    else if (!(k.length === 1 || /^(Enter|Backspace|Escape|Arrow\w+)$/.test(k))) return;
    if (e.isComposing) return;
    e.preventDefault(); key(k);
  });
  // 中文输入法：组字结束后把字整段塞进去
  ta.addEventListener('compositionend', e => { if (e.data) { if (ed.kind === 'nano' || mode === 'i') { ins(e.data); draw(); } } ta.value = ''; });
  ta.addEventListener('input', e => { if (!e.isComposing && ta.value) { const v = ta.value; ta.value = ''; if (ed.kind === 'nano' || mode === 'i') { ins(v); draw(); } } });
  ov.addEventListener('click', e => { const b = e.target.closest('button[data-k]'); if (b) { const k = b.dataset.k; if (k === 'dd') vimKey('dd'); else key(k); return; } ta.focus({preventScroll: true}); });
  draw();
  return {key, get text(){ return lines(); }, get mode(){ return mode; }, get msg(){ return msg; }, el: ov};
}
