/* ---------- 第十五章 · 外部排序 ---------- */
dev('#runsFig', box => {
  const NP = 12, PER = 2, BS = [3, 4, 6, 12];
  let B = 3, data, passes, step, R = rng(15);
  const fresh = () => { data = []; for (let i = 0; i < NP * PER; i++) data.push(1 + Math.floor(R() * 99)); };
  const pages = arr => { const out = []; for (let i = 0; i < arr.length; i += PER) out.push(arr.slice(i, i + PER)); return out; };
  const plan = () => {           // passes[0] = 原表（每页一个“段”），passes[1] = 第 0 趟的顺串，以后是归并
    passes = [{runs: pages(data).map(p => [p]), note: '原来的表：12 页，乱的'}];
    let runs = [];
    for (let i = 0; i < NP; i += B) runs.push(data.slice(i * PER, (i + B) * PER).sort((a, b) => a - b));
    passes.push({runs: runs.map(pages), note: '第 0 趟：每次读 ' + B + ' 页，在书桌上排好写回去 → ' + runs.length + ' 个顺串', groups: null});
    let k = 1;
    while (runs.length > 1) {
      const nx = [], groups = [];
      for (let i = 0; i < runs.length; i += B - 1) { const g = runs.slice(i, i + B - 1); groups.push(g.length); nx.push([].concat(...g).sort((a, b) => a - b)); }
      passes.push({runs: nx.map(pages), note: '第 ' + k + ' 趟：' + (B - 1) + ' 页当输入、1 页当输出，' + (B - 1) + ' 路合并 → ' + nx.length + ' 个顺串（这一趟每组合了 ' + groups.join('、') + ' 个）'});
      runs = nx; k++;
    }
  };
  const draw = () => {
    const P = passes[step];
    $('[data-k="view"]', box).innerHTML = P.runs.map((run, i) => '<div class="chipline"><span class="dim">' + (step ? '顺串 ' + (i + 1) : '第 ' + (i + 1) + ' 页') + '</span>' + run.map(p => '<span' + (step ? ' class="hit"' : '') + '>' + p.join(' ') + '</span>').join('') + '</div>').join('');
    const io = step ? step * NP * 2 : 0;
    kv($('[data-k="kv"]', box), [['已经做了几趟', step], ['读了几页', step * NP], ['写了几页', step * NP], ['读写一共', io]]);
    const done = step === passes.length - 1;
    $('.say', box).innerHTML = P.note + (done ? '。<b>排完了</b>：一共 ' + step + ' 趟，每趟读 12 页、写 12 页，共 ' + io + ' 页。书桌换大一点再试试。' : '');
  };
  btnRow($('[data-k="b"]', box), BS.map(x => x + ' 页'), 0, i => { B = BS[i]; plan(); step = 0; draw(); });
  box.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    const x = b.dataset.x;
    if (x === 'next') step = Math.min(passes.length - 1, step + 1);
    if (x === 'reset') step = 0;
    if (x === 'shuffle') { fresh(); plan(); step = 0; }
    draw();
  });
  fresh(); plan(); step = 0; draw();
});

dev('#passFig', box => {
  const NS = [10, 20, 30, 50, 100, 200, 334, 500, 1000, 2000, 3000, 5000, 1e4, 2e4, 5e4, 1e5, 2e5, 5e5, 1e6, 2e6, 5e6, 1e7];
  const BSZ = [3, 4, 5, 6, 8, 10, 12, 16, 20, 30, 50, 64, 100, 128, 200, 256, 335, 500, 1000, 4000];
  let N = 334, B = 12;
  const fmt = v => v >= 1e4 ? (v / 1e4).toLocaleString() + ' 万' : v.toLocaleString();
  const draw = () => {
    if (!box.dataset.ok) return;
    let r = Math.ceil(N / B); const chain = [r];
    while (r > 1) { r = Math.ceil(r / (B - 1)); chain.push(r); }
    const ps = chain.length, io = 2 * N * ps;
    let two = 3; while (Math.ceil(N / two) > two - 1) two++;
    $('[data-k="chain"]', box).innerHTML = chain.map((c, i) => '<span class="' + (i === chain.length - 1 ? 'hit' : '') + '">' + (i ? '第 ' + i + ' 趟后 ' : '第 0 趟 ') + c.toLocaleString() + ' 个</span>').join('');
    kv($('[data-k="kv"]', box), [['一共几趟', ps], ['读写页数 2N × 趟数', io.toLocaleString()], ['相当于把表读写了', ps + ' 遍'], ['两趟排完至少要', fmt(two) + ' 页书桌']]);
    $('.say', box).innerHTML = N <= B ? '书桌放得下整张表：读进来排好写回去，一趟就完。' :
      ps === 2 ? '两趟：书桌大约有表的平方根那么大（' + fmt(Math.ceil(Math.sqrt(N))) + ' 页左右）就够了。再加内存也只能省到一趟，要把整张表都放进来。' :
      '要 ' + ps + ' 趟。每多一趟就多读写一遍整张表；书桌加到 ' + fmt(two) + ' 页，就只要 2 趟。';
  };
  slider('psN', v => { N = NS[v]; return fmt(N) + ' 页'; }, draw);
  slider('psB', v => { B = BSZ[v]; return B + ' 页'; }, draw);
  box.dataset.ok = 1; draw();
});

