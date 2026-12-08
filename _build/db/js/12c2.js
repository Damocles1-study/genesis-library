/* ---------- 第二章 · 关系代数 ---------- */
/* 一个很小的关系代数库：关系 = {cols, rows}，行不重复 */
const raRel = (cols, rows) => { const seen = new Set(), out = []; rows.forEach(r => { const k = JSON.stringify(r); if (!seen.has(k)) { seen.add(k); out.push(r); } }); return {cols, rows: out}; };
const raObj = (cols, r) => { const o = {}; cols.forEach((c, i) => { o[c] = r[i]; const s = c.split('.'); if (s.length > 1 && !(s[1] in o)) o[s[1]] = r[i]; }); return o; };
const raSel = (R, f) => raRel(R.cols, R.rows.filter(r => f(raObj(R.cols, r))));
const raProj = (R, cs) => { const ix = cs.map(c => R.cols.indexOf(c)); return raRel(cs, R.rows.map(r => ix.map(i => r[i]))); };
const raRen = (R, cs) => raRel(cs, R.rows);
const raUnion = (A, B) => raRel(A.cols, A.rows.concat(B.rows));
const raKey = r => JSON.stringify(r);
const raDiff = (A, B) => { const s = new Set(B.rows.map(raKey)); return raRel(A.cols, A.rows.filter(r => !s.has(raKey(r)))); };
const raInter = (A, B) => { const s = new Set(B.rows.map(raKey)); return raRel(A.cols, A.rows.filter(r => s.has(raKey(r)))); };
const raProd = (A, B) => { const rows = []; A.rows.forEach(a => B.rows.forEach(b => rows.push(a.concat(b)))); return raRel(A.cols.concat(B.cols), rows); };
const raJoin = (A, B, f) => raSel(raProd(A, B), f);
const raDiv = (R, S) => {          // R 的最后几列和 S 的列一一对应
  const ny = S.cols.length, nx = R.cols.length - ny, need = S.rows.map(raKey), m = new Map();
  R.rows.forEach(r => { const x = raKey(r.slice(0, nx)); if (!m.has(x)) m.set(x, {x: r.slice(0, nx), ys: new Set()}); m.get(x).ys.add(raKey(r.slice(nx))); });
  return raRel(R.cols.slice(0, nx), [...m.values()].filter(g => need.every(y => g.ys.has(y))).map(g => g.x));
};
const RA = (() => {
  const P = raRel(['p.id', 'p.name', 'p.hp', 'p.joined'], ISLE_PLAYERS), I = raRel(['i.id', 'i.name', 'i.kind', 'i.stack'], ISLE_ITEMS);
  const V = raRel(['v.player', 'v.item', 'v.qty'], ISLE_INV), C = raRel(['r.product', 'r.part', 'r.qty'], ISLE_RECIPES);
  return {players: P, items: I, inv: V, recipes: C};
})();
const raHtml = (R, opt) => tableHtml(R.cols, R.rows, Object.assign({caption: (opt && opt.name ? '<b>' + opt.name + '</b> · ' : '') + R.rows.length + ' 行'}, opt || {}));

