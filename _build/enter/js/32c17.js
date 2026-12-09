/* ---------- 第十七章：tmux ---------- */
dev('#tmuxKeyFig', fig => {
  // 状态：会话里有若干窗口；每个窗口是一棵窗格树 {dir:'h'|'v', kids:[...]} 或叶子 {id, text}
  let S, pre = false, detached = false, nid = 1;
  const leaf = t => ({id: nid++, text: t || '$ '});
  const reset = () => { nid = 1; const l = leaf('$ top\n  PID USER  %CPU COMMAND\n 1532 you    0.3 python3\n  901 root   0.1 sshd'); S = {wins: [{name: 'top', root: l, cur: l.id}], w: 0}; pre = false; detached = false; };
  reset();
  const win = () => S.wins[S.w];
  const leaves = n => n.kids ? n.kids.flatMap(leaves) : [n];
  const findParent = (n, id, p) => { if (!n.kids) return n.id === id ? p : null; for (const k of n.kids) { const r = findParent(k, id, n); if (r !== null && r !== undefined) return r; } return null; };
  const split = dir => {
    const W = win(), id = W.cur, nl = leaf();
    const rep = n => { if (!n.kids) return n.id === id ? {dir, kids: [n, nl]} : n; n.kids = n.kids.map(rep); return n; };
    W.root = rep(W.root); W.cur = nl.id;
  };
  const move = d => { const L = leaves(win().root), i = L.findIndex(l => l.id === win().cur); const j = d > 0 ? Math.min(L.length - 1, i + 1) : Math.max(0, i - 1); win().cur = L[j].id; };
  const render = n => n.kids ? '<div class="pn ' + (n.dir === 'v' ? 'v' : '') + '">' + n.kids.map(render).join('') + '</div>' : '<div class="leaf' + (n.id === win().cur ? ' on' : '') + '">' + esc(n.text) + (n.id === win().cur ? '<span class="pp">▌</span>' : '') + '</div>';
  const box = $('.tmx', fig), keys = $('.keyrow', fig), say = $('.ksay2', fig);
  const draw = msg => {
    if (detached) box.innerHTML = '<div class="det"><div>[detached (from session web)]</div><div>you@lab:~$ ▌</div><div style="font-size:12px">会话 web 还在服务器上跑着，里面的 top 也是</div></div>';
    else box.innerHTML = '<div class="scr">' + render(win().root) + '</div><div class="st"><span>[web]</span>' + S.wins.map((x, i) => '<span class="' + (i === S.w ? 'cur' : '') + '">' + i + ':' + x.name + (i === S.w ? '*' : '') + '</span>').join('') + (pre ? '<span style="margin-left:auto">（等第二个键）</span>' : '') + '</div>';
    const K = detached ? [['att', 'tmux attach -t web']] : pre ? [['d', 'd'], ['c', 'c'], ['n', 'n'], ['p', 'p'], ['pct', '%'], ['q', '"'], ['l', '←'], ['r', '→'], ['x', 'x']] : [['pre', 'Ctrl-b'], ['exit', 'exit'], ['type', '敲 echo hi'], ['rs', '重来']];
    keys.innerHTML = K.map(k => '<button class="btn" data-k="' + k[0] + '">' + esc(k[1]) + '</button>').join('');
    say.innerHTML = msg || (pre ? '前缀已按下，现在按一个键。' : detached ? '' : '先按前缀键 Ctrl-b。');
  };
  keys.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return; const k = b.dataset.k;
    let msg = '';
    if (k === 'rs') { reset(); return draw('重新开始。'); }
    if (k === 'att') { detached = false; return draw('接回来了：屏幕和你离开时一模一样。'); }
    if (k === 'pre') { pre = true; return draw(); }
    if (k === 'type') { const L = leaves(win().root).find(l => l.id === win().cur); L.text += 'echo hi\nhi\n$ '; return draw('字只会打进绿框那个窗格。'); }
    if (k === 'exit') {
      const W = win(), id = W.cur, L = leaves(W.root);
      if (L.length > 1) { const p = findParent(W.root, id); p.kids = p.kids.filter(c => c.id !== id); const fix = n => { if (n.kids) { n.kids = n.kids.map(fix); if (n.kids.length === 1) return n.kids[0]; } return n; }; W.root = fix(W.root); W.cur = leaves(W.root)[0].id; msg = '关掉了这个窗格。'; }
      else if (S.wins.length > 1) { S.wins.splice(S.w, 1); S.w = Math.max(0, S.w - 1); msg = '这个窗口的最后一个窗格关了，窗口也没了。'; }
      else { reset(); detached = true; return draw('最后一个窗格关了，会话也结束了（真 tmux 会印 [exited]）。这里为了接着玩，放回了一个新的会话，点 attach 回去。'); }
      return draw(msg);
    }
    pre = false;
    if (k === 'd') { detached = true; msg = '分离了：你回到了普通的 shell，可以 exit 退出 ssh，会话照常跑。'; }
    else if (k === 'c') { const l = leaf(); S.wins.push({name: 'bash', root: l, cur: l.id}); S.w = S.wins.length - 1; msg = '新开了一个窗口，看底部状态栏：多了一个编号。'; }
    else if (k === 'n') { S.w = (S.w + 1) % S.wins.length; msg = S.wins.length > 1 ? '下一个窗口。' : '只有一个窗口，没处可去。'; }
    else if (k === 'p') { S.w = (S.w - 1 + S.wins.length) % S.wins.length; msg = S.wins.length > 1 ? '上一个窗口。' : '只有一个窗口。'; }
    else if (k === 'pct') { split('h'); msg = '<code>%</code>：左右分屏。'; }
    else if (k === 'q') { split('v'); msg = '<code>"</code>：上下分屏。'; }
    else if (k === 'l') { move(-1); msg = '换到前一个窗格。'; }
    else if (k === 'r') { move(1); msg = '换到后一个窗格。'; }
    else if (k === 'x') { msg = 'Ctrl-b x 会先问 kill-pane? (y/n)，回答 y 关掉当前窗格。这里用 exit 按钮代替。'; }
    draw(msg);
  });
  draw();
});

