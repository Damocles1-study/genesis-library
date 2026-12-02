/* ---------- 第十七章：挖树掉苹果、生日问题 ---------- */
function combJ(n, k){ if (k < 0 || k > n) return 0; let r = 1; for (let i = 1; i <= k; i++) r = r * (n - k + i) / i; return r; }
dev('#dropFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let geo = false, n = 20, p = .1, sim = null;
  btnRow($('[data-k="mode"]', fig), ['挖 n 棵掉几个（二项）', '第几棵才掉第一个（几何）'], 0, i => { geo = i === 1; sim = null; draw(); });
  function pmf(){ if (geo) { const K = Math.min(60, Math.ceil(4.6 / p)), a = []; for (let k = 1; k <= K; k++) a.push([k, Math.pow(1 - p, k - 1) * p]); return a; } return Array.from({length: n + 1}, (_, k) => [k, combJ(n, k) * Math.pow(p, k) * Math.pow(1 - p, n - k)]); }
  function draw(){
    const P = pmf(), L = P.map(x => x[0]), mean = geo ? 1 / p : n * p, sd = geo ? Math.sqrt(1 - p) / p : Math.sqrt(n * p * (1 - p));
    const freq = sim ? L.map(k => (sim[k] || 0) / 1000) : L.map(() => 0);
    barsVsProb(svg, L.map(k => L.length > 25 && k % 5 ? '' : k), freq, P.map(x => x[1]));
    const X0 = 30, bw = 600 / L.length, mx = X0 + (mean - L[0] + .5) * bw;
    svg.insertAdjacentHTML('beforeend', '<line x1="' + mx.toFixed(1) + '" x2="' + mx.toFixed(1) + '" y1="20" y2="190" stroke="var(--red)" stroke-width="2" stroke-dasharray="5 3"/>' + txt(mx + 4, 32, '期望 ' + (Math.round(mean * 100) / 100), {a: 'start', s: 12, c: 'var(--red)'}));
    const mode = P.reduce((a, b) => b[1] > a[1] ? b : a)[0];
    say.innerHTML = geo ? '每棵掉苹果的机会 ' + p + '：平均要挖 1/p = <b>' + mean.toFixed(1) + '</b> 棵。最常见的却是“第 1 棵就掉”！分布拖着一条长尾巴：挖了 ' + Math.ceil(2 / p) + ' 棵还没掉的机会还有 ' + (Math.pow(1 - p, Math.ceil(2 / p)) * 100).toFixed(1) + '%。' :
      '挖 ' + n + ' 棵、每棵机会 ' + p + '：平均 np = <b>' + mean.toFixed(2) + '</b> 个，最可能是 ' + mode + ' 个，标准差 ' + sd.toFixed(2) + '。' + (sim ? ' 挖一千遍的平均：' + (Object.entries(sim).reduce((s, [k, c]) => s + k * c, 0) / 1000).toFixed(2) + '。' : '');
  }
  slider('drN', null, v => { n = v; sim = null; draw(); });
  slider('drP', v => (v / 100).toFixed(2), v => { p = v / 100; sim = null; draw(); });
  $('[data-x="sim"]', fig).addEventListener('click', () => {
    sim = {};
    for (let t = 0; t < 1000; t++) { let k = 0; if (geo) { k = 1; while (Math.random() >= p) k++; } else for (let i = 0; i < n; i++) if (Math.random() < p) k++; sim[k] = (sim[k] || 0) + 1; }
    draw();
  });
});
dev('#bdayFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let n = 23, cls = null, many = null;
  const prob = k => { let q = 1; for (let i = 0; i < k; i++) q *= (365 - i) / 365; return 1 - q; };
  const X = k => 40 + (k - 2) / 78 * 580, Y = v => 190 - v * 170;
  function draw(){
    let h = '<line x1="40" y1="190" x2="620" y2="190" stroke="var(--rule)"/><line x1="40" y1="20" x2="40" y2="190" stroke="var(--rule)"/><line x1="40" x2="620" y1="' + Y(.5) + '" y2="' + Y(.5) + '" stroke="var(--rule)" stroke-dasharray="4 3"/>' + txt(36, Y(.5) + 4, '50%', {a: 'end', s: 11}) + txt(36, Y(1) + 4, '100%', {a: 'end', s: 11});
    let d = ''; for (let k = 2; k <= 80; k++) d += (k === 2 ? 'M' : 'L') + X(k).toFixed(1) + ' ' + Y(prob(k)).toFixed(1);
    h += '<path d="' + d + '" fill="none" stroke="var(--main)" stroke-width="2.5"/>';
    for (let k = 10; k <= 80; k += 10) h += txt(X(k), 206, k, {s: 11});
    h += '<circle cx="' + X(n) + '" cy="' + Y(prob(n)) + '" r="6" fill="var(--red)"/>' + txt(X(n) + 8, Y(prob(n)) - 8, (prob(n) * 100).toFixed(1) + '%', {a: 'start', s: 13, w: true});
    svg.innerHTML = h;
    let msg = '<b>' + n + '</b> 个人里至少两人同一天生日：<b>' + (prob(n) * 100).toFixed(1) + '%</b>（' + n + ' 个人能配成 ' + n * (n - 1) / 2 + ' 对）。';
    if (cls) { const c = {}; cls.forEach(d => c[d] = (c[d] || 0) + 1); const dup = Object.keys(c).filter(d => c[d] > 1); const md = d => { const m = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]; let i = 0; while (d >= m[i]) d -= m[i++]; return (i + 1) + '月' + (d + 1) + '日'; }; msg += ' 这个班：' + (dup.length ? '<span style="color:var(--red)">' + dup.map(d => md(+d) + '（' + c[d] + ' 人）').join('、') + '</span> 撞上了。' : '没有撞上。'); }
    if (many !== null) msg += ' 一千个班里有 ' + many + ' 个班撞上了：' + (many / 10).toFixed(1) + '%。';
    say.innerHTML = msg;
  }
  slider('bdN', null, v => { n = v; cls = null; many = null; draw(); });
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    const one = () => Array.from({length: n}, () => Math.floor(Math.random() * 365));
    if (b.dataset.x === 'class') { cls = one(); many = null; }
    else { many = 0; for (let t = 0; t < 1000; t++) { const s = new Set(one()); if (s.size < n) many++; } cls = null; }
    draw();
  });
});
