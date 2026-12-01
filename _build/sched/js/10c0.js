/* ---------- 第零章 ---------- */
const JOBC = ['var(--l2)', 'var(--ter)', 'var(--l3)', 'var(--l1)', 'var(--red)', 'var(--gold)'];
/* 画一行时间条：segs = [{a, b, j, t}]，j 是第几个作业（-1 是空闲） */
function barRow(segs, y, h, sx, lab){
  let s = '';
  segs.forEach(g => { const w = sx(g.b) - sx(g.a); if (w <= 0) return; s += '<rect x="' + sx(g.a).toFixed(1) + '" y="' + y + '" width="' + w.toFixed(1) + '" height="' + h + '" fill="' + (g.j < 0 ? 'var(--paper-2)' : JOBC[g.j % JOBC.length]) + '" stroke="var(--card)" stroke-width=".6"/>'; if (g.t && w > 14) s += txt(sx(g.a) + w / 2, y + h / 2 + 4, g.t, {s: 11, c: 'var(--paper)', halo: false}); });
  return s + (lab ? txt(sx(0) - 6, y + h / 2 + 4, lab, {a: 'end', s: 12}) : '');
}
dev('#bareFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const JOBS = [{n: '游戏', len: 600}, {n: '作业', len: 50}, {n: '音乐', len: 100}];
  const ORD = [[0, 1, 2], [1, 2, 0], [2, 0, 1]];
  let ord = 0, q = 50;
  function draw(){
    const o = ORD[ord], X0 = 70, W = 550, T = 750, sx = t => X0 + t / T * W;
    let t = 0; const seq = [], end1 = {};
    o.forEach(i => { seq.push({a: t, b: t + JOBS[i].len, j: i, t: JOBS[i].n}); t += JOBS[i].len; end1[i] = t; });
    const left = JOBS.map(j => j.len), rr = [], end2 = {}; t = 0; const queue = o.slice();
    while (queue.length) { const i = queue.shift(); const d = Math.min(q, left[i]); rr.push({a: t, b: t + d, j: i, t: d >= 40 ? JOBS[i].n : ''}); t += d; left[i] -= d; if (left[i] > 0) queue.push(i); else end2[i] = t; }
    let h = barRow(seq, 30, 34, sx, '没有管家') + barRow(rr, 100, 34, sx, '轮流');
    [0, 250, 500, 750].forEach(x => { h += txt(sx(x), 160, x + '', {s: 11, c: 'var(--ink-3)'}); });
    [1].forEach(i => { h += '<path d="M' + sx(end1[i]) + ' 26v-8" stroke="var(--red)" stroke-width="2"/>' + txt(sx(end1[i]), 16, '作业做完', {s: 11, c: 'var(--red)'}); h += '<path d="M' + sx(end2[i]) + ' 138v8" stroke="var(--red)" stroke-width="2"/>' + txt(sx(end2[i]), 156, '作业做完', {s: 11, c: 'var(--red)'}); });
    svg.innerHTML = h;
    const avg = e => (e[0] + e[1] + e[2]) / 3;
    kv(kvb, [['作业做完（没有管家）', end1[1] + ' 下'], ['作业做完（轮流）', end2[1] + ' 下'], ['平均做完（没有管家）', Math.round(avg(end1)) + ' 下'], ['平均做完（轮流）', Math.round(avg(end2)) + ' 下']]);
    say.innerHTML = end2[1] < end1[1] ? '轮流的时候，只要 50 下的作业很快就做完了，不用等游戏。' : (end2[1] === end1[1] ? '作业排第一时，两种跑法它都做完得一样快。' : '作业排在最前面时，轮流反而让它晚了一点：轮流的好处是谁都不用等太久，不保证每个人都最快。');
  }
  $$('[data-o]', fig).forEach(b => b.addEventListener('click', () => { $$('[data-o]', fig).forEach(x => x.classList.toggle('on', x === b)); ord = +b.dataset.o; draw(); }));
  slider('bfQ', v => v + ' 下', v => { q = v; draw(); });
});
/* 多道程序：一个 CPU、一台设备，先来先用，不抢占 */
function multiSim(jobs){
  const st = jobs.map((p, i) => ({i, k: 0, left: p[0], done: null}));
  const cq = st.slice(), iq = []; let cpu = null, io = null, t = 0;
  const C = [], I = [];
  const put = (arr, j, t) => { const g = arr[arr.length - 1]; if (g && g.j === j && g.b === t) g.b = t + 1; else arr.push({a: t, b: t + 1, j}); };
  while (st.some(s => s.done === null) && t < 5000) {
    if (!cpu && cq.length) cpu = cq.shift();
    if (!io && iq.length) io = iq.shift();
    if (cpu) put(C, cpu.i, t);
    if (io) put(I, io.i, t);
    t++;
    [cpu, io].forEach((s, w) => { if (!s) return; s.left--; if (s.left <= 0) { s.k++; if (w === 0) cpu = null; else io = null; if (s.k < jobs[s.i].length) { s.left = jobs[s.i][s.k]; (s.k % 2 ? iq : cq).push(s); } else s.done = t; } });
  }
  return {C, I, end: t, ends: st.map(s => s.done)};
}
dev('#multiFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig), tb = $('#mfT');
  let jobs = [[10, 40, 10], [20, 30, 20]];
  const NAMES = ['A', 'B', 'C'];
  function table(){
    tb.innerHTML = '<tr><th>作业</th><th>C</th><th>I</th><th>C</th></tr>' + jobs.map((p, i) => '<tr><td><b style="color:' + JOBC[i] + '">' + NAMES[i] + '</b></td>' + p.map((v, k) => '<td><input type="number" min="1" max="200" value="' + v + '" data-j="' + i + '" data-k="' + k + '" style="width:4.2em"></td>').join('') + '</tr>').join('');
  }
  function draw(){
    let t = 0; const C = [], I = [];
    jobs.forEach((p, i) => p.forEach((d, k) => { (k % 2 ? I : C).push({a: t, b: t + d, j: i, t: NAMES[i]}); t += d; }));
    const single = t, m = multiSim(jobs);
    const busy = jobs.reduce((s, p) => s + p.filter((_, k) => k % 2 === 0).reduce((a, b) => a + b, 0), 0);
    const T = Math.max(single, m.end), X0 = 76, W = 544, sx = x => X0 + x / T * W;
    m.C.forEach(g => g.t = NAMES[g.j]); m.I.forEach(g => g.t = NAMES[g.j]);
    let h = txt(X0, 14, '单道', {a: 'start', s: 12, w: 1}) + barRow(C, 20, 24, sx, 'CPU') + barRow(I, 48, 24, sx, '设备');
    h += txt(X0, 98, '多道', {a: 'start', s: 12, w: 1}) + barRow(m.C, 104, 24, sx, 'CPU') + barRow(m.I, 132, 24, sx, '设备');
    const step = T > 300 ? 100 : T > 120 ? 50 : 20;
    for (let x = 0; x <= T; x += step) h += txt(sx(x), 176, x + '', {s: 11, c: 'var(--ink-3)'});
    h += '<path d="M' + sx(single) + ' 16v60" stroke="var(--red)" stroke-dasharray="3 3"/><path d="M' + sx(m.end) + ' 100v60" stroke="var(--red)" stroke-dasharray="3 3"/>';
    svg.innerHTML = h;
    kv(kvb, [['单道总时间', single + ' ms'], ['单道 CPU 利用率', (busy / single * 100).toFixed(1) + '%'], ['多道总时间', m.end + ' ms'], ['多道 CPU 利用率', (busy / m.end * 100).toFixed(1) + '%']]);
    say.innerHTML = '多道时各作业结束于：' + m.ends.map((e, i) => NAMES[i] + ' ' + e + ' ms').join('，') + '。CPU 一共忙 ' + busy + ' ms，两种跑法一样；省下来的，是 CPU 等设备的时间。';
  }
  tb.addEventListener('input', e => { const x = e.target; if (!x.dataset.j) return; const v = Math.max(1, Math.min(200, Math.round(+x.value) || 1)); jobs[+x.dataset.j][+x.dataset.k] = v; draw(); });
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; jobs = b.dataset.x === 'three' ? [[10, 40, 10], [20, 30, 20], [15, 20, 15]] : [[10, 40, 10], [20, 30, 20]]; table(); draw(); });
  table(); draw();
});
