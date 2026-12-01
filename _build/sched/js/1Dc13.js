/* ---------- 第十三章：管程和进程通信 ---------- */
dev('#pipeFig', fig => {
  const view = $('.pipev', fig), say = $('.say', fig);
  const MSG = '你好，我从管道那头来，一路很挤。';
  let cap = 4, w = 3, r = 1, S, timer = null;
  const reset = () => { S = {i: 0, buf: [], got: '', t: 0, wsleep: 0, rsleep: 0, wclosed: false, msg: '还没开始。'}; };
  function step(){
    if (S.wclosed && !S.buf.length) { S.msg = '写的人早关了，管道也空了：读的人读到 0，结束。'; return false; }
    const m = [];
    if (!S.wclosed) {
      const space = cap - S.buf.length;
      if (space === 0) { S.wsleep++; m.push('管道满了，写的人睡着'); }
      else { const k = Math.min(w, space, MSG.length - S.i); for (let j = 0; j < k; j++) S.buf.push(MSG[S.i++]); m.push('写进 ' + k + ' 个'); if (S.i >= MSG.length) { S.wclosed = true; m.push('写完了，关掉写端'); } }
    }
    if (!S.buf.length) { S.rsleep++; m.push('管道空了，读的人睡着'); }
    else { const k = Math.min(r, S.buf.length); S.got += S.buf.splice(0, k).join(''); m.push('读走 ' + k + ' 个'); }
    S.t++; S.msg = '第 ' + S.t + ' 拍：' + m.join('；') + '。';
    return true;
  }
  function draw(){
    let cells = ''; for (let i = 0; i < cap; i++) cells += '<span class="t" style="min-width:2em;text-align:center">' + (S.buf[i] || '　') + '</span>';
    view.innerHTML = '<div class="qline"><span class="k">还没写的</span><span style="font-family:var(--f-mono)">' + (MSG.slice(S.i) || '（写完了）') + '</span></div><div class="qline"><span class="k">管道</span>写 → ' + cells + ' → 读</div><div class="qline"><span class="k">读到的</span><span style="font-family:var(--f-mono)">' + (S.got || '—') + '</span></div>';
    say.innerHTML = S.msg + ' 写的人睡了 ' + S.wsleep + ' 拍，读的人睡了 ' + S.rsleep + ' 拍。';
  }
  slider('ppC', v => v + ' 格', v => { cap = v; reset(); draw(); });
  slider('ppW', v => v, v => { w = v; reset(); draw(); });
  slider('ppR', v => v, v => { r = v; reset(); draw(); });
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; const x = b.dataset.x; clearInterval(timer);
    if (x === 'reset') { reset(); draw(); } if (x === 'step') { step(); draw(); }
    if (x === 'play') { reset(); timer = setInterval(() => { const go = step(); draw(); if (!go) clearInterval(timer); }, 300); } });
});
