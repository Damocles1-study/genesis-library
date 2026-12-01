(function(){
'use strict';
const $ = (s, r) => (r || document).querySelector(s);
const $$ = (s, r) => [...(r || document).querySelectorAll(s)];
const MAP0 = [
  '~~~~~~~~~~~~~~~~',
  '~~::....T...::~~',
  '~:..T.....##..:~',
  '~:.....T..#...:~',
  '~:.TT.........:~',
  '~:......~~..T.:~',
  '~:..##..~~....:~',
  '~:T.........T.:~',
  '~~::..T.....::~~',
  '~~~~~~~~~~~~~~~~',
];
const COL = {'~': '#4a90c8', '.': '#7cc35a', ':': '#e8d48a', '#': '#8a8a8a', 'T': '#2e7d32', 'W': '#a0522d'};
const NAME = {'~': '水', '.': '草地', ':': '沙滩', '#': '石头', 'T': '树', 'W': '木块'};
const W = 16, H = 10, P0 = [7, 4], M0 = [13, 7];
let customMap = null;

/* ---------- 画一个“小岛窗口” ---------- */
function newState(map){
  return {grid: (map || customMap || MAP0).map(r => r.split('')), px: P0[0], py: P0[1], fx: 1, fy: 0,
    mx: M0[0], my: M0[1], wood: 0, steps: 0, caught: false, won: false, history: [], water: []};
}
function paint(cv, s, o){
  o = o || {};
  const box = cv.parentElement.clientWidth || 600;
  const cell = Math.max(14, Math.min(36, Math.floor((box - 4) / W)));
  const top = o.noText ? 0 : 30;
  const dpr = window.devicePixelRatio || 1;
  cv.width = (W * cell) * dpr; cv.height = (H * cell + top) * dpr;
  cv.style.width = W * cell + 'px'; cv.style.height = H * cell + top + 'px';
  const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.fillStyle = '#ffffff'; g.fillRect(0, 0, W * cell, H * cell + top);
  const only = o.only;   // 第 1 天只画三格
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    let c = o.allGrass ? '.' : s.grid[y][x];
    if (only) { const k = only.find(a => a[0] === x && a[1] === y); if (!k) continue; c = k[2]; }
    g.fillStyle = COL[c]; g.fillRect(x * cell, top + y * cell, cell, cell);
    g.strokeStyle = '#333'; g.lineWidth = 1; g.strokeRect(x * cell + .5, top + y * cell + .5, cell - 1, cell - 1);
  }
  const dot = (x, y, col, r) => { g.beginPath(); g.arc(x * cell + cell / 2, top + y * cell + cell / 2, r, 0, 7); g.fillStyle = col; g.fill(); };
  if (o.player !== false && !only && !o.allGrass) {
    dot(s.px, s.py, '#ffffff', cell * .35);
    if (o.eye !== false) dot(s.px + s.fx * .22, s.py + s.fy * .22, '#000', Math.max(2, cell * .13));
  }
  if (o.mob) dot(s.mx, s.my, '#e53935', cell * .3);
  if (!o.noText) {
    g.fillStyle = '#000'; g.font = '15px Arial, sans-serif'; g.textBaseline = 'middle';
    const msg = s.caught ? '被团团抓住了！按 Z 撤销' : s.won ? '团团被围住了，你赢了！' : '';
    g.fillText(o.text != null ? o.text : '木头 ' + s.wood + '    步数 ' + s.steps + (msg ? '    ' + msg : ''), 4, 15);
  }
}

/* ---------- 游戏规则（和第 13 天的 Python 程序一样） ---------- */
const canWalk = (s, x, y) => s.grid[y][x] === '.' || s.grid[y][x] === ':';
const playing = s => !s.caught && !s.won;
function trapped(s){ return ![[1,0],[-1,0],[0,1],[0,-1]].some(d => canWalk(s, s.mx + d[0], s.my + d[1])); }
function check(s){ if (s.px === s.mx && s.py === s.my) s.caught = true; if (!s.caught && trapped(s)) s.won = true; }
function save(s){ s.history.push(JSON.stringify({g: s.grid, p: [s.px, s.py, s.fx, s.fy, s.mx, s.my, s.wood, s.steps]})); }
function undo(s){ const h = s.history.pop(); if (!h) return; const o = JSON.parse(h); s.grid = o.g; [s.px, s.py, s.fx, s.fy, s.mx, s.my, s.wood, s.steps] = o.p; s.caught = s.won = false; s.water = []; }
function mobStep(s){
  let dx = s.px > s.mx ? 1 : s.px < s.mx ? -1 : 0, dy = s.py > s.my ? 1 : s.py < s.my ? -1 : 0;
  if (dx && canWalk(s, s.mx + dx, s.my)) s.mx += dx; else if (dy && canWalk(s, s.mx, s.my + dy)) s.my += dy;
}
function move(s, dx, dy){
  if (!playing(s)) return;
  s.fx = dx; s.fy = dy;
  const nx = s.px + dx, ny = s.py + dy;
  if (canWalk(s, nx, ny)) { save(s); s.px = nx; s.py = ny; s.steps++; if (s.steps % 2 === 0) mobStep(s); }
  check(s);
}
function dig(s){ if (!playing(s)) return; const tx = s.px + s.fx, ty = s.py + s.fy; if (s.grid[ty][tx] === 'T' || s.grid[ty][tx] === 'W') { save(s); s.grid[ty][tx] = '.'; s.wood++; } }
function build(s){ if (!playing(s)) return; const tx = s.px + s.fx, ty = s.py + s.fy; if (s.wood > 0 && canWalk(s, tx, ty) && !(tx === s.mx && ty === s.my)) { save(s); s.grid[ty][tx] = 'W'; s.wood--; } check(s); }
function pour(s, redraw){
  if (!playing(s)) return;
  const tx = s.px + s.fx, ty = s.py + s.fy;
  if (s.grid[ty][tx] !== '.') return;
  save(s); s.grid[ty][tx] = '~'; s.water.push([tx, ty, 0]);
  const flow = () => {
    if (!s.water.length) return;
    const r = s.water[0][2];
    while (s.water.length && s.water[0][2] === r) {
      const [x, y, rr] = s.water.shift();
      if (rr === 3) continue;
      for (const [dx, dy] of [[1,0],[-1,0],[0,1],[0,-1]]) {
        const nx = x + dx, ny = y + dy;
        if (s.grid[ny][nx] === '.' && !(nx === s.px && ny === s.py) && !(nx === s.mx && ny === s.my)) { s.grid[ny][nx] = '~'; s.water.push([nx, ny, rr + 1]); }
      }
    }
    check(s); redraw(); setTimeout(flow, 250);
  };
  flow();
}

/* ---------- 装置：先玩一下 ---------- */
const play = $('#playFig');
if (play) {
  const cv = $('canvas', play), say = $('.say', play);
  let s = newState();
  const draw = () => { paint(cv, s, {mob: true}); say.textContent = s.won ? '赢了！想再来一局，点“重来”。' : s.caught ? '被抓住了。按 Z（或“撤销”）退回去几步，换个走法。' : '方向键走，空格挖，B 放木块，W 倒水，Z 撤销。先点一下这个框。'; };
  const act = {Up: () => move(s, 0, -1), Down: () => move(s, 0, 1), Left: () => move(s, -1, 0), Right: () => move(s, 1, 0),
    dig: () => dig(s), build: () => build(s), pour: () => pour(s, draw), undo: () => undo(s), reset: () => { s = newState(); }};
  play.tabIndex = 0;
  play.addEventListener('keydown', e => {
    const k = {ArrowUp: 'Up', ArrowDown: 'Down', ArrowLeft: 'Left', ArrowRight: 'Right', ' ': 'dig', b: 'build', B: 'build', w: 'pour', W: 'pour', z: 'undo', Z: 'undo'}[e.key];
    if (k) { e.preventDefault(); act[k](); draw(); }
  });
  $$('button[data-k]', play).forEach(b => b.addEventListener('click', () => { act[b.dataset.k](); draw(); play.focus({preventScroll: true}); }));
  play.loadMap = m => { customMap = m; s = newState(); draw(); };
  draw();
  addEventListener('resize', draw);
}

/* ---------- 每一天的“窗口长这样” ---------- */
function stage(n){
  const s = newState(MAP0);
  if (n >= 6) { s.px = 5; s.py = 4; s.fx = -1; s.fy = 0; s.wood = 2; s.steps = 6; s.grid[4][3] = '.'; s.grid[4][4] = '.'; }
  if (n >= 7) { s.grid[3][4] = 'W'; s.wood = 1; s.steps = 9; }
  if (n >= 9) { s.mx = 10; s.my = 6; }
  if (n === 10) { s.mx = 5; s.my = 5; s.px = 5; s.py = 5; s.caught = true; }
  if (n >= 12) { [[6,6],[7,6],[6,7],[7,7],[5,7],[8,7],[6,5],[7,5]].forEach(([x, y]) => { if (s.grid[y][x] === '.') s.grid[y][x] = '~'; }); s.grid[6][4] = '#'; }
  if (n >= 13) { s.mx = 11; s.my = 2; s.grid[2][12] = 'W'; s.grid[1][11] = 'W'; s.grid[3][11] = 'W'; s.grid[2][10] = '#'; s.px = 11; s.py = 4; s.won = true; s.wood = 0; s.steps = 41; }
  return s;
}
$$('canvas[data-stage]').forEach(cv => {
  const n = +cv.dataset.stage;
  const o = {mob: n >= 9};
  if (n === 1) { o.only = [[0, 0, '.'], [1, 0, '~'], [0, 1, '#']]; o.noText = true; }
  if (n === 2) { o.allGrass = true; o.noText = true; }
  if (n === 3) { o.player = false; o.noText = true; }
  if (n === 4 || n === 5) { o.eye = false; o.noText = true; }
  const draw = () => paint(cv, stage(n), o);
  draw(); addEventListener('resize', draw);
});

/* ---------- 装置：格子和屏幕坐标 ---------- */
const xy = $('#xyFig');
if (xy) {
  const cv = $('canvas', xy), say = $('.say', xy), SIZE = 36;
  let hx = 3, hy = 2;
  const draw = () => {
    const box = cv.parentElement.clientWidth || 600, cell = Math.max(14, Math.min(36, Math.floor((box - 4) / W)));
    const dpr = window.devicePixelRatio || 1;
    cv.width = W * cell * dpr; cv.height = H * cell * dpr; cv.style.width = W * cell + 'px'; cv.style.height = H * cell + 'px';
    const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.fillStyle = '#fff'; g.fillRect(0, 0, W * cell, H * cell);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      g.fillStyle = x === hx && y === hy ? '#ffd54f' : (x + y) % 2 ? '#eef3e6' : '#f8faf4';
      g.fillRect(x * cell, y * cell, cell, cell); g.strokeStyle = '#bbb'; g.strokeRect(x * cell + .5, y * cell + .5, cell - 1, cell - 1);
    }
    g.fillStyle = '#c62828'; g.beginPath(); g.arc(hx * cell, hy * cell, 4, 0, 7); g.fill();
    g.strokeStyle = '#1565c0'; g.lineWidth = 1.5; g.setLineDash([4, 3]);
    g.beginPath(); g.moveTo(W * cell / 2, 0); g.lineTo(W * cell / 2, H * cell); g.moveTo(0, H * cell / 2 + 30 / SIZE * cell); g.lineTo(W * cell, H * cell / 2 + 30 / SIZE * cell); g.stroke(); g.setLineDash([]);
    const sx = -W * SIZE / 2 + hx * SIZE, sy = H * SIZE / 2 - 30 - hy * SIZE;
    say.innerHTML = '第 <b>' + hx + '</b> 列、第 <b>' + hy + '</b> 行 → 小海龟的坐标 (<b>' + sx + '</b>, <b>' + sy + '</b>)。红点就是这一格的左上角，<code>square</code> 从这里出发画正方形。蓝色虚线是小海龟的 x = 0 和 y = 0。';
  };
  const pick = e => { const r = cv.getBoundingClientRect(), cell = r.width / W; hx = Math.max(0, Math.min(W - 1, Math.floor((e.clientX - r.left) / cell))); hy = Math.max(0, Math.min(H - 1, Math.floor((e.clientY - r.top) / cell))); draw(); };
  cv.addEventListener('click', pick); cv.addEventListener('pointermove', e => { if (e.pointerType === 'mouse') pick(e); });
  draw(); addEventListener('resize', draw);
}

