(function(){
'use strict';
const $ = (s, r) => (r || document).querySelector(s);
const $$ = (s, r) => [...(r || document).querySelectorAll(s)];

/* 关卡：make.py 从第 13 天的 Python 程序里拿出来，连同求解器找到的金牌走法一起放在这里 */
const LV = /*@LEVELS*/[];
const W = 16, H = 10;
const COL = {'~': '#4a90c8', '.': '#7cc35a', ':': '#e8d48a', '#': '#8a8a8a', 'T': '#7cc35a', 'W': '#a0522d'};
const MOBC = {chase: '#e53935', flee: '#1e88e5'};
const DIRS = {U: [0, -1], D: [0, 1], L: [-1, 0], R: [1, 0]};
const NEXT = [[1, 0], [-1, 0], [0, 1], [0, -1]];      // 和 Python 程序一样：右 左 下 上
const KEYTXT = {U: '↑', D: '↓', L: '←', R: '→', S: '空格（挖）', B: 'B（放木块）', P: 'W（倒水）'};
let done;
const store = {
  get(k, d){ try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
  set(k, v){ try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
};

done = store.get('genesis-isle-done', {});

/* ================= 规则（和第 13 天的 Python 程序一模一样） ================= */
const sgn = n => n > 0 ? 1 : n < 0 ? -1 : 0;
function newSim(lv){
  const g = lv.map.slice(); let p = [1, 1], m = [2, 2];
  g.forEach((row, y) => { for (let x = 0; x < row.length; x++) {
    if (row[x] === 'P') p = [x, y];
    if (row[x] === 'M') m = [x, y];
  }});
  const s = {g: g.map(r => r.replace(/[PM]/g, '.')), px: p[0], py: p[1], fx: 1, fy: 0, mx: m[0], my: m[1],
    wood: 0, bk: lv.buckets || 0, turns: 0, caught: false, won: false, kind: lv.kind, mood: null};
  return s;
}
const cp = s => Object.assign({}, s, {g: s.g.slice()});
const at = (s, x, y) => s.g[y][x];
function put(s, x, y, c){ const r = s.g[y]; s.g[y] = r.slice(0, x) + c + r.slice(x + 1); }
function canWalk(s, x, y){ if (x === s.mx && y === s.my) return false; const c = at(s, x, y); return c === '.' || c === ':'; }
function mobCanGo(s, x, y){ if (s.kind === 'flee' && x === s.px && y === s.py) return false; return at(s, x, y) === '.'; }
function trapped(s){ return !NEXT.some(([dx, dy]) => mobCanGo(s, s.mx + dx, s.my + dy)); }
function mobPlan(s){
  let dx = sgn(s.px - s.mx), dy = sgn(s.py - s.my);
  if (s.kind === 'flee') { dx = -dx; dy = -dy; }
  if (Math.abs(s.py - s.my) > Math.abs(s.px - s.mx)) dx = 0; else dy = 0;
  return [dx, dy];
}
function mobStep(s){
  const [dx, dy] = mobPlan(s);
  if ((dx || dy) && mobCanGo(s, s.mx + dx, s.my + dy)) { s.mx += dx; s.my += dy; s.mood = 'move'; }
  else s.mood = 'stuck';
}
function endTurn(s){
  s.turns++; s.mood = null;
  if (s.turns % 2 === 0) mobStep(s);
  if (s.px === s.mx && s.py === s.my) s.caught = true;
  else if (trapped(s)) s.won = true;
}
/* 做一件事。返回 {turn: 算不算一回合, flood: 倒水时一格一格变湿的顺序} */
function act(s, k){
  const r = {turn: false, flood: null};
  if (s.caught || s.won) return r;
  if (DIRS[k]) {
    const [dx, dy] = DIRS[k]; s.fx = dx; s.fy = dy;
    if (canWalk(s, s.px + dx, s.py + dy)) { s.px += dx; s.py += dy; endTurn(s); r.turn = true; }
    return r;
  }
  const tx = s.px + s.fx, ty = s.py + s.fy, c = at(s, tx, ty);
  if (k === 'S' && (c === 'T' || c === 'W')) { put(s, tx, ty, '.'); s.wood++; endTurn(s); r.turn = true; }
  if (k === 'B' && s.wood > 0 && c === '.' && !(tx === s.mx && ty === s.my)) { put(s, tx, ty, 'W'); s.wood--; endTurn(s); r.turn = true; }
  if (k === 'P' && s.bk > 0 && c === '.' && !(tx === s.mx && ty === s.my)) {
    s.bk--; const q = [[tx, ty]]; let wet = 0; r.flood = [];
    while (q.length && wet < 6) {
      const [x, y] = q.shift();
      if (at(s, x, y) === '.' && !(x === s.px && y === s.py) && !(x === s.mx && y === s.my)) {
        put(s, x, y, '~'); wet++; r.flood.push([x, y]);
        NEXT.forEach(([dx, dy]) => q.push([x + dx, y + dy]));
      }
    }
    endTurn(s); r.turn = true;
  }
  return r;
}
function stars(lv, turns){ return turns <= lv.gold ? 3 : turns <= lv.silver ? 2 : 1; }

/* ================= 求解器：从现在这一步起，最少还要几回合 ================= */
function solve(s0, cap){
  cap = cap || 250000;
  const key = s => s.px + ',' + s.py + ',' + s.fx + ',' + s.fy + ',' + s.mx + ',' + s.my + ',' + s.wood + ',' + s.bk + ',' + (s.turns & 1) + s.g.join('');
  const seen = new Map([[key(s0), s0.turns]]);
  let layer = [[s0, '']], n = 0;
  for (let d = 0; d < 60 && layer.length; d++) {
    const next = [];
    for (let i = 0; i < layer.length; i++) {
      const [s, p] = layer[i];
      for (const k of 'UDLRSBP') {
        const t = cp(s), r = act(t, k);
        if (t.caught) continue;
        if (!r.turn && t.fx === s.fx && t.fy === s.fy) continue;
        if (t.won) return {turns: t.turns - s0.turns, path: p + k};
        const kk = key(t);
        if (seen.has(kk) && seen.get(kk) <= t.turns) continue;
        seen.set(kk, t.turns);
        if (++n > cap) return {cap: true};
        (r.turn ? next : layer).push([t, p + k]);
      }
    }
    layer = next;
  }
  return null;
}

/* ================= 画一个“小岛窗口” ================= */
function cellFor(cv){ const box = cv.parentElement.clientWidth || 600; return Math.max(14, Math.min(36, Math.floor((box - 4) / W))); }
function paint(cv, s, o){
  o = o || {};
  const cell = o.cell || cellFor(cv), top = o.noText ? 0 : Math.round(cell * 0.9), dpr = window.devicePixelRatio || 1;
  const w = W * cell, h = H * cell + top;
  cv.width = w * dpr; cv.height = h * dpr; cv.style.width = w + 'px'; cv.style.height = h + 'px';
  const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.fillStyle = '#ffffff'; g.fillRect(0, 0, w, h);
  const hide = o.hide || [];                   // 水还没流到的格子，先画成草地
  const dot = (x, y, col, r) => { g.beginPath(); g.arc(x * cell + cell / 2, top + y * cell + cell / 2, r, 0, 7); g.fillStyle = col; g.fill(); };
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    let c = o.allGrass ? '.' : s.g[y][x];
    if (o.only) { const k = o.only.find(a => a[0] === x && a[1] === y); if (!k) continue; c = k[2]; }
    if (hide.some(a => a[0] === x && a[1] === y)) c = '.';
    g.fillStyle = COL[c] || '#fff'; g.fillRect(x * cell, top + y * cell, cell, cell);
    g.strokeStyle = '#333'; g.lineWidth = 1; g.strokeRect(x * cell + .5, top + y * cell + .5, cell - 1, cell - 1);
    if (o.decor !== false) {
      if (c === 'T') dot(x, y, '#1b5e20', cell * .4);
      if (c === '#') dot(x - .12, y - .12, '#b8b8b8', cell * .15);
    }
  }
  if (o.mark) o.mark(g, cell, top);
  if (o.only || o.allGrass || o.player === false) return;
  dot(s.px, s.py, '#ffffff', cell * .35);
  if (o.eye !== false) dot(s.px + s.fx * .22, s.py + s.fy * .22, '#000', Math.max(2, cell * .13));
  if (o.mob !== false) {
    const [mx, my] = o.mobAt || [s.mx, s.my];
    if (o.halo !== false && s.turns % 2 === 1 && !s.won && !s.caught) dot(mx, my, '#f2c200', cell * .45);
    dot(mx, my, MOBC[s.kind] || MOBC.chase, cell * .33);
    dot(mx - .12, my - .06, '#fff', Math.max(1.5, cell * .11));
    dot(mx + .12, my - .06, '#fff', Math.max(1.5, cell * .11));
    if (s.mood === 'stuck' && !s.won && o.mood !== false) {
      g.fillStyle = '#c62828'; g.font = 'bold ' + Math.round(cell * .55) + 'px sans-serif'; g.textAlign = 'center';
      g.fillText('!', mx * cell + cell * .85, top + my * cell + cell * .35); g.textAlign = 'left';
    }
  }
  if (!o.noText) {
    g.fillStyle = '#000'; g.font = Math.max(11, Math.round(cell * .42)) + 'px sans-serif'; g.textBaseline = 'middle';
    g.fillText(o.text != null ? o.text : (o.name ? o.name + '  ' : '') + '回合 ' + s.turns + '  木头 ' + s.wood + (o.bucket ? '  水桶 ' + s.bk : ''), 4, top / 2);
  }
  if (o.banner && (s.won || s.caught)) {
    const bw = Math.min(w - 20, cell * 9.5), bh = cell * 3, bx = (w - bw) / 2, by = top + (H * cell - bh) / 2;
    g.fillStyle = 'rgba(255,255,255,.93)'; g.strokeStyle = s.won ? '#e6a700' : '#c62828'; g.lineWidth = 2;
    g.fillRect(bx, by, bw, bh); g.strokeRect(bx, by, bw, bh);
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = 'bold ' + Math.round(cell * 1.3) + 'px sans-serif';
    g.fillStyle = s.won ? '#e6a700' : '#c62828';
    g.fillText(s.won ? '★'.repeat(o.banner) + '☆'.repeat(3 - o.banner) : '哎呀！', w / 2, by + bh / 2);
    g.textAlign = 'left';
  }
}

/* ================= 装置：先玩一下 ================= */
const play = $('#playFig');
let loadMine = null;
if (play && LV.length) {
  const cv = $('canvas', play), say = $('.say', play), lvBox = $('.lvls', play), tipBox = $('.tipline', play);
  let best = store.get('genesis-isle-stars', {});
  let levels = LV.slice(), cur = 0, s, hist, anim = null, replaying = null, auto = false;
  const mine = store.get('genesis-isle-mine', null);
  if (mine) levels.push(mine);
  const lv = () => levels[cur];
  const lvKey = i => i < LV.length ? String(i) : 'mine';
  function start(i){
    if (i != null) cur = i;
    stopReplay(); s = newSim(lv()); hist = []; anim = null; tipBox.textContent = '诀窍：' + lv().tip; draw(); buttons();
  }
  function buttons(){
    lvBox.innerHTML = '';
    levels.forEach((l, i) => {
      const b = document.createElement('button'); b.type = 'button';
      const st = best[lvKey(i)] || 0;
      b.innerHTML = (i < LV.length ? '第 ' + (i + 1) + ' 关' : '我的关卡') + '<small>' + '★'.repeat(st) + '☆'.repeat(3 - st) + '</small>';
      b.className = i === cur ? 'on' : ''; b.addEventListener('click', () => { start(i); play.focus({preventScroll: true}); });
      lvBox.appendChild(b);
    });
    const total = LV.reduce((a, l, i) => a + (best[i] || 0), 0);
    $$('.starsum').forEach(e => { e.textContent = total + ' / ' + LV.length * 3; });
    badges();
  }
  function msg(){
    if (anim) return '水在流……先等一等。';
    if (auto) return '这是电脑找到的金牌走法，看它怎么走。';
    if (s.caught) return '被团团抓住了！按 Z（撤销）退一步，或者点“重来”。';
    if (s.won) { const st = stars(lv(), s.turns); return '你赢了！用了 ' + s.turns + ' 回合，' + st + ' 颗星。' + (st < 3 ? '金牌是 ' + lv().gold + ' 回合以内，再试试？' : '金牌！') + (cur + 1 < levels.length ? '　点“下一关”接着玩。' : ''); }
    if (s.mood === 'stuck') return '团团想往你那边走，可那边过不去，它只好站着生气（红色的叹号）。';
    if (s.turns % 2 === 1) return '团团在发金光：你再做一件事，它就走一步。';
    if (s.turns === 0) return '方向键走，空格挖，B 放木块' + (s.bk ? '，W 倒水' : '') + '，Z 撤销。先点一下这个框。';
    return '';
  }
  function draw(){
    paint(cv, s, {name: lv().name.replace(/ · .*/, ''), bucket: true, banner: s.won ? stars(lv(), s.turns) : 1,
      hide: anim ? anim.tiles.slice(anim.shown) : null, mobAt: anim ? anim.m : null});
    say.textContent = msg();
  }
  function win(){
    const k = lvKey(cur), st = stars(lv(), s.turns);
    if (!auto && st > (best[k] || 0)) { best[k] = st; store.set('genesis-isle-stars', best); buttons(); }
  }
  function doKey(k, inner){
    if (anim || (auto && !inner)) return;
    if (k === 'Z') { const h = hist.pop(); if (h) { s = h; } draw(); return; }
    const before = cp(s), r = act(s, k);
    if (r.turn) hist.push(before);
    if (r.flood && r.flood.length) {
      anim = {tiles: r.flood, shown: 0, m: [before.mx, before.my]};
      const tick = () => { anim.shown++; if (anim.shown > anim.tiles.length) { anim = null; if (s.won) win(); draw(); return; } draw(); setTimeout(tick, 120); };
      draw(); setTimeout(tick, 120); return;
    }
    if (s.won) win();
    draw();
  }
  function stopReplay(){ clearTimeout(replaying); replaying = null; auto = false; }
  function replay(){
    start(); const keys = lv().solution; let i = 0;
    if (!keys) { say.textContent = '这一关还没有算过金牌走法：到第 14 天的编辑器里点“算一算”。'; return; }
    const step = () => {
      if (anim) { replaying = setTimeout(step, 150); return; }
      if (i >= keys.length) { replaying = null; auto = false; draw(); say.textContent = '金牌走法就是这样：' + keys.length + ' 次按键，' + s.turns + ' 回合。现在点“重来”，自己走一遍。'; return; }
      doKey(keys[i++], true); replaying = setTimeout(step, 380);
    };
    auto = true; replaying = setTimeout(step, 300); draw();
  }
  function hint(){
    if (s.won) { say.textContent = '已经赢了！'; return; }
    if (s.caught) { say.textContent = '先按 Z 撤销一步。'; return; }
    say.textContent = '想一想……';
    setTimeout(() => {
      const r = solve(cp(s));
      if (!r) say.textContent = '从这里已经赢不了了（比如木头用完了，水也倒错了地方）。按几次 Z 退回去。';
      else if (r.cap) say.textContent = '这一关太大，电脑一下子想不完。按 Z 退几步再问。';
      else say.textContent = '下一步试试按 ' + KEYTXT[r.path[0]] + '。照最好的走法，还要 ' + r.turns + ' 回合（这一局一共 ' + (s.turns + r.turns) + ' 回合）。';
    }, 30);
  }
  const act2 = {Up: 'U', Down: 'D', Left: 'L', Right: 'R', dig: 'S', build: 'B', pour: 'P', undo: 'Z'};
  play.tabIndex = 0;
  play.addEventListener('keydown', e => {
    if (e.target.closest && e.target.closest('button') && (e.key === ' ' || e.key === 'Enter')) return;
    const k = {ArrowUp: 'U', ArrowDown: 'D', ArrowLeft: 'L', ArrowRight: 'R', ' ': 'S', b: 'B', B: 'B', w: 'P', W: 'P', z: 'Z', Z: 'Z', r: 'r', R: 'r', n: 'n', N: 'n'}[e.key];
    if (!k) return;
    e.preventDefault();
    if (k === 'r') start(); else if (k === 'n') start((cur + 1) % levels.length); else doKey(k);
  });
  $$('button[data-k]', play).forEach(b => b.addEventListener('click', () => {
    const k = b.dataset.k;
    if (k === 'reset') start(); else if (k === 'next') start((cur + 1) % levels.length);
    else if (k === 'hint') hint(); else if (k === 'replay') replay(); else doKey(act2[k]);
    play.focus({preventScroll: true});
  }));
  /* 手机上：在小岛上滑一下也能走 */
  let t0 = null;
  cv.addEventListener('pointerdown', e => { t0 = [e.clientX, e.clientY]; });
  cv.addEventListener('pointerup', e => {
    if (!t0) return; const dx = e.clientX - t0[0], dy = e.clientY - t0[1]; t0 = null;
    if (Math.max(Math.abs(dx), Math.abs(dy)) < 18) return;
    doKey(Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'R' : 'L') : (dy > 0 ? 'D' : 'U'));
  });
  cv.style.touchAction = 'pinch-zoom';
  loadMine = l => { levels = LV.slice(); levels.push(l); start(levels.length - 1); };
  start(0);
  addEventListener('resize', draw);
}

/* ================= 成就 ================= */
function badges(){
  const box = $('.badges'); if (!box) return;
  const best = store.get('genesis-isle-stars', {});
  const total = LV.reduce((a, l, i) => a + (best[i] || 0), 0);
  const list = [
    ['画出第一格', done.d1], ['小岛出现了', done.d3], ['会走路了', done.d5], ['团团醒了', done.d8],
    ['第一次赢', done.d9], ['后悔药', done.d10], ['四座岛', done.d13], ['我的关卡', done.d14],
    ['第一颗星', total >= 1], ['六颗星', total >= 6], ['十二颗星', total >= LV.length * 3 && LV.length > 0],
  ];
  box.innerHTML = list.map(([t, ok]) => '<span class="' + (ok ? 'ok' : '') + '">' + (ok ? '★ ' : '☆ ') + t + '</span>').join('');
}

/* ================= 每一天的“窗口长这样” ================= */
function replayTo(i, keys){ const s = newSim(LV[i]); for (const k of keys) act(s, k); return s; }
function stage(n){
  const L1 = LV[0];
  if (n <= 2) return newSim(L1);
  if (n === 3 || n === 4 || n === 5) { const s = newSim(L1); if (n === 5) { s.px = 7; s.py = 5; } return s; }
  if (n === 6) { const s = replayTo(0, 'LLLLUL'); act(s, 'S'); return s; }
  if (n === 7) return replayTo(0, 'LLLLULSLUB');
  if (n === 8) return replayTo(0, 'UUL');
  if (n === 9) return replayTo(0, L1.solution);
  if (n === 10) return replayTo(0, L1.solution.slice(0, 7));
  if (n === 11) return replayTo(0, L1.solution);
  if (n === 12) return replayTo(1, 'D');
  if (n === 13) return replayTo(2, 'UULLDRU');
  return newSim(L1);
}
$$('canvas[data-stage]').forEach(cv => {
  const n = +cv.dataset.stage, o = {};
  if (n === 1) { o.only = [[0, 0, '.'], [1, 0, '~'], [0, 1, '#']]; o.noText = true; }
  if (n === 2) { o.allGrass = true; o.noText = true; }
  if (n === 3) { o.player = false; o.noText = true; }
  if (n === 4 || n === 5) { o.eye = false; o.noText = true; o.halo = false; }
  if (n === 6 || n === 7) { o.text = null; o.halo = false; o.mood = false; }
  if (n === 6 || n === 7) o.text = '木头 ' + stage(n).wood;
  if (n >= 12) o.name = LV[n === 12 ? 1 : 2].name.replace(/ · .*/, '');
  if (n === 13) o.bucket = true;
  if (n === 11) o.banner = 3;
  const draw = () => { if (!LV.length) return; paint(cv, stage(n), o); };
  draw(); addEventListener('resize', draw);
});

/* ================= 装置：格子和屏幕坐标 ================= */
const xy = $('#xyFig');
if (xy) {
  const cv = $('canvas', xy), say = $('.say', xy), SIZE = 36;
  let hx = 3, hy = 2;
  const draw = () => {
    const cell = cellFor(cv), dpr = window.devicePixelRatio || 1;
    cv.width = W * cell * dpr; cv.height = H * cell * dpr; cv.style.width = W * cell + 'px'; cv.style.height = H * cell + 'px';
    const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      g.fillStyle = x === hx && y === hy ? '#ffd54f' : (x + y) % 2 ? '#eef3e6' : '#f8faf4';
      g.fillRect(x * cell, y * cell, cell, cell); g.strokeStyle = '#bbb'; g.strokeRect(x * cell + .5, y * cell + .5, cell - 1, cell - 1);
    }
    g.fillStyle = '#c62828'; g.beginPath(); g.arc(hx * cell, hy * cell, 4, 0, 7); g.fill();
    const y0 = (H * SIZE / 2 + 20) / SIZE * cell;   // 小海龟的 y = 0 在第几格的位置
    g.strokeStyle = '#1565c0'; g.lineWidth = 1.5; g.setLineDash([4, 3]);
    g.beginPath(); g.moveTo(W * cell / 2, 0); g.lineTo(W * cell / 2, H * cell); g.moveTo(0, y0); g.lineTo(W * cell, y0); g.stroke(); g.setLineDash([]);
    const sx = -W * SIZE / 2 + hx * SIZE, sy = H * SIZE / 2 + 20 - hy * SIZE;
    say.innerHTML = '第 <b>' + hx + '</b> 列、第 <b>' + hy + '</b> 行 → 小海龟的坐标 (<b>' + sx + '</b>, <b>' + sy + '</b>)。红点是这一格的左上角，<code>square</code> 从这里出发画正方形。蓝色虚线是小海龟的 x = 0 和 y = 0。';
  };
  const pick = e => { const r = cv.getBoundingClientRect(), cell = r.width / W; hx = Math.max(0, Math.min(W - 1, Math.floor((e.clientX - r.left) / cell))); hy = Math.max(0, Math.min(H - 1, Math.floor((e.clientY - r.top) / cell))); draw(); };
  cv.addEventListener('click', pick); cv.addEventListener('pointermove', e => { if (e.pointerType === 'mouse') pick(e); });
  draw(); addEventListener('resize', draw);
}

/* ================= 装置：团团往哪走（第 8 天） ================= */
const mf = $('#mobFig');
if (mf && LV.length) {
  const cv = $('canvas', mf), say = $('.say', mf);
  const MAP = ['~~~~~~~~~~~~~~~~', '~::::::::::::::~', '~:....#.......:~', '~:....#...T...:~', '~:..........:.:~',
               '~:.:::....M...:~', '~:.....#......:~', '~:..T.........:~', '~::::::::::::::~', '~~~~~~~~~~~~~~~~'];
  const s = newSim({map: MAP, kind: 'chase'}); s.px = 4; s.py = 5; s.turns = 2;
  let mode = 'you';
  const name = c => ({'.': '草地', ':': '沙子', '#': '石头', 'T': '树', '~': '水', 'W': '木块'})[c];
  const draw = () => {
    const [dx, dy] = mobPlan(s), go = (dx || dy) && mobCanGo(s, s.mx + dx, s.my + dy);
    paint(cv, s, {noText: true, eye: false, halo: false, mood: false, mark: (g, cell, top) => {
      if (!(dx || dy)) return;
      const cx = (s.mx + .5) * cell, cy = top + (s.my + .5) * cell;
      g.strokeStyle = go ? '#1b8a2a' : '#c62828'; g.lineWidth = 3; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + dx * cell * .9, cy + dy * cell * .9); g.stroke();
      if (!go) { g.fillStyle = '#c62828'; g.font = 'bold ' + Math.round(cell * .7) + 'px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('✕', cx + dx * cell, cy + dy * cell); g.textAlign = 'left'; }
    }});
    const ax = s.px - s.mx, ay = s.py - s.my;
    const lr = ax === 0 ? '和它同一列' : '在它' + (ax > 0 ? '右' : '左') + '边 ' + Math.abs(ax) + ' 格';
    const ud = ay === 0 ? '和它同一行' : '在它' + (ay > 0 ? '下' : '上') + '边 ' + Math.abs(ay) + ' 格';
    const axis = Math.abs(ay) > Math.abs(ax) ? '上下离得更远，它只想往' + (ay > 0 ? '下' : '上') + '走' : ax === 0 ? '它就在你身边' : (Math.abs(ay) === Math.abs(ax) ? '左右上下一样远，先走左右' : '左右离得更远') + '，它只想往' + (ax > 0 ? '右' : '左') + '走';
    const tx = s.mx + dx, ty = s.my + dy;
    say.innerHTML = '你' + lr + '、' + ud + '。' + axis + (dx || dy ? '。那一格是<b>' + name(at(s, tx, ty)) + '</b>，' + (go ? '<b style="color:#1b8a2a">它走过去</b>。' : '<b style="color:#c62828">走不了，它就站着生气</b>（不会换个方向绕过去）。') : '。');
  };
  const pick = e => {
    const r = cv.getBoundingClientRect(), cell = r.width / W, x = Math.floor((e.clientX - r.left) / cell), y = Math.floor((e.clientY - r.top) / cell);
    if (x < 1 || y < 1 || x > W - 2 || y > H - 2) return;
    if (mode === 'you') { if ('.:'.includes(s.g[y][x]) && !(x === s.mx && y === s.my)) { s.px = x; s.py = y; } }
    else if (s.g[y][x] === '.' && !(x === s.px && y === s.py)) { s.mx = x; s.my = y; }
    draw();
  };
  cv.addEventListener('click', pick);
  $$('button[data-m]', mf).forEach(b => b.addEventListener('click', () => { mode = b.dataset.m; $$('button[data-m]', mf).forEach(x => x.classList.toggle('on', x === b)); }));
  draw(); addEventListener('resize', draw);
}

/* ================= 装置：水往哪儿流（第 13 天） ================= */
const wf = $('#waterFig');
if (wf && LV.length) {
  const cv = $('canvas', wf), say = $('.say', wf), qbox = $('.queue', wf);
  const base = LV[2] || LV[0];
  let s, order = [], shown = 0, timer = null, queueLog = [];
  const reset = () => { clearTimeout(timer); s = newSim(base); s.px = 2; s.py = 7; s.mx = 12; s.my = 2; order = []; shown = 0; queueLog = []; draw(); say.textContent = '点一格草地，在那儿倒一桶水。'; };
  const draw = () => {
    paint(cv, s, {noText: true, eye: false, halo: false, mood: false, hide: order.slice(shown), mark: null});
    const g = cv.getContext('2d'), cell = cv.width / (window.devicePixelRatio || 1) / W;
    g.fillStyle = '#fff'; g.font = 'bold ' + Math.round(cell * .5) + 'px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    order.slice(0, shown).forEach(([x, y], i) => g.fillText(i + 1, (x + .5) * cell, (y + .5) * cell));
    g.textAlign = 'left';
    qbox.innerHTML = '队：' + (queueLog[shown] || []).map(([x, y]) => '<span>(' + x + ', ' + y + ')</span>').join('') ;
  };
  cv.addEventListener('click', e => {
    if (order.length) return;
    const r = cv.getBoundingClientRect(), cell = r.width / W, x = Math.floor((e.clientX - r.left) / cell), y = Math.floor((e.clientY - r.top) / cell);
    if (!s.g[y] || s.g[y][x] !== '.' || (x === s.px && y === s.py) || (x === s.mx && y === s.my)) { say.textContent = '要点一格草地（不能是你或团团站的地方）。'; return; }
    // 和 Python 的 flow() 一样：一次从队头拿一格
    const q = [[x, y]]; let wet = 0; queueLog = [q.slice()];
    while (q.length && wet < 6) {
      const [a, b] = q.shift();
      if (s.g[b][a] === '.' && !(a === s.px && b === s.py) && !(a === s.mx && b === s.my)) {
        put(s, a, b, '~'); wet++; order.push([a, b]); NEXT.forEach(([dx, dy]) => q.push([a + dx, b + dy])); queueLog.push(q.slice(0, 12));
      }
    }
    shown = 0;
    const tick = () => { shown++; draw(); say.textContent = '第 ' + shown + ' 格变成了水。' + (shown < order.length ? '它的四个邻居排到了队尾。' : '一共湿了 ' + order.length + ' 格' + (order.length < 6 ? '：四周都流不动了（沙子、石头挡住了）。' : '：一桶水最多 6 格。') + '点“再来”换个地方。'); if (shown < order.length) timer = setTimeout(tick, 600); };
    draw(); timer = setTimeout(tick, 300);
  });
  $('[data-x=reset]', wf).addEventListener('click', reset);
  reset(); addEventListener('resize', draw);
}

/* ================= 装置：设计你的关卡（第 14 天） ================= */
const ed = $('#editFig');
if (ed && LV.length) {
  const cv = $('canvas', ed), out = $('textarea', ed), say = $('.say', ed);
  const saved = store.get('genesis-isle-mine', null);
  let grid = (saved ? saved.map : LV[0].map).map(r => r.split('')), brush = '.', down = false;
  let kind = saved ? saved.kind : 'chase', bk = saved ? saved.buckets : 0, result = saved && saved.gold ? {turns: saved.gold, path: saved.solution} : null;
  const locked = (x, y) => x === 0 || y === 0 || x === W - 1 || y === H - 1;
  const mapStr = () => grid.map(r => r.join(''));
  const level = () => {
    const g = result && result.turns ? result.turns : null;
    return {name: '我的关卡', kind, buckets: bk, gold: g || 99, silver: g ? g + Math.max(4, Math.ceil(g / 2)) : 99,
      tip: '这是你自己设计的关卡。', map: mapStr(), solution: result && result.path};
  };
  const text = () => {
    const l = level();
    return "    {'name': '我的关卡', 'kind': '" + kind + "', 'gold': " + (result ? l.gold : '?') + ", 'silver': " + (result ? l.silver : '?') + ",\n" +
      "     'buckets': " + bk + ",\n     'tip': '这是我自己设计的关卡。',\n     'map': [" +
      l.map.map((r, i) => (i ? '             ' : '') + "'" + r + "'").join(',\n') + ']},';
  };
  const count = c => grid.flat().filter(x => x === c).length;
  const draw = () => {
    const ms = mapStr(), s = newSim({map: ms, kind, buckets: bk});
    paint(cv, s, {noText: true, eye: false, halo: false, mood: false, player: count('P') ? undefined : false, mob: count('M') ? undefined : false});
    out.value = text();
    $$('button[data-kind]', ed).forEach(b => b.classList.toggle('on', b.dataset.kind === kind));
    $$('button[data-bk]', ed).forEach(b => b.classList.toggle('on', +b.dataset.bk === bk));
  };
  const at2 = e => { const r = cv.getBoundingClientRect(), cell = r.width / W; return [Math.floor((e.clientX - r.left) / cell), Math.floor((e.clientY - r.top) / cell)]; };
  const putB = e => {
    const [x, y] = at2(e); if (x < 0 || y < 0 || x >= W || y >= H || locked(x, y)) return;
    if (brush === 'P' || brush === 'M') { grid.forEach(r => r.forEach((c, i) => { if (c === brush) r[i] = '.'; })); }
    if (grid[y][x] !== brush) { grid[y][x] = brush; result = null; draw(); say.textContent = '改动了地图：要重新“算一算”。'; }
  };
  cv.addEventListener('pointerdown', e => { down = true; cv.setPointerCapture(e.pointerId); putB(e); });
  cv.addEventListener('pointermove', e => { if (down) putB(e); });
  cv.addEventListener('pointerup', () => { down = false; });
  cv.style.touchAction = 'none';
  $$('button[data-b]', ed).forEach(b => b.addEventListener('click', () => { brush = b.dataset.b; $$('button[data-b]', ed).forEach(x => x.classList.toggle('on', x === b)); }));
  $$('button[data-kind]', ed).forEach(b => b.addEventListener('click', () => { kind = b.dataset.kind; result = null; draw(); }));
  $$('button[data-bk]', ed).forEach(b => b.addEventListener('click', () => { bk = +b.dataset.bk; result = null; draw(); }));
  $('[data-x=reset]', ed).addEventListener('click', () => { grid = LV[0].map.map(r => r.split('')); kind = 'chase'; bk = 0; result = null; draw(); say.textContent = '换回了第 1 关的地图。'; });
  $('[data-x=solve]', ed).addEventListener('click', () => {
    if (count('P') !== 1 || count('M') !== 1) { say.textContent = '地图上要有一个“你”和一只“团团”。'; return; }
    const s0 = newSim({map: mapStr(), kind, buckets: bk});
    if (trapped(s0)) { say.textContent = '团团一开始就被围住了，这一关太简单啦。'; return; }
    say.textContent = '电脑在一步一步地试……';
    setTimeout(() => {
      const r = solve(s0, 400000);
      if (!r) { result = null; say.textContent = '电脑试遍了，这一关赢不了。多种几棵树，或者给一桶水，再试。'; }
      else if (r.cap) { result = null; say.textContent = '这一关太大，电脑没试完。少一点草地、多一点石头和沙子，再试。'; }
      else { result = r; say.textContent = '能赢！最少 ' + r.turns + ' 回合，这就是你的金牌。' + (r.turns < 5 ? '有点太简单了，' : r.turns > 24 ? '挺难的，' : '') + '复制下面的字，贴进 LEVELS 里。'; store.set('genesis-isle-mine', level()); }
      draw();
    }, 30);
  });
  $('[data-x=copy]', ed).addEventListener('click', () => { out.select(); try { navigator.clipboard.writeText(out.value); say.textContent = '复制好了。到 IDLE 里，贴在 LEVELS 最后一个 ] 的上面一行。'; } catch (e) { document.execCommand('copy'); } });
  $('[data-x=try]', ed).addEventListener('click', () => {
    if (count('P') !== 1 || count('M') !== 1) { say.textContent = '地图上要有一个“你”和一只“团团”。'; return; }
    const l = level(); store.set('genesis-isle-mine', l);
    if (loadMine) { loadMine(l); play.scrollIntoView({behavior: 'smooth', block: 'center'}); play.focus({preventScroll: true}); }
  });
  draw(); addEventListener('resize', draw);
}

/* ================= 我做完了 ================= */
function tally(){
  const n = $$('.done input').filter(i => i.checked).length;
  $$('.tally').forEach(t => { t.textContent = n + ' / 14 天'; });
  $$('.daymap a').forEach(a => a.classList.toggle('ok', !!done[a.getAttribute('href').slice(1)]));
  badges();
}
$$('.done').forEach(lab => {
  const id = lab.closest('section').id, i = $('input', lab);
  i.checked = !!done[id];
  i.addEventListener('change', () => { if (i.checked) done[id] = 1; else delete done[id]; store.set('genesis-isle-done', done); tally(); });
});
tally();

/* ================= 复制代码 ================= */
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
