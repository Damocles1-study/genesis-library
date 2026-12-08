/* ---------- 第四章 · 分组、连接和子查询 ---------- */
dev('#groupFig', box => {
  const db = islandDB();
  const Q = [
    ['每个人几样东西', 'SELECT player, COUNT(*) AS 样数, SUM(qty) AS 个数\nFROM inv\nGROUP BY player'],
    ['平均分超过 12 的人', 'SELECT player, AVG(score) AS 平均\nFROM games\nGROUP BY player\nHAVING AVG(score) > 12'],
    ['第 3 天起打了 2 局以上的人', 'SELECT player, COUNT(*) AS 局数\nFROM games\nWHERE day >= 3\nGROUP BY player\nHAVING COUNT(*) >= 2'],
    ['每种东西全岛一共几个', 'SELECT item, COUNT(*) AS 几个人有, SUM(qty) AS 一共\nFROM inv\nGROUP BY item\nHAVING SUM(qty) >= 10'],
  ];
  const view = $('[data-k="view"]', box), say = $('.say', box), stepsBox = $('[data-k="steps"]', box);
  let tr = [], qi = 0;
  const NAME = {from: 'FROM：拿出所有行', where: 'WHERE：筛行', group: 'GROUP BY：分堆', having: 'HAVING：筛堆', out: 'SELECT：每堆一行'};
  const show = s => {
    const st = tr[s], short = st.cols ? st.cols.map(c => c.split('.').pop()) : null;
    const gIdx = tr.findIndex(t => t.k === 'group'), gcol = Q[qi][1].match(/GROUP BY (\w+)/)[1];
    if (st.k === 'from' || st.k === 'where') {
      view.innerHTML = tableHtml(short, st.rows, {caption: st.rows.length + ' 行', limit: 20});
      say.innerHTML = st.k === 'from' ? '先把 FROM 里的表整个拿出来，一共 ' + st.rows.length + ' 行。' : 'WHERE 在分堆之前一行一行地筛，剩下 ' + st.rows.length + ' 行。';
    } else if (st.k === 'group' || st.k === 'having') {
      const g = tr[gIdx], kept = st.k === 'having' ? st.kept : null, gi = short.indexOf(gcol), cs = tr[gIdx].cols.map(c => c.split('.').pop());
      view.innerHTML = '<div class="dbts">' + g.groups.map((rows, i) => '<div style="' + (kept && !kept[i] ? 'opacity:.3' : '') + '">' + tableHtml(cs, rows, {caption: gcol + ' = ' + rows[0][cs.indexOf(gcol)] + (kept ? (kept[i] ? ' · 留下' : ' · 扔掉') : ''), cell: (v, c) => c === gcol ? 'hi' : ''}) + '</div>').join('') + '</div>';
      say.innerHTML = st.k === 'group' ? '按 ' + gcol + ' 分成 ' + g.groups.length + ' 堆，' + gcol + ' 一样的行在同一堆。' : 'HAVING 在分堆以后一堆一堆地筛：留下 ' + st.keep + ' 堆，扔掉 ' + (g.groups.length - st.keep) + ' 堆（变淡的）。';
    } else {
      view.innerHTML = tableHtml(st.cols, st.rows, {caption: '结果 · ' + st.rows.length + ' 行', hi: () => 'hi'});
      say.innerHTML = '每一堆变成结果里的一行：' + st.cols.join('、') + '。聚合函数在每一堆里各算一次。';
    }
  };
  const load = i => {
    qi = i; tr = [];
    $('[data-k="sql"]', box).textContent = Q[i][1];
    sqlSelect(db, SqlParser(Q[i][1])[1], null, tr);
    stepsBox.innerHTML = ''; btnRow(stepsBox, tr.map((t, j) => (j + 1) + ' ' + NAME[t.k]), 0, show);
    show(0);
  };
  btnRow($('[data-k="qs"]', box), Q.map(q => q[0]), 0, load);
  load(0);
});

dev('#nullFig', box => {
  const V = ['真', '不知道', '假'];          // 0 真 1 不知道 2 假
  const AND = (a, b) => a === 2 || b === 2 ? 2 : a === 1 || b === 1 ? 1 : 0;
  const OR = (a, b) => a === 0 || b === 0 ? 0 : a === 1 || b === 1 ? 1 : 2;
  const NOT = a => 2 - a;
  const col = v => ['var(--grn)', 'var(--gold)', 'var(--red)'][v];
  let A = 0, B = 1;
  const ab = $('[data-k="ab"]', box);
  ab.innerHTML = '<span>A：</span><span data-k="a" class="row"></span><span>B：</span><span data-k="b" class="row"></span>';
  const tbl = (name, f) => '<div><h5>' + name + '</h5><table class="dbt"><tr><th>A \\ B</th>' + V.map(v => '<th>' + v + '</th>').join('') + '</tr>' +
    V.map((_, a) => '<tr><th>' + V[a] + '</th>' + V.map((__, b) => '<td' + (a === A && b === B ? ' class="hi"' : '') + ' style="color:' + col(f(a, b)) + ';font-weight:700">' + V[f(a, b)] + '</td>').join('') + '</tr>').join('') + '</table></div>';
  const draw = () => {
    $('[data-k="tt"]', box).innerHTML = tbl('A 并且 B（AND）', AND) + tbl('A 或者 B（OR）', OR);
    $('.say', box).innerHTML = 'A = <b>' + V[A] + '</b>，B = <b>' + V[B] + '</b>：A 并且 B = <b style="color:' + col(AND(A, B)) + '">' + V[AND(A, B)] + '</b>；A 或者 B = <b style="color:' + col(OR(A, B)) + '">' + V[OR(A, B)] + '</b>；不是 A = <b style="color:' + col(NOT(A)) + '">' + V[NOT(A)] + '</b>。';
  };
  btnRow($('[data-k="a"]', ab), V, A, i => { A = i; draw(); });
  btnRow($('[data-k="b"]', ab), V, B, i => { B = i; draw(); });
  draw();
  const Q = [
    ['NULL = 1', 1, '不知道的数和 1 比，不知道。'],
    ['NULL = NULL', 1, '两个不知道的数，一样吗？不知道。'],
    ['NULL IS NULL', 0, 'IS NULL 是专门问“是不是空”的，答案只有真和假。'],
    ['1 = 1 OR NULL = 1', 0, '真 或者 不知道 = 真。'],
    ['1 = 2 AND NULL = 1', 2, '假 并且 不知道 = 假。'],
    ['NOT (NULL = 1)', 1, '不是“不知道”，还是不知道。'],
    ['2 IN (1, NULL)', 1, '等于 2 = 1 OR 2 = NULL，也就是 假 或者 不知道 = 不知道。'],
    ['1 IN (1, NULL)', 0, '1 = 1 已经是真，后面不用看了。'],
  ];
  const qz = $('[data-k="quiz"]', box);
  qz.innerHTML = Q.map((q, i) => '<div class="row" data-i="' + i + '" style="margin:6px 0"><code style="min-width:11em">' + esc(q[0]) + '</code>' + V.map((v, j) => '<button class="btn" data-j="' + j + '">' + v + '</button>').join('') + '<span class="dim" style="font-size:13.5px"></span></div>').join('');
  qz.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return; const r = b.closest('[data-i]'), q = Q[+r.dataset.i], j = +b.dataset.j;
    $$('button', r).forEach(x => x.classList.toggle('on', x === b));
    $('span.dim', r).innerHTML = (j === q[1] ? '<span class="ok">对。</span>' : '<span class="err">是“' + V[q[1]] + '”。</span>') + q[2];
  });
});