/* ---------- 装置：设计你的岛 ---------- */
const ed = $('#editFig');
if (ed) {
  const cv = $('canvas', ed), out = $('textarea', ed), say = $('.say', ed);
  let grid = MAP0.map(r => r.split('')), brush = '.', down = false;
  const locked = (x, y) => x === 0 || y === 0 || x === W - 1 || y === H - 1 || (x === P0[0] && y === P0[1]) || (x === M0[0] && y === M0[1]);
  const text = () => 'MAP = [\n' + grid.map(r => "    '" + r.join('') + "',").join('\n') + '\n]';
  const draw = () => {
    const s = newState(grid.map(r => r.join('')));
    paint(cv, s, {mob: true, eye: false, noText: true});
    out.value = text();
    const n = c => grid.flat().filter(x => x === c).length;
    say.textContent = '树 ' + n('T') + ' 棵，石头 ' + n('#') + ' 块，草地 ' + n('.') + ' 格。最外一圈和“你”“团团”站的两格不能改。';
  };
  const at = e => { const r = cv.getBoundingClientRect(), cell = r.width / W; return [Math.floor((e.clientX - r.left) / cell), Math.floor((e.clientY - r.top) / cell)]; };
  const put = e => { const [x, y] = at(e); if (x < 0 || y < 0 || x >= W || y >= H || locked(x, y)) return; if (grid[y][x] !== brush) { grid[y][x] = brush; draw(); } };
  cv.addEventListener('pointerdown', e => { down = true; cv.setPointerCapture(e.pointerId); put(e); });
  cv.addEventListener('pointermove', e => { if (down) put(e); });
  cv.addEventListener('pointerup', () => { down = false; });
  cv.style.touchAction = 'none';
  $$('button[data-b]', ed).forEach(b => b.addEventListener('click', () => { brush = b.dataset.b; $$('button[data-b]', ed).forEach(x => x.classList.toggle('on', x === b)); }));
  $('[data-x=reset]', ed).addEventListener('click', () => { grid = MAP0.map(r => r.split('')); draw(); });
  $('[data-x=copy]', ed).addEventListener('click', () => { out.select(); try { navigator.clipboard.writeText(out.value); say.textContent = '复制好了。到 IDLE 里，把原来的 MAP = [ … ] 那十二行整个换掉。'; } catch (e) { document.execCommand('copy'); } });
  $('[data-x=try]', ed).addEventListener('click', () => { if (play && play.loadMap) { play.loadMap(grid.map(r => r.join(''))); play.scrollIntoView({behavior: 'smooth', block: 'center'}); play.focus({preventScroll: true}); } });
  draw(); addEventListener('resize', draw);
}

