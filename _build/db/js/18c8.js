/* ---------- 第八章 · 页 ---------- */
// 和主线 encode_row 一样的编码：列数 2 字节；每列一个类型字节，整数 8 字节，文字 2 字节长度 + UTF-8
const U8 = new TextEncoder(), D8 = new TextDecoder();
function encRow(row){
  const out = [row.length & 255, row.length >> 8];
  row.forEach(v => {
    if (v === null) out.push(78);
    else if (typeof v === 'number') { out.push(73); let x = BigInt.asUintN(64, BigInt(v)); for (let i = 0; i < 8; i++) { out.push(Number(x & 255n)); x >>= 8n; } }
    else { const b = U8.encode(String(v)); out.push(84, b.length & 255, b.length >> 8, ...b); }
  });
  return Uint8Array.from(out);
}
function decRow(b){
  const n = b[0] | b[1] << 8, row = []; let i = 2;
  for (let c = 0; c < n; c++) {
    const t = b[i++];
    if (t === 78) row.push(null);
    else if (t === 73) { let x = 0n; for (let k = 7; k >= 0; k--) x = x << 8n | BigInt(b[i + k]); row.push(Number(BigInt.asIntN(64, x))); i += 8; }
    else { const m = b[i] | b[i + 1] << 8; row.push(D8.decode(b.slice(i + 2, i + 2 + m))); i += 2 + m; }
  }
  return row;
}

dev('#latFig', box => {
  const R = [
    ['处理器缓存', 1, '读处理器里的缓存，大约 1 纳秒。放大以后是一秒：眨一下眼。'],
    ['内存', 100, '读一次内存约 100 纳秒，放大后不到两分钟。程序里的变量、Python 的列表都在这儿。'],
    ['固态硬盘', 1e5, '从固态硬盘随机读一页，约几十到一百多微秒，这里取 100 微秒。放大后要一天多：从读内存的“一会儿”变成了“明天再说”。'],
    ['机房里往返一次', 5e5, '同一个机房里两台电脑之间发一个消息再收到回复，约半毫秒，放大后将近一周。第四部的复制和分布式事务，每一步都要付这笔钱。'],
    ['机械硬盘', 1e7, '老式机械硬盘要等磁头移过去、盘片转过来，一次约 10 毫秒，放大后接近四个月。数据库的许多算法，最早都是为了少读几次机械硬盘想出来的。'],
    ['跨大洋往返', 1.5e8, '从中国到美国西海岸，网络包往返一次约一百多毫秒（光在光纤里也要跑这么久），放大后将近五年。'],
  ];
  const human = ns => { const s = ns; if (s < 60) return s + ' 秒'; if (s < 3600) return (s / 60).toFixed(1) + ' 分钟'; if (s < 86400) return (s / 3600).toFixed(1) + ' 小时'; if (s < 86400 * 60) return (s / 86400).toFixed(1) + ' 天'; if (s < 86400 * 730) return (s / 86400 / 30.4).toFixed(1) + ' 个月'; return (s / 86400 / 365).toFixed(1) + ' 年'; };
  const real = ns => ns < 1e3 ? ns + ' 纳秒' : ns < 1e6 ? ns / 1e3 + ' 微秒' : ns / 1e6 + ' 毫秒';
  let cur = 2;
  const draw = () => {
    $('[data-k="bars"]', box).innerHTML = R.map((r, i) => '<div data-i="' + i + '" style="cursor:pointer' + (i === cur ? ';font-weight:700' : '') + '"><span>' + r[0] + '<br><small style="color:var(--ink-3);font-weight:400">' + real(r[1]) + '</small></span><i class="' + (i < 2 ? 'g' : i === 3 || i === 5 ? 't' : '') + '" style="width:' + Math.max(1, Math.log10(r[1] * 10) / Math.log10(R[5][1] * 10) * 100) + '%"></i><b>' + human(r[1]) + '</b></div>').join('');
    $('.say', box).textContent = R[cur][2] + '（横条按对数画。）';
  };
  $('[data-k="bars"]', box).addEventListener('click', e => { const d = e.target.closest('[data-i]'); if (d) { cur = +d.dataset.i; draw(); } });
  draw();
});

