/* ---------- 第二十四章：消元机、两条直线 ---------- */
/* 小分数：[分子, 分母]，分母总是正的 */
const fgcd = (a, b) => { a = Math.abs(a); b = Math.abs(b); while (b) [a, b] = [b, a % b]; return a || 1; };
const fr = (n, d) => { d = d || 1; if (d < 0) { n = -n; d = -d; } const g = fgcd(n, d); return [n / g, d / g]; };
const fsub = (a, b) => fr(a[0] * b[1] - b[0] * a[1], a[1] * b[1]), fmul = (a, b) => fr(a[0] * b[0], a[1] * b[1]), fdiv = (a, b) => fr(a[0] * b[1], a[1] * b[0]);
const fstr = a => a[1] === 1 ? String(a[0]) : a[0] + '/' + a[1];
dev('#elimFig', fig => {
  const tab = $('[data-k="tab"]', fig), say = $('.say', fig);
  const PRE = [
    {t: '集市的账', v: ['木', '石', '煤'], M: [[2, 1, 1, 12], [1, 3, 0, 9], [0, 2, 3, 16]]},
    {t: '鸡兔同笼', v: ['鸡', '兔'], M: [[1, 1, 35], [2, 4, 94]]},
    {t: '记错了的账（无解）', v: ['木', '石', '煤'], M: [[1, 1, 1, 6], [1, 2, 3, 14], [2, 3, 4, 21]]},
    {t: '信息不够（无穷多解）', v: ['木', '石', '煤'], M: [[1, 1, 1, 6], [1, 2, 3, 14], [2, 3, 4, 20]]}
  ];
  let steps = [], k = 0, P = PRE[0];
  function plan(){
    let M = P.M.map(r => r.map(x => fr(x))); const n = M.length, m = M[0].length - 1;
    steps = [{M: M.map(r => r.slice()), d: '把方程排成一张表（增广矩阵），最后一列是等号右边。', hi: -1}];
    let r = 0;
    for (let c = 0; c < m && r < n; c++) {
      const p = M.findIndex((row, i) => i >= r && row[c][0] !== 0);
      if (p < 0) continue;
      if (p !== r) { [M[p], M[r]] = [M[r], M[p]]; steps.push({M: M.map(x => x.slice()), d: '交换第 ' + (p + 1) + ' 行和第 ' + (r + 1) + ' 行，让这一列的主元不是 0。', hi: r}); }
      const pv = M[r][c];
      if (!(pv[0] === 1 && pv[1] === 1)) { M[r] = M[r].map(x => fdiv(x, pv)); steps.push({M: M.map(x => x.slice()), d: '第 ' + (r + 1) + ' 行除以 ' + fstr(pv) + '，让主元变成 1。', hi: r}); }
      for (let i = 0; i < n; i++) if (i !== r && M[i][c][0] !== 0) { const f = M[i][c]; M[i] = M[i].map((x, j) => fsub(x, fmul(f, M[r][j]))); steps.push({M: M.map(x => x.slice()), d: '第 ' + (i + 1) + ' 行减去第 ' + (r + 1) + ' 行的 ' + fstr(f) + ' 倍：' + P.v[c] + '从第 ' + (i + 1) + ' 行里消失了。', hi: i}); }
      r++;
    }
    const bad = M.some(row => row.slice(0, m).every(x => x[0] === 0) && row[m][0] !== 0);
    steps.push({M: M.map(x => x.slice()), d: bad ? '有一行左边全是 0、右边不是 0：“0 = 某个数”，矛盾。<b>无解</b>：账记错了。' : r < m ? '只剩 ' + r + ' 行有用（秩 ' + r + '），可未知数有 ' + m + ' 个：<b>无穷多解</b>，有 ' + (m - r) + ' 个可以随便取的未知数。' : '<b>唯一解</b>：' + P.v.map((v, i) => v + ' = ' + fstr(M[i][m])).join('，') + '。', hi: -1, end: true});
  }
  function draw(){
    const S = steps[k], m = S.M[0].length - 1;
    tab.innerHTML = '<table class="ttab"><tr>' + P.v.map(v => '<th>' + v + '</th>').join('') + '<th>＝</th></tr>' + S.M.map((row, i) => '<tr' + (i === S.hi ? ' class="hi"' : '') + '>' + row.map((x, j) => '<td' + (j === m ? ' style="border-left:2px solid var(--ink-2)"' : '') + '>' + fstr(x) + '</td>').join('') + '</tr>').join('') + '</table>';
    say.innerHTML = '第 ' + k + ' / ' + (steps.length - 1) + ' 步：' + S.d;
  }
  btnRow($('[data-k="pre"]', fig), PRE.map(p => p.t), 0, i => { P = PRE[i]; plan(); k = 0; draw(); });
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; if (b.dataset.x === 'reset') k = 0; else k = Math.min(steps.length - 1, k + 1); draw(); });
  plan(); draw();
});
dev('#linesFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let a = 1, b = -1, c = 1;
  const O = [320, 150], S = 22, P = (x, y) => [O[0] + x * S, O[1] - y * S];
  function line(A, B, C, col){ let pts = []; if (Math.abs(B) > 1e-9) { [-14, 14].forEach(x => pts.push(P(x, (C - A * x) / B))); } else if (Math.abs(A) > 1e-9) { [-7, 7].forEach(y => pts.push(P(C / A, y))); } else return ''; return '<line x1="' + pts[0][0].toFixed(1) + '" y1="' + pts[0][1].toFixed(1) + '" x2="' + pts[1][0].toFixed(1) + '" y2="' + pts[1][1].toFixed(1) + '" stroke="' + col + '" stroke-width="2.5"/>'; }
  function draw(){
    let h = gridSvg(O, S, -14, 14, -6, 6) + line(1, 1, 4, 'var(--ter)') + line(a, b, c, 'var(--main)');
    const D = 1 * b - 1 * a; let msg;
    if (Math.abs(D) > 1e-9) { const x = (4 * b - c) / D, y = (c - 4 * a) / D; const [px, py] = P(x, y); h += '<circle cx="' + px.toFixed(1) + '" cy="' + py.toFixed(1) + '" r="6" fill="var(--red)"/>'; msg = '两条线交于一点 (' + +x.toFixed(2) + ', ' + +y.toFixed(2) + ')：<b>恰好一个解</b>。'; }
    else if (a === 0 && b === 0) msg = c === 0 ? '第二个“方程”是 0 = 0，什么也没说：无穷多解。' : '第二个“方程”是 0 = ' + c + '，矛盾：无解。';
    else if (Math.abs(4 * a - c) < 1e-9) msg = '两条线<b>重合</b>：第二个方程只是第一个乘了 ' + a + '，信息不够，<b>无穷多个解</b>。';
    else msg = '两条线<b>平行</b>，永远不相交：<b>没有解</b>。两个方程互相矛盾。';
    svg.innerHTML = h;
    say.innerHTML = '青线：x + y = 4；红线：' + a + 'x + ' + b + 'y = ' + c + '。' + msg;
  }
  slider('lnA', null, v => { a = v; draw(); });
  slider('lnB', null, v => { b = v; draw(); });
  slider('lnC', null, v => { c = v; draw(); });
});
