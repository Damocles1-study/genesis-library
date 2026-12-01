/* ---------- 第十三章 ---------- */
/* 迪杰斯特拉：E = [[甲, 乙, 长度]]，cut 是剪断的线；返回 {dist, prev, first} */
function spfJS(nodes, E, cut, src){
  const key = (a, b) => a < b ? a + '-' + b : b + '-' + a;
  const adj = {}; nodes.forEach(n => adj[n] = []);
  E.forEach(([a, b, c]) => { if (!cut.has(key(a, b))) { adj[a].push([b, c]); adj[b].push([a, c]); } });
  const dist = {[src]: 0}, prev = {}, first = {}, done = new Set();
  for (;;) {
    let u = null; nodes.forEach(n => { if (!done.has(n) && dist[n] !== undefined && (u === null || dist[n] < dist[u] || (dist[n] === dist[u] && n < u))) u = n; });
    if (u === null) break;
    done.add(u);
    adj[u].forEach(([v, c]) => { if (dist[v] === undefined || dist[u] + c < dist[v]) { dist[v] = dist[u] + c; prev[v] = u; first[v] = u === src ? v : first[u]; } });
  }
  return {dist, prev, first};
}
dev('#ospfFig', fig => {
  const svg = $('svg', fig), tab = $('.mtab', fig), say = $('.say', fig);
  const P = {A: [70, 110], B: [220, 40], C: [400, 40], D: [560, 110], E: [300, 150], F: [470, 200]};
  const E = [['A', 'B', 2], ['B', 'C', 3], ['C', 'D', 1], ['A', 'E', 6], ['E', 'D', 2], ['B', 'E', 1], ['E', 'F', 4], ['D', 'F', 5]];
  const key = (a, b) => a < b ? a + '-' + b : b + '-' + a;
  let cut = new Set(), sel = 'A', lastCut = null;
  function draw(){
    const r = spfJS(Object.keys(P), E, cut, sel), hi = new Set();
    Object.keys(r.prev).forEach(v => hi.add(key(v, r.prev[v])));
    netDraw(svg, P, E.map(e => [e[0], e[1], e[2]]), {sel, cut, hi, click: n => { sel = n; draw(); }, eclick: (a, b) => { const k = key(a, b); if (cut.has(k)) cut.delete(k); else { cut.add(k); lastCut = k; } draw(); }});
    tab.innerHTML = '<tr><th>' + sel + ' 的转发表：去</th><th>最短距离</th><th>第一步走</th><th>整条路</th></tr>' + Object.keys(P).filter(n => n !== sel).map(n => { if (r.dist[n] === undefined) return '<tr><td>' + n + '</td><td colspan="3">到不了</td></tr>'; const path = [n]; let x = n; while (r.prev[x]) { x = r.prev[x]; path.unshift(x); } return '<tr><td>' + n + '</td><td>' + r.dist[n] + '</td><td>' + r.first[n] + '</td><td>' + path.join('→') + '</td></tr>'; }).join('');
    const links = E.filter(e => !cut.has(key(e[0], e[1]))).length;
    say.innerHTML = (cut.size ? '剪断了 ' + [...cut].join('、') + '。两头的路由器各发一张新通告，全网每台都要转一次，大约 ' + (2 * links) + ' 份消息、几十毫秒就传遍了；每台都用新图重算。' : '这是从 ' + sel + ' 出发的最短路树：每台路由器只保留一条“从哪儿来”的线。') + ' 树上的线不一定是最短的那几根，而是让每台都走得最近的那几根。';
  }
  $('[data-x="reset"]', fig).addEventListener('click', () => { cut = new Set(); draw(); });
  draw();
});
