/* ---------- 第七章 ---------- */
const HOSTN = ['甲', '乙', '丙', '丁'];
const macOf = i => '02:00:00:00:00:0' + (i + 1);
dev('#swFig', fig => {
  const svg = $('svg', fig), tab = $('.mtab', fig), say = $('.say', fig);
  const P = [[90, 44], [550, 44], [90, 186], [550, 186]], S = [320, 115];
  let mode = 'sw', table = {}, last = null, fresh = null, sent = 0;
  function draw(){
    let h = '';
    P.forEach((p, i) => {
      const lit = last && last.links.includes(i);
      h += '<path d="M' + S[0] + ' ' + S[1] + 'L' + p[0] + ' ' + p[1] + '" stroke="' + (lit ? (last.src === i ? 'var(--l2)' : 'var(--main)') : 'var(--rule)') + '" stroke-width="' + (lit ? 4 : 2) + '"/>';
    });
    h += '<rect x="' + (S[0] - 62) + '" y="' + (S[1] - 24) + '" width="124" height="48" rx="6" fill="var(--card)" stroke="var(--ink-2)" stroke-width="1.5"/>' + txt(S[0], S[1] + 5, mode === 'sw' ? '交换机' : '集线器', {s: 14, w: true});
    P.forEach((p, i) => {
      const role = !last ? '' : last.src === i ? 'src' : last.got.includes(i) ? 'got' : last.links.includes(i) ? 'drop' : '';
      const fill = role === 'src' ? 'var(--l2)' : role === 'got' ? 'var(--l1)' : role === 'drop' ? 'var(--paper-2)' : 'var(--card)';
      h += '<rect x="' + (p[0] - 46) + '" y="' + (p[1] - 22) + '" width="92" height="44" rx="6" fill="' + fill + '" stroke="var(--ink-3)"/>' + txt(p[0], p[1] - 2, HOSTN[i] + ' · ' + i + ' 号口', {s: 12, w: true, c: role === 'src' || role === 'got' ? 'var(--paper)' : 'var(--ink)', halo: false}) + txt(p[0], p[1] + 14, macOf(i).slice(-5), {s: 10, mono: true, c: role === 'src' || role === 'got' ? 'var(--paper)' : 'var(--ink-3)', halo: false});
      if (role === 'drop') h += txt(p[0], p[1] + 36, '不是给我的，扔掉', {s: 10, c: 'var(--ink-3)'});
    });
    svg.innerHTML = h;
    const rows = Object.keys(table);
    tab.innerHTML = mode === 'hub' ? '<tr><th>集线器没有表：它不看地址</th></tr>' : '<tr><th>MAC 地址</th><th>口</th></tr>' + (rows.length ? rows.map(m => '<tr' + (m === fresh ? ' class="new"' : '') + '><td>' + m + '</td><td>' + table[m] + '</td></tr>').join('') : '<tr><td colspan="2">（空）</td></tr>');
  }
  function send(s, d){
    const links = [s], got = [];
    fresh = null;
    if (mode === 'sw' && table[macOf(s)] !== s) { table[macOf(s)] = s; fresh = macOf(s); }
    let outs;
    if (mode === 'hub' || d < 0 || table[macOf(d)] === undefined) outs = [0, 1, 2, 3].filter(i => i !== s);
    else outs = table[macOf(d)] === s ? [] : [table[macOf(d)]];
    outs.forEach(i => { links.push(i); if (d < 0 || i === d) got.push(i); });
    sent += outs.length;
    last = {src: s, links, got};
    const flood = outs.length > 1;
    say.innerHTML = HOSTN[s] + ' 发给' + (d < 0 ? '大家（广播）' : HOSTN[d]) + '。' + (mode === 'hub' ? '集线器不看地址，每个口都送了一遍。' : (fresh ? '交换机先记下：' + HOSTN[s] + ' 在 ' + s + ' 号口。' : '') + (d < 0 ? '广播，每个口都送。' : flood ? '表上还没有' + HOSTN[d] + '，只好泛洪。' : '表上有' + HOSTN[d] + '，只往 ' + table[macOf(d)] + ' 号口送。')) + ' 到现在一共往外送了 ' + sent + ' 次。';
    draw();
  }
  $$('[data-f]', fig).forEach(b => b.addEventListener('click', () => { const [s, d] = b.dataset.f.split(',').map(Number); send(s, d); }));
  $$('[data-m]', fig).forEach(b => b.addEventListener('click', () => { $$('[data-m]', fig).forEach(x => x.classList.toggle('on', x === b)); mode = b.dataset.m; table = {}; last = null; sent = 0; say.textContent = mode === 'hub' ? '换成集线器了。发几帧看看。' : '换成交换机了，表是空的。'; draw(); }));
  $('[data-x="clear"]', fig).addEventListener('click', () => { table = {}; last = null; say.textContent = '交换表清空了（就像交换机刚开机，或者表项都过期了）。'; draw(); });
  say.textContent = '交换表是空的。先点“甲 → 乙”。';
  draw();
});
dev('#vlanFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const grp = [0, 0, 1, 0, 1, 1, 0, 1];
  let from = -1;
  function draw(){
    const X0 = 60, step = 74;
    let h = '<rect x="40" y="96" width="560" height="40" rx="6" fill="var(--card)" stroke="var(--ink-2)"/>' + txt(320, 156, '一台交换机，两个虚拟局域网', {s: 12, c: 'var(--ink-3)'});
    grp.forEach((g, i) => {
      const x = X0 + i * step, col = g ? 'var(--l2)' : 'var(--red)';
      const lit = from >= 0 && grp[from] === g && i !== from;
      h += '<path d="M' + x + ' 96V60" stroke="' + (lit || i === from ? col : 'var(--rule)') + '" stroke-width="' + (lit || i === from ? 4 : 2) + '"/>';
      h += '<rect x="' + (x - 26) + '" y="20" width="52" height="40" rx="5" fill="' + (i === from ? col : lit ? col : 'var(--card)') + '" stroke="' + col + '" stroke-width="2"/>' + txt(x, 45, (i + 1) + ' 号', {s: 12, w: true, c: i === from || lit ? 'var(--paper)' : 'var(--ink)', halo: false});
      h += '<rect x="' + (x - 14) + '" y="104" width="28" height="24" rx="3" fill="' + col + '" data-p="' + i + '" style="cursor:pointer"/>' + txt(x, 121, g ? '蓝' : '红', {s: 11, c: 'var(--paper)', halo: false});
    });
    svg.innerHTML = h;
  }
  svg.addEventListener('click', e => { const t = e.target.closest('[data-p]'); if (!t) return; const i = +t.dataset.p; grp[i] = 1 - grp[i]; from = -1; say.textContent = (i + 1) + ' 号口现在在' + (grp[i] ? '蓝组' : '红组') + '。'; draw(); });
  const bc = k => { from = k; const same = grp.map((g, i) => i).filter(i => i !== k && grp[i] === grp[k]); say.innerHTML = '从 ' + (k + 1) + ' 号口（' + (grp[k] ? '蓝组' : '红组') + '）发广播，只有 ' + same.map(i => i + 1).join('、') + ' 号口收到。另一组的人完全听不见：两组就像两台独立的交换机。两组之间要说话，得经过路由器（第二部）。'; draw(); };
  $('[data-x="bc"]', fig).addEventListener('click', () => bc(0));
  $('[data-x="bc5"]', fig).addEventListener('click', () => bc(4));
  say.textContent = '点交换机上的小方块，可以把那个口换到另一组。';
  draw();
});