dev('#pageFig', box => {
  const SZ = 256, HD = 8;
  const PEOPLE = ISLE_PLAYERS.concat([[6, '小满', 20, '2026-03-01'], [7, '大块头', 19, '2026-03-02'], [8, '小雨', 20, '2026-03-05'], [9, '阿星', 17, '2026-03-09']]);
  let b, next, sel, msg;
  const g16 = o => b[o] | b[o + 1] << 8, s16 = (o, v) => { b[o] = v & 255; b[o + 1] = v >> 8; };
  const hdr = () => ({n: g16(2), fs: g16(4), fe: g16(6)});
  const slot = i => [g16(HD + 4 * i), g16(HD + 4 * i + 2)];
  const setSlot = (i, o, l) => { s16(HD + 4 * i, o); s16(HD + 4 * i + 2, l); };
  const holes = () => { const h = hdr(); let used = 0; for (let i = 0; i < h.n; i++) used += slot(i)[1]; return SZ - h.fe - used; };
  const reset = () => { b = new Uint8Array(SZ); b[0] = 1; s16(2, 0); s16(4, HD); s16(6, SZ); next = 0; sel = -1; msg = '一页空的：页头说“0 个槽，空闲区从第 8 字节到第 256 字节”。'; };
  const compact = () => {
    const h = hdr(), recs = []; for (let i = 0; i < h.n; i++) { const [o, l] = slot(i); recs.push(l ? b.slice(o, o + l) : null); }
    let fe = SZ; recs.forEach((r, i) => { if (!r) return; fe -= r.length; b.set(r, fe); setSlot(i, fe, r.length); });
    b.fill(0, h.fs, fe); s16(6, fe);
  };
  const insert = rec => {
    let h = hdr(); let reuse = -1; for (let i = 0; i < h.n; i++) if (slot(i)[1] === 0) { reuse = i; break; }
    const need = rec.length + (reuse >= 0 ? 0 : 4);
    if (h.fe - h.fs < need) { if (holes() + h.fe - h.fs >= need) { compact(); return insert(rec); } return -1; }
    const fe = h.fe - rec.length; b.set(rec, fe);
    const i = reuse >= 0 ? reuse : h.n; setSlot(i, fe, rec.length);
    if (reuse < 0) { s16(2, h.n + 1); s16(4, h.fs + 4); }
    s16(6, fe); return i;
  };
  const draw = () => {
    const h = hdr(), owner = new Array(SZ).fill(-1);
    for (let i = 0; i < h.n; i++) { const [o, l] = slot(i); for (let k = o; k < o + l; k++) owner[k] = i; }
    let html = '';
    for (let k = 0; k < SZ; k++) {
      let c = k < HD ? 'h' : k < h.fs ? 's' : owner[k] >= 0 ? 'r' : 'f';
      if (sel >= 0 && (owner[k] === sel || (k >= HD + 4 * sel && k < HD + 4 * sel + 4))) c += ' hi';
      html += '<i class="' + c + '" title="第 ' + k + ' 字节">' + (b[k] ? hex2(b[k]) : (c[0] === 'f' && k >= h.fs && k < h.fe ? '' : '00')) + '</i>';
    }
    $('[data-k="bytes"]', box).innerHTML = html;
    kv($('[data-k="kv"]', box), [['槽数', h.n], ['空闲区', h.fs + '—' + h.fe], ['空闲字节', h.fe - h.fs], ['空洞字节', holes()]]);
    let t = '<table class="dbt"><tr><th>槽号</th><th>偏移</th><th>长度</th><th>里面是</th></tr>';
    for (let i = 0; i < h.n; i++) { const [o, l] = slot(i); t += '<tr data-i="' + i + '" style="cursor:pointer" class="' + (i === sel ? 'hi' : '') + '"><td class="n">' + i + '</td><td class="n">' + o + '</td><td class="n">' + l + '</td>' + (l ? '<td>' + esc(decRow(b.slice(o, o + l)).join('，')) + '</td>' : '<td class="null">空槽</td>') + '</tr>'; }
    $('[data-k="slots"]', box).innerHTML = h.n ? t + '</table>' : '';
    $('.say', box).innerHTML = msg;
  };
  $('[data-k="slots"]', box).addEventListener('click', e => { const r = e.target.closest('tr[data-i]'); if (r) { sel = +r.dataset.i; msg = '选中了槽 ' + sel + '：它在页里的字节被框出来了（槽里的 4 个字节，和记录本身）。'; draw(); } });
  $('[data-x="add"]', box).onclick = () => {
    if (next >= PEOPLE.length) { msg = '岛上的人都放过了，点“重来”。'; return draw(); }
    const rec = encRow(PEOPLE[next]), before = holes(), i = insert(rec);
    if (i < 0) { const h = hdr(); msg = '放不下了：' + PEOPLE[next][1] + ' 这一行要 ' + rec.length + ' 个字节，再加一个槽 4 字节，可是空闲区加空洞只剩 ' + (h.fe - h.fs + holes()) + ' 字节。真的数据库这时会去找另一页。'; }
    else { msg = '放进了 ' + PEOPLE[next][1] + '：编码成 ' + rec.length + ' 个字节，放在第 ' + slot(i)[0] + ' 字节起，用的是槽 ' + i + (before && !holes() ? '。空闲区不够，先自动挤了一挤。' : '。'); sel = i; next++; }
    draw();
  };
  $('[data-x="del"]', box).onclick = () => {
    const h = hdr();
    if (sel < 0 || sel >= h.n || !slot(sel)[1]) { msg = '先在下面的槽表里点一行。'; return draw(); }
    const l = slot(sel)[1]; setSlot(sel, 0, 0);
    msg = '删掉了槽 ' + sel + '：只是把槽清成 0。那 ' + l + ' 个字节还在原地（变灰了），成了空洞；空闲区一点没变。'; sel = -1; draw();
  };
  $('[data-x="cmp"]', box).onclick = () => { const x = holes(); compact(); msg = x ? '挤了一挤：活着的记录挪到页尾挨在一起，' + x + ' 字节的空洞并进了空闲区。看槽表：偏移变了，槽号没变。' : '没有空洞，不用挤。'; draw(); };
  $('[data-x="reset"]', box).onclick = () => { reset(); draw(); };
  reset(); draw();
});
