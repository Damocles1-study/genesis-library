/* ---------- 第二十五章：多重中断和屏蔽字 ---------- */
dev('#intFig', fig => {
  const M = $('#itM'), R = $('#itR'), tl = $('.tl', fig), say = $('.say', fig);
  let mask = [[1, 0, 1, 0], [1, 1, 1, 1], [0, 0, 1, 0], [1, 0, 1, 1]], at = [0, 10, 0, 5];
  const SERV = 10;
  function drawInputs(){
    M.innerHTML = '<tr><th>服务程序</th><th>L0</th><th>L1</th><th>L2</th><th>L3</th></tr>' + mask.map((row, i) => '<tr><td class="n">L' + i + ' 的屏蔽字</td>' + row.map((b, j) => '<td><input type="checkbox" data-i="' + i + '" data-j="' + j + '"' + (b ? ' checked' : '') + ' aria-label="L' + i + ' 屏蔽 L' + j + '"></td>').join('') + '</tr>').join('');
    R.innerHTML = at.map((t, i) => '<label class="lab">L' + i + ' 请求时刻 <input type="number" data-r="' + i + '" value="' + t + '" min="0" max="40" style="width:4em"></label>').join('');
  }
  function run(){
    const pend = [], done = {}, stack = [], segs = [];
    let started = new Set();
    for (let t = 0; t < 120; t++) {
      at.forEach((a, i) => { if (a === t && !started.has(i) && !pend.includes(i)) pend.push(i); });
      const cur = stack.length ? mask[stack[stack.length - 1].i] : [0, 0, 0, 0];
      const cand = pend.filter(j => !cur[j]).sort((a, b) => a - b);
      if (cand.length) { const j = cand[0]; pend.splice(pend.indexOf(j), 1); started.add(j); stack.push({i: j, left: SERV}); }
      if (stack.length) { const top = stack[stack.length - 1]; segs.push([top.i, t]); top.left--; if (!top.left) { stack.pop(); done[top.i] = t + 1; } }
      else segs.push([-1, t]);
      if (Object.keys(done).length === 4) break;
    }
    return {segs, done};
  }
  function draw(){
    const {segs, done} = run(), W = Math.max(40, segs.length + 2);
    const rows = [[-1, '主程序'], [0, 'L0'], [1, 'L1'], [2, 'L2'], [3, 'L3']];
    tl.innerHTML = rows.map(r => '<div class="row"><b>' + r[1] + '</b><div class="track">' + segs.filter(s => s[0] === r[0]).map(s => '<span class="seg' + (r[0] < 0 ? ' k' : ['', ' t', ' g', ' b'][r[0]]) + '" style="left:' + s[1] / W * 100 + '%;width:' + 100 / W + '%"></span>').join('') + '</div></div>').join('') + '<div class="axis"><span></span><div><span>0</span><span>' + Math.round(W / 2) + '</span><span>' + W + '</span></div></div>';
    const order = Object.keys(done).sort((a, b) => done[a] - done[b]);
    say.textContent = '完成顺序：' + order.map(i => 'L' + i + '（' + done[i] + '）').join('、') + (order.length < 4 ? '；有的中断一直没被处理（被屏蔽住了）' : '') + '。每个服务程序 ' + SERV + ' 个单位时间；号越小越先被响应，屏蔽字决定谁能打断谁。';
  }
  M.addEventListener('change', e => { const x = e.target; if (x.dataset.i === undefined) return; mask[+x.dataset.i][+x.dataset.j] = x.checked ? 1 : 0; draw(); });
  R.addEventListener('input', e => { const x = e.target; if (x.dataset.r === undefined) return; at[+x.dataset.r] = Math.max(0, Math.min(40, +x.value || 0)); draw(); });
  drawInputs(); draw();
});
