/* ---------- 第二十一章：ASIL 风险图、在场景空间里撒点 ---------- */
dev('#asilFig', fig => {
  const box = $('.asv', fig);
  let S = 3, E = 4, C = 2;
  const asil = (s, e, c) => ({10: 'D', 9: 'C', 8: 'B', 7: 'A'})[s + e + c] || 'QM';
  const SD = ['', 'S1 轻到中度伤害', 'S2 重伤，可能危及生命，大概率能救活', 'S3 危及生命，可能致命'];
  const ED = ['', 'E1 极少遇到', 'E2 少见', 'E3 有时会遇到', 'E4 经常遇到（比如每次开车）'];
  const CD = ['', 'C1 绝大多数司机能轻松控制住', 'C2 大多数司机能控制住', 'C3 很难或者控制不住'];
  function draw(){
    let h = '<div class="scroll-x"><table class="t tt"><tr><th>S' + S + '</th><th>C1</th><th>C2</th><th>C3</th></tr>';
    for (let e = 1; e <= 4; e++) { h += '<tr><th>E' + e + '</th>'; for (let c = 1; c <= 3; c++) { const a = asil(S, e, c), on = e === E && c === C; h += '<td style="text-align:center;' + (on ? 'outline:2px solid var(--ink);' : '') + (a === 'D' ? 'background:var(--red);color:var(--paper)' : a === 'C' ? 'background:var(--main);color:var(--paper)' : a === 'QM' ? 'color:var(--ink-3)' : '') + '">' + a + '</td>'; } h += '</tr>'; }
    box.innerHTML = h + '</table></div>';
    $('.say', fig).textContent = SD[S] + '；' + ED[E] + '；' + CD[C] + ' → ASIL ' + asil(S, E, C) + '。' + (asil(S, E, C) === 'D' ? 'ASIL D 要求最严：开发流程、独立评审、硬件随机失效的指标都最高。' : asil(S, E, C) === 'QM' ? 'QM：按一般的质量管理做就行，不需要额外的功能安全措施。' : '');
  }
  btnRow($('.btns', fig), ['S1', 'S2', 'S3'], 2, i => { S = i + 1; draw(); });
  btnRow($$('.btns', fig)[1], ['E1', 'E2', 'E3', 'E4'], 3, i => { E = i + 1; draw(); });
  btnRow($$('.btns', fig)[2], ['C1', 'C2', 'C3'], 1, i => { C = i + 1; draw(); });
  draw();
});

dev('#soFig', fig => {
  const svg = $('svg', fig);
  let pts = [], pol = 'careful', r = rng(21);
  const X = d => 50 + (d - 8) / 42 * 480, Y = v => 220 - (v - 6) / 10 * 190;
  function add(n){ for (let i = 0; i < n; i++) { const D = 8 + r() * 42, v = 6 + r() * 10; pts.push([D, v, runScene('ghost', [D, v], pol).hit]); } draw(); }
  btnRow($('.btns', fig), ['撒 10 个点', '撒 100 个点', '清空'], -1, i => { if (i === 2) { pts = []; r = rng(21); draw(); } else add(i ? 100 : 10); });
  btnRow($$('.btns', fig)[1], ['IDM + 小心', 'IDM 跟车'], 0, i => { pol = i ? 'idm' : 'careful'; pts = []; r = rng(21); draw(); });
  function draw(){
    let h = '<rect x="50" y="30" width="480" height="190" fill="none" stroke="var(--rule)"/>';
    [10, 20, 30, 40, 50].forEach(d => { h += txt(X(d), 236, d + ' 米', {s: 10, c: 'var(--ink-3)', halo: false}); });
    [6, 11, 16].forEach(v => { h += txt(46, Y(v) + 4, v, {s: 10, a: 'end', c: 'var(--ink-3)', halo: false}); });
    h += txt(290, 252, '人冒出来时离自车多远', {s: 11, c: 'var(--ink-3)', halo: false}) + txt(54, 22, '自车速度（米/秒）', {s: 11, a: 'start', c: 'var(--ink-3)', halo: false});
    pts.forEach(([D, v, hit]) => { h += '<circle cx="' + X(D).toFixed(1) + '" cy="' + Y(v).toFixed(1) + '" r="' + (hit ? 3.6 : 2.4) + '" fill="' + (hit ? 'var(--red)' : 'var(--ter)') + '"/>'; });
    svg.innerHTML = h;
    const n = pts.length, k = pts.filter(p => p[2]).length, p = n ? k / n : 0, half = n ? 1.96 * Math.sqrt(Math.max(p * (1 - p), 1e-9) / n) : 0;
    $('.say', fig).textContent = n ? '撒了 ' + n + ' 个点，撞了 ' + k + ' 个，比例 ' + p.toFixed(3) + '（95% 区间约 ± ' + half.toFixed(3) + '）。' + (k === 0 ? '一个都没撞：按“三的规则”，只能说出事比例大概率低于 3 / ' + n + ' = ' + (3 / n).toFixed(3) + '。' : '红点集中的地方就是“触发条件”。') : '还没撒点。';
  }
  draw();
});
