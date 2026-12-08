/* ---------- 第十三章 · LSM 树 ---------- */
dev('#lsmFig', box => {
  const MEM = 4, TOMB = null, T = 3, L0MAX = 2;
  const CAPS = [0, 8, 24, 72, 216];
  let mode = 0, mem, lv, user, written, log, look, found, fresh, R;
  const reset = () => { mem = new Map(); lv = [[]]; user = 0; written = 0; log = []; look = new Set(); found = null; fresh = new Set(); R = rng(13); };
  const mergeRuns = runs => {                       // runs 从新到旧
    const out = new Map();
    for (let i = runs.length - 1; i >= 0; i--) runs[i].forEach(([k, v]) => out.set(k, v));
    return [...out.entries()].sort((a, b) => a[0] - b[0]);
  };
  const bottom = i => lv.slice(i + 1).every(l => !l.length);
  const write = (items, i) => {               // 第 i 层现有的文件和更下面都空，才能扔墓碑
    let run = items;
    let dropped = 0;
    if (!lv[i].length && bottom(i)) { run = items.filter(x => x[1] !== TOMB); dropped = items.length - run.length; }
    written += run.length;
    return [run, dropped];
  };
  const ensure = i => { while (lv.length <= i) lv.push([]); };
  const compact = i => {
    ensure(i + 1);
    if (mode === 0) {                               // 分层：第 0 层两个文件，第 i 层一个文件
      if (i === 0 ? lv[0].length < L0MAX : !lv[i].length || lv[i][0].length <= CAPS[i]) return;
      const src = lv[i], dst = lv[i + 1];
      const items = mergeRuns(src.concat(dst));
      lv[i] = []; lv[i + 1] = [];
      const [run, dr] = write(items, i + 1);
      if (run.length) lv[i + 1] = [run];
      fresh.add((i + 1) + ':0');
      log.push((i === 0 ? '第 0 层有 ' + src.length + ' 个文件了' : '第 ' + i + ' 层超过 ' + CAPS[i] + ' 个键') + '，和第 ' + (i + 1) + ' 层' + (dst.length ? '的 ' + dst[0].length + ' 个键' : '') + '一起合并，重写了 ' + run.length + ' 个键' + (dr ? '；这已是最底层，扔掉了 ' + dr + ' 块墓碑' : '') + '。');
      compact(i + 1);
    } else {                                        // 分级：每层攒够 T 个文件一起合成一个
      if (lv[i].length < T) return;
      const src = lv[i];
      const items = mergeRuns(src);
      lv[i] = [];
      const [run, dr] = write(items, i + 1);
      if (run.length) lv[i + 1].unshift(run);
      fresh.add((i + 1) + ':0');
      log.push('第 ' + i + ' 层攒够 ' + T + ' 个文件，合成一个 ' + run.length + ' 个键的文件放到第 ' + (i + 1) + ' 层' + (dr ? '（最底层，扔掉 ' + dr + ' 块墓碑）' : '') + '。');
      compact(i + 1);
    }
  };
  const flush = () => {
    if (!mem.size) { log.push('内存表是空的，没什么可写。'); return; }
    const items = [...mem.entries()].sort((a, b) => a[0] - b[0]);
    const [run, dr] = write(items, 0);
    mem = new Map();
    if (run.length) lv[0].unshift(run);
    fresh.add('0:0');
    log.push('内存表写成第 0 层的一个文件（' + run.length + ' 个键，一次顺序写）' + (dr ? '，下面没有更旧的数据，' + dr + ' 块墓碑直接扔掉' : '') + '。');
    compact(0);
  };
  const put = (k, v) => {
    user++; mem.set(k, v);
    if (mem.size >= MEM) flush();
  };
  const show = x => x[1] === TOMB ? '<i class="tb">' + x[0] + '✕</i>' : '<i>' + x[0] + ':' + esc(x[1]) + '</i>';
  const draw = () => {
    let h = '<div class="lsmv"><b>内存表 ' + mem.size + '/' + MEM + '</b><div>';
    const memItems = [...mem.entries()].sort((a, b) => a[0] - b[0]);
    h += memItems.length ? '<span class="run mem' + (look.has('m') ? found === 'm' ? ' found' : ' look' : '') + '">' + memItems.map(show).join('') + '</span>' : '<span class="empty">（空）</span>';
    h += '</div>';
    lv.forEach((l, i) => {
      if (i > 0 && !l.length && bottom(i - 1)) return;
      const cap = mode === 0 ? (i === 0 ? '最多 ' + L0MAX + ' 个文件' : '最多 ' + CAPS[i] + ' 个键') : '最多 ' + T + ' 个文件';
      h += '<b>第 ' + i + ' 层<br><small>' + cap + '</small></b><div>';
      h += l.length ? l.map((r, j) => { const id = i + ':' + j; return '<span class="run' + (look.has(id) ? found === id ? ' found' : ' look' : '') + (fresh.has(id) ? ' new' : '') + '">' + r.map(show).join('') + '</span>'; }).join('') : '<span class="empty">（空）</span>';
      h += '</div>';
    });
    h += '</div>';
    $('[data-k="view"]', box).innerHTML = h;
    const files = lv.reduce((s, l) => s + l.length, 0);
    kv($('[data-k="kv"]', box), [['用户写了', user + ' 条'], ['写进文件', written + ' 条'], ['写放大', user ? (written / user).toFixed(1) + ' 倍' : '—'], ['文件数', files]]);
    $('.say', box).innerHTML = log.join('<br>');
  };
  const key = () => { const k = parseInt($('[data-k="key"]', box).value, 10); if (!(k >= 0 && k <= 999)) { log = ['键请写 0 到 999 的整数。']; draw(); return null; } return k; };
  const begin = () => { log = []; look = new Set(); found = null; fresh = new Set(); };
  $('[data-x="put"]', box).onclick = () => { const k = key(); if (k === null) return; begin(); const v = ($('[data-k="val"]', box).value || 'x').slice(0, 4); put(k, v); log.unshift('写 ' + k + ':' + esc(v) + '：放进内存表' + (user && !mem.size ? '，内存表满了。' : '。')); draw(); };
  $('[data-x="del"]', box).onclick = () => { const k = key(); if (k === null) return; begin(); put(k, TOMB); log.unshift('删 ' + k + '：不去找旧文件，只在内存表里写一块墓碑 ' + k + '✕。'); draw(); };
  $('[data-x="get"]', box).onclick = () => {
    const k = key(); if (k === null) return; begin();
    const steps = [];
    if (mem.has(k)) { look.add('m'); found = 'm'; const v = mem.get(k); steps.push('内存表里就有：' + (v === TOMB ? '是墓碑，所以 ' + k + ' 已经删掉了' : k + ' = ' + esc(v))); }
    else {
      look.add('m'); steps.push('内存表：没有');
      outer: for (let i = 0; i < lv.length; i++) for (let j = 0; j < lv[i].length; j++) {
        const id = i + ':' + j, hit = lv[i][j].find(x => x[0] === k);
        look.add(id);
        if (hit) { found = id; steps.push('第 ' + i + ' 层第 ' + (j + 1) + ' 个文件：' + (hit[1] === TOMB ? '碰到墓碑，' + k + ' 已经删掉了，不用再往下找' : '找到 ' + k + ' = ' + esc(hit[1]) + '，比它旧的不用看了')); break outer; }
        steps.push('第 ' + i + ' 层第 ' + (j + 1) + ' 个文件：没有');
      }
      if (!found) steps.push('全找遍了，没有 ' + k + '。要是有布隆过滤器，大多数文件可以直接跳过。');
    }
    log = ['找 ' + k + '，从新往旧看了 ' + look.size + ' 个地方：', steps.join(' → ')];
    draw();
  };
  $('[data-x="rnd"]', box).onclick = () => {
    begin();
    for (let t = 0; t < 10; t++) { const k = 1 + Math.floor(R() * 30); if (R() < 0.1) put(k, TOMB); else put(k, 'abcdefghij'[Math.floor(R() * 10)]); }
    log.unshift('随便写了 10 个（键在 1 到 30 之间，约一成是删除）：');
    draw();
  };
  $('[data-x="flush"]', box).onclick = () => { begin(); flush(); draw(); };
  $('[data-x="reset"]', box).onclick = () => { reset(); log = ['清空了。']; draw(); };
  btnRow($('[data-k="mode"]', box), ['分层', '分级'], 0, i => { mode = i; reset(); log = [i ? '分级：每层攒够 3 个文件，一起合成一个放到下一层。' : '分层：第 0 层最多 2 个文件；第 1 层起每层只有一个文件，第 1 层最多 8 个键，往下每层大 3 倍。']; draw(); });
  reset(); log = ['分层：第 0 层最多 2 个文件；第 1 层起每层只有一个文件，第 1 层最多 8 个键，往下每层大 3 倍。先写几个试试。']; draw();
});

