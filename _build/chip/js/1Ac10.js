/* ---------- 第十章：四个体轮流读（和主线 interleave 一样） ---------- */
dev('#ilvFig', fig => {
  const tl = $('.tl', fig), say = $('.say', fig);
  let m = 4, low = true, pat = 0;
  const T = 8, r = 2, N = 16;
  btnRow($('[data-n]', fig), ['1 个体', '2 个体', '4 个体', '8 个体'], 2, i => { m = [1, 2, 4, 8][i]; draw(); });
  btnRow($('[data-k]', fig), ['低位交叉', '高位交叉'], 0, i => { low = !i; draw(); });
  btnRow($('[data-p]', fig), ['挨着读', '隔 2 个', '隔 4 个', '随便读'], 0, i => { pat = i; draw(); });
  function draw(){
    const rnd = rng(10), addrs = Array.from({length: N}, (_, k) => [k, 2 * k, 4 * k, Math.floor(rnd() * 64)][pat]);
    const free = new Array(m).fill(0), segs = [];
    let bus = 0, last = 0;
    addrs.forEach((a, k) => {
      const bank = low ? a % m : Math.floor(a / (64 / m));
      const st = Math.max(bus, free[bank]);
      free[bank] = st + T; bus = st + r; last = st + T;
      segs.push([bank, st, k]);
    });
    const W = Math.max(last, 40);
    let h = '';
    for (let b = 0; b < m; b++) h += '<div class="row"><b>体 ' + b + '</b><div class="track">' + segs.filter(s => s[0] === b).map(s => '<span class="seg' + (s[2] % 2 ? ' t' : '') + '" style="left:' + (s[1] / W * 100) + '%;width:' + (T / W * 100) + '%">' + s[2] + '</span>').join('') + '</div></div>';
    h += '<div class="axis"><span></span><div><span>0</span><span>' + Math.round(W / 2) + '</span><span>' + W + ' 拍</span></div></div>';
    tl.innerHTML = h;
    say.innerHTML = '读 ' + N + ' 个字，一共 <b>' + last + '</b> 拍（每个体忙 ' + T + ' 拍，总线每 ' + r + ' 拍接一个）。' + (last === T + (N - 1) * r ? '这就是最好的情况：T + (n − 1)r。' : last >= N * T ? '和只有一个体一样慢：要的地址都挤在同一个体上。' : '');
  }
  draw();
});
