/* ---------- 第十六章 · 连接算法 ---------- */
dev('#zipFig', box => {
  const L = [1, 2, 4, 5, 7, 8], Rr = [1, 1, 3, 4, 4, 4, 7, 9];
  let i, j, pairs, moves, msg;
  const reset = () => { i = 0; j = 0; pairs = []; moves = [0, 0]; msg = '两根手指都放在最上面。'; };
  const done = () => i >= L.length || j >= Rr.length;
  const step = () => {
    if (done()) return;
    if (L[i] < Rr[j]) { msg = '左边 ' + L[i] + ' 比右边 ' + Rr[j] + ' 小：左手指往下走。'; i++; moves[0]++; }
    else if (L[i] > Rr[j]) { msg = '右边 ' + Rr[j] + ' 比左边 ' + L[i] + ' 小：右手指往下走。'; j++; moves[1]++; }
    else { pairs.push([L[i], j]); msg = '一样都是 ' + L[i] + '：配成一对！右手指往下走（下面也许还有第 ' + L[i] + ' 局的记录）。'; j++; moves[1]++; }
    if (done()) msg += ' 有一边走到头了，后面不可能再配上，结束。';
  };
  const col = (title, arr, p, side) => '<div><h5>' + title + '</h5><div class="chipline" style="flex-direction:column;align-items:flex-start">' +
    arr.map((v, k) => '<span class="' + (k === p ? 'on' : k < p ? 'dim' : '') + (side && pairs.some(x => x[1] === k) ? ' hit' : '') + '">' + (k === p ? '→ ' : '') + (side ? '记录 · 第 ' + v + ' 局' : '第 ' + v + ' 局') + '</span>').join('') + '</div></div>';
  const draw = () => {
    $('[data-k="view"]', box).innerHTML = col('games（按局号排好）', L, i, false) + col('digs（按局号排好）', Rr, j, true);
    kv($('[data-k="kv"]', box), [['左手指走了', moves[0] + ' 步'], ['右手指走了', moves[1] + ' 步'], ['配上了', pairs.length + ' 对'], ['嵌套循环要比', L.length * Rr.length + ' 次']]);
    $('.say', box).innerHTML = msg;
  };
  box.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'next') step();
    if (b.dataset.x === 'all') while (!done()) step();
    if (b.dataset.x === 'reset') reset();
    draw();
  });
  reset(); draw();
});

dev('#hjFig', box => {
  const G = [3, 8, 5, 12, 6, 9], D = [5, 12, 7, 3, 3, 10, 8, 1, 9, 12], K = 4;
  let t, buckets, cmp, pairs, msg, cur;
  const reset = () => { t = 0; buckets = [[], [], [], []]; cmp = 0; pairs = []; msg = '先建：games 的 6 局一局一局放进抽屉。'; cur = -1; };
  const total = G.length + D.length;
  const step = () => {
    if (t >= total) return;
    if (t < G.length) {
      const g = G[t]; buckets[g % K].push(g); cur = -1;
      msg = '建：第 ' + g + ' 局，' + g + ' ÷ 4 余 ' + (g % K) + '，放进 ' + (g % K) + ' 号抽屉。' + (t === G.length - 1 ? ' 建好了，下面开始探。' : '');
    } else {
      const k = t - G.length, d = D[k], b = buckets[d % K]; cur = k;
      cmp += b.length;
      const hit = b.filter(x => x === d);
      hit.forEach(() => pairs.push([d, k]));
      msg = '探：这条记录是第 ' + d + ' 局的，' + d + ' ÷ 4 余 ' + (d % K) + '，只翻 ' + (d % K) + ' 号抽屉（' + (b.length ? b.join('、') : '空的') + '），比了 ' + b.length + ' 次，' + (hit.length ? '<b>配上了</b>。' : '没有这一局。');
    }
    t++;
  };
  const draw = () => {
    $('[data-k="view"]', box).innerHTML =
      '<div class="chipline"><span class="dim">games</span>' + G.map((g, k) => '<span class="' + (k < t ? 'dim' : '') + '">第 ' + g + ' 局</span>').join('') + '</div>' +
      buckets.map((b, k) => '<div class="chipline"><span class="dim">' + k + ' 号抽屉</span>' + (b.map(g => '<span class="on">' + g + '</span>').join('') || '<span class="dim">空</span>') + '</div>').join('') +
      '<div class="chipline"><span class="dim">digs 来探</span>' + D.map((d, k) => '<span class="' + (k === cur ? 'on' : pairs.some(p => p[1] === k) ? 'hit' : k < cur ? 'miss' : '') + '">' + d + '</span>').join('') + '</div>';
    kv($('[data-k="kv"]', box), [['已经比了', cmp + ' 次'], ['配上了', pairs.length + ' 对'], ['嵌套循环要比', G.length * D.length + ' 次']]);
    $('.say', box).innerHTML = msg + (t >= total ? ' <b>做完了</b>：散列连接只比了 ' + cmp + ' 次；嵌套循环要把 6 局和 10 条两两都比一遍，60 次。' : '');
  };
  box.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'next') step();
    if (b.dataset.x === 'all') while (t < total) step();
    if (b.dataset.x === 'reset') reset();
    draw();
  });
  reset(); draw();
});