dev('#bloomFig', box => {
  const M = 32, K = 3;
  const fnv = s => { let h = 0x811c9dc5; for (const ch of s) { h ^= ch.codePointAt(0); h = Math.imul(h, 0x01000193) >>> 0; } return h >>> 0; };
  const hs = w => { const a = fnv(w), b = fnv('#' + w + '#') | 1; const out = []; for (let i = 0; i < K; i++) out.push(((a + i * b) >>> 0) % M); return out; };
  const MANY = ['草地', '石头', '木头', '沙子', '团团', '小格', '火把', '鸭子'];
  let bits, words, hi, msg, cls;
  const reset = () => { bits = new Array(M).fill(0); words = []; hi = []; cls = ''; msg = '32 格全是 0。放一个词进去，它的 3 格会变成 1。'; };
  const draw = () => {
    $('[data-k="bits"]', box).innerHTML = bits.map((b, i) => '<i class="' + (b ? 'r' : 'f') + (hi.includes(i) ? ' hi' : '') + '" title="第 ' + i + ' 格">' + b + '</i>').join('');
    const n = words.length, ones = bits.reduce((s, b) => s + b, 0);
    kv($('[data-k="kv"]', box), [['放了几个词', n], ['涂成 1 的格', ones + ' / ' + M], ['公式估的误报率', n ? (100 * Math.pow(1 - Math.exp(-K * n / M), K)).toFixed(1) + '%' : '0%'], ['放过的词', n ? words.join('、') : '—']]);
    $('.say', box).innerHTML = msg;
  };
  const add = w => { const h = hs(w); h.forEach(i => { bits[i] = 1; }); if (!words.includes(w)) words.push(w); return h; };
  $('[data-x="add"]', box).onclick = () => {
    const w = $('[data-k="w"]', box).value.trim(); if (!w) return;
    hi = add(w); msg = '“' + esc(w) + '”算出第 ' + hi.join('、') + ' 格，都涂成 1。'; draw();
  };
  $('[data-x="ask"]', box).onclick = () => {
    const w = $('[data-k="w"]', box).value.trim(); if (!w) return;
    hi = hs(w); const zero = hi.filter(i => !bits[i]);
    if (zero.length) msg = '“' + esc(w) + '”算出第 ' + hi.join('、') + ' 格，其中第 ' + zero.join('、') + ' 格是 0：<b>一定没有</b>。不用去翻文件。';
    else if (words.includes(w)) msg = '“' + esc(w) + '”算出第 ' + hi.join('、') + ' 格，全是 1：<b>可能有</b>。去翻文件，真的有。';
    else msg = '“' + esc(w) + '”从没放过，可是第 ' + hi.join('、') + ' 格恰好都被别的词涂成了 1：<b>可能有</b>，去翻了文件才发现没有。这就是<b>误报</b>（冤枉了）。';
    draw();
  };
  $('[data-x="many"]', box).onclick = () => {
    const todo = MANY.filter(w => !words.includes(w)).slice(0, 5);
    if (!todo.length) { msg = '这几个词都放过了。'; return draw(); }
    hi = []; todo.forEach(w => { hi = hi.concat(add(w)); });
    msg = '放进了 ' + todo.join('、') + '。现在问几个没放过的词试试，比如“天空”“月亮”“竹子”“地图”。'; draw();
  };
  $('[data-x="reset"]', box).onclick = () => { reset(); draw(); };
  reset(); draw();
});
