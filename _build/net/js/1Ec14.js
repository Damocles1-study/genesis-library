/* ---------- 第十四章 ---------- */
/* 自治系统之间的路由：和主线第 14 步同一套规矩 */
const AS_REL = (() => {
  const rel = {}; [100, 200, 300, 400, 500, 600, 666].forEach(n => rel[n] = {});
  const prov = (p, c) => { rel[p][c] = 3; rel[c][p] = 1; }, peer = (x, y) => { rel[x][y] = 2; rel[y][x] = 2; };
  peer(200, 300); prov(200, 400); prov(300, 500); prov(400, 100); prov(500, 600); prov(500, 666); prov(400, 600);
  return rel;
})();
function bgpJS(ann, rpki, roa){
  const best = {}, heard = {};
  Object.keys(AS_REL).forEach(n => { best[n] = {}; heard[n] = {}; });
  const q = [];
  ann.forEach(([n, p]) => { best[n][p] = [n, [n]]; q.push([n, p]); });
  const pick = (b, cands) => cands.reduce((x, y) => { const k = r => [AS_REL[b][r[0]] || 9, -r[1].length, -r[0]]; const a = k(x), c = k(y); for (let i = 0; i < 3; i++) { if (a[i] !== c[i]) return a[i] > c[i] ? x : y; } return x; });
  let guard = 0;
  while (q.length && guard++ < 1000) {
    const [n, p] = q.shift(), [frm, path] = best[n][p], learned = frm === n ? 3 : AS_REL[n][frm];
    Object.entries(AS_REL[n]).forEach(([m, r]) => {
      m = +m;
      if (learned !== 3 && r !== 3) return;
      if (path.includes(m)) return;
      if (rpki.has(m) && roa[p] && path[path.length - 1] !== roa[p]) return;
      (heard[m][p] = heard[m][p] || {})[n] = [n, [m].concat(path)];
      const cands = Object.values(heard[m][p]).concat(best[m][p] && best[m][p][0] === m ? [best[m][p]] : []);
      const nw = pick(m, cands);
      if (JSON.stringify(best[m][p]) !== JSON.stringify(nw)) { best[m][p] = nw; q.push([m, p]); }
    });
  }
  return best;
}
dev('#bgpFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const P = {200: [180, 50], 300: [460, 50], 400: [110, 140], 500: [480, 140], 100: [60, 220], 600: [300, 220], 666: [560, 220]};
  let hijack = false, rpki = new Set(), sel = 600;
  const route = (best, n) => { let b = null; Object.entries(best[n]).forEach(([p, r]) => { const l = +p.split('/')[1]; if (b === null || l > b[0]) b = [l, r]; }); return b && b[1][1]; };
  function draw(){
    const ann = [[100, '198.51.100.0/22']].concat(hijack ? [[666, '198.51.100.0/24']] : []);
    const best = bgpJS(ann, rpki, {'198.51.100.0/24': 100}), path = route(best, sel) || [];
    let h = '<defs><marker id="bgpA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--ink-3)"/></marker></defs>';
    const onPath = (a, b) => { for (let i = 0; i + 1 < path.length; i++) if ((path[i] === a && path[i + 1] === b) || (path[i] === b && path[i + 1] === a)) return true; return false; };
    Object.entries(AS_REL).forEach(([a, rs]) => Object.entries(rs).forEach(([b, r]) => {
      a = +a; b = +b; if (r === 1 || (r === 2 && a > b)) return;
      const [x1, y1] = P[a], [x2, y2] = P[b], d = Math.hypot(x2 - x1, y2 - y1), ux = (x2 - x1) / d, uy = (y2 - y1) / d;
      h += '<path d="M' + (x1 + ux * 30) + ' ' + (y1 + uy * 24) + 'L' + (x2 - ux * 32) + ' ' + (y2 - uy * 26) + '" stroke="' + (onPath(a, b) ? 'var(--main)' : 'var(--ink-3)') + '" stroke-width="' + (onPath(a, b) ? 4 : 1.5) + '"' + (r === 2 ? ' stroke-dasharray="6 4"' : ' marker-end="url(#bgpA)"') + '/>';
    }));
    const victims = [200, 300, 400, 500, 600].filter(n => { const r = route(best, n); return r && r[r.length - 1] === 666; });
    Object.entries(P).forEach(([n, [x, y]]) => {
      n = +n; const v = victims.includes(n), s = n === sel;
      h += '<g data-n="' + n + '" style="cursor:pointer"><rect x="' + (x - 34) + '" y="' + (y - 20) + '" width="68" height="40" rx="8" fill="' + (s ? 'var(--main)' : v ? 'var(--red)' : n === 666 ? 'var(--paper-2)' : 'var(--card)') + '" stroke="var(--ink-2)"/>' + txt(x, y - 2, 'AS' + n, {s: 12, w: true, c: s || v ? 'var(--paper)' : 'var(--ink)', halo: false}) + txt(x, y + 13, n === 100 ? '主人' : n === 666 ? '冒充者' : rpki.has(n) ? '验证中' : '', {s: 10, c: s || v ? 'var(--paper)' : 'var(--ink-3)', halo: false}) + '</g>';
    });
    svg.innerHTML = h;
    $$('[data-r]', fig).forEach(b => b.classList.toggle('on', rpki.has(+b.dataset.r)));
    $('[data-x="hijack"]', fig).classList.toggle('on', hijack);
    say.innerHTML = 'AS' + sel + ' 去 198.51.100.9 走：<b>' + (path.length ? path.join(' → ') : '到不了') + '</b>。' + (hijack ? (victims.length ? ' 被劫走的（红色）：' + victims.map(n => 'AS' + n).join('、') + '。AS666 宣告的 /24 比 /22 更具体，路由器听最具体的那条。' : ' 冒充的宣告被验证起源的 AS 挡住了，谁也没被劫走。') : ' 点一个 AS 看它的路；虚线两头是对等，箭头从提供者指向客户。');
  }
  svg.addEventListener('click', e => { const g = e.target.closest('[data-n]'); if (g) { sel = +g.dataset.n; draw(); } });
  $('[data-x="hijack"]', fig).addEventListener('click', () => { hijack = !hijack; draw(); });
  $$('[data-r]', fig).forEach(b => b.addEventListener('click', () => { const n = +b.dataset.r; if (rpki.has(n)) rpki.delete(n); else rpki.add(n); draw(); }));
  draw();
});
dev('#mcFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig), inp = $('#mcIn');
  function draw(){
    const ip = ipInt(inp.value);
    if (ip === null || (ip >>> 28) !== 14) { svg.innerHTML = ''; say.innerHTML = '组播地址要在 224.0.0.0 到 239.255.255.255 之间。'; return; }
    const low = ip & 0x7FFFFF, mac = [0x01, 0x00, 0x5E, low >> 16, (low >> 8) & 255, low & 255];
    const CW = 15, X0 = 120;
    let h = txt(X0 - 8, 30, 'IP', {a: 'end', s: 12, w: true});
    for (let b = 0; b < 32; b++) { const bit = (ip >>> (31 - b)) & 1, x = X0 + b * CW + (b >> 3) * 5, kind = b < 4 ? 'f' : b < 9 ? 'x' : 'm'; h += txt(x, 30, bit, {s: 12, mono: true, w: kind === 'm', c: kind === 'f' ? 'var(--ink-3)' : kind === 'x' ? 'var(--red)' : 'var(--ter)'}); }
    h += txt(X0 + 4 * CW + 30, 52, '这 5 位扔掉', {s: 10, c: 'var(--red)'}) + txt(X0 + 22 * CW, 52, '低 23 位照抄', {s: 10, c: 'var(--ter)'});
    h += txt(X0 - 8, 96, 'MAC 后 24 位', {a: 'end', s: 12, w: true});
    for (let b = 0; b < 24; b++) { const bit = b === 0 ? 0 : (low >>> (23 - b)) & 1, x = X0 + (b + 8) * CW + ((b + 8) >> 3) * 5; h += txt(x, 96, bit, {s: 12, mono: true, w: b > 0, c: b === 0 ? 'var(--ink-3)' : 'var(--ter)'}); }
    svg.innerHTML = h + txt(X0, 124, '前面固定是 01-00-5E（再加一个 0 位）', {a: 'start', s: 11, c: 'var(--ink-3)'});
    say.innerHTML = '对应的以太网组播 MAC 地址：<b>' + mac.map(x => x.toString(16).toUpperCase().padStart(2, '0')).join('-') + '</b>。红色的 5 位没映射进去，所以有 32 个 IP 组播地址共用这一个 MAC 地址，网卡收下以后，IP 层还要再看一次是不是自己加入的组。' + (inp.value.trim() === '224.0.0.251' ? '（224.0.0.251 是多播 DNS，苹果设备互相发现就用它。）' : '');
  }
  inp.addEventListener('input', draw);
  $$('[data-m]', fig).forEach(b => b.addEventListener('click', () => { inp.value = b.dataset.m; draw(); }));
  draw();
});
