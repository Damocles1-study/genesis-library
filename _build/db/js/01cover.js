/* ---------- 封面：岛库游乐场 ---------- */
dev('#coverFig', box => {
  let db = islandDB();
  const names = ['players', 'items', 'inv', 'recipes', 'games', 'tiles'];
  let cur = 0;
  const tbl = $('[data-k="tbl"]', box);
  const show = () => { const n = names[cur]; tbl.innerHTML = db.T[n] ? tblHtml(db, n, {limit: n === 'tiles' ? 12 : 30}) : '<p class="dim">这张表被删掉了，点“重来”。</p>'; };
  btnRow($('[data-k="tabs"]', box), names, 0, i => { cur = i; show(); });
  show();
  sqlBox(box, null, {
    db: () => db,
    after: () => show(),
    ex: [
      ['血量不满 20', 'SELECT name, hp FROM players WHERE hp < 20'],
      ['谁有什么', 'SELECT p.name, i.name, v.qty\nFROM players p JOIN inv v ON p.id = v.player JOIN items i ON i.id = v.item\nORDER BY p.name'],
      ['每人总分', 'SELECT p.name, COUNT(*) AS 局数, SUM(g.score) AS 总分\nFROM players p JOIN games g ON g.player = p.id\nGROUP BY p.name ORDER BY 总分 DESC'],
      ['排行榜前三', 'SELECT player, day, score FROM games ORDER BY score DESC LIMIT 3'],
      ['每种地形几格', 'SELECT kind, COUNT(*) AS 格数 FROM tiles GROUP BY kind ORDER BY 格数 DESC'],
      ['做木镐要什么', "SELECT i.name, r.qty FROM recipes r JOIN items i ON i.id = r.part WHERE r.product = 6"],
      ['没有吃的的人', "SELECT name FROM players p WHERE NOT EXISTS (\n  SELECT * FROM inv v JOIN items i ON i.id = v.item\n  WHERE v.player = p.id AND i.kind = '食物')"],
      ['加一个人', "INSERT INTO players VALUES (6, '小满', 20, '2026-03-01')"],
      ['坏数据', 'INSERT INTO inv VALUES (9, 1, 5)'],
    ],
  });
  $('[data-x="reset"]', box).addEventListener('click', () => { db = islandDB(); show(); $('.sqlout', box).innerHTML = '<p class="ok">恢复原样了。</p>'; });
});