dev('#algFig', box => {
  const P = raRel(['id', 'name', 'hp'], ISLE_PLAYERS.map(r => r.slice(0, 3))), I = raRel(['id', 'name', 'kind'], ISLE_ITEMS.map(r => r.slice(0, 3)));
  const owners = it => raRel(['name'], ISLE_INV.filter(r => r[1] === it).map(r => [ISLE_PLAYERS.find(p => p[0] === r[0])[1]]));
  const W = owners(1), Co = owners(3);
  const BAG = raRel(['name', 'item'], ISLE_INV.map(r => [ISLE_PLAYERS.find(p => p[0] === r[0])[1], ISLE_ITEMS.find(i => i[0] === r[1])[1]]));
  const NEED = raRel(['item'], [['木头'], ['木棍']]);
  const V = raRel(['player', 'item', 'qty'], ISLE_INV);
  const S3 = raRel(['item'], [['木头'], ['煤'], ['木镐']]);
  const ops = [
    ['σ 选择', 'σ<sub>hp &lt; 20</sub>(players)', [['players', P]], raSel(P, o => o.hp < 20), '只留下 hp &lt; 20 的行，列一个没少。', (R, o) => o.hp < 20],
    ['π 投影', 'π<sub>kind</sub>(items)', [['items', I]], raProj(I, ['kind']), '只留 kind 一列，十行里只有四种，一样的合成一行。'],
    ['∪ 并', '有木头的 ∪ 有煤的', [['有木头的', W], ['有煤的', Co]], raUnion(W, Co), '至少有一样的人。豆子两边都有，只算一次。'],
    ['− 差', '有木头的 − 有煤的', [['有木头的', W], ['有煤的', Co]], raDiff(W, Co), '有木头、但没有煤的人。'],
    ['∩ 交', '有木头的 ∩ 有煤的', [['有木头的', W], ['有煤的', Co]], raInter(W, Co), '两样都有的人。'],
    ['× 积', 'π<sub>name</sub>(players) × 三样东西', [['名字', raProj(P, ['name'])], ['三样东西', S3]], raProd(raProj(P, ['name']), S3), '每个人配每样东西：5 × 3 = 15 行。大多数配对都没有意思，比如“米粒 木镐”。'],
    ['⋈ 连接', 'inv ⋈<sub>player = id</sub> players', [['inv', V], ['players', P]], raJoin(V, P, o => o.player === o.id), '背包的每一行，找到编号相同的人拼成一行。先做积是 15 × 5 = 75 行，再留下 player = id 的 15 行。'],
    ['÷ 除', '谁有什么 ÷ 木镐要什么', [['谁有什么', BAG], ['木镐要什么', NEED]], raDiv(BAG, NEED), '谁的那一堆东西里，木头和木棍都在？只有小格。'],
  ];
  const go = i => {
    const [, f, ins, out, say, keep] = ops[i];
    $('[data-k="formula"]', box).innerHTML = f;
    $('[data-k="in"]', box).innerHTML = ins.map(([n, R]) => raHtml(R, {name: n, limit: 20, hi: keep ? r => keep(R, raObj(R.cols, r)) ? 'hi' : '' : null})).join('<span style="align-self:center;font-size:22px">' + (ins.length > 1 ? ops[i][0][0] : '→') + '</span>');
    $('[data-k="out"]', box).innerHTML = '<span style="align-self:center;font-size:22px">=</span>' + raHtml(out, {name: '结果', limit: 16, hi: () => 'hi'});
    $('.say', box).innerHTML = say;
  };
  btnRow($('[data-k="ops"]', box), ops.map(o => o[0]), 0, go);
  go(0);
});

