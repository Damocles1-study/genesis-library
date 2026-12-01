/* ---------- 第二十七章：磁盘调度 ---------- */
/* 和主线第 27 步的 dsched 一样：SCAN 走到尽头，C-SCAN 回程计入距离 */
function dschedJS(reqs, start, alg, up, maxc){
  let pos = start, d = up ? 1 : -1, dist = 0;
  const todo = reqs.slice(), order = [], path = [{c: start, r: false}];
  let guard = 0;
  while (todo.length && guard++ < 1000) {
    let nxt;
    if (alg === 'FCFS') nxt = todo[0];
    else if (alg === 'SSTF') nxt = todo.reduce((a, c) => Math.abs(c - pos) < Math.abs(a - pos) || (Math.abs(c - pos) === Math.abs(a - pos) && c < a) ? c : a);
    else {
      const ahead = todo.filter(c => (c - pos) * d >= 0);
      if (ahead.length) nxt = ahead.reduce((a, c) => Math.abs(c - pos) < Math.abs(a - pos) ? c : a);
      else if (alg === 'SCAN' || alg === 'LOOK') {
        if (alg === 'SCAN') { const e = d > 0 ? maxc : 0; dist += Math.abs(e - pos); pos = e; path.push({c: e, r: false, edge: true}); }
        d = -d; continue;
      } else {
        if (alg === 'CSCAN') {
          const e = d > 0 ? maxc : 0, b = d > 0 ? 0 : maxc;
          dist += Math.abs(e - pos) + Math.abs(e - b);
          path.push({c: e, r: false, edge: true}); path.push({c: b, r: false, jump: true});
          pos = b;
        } else {
          const far = d > 0 ? Math.min(...todo) : Math.max(...todo);
          dist += Math.abs(pos - far);
          path.push({c: far, r: true, jump: true});
          pos = far; order.push(far); todo.splice(todo.indexOf(far), 1);
        }
        continue;
      }
    }
    dist += Math.abs(nxt - pos); pos = nxt; order.push(nxt); todo.splice(todo.indexOf(nxt), 1);
    path.push({c: nxt, r: true});
  }
  return {order, dist, path};
}
dev('#diskFig', fig => {
  const svg = $('svg', fig), out = $('.kv', fig), say = $('.say', fig);
  const qIn = $('.dq', fig), sIn = $('.ds', fig), mIn = $('.dm', fig);
  const ALGS = ['FCFS', 'SSTF', 'SCAN', 'CSCAN', 'LOOK', 'CLOOK'];
  const NOTE = {
    FCFS: '按到达顺序，磁头被支得来回跑。',
    SSTF: '每次去最近的。注意它不看方向：要是近处不断来新请求，远处的会一直等。',
    SCAN: '沿着方向走到磁盘尽头才掉头（虚线是没有请求的空跑）。',
    CSCAN: '只朝一个方向服务；到尽头后直接回到另一端（回程这里算进距离）。',
    LOOK: '和 SCAN 一样，但走到这个方向最远的请求就掉头。',
    CLOOK: '和 C-SCAN 一样，但到最远的请求就跳到另一侧最远的请求。'
  };
  let alg = 2, up = true;
  btnRow($('[data-k="dir"]', fig), ['往大的方向走', '往小的方向走'], 0, i => { up = !i; draw(); });
  btnRow($('[data-k="alg"]', fig), ALGS, 2, i => { alg = i; draw(); });
  [qIn, sIn, mIn].forEach(e => e.addEventListener('input', draw));
  function draw(){
    const maxc = Math.max(10, Math.min(999, parseInt(mIn.value, 10) || 199));
    const start = Math.max(0, Math.min(maxc, parseInt(sIn.value, 10) || 0));
    const reqs = (qIn.value.match(/\d+/g) || []).map(Number).filter(c => c <= maxc).slice(0, 30);
    if (!reqs.length) { svg.innerHTML = txt(320, 150, '请输入几个柱面号'); out.innerHTML = ''; say.textContent = ''; return; }
    const A = ALGS[alg], R = dschedJS(reqs, start, A, up, maxc);
    const x0 = 24, W = 640 - 2 * x0, X = c => x0 + c / maxc * W;
    const n = R.path.length, H = 300, y0 = 34, dy = Math.min(28, (H - y0 - 12) / Math.max(1, n - 1));
    let s = '<line x1="' + x0 + '" y1="20" x2="' + (x0 + W) + '" y2="20" stroke="var(--ink-3)"/>';
    [0, Math.round(maxc / 4), Math.round(maxc / 2), Math.round(maxc * 3 / 4), maxc].forEach(c => { s += '<line x1="' + X(c) + '" y1="16" x2="' + X(c) + '" y2="24" stroke="var(--ink-3)"/>' + txt(X(c), 12, c, {s: 10, c: 'var(--ink-3)'}); });
    reqs.forEach(c => { s += '<line x1="' + X(c) + '" y1="24" x2="' + X(c) + '" y2="' + H + '" stroke="var(--rule)" stroke-dasharray="2 4"/>'; });
    for (let i = 1; i < n; i++) {
      const a = R.path[i - 1], b = R.path[i];
      const ya = y0 + (i - 1) * dy, yb = y0 + i * dy;
      s += '<line x1="' + X(a.c).toFixed(1) + '" y1="' + ya.toFixed(1) + '" x2="' + X(b.c).toFixed(1) + '" y2="' + yb.toFixed(1) + '" stroke="' + (b.jump ? 'var(--ter)' : 'var(--main)') + '" stroke-width="2"' + (b.r && !b.jump ? '' : ' stroke-dasharray="5 4"') + '/>';
    }
    R.path.forEach((p, i) => {
      const y = y0 + i * dy;
      s += '<circle cx="' + X(p.c).toFixed(1) + '" cy="' + y.toFixed(1) + '" r="' + (i === 0 ? 5 : p.r ? 4 : 3) + '" fill="' + (i === 0 ? 'var(--ter)' : p.r ? 'var(--main)' : 'var(--card)') + '" stroke="var(--main)"/>';
      s += txt(X(p.c) + (X(p.c) > 600 ? -8 : 8), y + 4, p.c, {s: 11, a: X(p.c) > 600 ? 'end' : 'start'});
    });
    svg.innerHTML = s;
    kv(out, [['服务顺序', R.order.join(' ')], ['一共移动', R.dist + ' 道'], ['平均寻道长度', (R.dist / reqs.length).toFixed(1)]]);
    say.textContent = NOTE[A];
  }
  draw();
});
