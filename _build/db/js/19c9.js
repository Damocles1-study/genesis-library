/* ---------- 第九章 · 缓冲池 ---------- */
// 通用的替换模拟：页框位置固定，返回每一步的快照。policy：FIFO LRU CLOCK LRU2 MRU OPT
function bufSim(trace, cap, policy){
  const fr = new Array(cap).fill(null), last = {}, hist = {}, load = {}, ref = {};
  let hand = 0, hits = 0;
  const steps = [];
  const nextUse = i => { const nx = new Array(trace.length), pos = {}; for (let k = trace.length - 1; k >= 0; k--) { nx[k] = pos[trace[k]] === undefined ? 1e9 : pos[trace[k]]; pos[trace[k]] = k; } return nx; };
  const NX = policy === 'OPT' ? nextUse() : null, nxt = {};
  trace.forEach((p, t) => {
    let hit = fr.includes(p), out = null, slot = -1;
    if (hit) hits++;
    else {
      slot = fr.indexOf(null);
      if (slot < 0) {
        const cand = fr.map((x, i) => i);
        if (policy === 'FIFO') slot = cand.reduce((a, i) => load[fr[i]] < load[fr[a]] ? i : a, 0);
        else if (policy === 'LRU') slot = cand.reduce((a, i) => last[fr[i]] < last[fr[a]] ? i : a, 0);
        else if (policy === 'MRU') slot = cand.reduce((a, i) => last[fr[i]] > last[fr[a]] ? i : a, 0);
        else if (policy === 'LRU2') { const k2 = x => hist[x].length > 1 ? hist[x][0] : -1; slot = cand.reduce((a, i) => (k2(fr[i]) < k2(fr[a]) || (k2(fr[i]) === k2(fr[a]) && last[fr[i]] < last[fr[a]])) ? i : a, 0); }
        else if (policy === 'OPT') slot = cand.reduce((a, i) => nxt[fr[i]] > nxt[fr[a]] ? i : a, 0);
        else { while (ref[fr[hand]]) { ref[fr[hand]] = 0; hand = (hand + 1) % cap; } slot = hand; }
        out = fr[slot];
      }
      fr[slot] = p; load[p] = t;
      if (policy === 'CLOCK') hand = (slot + 1) % cap;
    }
    last[p] = t; hist[p] = (hist[p] || []).concat([t]).slice(-2); ref[p] = 1;
    if (NX) nxt[p] = NX[t];
    steps.push({p, hit, out, slot, fr: fr.slice(), ref: fr.map(x => x !== null && ref[x] ? 1 : 0), hand});
  });
  return {steps, hits};
}

