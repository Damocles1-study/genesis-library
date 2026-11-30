/* ---------- 第十一章：Cache 模拟器（和主线 cache_access 一样，LRU） ---------- */
function cacheSim(lines, block, ways){
  const sets = lines / ways, c = {lines, block, ways, sets, v: [], t: [], u: [], clock: 0, hits: 0, miss: 0};
  for (let s = 0; s < sets; s++) { c.v.push(new Array(ways).fill(0)); c.t.push(new Array(ways).fill(0)); c.u.push(new Array(ways).fill(0)); }
  c.split = a => [Math.floor(a / (block * sets)), Math.floor(a / block) % sets, a % block];
  c.access = a => {
    const [tag, idx] = c.split(a); c.clock++;
    for (let w = 0; w < ways; w++) if (c.v[idx][w] && c.t[idx][w] === tag) { c.hits++; c.u[idx][w] = c.clock; return true; }
    c.miss++;
    let vic = 0;
    for (let w = 0; w < ways; w++) { if (!c.v[idx][w]) { vic = w; break; } if (c.u[idx][w] < c.u[idx][vic]) vic = w; }
    c.v[idx][vic] = 1; c.t[idx][vic] = tag; c.u[idx][vic] = c.clock; return false;
  };
  return c;
}
const lg2 = n => Math.round(Math.log2(n));
dev('#cacheFig', fig => {
  const L = $('#ccL'), B = $('#ccB'), Wy = $('#ccW'), fmt = $('#ccFmt'), grid = $('#ccG'), box = $('.kv', fig), say = $('.say', fig);
  const PROG = [
    ['按行读 16×16', () => { const r = []; for (let i = 0; i < 16; i++) for (let j = 0; j < 16; j++) r.push(0x2000 + i * 16 + j); return r; }],
    ['按列读 16×16', () => { const r = []; for (let j = 0; j < 16; j++) for (let i = 0; i < 16; i++) r.push(0x2000 + i * 16 + j); return r; }],
    ['交替读 A[i]、B[i]', () => { const r = []; for (let i = 0; i < 64; i++) r.push(0x2000 + i, 0x2100 + i); return r; }],
    ['一小段读三遍', () => { const r = []; for (let k = 0; k < 3; k++) for (let i = 0; i < 24; i++) r.push(0x2000 + i); return r; }]
  ];
  let p = 0;
  btnRow($('[data-p]', fig), PROG.map(x => x[0]), 0, i => { p = i; draw(); });
  function draw(){
    let lines = +L.value, block = +B.value, ways = Math.min(+Wy.value, lines);
    const c = cacheSim(lines, block, ways), off = lg2(block), idx = lg2(c.sets), tag = 16 - off - idx;
    fmt.innerHTML = '<span class="f0" style="flex:' + Math.max(tag, 1) + '"><b>标记 ' + tag + '</b><small>是哪一块</small></span>' + (idx ? '<span class="f1" style="flex:' + idx + '"><b>组号 ' + idx + '</b><small>坐第几组</small></span>' : '') + (off ? '<span class="f2" style="flex:' + off + '"><b>块内 ' + off + '</b><small>块里第几个</small></span>' : '');
    const tr = PROG[p][1](), res = tr.map(a => c.access(a));
    grid.innerHTML = tr.slice(0, 64).map((a, i) => '<span class="' + (res[i] ? 'hl' : 'mi') + '" title="' + (res[i] ? '命中' : '缺失') + '">' + h16(a) + '<small>' + (res[i] ? '中' : '失') + '</small></span>').join('');
    const per = 1 + tag + block * 16;
    kv(box, [['访问', tr.length + ' 次'], ['命中率', (c.hits / tr.length * 100).toFixed(1) + '%'], ['每行', '1 + ' + tag + ' + ' + block * 16 + ' = ' + per + ' 位'], ['一共', per * lines + ' 位（数据 ' + lines * block * 16 + '）']]);
    say.textContent = (tr.length > 64 ? '格子里只画了前 64 次。' : '') + (ways === lines ? '全相联：没有组号，任何块可以坐任何一行。' : ways === 1 ? '直接映射：每块只有一个座位。' : ways + ' 路组相联：每组 ' + ways + ' 个座位。') + ' 绿色命中，红色缺失。';
  }
  [L, B, Wy].forEach(x => x.addEventListener('change', draw));
  draw();
});
