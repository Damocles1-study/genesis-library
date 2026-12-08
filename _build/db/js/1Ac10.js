/* ---------- 第十章 · 堆文件 ---------- */
// 和主线 pack_table 一样：512 字节的页，页头 8 字节，每行再加一个 4 字节的槽，放满就开新页
function packPages(rows){ let pages = 1, free = 512 - 8; rows.forEach(r => { const need = encRow(r).length + 4; if (need > free) { pages++; free = 512 - 8; } free -= need; }); return pages; }

dev('#heapFig', box => {
  const CAP = 4;
  const more = (() => { const r = rng(10); return id => [id, 1 + Math.floor(r() * 5), 7 + Math.floor((id - 1) / 3), Math.floor(r() * 25), 30 + Math.floor(r() * 40)]; })();
  let pages, nextId, sel, msg, scanOn;
  const used = p => p.reduce((a, s) => a + (s ? s.size : 0), 0);
  const reset = () => {
    pages = [[], [], []]; nextId = 1; sel = null; scanOn = false;
    for (let i = 0; i < 9; i++) ins(ISLE_GAMES[i].slice(), 1);
    msg = '一开始放了 9 局，第 0、1 页满了，第 2 页还剩 3 格。每局占 1 格，改长的占 2 格。';
  };
  const ins = (row, size) => {
    let p = pages.findIndex(pg => CAP - used(pg) >= size);
    if (p < 0) { pages.push([]); p = pages.length - 1; }
    let s = pages[p].findIndex(x => !x); if (s < 0) { s = pages[p].length; pages[p].push(null); }
    pages[p][s] = {row, size};
    if (row[0] >= nextId) nextId = row[0] + 1;
    return [p, s];
  };
  const draw = () => {
    $('[data-k="pages"]', box).innerHTML = pages.map((pg, p) => {
      let t = '<table class="dbt"><caption><b>第 ' + p + ' 页</b> · 剩 ' + (CAP - used(pg)) + ' 格</caption><tr><th>槽</th><th>局</th><th>得分</th></tr>';
      pg.forEach((x, s) => {
        if (!x) { t += '<tr><td class="n">' + s + '</td><td colspan="2" class="null">空槽</td></tr>'; return; }
        const hit = scanOn && x.row[3] >= 15, me = sel && sel[0] === p && sel[1] === s;
        t += '<tr data-p="' + p + '" data-s="' + s + '" style="cursor:pointer" class="' + (me ? 'hi' : hit ? 'hi' : '') + '"><td class="n">' + s + '</td><td class="n">' + x.row[0] + (x.size > 1 ? ' ✎' : '') + '</td><td class="n">' + x.row[3] + '</td></tr>';
      });
      if (!pg.length) t += '<tr><td colspan="3" class="null">（空页）</td></tr>';
      return t + '</table>';
    }).join('');
    kv($('[data-k="fsm"]', box), pages.map((pg, p) => ['第 ' + p + ' 页还能放', (CAP - used(pg)) + ' 格']));
    $('.say', box).innerHTML = msg;
  };
  $('[data-k="pages"]', box).addEventListener('click', e => { const r = e.target.closest('tr[data-p]'); if (!r) return; sel = [+r.dataset.p, +r.dataset.s]; scanOn = false; const x = pages[sel[0]][sel[1]]; msg = '选中了第 ' + x.row[0] + ' 局，行号是 (' + sel[0] + ', ' + sel[1] + ')：知道行号，只读第 ' + sel[0] + ' 页就能拿到它。'; draw(); });
  $('[data-x="add"]', box).onclick = () => {
    const row = nextId <= ISLE_GAMES.length ? ISLE_GAMES[nextId - 1].slice() : more(nextId), n = pages.length;
    const [p, s] = ins(row, 1); scanOn = false; sel = [p, s];
    msg = '放进第 ' + row[0] + ' 局：查空闲空间表，第一个有空的是第 ' + p + ' 页，用槽 ' + s + '，行号 (' + p + ', ' + s + ')。' + (pages.length > n ? '<b>前面的页都满了，在文件末尾加了一页。</b>' : '');
    draw();
  };
  $('[data-x="del"]', box).onclick = () => {
    if (!sel || !pages[sel[0]][sel[1]]) { msg = '先点一局选中。'; return draw(); }
    const x = pages[sel[0]][sel[1]]; pages[sel[0]][sel[1]] = null;
    msg = '删掉了第 ' + x.row[0] + ' 局：槽 (' + sel[0] + ', ' + sel[1] + ') 空了，第 ' + sel[0] + ' 页多出 ' + x.size + ' 格。下一局会先放到这里来。'; sel = null; scanOn = false; draw();
  };
  $('[data-x="grow"]', box).onclick = () => {
    if (!sel || !pages[sel[0]][sel[1]]) { msg = '先点一局选中。'; return draw(); }
    const [p, s] = sel, x = pages[p][s];
    if (x.size > 1) { msg = '这一局已经改长过了。'; return draw(); }
    if (CAP - used(pages[p]) >= 1) { x.size = 2; msg = '第 ' + x.row[0] + ' 局加了一段备注，变成 2 格。第 ' + p + ' 页还有空，<b>原地改</b>，行号还是 (' + p + ', ' + s + ')。'; }
    else {
      pages[p][s] = null; const [np, ns] = ins(x.row, 2); sel = [np, ns];
      msg = '第 ' + x.row[0] + ' 局变成 2 格，第 ' + p + ' 页放不下了，只好<b>搬家</b>：(' + p + ', ' + s + ') → (' + np + ', ' + ns + ')。别处记着旧行号的地方（比如索引）都得改，或者在原地留一张纸条。';
    }
    scanOn = false; draw();
  };
  $('[data-x="scan"]', box).onclick = () => {
    scanOn = true; sel = null;
    const hits = pages.flat().filter(x => x && x.row[3] >= 15).length;
    msg = '找得分 ≥ 15 的局：行没有顺序，只能把 ' + pages.length + ' 页全部读一遍，找到 ' + hits + ' 局（标黄的）。哪怕它们全挤在一页里，不读完也不敢说“没有了”。';
    draw();
  };
  $('[data-x="reset"]', box).onclick = () => { reset(); draw(); };
  reset(); draw();
});