dev('#tmuxFig', fig => {
  const {w, mac} = p3World({key: true, labProj: true});
  const T = term($('.tbox', fig), {world: w, shell: mac,
    ex: [['ssh lab', 'ssh lab'], ['tmux new -s web', 'tmux new -s web'], ['cd carpath', 'cd carpath'], ['python3 -m carpath serve grid.txt --host 0.0.0.0', 'python3 -m carpath serve grid.txt --host 0.0.0.0'], ['Ctrl-b d', '^Bd'], ['tmux ls', 'tmux ls'], ['exit', 'exit'], ['curl http://192.168.64.5:8000/health', 'curl http://192.168.64.5:8000/health'], ['tmux attach -t web', 'tmux attach -t web'], ['Ctrl-C', '^C'], ['ss -tlnp', 'ss -tlnp']],
    tasks: [
      {t: '<code>ssh lab</code>，<code>tmux new -s web</code>', ok: s => s.h.key === 'lab' && !!s.tmuxIn},
      {t: '在 tmux 里 <code>cd carpath</code>，用 <code>--host 0.0.0.0</code> 开网页', ok: s => (w.hosts.lab.tmux.web || {procs: []}).procs.some(p => p.alive)},
      {t: '按 <code>Ctrl-b d</code> 分离，<code>exit</code> 回到 Mac', ok: s => s.h.style === 'mac' && !!w.hosts.lab.tmux.web},
      {t: '在 Mac 上 <code>curl http://192.168.64.5:8000/health</code>，得到 <code>ok</code>', ok: (s, l, o) => s.h.style === 'mac' && /curl/.test(l) && /^ok/m.test(o)},
      {t: '再 <code>ssh lab</code>，<code>tmux attach -t web</code>：看到刚才那条访问日志', ok: (s, l) => s.h.key === 'lab' && /attach/.test(l)},
      {t: '点“断网”，再连上去 <code>tmux attach</code>：程序还在', ok: () => T && T._dropped && Object.values(w.hosts.lab.tmux).some(x => x.attached && x.procs.some(p => p.alive))}
    ]});
  const B = miniBrowser($('.tmbr', fig), () => mac, 'http://192.168.64.5:8000/');
  $('.netbtns', fig).addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.x === 'drop') { if (T.drop()) T._dropped = true; }
    else B.go();
  });
});
