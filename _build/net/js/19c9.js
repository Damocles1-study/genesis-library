/* ---------- 第九章 ---------- */
const ipInt = s => { const p = String(s).trim().split('.').map(Number); if (p.length !== 4 || p.some(x => !(x >= 0 && x <= 255) || isNaN(x))) return null; return ((p[0] << 24) | (p[1] << 16) | (p[2] << 8) | p[3]) >>> 0; };
const ipOf = n => [n >>> 24, (n >>> 16) & 255, (n >>> 8) & 255, n & 255].join('.');
const maskOf = l => l ? (0xFFFFFFFF << (32 - l)) >>> 0 : 0;
const inNet = (ip, net, l) => ((ip & maskOf(l)) >>> 0) === ((net & maskOf(l)) >>> 0);
dev('#lpmFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig), inp = $('#lfIn');
  const T = [['0.0.0.0', 0, '往外（默认路由）'], ['10.0.0.0', 16, '往东'], ['10.0.2.0', 24, '往南'], ['10.0.2.128', 25, '往西'], ['192.168.1.0', 24, '往北']];
  function draw(){
    const ip = ipInt(inp.value);
    if (ip === null) { say.textContent = '请输入四个 0～255 的数，用点隔开。'; return; }
    const CW = 15, X0 = 150;
    let h = txt(X0 - 8, 18, inp.value.trim(), {a: 'end', s: 12, mono: true, w: true});
    for (let b = 0; b < 32; b++) h += txt(X0 + b * CW + (b >> 3) * 6, 18, (ip >>> (31 - b)) & 1, {s: 12, mono: true, w: true});
    let best = -1;
    T.forEach((r, i) => { if (inNet(ip, ipInt(r[0]), r[1]) && (best < 0 || r[1] > T[best][1])) best = i; });
    T.forEach((r, i) => {
      const y = 46 + i * 34, net = ipInt(r[0]), ok = inNet(ip, net, r[1]);
      if (i === best) h += '<rect x="4" y="' + (y - 16) + '" width="632" height="26" rx="4" fill="var(--l1)" opacity=".18"/>';
      h += txt(X0 - 8, y, r[0] + '/' + r[1], {a: 'end', s: 12, mono: true, c: ok ? 'var(--ink)' : 'var(--ink-3)'});
      for (let b = 0; b < 32; b++) {
        const bit = (net >>> (31 - b)) & 1, x = X0 + b * CW + (b >> 3) * 6;
        if (b < r[1]) { const same = bit === ((ip >>> (31 - b)) & 1); h += txt(x, y, bit, {s: 12, mono: true, c: same ? 'var(--l1)' : 'var(--red)', w: !same}); }
        else h += txt(x, y, '·', {s: 12, mono: true, c: 'var(--ink-3)'});
      }
      h += txt(X0 + 32 * CW + 24, y, ok ? '对上' : '', {a: 'start', s: 11, c: 'var(--l1)'});
    });
    svg.innerHTML = h;
    say.innerHTML = '能对上的有 ' + T.filter(r => inNet(ip, ipInt(r[0]), r[1])).map(r => '/' + r[1]).join('、') + '，最长的是 <b>' + T[best][0] + '/' + T[best][1] + '</b>：' + T[best][2] + '。点点（·）的位不用比。';
  }
  inp.addEventListener('input', draw);
  $$('[data-ip]', fig).forEach(b => b.addEventListener('click', () => { inp.value = b.dataset.ip; draw(); }));
  draw();
});
dev('#vlsmFig', fig => {
  const svg = $('svg', fig), tab = $('.mtab', fig), say = $('.say', fig);
  const NM = ['甲', '乙', '丙', '丁'], C = ['var(--l2)', 'var(--l1)', 'var(--l3)', 'var(--gold)'];
  const need = [500, 200, 100, 50], BASE = ipInt('172.20.16.0'), SIZE = 1024;
  function draw(){
    const order = [0, 1, 2, 3].sort((a, b) => need[b] - need[a]);
    let at = 0, ok = true; const got = [];
    order.forEach(i => {
      let size = 4; while (size < need[i] + 2) size *= 2;
      at = Math.ceil(at / size) * size;
      if (at + size > SIZE) { ok = false; got[i] = null; return; }
      got[i] = {at, size}; at += size;
    });
    let h = '<rect x="20" y="20" width="600" height="34" fill="var(--paper-2)" stroke="var(--rule)"/>';
    got.forEach((g, i) => { if (!g) return; const x = 20 + g.at / SIZE * 600, w = g.size / SIZE * 600; h += '<rect x="' + x.toFixed(1) + '" y="20" width="' + w.toFixed(1) + '" height="34" fill="' + C[i] + '" stroke="var(--card)"/>' + (w > 24 ? txt(x + w / 2, 42, NM[i], {s: 12, c: 'var(--paper)', halo: false}) : ''); });
    [0, 256, 512, 768, 1024].forEach(v => { h += txt(20 + v / SIZE * 600, 72, '.' + (16 + v / 256) + '.0', {s: 10, c: 'var(--ink-3)'}); });
    svg.innerHTML = h;
    tab.innerHTML = '<tr><th>部门</th><th>要</th><th>给一块</th><th>子网</th><th>可用</th></tr>' + [0, 1, 2, 3].map(i => { const g = got[i]; if (!g) return '<tr><td>' + NM[i] + '</td><td>' + need[i] + '</td><td colspan="3">放不下了</td></tr>'; const pl = 32 - Math.log2(g.size); return '<tr><td>' + NM[i] + '</td><td>' + need[i] + '</td><td>' + g.size + '</td><td>' + ipOf(BASE + g.at) + '/' + pl + '</td><td>' + (g.size - 2) + '</td></tr>'; }).join('');
    const used = got.reduce((s, g) => s + (g ? g.size : 0), 0);
    say.innerHTML = ok ? '一共用了 ' + used + ' 个地址，还剩 ' + (SIZE - used) + ' 个。每一块都要多两个（网络地址和广播地址），再往上取到 2 的几次方；块的起点必须是块大小的整数倍。' : '<b style="color:var(--red)">放不下了</b>：每块都要取到 2 的几次方，加起来超过了 1024。';
  }
  ['A', 'B', 'C', 'D'].forEach((k, i) => slider('vf' + k, v => v + ' 台', v => { need[i] = v; draw(); }));
});
