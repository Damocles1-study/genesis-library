/* ---------- 第十一章 ---------- */
dev('#natFig', fig => {
  const svg = $('svg', fig), tab = $('.mtab', fig), say = $('.say', fig);
  const SRC = [['平板', '192.168.1.100', 5000], ['电脑', '192.168.1.101', 5000], ['平板', '192.168.1.100', 5001]];
  let table = [], next = 40000, last = null;
  function draw(){
    let h = '<rect x="10" y="10" width="250" height="150" rx="10" fill="none" stroke="var(--rule)" stroke-dasharray="5 4"/>' + txt(135, 28, '家里（私有地址）', {s: 11, c: 'var(--ink-3)'});
    h += '<rect x="40" y="44" width="180" height="34" rx="6" fill="var(--card)" stroke="var(--ink-3)"/>' + txt(130, 66, '平板 192.168.1.100', {s: 12});
    h += '<rect x="40" y="100" width="180" height="34" rx="6" fill="var(--card)" stroke="var(--ink-3)"/>' + txt(130, 122, '电脑 192.168.1.101', {s: 12});
    h += '<rect x="270" y="58" width="110" height="60" rx="8" fill="var(--main)"/>' + txt(325, 82, '家里的路由器', {s: 12, c: 'var(--paper)', halo: false}) + txt(325, 100, '203.0.113.5', {s: 11, mono: true, c: 'var(--paper)', halo: false});
    h += '<rect x="450" y="58" width="170" height="60" rx="8" fill="var(--card)" stroke="var(--ink-3)"/>' + txt(535, 82, '服务器', {s: 12, w: true}) + txt(535, 100, '203.0.113.80:7', {s: 11, mono: true});
    if (last) {
      h += '<path d="' + last.path + '" stroke="' + (last.drop ? 'var(--red)' : 'var(--ter)') + '" stroke-width="3" fill="none"/>';
      h += txt(last.tx, last.ty, last.label, {s: 11, c: last.drop ? 'var(--red)' : 'var(--ter)', w: true});
    }
    svg.innerHTML = h;
    tab.innerHTML = '<tr><th>家里的</th><th>门口的</th></tr>' + (table.length ? table.map((r, i) => '<tr' + (last && last.row === i ? ' class="new"' : '') + '><td>' + r[0] + ':' + r[1] + '</td><td>203.0.113.5:' + r[2] + '</td></tr>').join('') : '<tr><td colspan="2">（NAT 表是空的）</td></tr>');
  }
  $$('[data-s]', fig).forEach(b => b.addEventListener('click', () => {
    const s = SRC[+b.dataset.s];
    let i = table.findIndex(r => r[0] === s[1] && r[1] === s[2]);
    if (i < 0) { table.push([s[1], s[2], next++]); i = table.length - 1; }
    const y = s[1].endsWith('100') ? 61 : 117;
    last = {path: 'M220 ' + y + 'L270 88M380 88H450', tx: 415, ty: 140, label: '寄件人改成 203.0.113.5:' + table[i][2], row: i};
    say.innerHTML = s[0] + '从 ' + s[1] + ':' + s[2] + ' 发出。路由器把寄件人改成 <b>203.0.113.5:' + table[i][2] + '</b>，记在表上。服务器只看得见门口的号。';
    draw();
  }));
  $('[data-x="reply"]', fig).addEventListener('click', () => {
    if (!table.length) { say.textContent = '还没人发过信，服务器没有可回的。'; return; }
    const r = table[table.length - 1], y = r[0].endsWith('100') ? 61 : 117;
    last = {path: 'M450 88H380M270 88L220 ' + y, tx: 415, ty: 140, label: '收件人 ' + r[2] + ' → 改回 ' + r[0] + ':' + r[1], row: table.length - 1};
    say.innerHTML = '服务器回信寄到 203.0.113.5:' + r[2] + '。路由器查表，改回 <b>' + r[0] + ':' + r[1] + '</b>，送进家里。';
    draw();
  });
  $('[data-x="knock"]', fig).addEventListener('click', () => {
    last = {path: 'M450 88H380', tx: 415, ty: 140, label: '表上没有 41234：扔掉', drop: true, row: -1};
    say.innerHTML = '外面有人往 203.0.113.5:41234 发了一个包。表上没有这一项，路由器不知道该交给谁，<b>扔掉</b>。';
    draw();
  });
  say.textContent = '点按钮发一个分组。';
  draw();
});
/* IPv6 地址：展开和按 RFC 5952 压缩 */
function v6expand(s){
  s = s.trim().toLowerCase();
  if (!/^[0-9a-f:]+$/.test(s) || (s.match(/::/g) || []).length > 1) return null;
  let parts;
  if (s.includes('::')) { const [a, b] = s.split('::'); const A = a ? a.split(':') : [], B = b ? b.split(':') : []; if (A.length + B.length > 7) return null; parts = A.concat(Array(8 - A.length - B.length).fill('0'), B); }
  else parts = s.split(':');
  if (parts.length !== 8 || parts.some(p => !p.length || p.length > 4)) return null;
  return parts.map(p => p.padStart(4, '0'));
}
function v6compress(full){
  const g = full.map(p => p.replace(/^0+(?=.)/, ''));
  let best = -1, bl = 1;
  for (let i = 0; i < 8; i++) { if (g[i] !== '0') continue; let j = i; while (j < 8 && g[j] === '0') j++; if (j - i > bl) { best = i; bl = j - i; } i = j; }
  if (best < 0) return g.join(':');
  return (g.slice(0, best).join(':') + '::' + g.slice(best + bl).join(':'));
}
dev('#v6Fig', fig => {
  const inp = $('#v6In'), kvb = $('.kv', fig), say = $('.say', fig);
  function draw(){
    const f = v6expand(inp.value);
    if (!f) { kv(kvb, [['结果', '不合法']]); say.innerHTML = '这个写法不合法：可能 <code>::</code> 用了两次，或者组数不对，或者某组超过 4 个字。'; return; }
    const c = v6compress(f), first = parseInt(f[0], 16);
    const kind = f.join('') === '0'.repeat(31) + '1' ? '环回（发给自己）' : f.every(x => x === '0000') ? '未指定' : (first & 0xffc0) === 0xfe80 ? '链路本地（只在这一段线上用）' : (first & 0xff00) === 0xff00 ? '组播' : (first & 0xfe00) === 0xfc00 ? '唯一本地（类似私有地址）' : (first & 0xe000) === 0x2000 ? '全球单播' : '其他';
    kv(kvb, [['完整写法', f.join(':')], ['最短写法', c], ['种类', kind]]);
    say.innerHTML = '一共 8 组，每组 16 位，共 128 位。最短写法：先去掉每组前面的 0，再把<b>最长</b>的一串全 0 组换成 <code>::</code>（一样长取第一串；只有一组 0 不压缩）。';
  }
  inp.addEventListener('input', draw);
  $$('[data-v]', fig).forEach(b => b.addEventListener('click', () => { inp.value = b.dataset.v; draw(); }));
  draw();
});
