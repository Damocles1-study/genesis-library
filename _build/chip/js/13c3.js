/* ---------- 第三章：ALU 和四盏灯 ---------- */
dev('#aluFig', fig => {
  const A = $('#alA'), B = $('#alB'), bitsEl = $('.bits', fig), lights = $('.lights', fig), say = $('.say', fig);
  let op = 0;
  const PRE = [['30000 + 30000', 0, 30000, 30000], ['5 − 7', 1, 5, 7], ['7 − 7', 1, 7, 7], ['65535 + 1', 0, 65535, 1], ['−32768 − 1', 1, -32768, 1], ['−1 加 −1', 0, -1, -1]];
  const opBox = $('[data-op]', fig);
  btnRow(opBox, ALUN.map((n, i) => i + ' ' + n), 0, i => { op = i; draw(); });
  $('[data-m]', fig).innerHTML = PRE.map((p, i) => '<button class="btn" data-p="' + i + '">' + p[0] + '</button>').join('');
  $('[data-m]', fig).addEventListener('click', e => { const b = e.target.closest('[data-p]'); if (!b) return; const p = PRE[+b.dataset.p]; op = p[1]; A.value = p[2]; B.value = p[3]; $$('button', opBox).forEach((x, i) => x.classList.toggle('on', i === op)); draw(); });
  [A, B].forEach(x => x.addEventListener('input', draw));
  function draw(){
    const a = u16(parseNum(A.value)), b = u16(parseNum(B.value)), r = aluQ(op, a, b);
    bitsEl.innerHTML = binRow('a', a, 16) + binRow(op === 1 ? 'b（取反加一前）' : 'b', b, 16) + binRow('结果', r.r, 16, i => (r.r >> i) & 1 ? 'on' : '');
    const L = [['N', '负', r.N], ['Z', '零', r.Z], ['C', op === 1 ? '借位' : '进位', r.C], ['V', '溢出', r.V]];
    lights.innerHTML = L.map(x => '<span class="lamp' + (x[2] ? ' on' : '') + '"><i>' + x[0] + '</i>' + x[1] + '</span>').join('');
    let why = [];
    if (op <= 1) {
      const ua = a, ub = b, sa = s16(a), sb = s16(b), sym = op ? '−' : '+';
      const ut = op ? ua - ub : ua + ub, st = op ? sa - sb : sa + sb;
      why.push('当无符号数：' + ua + ' ' + sym + ' ' + ub + ' = ' + ut + (r.C ? '，装不下（C 亮），只得到 ' + r.r : '，对'));
      why.push('当有符号数：' + sa + ' ' + sym + ' ' + sb + ' = ' + st + (r.V ? '，超出 −32768—32767（V 亮），只得到 ' + s16(r.r) : '，对'));
    } else if (op <= 4) why.push('逻辑运算：一位一位地算，C 和 V 不亮。结果是 ' + r.r + '（十六进制 ' + h16(r.r) + '）');
    else why.push('移 ' + (b & 15) + ' 位（只看 b 的最低 4 位）。结果是 ' + r.r + '，当有符号数是 ' + s16(r.r));
    say.innerHTML = why.join('<br>');
  }
  draw();
});
