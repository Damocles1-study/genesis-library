/* ---------- 第十四章 · 列存储 ---------- */
dev('#rowcolFig', box => {
  const COLS = ['id', 'player', 'day', 'score', 'steps'], ZH = ['局号', '玩家', '天', '得分', '步数'];
  const ROWS = ISLE_GAMES.map(r => r.slice()), NEW = [13, 2, 7, 16, 42];
  const PG = 10, N = ROWS.length;
  let lay = 0, q = 0;
  const Q = [
    {t: '第 7 局的全部', need: (r, c) => r === 6, rows: [6]},
    {t: '所有局的平均分', need: (r, c) => c === 3},
    {t: '第 3 到 4 天的总分', need: (r, c) => c === 2 || (c === 3 && ROWS[r][2] >= 3 && ROWS[r][2] <= 4), rows: ROWS.map((x, i) => x[2] >= 3 && x[2] <= 4 ? i : -1).filter(i => i >= 0)},
    {t: '新加一局', need: () => false, add: true}
  ];
  const answer = () => {
    if (q === 0) return '第 7 局：' + COLS.map((c, j) => ZH[j] + ' ' + ROWS[6][j]).join('，');
    if (q === 1) return '平均分 = ' + ROWS.reduce((s, r) => s + r[3], 0) + ' ÷ ' + N + ' ≈ ' + (ROWS.reduce((s, r) => s + r[3], 0) / N).toFixed(2);
    if (q === 2) return '第 3 到 4 天的总分 = ' + Q[2].rows.map(i => ROWS[i][3]).join(' + ') + ' = ' + Q[2].rows.reduce((s, i) => s + ROWS[i][3], 0);
    return '新的一局：' + NEW.join('，');
  };
  const cell = (r, c, cls) => '<i class="c' + c + (cls ? ' ' + cls : '') + '" title="第 ' + (r + 1) + ' 局的' + ZH[c] + '">' + (r < N ? ROWS[r][c] : NEW[c]) + '</i>';
  const draw = () => {
    const qq = Q[q];
    $('[data-k="tbl"]', box).innerHTML = '<div class="scroll-x">' + tableHtml(ZH, ROWS, {hi: (r, i) => (qq.rows || []).includes(i) ? 'hi' : ''}) + '</div>';
    let h = '<div class="diskv">', touched = 0;
    if (lay === 0) {                               // 按行存：一个文件，一页两行
      const cells = [];
      for (let r = 0; r < N; r++) for (let c = 0; c < 5; c++) cells.push([r, c]);
      if (qq.add) for (let c = 0; c < 5; c++) cells.push([N, c]);
      h += '<div class="file"><b>表文件</b>';
      for (let p = 0; p * PG < cells.length; p++) {
        const part = cells.slice(p * PG, p * PG + PG);
        const t = part.some(([r, c]) => r < N && qq.need(r, c)) || part.some(([r]) => r >= N) || (q === 1 || q === 2);
        if (t) touched++;
        h += '<span class="pg' + (t ? ' touch' : '') + '">' + part.map(([r, c]) => cell(r, c, r >= N ? 'add' : qq.need(r, c) ? 'need' : '')).join('') + (part.length < PG ? '<i class="no">·</i>'.repeat(PG - part.length) : '') + '</span>';
      }
      h += '</div>';
    } else {                                       // 按列存：一列一个文件
      for (let c = 0; c < 5; c++) {
        const cells = [];
        for (let r = 0; r < N; r++) cells.push(r);
        if (qq.add) cells.push(N);
        h += '<div class="file"><b>' + ZH[c] + '</b>';
        for (let p = 0; p * PG < cells.length; p++) {
          const part = cells.slice(p * PG, p * PG + PG);
          const t = part.some(r => r >= N || qq.need(r, c));
          if (t) touched++;
          h += '<span class="pg' + (t ? ' touch' : '') + '">' + part.map(r => cell(r, c, r >= N ? 'add' : qq.need(r, c) ? 'need' : '')).join('') + (part.length < PG ? '<i class="no">·</i>'.repeat(PG - part.length) : '') + '</span>';
        }
        h += '</div>';
      }
    }
    h += '</div>';
    $('[data-k="disk"]', box).innerHTML = h;
    const needN = qq.add ? 5 : ROWS.reduce((s, r, i) => s + COLS.filter((c, j) => qq.need(i, j)).length, 0);
    kv($('[data-k="kv"]', box), [['存法', lay ? '按列存（每列一个文件）' : '按行存（一页两局）'], ['真正要用的值', needN + ' 个'], [qq.add ? '要改的页' : '要读的页', touched + ' 页'], ['搬进内存的值', touched * PG + ' 格']]);
    const why = [
      ['第 7 局的五个值挨在一起，正好在一页里。', '五个值分在五个文件里，每个文件都要读一页。'],
      ['要看每一行的得分，可得分和别的列混在一起，只好每一页都读。', '得分自己一个文件，只读它的两页。'],
      ['先要看每一局是第几天，所以每一页都得读。', '读“天”这一列的两页，找出第 5—8 局，再到“得分”里只读一页。'],
      ['新的一局整行写进一页。', '五列各自的文件末尾都要添一个值，改五页（真的列存还要重新压缩）。']
    ][q][lay];
    $('.say', box).innerHTML = answer() + '。<br>' + why;
  };
  btnRow($('[data-k="lay"]', box), ['按行存', '按列存'], 0, i => { lay = i; draw(); });
  btnRow($('[data-k="q"]', box), Q.map(x => x.t), 0, i => { q = i; draw(); });
  draw();
});

