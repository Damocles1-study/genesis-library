/* ---------- 第五章 找 ---------- */
dev('#regexFig', fig => {
  const LOG = linesOf(new Shell(makeWorld()).node('/Users/you/Downloads/server.log').s).concat(['09:11:02 INFO  GET /api/plan?algo=astar 200', '# 这一行是注释', '09:12:30 error lowercase error from a test', 'grid10.txt loaded in 0.03s']);
  const EX = [['ERROR', '含 ERROR'], ['^09:0[5-9]', '09:05 到 09:09'], ['grid[0-9]+\\.txt', 'grid 加数字'], ['^#', '注释行'], ['\\)$', '以右括号结尾'], ['[0-9]+\\.[0-9]+s', '耗时'], ['GET /\\S*', 'GET 和路径'], ['WARN|ERROR', 'WARN 或 ERROR'], ['grid.txt', '小心句点'], ['^$', '空行（没有）']];
  const inp = $('.rin', fig), out = $('.rout', fig), say = $('.rsay', fig), ci = $('.rci', fig), inv = $('.rv', fig);
  $('.rex', fig).innerHTML = EX.map(e => '<button class="btn" data-r="' + esc(e[0]) + '"><span class="mono">' + esc(e[0]) + '</span> <span class="dim" style="font-size:12px">' + e[1] + '</span></button>').join('');
  $('.rex', fig).addEventListener('click', e => { const b = e.target.closest('[data-r]'); if (b) { inp.value = b.dataset.r; draw(); } });
  function draw(){
    const src = inp.value;
    let re = null, reG = null;
    if (src) { try { re = new RegExp(src, ci.checked ? 'i' : ''); reG = new RegExp(src, 'g' + (ci.checked ? 'i' : '')); } catch (e) { out.innerHTML = ''; say.innerHTML = '<span style="color:var(--main)">这个正则写得不完整：' + esc(e.message.replace(/^Invalid regular expression: /, '')) + '</span>'; return; } }
    let n = 0;
    out.innerHTML = LOG.map(l => {
      const hit = re ? re.test(l) !== inv.checked : false;
      if (hit) n++;
      let body = esc(l);
      if (re && !inv.checked && hit) { let k = 0, h = ''; l.replace(reG, (m, ...rest) => { const off = rest[rest.length - 2]; h += esc(l.slice(k, off)) + '<b style="color:#ff8a8a;background:rgba(255,120,120,.18)">' + esc(m) + '</b>'; k = off + m.length; if (!m.length) reG.lastIndex++; return m; }); body = h + esc(l.slice(k)); }
      return '<span style="opacity:' + (hit || !re ? 1 : .38) + '">' + (hit ? '✓ ' : '  ') + body + '</span>';
    }).join('\n');
    say.innerHTML = !src ? '' : '命中 <b>' + n + '</b> 行。相当于 <code>grep ' + (ci.checked ? '-i ' : '') + (inv.checked ? '-v ' : '') + (/[+?|{]/.test(src) ? '-E ' : '') + "'" + esc(src) + "' server.log</code>" + (src === 'grid.txt' ? '。注意：这里的 <code>.</code> 是“任意字符”，所以它也会匹配 gridXtxt。要找真的句点写 <code>grid\\.txt</code>。' : '');
  }
  [inp, ci, inv].forEach(e => e.addEventListener('input', draw));
  draw();
});

dev('#renFig', fig => {
  const OLD = ['IMG_0001.jpg', 'IMG_0002.jpg', 'IMG_0003.jpg', 'IMG_0010.jpg', 'IMG_0011.jpg', 'IMG_0012.JPG', 'notes.txt'];
  const RULES = [
    ['加前缀', 'IMG_*.jpg', 'trip-${f#IMG_}', f => /^IMG_.*\.jpg$/.test(f) ? 'trip-' + f.slice(4) : null],
    ['换后缀', '*.jpg', '${f%.jpg}.jpeg', f => /\.jpg$/.test(f) ? f.slice(0, -4) + '.jpeg' : null],
    ['全部小写', '*', '$(echo $f | tr A-Z a-z)', f => f.toLowerCase() !== f ? f.toLowerCase() : null],
    ['去掉补零（会撞车）', 'IMG_*.jpg', '${f#IMG_00}', f => /^IMG_00.*\.jpg$/.test(f) ? f.slice(6) : null],
    ['只留编号末位（会撞车）', 'IMG_*', 'photo-${f: -5}', f => /^IMG_/.test(f) ? 'photo-' + f.slice(-5).toLowerCase() : null]
  ];
  let cur = 0;
  const bb = $('.rnb', fig), box = $('.rnout', fig);
  btnRow(bb, RULES.map(r => r[0]), 0, i => { cur = i; draw(); });
  function draw(){
    const r = RULES[cur];
    const map = OLD.map(f => [f, r[3](f)]);
    const finals = {};
    map.forEach(([f, t]) => { const k = (t || f).toLowerCase(); finals[k] = (finals[k] || 0) + 1; });
    box.innerHTML = '<pre class="sh"><span class="p">%</span> for f in ' + esc(r[1]) + '; do echo mv "$f" "' + esc(r[2]) + '"; done</pre>' +
      '<table class="t"><tr><th>原来</th><th></th><th>改成</th></tr>' + map.map(([f, t]) => { const clash = t && finals[t.toLowerCase()] > 1; return '<tr' + (clash ? ' style="background:color-mix(in srgb,var(--main) 14%,transparent)"' : '') + '><td class="mono">' + esc(f) + '</td><td>' + (t ? '→' : '') + '</td><td class="mono">' + (t ? esc(t) + (clash ? ' <b style="color:var(--main)">撞车</b>' : '') : '<span class="dim">不匹配，不动</span>') + '</td></tr>'; }).join('') + '</table>' +
      (Object.values(finals).some(v => v > 1) ? '<p class="note" style="color:var(--main)">有几个文件会改成同一个名字。mv 不会提醒你，后一个会悄悄盖掉前一个。彩排的意义就在这里。（Mac 的硬盘默认不分大小写，所以 <code>a.jpg</code> 和 <code>A.JPG</code> 也算同一个名字。）</p>' : '<p class="note">没有撞车。注意 <code>IMG_0012.JPG</code> 是大写后缀，<code>*.jpg</code> 匹配不到它：在 Mac 上 zsh 的通配符是分大小写的。</p>') +
      (cur === 2 ? '<p class="note"><code>$( )</code> 是“先执行括号里的命令，用它的输出替换这一段”，叫命令替换。</p>' : '');
  }
  draw();
});

dev('#t5Fig .tbox', el => {
  const world = makeWorld(), sh = new Shell(world);
  const proj = sh.node(sh.home + '/projects');
  proj.c.carpath = dnode({
    'README.md': fnode('# carpath\n\n小车在方格地图上找路。\n'),
    'grid.txt': fnode('S . . . # .\n. # # . # .\n. . # . . G\n'),
    carpath: dnode({
      '__init__.py': fnode('__version__ = "0.1.0"\n'),
      'gridmap.py': fnode('class GridMap:\n    def __init__(self, rows):\n        self.rows = rows\n    # TODO: 检查每行一样长\n    def neighbors(self, cell):\n        pass\n'),
      'plan.py': fnode('from collections import deque\n\n\ndef bfs(grid, start, goal):\n    # TODO: 记录看过几个格子\n    q = deque([start])\n    return None\n\n\nALGOS = {"bfs": bfs}\n'),
      '__main__.py': fnode('from .plan import ALGOS\n\n\ndef main():\n    print(ALGOS["bfs"])\n')
    })
  });
  term(el, {world, shell: sh,
    ex: [['grep ERROR', 'grep ERROR Downloads/server.log'], ['grep -c', 'grep -c ERROR Downloads/server.log'], ['grep -v INFO', 'grep -v INFO Downloads/server.log'], ['find pdf', 'find . -name "*.pdf"'], ['find IMG_001*', 'find Pictures -name "IMG_001*"'], ['grep -rn TODO', 'grep -rn TODO projects'], ['sed 替换', "sed 's/apple/苹果/g' Downloads/sales.csv"], ['for 彩排', 'cd Pictures/trip; for f in IMG_*.jpg; do echo mv "$f" "trip-${f#IMG_}"; done']],
    tasks: [
      {t: '数一数日志里有几行 WARN（用 <code>grep -c</code>）', ok: (s, l, o) => /grep\s+-\w*c/.test(l) && /WARN/.test(l) && o.trim() === '2'},
      {t: '列出日志里所有<b>不是</b> INFO 的行', ok: (s, l) => /grep\s+-\w*v\w*\s+['"]?INFO/.test(l)},
      {t: '用 <code>find</code> 找出家里所有 PDF', ok: (s, l, o) => /^\s*find\b.*-i?name\s+['"]?\*\.pdf/.test(l) && /Resume/.test(o)},
      {t: '在 <code>projects</code> 里找出所有 TODO，带上文件名和行号', ok: (s, l, o) => /grep\s+-\w*r/.test(l) && /TODO/.test(l) && /plan\.py:\d+/.test(o)},
      {t: '用 <code>sed</code> 把 <code>sales.csv</code> 里所有的 apple 换成“苹果”印出来（不改原文件）', ok: (s, l, o) => /sed\s+['"]s\/apple\/.+\/g?['"]/.test(l) && /苹果/.test(o)},
      {t: '在 <code>Pictures/trip</code> 里，用 for 循环把照片改成 <code>trip-0001.jpg</code> 这样（先 echo 彩排！）', ok: s => { const t = s.node(s.home + '/Pictures/trip'); return t && Object.keys(t.c).filter(k => /^trip-\d{4}\.jpg$/.test(k)).length >= 12; }}
    ]});
});
