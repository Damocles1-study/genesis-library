/* ---------- 第十章：锁 ---------- */
/* 两个线程抢一把锁。cores 个核；mode = spin / sleep；C 临界区长度。返回每个核的时间线和统计 */
function lockSim(cores, mode, C){
  const W = 20, K = 6, Q = 25, SW = 3;
  const T = [0, 1].map(j => ({j, ph: 'work', left: W, it: 0, st: 'ready'}));
  const ready = T.slice(), waiters = [];
  const core = Array.from({length: cores}, () => ({cur: null, sl: 0, sw: 0, segs: []}));
  let owner = -1, t = 0, wasted = 0, nsw = 0;
  const put = (c, kind, j) => { const g = c.segs[c.segs.length - 1]; if (g && g.k === kind && g.j === j && g.b === t) g.b++; else c.segs.push({a: t, b: t + 1, k: kind, j}); };
  while (T.some(x => x.st !== 'done') && t < 4000) {
    core.forEach(c => {
      if (c.sw > 0) { c.sw--; put(c, 'sw', -1); return; }
      if (!c.cur) { c.cur = ready.shift() || null; c.sl = 0; if (c.cur) { c.cur.st = 'run'; } else { put(c, 'idle', -1); return; } }
      const x = c.cur;
      if (x.ph === 'want') {
        if (owner < 0) { owner = x.j; x.ph = 'cs'; x.left = C; }
        else if (mode === 'spin') { wasted++; put(c, 'spin', x.j); c.sl++; if (c.sl >= Q) { x.st = 'ready'; ready.push(x); c.cur = null; c.sw = SW; nsw++; } return; }
        else { x.st = 'blk'; waiters.push(x); c.cur = null; c.sw = SW; nsw++; put(c, 'sw', -1); return; }
      }
      put(c, x.ph, x.j); x.left--; c.sl++;
      if (x.left <= 0) {
        if (x.ph === 'work') { x.ph = 'want'; }
        else {
          owner = -1; x.it++;
          if (waiters.length) { const w = waiters.shift(); owner = w.j; w.ph = 'cs'; w.left = C; w.st = 'ready'; ready.push(w); }
          if (x.it >= K) { x.st = 'done'; c.cur = null; c.sw = SW; nsw++; return; }
          x.ph = 'work'; x.left = W;
        }
      }
      if (c.sl >= Q && c.cur) { if (ready.length) { x.st = 'ready'; ready.push(x); c.cur = null; c.sw = SW; nsw++; } else c.sl = 0; }
    });
    t++;
  }
  return {core, t, wasted, nsw};
}
dev('#lockFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  let nc = 1, mode = 'spin', C = 30;
  btnRow($('[data-k="core"]', fig), ['一个核', '两个核'], 0, i => { nc = i + 1; draw(); });
  btnRow($('[data-k="mode"]', fig), ['自旋锁', '睡眠锁'], 0, i => { mode = i ? 'sleep' : 'spin'; draw(); });
  function draw(){
    const r = lockSim(nc, mode, C), X0 = 44, Wd = 590, sx = x => X0 + x / Math.max(r.t, 1) * Wd;
    let h = '<defs><pattern id="hatchL" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="5" height="5" fill="var(--card)"/><line x1="0" y1="0" x2="0" y2="5" stroke="var(--red)" stroke-width="2"/></pattern></defs>';
    r.core.forEach((c, k) => {
      const y = 8 + k * 30;
      h += txt(X0 - 6, y + 15, '核' + (k + 1), {a: 'end', s: 11.5});
      c.segs.forEach(g => { const w = sx(g.b) - sx(g.a); const fill = g.k === 'spin' ? 'url(#hatchL)' : g.k === 'sw' ? 'var(--ink-3)' : g.k === 'idle' ? 'var(--paper-2)' : JOBC[g.j]; h += '<rect x="' + sx(g.a).toFixed(1) + '" y="' + y + '" width="' + Math.max(.3, w).toFixed(1) + '" height="22" fill="' + fill + '"' + (g.k === 'work' ? ' opacity=".45"' : '') + '/>'; });
    });
    const yb = 8 + nc * 30 + 4;
    h += '<rect x="' + X0 + '" y="' + yb + '" width="10" height="10" fill="var(--l2)" opacity=".45"/>' + txt(X0 + 14, yb + 9, '浅色：别的活', {a: 'start', s: 10.5}) + '<rect x="' + (X0 + 110) + '" y="' + yb + '" width="10" height="10" fill="var(--l2)"/>' + txt(X0 + 124, yb + 9, '深色：临界区（蓝 A、棕 B）', {a: 'start', s: 10.5});
    svg.setAttribute('viewBox', '0 0 640 ' + (yb + 16));
    svg.innerHTML = h;
    kv(kvb, [['一共', r.t + ' 拍'], ['转圈浪费', r.wasted + ' 拍'], ['换人', r.nsw + ' 次']]);
    say.innerHTML = mode === 'spin' ? (nc === 1 ? '一个核上转圈：拿锁的人根本跑不了，等的人要转完整个时间片（25 拍）。' : '两个核上转圈：拿锁的人在另一个核上很快出来，等的人只转一小会儿。临界区越短越划算。') : (nc === 1 ? '睡眠锁：拿不到就让出 CPU，没有浪费，代价是多换几次人（每次 3 拍）。' : '两个核上睡眠：等的人睡下、再被叫醒，各要换一次人。临界区很短时，这比转几圈还贵。');
  }
  slider('lkC', v => v + ' 拍', v => { C = v; draw(); });
});