dev('#treeFig', box => {
  const {players: P, items: I, inv: V, recipes: C} = RA;
  const leaf = (n, R) => ({t: n, R});
  const node = (t, kids, f) => ({t, kids, f});
  const Q = [
    ['有木头没煤的人', node('π name', [node('⋈ id = player', [leaf('players', P), node('−', [
      node('π player', [node('σ item = 1', [leaf('inv', V)], ([a]) => raSel(a, o => o.item === 1))], ([a]) => raProj(a, ['v.player'])),
      node('π player', [node('σ item = 3', [leaf('inv', V)], ([a]) => raSel(a, o => o.item === 3))], ([a]) => raProj(a, ['v.player']))], ([a, b]) => raDiff(a, b))],
      ([a, b]) => raJoin(a, b, o => o['p.id'] === o['v.player']))], ([a]) => raProj(a, ['p.name'])),
      '先在背包里分别找出有木头（1 号）和有煤（3 号）的人的编号，做差，再连回 players 取名字。'],
    ['有工具的人', node('π name', [node('⋈ id = player', [leaf('players', P), node('⋈ item = id', [leaf('inv', V), node('σ kind = 工具', [leaf('items', I)], ([a]) => raSel(a, o => o.kind === '工具'))],
      ([a, b]) => raJoin(a, b, o => o['v.item'] === o['i.id']))], ([a, b]) => raJoin(a, b, o => o['p.id'] === o['v.player']))], ([a]) => raProj(a, ['p.name'])),
      '先把 items 里的工具挑出来（只剩 2 行），再去连背包和人。选择放在最下面，中间结果最小，这就是第十八章的“选择下推”。'],
    ['做木镐的原料都有的人', node('π name', [node('⋈ id = player', [leaf('players', P), node('÷', [
      node('π player, item', [leaf('inv', V)], ([a]) => raProj(a, ['v.player', 'v.item'])),
      node('π part', [node('σ product = 6', [leaf('recipes', C)], ([a]) => raSel(a, o => o.product === 6))], ([a]) => raProj(a, ['r.part']))], ([a, b]) => raDiv(a, b))],
      ([a, b]) => raJoin(a, b, o => o['p.id'] === o['v.player']))], ([a]) => raProj(a, ['p.name'])),
      '木镐（6 号）要木头和木棍；谁有什么 ÷ 木镐要什么，得到小格的编号 1，再连回去取名字。'],
  ];
  const svg = $('[data-k="svg"]', box), tbl = $('[data-k="tbl"]', box), say = $('.say', box);
  let cur = 0, sel = null;
  const evalT = n => { if (!n.R) n.R = n.f(n.kids.map(evalT)); return n.R; };
  const draw = () => {
    const root = Q[cur][1]; evalT(root);
    let leaves = 0, depth = 0, all = [];
    const lay = (n, d) => { depth = Math.max(depth, d); n.d = d; if (!n.kids) { n.x = leaves++; } else { n.kids.forEach(k => lay(k, d + 1)); n.x = n.kids.reduce((s, k) => s + k.x, 0) / n.kids.length; } all.push(n); };
    lay(root, 0);
    const W = 640, H = 40 + depth * 62 + 30, gx = i => 50 + i * (W - 100) / Math.max(1, leaves - 1), gy = d => 26 + d * 62;
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    let h = '';
    all.forEach(n => (n.kids || []).forEach(k => { h += '<line x1="' + gx(n.x) + '" y1="' + (gy(n.d) + 12) + '" x2="' + gx(k.x) + '" y2="' + (gy(k.d) - 13) + '" stroke="var(--rule)" stroke-width="1.5"/>'; }));
    all.forEach((n, i) => {
      const w = Math.max(56, n.t.length * 13 + 16), on = sel === n;
      h += '<g data-i="' + i + '" style="cursor:pointer"><rect x="' + (gx(n.x) - w / 2) + '" y="' + (gy(n.d) - 13) + '" width="' + w + '" height="26" rx="' + (n.kids ? 13 : 3) + '" fill="' + (on ? 'var(--main)' : n.kids ? 'var(--paper-2)' : 'var(--card)') + '" stroke="var(--main)" stroke-width="1.3"/>' +
        txt(gx(n.x), gy(n.d) + 5, esc(n.t), {s: 13, c: on ? 'var(--card)' : 'var(--ink)', halo: false}) + txt(gx(n.x), gy(n.d) + 28, n.R.rows.length + ' 行', {s: 11, c: 'var(--ter)'}) + '</g>';
    });
    svg.innerHTML = h; svg._all = all;
    const show = sel || root;
    tbl.innerHTML = raHtml(show.R, {name: show.t, limit: 20});
    say.innerHTML = Q[cur][2];
  };
  svg.addEventListener('click', e => { const g = e.target.closest('g[data-i]'); if (!g) return; sel = svg._all[+g.dataset.i]; draw(); });
  btnRow($('[data-k="qs"]', box), Q.map(q => q[0]), 0, i => { cur = i; sel = null; draw(); });
  draw();
});
