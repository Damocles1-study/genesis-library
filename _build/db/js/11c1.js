/* ---------- 第一章 · 键 ---------- */
dev('#c1players', box => { box.innerHTML = tblHtml(islandDB(), 'players'); });
dev('#c1inv', box => { box.innerHTML = tblHtml(islandDB(), 'inv'); });

dev('#keyFig', box => {
  const db = islandDB();
  const names = ['players', 'inv', 'games', 'tiles', 'recipes'];
  let cur = 0, pick = new Set();
  const colsBox = $('[data-k="cols"]', box), tbl = $('[data-k="tbl"]', box), say = $('.say', box);
  // 在这批数据里，哪些列组合能认出每一行（只看数据）
  const unique = (t, idx) => { const s = new Set(t.rows.map(r => JSON.stringify(idx.map(i => r[i])))); return s.size === t.rows.length; };
  const draw = () => {
    const t = db.T[names[cur]], idx = [...pick].sort((a, b) => a - b);
    colsBox.innerHTML = t.cols.map((c, i) => '<button class="btn' + (pick.has(i) ? ' on' : '') + '" data-i="' + i + '">' + c + '</button>').join('');
    const cnt = {}; t.rows.forEach(r => { const k = JSON.stringify(idx.map(i => r[i])); cnt[k] = (cnt[k] || 0) + 1; });
    tbl.innerHTML = tableHtml(t.cols, t.rows, {caption: '<b>' + t.name + '</b> · ' + t.rows.length + ' 行', limit: names[cur] === 'tiles' ? 24 : 40,
      hi: r => idx.length && cnt[JSON.stringify(idx.map(i => r[i]))] > 1 ? 'bad' : '', cell: (v, c) => pick.has(t.cols.indexOf(c)) ? 'hi' : ''});
    if (!idx.length) { say.innerHTML = '勾几列试试。'; return; }
    const ok = unique(t, idx), dup = t.rows.length - Object.keys(cnt).length;
    const minimal = ok && idx.every(i => !unique(t, idx.filter(j => j !== i)));
    const isKey = JSON.stringify(idx.map(i => t.cols[i])) === JSON.stringify(t.key);
    if (!ok) say.innerHTML = '不行：有 ' + dup + ' 行和别的行在这几列上一样（红色的行）。再加一列试试。';
    else if (!minimal) say.innerHTML = '能认出每一行，可是多勾了：去掉某一列也还能认出来。主键要“最少”。';
    else say.innerHTML = '能认出每一行，而且一列都不能少。' + (isKey ? '<b>这正是这张表的主键。</b>' :
      '不过这张表的主键是 (' + t.key.join(', ') + ')。你勾的这几列只是在<b>现在这些数据</b>里碰巧不重复，以后来了新数据就不一定了。主键要按规矩定，不能看数据猜。');
  };
  btnRow($('[data-k="tabs"]', box), names, 0, i => { cur = i; pick = new Set(); draw(); });
  colsBox.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; const i = +b.dataset.i; pick.has(i) ? pick.delete(i) : pick.add(i); draw(); });
  draw();
});

dev('#guardFig', box => {
  const db = islandDB();
  const tries = [
    ["INSERT INTO players VALUES (6, '小满', 20, '2026-03-01')", '新来一个人，编号 6。'],
    ["INSERT INTO players VALUES (1, '大格', 20, '2026-03-01')", '编号 1 已经有人了。'],
    ["INSERT INTO players VALUES (NULL, '无名', 20, NULL)", '不写编号。'],
    ["INSERT INTO players VALUES (7, '阿石', '很多', '2026-03-01')", '血量写成“很多”。'],
    ["INSERT INTO players VALUES (8, '小格', 20, '2026-03-01')", '又来一个叫小格的。'],
    ["INSERT INTO players VALUES (9, '小雨', 20, NULL)", '不知道哪天来的，写 NULL。'],
    ['INSERT INTO inv VALUES (12, 1, 5)', '背包里写“12 号有 5 块木头”。'],
    ['INSERT INTO inv VALUES (1, 1, 5)', '小格的木头再记一行。'],
  ];
  const why = m => /主键重复/.test(m) ? '主键不能重复。' : /主键.*NULL/.test(m) ? '主键不能空着。' : /要 INT/.test(m) ? '类型不对：血量只能放整数。' : /不重复/.test(m) ? '这张表还规定名字不许重复（第五章的 UNIQUE）。' : /没有这一行/.test(m) ? '外键指向的人不存在。' : '';
  const say = $('.say', box), tbl = $('[data-k="tbl"]', box);
  const show = hiT => { tbl.innerHTML = tblHtml(db, 'players', {hi: r => hiT === 'players' && r === db.T.players.rows[db.T.players.rows.length - 1] ? 'hi' : ''}) + tblHtml(db, 'inv', {limit: 20}); };
  const tb = $('[data-k="tries"]', box);
  tb.innerHTML = tries.map((t, i) => '<button class="btn" data-i="' + i + '" style="text-align:left"><code>' + esc(t[0]) + '</code><br><small>' + t[1] + '</small></button>').join('');
  tb.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return; const [sql] = tries[+b.dataset.i];
    try { sqlRun(db, sql); say.innerHTML = '<span class="ok">放行：</span>' + esc(sql) + '。'; b.disabled = true; show(sql.includes('players') ? 'players' : ''); }
    catch (err) { say.innerHTML = '<span class="err">拦住了：</span>' + esc(err.message) + '。' + why(err.message) + '表一点也没变。'; show(''); }
  });
  show('');
});
