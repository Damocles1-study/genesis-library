/* ---------- 第十章：铺木板、递归树和记忆化 ---------- */
function tilings(n){ if (n === 0) return [[]]; if (n < 0) return []; return tilings(n - 1).map(t => t.concat([1])).concat(tilings(n - 2).map(t => t.concat([2]))); }
dev('#plankFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  slider('plN', null, n => {
    const all = tilings(n).sort((a, b) => a[a.length - 1] - b[b.length - 1]), show = all.slice(0, 20), u = Math.min(52, 500 / n), rh = Math.min(26, 290 / show.length);
    let h = '';
    show.forEach((t, r) => {
      let x = 90; const y = 4 + r * rh, end = t[t.length - 1];
      h += txt(80, y + rh * .7, end === 1 ? '…+1' : '…+2', {a: 'end', s: 11, c: end === 1 ? 'var(--ter)' : 'var(--main)'});
      t.forEach(p => { h += '<rect x="' + (x + 1).toFixed(1) + '" y="' + y.toFixed(1) + '" width="' + (p * u - 2).toFixed(1) + '" height="' + (rh - 3).toFixed(1) + '" rx="3" fill="' + (p === 1 ? 'var(--ter)' : 'var(--main)') + '" opacity="' + (p === end && t === t ? .9 : .9) + '"/>'; x += p * u; });
    });
    svg.setAttribute('viewBox', '0 0 640 ' + Math.max(60, show.length * rh + 10));
    svg.innerHTML = h;
    const n1 = all.filter(t => t[t.length - 1] === 1).length;
    say.innerHTML = '长 ' + n + ' 格的桥一共 <b>' + all.length + '</b> 种铺法（' + (all.length > show.length ? '只画了前 ' + show.length + ' 种' : '全画出来了') + '）。以 1 格结尾的 ' + n1 + ' 种（= 长 ' + (n - 1) + ' 格的铺法数），以 2 格结尾的 ' + (all.length - n1) + ' 种（= 长 ' + (n - 2) + ' 格的铺法数）。';
  });
});
dev('#rtreeFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let N = 5, memo = false;
  const COL = {1: 'var(--l1)', 2: 'var(--l2)', 3: 'var(--ter)', 4: 'var(--main)', 5: 'var(--l3)', 6: 'var(--gold)', 7: 'var(--red)'};
  function build(){
    const seen = new Set();
    let leaf = 0, calls = 0, looks = 0;
    const go = (n, d) => {
      const node = {n, d, kids: [], cached: false};
      if (memo && seen.has(n)) { node.cached = true; looks++; node.x = leaf++; return node; }
      calls++;
      if (n > 2) { node.kids = [go(n - 1, d + 1), go(n - 2, d + 1)]; node.x = (node.kids[0].x + node.kids[1].x) / 2; }
      else node.x = leaf++;
      seen.add(n);
      return node;
    };
    const root = go(N, 0);
    return {root, leaves: leaf, calls, looks};
  }
  function draw(){
    const {root, leaves, calls, looks} = build();
    const sx = Math.min(56, 600 / Math.max(1, leaves)), X0 = (640 - sx * (leaves - 1)) / 2, dy = 230 / Math.max(1, N - 1);
    let lines = '', nodes = '';
    const walk = nd => {
      const x = X0 + nd.x * sx, y = 22 + nd.d * dy;
      nd.kids.forEach(k => { lines += '<line x1="' + x.toFixed(1) + '" y1="' + y.toFixed(1) + '" x2="' + (X0 + k.x * sx).toFixed(1) + '" y2="' + (22 + k.d * dy).toFixed(1) + '" stroke="var(--rule)" stroke-width="1.5"/>'; walk(k); });
      nodes += '<circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="' + Math.min(15, sx / 2 - 1).toFixed(1) + '" fill="' + (nd.cached ? 'var(--paper-2)' : COL[nd.n]) + '" stroke="' + (nd.cached ? 'var(--ink-3)' : 'none') + '" stroke-dasharray="' + (nd.cached ? '3 2' : '') + '"/>' + txt(x, y + 4.5, nd.n, {s: 12, c: nd.cached ? 'var(--ink-3)' : 'var(--paper)', halo: false, w: true});
    };
    walk(root);
    svg.innerHTML = lines + nodes;
    say.innerHTML = memo ? '记一记：真正算了 <b>' + calls + '</b> 次（每个 n 只算一次），查本子 ' + looks + ' 次。' : '算 f(' + N + ') 一共调用了 <b>' + calls + '</b> 次函数。同样颜色的圈，算的是同一件事：f(' + Math.max(1, N - 2) + ') 被算了 ' + (function c(n, k){ return n === k ? 1 : n <= 2 ? 0 : c(n - 1, k) + c(n - 2, k); })(N, Math.max(1, N - 2)) + ' 遍。n 每加 1，次数差不多乘 1.6。';
  }
  slider('rtN', null, v => { N = v; draw(); });
  $('[data-x="memo"]', fig).addEventListener('click', e => { memo = !memo; e.target.classList.toggle('on', memo); draw(); });
});
