/* ---------- 第七章：团团的心情、自动机试验台 ---------- */
/* 画一张状态图：S = [{n, x, y, acc}], E = [[from, to, label]], cur = 当前状态下标, hiE = 刚走过的边 */
function stateDiagram(svg, S, E, cur, hiE, idp){
  let h = arrowDefs(idp + 'A', 'var(--ink-3)') + arrowDefs(idp + 'H', 'var(--main)');
  const pairs = {};
  E.forEach(e => { const k = Math.min(e[0], e[1]) + '-' + Math.max(e[0], e[1]); pairs[k] = (pairs[k] || 0) + 1; });
  const seenLoop = {};
  E.forEach((e, k) => {
    const [a, b, lab] = e, hi = hiE === k, col = hi ? 'var(--main)' : 'var(--ink-3)', mk = 'url(#' + idp + (hi ? 'H' : 'A') + ')';
    if (a === b) { const n = seenLoop[a] = (seenLoop[a] || 0) + 1, { x, y } = S[a], up = n === 1 ? -1 : 1; h += '<path d="M' + (x - 10) + ' ' + (y + up * 20) + ' C' + (x - 26) + ' ' + (y + up * 58) + ' ' + (x + 26) + ' ' + (y + up * 58) + ' ' + (x + 10) + ' ' + (y + up * 21) + '" fill="none" stroke="' + col + '" stroke-width="' + (hi ? 2.4 : 1.5) + '" marker-end="' + mk + '"/>' + txt(x, y + up * 54 + (up > 0 ? 10 : 0), lab, {s: 12, c: col}); return; }
    const A = S[a], B = S[b], dx = B.x - A.x, dy = B.y - A.y, d = Math.hypot(dx, dy), ux = dx / d, uy = dy / d;
    const two = pairs[Math.min(a, b) + '-' + Math.max(a, b)] > 1, bend = two ? 22 : 0;
    const x1 = A.x + ux * 24, y1 = A.y + uy * 24, x2 = B.x - ux * 26, y2 = B.y - uy * 26, mx = (x1 + x2) / 2 - uy * bend, my = (y1 + y2) / 2 + ux * bend;
    h += '<path d="M' + x1.toFixed(1) + ' ' + y1.toFixed(1) + ' Q' + mx.toFixed(1) + ' ' + my.toFixed(1) + ' ' + x2.toFixed(1) + ' ' + y2.toFixed(1) + '" fill="none" stroke="' + col + '" stroke-width="' + (hi ? 2.4 : 1.5) + '" marker-end="' + mk + '"/>';
    h += txt((x1 + x2) / 2 - uy * (bend + 10), (y1 + y2) / 2 + ux * (bend + 10) + 4, lab, {s: 12, c: col});
  });
  S.forEach((s, i) => {
    const on = i === cur;
    h += '<circle cx="' + s.x + '" cy="' + s.y + '" r="22" fill="' + (on ? 'var(--main)' : 'var(--card)') + '" stroke="var(--ink-2)" stroke-width="1.5"/>';
    if (s.acc) h += '<circle cx="' + s.x + '" cy="' + s.y + '" r="17" fill="none" stroke="' + (on ? 'var(--paper)' : 'var(--ink-2)') + '" stroke-width="1.3"/>';
    if (s.start) h += '<path d="M' + (s.x - 52) + ' ' + s.y + 'H' + (s.x - 25) + '" stroke="var(--ink-2)" stroke-width="1.5" marker-end="url(#' + idp + 'A)"/>';
    h += txt(s.x, s.y + 5, s.n, {s: 13, w: true, c: on ? 'var(--paper)' : 'var(--ink)', halo: false});
  });
  svg.innerHTML = h;
}
dev('#fsmFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const S = [{n: '睡', x: 90, y: 130, start: true}, {n: '逛', x: 280, y: 60}, {n: '追', x: 520, y: 70}, {n: '逃', x: 400, y: 200}];
  const E = [[0, 1, '天黑'], [1, 0, '天亮'], [1, 2, '看见你'], [2, 1, '看不见'], [2, 3, '被打'], [1, 3, '被打'], [3, 1, '跑远了'], [2, 0, '天亮'], [3, 0, '天亮']];
  const EV = ['天黑', '天亮', '看见你', '看不见', '被打', '跑远了'];
  const SAY = ['呼……呼……', '东看看，西看看。', '站住！别跑！', '哇，好疼，快跑！'];
  let cur = 0, last = -1, hist = ['睡'];
  const evb = $('[data-k="ev"]', fig);
  function draw(){
    stateDiagram(svg, S, E, cur, last, 'fsm');
    evb.innerHTML = EV.map(ev => { const ok = E.some(e => e[0] === cur && e[2] === ev); return '<button class="btn" data-ev="' + ev + '"' + (ok ? '' : ' style="opacity:.4"') + '>' + ev + '</button>'; }).join('') + '<button class="btn" data-ev="">重来</button>';
    say.innerHTML = '团团现在：<b>' + S[cur].n + '</b>。“' + SAY[cur] + '”<br><small class="dim">走过的状态：' + hist.slice(-12).join(' → ') + '</small>';
  }
  evb.addEventListener('click', e => {
    const b = e.target.closest('[data-ev]'); if (!b) return;
    const ev = b.dataset.ev;
    if (!ev) { cur = 0; last = -1; hist = ['睡']; draw(); return; }
    const k = E.findIndex(x => x[0] === cur && x[2] === ev);
    if (k < 0) { draw(); say.innerHTML = '团团在“' + S[cur].n + '”的时候碰到“' + ev + '”：表里没有这一格，它不理会。<br>' + say.innerHTML; return; }
    cur = E[k][1]; last = k; hist.push(S[cur].n); draw();
  });
  draw();
});
dev('#dfaFig', fig => {
  const svg = $('svg', fig), inp = $('[data-k="in"]', fig), tape = $('[data-k="tape"]', fig), say = $('.say', fig);
  const M = [
    {t: '被 3 整除（二进制）', sig: '01', S: [{n: '余0', x: 140, y: 120, start: true, acc: true}, {n: '余1', x: 320, y: 120}, {n: '余2', x: 500, y: 120}], d: (q, c) => (2 * q + +c) % 3, ex: '1001',
      note: '状态是“到目前为止读到的数除以 3 的余数”。'},
    {t: '1 的个数是偶数', sig: '01', S: [{n: '偶', x: 220, y: 120, start: true, acc: true}, {n: '奇', x: 420, y: 120}], d: (q, c) => c === '1' ? 1 - q : q, ex: '10110', note: '只要记住 1 的个数是奇是偶。奇偶校验（《地基》第八章）就是这台机器。'},
    {t: '以 ab 结尾', sig: 'ab', S: [{n: '无', x: 130, y: 130, start: true}, {n: 'a', x: 320, y: 130}, {n: 'ab', x: 510, y: 130, acc: true}], d: (q, c) => c === 'a' ? 1 : (q === 1 ? 2 : 0), ex: 'abbab', note: '状态记的是“结尾已经对上了几个字”。它是第二层那台不确定的自动机用子集构造变出来的。'},
    {t: '0 偶、1 奇', sig: '01', S: [{n: '偶偶', x: 160, y: 60, start: true}, {n: '偶奇', x: 480, y: 60, acc: true}, {n: '奇偶', x: 160, y: 180}, {n: '奇奇', x: 480, y: 180}], d: (q, c) => c === '0' ? q ^ 2 : q ^ 1, ex: '0110', note: '状态记两个奇偶性（0 的、1 的）。'}
  ];
  let m = 0, pos = 0, q = 0, lastE = -1, timer = 0;
  const edges = () => { const A = M[m], E = []; A.S.forEach((_, s) => { const by = {}; A.sig.split('').forEach(c => { const t = A.d(s, c); (by[t] = by[t] || []).push(c); }); Object.keys(by).forEach(t => E.push([s, +t, by[t].join(',')])); }); return E; };
  btnRow($('[data-k="pick"]', fig), M.map(a => a.t), 0, i => { m = i; inp.value = M[i].ex; reset(); });
  function reset(){ clearInterval(timer); pos = 0; q = 0; lastE = -1; draw(); say.innerHTML = M[m].note + ' 字母表：' + M[m].sig.split('').join('、') + '。'; }
  function draw(){
    const E = edges();
    stateDiagram(svg, M[m].S, E, q, lastE, 'dfa');
    const s = inp.value;
    tape.innerHTML = s.split('').map((c, i) => '<span style="' + (i < pos ? 'color:var(--ink-3)' : i === pos ? 'color:var(--red);font-weight:700;text-decoration:underline' : '') + '">' + esc(c) + '</span>').join(' ') || '（空串）';
  }
  function stepOnce(){
    const A = M[m], s = inp.value;
    if (pos >= s.length) return true;
    const c = s[pos];
    if (!A.sig.includes(c)) { say.innerHTML = '“' + esc(c) + '”不在字母表里，这台机器不认识它：<b>不认</b>。'; pos = s.length; return 'bad'; }
    const t = A.d(q, c); lastE = edges().findIndex(e => e[0] === q && e[1] === t); q = t; pos++;
    return pos >= s.length;
  }
  function verdict(){ const A = M[m]; say.innerHTML = '读完了，停在“' + A.S[q].n + '”。' + (A.S[q].acc ? '这是接受状态（双圈）：<b>认</b>。' : '这不是接受状态：<b>不认</b>。') + (m === 0 && /^[01]+$/.test(inp.value) ? '（' + inp.value + ' 是十进制的 ' + parseInt(inp.value, 2) + '。）' : ''); }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'list') {
      const A = M[m], L = A.sig === 'ab' ? 4 : 5, out = [];
      for (let len = 0; len <= L; len++) for (let k = 0; k < 2 ** len; k++) { const s = Array.from({length: len}, (_, i) => A.sig[(k >> (len - 1 - i)) & 1]).join(''); let st = 0; for (const c of s) st = A.d(st, c); if (A.S[st].acc) out.push(s || 'ε'); }
      say.innerHTML = '长度不超过 ' + L + ' 的字串里，它认 ' + out.length + ' 个：' + out.slice(0, 40).join('、') + (out.length > 40 ? '……' : '') + '。（ε 表示空串。）';
      return;
    }
    if (pos >= inp.value.length || b.dataset.x === 'run') { pos = 0; q = 0; lastE = -1; }
    clearInterval(timer);
    if (b.dataset.x === 'run') { let r; do { r = stepOnce(); } while (r === false); draw(); if (r !== 'bad') verdict(); return; }
    const r = stepOnce(); draw();
    if (r === true) verdict(); else if (r !== 'bad') say.innerHTML = '读了“' + esc(inp.value[pos - 1]) + '”，走到“' + M[m].S[q].n + '”。再点一步。';
  });
  inp.addEventListener('input', () => { clearInterval(timer); pos = 0; q = 0; lastE = -1; draw(); });
  reset();
});
