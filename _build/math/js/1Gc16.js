/* ---------- 第十六章：一千个人、迷雾里的团团 ---------- */
dev('#crowdFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let P = 10, S = 99, F = 5;
  function draw(){
    const sick = P, healthy = 1000 - P, tp = Math.round(sick * S / 100), fp = Math.round(healthy * F / 100);
    let h = '';
    for (let i = 0; i < 1000; i++) {
      const x = 8 + (i % 50) * 12.5, y = 8 + Math.floor(i / 50) * 12;
      let c = 'var(--paper-2)';
      if (i < sick) c = i < tp ? 'var(--red)' : 'color-mix(in srgb,var(--red) 35%,var(--card))';
      else if (i - sick < fp) c = 'var(--gold)';
      h += '<rect x="' + x.toFixed(1) + '" y="' + y + '" width="10" height="10" rx="2" fill="' + c + '"/>';
    }
    h += '<rect x="10" y="250" width="10" height="10" fill="var(--red)"/>' + txt(24, 259, '得病、查出阳性', {a: 'start', s: 11}) + '<rect x="140" y="250" width="10" height="10" fill="color-mix(in srgb,var(--red) 35%,var(--card))"/>' + txt(154, 259, '得病、没查出', {a: 'start', s: 11}) + '<rect x="260" y="250" width="10" height="10" fill="var(--gold)"/>' + txt(274, 259, '没病、被误报阳性', {a: 'start', s: 11}) + '<rect x="400" y="250" width="10" height="10" fill="var(--paper-2)"/>' + txt(414, 259, '没病、阴性', {a: 'start', s: 11});
    svg.setAttribute('viewBox', '0 0 640 266');
    svg.innerHTML = h;
    const pos = tp + fp, exact = (P / 1000 * S / 100) / (P / 1000 * S / 100 + (1 - P / 1000) * F / 100);
    say.innerHTML = '查出阳性的一共约 <b>' + pos + '</b> 人，其中真得病的 <b>' + tp + '</b> 人。所以查出阳性以后真得病的可能性约 ' + (pos ? (tp / pos * 100).toFixed(1) : '—') + '%（贝叶斯公式精确算是 ' + (exact * 100).toFixed(1) + '%）。' + (exact < .5 ? '阳性里大多数是误报：没病的人太多了。' : '');
  }
  slider('cwP', v => v + ' 人（' + (v / 10).toFixed(1) + '%）', v => { P = v; draw(); });
  slider('cwS', v => v + '%', v => { S = v; draw(); });
  slider('cwF', v => v + '%', v => { F = v; draw(); });
});
dev('#fogFig', fig => {
  const map = $('[data-k="map"]', fig), say = $('.say', fig), grid = isleGrid(ISLAND);
  const W8 = []; for (let y = 0; y < 10; y++) for (let x = 0; x < 16; x++) if ('.:'.includes(isleT(x, y))) W8.push(x + ',' + y);
  const NBW = {}; W8.forEach(k => { const [x, y] = k.split(',').map(Number); NBW[k] = NB4(x, y).map(c => c + '').filter(c => W8.includes(c)); });
  const me = ME + '', dd = (a, b) => { const [x1, y1] = a.split(',').map(Number), [x2, y2] = b.split(',').map(Number); return Math.abs(x1 - x2) + Math.abs(y1 - y2); };
  let bel, tuan, t, reveal, log;
  function reset(){ bel = {}; W8.forEach(k => bel[k] = 1 / W8.length); tuan = '12,6'; t = 0; reveal = false; log = []; draw(); say.innerHTML = '一开始什么都不知道：每一格的可能性都一样（1/' + W8.length + '）。'; }
  function turn(){
    tuan = NBW[tuan][Math.floor(Math.random() * NBW[tuan].length)];
    const nb = {}; W8.forEach(k => nb[k] = 0); W8.forEach(k => NBW[k].forEach(n => nb[n] += bel[k] / NBW[k].length)); bel = nb;
    const near = dd(tuan, me) <= 3, heard = Math.random() < (near ? .9 : .2);
    let z = 0; W8.forEach(k => { const nr = dd(k, me) <= 3, like = heard ? (nr ? .9 : .2) : (nr ? .1 : .8); bel[k] *= like; z += bel[k]; }); W8.forEach(k => bel[k] /= z);
    t++; log.push(heard ? '听到' : '没听到');
  }
  function draw(){
    const mx = Math.max(...Object.values(bel));
    const [tx, ty] = tuan.split(',').map(Number);
    isleDraw(map, grid, {px: ME[0], py: ME[1], mobs: reveal ? [[tx, ty]] : [], mark: (x, y) => { const k = x + ',' + y; if (!(k in bel) || k === me || (reveal && k === tuan)) return ''; const lv = Math.min(5, Math.floor(bel[k] / mx * 5.99)); return 'f' + lv; }});
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'reset') { reset(); return; }
    if (b.dataset.x === 'show') { reveal = !reveal; draw(); }
    else { for (let i = 0; i < (b.dataset.x === 'five' ? 5 : 1); i++) turn(); draw(); }
    const near = W8.filter(k => dd(k, me) <= 3).reduce((s, k) => s + bel[k], 0), best = W8.reduce((a, k) => bel[k] > bel[a] ? k : a, W8[0]);
    say.innerHTML = '第 ' + t + ' 回合。最近几次：' + log.slice(-6).join('、') + '。团团在你 3 步以内的可能性 <b>' + (near * 100).toFixed(0) + '%</b>；最可能在 (' + best + ')，' + (bel[best] * 100).toFixed(1) + '%。' + (reveal ? ' 迷雾揭开了：团团其实在 (' + tuan + ')，那一格的可能性是 ' + (bel[tuan] * 100).toFixed(1) + '%。' : '');
  });
  reset();
});
