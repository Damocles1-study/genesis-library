/* ---------- 第二十章 · 执行计划 ---------- */
dev('#crossFig', box => {
  const PAGES = 334, H = 3;
  const REAL = {100: 42, 98: 108, 96: 158, 94: 223, 92: 281, 90: 344, 88: 399, 85: 483};
  const rows = lo => GAME_SCORES.slice(lo).reduce((s, n) => s + n, 0);
  const XL = 60, XR = 100, X0 = 50, X1 = 580, Y0 = 190, YT = 14, YMAX = 1300;
  const sx = v => X1 - (v - XL) / (XR - XL) * (X1 - X0);          // 左边是 100 分（行少），右边是 60 分（行多）
  const sy = p => Y0 - Math.min(p, YMAX) / YMAX * (Y0 - YT);
  let x = 95;
  const draw = () => {
    let h = '';
    [0, 334, 600, 900, 1200].forEach(p => { h += '<line x1="' + X0 + '" y1="' + sy(p) + '" x2="' + X1 + '" y2="' + sy(p) + '" stroke="var(--rule)" stroke-width="1"/>' + txt(X0 - 6, sy(p) + 4, p, {s: 11, a: 'end', c: 'var(--ink-2)'}); });
    for (let v = XR; v >= XL; v -= 10) h += txt(sx(v), Y0 + 18, v, {s: 11, c: 'var(--ink-2)'});
    h += txt((X0 + X1) / 2, 215, '得分下限（往右，要的行越来越多）', {s: 11, c: 'var(--ink-2)'});
    let pts = ''; for (let v = XR; v >= XL; v--) pts += sx(v) + ',' + sy(H + rows(v)) + ' ';
    h += '<polyline points="' + pts + '" fill="none" stroke="var(--ter)" stroke-width="2.5"/>';
    h += '<line x1="' + X0 + '" y1="' + sy(PAGES) + '" x2="' + X1 + '" y2="' + sy(PAGES) + '" stroke="var(--main)" stroke-width="2.5"/>';
    Object.entries(REAL).forEach(([v, p]) => { h += '<circle cx="' + sx(+v) + '" cy="' + sy(p) + '" r="4" fill="var(--card)" stroke="var(--ink)" stroke-width="1.5"/>'; });
    h += '<line x1="' + sx(x) + '" y1="' + YT + '" x2="' + sx(x) + '" y2="' + Y0 + '" stroke="var(--ink)" stroke-dasharray="3 3"/>';
    h += txt(X1 - 4, sy(PAGES) - 6, '扫全表 334 页', {s: 12, a: 'end', c: 'var(--main)', w: 1});
    h += txt(sx(76), sy(H + rows(76)) - 8, '走索引', {s: 12, a: 'middle', c: 'var(--ter)', w: 1});
    $('[data-k="svg"]', box).innerHTML = h;
    const r = rows(x), idx = H + r, est = H + Math.round(3000 * (101 - x) / 101);
    kv($('[data-k="kv"]', box), [['符合的行', r + ' 行'], ['走索引约', idx + ' 页'], ['扫全表', PAGES + ' 页'], ['岛库估的走索引', est + ' 页 → ' + (est < PAGES ? '挑索引' : '挑全表')]]);
    $('.say', box).innerHTML = (idx < PAGES ? '要的行少：走索引省 ' + (PAGES - idx) + ' 页。' : '要的行太多：走索引比扫全表多读 ' + (idx - PAGES) + ' 页。') +
      ' 岛库不知道每个分数有几局，只按“0—100 分均匀”估，所以它估的和真实的略有出入；在 90 分附近两边差不多，它挑了索引，实际多读了 10 页。' + (REAL[x] ? ' 主线在这里真的读了 ' + REAL[x] + ' 页。' : '');
  };
  slider('crX', v => { x = v; return v + ' 分'; }, draw);
});

