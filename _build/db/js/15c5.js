/* ---------- 第五章 · 建表、修改和约束 ---------- */
dev('#gateFig', box => {
  let db = islandDB();
  const tries = [
    ["INSERT INTO players VALUES (6, '小满', 20, '2026-03-01')", '新来一个人。'],
    ["INSERT INTO players VALUES (7, '小格', 20, '2026-03-01')", '又一个小格。'],
    ["INSERT INTO players VALUES (8, '大块头', 99, '2026-03-01')", '血量 99。'],
    ['INSERT INTO inv VALUES (1, 2, 3), (1, 3, 0)', '一次放两行，第二行数量是 0。'],
    ['UPDATE inv SET qty = qty + 10 WHERE player = 1 AND item = 1', '小格的木头多 10 块。'],
    ['UPDATE players SET hp = hp + 5', '忘了写 WHERE：每个人加 5 点血。'],
    ["DELETE FROM items WHERE name = '煤'", '把煤从物品表里删掉。'],
    ["DELETE FROM players WHERE name = '阿木'", '删掉阿木（背包和战绩设了 CASCADE）。'],
    ['DELETE FROM games', '忘了写 WHERE 的删除。'],
  ];
  const names = ['players', 'inv', 'items', 'games'];
  let cur = 0;
  const tbl = $('[data-k="tbl"]', box), say = $('.say', box), ta = $('textarea.sql', box);
  const show = () => { tbl.innerHTML = tblHtml(db, names[cur], {limit: 20}); };
  btnRow($('[data-k="tabs"]', box), names, 0, i => { cur = i; show(); });
  const exec = sql => {
    const tn = (sql.match(/(?:INTO|UPDATE|FROM)\s+(\w+)/i) || [])[1];
    try {
      const r = sqlRun(db, sql);
      say.innerHTML = '<span class="ok">放行：</span>' + esc(r.msg) + '。' + (/^\s*(UPDATE|DELETE)/i.test(sql) && !/WHERE/i.test(sql) ? '<b>没有 WHERE，所以是全部的行！</b>' : '');
    } catch (err) { say.innerHTML = '<span class="err">拦住了：</span>' + esc(err.message) + '。这条语句做的事全部撤销，表一点也没变。'; }
    if (tn && names.includes(tn)) { cur = names.indexOf(tn); $$('[data-k="tabs"] button', box).forEach((b, i) => b.classList.toggle('on', i === cur)); }
    show();
  };
  const tb = $('[data-k="tries"]', box);
  tb.innerHTML = tries.map((t, i) => '<button class="btn" data-i="' + i + '" style="text-align:left"><code>' + esc(t[0]) + '</code><br><small>' + t[1] + '</small></button>').join('');
  tb.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; ta.value = tries[+b.dataset.i][0]; exec(ta.value); });
  $('[data-x="run"]', box).addEventListener('click', () => exec(ta.value.trim()));
  ta.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); exec(ta.value.trim()); } });
  $('[data-x="reset"]', box).addEventListener('click', () => { db = islandDB(); show(); say.textContent = '恢复原样了。'; });
  show();
});

dev('#injFig', box => {
  const db = {T: {}};
  sqlRun(db, 'CREATE TABLE accounts (name TEXT PRIMARY KEY, pin TEXT)');
  db.T.accounts.rows = [['小格', '1234'], ['豆子', 'abcd'], ['舅舅', '9999']];
  const u = $('[data-k="u"]', box), p = $('[data-k="p"]', box), out = $('[data-k="out"]', box), say = $('.say', box);
  const bad = [
    ['正常登录', '小格', '1234'],
    ['口令错了', '小格', '0000'],
    ["名字里带 ' OR '1' = '1", "x' OR '1' = '1", "x' OR '1' = '1"],
    ["名字后面加 ' --", "小格' --", '随便写'],
    ['名字里本来就有引号', "O'Neil", '1234'],
  ];
  const run = () => {
    const sqlA = "SELECT name FROM accounts WHERE name = '" + u.value + "' AND pin = '" + p.value + "'";
    let ra, rb;
    try { const r = sqlRun(db, sqlA); ra = r.rows.length ? '<span class="err">登录成功：' + esc(r.rows.map(x => x[0]).join('、')) + '</span>' : '登录失败'; }
    catch (err) { ra = '<span class="err">程序出错：' + esc(err.message) + '</span>'; }
    const r2 = sqlRun(db, 'SELECT name FROM accounts WHERE name = ? AND pin = ?', [u.value, p.value]);
    rb = r2.rows.length ? '<span class="ok">登录成功：' + esc(r2.rows[0][0]) + '</span>' : '登录失败';
    out.innerHTML = '<div><h5>拼起来的程序</h5><pre class="code" style="white-space:pre-wrap">' + esc(sqlA) + '</pre><p>' + ra + '</p></div>' +
      '<div><h5>用问号的程序</h5><pre class="code" style="white-space:pre-wrap">SELECT name FROM accounts\nWHERE name = ? AND pin = ?\n参数：' + esc(JSON.stringify([u.value, p.value])) + '</pre><p>' + rb + '</p></div>';
    const legit = r2.rows.length > 0;
    say.innerHTML = /OR '1'/.test(u.value) ? "输入里的引号把字符串提前关上了，后面的 OR '1' = '1' 变成了 SQL 的一部分，条件永远是真：左边把所有账号都放进去了。右边只是去找一个名字真的叫这串字的人，找不到。" :
      /--/.test(u.value) ? '-- 在 SQL 里是注释，后面的“AND pin = ……”整段被当成注释扔掉了：左边不用口令就进了小格的账号。' :
      /'/.test(u.value) ? '名字里本来就有一个引号，左边的程序直接出错了（正常用户也会碰到）。右边照常工作：问号里的东西只是数据。' :
      legit ? '正常输入，两边都一样。' : '口令不对，两边都登录失败。';
  };
  const bb = $('[data-k="bad"]', box);
  bb.innerHTML = bad.map((b, i) => '<button class="btn" data-i="' + i + '">' + esc(b[0]) + '</button>').join('');
  bb.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; const x = bad[+b.dataset.i]; u.value = x[1]; p.value = x[2]; run(); });
  [u, p].forEach(x => x.addEventListener('input', run));
  run();
});
