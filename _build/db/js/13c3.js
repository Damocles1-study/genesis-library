/* ---------- 第三章 · SQL 查询 ---------- */
/* 两个结果一样吗：比较每一行的值（不比列名）；ordered 为真时连顺序一起比 */
const sqlSame = (a, b, ordered) => {
  if (!a.cols || !b.cols || a.cols.length !== b.cols.length || a.rows.length !== b.rows.length) return false;
  const k = r => JSON.stringify(r.map(v => typeof v === 'number' ? +v.toFixed(6) : v));
  const x = a.rows.map(k), y = b.rows.map(k);
  if (!ordered) { x.sort(); y.sort(); }
  return x.every((v, i) => v === y[i]);
};

dev('#bagFig', box => {
  const db = islandDB();
  const cols = [['items', 'kind'], ['players', 'hp'], ['inv', 'player'], ['games', 'day'], ['tiles', 'kind']];
  const go = i => {
    const [t, c] = cols[i];
    const bag = sqlRun(db, 'SELECT ' + c + ' FROM ' + t), set = sqlRun(db, 'SELECT ' + c + ', COUNT(*) AS 出现几次 FROM ' + t + ' GROUP BY ' + c);
    $('[data-k="out"]', box).innerHTML = '<div><h5>SELECT ' + c + ' FROM ' + t + '</h5>' + tableHtml(bag.cols, bag.rows, {caption: '包：' + bag.rows.length + ' 行', limit: 16}) + '</div>' +
      '<div><h5>SELECT DISTINCT ' + c + ' FROM ' + t + '</h5>' + tableHtml(set.cols, set.rows, {caption: '集合：' + set.rows.length + ' 行'}) + '</div>';
    $('.say', box).innerHTML = '不去重有 ' + bag.rows.length + ' 行，去重只有 ' + set.rows.length + ' 行。右边多算了一列“出现几次”（用的是下一章的 GROUP BY），把它加起来正好是 ' + bag.rows.length + '。';
  };
  btnRow($('[data-k="cols"]', box), cols.map(x => x[0] + '.' + x[1]), 0, go);
  go(0);
});

dev('#deskFig', box => {
  const db = islandDB();
  const T = [
    ['所有物品的名字和种类。', 'SELECT name, kind FROM items', 0, '要两列：SELECT 后面写 name, kind，FROM items。'],
    ['种类是“食物”的物品，只要名字。', "SELECT name FROM items WHERE kind = '食物'", 0, "文字要用单引号：WHERE kind = '食物'。"],
    ['一组只能放 1 个的物品（stack 是 1），只要名字。', 'SELECT name FROM items WHERE stack = 1', 0, '条件写 stack = 1。'],
    ['血量满 20 的人的名字，按编号从大到小排。', 'SELECT name FROM players WHERE hp = 20 ORDER BY id DESC', 1, 'ORDER BY id DESC；排序用的列不一定要选出来。'],
    ['得分最高的三局：局号和得分，从高到低。', 'SELECT id, score FROM games ORDER BY score DESC LIMIT 3', 1, '先 ORDER BY score DESC，再 LIMIT 3。'],
    ['第 3 天到第 5 天（两头都算）的局，只要局号。', 'SELECT id FROM games WHERE day BETWEEN 3 AND 5', 0, 'BETWEEN 3 AND 5，或者 day >= 3 AND day <= 5。'],
    ['名字以“石”开头的物品。', "SELECT name FROM items WHERE name LIKE '石%'", 0, "LIKE '石%'：% 是随便几个字。"],
    ['岛上有哪几种地形（不重复）。', 'SELECT DISTINCT kind FROM tiles', 0, 'tiles 表的 kind 列，加 DISTINCT。'],
    ['走了不到 40 步、得分又不少于 15 的局，只要局号。', 'SELECT id FROM games WHERE steps < 40 AND score >= 15', 0, '两个条件用 AND 连起来。'],
    ['小格（编号 1）背包里每样东西的名字和数量。', 'SELECT i.name, v.qty FROM inv v, items i WHERE v.item = i.id AND v.player = 1', 0, 'FROM inv v, items i；连接条件 v.item = i.id；再加 v.player = 1。'],
  ];
  const ta = $('textarea.sql', box), out = $('.sqlout', box), say = $('.say', box), nav = $('[data-k="nav"]', box), q = $('[data-k="q"]', box);
  const key = i => 'db-desk3-' + i;
  let cur = 0;
  const navDraw = () => { nav.innerHTML = T.map((t, i) => '<button class="btn' + (i === cur ? ' on' : '') + '" data-i="' + i + '">' + (G.d.flag[key(i)] ? '✓ ' : '') + (i + 1) + '</button>').join(''); };
  const load = i => { cur = i; q.textContent = (i + 1) + '. ' + T[i][0]; ta.value = ''; out.innerHTML = ''; say.textContent = ''; navDraw(); };
  nav.addEventListener('click', e => { const b = e.target.closest('button'); if (b) load(+b.dataset.i); });
  const run = () => {
    const sql = ta.value.trim(); if (!sql) return;
    try {
      const r = sqlRun(db, sql), want = sqlRun(db, T[cur][1]);
      if (!r.cols) { say.innerHTML = '<span class="err">这道题要用 SELECT 查询。</span>'; return; }
      out.innerHTML = tableHtml(r.cols, r.rows, {caption: r.rows.length + ' 行'});
      if (sqlSame(r, want, T[cur][2])) { say.innerHTML = '<span class="ok">对了！</span>' + (cur < T.length - 1 ? '点下一题的数字接着做。' : '十道题做完了。'); G.d.flag[key(cur)] = TODAY(); G.save(); navDraw(); }
      else say.innerHTML = '<span class="err">还不对。</span>答案应该是 ' + want.rows.length + ' 行、' + want.cols.length + ' 列' + (T[cur][2] ? '，而且顺序要对' : '') + '。';
    } catch (err) { out.innerHTML = ''; say.innerHTML = '<span class="err">出错：' + esc(err.message) + '</span>'; }
  };
  $('[data-x="run"]', box).addEventListener('click', run);
  ta.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); run(); } });
  $('[data-x="hint"]', box).addEventListener('click', () => { say.textContent = '提示：' + T[cur][3]; });
  $('[data-x="ans"]', box).addEventListener('click', () => { ta.value = T[cur][1]; say.textContent = '这是一种写法，写法不唯一。点“问一问”看结果。'; });
  load(0);
});
