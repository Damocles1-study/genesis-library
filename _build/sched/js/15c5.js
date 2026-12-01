/* ---------- 第五章：时钟中断和抢占 ---------- */
/* 时间片轮转：三个一直算的进程 + 一个每 30 毫秒醒一次、只要 1 毫秒的“打字”进程。返回时间线和统计 */
function rrTyping(q, s, T){
  const P = [{n: '甲', j: 0}, {n: '乙', j: 1}, {n: '丙', j: 2}], ty = {n: '打字', j: 3, state: 'sleep', wake: 5, need: 0, woke: 0};
  const queue = P.slice(); let t = 0, cur = null, last = null, left = 0, sw = 0, nsw = 0;
  const segs = [], resp = [], wakes = [];
  let guard = 0;
  while (t < T && guard++ < 100000) {
    if (ty.state === 'sleep' && ty.wake <= t + 1e-9) { ty.state = 'ready'; ty.woke = ty.wake; ty.need = 1; queue.push(ty); wakes.push(ty.woke); }
    if (!cur) {
      cur = queue.shift(); left = q;
      if (last && cur !== last) { segs.push({a: t, b: t + s, j: -1}); t += s; sw += s; nsw++; }
      last = cur; continue;
    }
    let run = left;
    if (cur === ty) run = Math.min(run, ty.need);
    if (ty.state === 'sleep') run = Math.min(run, Math.max(0, ty.wake - t));
    if (run <= 1e-9) { if (ty.state === 'sleep' && ty.wake <= t + 1e-9) continue; run = Math.min(left, 0.001); }
    const g = segs[segs.length - 1];
    if (g && g.j === cur.j && Math.abs(g.b - t) < 1e-9) g.b = t + run; else segs.push({a: t, b: t + run, j: cur.j});
    t += run; left -= run;
    if (cur === ty) { ty.need -= run; if (ty.need <= 1e-9) { resp.push(t - ty.woke); ty.state = 'sleep'; ty.wake = t + 29; cur = null; continue; } }
    if (left <= 1e-9) { queue.push(cur); cur = null; }
  }
  return {segs, sw, nsw, resp, wakes, T: t};
}
dev('#rrFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  let q = 10, s = .5;
  const go = () => {
    const r = rrTyping(q, s, 600), X0 = 10, W = 620, V = 150, sx = x => X0 + x / V * W;
    const shown = r.segs.filter(g => g.a < V).map(g => ({a: g.a, b: Math.min(g.b, V), j: g.j, t: g.j === 3 ? '字' : ''}));
    let h = barRow(shown, 20, 36, sx);
    r.wakes.filter(x => x < V).forEach(x => h += '<path d="M' + sx(x) + ' 64l-4 8h8z" fill="var(--l3)"/>');
    h += txt(X0, 92, '0', {a: 'start', s: 11, c: 'var(--ink-3)'}) + txt(X0 + W, 92, V + ' 毫秒', {a: 'end', s: 11, c: 'var(--ink-3)'}) + txt(sx(5) + 6, 92, '▲ 按键', {a: 'start', s: 11, c: 'var(--l3)'});
    svg.innerHTML = h;
    const avg = r.resp.reduce((a, b) => a + b, 0) / r.resp.length, mx = Math.max(...r.resp);
    kv(kvb, [['换人浪费', (r.sw / r.T * 100).toFixed(1) + '%'], ['按键后平均等', avg.toFixed(1) + ' 毫秒'], ['按键后最多等', mx.toFixed(1) + ' 毫秒'], ['600 毫秒里换人', r.nsw + ' 次']]);
    say.innerHTML = (r.sw / r.T > .1 ? '时间片太短：换人的灰色缝隙到处都是。' : mx > 60 ? '时间片太长：按下键以后要等前面三个进程各跑完一大段，超过 50 毫秒人就会觉得“卡”。' : '这个时间片还不错：浪费不多，按键后几十毫秒以内就有反应。') + '（灰色是换人，紫色的“字”是打字进程。）';
  };
  slider('rrQ', v => v + ' 毫秒', v => { q = v; go(); });
  slider('rrS', v => v + ' 毫秒', v => { s = v; go(); });
});
dev('#waitFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig);
  const go = () => {
    const n = Math.max(1, Math.min(40, +$('#wfN').value || 1)), q = Math.max(1, +$('#wfQ').value || 1), s = Math.max(0, +$('#wfS').value || 0);
    const total = (n - 1) * (q + s), X0 = 10, W = 620, T = total + q || 1, sx = x => X0 + x / T * W;
    const segs = []; let t = 0;
    for (let i = 0; i < n - 1; i++) { segs.push({a: t, b: t + s, j: -1}); t += s; segs.push({a: t, b: t + q, j: i % 3, t: q / T * W > 16 ? (i + 1) + '' : ''}); t += q; }
    segs.push({a: t, b: t + q, j: 3, t: '你'});
    svg.innerHTML = barRow(segs, 14, 34, sx) + txt(X0, 66, '你刚被换下来', {a: 'start', s: 11, c: 'var(--ink-3)'}) + txt(sx(total), 66, '轮到你', {s: 11, c: 'var(--l3)'});
    kv(kvb, [['最多等', total.toFixed(1) + ' ms'], ['公式', '(n − 1)(q + s)'], ['用户程序占', (q / (q + s) * 100).toFixed(1) + '%']]);
  };
  ['#wfN', '#wfQ', '#wfS'].forEach(id => $(id).addEventListener('input', go));
  go();
});
