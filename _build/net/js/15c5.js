/* ---------- 第五章 ---------- */
/* 三种自动重传：和主线第 5 步同一套规则。TD 发一帧，TP 单程，TA 发一个确认 */
function arqRun(kind, W, N, lose, TD, TP){
  const TA = 0.2, TO = 2 * (TD + TP) + 1;
  if (kind === 'stop') W = 1;
  const q = [], log = [], tos = [];
  let now = 0, free = 0, k = 0;
  const at = (t, f) => { q.push({t, k: k++, f}); };
  const st = {base: 0, next: 0, expect: 0, got: new Set(), acked: new Set(), timer: {}, sent: 0, tries: {}};
  const transmit = i => {
    const s = Math.max(now, free); free = s + TD; st.sent++;
    st.tries[i] = (st.tries[i] || 0) + 1;
    const lost = st.tries[i] === 1 && lose.has(i);
    log.push({d: 1, i, t0: s, t1: s + TD + TP, lost, re: st.tries[i] > 1});
    if (!lost) at(s + TD + TP, () => onFrame(i));
    const when = s + TD + TO; st.timer[i] = when; at(when, () => onTimeout(i, when));
  };
  const pump = () => { while (st.next < N && st.next < st.base + W) transmit(st.next++); };
  const onTimeout = (i, when) => {
    if (st.timer[i] !== when || i < st.base || st.acked.has(i)) return;
    tos.push({t: now, i});
    if (kind === 'sr') transmit(i); else for (let j = st.base; j < st.next; j++) transmit(j);
  };
  const sendAck = a => { log.push({d: 0, i: a, t0: now, t1: now + TA + TP}); at(now + TA + TP, () => onAck(a)); };
  const onFrame = i => {
    if (kind === 'sr') { if (i < st.expect + W) { st.got.add(i); while (st.got.has(st.expect)) st.expect++; } sendAck(i); }
    else { if (i === st.expect) st.expect++; if (st.expect > 0) sendAck(st.expect - 1); }
  };
  const onAck = a => {
    if (kind === 'sr') { st.acked.add(a); while (st.acked.has(st.base)) st.base++; }
    else if (a >= st.base) st.base = a + 1;
    pump();
  };
  pump();
  let guard = 0;
  while (q.length && guard++ < 5000) { q.sort((a, b) => a.t - b.t || a.k - b.k); const e = q.shift(); now = e.t; e.f(); }
  const end = Math.max(...log.map(x => x.t1));
  return {log, tos, end, sent: st.sent};
}
dev('#arqFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig), lb = $('.lossbox', fig);
  const N = 8, TD = 1, TP = 2.5;
  let kind = 'stop', W = 4;
  const lose = new Set([2]);
  lb.innerHTML = '<span style="font-size:13px;color:var(--ink-3)">第一次发会丢的帧：</span>' + Array.from({length: N}, (_, i) => '<button class="btn' + (lose.has(i) ? ' on' : '') + '" data-l="' + i + '" style="min-width:2.2em;padding:0 6px">' + i + '</button>').join('');
  lb.addEventListener('click', e => { const b = e.target.closest('[data-l]'); if (!b) return; const i = +b.dataset.l; if (lose.has(i)) lose.delete(i); else lose.add(i); b.classList.toggle('on', lose.has(i)); draw(); });
  function draw(){
    const r = arqRun(kind, W, N, lose, TD, TP), XA = 150, XB = 500, H = 440, sy = t => 24 + t / r.end * (H - 30);
    let h = '<path d="M' + XA + ' 16V' + H + 'M' + XB + ' 16V' + H + '" stroke="var(--ink-3)" stroke-width="2"/>' + txt(XA, 12, '甲', {s: 13, w: true}) + txt(XB, 12, '乙', {s: 13, w: true});
    r.log.forEach(x => {
      const y0 = sy(x.t0), y1 = sy(x.t1);
      if (x.d) {
        const col = x.re ? 'var(--red)' : 'var(--main)';
        if (x.lost) { const mx = (XA + XB) / 2, my = (y0 + y1) / 2; h += '<path d="M' + XA + ' ' + y0.toFixed(1) + 'L' + mx + ' ' + my.toFixed(1) + '" stroke="' + col + '" stroke-width="1.6" stroke-dasharray="4 3"/>' + txt(mx + 8, my + 4, '✕', {s: 14, c: 'var(--red)', w: true}); }
        else h += '<path d="M' + XA + ' ' + y0.toFixed(1) + 'L' + XB + ' ' + y1.toFixed(1) + '" stroke="' + col + '" stroke-width="1.6"/>';
        h += txt(XA - 8, y0 + 4, x.i + (x.re ? ' 重' : ''), {a: 'end', s: 11, c: col, w: x.re});
      } else {
        h += '<path d="M' + XB + ' ' + y0.toFixed(1) + 'L' + XA + ' ' + y1.toFixed(1) + '" stroke="var(--ter)" stroke-width="1.2" stroke-dasharray="1 0"/>' + txt(XB + 8, y0 + 4, '确认 ' + x.i, {a: 'start', s: 10.5, c: 'var(--ter)'});
      }
    });
    r.tos.forEach(o => { h += txt(XA - 58, sy(o.t) + 4, '超时', {a: 'end', s: 10, c: 'var(--red)'}); });
    svg.innerHTML = h;
    const busy = N * TD;
    kv(kvb, [['送完 8 帧用了', r.end.toFixed(1) + ' 个单位'], ['数据帧一共发了', r.sent + ' 次'], ['线忙的时间', Math.round(busy / r.end * 100) + '%']]);
    say.innerHTML = (kind === 'stop' ? '停等：每发一帧都要等一个来回，线大部分时间空着。' : kind === 'gbn' ? '回退 N：丢了一帧，乙把后面先到的都扔了（只发重复的确认），甲超时后从丢的那帧起全部重发（红色）。' : '选择重传：乙把后面先到的帧先存着，各自确认；甲只重发丢的那一帧（红色）。') + (lose.size ? '' : ' 现在一帧都不丢，点上面的号码让几帧丢掉。');
    $('#afW').disabled = kind === 'stop';
  }
  $$('[data-k]', fig).forEach(b => b.addEventListener('click', () => { $$('[data-k]', fig).forEach(x => x.classList.toggle('on', x === b)); kind = b.dataset.k; draw(); }));
  slider('afW', v => v + ' 帧', v => { W = v; draw(); });
});
dev('#utilFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  let D = 4, P = 20, W = 7, n = 3;
  function draw(){
    const T = D + 2 * P, U = Math.min(1, W * D / T), Wmin = Math.ceil(T / D);
    const X0 = 20, Wd = 600, sx = t => X0 + t / T * Wd;
    let h = '<rect x="' + X0 + '" y="30" width="' + Wd + '" height="34" fill="var(--paper-2)" stroke="var(--rule)"/>';
    for (let i = 0; i < Math.min(W, Wmin); i++) h += '<rect x="' + sx(i * D).toFixed(1) + '" y="30" width="' + (sx(D) - X0 - 1).toFixed(1) + '" height="34" fill="var(--main)"/>';
    h += txt(X0, 22, '一个周期（发一帧 + 一个来回）= ' + T + ' 毫秒', {a: 'start', s: 12}) + txt(X0, 86, '紫红：线在发数据', {a: 'start', s: 11, c: 'var(--ink-3)'});
    svg.innerHTML = h;
    const gbn = 2 ** n - 1, sr = 2 ** (n - 1);
    kv(kvb, [['停等的利用率', (D / T * 100).toFixed(1) + '%'], ['窗口 ' + W + ' 的利用率', (U * 100).toFixed(1) + '%'], ['跑满至少要窗口', Wmin + ' 帧'], [n + ' 位序号允许的窗口', '回退 N ≤ ' + gbn + '，选择重传 ≤ ' + sr]]);
    say.innerHTML = (W > gbn ? '<b style="color:var(--red)">窗口 ' + W + ' 超过了 ' + n + ' 位序号的上限，回退 N 和选择重传都会把新帧当成旧帧。</b>' : W > sr ? '窗口 ' + W + ' 对回退 N 可以，对选择重传太大了（新旧两个接收窗口会重叠）。' : '这个窗口两种协议都可以用。') + (U >= 1 ? ' 线已经跑满了。' : ' 线还有 ' + Math.round((1 - U) * 100) + '% 的时间空着：要么加大窗口，要么帧发得慢一点（帧更长）。');
  }
  slider('ufD', v => v + ' 毫秒', v => { D = v; draw(); });
  slider('ufP', v => v + ' 毫秒', v => { P = v; draw(); });
  slider('ufW', v => v + ' 帧', v => { W = v; draw(); });
  slider('ufN', v => v + ' 位（0～' + (2 ** v - 1) + '）', v => { n = v; draw(); });
});
