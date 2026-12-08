/* ---------- 第二部封面 · 找一行，要读几页 ---------- */
dev('#storeFig', box => {
  let q = 0, N = 1e6;
  const RPP = 100, FAN = 500;
  const lg = (x, b) => Math.log(x) / Math.log(b);
  const height = n => Math.max(1, Math.ceil(lg(Math.max(2, n / RPP), FAN))) + 1;   // 叶子放行号，再往上是内部结点
  const Q = ['找一行（WHERE id = 42）', '找 1% 的行（WHERE score BETWEEN …）', '把一列加起来（SUM(score)）'];
  const ways = [
    ['堆文件，不建索引', ''],
    ['B+ 树索引', 't'],
    ['散列索引', 'g'],
    ['LSM 树', ''],
    ['列存储', 't'],
  ];
  const cost = (w, n) => {
    const pages = Math.ceil(n / RPP), m = Math.ceil(n / 100), lv = Math.max(1, Math.ceil(lg(Math.max(2, n / 4e4), 10)) + 1);
    if (q === 0) return [pages, height(n) + 1, 1 + 1, lv * 0.01 + 1, Math.ceil(n * 8 / 8192 / 8) + 1][w];
    if (q === 1) return [pages, height(n) + Math.ceil(m / 200) + Math.min(m, pages), pages, lv + Math.ceil(m / RPP), Math.ceil(n / 8192 * 2)][w];
    return [pages, pages, pages, Math.ceil(pages * 1.1), Math.ceil(n / 8192)][w];
  };
  const fmt = v => v < 10 ? (Math.round(v * 10) / 10).toString() : Math.round(v).toLocaleString();
  const draw = () => {
    const vals = ways.map((w, i) => cost(i, N)), mx = Math.max(...vals);
    $('[data-k="bars"]', box).innerHTML = ways.map((w, i) => '<div><span>' + w[0] + '</span><i class="' + w[1] + '" style="width:' + Math.max(0.4, Math.log10(vals[i] + 1) / Math.log10(mx + 1) * 100) + '%"></i><b>' + fmt(vals[i]) + '</b></div>').join('');
    const say = [
      '找一行：没有索引就只能把 ' + fmt(cost(0, N)) + ' 页全读一遍；B+ 树只读树高那么几页再加一页；散列先算出在哪一桶，一两页；LSM 树要挨层看，但布隆过滤器把大部分不可能的层挡掉了；列存储要把 id 这一列扫一遍。',
      '找 1% 的行：B+ 树沿着叶子往右走，可是每找到一个行号都要回堆文件取一页，行散在各处时差不多每行一页；散列不认识“范围”，只能全读；列存储只读用到的两列，又压得小，反而最省。',
      '把一列加起来：前四种都得把整张表读一遍，因为每一页里五列挤在一起；列存储只读 score 那一列，还压缩过，少读几十倍。这就是报表数据库都按列存的原因。',
    ][q];
    $('.say', box).innerHTML = say + ' 横条按对数画，长一点就是多好几倍。';
  };
  btnRow($('[data-k="q"]', box), Q, 0, i => { q = i; draw(); });
  slider('storeN', v => { N = Math.pow(10, v); return (v < 8 ? N.toLocaleString() : ['一亿', '十亿', '一百亿'][v - 8]) + ' 行'; }, () => draw());
});
