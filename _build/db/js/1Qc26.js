/* ---------- 第二十六章 · 分片和分布式事务 ---------- */
function fnv32(s){ let h = 0x811c9dc5; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } h ^= h >>> 15; h = Math.imul(h, 0x2c1b3c6d) >>> 0; h ^= h >>> 12; return h >>> 0; }

dev('#shardFig', box => {
  const NAMES = '甲乙丙丁戊己庚', COL = ['var(--main)', 'var(--ter)', 'var(--gold)', 'var(--l1)', 'var(--l3)', 'var(--l2)', 'var(--ink-2)'];
  const K = 10000, KH = []; for (let k = 1; k <= K; k++) KH.push(fnv32(String(k)));
  let n = 4, V = 1, cur = null, moved = null, modMoved = null, msg = '';
  const svg = $('[data-k="svg"]', box), CX = 180, CY = 122, RR = 96, TOP = 4294967296;
  const ring = (m, v) => { const pts = []; for (let i = 0; i < m; i++) for (let j = 0; j < v; j++) pts.push([fnv32(NAMES[i] + '#' + j), i]); pts.sort((a, b) => a[0] - b[0]); return pts; };
  const owner = (pts, h) => { let lo = 0, hi = pts.length; while (lo < hi) { const md = (lo + hi) >> 1; if (pts[md][0] <= h) lo = md + 1; else hi = md; } return pts[lo % pts.length][1]; };
  const assign = (m, v) => { const pts = ring(m, v); return {pts: pts, own: KH.map(h => owner(pts, h))}; };
  const xy = (h, r) => { const a = h / TOP * 2 * Math.PI; return [CX + r * Math.sin(a), CY - r * Math.cos(a)]; };
  const draw = () => {
    let s = '<circle cx="' + CX + '" cy="' + CY + '" r="' + RR + '" fill="none" stroke="var(--rule)" stroke-width="2"/>';
    for (let k = 0; k < 160; k++) {
      const [x, y] = xy(KH[k], RR - 14), mv = moved && moved.has(k);
      s += '<circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="' + (mv ? 3.6 : 2.4) + '" fill="' + COL[cur.own[k]] + '"' + (mv ? ' stroke="var(--ink)" stroke-width="1.2"' : '') + '/>';
    }
    cur.pts.forEach(([h, i]) => { const [x, y] = xy(h, RR); s += '<circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="' + (V > 20 ? 3 : 6) + '" fill="' + COL[i] + '" stroke="var(--card)" stroke-width="1"/>'; });
    if (V <= 3) cur.pts.forEach(([h, i]) => { const [x, y] = xy(h, RR + 14); s += txt(x, y + 4, NAMES[i], {s: 11, c: COL[i], w: true}); });
    s += txt(CX, CY + 4, n + ' 台机器', {s: 13, c: 'var(--ink-2)'});
    svg.innerHTML = s;
    const cnt = Array(n).fill(0); cur.own.forEach(o => cnt[o]++);
    const mx = Math.max(...cnt);
    $('[data-k="bars"]', box).innerHTML = cnt.map((c, i) => '<div><span style="color:' + COL[i] + '">' + NAMES[i] + '</span><i style="width:' + (c / mx * 100) + '%;background:' + COL[i] + '"></i><b>' + c + '</b></div>').join('');
    kv($('[data-k="kv"]', box), [['最多和最少差几倍', (mx / Math.max(1, Math.min(...cnt))).toFixed(2)], ['刚才一致性散列搬了', moved ? moved.size + ' 个（' + (moved.size / 100).toFixed(0) + '%）' : '—'], ['取余的话要搬', modMoved !== null ? modMoved + ' 个（' + (modMoved / 100).toFixed(0) + '%）' : '—']]);
    $('.say', box).textContent = msg || (V === 1 ? '每台只占环上一个点，弧长有长有短，分到的键差得很多。把滑块往右拉。' : '每台占 ' + V + ' 个点，各台分到的就匀多了。');
  };
  const change = m => {
    if (m < 2 || m > 7) { msg = m < 2 ? '至少留两台。' : '最多七台。'; draw(); return; }
    const nx = assign(m, V), mv = new Set(); nx.own.forEach((o, k) => { if (o !== cur.own[k]) mv.add(k); });
    modMoved = KH.reduce((a, h) => a + (h % n !== h % m ? 1 : 0), 0);
    msg = (m > n ? '加了“' + NAMES[m - 1] + '”：它只从环上的邻居手里接过几段，' : '去掉了“' + NAMES[n] + '”：它的键交给环上顺时针的下一台，') + '搬家的键画了黑边。取余的话 ' + n + ' 台变 ' + m + ' 台，大部分键都要搬。';
    moved = mv; n = m; cur = nx; draw();
  };
  slider('ringV', null, v => { V = v; cur = assign(n, V); moved = null; modMoved = null; msg = ''; draw(); });
  box.addEventListener('click', e => { const b = e.target.closest('button[data-x]'); if (!b || !box.contains(b)) return; change(b.dataset.x === 'add' ? n + 1 : n - 1); });
});

