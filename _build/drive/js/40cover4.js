/* ---------- 第四部封面：四条路线 ---------- */
dev('#routeFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const B = {sen: [20, 120, '传感器'], per: [130, 60, '感知'], loc: [130, 180, '定位'], pre: [240, 60, '预测'], map: [240, 180, '地图'], pla: [350, 120, '规划'], ctl: [460, 120, '控制'],
    e2e: [185, 120, '一个大网络'], lang: [240, 20, '语言'], wm: [295, 230, '世界模型']};
  const R = [
    {k: '模块化', on: ['sen', 'per', 'loc', 'pre', 'map', 'pla', 'ctl'], learn: ['per', 'pre'], e: [['sen', 'per'], ['sen', 'loc'], ['per', 'pre'], ['loc', 'pla'], ['map', 'pla'], ['pre', 'pla'], ['pla', 'ctl']],
      t: '每一层一个模块，接口是人看得懂的东西（框、轨迹、车道）。好查错、好验证；坏处是每一层只为自己的指标优化，信息在接口处丢掉一部分。前三部讲的就是它。', c: 'c19'},
    {k: '端到端', on: ['sen', 'e2e', 'ctl'], learn: ['e2e'], e: [['sen', 'e2e'], ['e2e', 'ctl']],
      t: '从传感器直接学到轨迹或控制，中间可以有“感知、预测”这样的辅助任务，但一起训练、梯度一路传回去。不丢信息、能吃海量数据；难的是验证和解释，开环分数高不等于会开。', c: 'c24'},
    {k: 'VLA（视觉-语言-动作）', on: ['sen', 'lang', 'e2e', 'ctl'], learn: ['e2e', 'lang'], e: [['sen', 'e2e'], ['lang', 'e2e'], ['e2e', 'ctl']],
      t: '在端到端里加进一个语言模型：能听懂“下个路口左转”，能用话解释自己为什么减速，还能借来大模型从网上学到的常识。代价是慢，而且说出来的理由不一定是真正的理由。', c: 'c26'},
    {k: '世界模型', on: ['sen', 'per', 'wm', 'pla', 'ctl'], learn: ['per', 'wm'], e: [['sen', 'per'], ['per', 'wm'], ['wm', 'pla'], ['pla', 'wm'], ['pla', 'ctl']],
      t: '学一个“下一刻世界会变成什么样”的模型，用它在脑子里试很多种开法再挑一种；也能用它生成没见过的场景来训练和测试。难的是模型在没见过的地方会编，规划器会钻空子。', c: 'c25'}];
  let cur = 0;
  btnRow($('.btns', fig), R.map(r => r.k), 0, i => { cur = i; draw(); });
  function draw(){
    const r = R[cur]; let h = '<defs><marker id="rtA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ink-2)"/></marker></defs>';
    r.e.forEach(([a, b]) => { const [x1, y1] = B[a], [x2, y2] = B[b]; const back = r.k === '世界模型' && a === 'pla'; h += '<path d="M' + (x1 + 80) + ' ' + (y1 + 18) + ' C ' + (x1 + 100) + ' ' + (y1 + 18 + (back ? 40 : 0)) + ' ' + (x2 - 20) + ' ' + (y2 + 18 + (back ? 40 : 0)) + ' ' + x2 + ' ' + (y2 + 18) + '" fill="none" stroke="var(--ink-2)" stroke-width="1.4" marker-end="url(#rtA)"' + (back ? ' stroke-dasharray="4 3"' : '') + '/>'; });
    Object.entries(B).forEach(([k, [x, y, n]]) => {
      const on = r.on.includes(k), ln = r.learn.includes(k);
      if (!on) return;
      h += '<rect x="' + x + '" y="' + y + '" width="' + (k === 'e2e' ? 110 : 80) + '" height="36" rx="6" fill="' + (ln ? 'var(--main)' : 'var(--card)') + '" stroke="var(--ink-2)"/>' + txt(x + (k === 'e2e' ? 55 : 40), y + 23, n, {s: 13, c: ln ? 'var(--paper)' : 'var(--ink)', halo: false});
    });
    h += '<rect x="20" y="270" width="12" height="12" fill="var(--main)"/>' + txt(38, 280, '从数据里学出来的', {s: 11.5, a: 'start', c: 'var(--ink-3)', halo: false}) + '<rect x="170" y="270" width="12" height="12" fill="var(--card)" stroke="var(--ink-2)"/>' + txt(188, 280, '人写的规则或公式', {s: 11.5, a: 'start', c: 'var(--ink-3)', halo: false});
    svg.innerHTML = h;
    say.innerHTML = r.t + ' <a data-c="' + r.c + '" href=".">去看这一章</a>';
    $$('a[data-c]', say).forEach(a => a.href = href(a.dataset.c));
  }
  draw();
});
