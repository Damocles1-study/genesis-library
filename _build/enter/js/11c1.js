/* ---------- 第一章 路 ---------- */
dev('#t1Fig', fig => {
  const world = makeWorld();
  const t = term($('.tbox', fig), {world, cls: 'short',
    ex: [['pwd', 'pwd'], ['ls', 'ls'], ['cd Downloads', 'cd Downloads'], ['cd ..', 'cd ..'], ['cd ~/Pictures/trip', 'cd ~/Pictures/trip'], ['cd -', 'cd -'], ['ls -la', 'ls -la'], ['cd /', 'cd /']],
    tasks: [
      {t: '用 <code>cd</code> 走进“下载”（Downloads）', ok: s => /\/Downloads$/.test(s.cwd)},
      {t: '用 <code>cd ..</code> 退回上一层', ok: (s, l) => /^\s*cd\s+\.\.\s*$/.test(l)},
      {t: '用一条命令直接走到 <code>~/Pictures/trip</code>', ok: s => /\/Pictures\/trip$/.test(s.cwd)},
      {t: '用 <code>ls -la</code> 找出家目录里的隐藏文件', ok: (s, l, o) => /^\s*ls\s+-\w*a/.test(l) && /\.zshrc/.test(o)},
      {t: '在访达左栏点“文稿”，再在终端里用 <code>cd</code> 走到同一个地方', ok: s => /\/Documents$/.test(s.cwd) && fv && /\/Documents$/.test(fv.cur)},
      {t: '<code>cd</code> 不带参数，回家', ok: (s, l) => /^\s*cd\s*$/.test(l) || /^\s*cd\s+~\s*$/.test(l)}
    ]});
  const fv = finderView($('.fbox', fig), world, {shell: t.sh, follow: true});
});

dev('#pathFig', fig => {
  const sh = new Shell(makeWorld());
  const home = sh.home;
  const STARTS = [['~', home], ['~/Documents', home + '/Documents'], ['~/Downloads', home + '/Downloads'], ['~/Pictures/trip', home + '/Pictures/trip'], ['/', '/']];
  let start = home + '/Documents';
  const inp = $('.pin', fig), res = $('.pres', fig), tree = $('.ptree', fig), sb = $('.starts', fig);
  const EX = ['Downloads', '../Downloads', '~/Downloads', '/Users/you/Downloads', '../..', '..', '.', './notes.txt', '../Pictures/trip/IMG_0003.jpg', '/etc/hosts', 'Pictures'];
  function drawStarts(){ sb.innerHTML = '<span class="dim" style="font-size:13px">我站在：</span>' + STARTS.map(s => '<button class="btn' + (s[1] === start ? ' on' : '') + '" data-p="' + esc(s[1]) + '">' + esc(s[0]) + '</button>').join(''); }
  sb.addEventListener('click', e => { const b = e.target.closest('[data-p]'); if (b) { start = b.dataset.p; drawStarts(); draw(); } });
  const exb = document.createElement('div'); exb.className = 'btns'; exb.style.marginTop = '8px';
  exb.innerHTML = '<span class="dim" style="font-size:13px">试试：</span>' + EX.map(e => '<button class="btn">' + esc(e) + '</button>').join('');
  inp.after(exb);
  exb.addEventListener('click', e => { const b = e.target.closest('button'); if (b) { inp.value = b.textContent; draw(); } });
  function steps(p){
    // 一步一步解释路径怎样被解读
    const out = [];
    let cur;
    if (p.startsWith('/')) { cur = '/'; out.push(['/', '以 / 开头：从根出发（绝对路径）', '/']); p = p.slice(1); }
    else if (p === '~' || p.startsWith('~/')) { cur = home; out.push(['~', '~ 换成家目录', home]); p = p.slice(2); }
    else { cur = start; out.push(['', '不以 / 开头：从你站的地方出发（相对路径）', start]); }
    p.split('/').forEach(x => {
      if (!x) return;
      if (x === '.') { out.push(['.', '“这里”，原地不动', cur]); return; }
      if (x === '..') { cur = cur === '/' ? '/' : P.dir(cur); out.push(['..', '上一层', cur]); return; }
      cur = P.join(cur, x); out.push([x, '进到 ' + x, cur]);
    });
    return {list: out, end: cur};
  }
  function draw(){
    const p = inp.value.trim();
    if (!p) { res.innerHTML = ''; tree.textContent = ''; return; }
    const r = steps(p), n = sh.node(r.end);
    res.innerHTML = '<ol class="plain" style="font-size:14px;margin:0 0 6px">' + r.list.map(s => '<li>' + (s[0] ? '<code>' + esc(s[0]) + '</code> ' : '') + s[1] + ' → <span class="mono">' + esc(s[2]) + '</span></li>').join('') + '</ol>' +
      '<p style="margin:4px 0"><b>落在：</b><span class="mono">' + esc(r.end) + '</span>　' + (n ? (n.t === 'd' ? '<span style="color:var(--ter)">✓ 这是一个文件夹</span>' : '<span style="color:var(--ter)">✓ 这是一个文件</span>') : '<span style="color:var(--main)">✗ 那里什么也没有（终端会说 no such file or directory）</span>') + '</p>' +
      '<p class="note" style="margin:0">同一个地方的绝对路径：<code>' + esc(r.end) + '</code>，用 ~ 写：<code>' + esc(P.short(r.end, home)) + '</code></p>';
    // 画一棵小树：从根到起点、到终点经过的所有文件夹
    const keep = new Set(['/']);
    [start, r.end].forEach(q => { let x = q; while (x !== '/') { keep.add(x); x = P.dir(x); } });
    const lines = [];
    const walk = (path, depth) => {
      const node = sh.node(path); if (!node || node.t !== 'd') return;
      Object.keys(node.c).sort().forEach(k => {
        const cp = P.join(path, k);
        if (!keep.has(cp) && !(P.dir(r.end) === path || P.dir(start) === path || path === start)) return;
        if (k.startsWith('.') && !keep.has(cp)) return;
        const mark = cp === start && cp === r.end ? '  ← 起点，也是终点' : cp === start ? '  ← 你站在这里' : cp === r.end ? '  ← 落在这里' : '';
        lines.push('  '.repeat(depth) + (node.c[k].t === 'd' ? '📁 ' : '📄 ') + k + mark);
        if (keep.has(cp) && node.c[k].t === 'd') walk(cp, depth + 1);
      });
    };
    lines.push('/' + (start === '/' ? '  ← 你站在这里' : '') + (r.end === '/' && start !== '/' ? '  ← 落在这里' : ''));
    walk('/', 1);
    tree.innerHTML = lines.map(l => /←/.test(l) ? '<b style="color:' + (/落在/.test(l) ? 'var(--main)' : 'var(--ter)') + '">' + esc(l) + '</b>' : esc(l)).join('\n');
  }
  inp.addEventListener('input', draw);
  drawStarts(); draw();
});
