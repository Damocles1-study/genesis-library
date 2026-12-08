/* ---------- 第十七章 · 执行模型 ---------- */
dev('#volcanoFig', box => {
  const ROWS = ISLE_GAMES;                 // [局号, 玩家, 天, 得分, 步数]
  const show = r => r === null ? '没了' : '局 ' + r[0] + '（' + r[3] + ' 分）';
  const Q = ['筛选（得分 ≥ 15）', '筛选 + LIMIT 2', '排序 + LIMIT 2'];
  let qi = 0, ev, at, ops;
  const build = () => {
    ev = []; ops = [];
    const op = (label, kids, impl, open) => {
      const o = {label, kids, calls: 0, last: undefined, depth: 0};
      o.open = () => { kids.forEach(k => k.open()); if (open) open.call(o); };
      o.next = () => { ev.push({t: 'call', o}); const r = impl.call(o); ev.push({t: 'ret', o, r}); return r; };
      return o;
    };
    const scan = op('扫描 games', [], function(){ return this.i < ROWS.length ? ROWS[this.i++] : null; }, function(){ this.i = 0; });
    const filt = op('筛选 得分 ≥ 15', [scan], function(){ for (;;) { const r = scan.next(); if (r === null || r[3] >= 15) return r; } });
    let root;
    if (qi === 0) root = op('投影 局号, 得分', [filt], function(){ return filt.next(); });
    else if (qi === 1) root = op('只要 2 行', [filt], function(){ if (this.k >= 2) return null; this.k++; return filt.next(); }, function(){ this.k = 0; });
    else {
      const sort = op('排序 得分从高到低', [filt], function(){ return this.j < this.buf.length ? this.buf[this.j++] : null; },
        function(){ this.buf = []; ev.push({t: 'open', o: this}); for (;;) { const r = filt.next(); if (r === null) break; this.buf.push(r); } this.buf.sort((a, b) => b[3] - a[3]); this.j = 0; });
      root = op('只要 2 行', [sort], function(){ if (this.k >= 2) return null; this.k++; return sort.next(); }, function(){ this.k = 0; });
    }
    const walk = (o, d) => { o.depth = d; ops.push(o); o.kids.forEach(k => walk(k, d + 1)); };
    walk(root, 0);
    root.open();
    for (let g = 0; g < 200; g++) { if (root.next() === null) break; }
    ops.root = root;
    at = 0;
  };
  const draw = () => {
    ops.forEach(o => { o.calls = 0; o.last = undefined; });
    const out = [];
    for (let k = 0; k < at; k++) {
      const e = ev[k];
      if (e.t === 'call') e.o.calls++;
      if (e.t === 'ret') { e.o.last = e.r; if (e.o === ops.root && e.r !== null) out.push(e.r); }
    }
    const cur = at > 0 ? ev[at - 1] : null;
    $('[data-k="tree"]', box).innerHTML = ops.map(o => '<div class="chipline" style="margin-left:' + (o.depth * 1.4) + 'em"><span class="' + (cur && cur.o === o ? 'on' : '') + '">' + o.label + '</span><span class="dim">叫了 ' + o.calls + ' 次</span>' +
      (cur && cur.o === o ? '<span class="' + (cur.t === 'ret' ? (cur.r === null ? 'miss' : 'hit') : '') + '">' + (cur.t === 'call' ? '↓ 给我下一行' : cur.t === 'open' ? '开始：先把下面的全要来' : '↑ ' + show(cur.r)) + '</span>' : (o.last !== undefined ? '<span class="dim">上次交 ' + show(o.last) + '</span>' : '')) + '</div>').join('');
    $('[data-k="outrows"]', box).innerHTML = '<span class="dim">最上面交出的</span>' + (out.map(r => '<span class="hit">' + show(r) + '</span>').join('') || '<span class="dim">（还没有）</span>');
    const tot = ops.reduce((s, o) => s + o.calls, 0);
    kv($('[data-k="kv"]', box), [['一共调了', tot + ' 次 next'], ['扫描被叫了', ops[ops.length - 1].calls + ' 次'], ['第几步', at + ' / ' + ev.length]]);
    const fin = at >= ev.length;
    $('.say', box).innerHTML = !at ? '点“下一步”：最上面的小工先喊“给我下一行”。' :
      fin ? ['跑完了：扫描把 12 局都拿了一遍，最后一次说“没了”，一层一层传上去，整个查询结束。',
             '跑完了：拿够 2 行，最上面的小工就直接说“没了”，扫描只被叫了 4 次，后面 8 局根本没碰。',
             '跑完了：同样只要 2 行，可排序的小工一开始就把符合条件的全要来了，扫描被叫了 13 次。'][qi] :
      cur.t === 'call' ? cur.o.label + '：向下要一行。' : cur.t === 'open' ? cur.o.label + '：不全看完不知道谁最大，所以先把下面的全要来。' : cur.o.label + '：交上去 ' + show(cur.r) + '。';
  };
  btnRow($('[data-k="q"]', box), Q, 0, i => { qi = i; build(); draw(); });
  box.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    const x = b.dataset.x;
    if (x === 'next') at = Math.min(ev.length, at + 1);
    if (x === 'row') { while (at < ev.length) { const e2 = ev[at++]; if (e2.t === 'ret' && e2.o === ops.root) break; } }
    if (x === 'all') at = ev.length;
    if (x === 'reset') at = 0;
    draw();
  });
  build(); draw();
});

