/* ---------- 第十八章 · 等价变换 ---------- */
dev('#pushFig', box => {
  const R = ['照着定义', '① 拆开', '② 往下推', '③ 变连接', '④ 少拿列'];
  const T = [
`π p.name, g.day, d.x, d.y                          10
  σ 五个条件用 AND 连着                          10
    ×                                    90,000,000
      ×                                      15,000
        players p                                 5
        games g                               3,000
      digs d                                  6,000`,
`π p.name, g.day, d.x, d.y                          10
  σ g.day <= 5                                   10
    σ p.name = '豆子'                          180
      σ d.item = 3                              773
        σ g.id = d.game                       6,000
          σ p.id = g.player              18,000,000
            ×                            90,000,000
              ×                              15,000
                players p                         5
                games g                       3,000
              digs d                          6,000`,
`π p.name, g.day, d.x, d.y                          10
  σ p.id = g.player AND g.id = d.game            10
    ×                                       193,250
      ×                                         250
        σ p.name = '豆子'                       1
          players p                               5
        σ g.day <= 5                            250
          games g                             3,000
      σ d.item = 3                              773
        digs d                                6,000`,
`π p.name, g.day, d.x, d.y                          10
  ⋈ g.id = d.game                                10
    ⋈ p.id = g.player                            56
      σ p.name = '豆子'                         1
        players p                                 5
      σ g.day <= 5                              250
        games g                               3,000
    σ d.item = 3                                773
      digs d                                  6,000`,
`π p.name, g.day, d.x, d.y                          10
  ⋈ g.id = d.game                                10
    ⋈ p.id = g.player                            56
      π p.id, p.name                              1
        σ p.name = '豆子'                       1
          players p                               5
      π g.id, g.player, g.day                   250
        σ g.day <= 5                            250
          games g                             3,000
    π d.game, d.x, d.y                          773
      σ d.item = 3                              773
        digs d                                6,000`];
  const ROWS = [90024025, 108030978, 203549, 10105, 11129];
  const CELLS = [180020, 180020, 7369, 5623, 3351];
  const SAY = [
    '照着 SQL 的定义：先做积，九千万行，再一行一行筛。右边的数是每个结点真正出来的行数。',
    '把 AND 连着的五个条件拆成五个σ，一个叠一个。中间行数反而变多了（每个σ都要交出一批），可现在它们能分开挪了。',
    '只管一张表的三个条件挪到各自的表上。积的两边变成 1 行和 250 行，再乘 773 行，中间一共二十万行。',
    '积上面的 p.id = g.player 和积合成一个连接，g.id = d.game 也是。不再造积：1 行的豆子配上 56 局，再配上 10 条挖矿记录。',
    '每张表的正上方只留上面用得着的列。行数不变（π结点自己也交出几行，所以总数多了一点），可是交给连接的数据从 5623 格降到 3351 格（行数 × 列数）。主线第 18 步做的就是这四条，结果和 SQLite 一样。'];
  let k = 0;
  const draw = () => {
    $('[data-k="tree"]', box).textContent = T[k];
    kv($('[data-k="kv"]', box), [['中间一共产生', ROWS[k].toLocaleString() + ' 行'], ['交给积或连接的数据', CELLS[k].toLocaleString() + ' 格'], ['结果', '10 行']]);
    $('.say', box).innerHTML = SAY[k];
  };
  btnRow($('[data-k="r"]', box), R, 0, i => { k = i; draw(); });
  draw();
});

dev('#eqFig', box => {
  const Q = [
    ['σ<sub>a=1 ∧ b=2</sub>(R)', 'σ<sub>a=1</sub>(σ<sub>b=2</sub>(R))', 1, '一行要两个条件都满足；先筛一个再筛另一个，留下的是同样的行。'],
    ['R ⋈ S', 'S ⋈ R', 1, '配对不分先后，只是列的顺序不同。'],
    ['σ<sub>R.x=1</sub>(R ⋈ S)', 'σ<sub>R.x=1</sub>(R) ⋈ S', 1, '条件只管 R，先筛 R 再配对，答案一样：这就是选择下推。'],
    ['π<sub>name</sub>(σ<sub>day≤5</sub>(R))', 'σ<sub>day≤5</sub>(π<sub>name</sub>(R))', 0, '右边先只留 name，day 已经没了，没法再筛。'],
    ['σ<sub>a=1</sub>(R × S)，a 是 R 的列', 'σ<sub>a=1</sub>(R) × S', 1, '积也一样，只管一边的条件可以推到那一边。'],
    ['σ<sub>c</sub>(R ∪ S)', 'σ<sub>c</sub>(R) ∪ σ<sub>c</sub>(S)', 1, '并起来再筛，等于各自筛完再并。'],
    ['σ<sub>c</sub>(R − S)', 'σ<sub>c</sub>(R) − S', 1, 'S 里的行反正要被减掉，筛不筛 S 都一样。'],
    ['π<sub>A</sub>(R − S)', 'π<sub>A</sub>(R) − π<sub>A</sub>(S)', 0, '反例：R = {(1, a)}，S = {(1, b)}，左边是 {1}，右边是空的。'],
    ['σ<sub>S.y=1</sub>(R ⟕ S)', 'R ⟕ σ<sub>S.y=1</sub>(S)', 0, '左边会扔掉 S 那边补了 NULL 的行；右边会保留 R 的每一行。'],
    ['(R ⋈ S) ⋈ T', 'R ⋈ (S ⋈ T)', 1, '内连接可以结合，这是能换连接顺序的依据（条件要放在用得着的那一层）。'],
  ];
  const ans = {};
  const draw = () => {
    $('[data-k="qs"]', box).innerHTML = Q.map((q, i) => {
      const a = ans[i];
      return '<div class="chipline" style="align-items:center"><span class="dim">' + (i + 1) + (i >= 5 ? ' · 二' : '') + '</span><span>' + q[0] + '</span><span class="dim">和</span><span>' + q[1] + '</span>' +
        '<button class="btn' + (a === 1 ? ' on' : '') + '" data-q="' + i + '" data-v="1">一样</button><button class="btn' + (a === 0 ? ' on' : '') + '" data-q="' + i + '" data-v="0">不一样</button>' +
        (a === undefined ? '' : '<span class="' + (a === q[2] ? 'hit' : 'miss') + '">' + (a === q[2] ? '对' : '不对') + '：' + q[3] + '</span>') + '</div>';
    }).join('');
    const done = Object.keys(ans).length, ok = Object.entries(ans).filter(([i, v]) => Q[i][2] === v).length;
    kv($('[data-k="kv"]', box), [['做了', done + ' / ' + Q.length], ['做对', ok]]);
  };
  box.addEventListener('click', e => { const b = e.target.closest('[data-q]'); if (!b) return; ans[+b.dataset.q] = +b.dataset.v; draw(); });
  draw();
});
