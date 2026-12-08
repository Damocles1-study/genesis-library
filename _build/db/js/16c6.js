/* ---------- 第六章 · 实体联系图 ---------- */
dev('#cardFig', box => {
  const T = ['一对一', '一对多', '多对多'];
  const Q = [
    ['国家', '首都', 0, '一个国家一个首都，一个首都属于一个国家。'],
    ['班级', '学生', 1, '一个班很多学生，一个学生只在一个班。'],
    ['学生', '课程', 2, '一个学生选很多课，一门课很多学生选。'],
    ['玩家', '一局', 1, '一个玩家打很多局，一局只属于一个玩家。'],
    ['作者', '书', 2, '一个作者写很多书，一本书可以有几个作者。'],
    ['人', '身份证', 0, '一个人一张身份证，一张身份证一个人。'],
    ['箱子', '格子', 1, '一个箱子 27 个格子，一个格子只在一个箱子里。'],
    ['物品', '配方里的原料', 2, '一样东西要好几样原料；一样原料（比如木棍）能做好几样东西。'],
  ];
  const q = $('[data-k="quiz"]', box), say = $('.say', box);
  let right = new Set();
  q.innerHTML = Q.map((x, i) => '<div class="row" data-i="' + i + '" style="margin:6px 0"><b style="min-width:9em;font-weight:600">' + x[0] + ' ── ' + x[1] + '</b>' + T.map((t, j) => '<button class="btn" data-j="' + j + '">' + t + '</button>').join('') + '<span class="dim" style="font-size:13.5px"></span></div>').join('');
  q.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return; const r = b.closest('[data-i]'), i = +r.dataset.i, j = +b.dataset.j;
    $$('button', r).forEach(x => x.classList.toggle('on', x === b));
    if (j === Q[i][2]) right.add(i); else right.delete(i);
    $('span.dim', r).innerHTML = (j === Q[i][2] ? '<span class="ok">对。</span>' : '<span class="err">再从两头问一遍。</span>') + (j === Q[i][2] ? Q[i][3] : '');
    say.textContent = '答对了 ' + right.size + ' / ' + Q.length + ' 题。';
  });
});