dev('#batchFig', box => {
  const NS = [100000, 300000, 1000000];
  let n = NS[1], data = null, dataN = 0;
  const lo = 10, hi = 30;
  const make = () => {
    const R = rng(17); const rows = new Array(n), day = new Int32Array(n), score = new Int32Array(n);
    for (let i = 0; i < n; i++) { const d = 1 + Math.floor(R() * 60), s = Math.floor(R() * 101); rows[i] = [i + 1, 1 + (i % 5), d, s, 10 + Math.floor(R() * 180)]; day[i] = d; score[i] = s; }
    data = {rows, day, score}; dataN = n;
  };
  class VScan { constructor(rows){ this.rows = rows; this.i = 0; } next(){ return this.i < this.rows.length ? this.rows[this.i++] : null; } }
  class Between { constructor(col, a, b){ this.col = col; this.a = a; this.b = b; } eval(r){ const v = r[this.col]; return v >= this.a && v <= this.b; } }
  class VFilter { constructor(c, e){ this.c = c; this.e = e; } next(){ for (;;) { const r = this.c.next(); if (r === null || this.e.eval(r)) return r; } } }
  class VProject { constructor(c, col){ this.c = c; this.col = col; } next(){ const r = this.c.next(); return r === null ? null : [r[this.col]]; } }
  const volcano = () => { const p = new VProject(new VFilter(new VScan(data.rows), new Between(2, lo, hi)), 3); let t = 0, r; while ((r = p.next()) !== null) t += r[0]; return t; };
  const vector = () => {
    const {day, score} = data, sel = new Int32Array(1024); let t = 0;
    for (let s = 0; s < n; s += 1024) {
      const e = Math.min(n, s + 1024); let k = 0;
      for (let i = s; i < e; i++) { const d = day[i]; if (d >= lo && d <= hi) sel[k++] = i; }
      for (let j = 0; j < k; j++) t += score[sel[j]];
    }
    return t;
  };
  const src = 'let total = 0;\nfor (let i = 0; i < rows.length; i++) {\n  const r = rows[i];\n  if (r[2] >= ' + lo + ' && r[2] <= ' + hi + ') total += r[3];\n}\nreturn total;';
  const compiled = new Function('rows', src);
  const timeIt = f => { let best = 1e9, v; for (let k = 0; k < 3; k++) { const t0 = performance.now(); v = f(); best = Math.min(best, performance.now() - t0); } return [best, v]; };
  const run = () => {
    if (dataN !== n) make();
    const res = [['一次一行（火山）', volcano, ''], ['一次一批（每批 1024）', vector, 't'], ['写成代码', () => compiled(data.rows), 'g']].map(([name, f, c]) => { const [ms, v] = timeIt(f); return [name, ms, v, c]; });
    const mx = Math.max(...res.map(r => r[1]));
    $('[data-k="bars"]', box).innerHTML = res.map(r => '<div><span>' + r[0] + '</span><i class="' + r[3] + '" style="width:' + Math.max(1, r[1] / mx * 100) + '%"></i><b>' + r[1].toFixed(1) + ' ms</b></div>').join('');
    const same = res.every(r => r[2] === res[0][2]);
    $('.say', box).innerHTML = n.toLocaleString() + ' 局，SUM(score) WHERE day BETWEEN 10 AND 30 = ' + res[0][2].toLocaleString() + (same ? '，三种做法算出来一样。' : '，三种做法不一样？请告诉作者。') +
      ' 每种跑三遍取最快的一遍。浏览器自己也会做即时编译，把“一次一行”里的小函数优化掉一部分，所以差距通常比主线里的 Python 小；每次点的结果也会跳动。';
  };
  btnRow($('[data-k="n"]', box), NS.map(x => (x / 10000) + ' 万'), 1, i => { n = NS[i]; });
  $('[data-k="code"]', box).textContent = '“写成代码”这一种，是网页现场拼出来再交给浏览器的代码：\n\n' + src;
  box.addEventListener('click', e => { if (e.target.closest('[data-x="run"]')) run(); });
  $('.say', box).textContent = '还没跑。点“跑一下”。';
});