dev('#encFig', box => {
  const R = rng(14);
  const BIG = [10001, 20017, 30042, 40005, 50300];
  const PRE = [
    ['局号（200 个）', Array.from({length: 200}, (_, i) => 1001 + i)],
    ['天（排好序，300 个）', Array.from({length: 300}, (_, i) => 1 + Math.floor(i / 50))],
    ['玩家（号码很大，300 个）', Array.from({length: 300}, () => BIG[Math.floor(R() * 5)])],
    ['得分（乱的，300 个）', Array.from({length: 300}, () => Math.floor(R() * 101))],
    ['全一样（50 个）', new Array(50).fill(5)]
  ];
  const bitsFor = n => Math.max(1, n.toString(2).length);
  const rle = v => { const o = []; v.forEach(x => { if (o.length && o[o.length - 1][0] === x) o[o.length - 1][1]++; else o.push([x, 1]); }); return o; };
  const cut = (arr, n) => arr.length > n ? arr.slice(0, n).join(' ') + ' …' : arr.join(' ');
  const go = () => {
    const vals = $('[data-k="vals"]', box).value.split(/[\s,，、]+/).filter(s => s !== '').map(Number);
    if (!vals.length || vals.some(x => !Number.isInteger(x) || x < 0 || x > 1e9)) { $('[data-k="out"]', box).innerHTML = ''; $('.say', box).innerHTML = '请写 0 到 10 亿之间的整数，用空格或逗号隔开。'; return; }
    const n = vals.length, lo = Math.min(...vals), hi = Math.max(...vals), b = bitsFor(hi - lo);
    const runs = rle(vals), deltas = [vals[0]].concat(vals.slice(1).map((x, i) => x - vals[i])), druns = rle(deltas);
    const dict = [...new Set(vals)].sort((a, c) => a - c), pos = new Map(dict.map((v, i) => [v, i])), db = bitsFor(dict.length - 1);
    const M = [
      ['原样', n + ' 个值 × 8 字节', 8 * n],
      ['挤紧', '最小值 ' + lo + '，每个值存“减去 ' + lo + '”，要 ' + b + ' 位：' + cut(vals.map(x => x - lo), 14), Math.ceil(b * n / 8) + 8],
      ['游程', runs.length + ' 串：' + cut(runs.map(([v, c]) => v + '×' + c), 10), runs.length * 12],
      ['差值再游程', '差值：' + cut(deltas.map((d, i) => i && d >= 0 ? '+' + d : String(d)), 12) + '；游程后 ' + druns.length + ' 串', druns.length * 12],
      ['字典', dict.length + ' 种值（' + cut(dict, 8) + '），每个号码 ' + db + ' 位：' + cut(vals.map(x => pos.get(x)), 14), dict.length * 8 + Math.ceil(db * n / 8)]
    ];
    const best = M.slice(1).reduce((a, c) => c[2] < a[2] ? c : a);
    const mx = Math.max(...M.map(m => m[2]));
    let h = '<div class="scroll-x"><table class="dbt enct"><tr><th>存法</th><th>怎样存</th><th>字节</th><th style="width:28%"></th></tr>';
    M.forEach(m => { h += '<tr class="' + (m === best ? 'best' : '') + '"><td>' + m[0] + '</td><td class="det">' + esc(m[1]) + '</td><td class="n">' + m[2] + '</td><td><div style="height:12px;border-radius:3px;background:' + (m === best ? 'var(--main)' : 'var(--ink-3)') + ';width:' + Math.max(1, 100 * m[2] / mx).toFixed(1) + '%"></div></td></tr>'; });
    $('[data-k="out"]', box).innerHTML = h + '</table></div>';
    $('.say', box).innerHTML = '最好的是<b>' + best[0] + '</b>：' + best[2] + ' 字节，是原样的 ' + (100 * best[2] / M[0][2]).toFixed(1) + '%。' + (best[2] >= M[0][2] ? '这一串太乱，怎么压都不划算，真的系统会直接原样存。' : runs.length * 12 > 8 * n ? ' 注意游程反而比原样大：每串都得记“值 + 几个”，几乎没有连着一样的值时就吃亏了。' : '');
  };
  btnRow($('[data-k="pre"]', box), PRE.map(p => p[0]), 0, i => { $('[data-k="vals"]', box).value = PRE[i][1].join(' '); go(); });
  $('[data-x="go"]', box).onclick = go;
  $('[data-k="vals"]', box).addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
  $('[data-k="vals"]', box).value = PRE[0][1].join(' ');
  go();
});