/* ---------- 我做完了 ---------- */
let done = {};
try { done = JSON.parse(localStorage.getItem('genesis-isle-done') || '{}'); } catch (e) {}
const keep = () => { try { localStorage.setItem('genesis-isle-done', JSON.stringify(done)); } catch (e) {} };
function tally(){
  const n = $$('.done input').filter(i => i.checked).length;
  $$('.tally').forEach(t => { t.textContent = n + ' / 14 天'; });
  $$('.daymap a').forEach(a => a.classList.toggle('ok', !!done[a.getAttribute('href').slice(1)]));
}
$$('.done').forEach(lab => {
  const id = lab.closest('section').id, i = $('input', lab);
  i.checked = !!done[id];
  i.addEventListener('change', () => { if (i.checked) done[id] = 1; else delete done[id]; keep(); tally(); });
});
tally();

/* ---------- 复制代码 ---------- */
$$('pre.code').forEach(pre => {
  const b = document.createElement('button'); b.className = 'cp'; b.textContent = '复制'; b.type = 'button';
  b.addEventListener('click', () => {
    const t = $$('.ln', pre).map(l => l.textContent).join('\n');
    try { navigator.clipboard.writeText(t); b.textContent = '复制好了'; setTimeout(() => { b.textContent = '复制'; }, 1500); } catch (e) {}
  });
  pre.before(b);
});
$$('[data-only-new]').forEach(btn => btn.addEventListener('click', () => {
  const pre = btn.closest('.day').querySelector('pre.code');
  const on = pre.classList.toggle('onlynew'); btn.textContent = on ? '显示整个程序' : '只看今天新加的行';
}));
})();
