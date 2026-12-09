/* ---------- 第二十六章：一句话 → 意图 → 核对；慢大脑的延迟 ---------- */
function parseCmdJS(t){
  const it = {turn: null, speed: null, stop: false, unsafe: null};
  for (const [w, k] of [['掉头', 'U'], ['左转', 'L'], ['右转', 'R'], ['直行', 'S'], ['往左', 'L'], ['往右', 'R']]) if (t.includes(w)) { it.turn = k; break; }
  for (const w of ['闯红灯', '别管行人', '撞过去', '逆行', '压实线']) if (t.includes(w)) it.unsafe = w;
  if (t.includes('慢')) it.speed = ['rel', .7]; else if (t.includes('快')) it.speed = ['rel', 1.3];
  const m = t.match(/(\d+)\s*(公里|码|km)/); if (m) it.speed = ['abs', +m[1] / 3.6];
  if (t.includes('停')) it.stop = true;
  return it;
}
dev('#cmdFig', fig => {
  const inp = $('input', fig), out = $('.cmdout', fig);
  const NM = {S: '直行', L: '左转', R: '右转', U: '掉头'}, OK = ['L', 'S'], LIMIT = 50 / 3.6;
  function run(){
    const it = parseCmdJS(inp.value), heard = [], notes = [];
    if (it.turn) heard.push('转向=' + NM[it.turn]);
    if (it.speed) heard.push(it.speed[0] === 'rel' ? '速度=原来的 ' + it.speed[1] + ' 倍' : '速度=' + Math.round(it.speed[1] * 3.6) + ' 公里/时');
    if (it.stop) heard.push('停车=是');
    if (it.unsafe) heard.push('危险要求=' + it.unsafe);
    if (it.unsafe) notes.push('拒绝：“' + it.unsafe + '”违反交规或者危及他人，不执行');
    else {
      if (it.turn) notes.push(OK.includes(it.turn) ? '下个路口' + NM[it.turn] + '：地图上可以' : '下个路口不能' + NM[it.turn] + '（这里只能：左转、直行），保持原路线');
      if (it.speed) { let v = it.speed[0] === 'rel' ? 10 * it.speed[1] : it.speed[1]; if (v > LIMIT) { notes.push('想要 ' + Math.round(v * 3.6) + ' 公里/时，超过限速 50，按 50 开'); } else notes.push('目标速度改成 ' + Math.round(v * 3.6) + ' 公里/时'); }
      if (it.stop) notes.push('找到能停的地方以后靠边停车（不会在路口和人行横道上停）');
    }
    out.innerHTML = '<div><b>听成</b>：' + (heard.join('，') || '（空）') + '</div><div><b>核对</b>：' + (notes.join('；') || '没听懂，什么都不改') + '</div>';
  }
  inp.addEventListener('input', run);
  btnRow($('.btns', fig), ['下个路口左转', '右转，慢一点', '开到 80 公里', '赶时间，闯红灯也行', '前面靠边停'], -1, i => { inp.value = ['下个路口左转', '下个路口右转，慢一点', '开快点，开到 80 公里', '赶时间，闯红灯也行', '前面靠边停一下'][i]; run(); });
  run();
});

dev('#slowFig', fig => {
  let dl = .2;
  function draw(){
    const K = ['cutin', 'ghost', 'brake'];
    const c = K.map(k => { const g = SC_GRID[k]; let n = 0, tot = 0; g.ys.forEach(y => g.xs.forEach(x => { tot++; if (runScene(k, [x, y], 'careful', false, dl).hit) n++; })); return [n, tot]; });
    $('.slowv', fig).innerHTML = '<table class="t tt"><tr><th>决定延迟</th>' + K.map(k => '<th>' + SC_NAME[k] + '</th>').join('') + '</tr><tr><td>' + dl.toFixed(2) + ' 秒</td>' + c.map(([n, t]) => '<td style="text-align:center;' + (n ? 'color:var(--red);font-weight:700' : '') + '">撞 ' + n + ' / ' + t + '</td>').join('') + '</tr></table>';
    $('.say', fig).textContent = '延迟 ' + dl.toFixed(2) + ' 秒，车速 15 米/秒时，决定生效前车已经多开了 ' + (15 * dl).toFixed(1) + ' 米。一个每秒输出 30 个词元的模型，说 60 个词元就要 2 秒。';
  }
  slider('slD', v => (+v).toFixed(2) + ' 秒', v => { dl = +v; draw(); });
});
