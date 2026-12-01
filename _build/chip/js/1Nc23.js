/* ---------- 第二十三章：谁先用总线 ---------- */
dev('#busFig', fig => {
  const reqBox = $('#bsReq'), tl = $('.tl', fig), say = $('.say', fig);
  const K = [['链式查询', '3 根：BS、BR、BG'], ['计数器（每次从 0 号开始）', '2 + log₂4 = 4 根：BS、BR 和 2 根设备地址线'], ['计数器（从上次的下一个开始）', '同上 4 根'], ['独立请求', '2 × 4 + 1 = 9 根：每个设备一对 BR、BG，加 BS']];
  let kind = 0, req = [true, false, true, true], last = -1, hist = [];
  btnRow($('[data-k]', fig), K.map(x => x[0]), 0, i => { kind = i; say.textContent = K[i][0] + '：控制线 ' + K[i][1] + '。'; });
  const drawReq = () => { reqBox.innerHTML = req.map((r, i) => '<button class="btn' + (r ? ' on' : '') + '" data-d="' + i + '">设备 ' + i + (r ? ' 举手' : '') + '</button>').join(''); };
  const drawHist = () => {
    const W = Math.max(8, hist.length);
    tl.innerHTML = [0, 1, 2, 3].map(d => '<div class="row"><b>设备 ' + d + '</b><div class="track">' + hist.map((g, t) => g === d ? '<span class="seg" style="left:' + t / W * 100 + '%;width:' + 100 / W + '%">' + (t + 1) + '</span>' : '').join('') + '</div></div>').join('');
  };
  reqBox.addEventListener('click', e => { const b = e.target.closest('[data-d]'); if (!b) return; req[+b.dataset.d] = !req[+b.dataset.d]; drawReq(); });
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 're') { req = [true, false, true, true]; last = -1; hist = []; drawReq(); drawHist(); say.textContent = '重来。'; return; }
    let g = -1;
    if (kind === 2) { for (let k = 1; k <= 4; k++) { const d = (last + k) % 4; if (req[d]) { g = d; break; } } }
    else g = req.findIndex(x => x);
    if (g < 0) { say.textContent = '没有设备举手，总线空着。'; return; }
    hist.push(g); last = g; req[g] = false;
    say.textContent = '总线给了设备 ' + g + '。' + (kind === 0 ? '同意信号从 0 号往下传，被第一个举手的截住；离得远的设备要等前面的都不举手。' : kind === 1 ? '计数器从 0 开始数，数到第一个举手的设备。' : kind === 2 ? '计数器从上一次的下一个开始数，大家轮流，比较公平。' : '仲裁器同时看到所有请求，直接给优先级最高的（优先级可以改）。') + ' 用完以后它放下手。控制线：' + K[kind][1] + '。';
    drawReq(); drawHist();
  });
  drawReq(); drawHist(); say.textContent = '点设备让它举手，再点“仲裁一次”。';
});