dev('#joinCostFig', box => {
  const MS = [10, 20, 50, 100, 200, 334, 500, 667, 1000, 2000, 5000, 1e4, 2e4, 5e4, 1e5];
  const BS = [3, 5, 8, 12, 16, 24, 32, 50, 64, 100, 200, 500, 1000];
  let M = 334, N = 667, B = 12;
  const short = v => v >= 1e8 ? (v / 1e8).toFixed(1) + ' 亿' : v >= 1e4 ? (v / 1e4).toFixed(v >= 1e5 ? 0 : 1) + ' 万' : String(Math.round(v));
  const sortCost = n => { let r = Math.ceil(n / B), p = 1; while (r > 1) { r = Math.ceil(r / (B - 1)); p++; } return 2 * n * p; };
  const draw = () => {
    if (!box.dataset.ok) return;
    const small = Math.min(M, N);
    let k = 0, part = small; while (part > B - 2 && k < 8) { part /= (B - 1); k++; }
    const rows = [
      ['按页嵌套循环', M + M * N, ''],
      ['块嵌套循环', M <= B - 2 ? M + N : M + Math.ceil(M / (B - 2)) * N, ''],
      ['索引嵌套循环', M + 27 * M + 9 * N, 't'],
      ['排序归并', sortCost(M) + sortCost(N) + M + N, 'g'],
      [k ? '散列（分 ' + k + ' 次）' : '散列（内存里）', 2 * (M + N) * k + M + N, 't'],
    ];
    const mx = Math.max(...rows.map(r => r[1]));
    $('[data-k="bars"]', box).innerHTML = rows.map(r => '<div><span>' + r[0] + '</span><i class="' + r[2] + '" style="width:' + Math.max(0.5, Math.log10(r[1] + 1) / Math.log10(mx + 1) * 100) + '%"></i><b>' + short(r[1]) + '</b></div>').join('');
    const best = rows.reduce((a, b) => b[1] < a[1] ? b : a);
    $('.say', box).innerHTML = '最省的是<b>' + best[0] + '</b>。' + (k === 0 ? '较小的表放得进书桌，散列连接每张表只读一遍。' : k === 1 ? '书桌大约有较小表的平方根那么大，散列分一次就够。' : '书桌太小，散列要分好几次才放得下。') +
      ' 索引嵌套循环按每页 9 行、树高 3、内表的行散在各处算，外表越大越吃亏；外表很小时它最好。';
  };
  slider('jcM', v => { M = MS[v]; return MS[v].toLocaleString() + ' 页'; }, draw);
  slider('jcN', v => { N = MS[v]; return MS[v].toLocaleString() + ' 页'; }, draw);
  slider('jcB', v => { B = BS[v]; return BS[v] + ' 页'; }, draw);
  box.dataset.ok = 1; draw();
});
