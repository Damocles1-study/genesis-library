/* ---------- 第五章：乘法器一拍一拍（和主线 mul_unsigned、mul_booth 一样） ---------- */
function mulRows(x, y, n, booth){
  const rows = [], M = 2 ** n;
  if (!booth) {
    x = ((x % M) + M) % M; y = ((y % M) + M) % M;
    let P = 0, Y = y, adds = 0;
    rows.push({P, Y, note: '开始', look: [0]});
    for (let k = 0; k < n; k++) {
      let note = '最右是 0：只移位';
      if (Y & 1) { P += x; adds++; note = '最右是 1：加被乘数，再一起右移'; }
      Y = Math.floor(Y / 2) + (P & 1) * 2 ** (n - 1); P = Math.floor(P / 2);
      rows.push({P, Y, note, look: [0]});
    }
    return {rows, prod: P * M + Y, ops: adds, x, y, txt: x + ' × ' + y};
  }
  const xs = x >= M / 2 ? x - M : x; x = ((xs % M) + M) % M; y = ((y % M) + M) % M;
  const Mv = x >= M / 2 ? x - M : x;
  let A = 0, Q = y, q1 = 0, ops = 0;
  rows.push({P: A, Y: Q, q1, note: '开始，y−1 = 0', look: [0, -1]});
  for (let k = 0; k < n; k++) {
    const pair = '' + (Q & 1) + q1; let note = pair + '：只移位';
    if (pair === '10') { A -= Mv; ops++; note = '10：减被乘数，再算术右移'; }
    else if (pair === '01') { A += Mv; ops++; note = '01：加被乘数，再算术右移'; }
    q1 = Q & 1; Q = Math.floor(Q / 2) + (((A % 2) + 2) % 2) * 2 ** (n - 1); A = Math.floor(A / 2);
    rows.push({P: A, Y: Q, q1, note, look: [0, -1]});
  }
  const ys = y >= M / 2 ? y - M : y;
  return {rows, prod: A * M + Q, ops, x, y, txt: Mv + ' × ' + ys};
}
dev('#mulFig', fig => {
  const X = $('#muX'), Y = $('#muY'), T = $('#muT'), say = $('.say', fig);
  let n = 4, booth = false, shown = 1, R = null;
  btnRow($('[data-w]', fig), ['4 位', '8 位'], 0, i => { n = [4, 8][i]; reset(); });
  btnRow($('[data-k]', fig), ['移位加（无符号）', '布斯（补码）'], 0, i => { booth = !!i; if (booth && X.value === '13') { X.value = 5; Y.value = -3; } reset(); });
  const bitsOf = (v, w) => { const m = 2 ** w; v = ((v % m) + m) % m; return pad(v.toString(2), w); };
  function reset(){ R = mulRows(parseNum(X.value), parseNum(Y.value), n, booth); shown = 1; draw(); }
  function draw(){
    const rows = R.rows.slice(0, shown);
    T.innerHTML = '<tr><th>拍</th><th>部分积</th><th>乘数</th>' + (booth ? '<th>y−1</th>' : '') + '<th>这一拍</th></tr>' + rows.map((r, k) => {
      const yb = bitsOf(r.Y, n), next = k === rows.length - 1 && k < n;
      const ycell = next ? yb.slice(0, -1) + '<b style="background:color-mix(in srgb,var(--gold) 45%,transparent)">' + yb.slice(-1) + '</b>' : yb;
      return '<tr><td>' + k + '</td><td class="mono">' + bitsOf(r.P, n + 1) + '</td><td class="mono">' + ycell + '</td>' + (booth ? '<td class="mono">' + (next ? '<b style="background:color-mix(in srgb,var(--gold) 45%,transparent)">' + r.q1 + '</b>' : r.q1) + '</td>' : '') + '<td style="text-align:left;font-size:13px">' + r.note + '</td></tr>';
    }).join('');
    if (shown > n) {
      const M = 2 ** (2 * n), p = ((R.prod % M) + M) % M;
      say.innerHTML = '做完了：积 = ' + bitsOf(p, 2 * n) + ' = <b>' + (booth ? R.prod : p) + '</b>（' + R.txt + '），' + (booth ? '加减' : '加') + '了 ' + R.ops + ' 次。部分积和乘数拼起来（部分积去掉最左一位）就是积。';
    } else say.textContent = '第 ' + (shown - 1) + ' 拍做完。下一拍看黄色的' + (booth ? '两位' : '那一位') + '。';
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; if (b.dataset.x === 'step') shown = Math.min(n + 1, shown + 1); if (b.dataset.x === 'all') shown = n + 1; if (b.dataset.x === 're') reset(); draw(); });
  [X, Y].forEach(x => x.addEventListener('change', reset));
  reset();
});