dev('#catFig', box => {
  const base = islandDB();
  const db = sqlCopy(base);
  sqlRun(db, 'CREATE TABLE tables (name TEXT PRIMARY KEY, rows INT, pages INT)');
  sqlRun(db, 'CREATE TABLE columns (tbl TEXT, pos INT, name TEXT, type TEXT, pk INT, PRIMARY KEY (tbl, pos))');
  Object.values(base.T).forEach(t => {
    if (t.view) return;
    db.T.tables.rows.push([t.name, t.rows.length, packPages(t.rows)]);
    t.defs.forEach((c, i) => db.T.columns.rows.push([t.name, i + 1, c.name, c.typ, t.key.includes(c.name) ? 1 : 0]));
  });
  db.T.tables.rows.push(['tables', 0, 1], ['columns', 0, 1]);
  db.T.tables.rows.forEach(r => { if (r[0] === 'columns') r[1] = db.T.columns.rows.length; if (r[0] === 'tables') r[1] = db.T.tables.rows.length; });
  [['tables', 1, 'name', 'TEXT', 1], ['tables', 2, 'rows', 'INT', 0], ['tables', 3, 'pages', 'INT', 0], ['columns', 1, 'tbl', 'TEXT', 1], ['columns', 2, 'pos', 'INT', 1], ['columns', 3, 'name', 'TEXT', 0], ['columns', 4, 'type', 'TEXT', 0], ['columns', 5, 'pk', 'INT', 0]].forEach(r => db.T.columns.rows.push(r));
  db.T.tables.rows.find(r => r[0] === 'columns')[1] = db.T.columns.rows.length;
  $('[data-k="tbl"]', box).innerHTML = '<div class="dbts">' + tblHtml(db, 'tables') + '</div>';
  sqlBox(box, db, {ex: [
    ['全部的表', 'SELECT * FROM tables'],
    ['players 有哪些列', "SELECT pos, name, type, pk FROM columns WHERE tbl = 'players' ORDER BY pos"],
    ['每张表几列', 'SELECT tbl, COUNT(*) AS 列数 FROM columns GROUP BY tbl ORDER BY 列数 DESC'],
    ['主键是哪几列', 'SELECT tbl, name FROM columns WHERE pk = 1'],
    ['平均一页几行', 'SELECT name, rows, pages, rows / pages AS 每页 FROM tables WHERE rows > 0'],
    ['目录也在目录里', "SELECT * FROM columns WHERE tbl IN ('tables', 'columns')"],
  ]});
});