dev('#explainFig', box => {
  const Q = [
    ['按天找', "SELECT * FROM games WHERE day = 7", ['SEARCH games USING INDEX idx_day_score (day=?)']],
    ['在列上算', "SELECT * FROM games WHERE day + 0 = 7", ['SCAN games']],
    ['缺最左列', "SELECT * FROM games WHERE score > 50", ['SCAN games']],
    ['只要索引里的列', "SELECT day, score FROM games WHERE day = 7", ['SEARCH games USING COVERING INDEX idx_day_score (day=?)']],
    ['找完再排', "SELECT * FROM games WHERE day = 7 ORDER BY score", ['SEARCH games USING INDEX idx_day_score (day=?)']],
    ['分组和排序', "SELECT p.name, COUNT(*) FROM players p JOIN games g ON g.player = p.id\n GROUP BY p.name ORDER BY 2 DESC", ['SCAN g', 'SEARCH p USING INTEGER PRIMARY KEY (rowid=?)', 'USE TEMP B-TREE FOR GROUP BY', 'USE TEMP B-TREE FOR ORDER BY']],
    ['三张表', "SELECT g.day, d.x, d.y FROM games g JOIN digs d ON d.game = g.id\n JOIN items i ON i.id = d.item WHERE i.name = '煤' AND g.day <= 5", ['SEARCH i USING COVERING INDEX sqlite_autoindex_items_1 (name=?)', 'SEARCH g USING COVERING INDEX idx_day_score (day<?)', 'SEARCH d USING INDEX idx_game (game=?)']],
    ['NOT IN 子查询', "SELECT name FROM players\n WHERE id NOT IN (SELECT player FROM games WHERE score = 100)", ['SCAN players USING COVERING INDEX sqlite_autoindex_players_1', 'LIST SUBQUERY 1', '   SCAN games', '   CREATE BLOOM FILTER']],
    ['LIKE 开头', "SELECT * FROM players WHERE name LIKE '豆%'", ['SCAN players']],
    ['OR', "SELECT * FROM games WHERE day = 7 OR score = 100", ['SCAN games']],
  ];
  const EXP = [
    [/^SEARCH games USING INDEX idx_day_score \(day=\?\)$/, '用 idx_day_score 这棵 B+ 树，直接找到 day = 7 的那几片叶子，再按行号回表取整行。只碰几页，不扫全表。'],
    [/^SCAN games$/, '把 games 从头到尾读一遍，每行都检查条件。'],
    [/COVERING INDEX idx_day_score \(day=\?\)/, '“覆盖”：要的 day、score 索引里都有，连表都不用回，只读索引。'],
    [/COVERING INDEX idx_day_score \(day<\?\)/, '按 day < 6 在索引里找一段，要的 g.id（rowid）和 day 索引里都有，不用回表。注意这一步排在第二：先找到“煤”，再找前五天的局。'],
    [/^SCAN g$/, '外层：把 games 读一遍（g 是它的别名）。SQLite 的连接都是嵌套循环，这是外层循环。'],
    [/^SEARCH p USING INTEGER PRIMARY KEY/, '内层：每一局拿着 g.player 去 players 的主键里一查就到（索引嵌套循环）。'],
    [/TEMP B-TREE FOR GROUP BY/, '按 p.name 分组：往一棵临时 B 树里插，同名的挨在一起（第十五章）。'],
    [/TEMP B-TREE FOR ORDER BY/, '再按 COUNT(*) 排一次序。分组的键和排序的键不一样，所以要两棵临时 B 树。'],
    [/SEARCH i USING COVERING INDEX sqlite_autoindex_items_1/, '最外层：items.name 是 UNIQUE，SQLite 自动给它建了索引，一下找到“煤”那 1 行。最小的先来。'],
    [/SEARCH d USING INDEX idx_game/, '最内层：每一局拿着 g.id 去 digs(game) 索引里找它的挖矿记录，再检查 d.item 是不是煤。'],
    [/SCAN players USING COVERING INDEX sqlite_autoindex_players_1/, '把 players 读一遍，不过只要 name 和 id，name 的唯一索引里全有，就扫这棵小一点的索引代替整张表。'],
    [/^LIST SUBQUERY 1$/, 'NOT IN 后面的子查询不依赖外面，先单独算一次，把结果存成一个列表（临时的 B 树）。'],
    [/^\s+SCAN games$/, '子查询：score 上没有单独的索引，只好把 games 读一遍找 score = 100 的。'],
    [/BLOOM FILTER/, '顺手给子查询的结果建一个布隆过滤器（第十三章），检查 id 在不在列表里时，先问它，“一定没有”就不用翻列表。'],
  ];
  const NOTE = [
    'day 是 idx_day_score 的最左列，能用来定位。',
    '和 day = 7 意思完全一样，可是 day + 0 是算出来的，索引里没有，只能扫全表。',
    '索引按 (day, score) 排序，score 单独看是乱的（第十一章的最左前缀），用不上。',
    '只要索引里有的列，可以完全不碰表。',
    '同一个 day 里 score 本来就有序，所以计划里<b>没有</b> TEMP B-TREE FOR ORDER BY，省了一次排序。',
    '两个临时 B 树说明这句要排两次序。',
    'SQLite 自己把三张表重新排了顺序：先找最小的（1 行的煤），再缩小 games，最后才碰 digs。和第十九章的道理一样。',
    '子查询只算一次。要是写成相关子查询（引用了外面的列），就得每行算一次，计划里会写 CORRELATED。',
    'SQLite 的 LIKE 默认对 ASCII 字母不分大小写，普通索引帮不上；得用 COLLATE NOCASE 的索引或打开 case_sensitive_like。',
    'score 那一边没有能用的索引，整个 OR 只能扫全表。给 score 也建一个索引，就会变成 MULTI-INDEX OR（第二层的实验）。',
  ];
  let qi = 0, li = -1;
  const draw = () => {
    const [, sql, plan] = Q[qi];
    $('[data-k="sql"]', box).textContent = 'EXPLAIN QUERY PLAN\n' + sql + ';';
    $('[data-k="plan"]', box).innerHTML = '<span class="dim">QUERY PLAN</span>' + plan.map((l, k) => '<span data-l="' + k + '" class="' + (k === li ? 'on' : '') + '" style="cursor:pointer;margin-left:' + (l.startsWith('   ') ? 1.6 : 0.6) + 'em">' + esc(l.trim()) + '</span>').join('');
    let say = NOTE[qi];
    if (li >= 0) { const l = plan[li], e = EXP.find(([re]) => re.test(l)); say = '<b>' + esc(l.trim()) + '</b>：' + (e ? e[1] : '') + ' ' + say; }
    else say = '点上面计划里的一行。' + say;
    $('.say', box).innerHTML = say;
  };
  btnRow($('[data-k="q"]', box), Q.map(q => q[0]), 0, i => { qi = i; li = -1; draw(); });
  box.addEventListener('click', e => { const s = e.target.closest('[data-k="plan"] span[data-l]'); if (!s || !box.contains(s)) return; li = +s.dataset.l; draw(); });
  draw();
});
