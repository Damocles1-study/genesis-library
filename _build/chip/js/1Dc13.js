/* ---------- 第十三章：一次访存走完整条路（和主线 translate 一样） ---------- */
dev('#vmFig', fig => {
  const A = $('#vmA'), path = $('.vmpath', fig), tT = $('#vmTLB'), tP = $('#vmPT'), say = $('.say', fig);
  const TRACE = [[0x0010, 0], [0x0011, 0], [0x0402, 1], [0x0010, 0], [0x0805, 0], [0x0C00, 1], [0x1000, 0], [0x0012, 0], [0x1401, 0], [0x0403, 0], [0x0013, 0], [0x1002, 1]];
  let st, k;
  function reset(){ st = {tlb: [], pt: {}, free: [8, 9, 10, 11], fifo: [], clock: 0, cache: cacheSim(16, 4, 2), n: 0, th: 0, pf: 0}; k = 0; A.value = '0010'; path.innerHTML = ''; tables(); say.textContent = '快表和页表都是空的。点“下一个地址”。'; }
  function tables(){
    tT.innerHTML = '<tr><th>页号</th><th>页框</th></tr>' + (st.tlb.length ? st.tlb.map(e => '<tr><td>' + e.vpn + '</td><td>' + e.frame + '</td></tr>').join('') : '<tr><td colspan="2">空</td></tr>');
    const ks = Object.keys(st.pt);
    tP.innerHTML = '<tr><th>页号</th><th>页框</th><th>脏</th></tr>' + (ks.length ? ks.map(v => '<tr><td>' + v + '</td><td>' + st.pt[v].frame + '</td><td>' + (st.pt[v].d ? '是' : '') + '</td></tr>').join('') : '<tr><td colspan="3">空</td></tr>');
  }
  function go(va, w){
    va &= 0xFFFF; st.clock++; st.n++;
    const vpn = va >> 10, off = va & 1023, steps = [];
    steps.push(['拆地址', '页号 ' + vpn + '，页内 ' + off, 1]);
    let e = st.tlb.find(x => x.vpn === vpn);
    if (e) { st.th++; steps.push(['查快表', '命中：页框 ' + e.frame, 1]); }
    else {
      steps.push(['查快表', '缺失', 0]);
      const ph = st.cache.access(0xE000 + vpn);
      if (st.pt[vpn]) steps.push(['读页表', '页表项在 ' + h16(0xE000 + vpn) + (ph ? '（这次读页表命中了 Cache）' : '（读页表时 Cache 也缺失）') + '：在内存，页框 ' + st.pt[vpn].frame, 1]);
      else {
        st.pf++;
        let frame, msg;
        if (st.free.length) { frame = st.free.shift(); msg = '用空页框 ' + frame; }
        else { const old = st.fifo.shift(); frame = st.pt[old].frame; msg = '页框用完了，按先进先出赶走第 ' + old + ' 页' + (st.pt[old].d ? '（它是脏的，先写回硬盘）' : '') + '，用它的页框 ' + frame; delete st.pt[old]; st.tlb = st.tlb.filter(x => x.vpn !== old); }
        st.pt[vpn] = {frame, d: 0}; st.fifo.push(vpn);
        steps.push(['读页表', '无效：缺页！操作系统从硬盘调进来，' + msg, 0]);
      }
      if (st.tlb.length >= 4) { let o = st.tlb[0]; st.tlb.forEach(x => { if (x.use < o.use) o = x; }); st.tlb = st.tlb.filter(x => x !== o); }
      e = {vpn, frame: st.pt[vpn].frame, use: 0}; st.tlb.push(e);
      steps.push(['填快表', '把“页 ' + vpn + ' → 页框 ' + e.frame + '”记进快表', 1]);
    }
    e.use = st.clock;
    if (w) st.pt[vpn].d = 1;
    const pa = (e.frame << 10) | off, ch = st.cache.access(pa);
    steps.push(['物理地址', h16(pa) + '（页框 ' + e.frame + ' 拼上页内 ' + off + '）', 1]);
    steps.push(['查 Cache', ch ? '命中' : '缺失，去主存搬一块', ch ? 1 : 0]);
    path.innerHTML = '<ol class="steps">' + steps.map(s => '<li><b>' + s[0] + '</b>：<span style="color:' + (s[2] ? 'var(--l1)' : 'var(--red)') + '">' + s[1] + '</span></li>').join('') + '</ol>';
    tables();
    say.textContent = (w ? '写' : '读') + ' ' + h16(va) + '。到现在：' + st.n + ' 次访问，快表命中 ' + st.th + ' 次，缺页 ' + st.pf + ' 次。';
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    const x = b.dataset.x;
    if (x === 're') return reset();
    if (x === 'next') { const t = TRACE[k % TRACE.length]; k++; A.value = h16(t[0]); go(t[0], t[1]); }
    else go(parseInt(A.value, 16) || 0, x === 'w');
  });
  reset();
});
