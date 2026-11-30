/* ---------- 第六章：除法器一拍一拍（和主线 div_restore、div_nonrestore 一样） ---------- */
function divRows(x, y, n, nonrest){
  const rows = [], mask = 2 ** n - 1;
  let R = 0, Q = x, ops = 0;
  rows.push({R, Q, note: '开始：余数 0，商的位置先放被除数'});
  for (let k = 0; k < n; k++) {
    const neg = R < 0, top = Math.floor(Q / 2 ** (n - 1)) & 1;
    R = R * 2 + top; Q = (Q * 2) & mask;
    let note;
    if (!nonrest) {
      R -= y; ops++;
      if (R < 0) { const shown = R; R += y; ops++; note = '左移后减除数得 ' + shown + '，不够减：商 0，加回去'; }
      else { Q |= 1; note = '左移后减除数，够减：商 1'; }
    } else {
      if (neg) { R += y; note = '上一拍是负的：这一拍加除数'; } else { R -= y; note = '上一拍不是负的：这一拍减除数'; }
      ops++;
      if (R >= 0) Q |= 1;
      note += '，商 ' + (Q & 1);
    }
    rows.push({R, Q, note});
  }
  let fix = false;
  if (nonrest && R < 0) { R += y; ops++; fix = true; }
  return {rows, q: Q, r: R, ops, fix};
}
dev('#divFig', fig => {
  const X = $('#dvX'), Y = $('#dvY'), T = $('#dvT'), say = $('.say', fig);
  let n = 4, non = false, shown = 1, D = null;
  btnRow($('[data-w]', fig), ['4 位', '8 位', '16 位'], 0, i => { n = [4, 8, 16][i]; reset(); });
  btnRow($('[data-k]', fig), ['恢复余数法', '加减交替法'], 0, i => { non = !!i; reset(); });
  const bitsR = v => { const w = n + 1, m = 2 ** w; return pad((((v % m) + m) % m).toString(2), w); };
  function reset(){
    const m = 2 ** n;
    let x = Math.max(0, parseNum(X.value)) % m, y = Math.max(1, parseNum(Y.value)) % m || 1;
    D = divRows(x, y, n, non); D.x = x; D.y = y; shown = 1; draw();
  }
  function draw(){
    T.innerHTML = '<tr><th>拍</th><th>余数</th><th>商</th><th>这一拍</th></tr>' + D.rows.slice(0, shown).map((r, k) => '<tr><td>' + k + '</td><td class="mono"' + (r.R < 0 ? ' style="color:var(--red)"' : '') + '>' + bitsR(r.R) + (r.R < 0 ? '（负）' : '') + '</td><td class="mono">' + pad(r.Q.toString(2), n) + '</td><td style="text-align:left;font-size:13px">' + r.note + '</td></tr>').join('');
    if (shown > n) say.innerHTML = '做完了：' + D.x + ' ÷ ' + D.y + ' = <b>' + D.q + '</b> 余 <b>' + D.r + '</b>' + (D.fix ? '（最后余数是负的，又加了一次除数）' : '') + '。一共加减了 <b>' + D.ops + '</b> 次。' + (non ? '' : '换成加减交替法比一比。');
    else say.textContent = '第 ' + (shown - 1) + ' 拍做完。';
  }
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; if (b.dataset.x === 'step') shown = Math.min(n + 1, shown + 1); if (b.dataset.x === 'all') shown = n + 1; if (b.dataset.x === 're') reset(); draw(); });
  [X, Y].forEach(x => x.addEventListener('change', reset));
  reset();
});