dev('#erFig', box => {
  const svg = $('[data-k="svg"]', box), say = $('.say', box), sqlBox = $('[data-k="sql"]', box);
  const E = {
    玩家: [110, 175, 'id, name, hp', 'players', '实体变成一张表，属性变成列，键 id 变成主键。', 'CREATE TABLE players (id INT, name TEXT, hp INT, PRIMARY KEY (id))'],
    物品: [520, 175, 'id, name, kind', 'items', '实体变成一张表。', 'CREATE TABLE items (id INT, name TEXT, kind TEXT, PRIMARY KEY (id))'],
    一局: [110, 40, 'id, day, score', 'games', '实体变成一张表；因为“玩了”是一对多，“多”的这边加一列 player。', 'CREATE TABLE games (id INT, day INT, score INT,\n  player INT REFERENCES players(id), PRIMARY KEY (id))'],
    箱子: [110, 330, 'x, y, color', 'chests', '实体变成一张表，坐标 (x, y) 两列合起来当主键；因为“主人”是一对多，加一列 owner。', 'CREATE TABLE chests (x INT, y INT, color TEXT,\n  owner INT REFERENCES players(id), PRIMARY KEY (x, y))'],
    格子: [520, 330, 'no, qty', 'slots', '弱实体：只有格号认不出是哪个，主键要带上箱子的主键 (chest_x, chest_y)，外键是两列的；箱子删了它跟着删。“装着”是多对一，所以还有一列 item。', 'CREATE TABLE slots (chest_x INT, chest_y INT, no INT, qty INT,\n  item INT REFERENCES items(id),\n  FOREIGN KEY (chest_x, chest_y) REFERENCES chests(x, y) ON DELETE CASCADE,\n  PRIMARY KEY (chest_x, chest_y, no))'],
  };
  const R = {
    拥有: [315, 175, '玩家', '物品', 'M', 'N', 'qty', '多对多：单独建一张表，两边的主键合起来当主键，联系的属性 qty 也放进来。', 'CREATE TABLE owns (player INT REFERENCES players(id),\n  item INT REFERENCES items(id), qty INT,\n  PRIMARY KEY (player, item))'],
    玩了: [110, 108, '玩家', '一局', '1', 'N', '', '一对多：不用单独建表，在“多”的那边（games）加外键 player。', '-- 见 games 表的 player 列'],
    主人: [110, 252, '玩家', '箱子', '1', 'N', '', '一对多：在 chests 里加外键 owner。', '-- 见 chests 表的 owner 列'],
    放: [315, 330, '箱子', '格子', '1', 'N', '', '这是弱实体靠的“标识联系”（双线菱形）：它已经包含在 slots 的主键 (chest_x, chest_y, no) 里了。', '-- 见 slots 表的主键和两列的外键'],
    装着: [520, 252, '格子', '物品', 'N', '1', '', '多对一：一个格子只装一种东西，外键 item 加在格子（“多”的那边）。', '-- 见 slots 表的 item 列'],
    合成: [585, 72, '物品', '物品', 'M', 'N', 'qty', '物品和物品自己的多对多（自联系）：单独一张表，两列都参照 items，要起不同的名字：product 和 part。', 'CREATE TABLE recipe (product INT REFERENCES items(id),\n  part INT REFERENCES items(id), qty INT,\n  PRIMARY KEY (product, part))'],
  };
  let sel = '玩家';
  const draw = () => {
    let h = '';
    const line = (x1, y1, x2, y2, dbl, lab, lx, ly) => {
      h += '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" stroke="var(--ink-2)" stroke-width="' + (dbl ? 4 : 1.4) + '"/>' + (dbl ? '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" stroke="var(--card)" stroke-width="1.6"/>' : '');
      if (lab) h += txt(lx, ly, lab, {s: 13, c: 'var(--ter)', w: 1});
    };
    Object.entries(R).forEach(([n, [x, y, a, b, ca, cb]]) => {
      const [ax, ay] = E[a], [bx, by] = E[b], weak = n === '放';
      if (a === b) { line(ax + 40, ay - 18, x - 10, y + 14, 0, ca, (ax + 40 + x) / 2 - 12, (ay - 18 + y) / 2 + 4); line(ax + 60, ay - 18, x + 8, y + 18, 0, cb, (ax + 60 + x) / 2 + 14, (ay + y) / 2 + 6); return; }
      const mx1 = (ax + x) / 2, my1 = (ay + y) / 2, mx2 = (bx + x) / 2, my2 = (by + y) / 2, vert = ax === bx;
      line(ax, ay, x, y, 0, ca, mx1 + (vert ? 12 : 0), my1 + (vert ? 4 : -8));
      line(x, y, bx, by, weak, cb, mx2 + (vert ? 12 : 0), my2 + (vert ? 4 : -8));
    });
    Object.entries(R).forEach(([n, [x, y, , , , , attr]]) => {
      const on = sel === n, w = 46, hh = 22, pts = [[x, y - hh], [x + w, y], [x, y + hh], [x - w, y]].map(p => p.join(',')).join(' ');
      h += '<g data-n="' + n + '" style="cursor:pointer"><polygon points="' + pts + '" fill="' + (on ? 'var(--main)' : 'var(--paper-2)') + '" stroke="var(--main)" stroke-width="1.4"/>';
      if (n === '放') h += '<polygon points="' + [[x, y - hh + 5], [x + w - 9, y], [x, y + hh - 5], [x - w + 9, y]].map(p => p.join(',')).join(' ') + '" fill="none" stroke="var(--main)" stroke-width="1.2"/>';
      h += txt(x, y + 5, n, {s: 13.5, c: on ? 'var(--card)' : 'var(--ink)', halo: false}) + (attr ? txt(x, y + 38, '（' + attr + '）', {s: 11.5, c: 'var(--ink-3)'}) : '') + '</g>';
    });
    Object.entries(E).forEach(([n, [x, y, at]]) => {
      const on = sel === n, w = 104, hh = 46;
      h += '<g data-n="' + n + '" style="cursor:pointer"><rect x="' + (x - w / 2) + '" y="' + (y - hh / 2) + '" width="' + w + '" height="' + hh + '" rx="3" fill="' + (on ? 'var(--main)' : 'var(--card)') + '" stroke="var(--main)" stroke-width="1.6"/>';
      if (n === '格子') h += '<rect x="' + (x - w / 2 + 4) + '" y="' + (y - hh / 2 + 4) + '" width="' + (w - 8) + '" height="' + (hh - 8) + '" rx="2" fill="none" stroke="' + (on ? 'var(--card)' : 'var(--main)') + '" stroke-width="1.2"/>';
      h += txt(x, y - 3, n, {s: 15, w: 1, c: on ? 'var(--card)' : 'var(--ink)', halo: false}) + txt(x, y + 14, at, {s: 11, c: on ? 'var(--card)' : 'var(--ink-3)', halo: false}) + '</g>';
    });
    svg.innerHTML = h;
    const info = E[sel] ? E[sel] : R[sel];
    say.innerHTML = '<b>' + sel + '</b>' + (E[sel] ? ' → 表 <code>' + E[sel][3] + '</code>：' + E[sel][4] : '（' + R[sel][2] + ' ' + R[sel][4] + ' : ' + R[sel][5] + ' ' + R[sel][3] + '）：' + R[sel][7]);
    sqlBox.textContent = E[sel] ? E[sel][5] : R[sel][8];
  };
  svg.addEventListener('click', e => { const g = e.target.closest('g[data-n]'); if (!g) return; sel = g.dataset.n; draw(); });
  draw();
});
