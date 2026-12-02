/* ---------- 第二十二章 ---------- */
dev('#dnsFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig), names = $('#dnsNames'), rb = $('[data-x="rec"]', fig);
  const P = {host: [50, 150, '小格'], local: [175, 150, '本地服务器'], root: [470, 40, '根'], tld: [470, 145, 'test 顶级'], auth: [470, 250, '岛的权威']};
  const RTT = {root: 60, tld: 40, auth: 20};
  const Q = [
    {n: 'www.island.test', t: 'A', zone: 'island.test', ans: 'A 10.0.0.10', ttl: 300},
    {n: 'game.island.test', t: 'A', zone: 'island.test', ans: 'CNAME www.island.test；A 10.0.0.10', ttl: 300},
    {n: 'island.test', t: 'MX', zone: 'island.test', ans: 'MX 10 mail.island.test', ttl: 3600},
    {n: 'mail.sky.test', t: 'A', zone: 'sky.test', ans: 'A 10.0.0.12', ttl: 3600},
    {n: 'nosuch.island.test', t: 'A', zone: 'island.test', ans: null, ttl: 0}
  ];
  let cur = 0, rec = false, now = 0, cache = {}, last = null;
  const live = k => cache[k] && cache[k] > now;
  names.innerHTML = Q.map((q, i) => '<button class="btn' + (i ? '' : ' on') + '" data-q="' + i + '">' + q.n + ' ' + q.t + '</button>').join('');
  function look(){
    const q = Q[cur], key = q.n + ' ' + q.t, msgs = [], R = (a, b, t) => msgs.push([a, b, t]);
    let ms = 2, outq = 0;
    R('host', 'local', q.n + ' 的 ' + q.t + '？');
    if (live(key)) { R('local', 'host', '（缓存）' + q.ans); return {msgs, ms, outq, cached: true}; }
    if (rec) {
      R('local', 'root', '替我问 ' + q.n); R('root', 'tld', '替我问'); R('tld', 'auth', '替我问');
      R('auth', 'tld', q.ans || '没有这个名字'); R('tld', 'root', '转回'); R('root', 'local', '转回');
      ms += RTT.root + 40 + 20; outq = 1;
    } else {
      let from = live('NS ' + q.zone) ? 'auth' : live('NS test') ? 'tld' : 'root';
      if (from === 'root') { R('local', 'root', q.n + '？'); R('root', 'local', '去问 ns.test'); ms += RTT.root; outq++; from = 'tld'; }
      if (from === 'tld') { R('local', 'tld', q.n + '？'); R('tld', 'local', '去问 ns.' + q.zone); ms += RTT.tld; outq++; }
      R('local', 'auth', q.n + '？'); R('auth', 'local', q.ans || '没有这个名字'); ms += RTT.auth; outq++;
    }
    cache['NS test'] = now + 172800; cache['NS ' + q.zone] = now + 86400;
    if (q.ans) cache[key] = now + q.ttl;
    R('local', 'host', q.ans || '没有这个名字（NXDOMAIN）');
    return {msgs, ms, outq, cached: false};
  }
  function draw(){
    let h = '<defs><marker id="dnA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ter)"/></marker></defs>';
    if (last) last.msgs.forEach((m, i) => {
      const a = P[m[0]], b = P[m[1]], off = (i % 2 ? 1 : -1) * (8 + 6 * Math.floor(i / 2) % 18);
      const mx = (a[0] + b[0]) / 2 + off * 0.6, my = (a[1] + b[1]) / 2 + off;
      h += '<path d="M' + a[0] + ' ' + a[1] + 'Q' + mx + ' ' + my + ' ' + b[0] + ' ' + b[1] + '" fill="none" stroke="var(--ter)" stroke-width="1.8" marker-end="url(#dnA)" opacity=".85"/>' + '<circle cx="' + mx + '" cy="' + my + '" r="8" fill="var(--ter)"/>' + txt(mx, my + 4, i + 1, {s: 10, c: 'var(--paper)', halo: false, w: true});
    });
    Object.entries(P).forEach(([k, p]) => { h += '<rect x="' + (p[0] - 48) + '" y="' + (p[1] - 15) + '" width="96" height="30" rx="6" fill="' + (k === 'local' ? 'var(--main)' : k === 'host' ? 'var(--l2)' : 'var(--card)') + '" stroke="var(--ink-3)"/>' + txt(p[0], p[1] + 5, p[2], {s: 12, w: true, halo: false, c: k === 'local' || k === 'host' ? 'var(--paper)' : 'var(--ink)'}); });
    const keys = Object.keys(cache).filter(live);
    h += txt(175, 200, '本地服务器的缓存：', {s: 11, c: 'var(--ink-3)'});
    keys.slice(0, 6).forEach((k, i) => { h += txt(175, 218 + i * 15, k + '（还剩 ' + Math.round(cache[k] - now) + ' 秒）', {s: 10, mono: true, c: 'var(--ink-2)'}); });
    if (!keys.length) h += txt(175, 218, '（空）', {s: 10, c: 'var(--ink-3)'});
    svg.innerHTML = h;
  }
  function go(){
    last = look(); now += 1;
    kv(kvb, [['消息', last.msgs.length + ' 条'], ['本地服务器往外问', last.outq + ' 次'], ['用时约', last.ms + ' 毫秒']]);
    say.innerHTML = last.msgs.map((m, i) => (i + 1) + '. ' + P[m[0]][2] + ' → ' + P[m[1]][2] + '：' + m[2]).join('<br>') + '<br>' + (last.cached ? '缓存里就有，一来一回就完了。' : rec ? '递归的问法：每一级都替上一级去问，再把答案一路转回来。根服务器要替全世界跑腿，所以真实的根和顶级服务器只接受迭代查询。' : '');
    draw();
  }
  names.addEventListener('click', e => { const b = e.target.closest('[data-q]'); if (!b) return; cur = +b.dataset.q; $$('[data-q]', names).forEach(x => x.classList.toggle('on', x === b)); });
  $('[data-x="go"]', fig).addEventListener('click', go);
  $('[data-x="later"]', fig).addEventListener('click', () => { now += 600; last = null; say.innerHTML = '过了 10 分钟：TTL 300 秒的记录过期了，NS 记录（一两天）还在。'; draw(); });
  $('[data-x="flush"]', fig).addEventListener('click', () => { cache = {}; last = null; say.innerHTML = '缓存清空了。'; draw(); });
  rb.addEventListener('click', () => { rec = !rec; rb.classList.toggle('on', rec); rb.textContent = rec ? '换回“迭代”的问法' : '换成“递归”的问法'; });
  say.innerHTML = '选一个名字，点“查”。'; draw();
});
dev('#dnsMsgFig', fig => {
  const box = $('#dmBytes'), kvb = $('.kv', fig), say = $('.say', fig), inp = $('#dmN'), tr = $('#dmT'), rb = $('[data-x="resp"]', fig);
  const T = [['A', 1], ['AAAA', 28], ['MX', 15], ['NS', 2]];
  let t = 0, resp = false;
  tr.innerHTML = T.map((x, i) => '<button class="btn' + (i ? '' : ' on') + '" data-t="' + i + '">' + x[0] + '</button>').join('');
  function draw(){
    const labels = inp.value.trim().replace(/\.$/, '').split('.').filter(Boolean);
    const B = [], cls = [];
    const push = (arr, c) => arr.forEach(b => { B.push(b); cls.push(c); });
    const flags = resp ? 0x8180 : 0x0100, an = resp && t < 2 ? 1 : 0;
    push([0x00, 0x07], 'id'); push([flags >> 8, flags & 255], 'fl'); push([0, 1, 0, an, 0, 0, 0, 0], 'ct');
    let bad = '';
    labels.forEach(l => { const e = Array.from(new TextEncoder().encode(l)); if (e.length > 63) bad = '每个标号最多 63 个字节。'; push([e.length], 'len'); push(e, 'ch'); });
    push([0], 'len'); push([0, T[t][1], 0, 1], 'qt');
    if (an) { push([0xc0, 0x0c, 0, T[t][1], 0, 1, 0, 0, 1, 0x2c], 'an'); push(t === 0 ? [0, 4, 10, 0, 0, 10] : [0, 16, 0x20, 0x01, 0x0d, 0xb8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x10], 'an'); }
    const st = {id: 'background:var(--paper-2)', fl: 'background:var(--main);color:var(--paper)', ct: 'background:var(--paper-2)', len: 'background:var(--l2);color:var(--paper)', ch: '', qt: 'background:var(--l3);color:var(--paper)', an: 'background:var(--ter);color:var(--paper)'};
    box.innerHTML = B.map((b, i) => '<span style="' + st[cls[i]] + '">' + (cls[i] === 'ch' && b >= 32 && b < 127 ? String.fromCharCode(b) : b.toString(16).padStart(2, '0')) + '</span>').join('');
    kv(kvb, [['长度', B.length + ' 字节'], ['标志', '0x' + flags.toString(16).padStart(4, '0') + (resp ? '：QR=1 RD=1 RA=1' : '：RD=1')], ['类型', T[t][0] + ' = ' + T[t][1]]]);
    say.innerHTML = bad || (resp ? (an ? '回答节里的名字只写了 <code>c0 0c</code> 两个字节：这是“压缩指针”，意思是“和第 12 字节开始的那个名字一样”。后面是类型、类别、TTL（0x12c = 300 秒）、长度和地址。' : '回答节这里省略了。') : '紫红两格是标志；蓝色是每个标号前面的长度，最后一个 00 表示名字结束；字母照原样显示；紫色四格是类型和类别（1 = IN，互联网）。');
    rb.classList.toggle('on', resp);
  }
  tr.addEventListener('click', e => { const b = e.target.closest('[data-t]'); if (!b) return; t = +b.dataset.t; $$('[data-t]', tr).forEach(x => x.classList.toggle('on', x === b)); draw(); });
  inp.addEventListener('input', draw);
  rb.addEventListener('click', () => { resp = !resp; draw(); });
  draw();
});