dev('#tpcFig', box => {
  const Y0 = ['第 0 片：把要改的记进日志并落盘，锁住“小格”，回答“行”（YES）', {p0: '准备好了', l0: 1}];
  const Y1 = ['第 1 片：把要改的记进日志并落盘，锁住“豆子”，回答“行”（YES）', {p1: '准备好了', l1: 1}];
  const ASK = ['协调者 → 两片：要做这件事，准备好了吗？（PREPARE）', {c: '问过了，等回答'}];
  const DEC = d => ['协调者：写下决定“' + d + '”并落盘——从这一刻起，结果就定了', {c: '决定：' + d}];
  const C0 = ['第 0 片：提交，放开锁', {p0: '已提交', l0: 0, w0: 15}], C1 = ['第 1 片：提交，放开锁', {p1: '已提交', l1: 0, w1: 25}];
  const A0 = ['第 0 片：撤销，放开锁', {p0: '已撤销', l0: 0}], A1 = ['第 1 片：撤销，放开锁', {p1: '已撤销', l1: 0}];
  const WAIT = {p0: '不确定，干等', p1: '不确定，干等'};
  const SC = [
    ['一切顺利', [ASK, Y0, Y1, DEC('提交'), C0, C1], '两片都说“行”，协调者定下提交，两片照办。木头加起来 40。'],
    ['第 1 片不同意', [ASK, Y0, ['第 1 片：检查约束没通过，回答“不行”（NO）', {p1: '已撤销'}], DEC('撤销'), A0], '有一片说“不行”，整件事撤销。说“不行”的那片自己就撤了，不用再通知它。木头加起来 40。'],
    ['第 1 片回答完断电', [ASK, Y0, Y1, ['第 1 片：回答完就断电了', {d1: 1}], DEC('提交'), C0, ['第 1 片重启：日志里有“准备好了”、没有结果 → 去问协调者 → “提交”', {d1: 0}], C1], '第 1 片重启后，日志里的“准备好了”让它知道自己还欠一个结果，去问协调者就行。木头加起来 40。'],
    ['协调者收齐投票后断电', [ASK, Y0, Y1, ['协调者：收齐了投票，还没写下决定就断电', {dc: 1}], ['两片：都说了“行”，不知道结果，不敢提交也不敢撤销，锁着“小格”“豆子”干等……', WAIT], ['协调者重启：日志里没有决定 → 当作撤销（推定撤销），告诉两片', {dc: 0, c: '决定：撤销'}], A0, A1], '两片锁着干等，一直等到协调者回来。这就是两阶段提交的阻塞。木头加起来 40。'],
    ['协调者写下决定后断电', [ASK, Y0, Y1, DEC('提交'), ['协调者：写完决定就断电，消息没发出去；两片干等', Object.assign({dc: 1}, WAIT)], ['协调者重启：日志里有“提交” → 重新发给两片', {dc: 0}], C0, C1], '决定已经落盘了，所以结果是提交；可两片还是干等到协调者回来。木头加起来 40。'],
    ['各片自己提交', null, '']
  ];
  const NAIVE = [['第 0 片扣 5 块', {w0: 15, u0: 1, l0: 1, p0: '改了，没提交'}], ['第 0 片提交', {u0: 0, l0: 0, p0: '已提交'}], ['第 1 片加 5 块', {w1: 25, u1: 1, l1: 1, p1: '改了，没提交'}], ['第 1 片提交', {u1: 0, l1: 0, p1: '已提交'}]];
  let sc = 0, pos = 0, cut = 4;
  const st0 = () => ({c: '还没开始', p0: '还没开始', p1: '还没开始', l0: 0, l1: 0, w0: 20, w1: 20, d0: 0, d1: 0, dc: 0, u0: 0, u1: 0});
  const card = (title, state, down, lock, wood) => '<div style="border:1.5px solid var(--rule);border-radius:6px;padding:6px 8px;background:var(--card);font-size:13.5px;line-height:1.6;opacity:' + (down ? 0.5 : 1) + '"><b>' + title + '</b>' + (lock ? ' <span style="color:var(--ter)">🔒 ' + lock + '</span>' : '') + '<br>' + (down ? '断电' : state) + (wood ? '<br>' + wood : '') + '</div>';
  const draw = () => {
    let S = st0(), lines = [], say = '';
    if (SC[sc][1]) {
      const st = SC[sc][1]; st.slice(0, pos).forEach(x => { Object.assign(S, x[1]); lines.push(x[0]); });
      $('[data-k="pos"]', box).textContent = pos + ' / ' + st.length;
      say = pos === st.length ? SC[sc][2] : '按“下一步”。';
      $('[data-k="tl"]', box).innerHTML = st.map((x, i) => (i < pos ? '✓ ' : i === pos ? '▶ ' : '  ') + (i < pos ? x[0] : '<span class="dim">' + x[0] + '</span>')).join('\n');
    } else {
      NAIVE.slice(0, cut).forEach(x => Object.assign(S, x[1]));
      if (S.u0) { S.w0 = 20; S.p0 = '断电，没提交的撤掉了'; S.l0 = 0; }
      if (S.u1) { S.w1 = 20; S.p1 = '断电，没提交的撤掉了'; S.l1 = 0; }
      if (S.p0 === '还没开始') S.p0 = '没动'; if (S.p1 === '还没开始') S.p1 = '没动';
      S.c = '（没有协调者）';
      $('[data-k="pos"]', box).textContent = '';
      $('[data-k="tl"]', box).innerHTML = NAIVE.map((x, i) => (i < cut ? '✓ ' : '  ') + x[0]).join('\n') + '\n💥 做完前 ' + cut + ' 步时断电';
      const tot = S.w0 + S.w1; say = '木头加起来 ' + tot + (tot === 40 ? '，没错。' : '，凭空少了 5 块：第 0 片已经提交了，第 1 片的改动还没提交就丢了。');
    }
    $('[data-k="boxes"]', box).innerHTML = '<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;grid-column:1/-1">' +
      card('协调者', S.c, S.dc, 0, '') + card('第 0 片', S.p0, S.d0, S.l0 ? '小格' : 0, '小格 ' + S.w0) + card('第 1 片', S.p1, S.d1, S.l1 ? '豆子' : 0, '豆子 ' + S.w1) + '</div>';
    $('.say', box).textContent = say;
  };
  const scBox = $('[data-k="sc"]', box);
  btnRow(scBox, SC.map(x => x[0]), 0, i => { sc = i; pos = 0; nv.style.display = SC[sc][1] ? 'none' : ''; draw(); });
  const nv = document.createElement('div'); nv.className = 'row'; nv.style.display = 'none';
  nv.innerHTML = '<span class="dim">在第几步之后断电：</span><span data-k="cut"></span>';
  scBox.after(nv);
  btnRow($('[data-k="cut"]', nv), ['0', '1', '2', '3', '4'], cut, i => { cut = i; draw(); });
  box.addEventListener('click', e => {
    const b = e.target.closest('button[data-x]'); if (!b || !box.contains(b)) return;
    if (b.dataset.x === 'reset') pos = 0;
    else if (SC[sc][1] && pos < SC[sc][1].length) pos++;
    draw();
  });
  draw();
});
