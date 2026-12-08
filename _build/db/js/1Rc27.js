/* ---------- 尾声 · 方格岛的存档服务器 ---------- */
dev('#srvFig', box => {
  const WHO = ['小格', '豆子'], PID = [1, 2];
  const EX = i => [
    ['看木头', 'SELECT player, qty FROM inv WHERE item = 1'],
    ['给对方 5 块', 'BEGIN; UPDATE inv SET qty = qty - 5 WHERE player = ' + PID[i] + ' AND item = 1; UPDATE inv SET qty = qty + 5 WHERE player = ' + PID[1 - i] + ' AND item = 1; COMMIT'],
    ['BEGIN 后先读', 'BEGIN; SELECT player, qty FROM inv WHERE item = 1'],
    ['改自己的木头', 'UPDATE inv SET qty = qty + 1 WHERE player = ' + PID[i] + ' AND item = 1'],
    ['扣自己 5 块', 'UPDATE inv SET qty = qty - 5 WHERE player = ' + PID[i] + ' AND item = 1'],
    ['COMMIT', 'COMMIT'], ['ROLLBACK', 'ROLLBACK']];
  let db, locks, log, C, txid, lines, msg;
  const reset = () => { db = islandDB(); locks = {}; log = []; txid = 0; lines = ['服务器开好了。']; C = WHO.map(n => ({name: n, tx: null, pending: null, wait: null, out: []})); msg = ''; };
  const copyT = t => Object.assign({}, t, {rows: t.rows.map(r => r.slice())});
  const needs = sql => {
    const m = {}, add = (t, md) => { if (db.T[t] && !db.T[t].view) m[t] = m[t] === 'X' ? 'X' : md; };
    const re = /\b(?:FROM|JOIN)\s+([A-Za-z_]\w*)/gi; let x; while ((x = re.exec(sql))) add(x[1], 'S');
    const w = /^\s*(?:INSERT\s+INTO|UPDATE|DELETE\s+FROM)\s+([A-Za-z_]\w*)/i.exec(sql);
    if (w && db.T[w[1]]) {
      const t = w[1]; add(t, 'X');
      db.T[t].fks.forEach(f => add(f[1], 'S'));
      Object.values(db.T).forEach(u => { if (!u.view && u.name !== t && u.fks.some(f => f[1] === t)) add(u.name, 'X'); });
    }
    return m;
  };
  const blocker = (ci, m) => {
    for (const [t, md] of Object.entries(m)) for (const [h, hm] of Object.entries(locks[t] || {})) if (+h !== ci && (md === 'X' || hm === 'X')) return [+h, t];
    return null;
  };
  const release = ci => Object.values(locks).forEach(h => delete h[ci]);
  const sayTo = (ci, s) => { C[ci].out.push(s); if (C[ci].out.length > 14) C[ci].out = C[ci].out.slice(-14); };
  const endTx = (ci, ok) => {
    const c = C[ci], tx = c.tx;
    if (ok) {
      Object.entries(tx.mode).forEach(([t, md]) => { if (md === 'X') db.T[t] = tx.ws.T[t]; });
      if (tx.stmts.length) { log.push({who: c.name, id: tx.id, stmts: tx.stmts}); lines.push('事务 ' + tx.id + '（' + c.name + '）提交：写进日志并刷盘，再回答“提交了”。'); }
    }
    release(ci); c.tx = null;
    const o = 1 - ci;
    if (C[o].pending && C[o].wait === ci) { const p = C[o].pending; C[o].pending = null; C[o].wait = null; sayTo(o, '<span class="dim">（' + c.name + ' 放了锁，接着做）</span>'); batch(o, p); }
  };
  const newTx = ci => ({id: ++txid, ws: {T: {}}, mode: {}, stmts: [], auto: false});
  const one = (ci, sql) => {
    const c = C[ci], w = sql.split(/\s+/)[0].toUpperCase();
    if (w === 'BEGIN') { if (c.tx) { sayTo(ci, '已经在事务里了'); return 'ok'; } c.tx = newTx(ci); sayTo(ci, '开始了（事务 ' + c.tx.id + '）'); return 'ok'; }
    if (w === 'COMMIT' || w === 'ROLLBACK') { if (!c.tx) { sayTo(ci, '没有在进行的事务'); return 'ok'; } const id = c.tx.id; endTx(ci, w === 'COMMIT'); sayTo(ci, w === 'COMMIT' ? '提交了' : '撤销了（事务 ' + id + '）'); return 'ok'; }
    const auto = !c.tx; if (auto) { c.tx = newTx(ci); c.tx.auto = true; }
    const m = needs(sql), b = blocker(ci, m);
    if (b) {
      const [h, t] = b;
      if (auto) { txid--; c.tx = null; }
      if (C[h].wait === ci) {
        sayTo(ci, '<span class="bad">错误：和' + C[h].name + '互相等“' + t + '”的锁（死锁），这个事务撤销了，请重来</span>');
        lines.push(c.name + '和' + C[h].name + '互相等，撤销后来的' + c.name + '。（真服务器里是等 1 秒超时）');
        if (c.tx) endTx(ci, false);
        return 'abort';
      }
      c.wait = h; sayTo(ci, '<span class="dim">等待……“' + t + '”被' + C[h].name + '锁着（' + (locks[t][h]) + ' 锁）</span>');
      return 'wait';
    }
    const tx = c.tx;
    Object.entries(m).forEach(([t, md]) => {
      if (!tx.mode[t]) tx.ws.T[t] = copyT(db.T[t]);
      if (tx.mode[t] !== 'X') tx.mode[t] = md;
      (locks[t] = locks[t] || {})[ci] = tx.mode[t];
    });
    Object.keys(db.T).forEach(n => { if (!tx.mode[n]) tx.ws.T[n] = db.T[n]; });
    try {
      const r = sqlRun(tx.ws, sql);
      if (r.cols) sayTo(ci, esc(r.cols.join('\t')) + '\n' + r.rows.slice(0, 8).map(x => x.map(v => v === null ? 'NULL' : esc(String(v))).join('\t')).join('\n') + (r.rows.length > 8 ? '\n……共 ' + r.rows.length + ' 行' : ''));
      else { sayTo(ci, esc(r.msg)); tx.stmts.push(sql); }
      if (auto) endTx(ci, true);
      return 'ok';
    } catch (err) {
      sayTo(ci, '<span class="bad">错误：' + esc(err.message || String(err)) + (tx.auto ? '' : '；这个事务撤销了') + '</span>');
      endTx(ci, false);
      return 'abort';
    }
  };
  const batch = (ci, stmts) => {
    for (let i = 0; i < stmts.length; i++) {
      const r = one(ci, stmts[i]);
      if (r === 'wait') { C[ci].pending = stmts.slice(i); return; }
      if (r === 'abort') return;
    }
  };
  const wood = () => { try { return sqlRun(db, 'SELECT SUM(qty) FROM inv WHERE item = 1').rows[0][0]; } catch (e) { return '?'; } };
  const cli = $('[data-k="cli"]', box);
  cli.innerHTML = WHO.map((n, i) => '<div data-who="' + i + '"><b>' + n + '的窗口</b><textarea class="sql" rows="3" spellcheck="false"></textarea>' +
    '<div class="row"><button class="btn pri" data-a="send">发送</button></div><div class="row">' + EX(i).map((e, j) => '<button class="btn" data-a="ex" data-j="' + j + '">' + e[0] + '</button>').join('') + '</div><pre class="out" data-k="o"></pre></div>').join('');
  const draw = () => {
    C.forEach((c, i) => {
      const p = $('[data-who="' + i + '"] pre', cli);
      p.innerHTML = (c.tx ? '<span class="hi">在事务 ' + c.tx.id + ' 里</span>' : '<span class="dim">不在事务里</span>') + (c.pending ? '　<span class="bad">等' + C[c.wait].name + '</span>' : '') + '\n' + (c.out.length ? c.out.join('\n') : '（还没发过）');
      p.scrollTop = p.scrollHeight;
    });
    const lk = Object.entries(locks).filter(([t, h]) => Object.keys(h).length).map(([t, h]) => ' ' + t + '：' + Object.entries(h).map(([u, m]) => WHO[u] + ' ' + m).join('，'));
    $('[data-k="srv"]', box).innerHTML = '服务器\n锁\n' + (lk.length ? lk.join('\n') : ' （没有）') + '\n\n日志（ku_data/save.log，一行一个已提交的事务）\n' +
      (log.length ? log.slice(-6).map(e => ' #' + e.id + ' ' + e.who + '：' + e.stmts.map(esc).join('; ')).join('\n') : ' （空）') + '\n\n刚才\n ' + esc(lines[lines.length - 1]);
    kv($('[data-k="kv"]', box), [['木头一共（已提交的）', wood()], ['日志里的事务', log.length + ' 个']]);
    $('.say', box).textContent = msg;
  };
  cli.addEventListener('click', e => {
    const b = e.target.closest('button[data-a]'); if (!b) return;
    const ci = +b.closest('[data-who]').dataset.who, ta = $('[data-who="' + ci + '"] textarea', cli);
    if (b.dataset.a === 'ex') ta.value = EX(ci)[+b.dataset.j][1];
    if (C[ci].pending) { msg = C[ci].name + '还在等' + C[C[ci].wait].name + '放锁，先让' + C[C[ci].wait].name + '提交或撤销。'; draw(); return; }
    const stmts = ta.value.split(';').map(s => s.trim()).filter(Boolean);
    if (!stmts.length) return;
    sayTo(ci, '<span class="dim">&gt; ' + esc(stmts.join('; ')) + '</span>');
    msg = ''; batch(ci, stmts); draw();
  });
  box.addEventListener('click', e => {
    const b = e.target.closest('button[data-x]'); if (!b || !box.contains(b)) return;
    if (b.dataset.x === 'reset') reset();
    else {
      const lost = C.filter(c => c.tx).map(c => c.name + '的事务 ' + c.tx.id);
      db = islandDB(); locks = {};
      log.forEach(en => en.stmts.forEach(s => sqlRun(db, s)));
      C.forEach(c => { c.tx = null; c.pending = null; c.wait = null; c.out.push('<span class="bad">（连接断了：服务器断电）</span>'); });
      lines.push('断电重启：从日志重放了 ' + log.length + ' 个已提交的事务' + (lost.length ? '；没提交的（' + lost.join('、') + '）没了' : '') + '。');
      msg = lines[lines.length - 1];
    }
    draw();
  });
  reset(); draw();
});

