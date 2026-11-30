/* ---------- 第十二章：请谁出去；两级 Cache 的账 ---------- */
dev('#replFig', fig => {
  const S = $('#rpS'), K = $('#rpK'), T = $('#rpT'), say = $('.say', fig);
  let pol = 0;
  btnRow($('[data-m]', fig), ['LRU', 'FIFO', 'OPT（最优，事后才知道）'], 0, i => { pol = i; draw(); });
  function run(seq, k, pol){
    let seats = [], order = [];   // seats：座位上的块；order：按“该出去”的先后
    const cols = [];
    seq.forEach((x, t) => {
      let hit = seats.includes(x), out = null;
      if (hit) { if (pol === 0) { order = order.filter(y => y !== x); order.push(x); } }
      else if (seats.length < k) { seats.push(x); order.push(x); }
      else {
        let vic;
        if (pol === 2) { let far = -1; seats.forEach(y => { const nx = seq.indexOf(y, t + 1), d = nx < 0 ? 1e9 : nx; if (d > far) { far = d; vic = y; } }); }
        else vic = order[0];
        out = vic; seats[seats.indexOf(vic)] = x; order = order.filter(y => y !== vic); order.push(x);
      }
      cols.push({x, hit, out, seats: seats.slice()});
    });
    return cols;
  }
  function draw(){
    const seq = S.value.trim().split(/[\s,]+/).filter(Boolean).slice(0, 30), k = +K.value;
    const cols = run(seq, k, pol), hits = cols.filter(c => c.hit).length;
    let h = '<tr><th>要</th>' + cols.map(c => '<th><b>' + c.x + '</b></th>').join('') + '</tr>';
    for (let s = 0; s < k; s++) h += '<tr><td class="n">座位 ' + (s + 1) + '</td>' + cols.map(c => '<td>' + (c.seats[s] === undefined ? '' : c.seats[s]) + '</td>').join('') + '</tr>';
    h += '<tr><td class="n"></td>' + cols.map(c => '<td data-s="' + (c.hit ? 'D' : '×') + '">' + (c.hit ? '中' : '失') + '</td>').join('') + '</tr>';
    h += '<tr><td class="n">请出去</td>' + cols.map(c => '<td>' + (c.out === null ? '' : c.out) + '</td>').join('') + '</tr>';
    T.innerHTML = h;
    const others = [0, 1, 2].map(q => run(seq, k, q).filter(c => c.hit).length);
    say.innerHTML = '命中 <b>' + hits + '</b> / ' + seq.length + ' 次。同一串顺序：LRU ' + others[0] + ' 次，FIFO ' + others[1] + ' 次，OPT ' + others[2] + ' 次。' + (pol === 1 && k > 2 && run(seq, k - 1, 1).filter(c => c.hit).length > hits ? ' 注意：少一个座位时 FIFO 反而命中 ' + run(seq, k - 1, 1).filter(c => c.hit).length + ' 次，这就是 Belady 异常。' : '');
  }
  [S, K].forEach(x => x.addEventListener('input', draw));
  draw();
});
dev('#amatFig', fig => {
  const box = $('.kv', fig), say = $('.say', fig);
  const v = {m1: 5, m2: 20, t2: 10, tm: 100};
  const calc = () => {
    const m1 = v.m1 / 100, m2 = v.m2 / 100, a = 1 + m1 * (v.t2 + m2 * v.tm), b = 1 + m1 * v.tm;
    kv(box, [['平均访存时间', a.toFixed(2) + ' 拍'], ['没有 L2 的话', b.toFixed(2) + ' 拍'], ['L2 全局缺失率', (m1 * m2 * 100).toFixed(2) + '%']]);
    say.textContent = '1 + ' + m1.toFixed(2) + ' × (' + v.t2 + ' + ' + m2.toFixed(2) + ' × ' + v.tm + ') = ' + a.toFixed(2) + '。L1 的缺失率乘在最外面，它每降一点，后面的一整串都跟着变小。';
  };
  slider('amM1', x => x + '%', x => { v.m1 = x; calc(); });
  slider('amM2', x => x + '%', x => { v.m2 = x; calc(); });
  slider('amT2', x => x + ' 拍', x => { v.t2 = x; calc(); });
  slider('amTM', x => x + ' 拍', x => { v.tm = x; calc(); });
});
