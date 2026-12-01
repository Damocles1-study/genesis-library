/* ---------- 第二十七章：MESI 状态机（三个核，同一块） ---------- */
dev('#mesiFig', fig => {
  const box = $('.mesi', fig), logEl = $('#msLog'), say = $('.say', fig);
  const NAME = {M: '改过', E: '独占', S: '共享', I: '作废'};
  let st, log, mem;
  function reset(){ st = ['I', 'I', 'I']; log = []; mem = 0; draw('三个核都没有这一块。'); }
  function act(k, write){
    const others = [0, 1, 2].filter(j => j !== k && st[j] !== 'I');
    let msg;
    if (!write) {
      if (st[k] !== 'I') msg = '核' + k + ' 读：命中（' + st[k] + '），不用上总线。';
      else {
        const m = others.find(j => st[j] === 'M');
        msg = '核' + k + ' 读：缺失，总线上喊 BusRd。' + (m !== undefined ? '核' + m + ' 是 M，先把新数据写回并交出来，变成 S。' : '') + (others.length ? '有人有，大家都变 S。' : '没人有，核' + k + ' 拿到 E。');
        others.forEach(j => st[j] = 'S'); st[k] = others.length ? 'S' : 'E';
      }
    } else {
      if (st[k] === 'M') msg = '核' + k + ' 写：已经是 M，直接写。';
      else if (st[k] === 'E') { msg = '核' + k + ' 写：是 E，没人有副本，悄悄变成 M，不用喊。'; st[k] = 'M'; }
      else {
        const m = others.find(j => st[j] === 'M');
        msg = '核' + k + ' 写：' + (st[k] === 'S' ? '是 S，喊 BusUpgr（“你们的作废”）。' : '缺失，喊 BusRdX（“我要读来改”）。') + (m !== undefined ? '核' + m + ' 是 M，先写回。' : '') + (others.length ? '核' + others.join('、核') + ' 变 I。' : '');
        others.forEach(j => st[j] = 'I'); st[k] = 'M';
      }
      mem++;
    }
    log.push(msg); draw(msg);
  }
  function draw(msg){
    box.innerHTML = st.map((s, k) => '<div data-s="' + s + '"><small>核 ' + k + '</small><b class="st">' + s + '</b><small>' + NAME[s] + '</small><br><button class="btn" data-k="' + k + '" data-w="0">读</button><button class="btn" data-k="' + k + '" data-w="1">写</button></div>').join('');
    logEl.textContent = log.length ? log.slice(-6).map((l, i) => (log.length - Math.min(6, log.length) + i + 1) + '. ' + l).join('\n') : '（总线上还没有消息）';
    say.textContent = msg;
  }
  box.addEventListener('click', e => { const b = e.target.closest('[data-k]'); if (b) act(+b.dataset.k, b.dataset.w === '1'); });
  fig.addEventListener('click', e => { if (e.target.closest('[data-x="re"]')) reset(); });
  reset();
});
