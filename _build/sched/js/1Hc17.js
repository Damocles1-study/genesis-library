/* ---------- 第十七章：快表和多级页表 ---------- */
dev('#tlbFig', fig => {
  const view = $('.tlbv', fig), say = $('.say', fig);
  const SEQ = [['一个循环', [0, 1, 0, 1, 0, 1, 2, 0, 1, 0, 1, 2, 0, 1]], ['跳着跑', [0, 1, 2, 3, 4, 0, 1, 2, 3, 4, 0, 1, 2, 3, 4]], ['换了个地方', [0, 1, 0, 1, 5, 6, 5, 6, 5, 6, 0, 1, 0, 1]]];
  let s = 0, n = 4;
  btnRow($('[data-k="seq"]', fig), SEQ.map(x => x[0]), 0, i => { s = i; draw(); });
  function draw(){
    const seq = SEQ[s][1], tlb = [], marks = [];
    let hit = 0;
    seq.forEach(p => { const i = tlb.indexOf(p); if (i >= 0) { hit++; tlb.splice(i, 1); tlb.push(p); marks.push(1); } else { if (tlb.length >= n) tlb.shift(); tlb.push(p); marks.push(0); } });
    view.innerHTML = '<div class="qline"><span class="k">用到的页</span>' + seq.map((p, i) => '<span class="t" style="background:' + (marks[i] ? 'color-mix(in srgb,var(--grn) 30%,var(--card))' : 'color-mix(in srgb,var(--red) 25%,var(--card))') + '">' + p + '</span>').join('') + '</div><div class="qline"><span class="k">最后的便利贴</span>' + tlb.map(p => '<span class="t">第 ' + p + ' 页</span>').join('') + '</div>';
    say.innerHTML = '命中 ' + hit + ' 次，没命中 ' + (seq.length - hit) + ' 次，命中率 ' + (hit / seq.length * 100).toFixed(0) + '%。' + (s === 1 && n < 5 ? '五个页轮着用，可便利贴只有 ' + n + ' 张：每次要的那一页刚好是刚被撕掉的那张，一次也命中不了。' : '');
  }
  slider('tbN', v => v + ' 张', v => { n = v; draw(); });
});
dev('#mlFig', fig => {
  const view = $('.mlv', fig), kvb = $('.kv', fig);
  let L = 32, K = 12, E = 2;
  btnRow($('[data-k="e"]', fig), ['页表项 4 字节', '页表项 8 字节'], 0, i => { E = i ? 3 : 2; go(); });
  const sz = b => { const u = ['B', 'KB', 'MB', 'GB', 'TB']; let i = 0, v = Math.pow(2, b); while (v >= 1024 && i < 4) { v /= 1024; i++; } return (+v.toFixed(2)) + ' ' + u[i]; };
  function go(){
    const vpn = Math.max(0, L - K), per = K - E, lv = Math.max(1, Math.ceil(vpn / per)), top = vpn - per * (lv - 1);
    const parts = [top].concat(Array(lv - 1).fill(per)).concat([K]);
    const cols = ['var(--l3)', 'var(--l2)', 'var(--ter)', 'var(--l1)', 'var(--main)', 'var(--gold)'];
    view.innerHTML = '<div class="qline" style="font-family:var(--f-mono)">' + parts.map((b, i) => '<span class="t" style="border-color:' + (i === parts.length - 1 ? 'var(--ink-3)' : cols[i % cols.length]) + ';flex:' + Math.max(b, 2) + ' 1 0;text-align:center">' + (i === parts.length - 1 ? '偏移 ' : '第 ' + (i + 1) + ' 级 ') + b + '</span>').join('') + '</div>';
    /* 只用开头 1 MB 和结尾 1 MB：第 l 级的一张表管 2^(偏移 + 它和下面各级的位数) 字节 */
    const R = Math.pow(2, 20), ws = parts.slice(0, -1);
    let tables = 0;
    ws.forEach((w, l) => { const cov = Math.pow(2, K + ws.slice(l).reduce((a, b) => a + b, 0)); tables += l === 0 ? 1 : 2 * Math.ceil(R / cov); });
    const single = Math.pow(2, vpn + E), multi = lv === 1 ? single : tables * Math.pow(2, K);
    kv(kvb, [['页号', vpn + ' 位'], ['一页放几项', '2^' + per + ' = ' + Math.pow(2, per)], ['要几级', lv + ' 级'], ['快表没命中访存', (lv + 1) + ' 次'], ['单级页表要', sz(vpn + E)], ['多级页表要（这个进程）', '约 ' + sz(Math.log2(multi))]]);
  }
  slider('mlL', v => v + ' 位', v => { L = v; go(); });
  slider('mlK', v => sz(v), v => { K = v; go(); });
});