dev('#saveTripFig', box => {
  const ST = [
    ['发出去', '游戏把这句 SQL 通过网络发给存档服务器，服务器为这个连接开一个会话。', ['c27']],
    ['读懂它', '词法分析切成记号，语法分析建成语法树（就是《翻译》第一部做的事）。', ['c3']],
    ['查目录', '系统目录里查到 inv 有哪些列、主键是 (player, item)、有一条 qty &gt; 0 的检查约束。', ['c10', 'c1']],
    ['挑路', 'WHERE 正好给出了整个主键，优化器挑“走主键索引”，不扫全表。', ['c18', 'c19', 'c20']],
    ['哪一片', '如果按玩家分了片，player = 1 落在哪一台，就把语句送到哪一台。', ['c26']],
    ['加锁', '先拿 inv 这一行（或这张表）的排他锁；别人正在改就等，互相等就撤销一个。', ['c22']],
    ['执行器', '更新算子向下面的索引扫描要一行，拿到一行改一行。', ['c17']],
    ['走索引', 'B+ 树从根走到叶子，三四层就找到 (1, 1) 这一行在哪一页的哪个槽。', ['c11']],
    ['找页', '那一页在缓冲池里吗？不在就从磁盘读进来，钉住它。', ['c9', 'c8']],
    ['新版本', '多版本的数据库不覆盖旧值，而是添一个新版本，正在读的人照旧看旧的。', ['c23']],
    ['查约束', '新的 qty 还大于 0，检查约束通过。', ['c5']],
    ['写日志', '先写一条日志“谁把 (1, 1) 的 qty 从 12 改成 13”，再改缓冲池里的页，页号记成这条日志的号，页变成脏页。', ['c24']],
    ['提交', '日志刷到磁盘（和别的事务一起成组刷），再发给从机，过半数收到了才算数。', ['c24', 'c25']],
    ['回答', '放锁，回答“存好了”。脏页过一阵子才写回磁盘，检查点往前推。', ['c22', 'c27']]
  ];
  let i = 0;
  const lab = id => { const t = TOC.find(x => x.id === id); return t ? t.n + ' · ' + t.t : id; };
  const draw = () => {
    $('[data-k="list"]', box).innerHTML = ST.map((s, j) => '<span data-i="' + j + '" class="' + (j === i ? 'on' : j < i ? 'hit' : '') + '">' + (j + 1) + ' ' + s[0] + '</span>').join('');
    kv($('[data-k="kv"]', box), [['第 ' + (i + 1) + ' 站', ST[i][0]], ['在哪几章', ST[i][2].map(id => '<a data-c="' + id + '" href="' + href(id) + '">' + lab(id) + '</a>').join('　')]]);
    $('.say', box).innerHTML = ST[i][1];
  };
  box.addEventListener('click', e => {
    const s = e.target.closest('[data-k="list"] span[data-i]'), b = e.target.closest('button[data-x]');
    if (s && box.contains(s)) i = +s.dataset.i;
    else if (b && box.contains(b)) i = b.dataset.x === 'next' ? Math.min(ST.length - 1, i + 1) : Math.max(0, i - 1);
    else return;
    draw();
  });
  draw();
});