dev('#replFig', box => {
  const M = 3;
  const INS = [
    ['第二层的例题', [12, 5, 30, 8, 22, 3, 17, 40, 9, 25, 1, 33, 14, 6, 28]],
    ['本来就排好', [2, 5, 7, 11, 13, 18, 20, 24, 29, 31, 36, 40]],
    ['完全倒过来', [40, 36, 31, 29, 24, 20, 18, 13, 11, 7, 5, 2]],
    ['随便来 18 个', null],
  ];
  let kind = 0, inp, pos, heap, runs, last, msg, R = rng(150);
  const reset = () => {
    inp = INS[kind][1] || Array.from({length: 18}, () => 1 + Math.floor(R() * 60));
    pos = M; heap = inp.slice(0, M).map(v => ({v, nx: false})); runs = [[]]; last = null; msg = '先读进 ' + M + ' 个数。';
  };
  const done = () => !heap.length;
  const step = () => {
    if (done()) return;
    const cur = heap.filter(h => !h.nx);
    if (!cur.length) {
      heap.forEach(h => h.nx = false); runs.push([]); last = null;
      msg = '书桌上剩下的都打了“下一段”的记号：当前顺串结束，用它们开始新的一段。';
      return;
    }
    const m = cur.reduce((a, b) => b.v < a.v ? b : a);
    heap.splice(heap.indexOf(m), 1);
    runs[runs.length - 1].push(m.v); last = m.v;
    msg = '弹出最小的 ' + m.v + '，写进顺串 ' + runs.length + '。';
    if (pos < inp.length) {
      const v = inp[pos++], nx = v < last;
      heap.push({v, nx});
      msg += ' 读进 ' + v + (nx ? '：比 ' + last + ' 小，进不了这一段，打上“下一段”。' : '：不比 ' + last + ' 小，还能进这一段。');
    } else msg += ' 输入读完了。';
  };
  const draw = () => {
    $('[data-k="kind"]', box).textContent = '输入：' + INS[kind][0];
    $('[data-k="view"]', box).innerHTML =
      '<div class="chipline"><span class="dim">还没读</span>' + (inp.slice(pos).map(v => '<span>' + v + '</span>').join('') || '<span class="dim">（读完了）</span>') + '</div>' +
      '<div class="chipline"><span class="dim">书桌（堆）</span>' + (heap.slice().sort((a, b) => a.nx - b.nx || a.v - b.v).map(h => '<span class="' + (h.nx ? 'miss' : 'on') + '">' + h.v + (h.nx ? ' 下' : '') + '</span>').join('') || '<span class="dim">（空）</span>') + '</div>' +
      runs.filter(r => r.length).map((r, i) => '<div class="chipline"><span class="dim">顺串 ' + (i + 1) + '</span>' + r.map(v => '<span class="hit">' + v + '</span>').join('') + '</div>').join('');
    const rr = runs.filter(r => r.length);
    $('.say', box).innerHTML = msg + (done() ? ' <b>完了</b>：' + rr.length + ' 个顺串，平均 ' + (inp.length / rr.length).toFixed(1) + ' 个数；普通办法每次读 3 个排好，要 ' + Math.ceil(inp.length / M) + ' 个。' : '');
  };
  box.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    const x = b.dataset.x;
    if (x === 'next') step();
    if (x === 'all') { let g = 0; while (!done() && g++ < 200) step(); }
    if (x === 'reset') reset();
    if (x === 'kind') { kind = (kind + 1) % INS.length; reset(); }
    draw();
  });
  reset(); draw();
});
