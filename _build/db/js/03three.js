/* ---------- 第三部封面 · 一句 SQL 的旅程 ---------- */
dev('#tripFig', box => {
  const SQL = "SELECT p.name, g.day, d.x, d.y\n  FROM players p, games g, digs d\n WHERE p.id = g.player AND g.id = d.game\n   AND d.item = 3 AND p.name = '豆子' AND g.day <= 5";
  const ST = [
    ['分析', '记号和语法树',
`SELECT 后面：4 列  p.name  g.day  d.x  d.y
FROM 后面：3 张表  players 叫 p   games 叫 g   digs 叫 d
WHERE 后面：5 个用 AND 连起来的条件
  p.id = g.player      ← 连两张表
  g.id = d.game        ← 连两张表
  d.item = 3           ← 只管一张表
  p.name = '豆子'       ← 只管一张表
  g.day <= 5           ← 只管一张表
查系统目录：三张表都在，列名都对，类型能比`,
     '第一站和第一部第三章、《翻译》第一部一样：把一串字切成记号、搭成语法树，再查系统目录（第十章）确认表和列都在。到这里，数据库只知道“要什么”。'],
    ['照着定义翻译', '最笨的那棵树',
`π p.name, g.day, d.x, d.y
  σ 五个条件全都成立
    ×
      ×
        players p      5 行
        games g        3000 行
      digs d           6000 行

最下面的积：5 × 3000 × 6000 = 90,000,000 行`,
     'SQL 的定义就是“先做积、再筛、再挑列”。照着做，结果一定对，可是要先造出九千万行再一行一行地扔掉。第十八章：这棵树只是起点。'],
    ['改写', '等价变换以后',
`π p.name, g.day, d.x, d.y                     10
  ⋈ g.id = d.game                             10
    ⋈ p.id = g.player                         56
      π p.id, p.name                           1
        σ p.name = '豆子'                     1
          players p                            5
      π g.id, g.player, g.day                250
        σ g.day <= 5                         250
          games g                           3000
    π d.game, d.x, d.y                       773
      σ d.item = 3                           773
        digs d                              6000

右边是每个结点真正出来的行数，加起来 11,129 行`,
     '四条规矩：把筛选往下推到表上；“积 + 等号条件”合成连接；只留用得着的列；结果不会变（第十八章证明）。中间结果从九千万行降到一万一千行，还是同一个答案。'],
    ['估算', '统计信息和连接顺序',
`系统目录里的统计信息（第十九章）：
  players 5 行，name 有 5 种值       → σ name='豆子' 估 5/5 = 1 行
  games 3000 行，day 是 1—60        → σ day<=5 估 3000×5/60 = 250 行
  digs 6000 行，item 有 5 种值       → σ item=3 估 6000/5 = 1200 行（实际 773）
连接：|R⋈S| ≈ |R|·|S| / max(V(R,a), V(S,a))
  p ⋈ g   估 1×250/5 = 50          （实际 56）
  再 ⋈ d  估 50×1200/3000 = 20     （实际 10）
先连 p 和 g（都很小），最后再碰 digs`,
     '优化器不能每种做法都试一遍，只能用统计信息去猜每一步有多少行。猜得不准没关系，只要能分出谁大谁小。三张以上的表，连接顺序用动态规划挑（第十九章）。'],
    ['选算法', '执行计划',
`散列连接 g.id = d.game        建表：上一步的 56 行
  散列连接 p.id = g.player    建表：players 的 1 行
    筛选 name = '豆子'
      扫描 players
    筛选 day <= 5
      扫描 games              （day 没有索引，只能扫）
  筛选 item = 3
    扫描 digs`,
     '同一个“连接”有五种做法（第十六章），同一个“找”有扫全表和走索引两种（第二十章）。小的一边建散列表、大的一边来探，是这里最便宜的。数据库用 EXPLAIN 把这张计划给你看。'],
    ['执行', '一层叫一层',
`最上面的算子说“给我一行”，它向孩子要，孩子再向孩子要……
（第十七章的火山模型：每个算子只会 open、next、close）

p.name  g.day  d.x  d.y
豆子      1     4    3
豆子      1     7    9
豆子      1     9    9
豆子      1    10    3
豆子      1    12    8
豆子      2     3    9
豆子      3     0    7
豆子      3    15    5
豆子      5     1    2
豆子      5    13    7
10 行，和 SQLite 一样`,
     '最后一站才真正读页、算东西。前面五站都在“想”，想的时间通常不到一毫秒，换来的是少读几百倍的页。这一部就沿着这六站讲：先讲干活的算法（卷五），再讲怎样挑（卷六）。'],
  ];
  let i = -1;
  $('[data-k="sql"]', box).textContent = SQL;
  const draw = () => {
    $('[data-k="stops"]', box).innerHTML = ST.map((s, k) => '<span class="' + (k === i ? 'on' : k < i ? 'hit' : 'dim') + '" data-i="' + k + '">' + (k + 1) + ' ' + s[0] + '</span>').join('');
    $('[data-k="pos"]', box).textContent = i < 0 ? '还没出发' : '第 ' + (i + 1) + ' 站 / 共 ' + ST.length + ' 站：' + ST[i][1];
    $('[data-k="out"]', box).textContent = i < 0 ? '（点“下一站”）' : ST[i][2];
    $('.say', box).innerHTML = i < 0 ? '一句 SQL 只说了要什么。数据库要先想清楚怎么做，再动手。' : ST[i][3];
  };
  box.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'), s = e.target.closest('[data-i]');
    if (b) i = b.dataset.x === 'next' ? Math.min(ST.length - 1, i + 1) : Math.max(-1, i - 1);
    else if (s) i = +s.dataset.i; else return;
    draw();
  });
  draw();
});
