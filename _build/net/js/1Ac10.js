/* ---------- 第十章 ---------- */
dev('#arpFig', fig => {
  const svg = $('svg', fig), tab = $('.mtab', fig), say = $('.say', fig);
  const H = [['甲', '10.0.1.10', '…:0a', 80], ['乙', '10.0.1.11', '…:0b', 240], ['丁', '10.0.1.12', '…:0c', 400], ['网关', '10.0.1.1', '…:65', 560]];
  let cache = {}, last = null;
  function draw(){
    let h = '<path d="M60 96H600" stroke="var(--rule)" stroke-width="3"/>' + txt(330, 112, '一个局域网（交换机）', {s: 10, c: 'var(--ink-3)'});
    H.forEach((m, i) => {
      const lit = last && (last.ask ? i !== 0 : false) || last && last.ans === i;
      const fill = i === 0 ? 'var(--l2)' : last && last.ans === i ? 'var(--l1)' : lit ? 'var(--paper-2)' : 'var(--card)';
      h += '<path d="M' + m[3] + ' 70V96" stroke="var(--rule)" stroke-width="2"/><rect x="' + (m[3] - 50) + '" y="20" width="100" height="50" rx="6" fill="' + fill + '" stroke="var(--ink-3)"/>' + txt(m[3], 38, m[0], {s: 13, w: true, c: i === 0 || (last && last.ans === i) ? 'var(--paper)' : 'var(--ink)', halo: false}) + txt(m[3], 53, m[1], {s: 10, mono: true, c: i === 0 || (last && last.ans === i) ? 'var(--paper)' : 'var(--ink-3)', halo: false}) + txt(m[3], 65, m[2], {s: 10, mono: true, c: i === 0 || (last && last.ans === i) ? 'var(--paper)' : 'var(--ink-3)', halo: false});
    });
    if (last && last.ask) h += txt(330, 140, '① 甲广播：谁是 ' + last.ip + '？请告诉 10.0.1.10', {s: 12, c: 'var(--main)', w: true}) + txt(330, 160, '② ' + H[last.ans][0] + ' 单独回答：我是 ' + last.ip + '，MAC 是 ' + H[last.ans][2], {s: 12, c: 'var(--l1)', w: true});
    else if (last) h += txt(330, 150, '小本子里有 ' + last.ip + '，不用问，直接发', {s: 12, c: 'var(--ter)', w: true});
    svg.innerHTML = h;
    const ks = Object.keys(cache);
    tab.innerHTML = '<tr><th>甲的 ARP 小本子：IP</th><th>MAC</th></tr>' + (ks.length ? ks.map(k => '<tr' + (last && last.ask && last.ip === k ? ' class="new"' : '') + '><td>' + k + '</td><td>' + cache[k] + '</td></tr>').join('') : '<tr><td colspan="2">（空）</td></tr>');
  }
  $$('[data-g]', fig).forEach(b => b.addEventListener('click', () => {
    const dst = b.dataset.g, same = dst.startsWith('10.0.1.'), hop = same ? dst : '10.0.1.1';
    const ans = H.findIndex(m => m[1] === hop);
    const ask = !cache[hop];
    if (ask) cache[hop] = H[ans][2];
    last = {ip: hop, ask, ans};
    say.innerHTML = (same ? '乙和甲在同一个网（前 24 位一样），问的就是它自己。' : dst === '10.0.1.1' ? '直接发给网关。' : '丙（' + dst + '）不在 10.0.1.0/24 里，要交给网关，所以 ARP 问的是<b>网关</b> 10.0.1.1，不是丙。') + (ask ? '' : ' 第二次就不用再问了。');
    draw();
  }));
  $('[data-x="clr"]', fig).addEventListener('click', () => { cache = {}; last = null; say.textContent = '小本子清空了（过几分钟不用，条目也会自己过期）。'; draw(); });
  say.textContent = '甲的小本子是空的。点一个按钮。';
  draw();
});
dev('#ttlFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const N = ['甲', 'R1', 'R2', 'R3', 'R4', '丙'];
  let T = 2, hops = null;
  function draw(){
    const X = N.map((_, i) => 50 + i * 108);
    let h = '';
    N.forEach((n, i) => { if (i) h += '<path d="M' + (X[i - 1] + 24) + ' 50H' + (X[i] - 24) + '" stroke="var(--rule)" stroke-width="2"/>'; h += '<circle cx="' + X[i] + '" cy="50" r="22" fill="' + (i === 0 ? 'var(--l2)' : i === 5 ? 'var(--l1)' : 'var(--card)') + '" stroke="var(--ink-3)"/>' + txt(X[i], 55, n, {s: 13, w: true, c: i === 0 || i === 5 ? 'var(--paper)' : 'var(--ink)', halo: false}); });
    const die = Math.min(T, 5);
    for (let i = 0; i < die; i++) h += '<path d="M' + (X[i] + 24) + ' 40H' + (X[i + 1] - 24) + '" stroke="var(--main)" stroke-width="3" marker-end="none"/>' + txt((X[i] + X[i + 1]) / 2, 32, 'TTL ' + (T - i), {s: 10, c: 'var(--main)'});
    if (T < 5) h += txt(X[die], 92, '✕ 减到 0', {s: 12, c: 'var(--red)', w: true}) + '<path d="M' + (X[die] - 24) + ' 64H' + (X[0] + 24) + '" stroke="var(--red)" stroke-width="1.5" stroke-dasharray="4 3"/>' + txt((X[0] + X[die]) / 2, 80, '“超时”纸条，署名 ' + N[die], {s: 11, c: 'var(--red)'});
    else h += txt(X[5], 92, '到了，回“在”', {s: 12, c: 'var(--l1)', w: true});
    if (hops) h += txt(20, 124, 'traceroute：' + hops.join('  →  '), {a: 'start', s: 12, w: true});
    svg.innerHTML = h;
    say.innerHTML = T < 5 ? 'TTL 设成 ' + T + '，过 ' + T + ' 台路由器就用完了，第 ' + T + ' 台（' + N[die] + '）把它扔掉，回一张“超时”纸条。甲看纸条上的署名，就知道第 ' + T + ' 站是谁。' : 'TTL 够大，分组到了丙，丙回答“在”。';
  }
  slider('tfT', v => v, v => { T = v; hops = null; draw(); });
  $('[data-x="trace"]', fig).addEventListener('click', () => {
    hops = []; let t = 1;
    const go = () => { T = t; $('#tfT').value = t; $('#tfTO').textContent = t; hops.push(N[Math.min(t, 5)]); draw(); if (t < 5) { t++; setTimeout(go, 600); } };
    go();
  });
});