dev('#bufFig', box => {
  const P = ['FIFO', 'LRU', 'CLOCK', 'OPT'], PN = ['先进先出', '最久没用', '时钟', '最优（知道未来）'];
  let pol = 1, cap = 3, at = 0, seq = [];
  const parse = () => { seq = $('[data-k="seq"]', box).value.split(/[\s,，]+/).filter(Boolean).slice(0, 30); };
  const draw = () => {
    const {steps} = bufSim(seq, cap, P[pol]);
    $('[data-k="trace"]', box).innerHTML = seq.map((p, i) => '<span class="' + (i < at ? (steps[i].hit ? 'hit' : 'miss') : i === at ? 'on' : 'dim') + '">' + esc(p) + '</span>').join('');
    let t = '<table class="tl"><tr><th></th>' + seq.map((p, i) => '<th>' + (i < at ? esc(p) : '') + '</th>').join('') + '</tr>';
    for (let f = 0; f < cap; f++) {
      t += '<tr><th>格 ' + (f + 1) + '</th>';
      seq.forEach((p, i) => {
        if (i >= at) { t += '<td></td>'; return; }
        const s = steps[i], x = s.fr[f], mark = P[pol] === 'CLOCK' && s.ref[f] ? '*' : '', hd = P[pol] === 'CLOCK' && s.hand === f ? '▲' : '';
        t += '<td class="ins" style="padding:0 4px;text-align:center;border:1px solid var(--rule);' + (s.slot === f ? 'background:color-mix(in srgb,var(--red) 18%,var(--card))' : s.hit && x === s.p ? 'background:color-mix(in srgb,var(--grn) 22%,var(--card))' : '') + '">' + (x === null ? '' : esc(x) + mark) + '<small style="color:var(--main)">' + hd + '</small></td>';
      });
      t += '</tr>';
    }
    t += '<tr><th>赶走</th>' + seq.map((p, i) => '<td class="ins" style="padding:0 4px;text-align:center;color:var(--red)">' + (i < at && steps[i].out !== null ? esc(steps[i].out) : '') + '</td>').join('') + '</tr></table>';
    $('[data-k="frames"]', box).innerHTML = t;
    const done = steps.slice(0, at), h = done.filter(s => s.hit).length;
    let say = '';
    if (at === 0) say = '还没开始。点“下一步”。';
    else {
      const s = steps[at - 1];
      say = '第 ' + at + ' 次读页 ' + esc(s.p) + '：' + (s.hit ? '<span class="ok">命中</span>。' : '<span class="no">不命中</span>，' + (s.out === null ? '放进空格子 ' + (s.slot + 1) + '。' : '请出页 ' + esc(s.out) + '，放进格 ' + (s.slot + 1) + '。'));
      say += ' 到现在命中 ' + h + ' / ' + at + ' 次。';
      if (at === seq.length) say += ' 走完了。四种办法的命中次数：' + P.map((x, i) => PN[i] + ' ' + bufSim(seq, cap, x).hits).join('，') + '。';
    }
    $('.say', box).innerHTML = say;
  };
  btnRow($('[data-k="pol"]', box), PN, pol, i => { pol = i; draw(); });
  $('[data-k="seq"]', box).addEventListener('input', () => { parse(); at = 0; draw(); });
  $('[data-x="step"]', box).onclick = () => { if (at < seq.length) at++; draw(); };
  $('[data-x="all"]', box).onclick = () => { at = seq.length; draw(); };
  $('[data-x="reset"]', box).onclick = () => { at = 0; draw(); };
  parse();
  slider('bufN', v => { cap = v; at = Math.min(at, seq.length); return v + ' 个'; }, () => draw());
});

dev('#floodFig', box => {
  const r = rng(9), pick = n => Math.floor(r() * n);
  const point = () => r() < 0.8 ? pick(10) : 10 + pick(190);
  const hot = Array.from({length: 4000}, point);
  const scan = []; for (let k = 0; k < 6; k++) for (let i = 200; i < 300; i++) scan.push(i);
  const mix = []; for (let k = 0; k < 5; k++) { for (let i = 0; i < 600; i++) mix.push(point()); for (let i = 200; i < 300; i++) mix.push(i); }
  const PAT = [['八成落在 10 页上', hot], ['反复扫描 100 页', scan], ['点查询中间夹着扫描', mix]];
  const POL = [['FIFO', '先进先出', 'g'], ['LRU', '最久没用', ''], ['CLOCK', '时钟', ''], ['LRU2', 'LRU-2', 't'], ['MRU', '最近刚用（MRU）', 'g'], ['OPT', '最优（标尺）', 't']];
  let pat = 0, cap = 20;
  const draw = () => {
    const tr = PAT[pat][1], rates = POL.map(p => bufSim(tr, cap, p[0]).hits / tr.length);
    $('[data-k="bars"]', box).innerHTML = POL.map((p, i) => '<div><span>' + p[1] + '</span><i class="' + p[2] + '" style="width:' + Math.max(0.5, rates[i] * 100) + '%"></i><b>' + (rates[i] * 100).toFixed(1) + '%</b></div>').join('');
    const say = [
      '大部分访问落在 10 个热点页上：只要格子比 10 多，最久没用和时钟就能把热点页一直留着；先进先出会定期把热点页也赶走。最近刚用（MRU）专门赶走刚用过的页，在这里最糟。',
      cap < 100 ? '格子（' + cap + ' 个）比扫描的 100 页少：最久没用、先进先出、时钟每次都刚好赶走下一个要读的页，命中率是 0，这就是顺序洪泛。MRU 反而最好，因为它留下的是“很久以后才会再读”的那些页。' : '格子够放下全部 100 页了：第一遍以后全部命中，五种办法没有区别。',
      '平时是点查询，每隔一阵来一次 100 页的扫描。扫描页只来一次，LRU-2 让它们先走，热点页留了下来，所以比最久没用好一点。',
    ][pat];
    $('.say', box).textContent = say;
  };
  btnRow($('[data-k="pat"]', box), PAT.map(p => p[0]), 0, i => { pat = i; draw(); });
  slider('floodN', v => { cap = v; return v + ' 个'; }, () => draw());
});
