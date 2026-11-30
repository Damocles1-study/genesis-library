/* ---------- 第七章：半精度加法，五步（和主线 fadd、f_make 一样） ---------- */
function h2f(h){ const s = h >> 15 ? -1 : 1, e = (h >> 10) & 31, m = h & 1023; if (e === 31) return m ? NaN : s * Infinity; if (e === 0) return s * m * 2 ** -24; return s * (1 + m / 1024) * 2 ** (e - 15); }
function f2h(x){
  if (isNaN(x)) return 0x7E00;
  const s = (x < 0 || Object.is(x, -0)) ? 0x8000 : 0; let a = Math.abs(x);
  if (a === Infinity || a >= 65520) return s | 0x7C00;
  if (a === 0) return s;
  let e = Math.floor(Math.log2(a)); if (2 ** e > a) e--; if (2 ** (e + 1) <= a) e++;
  if (e < -14) e = -14;
  const t = a * 2 ** (10 - e); let q = Math.floor(t); const r = t - q;
  if (r > .5 || (r === .5 && q % 2)) q++;
  if (q >= 2048) { q /= 2; e++; }
  if (e > 15) return s | 0x7C00;
  return s | (q >= 1024 ? (e + 15) << 10 : 0) | (q & 1023);
}
function fMake(s, e, m, fb, log){
  if (m === 0) return s << 15;
  let lead = 0; while (2 ** (lead + 1) <= m) lead++;
  let eb = e + lead - fb; if (eb < 1) eb = 1;
  const drop = fb - 10 + (eb - e), moved = eb - e;
  log.push(['规格化', moved > 0 ? '尾数右移 ' + moved + ' 位（右规），阶码加 ' + moved : moved < 0 ? '尾数左移 ' + (-moved) + ' 位（左规），阶码减 ' + (-moved) : '已经是 1.xxx，不用挪', '阶码变成 ' + eb + (eb === 1 && lead - fb + e < 1 ? '（太小了：非规格化数）' : '')]);
  let q;
  if (drop > 0) {
    q = Math.floor(m / 2 ** drop); const rest = m - q * 2 ** drop, half = 2 ** (drop - 1);
    const up = rest > half || (rest === half && q % 2 === 1);
    log.push(['舍入', '只能留 10 位小数，扔掉最后 ' + drop + ' 位：' + pad(rest.toString(2), drop), rest === 0 ? '扔掉的全是 0，不变' : rest === half ? '正好一半：取偶数，' + (up ? '进 1' : '舍掉') : rest > half ? '超过一半：进 1' : '不到一半：舍掉']);
    if (up) q++;
  } else { q = m * 2 ** -drop; log.push(['舍入', '没有要扔的位', '']); }
  if (q >= 2048) { q /= 2; eb++; log.push(['舍入以后', '进位进到了前面：再右移一位', '阶码 ' + eb]); }
  if (eb >= 31) { log.push(['溢出', '阶码超过 30：上溢，变成无穷大', '']); return (s << 15) | 0x7C00; }
  log.push(['溢出', '阶码 ' + eb + '，在 1 到 30 之间，没有溢出', '']);
  if (q < 1024) eb = 0;
  return (s << 15) | (eb << 10) | (q & 1023);
}
function faddTrace(a, b, log){
  const ua = [a >> 15, (a >> 10) & 31, a & 1023], ub = [b >> 15, (b >> 10) & 31, b & 1023];
  if (ua[1] === 31 || ub[1] === 31) { log.push(['特殊值', '有无穷大或 NaN，按规则直接给结果', '']); return f2h(h2f(a) + h2f(b)); }
  let [sa, ea, ma] = ua, [sb, eb, mb] = ub;
  ma = ea ? ma | 1024 : ma; mb = eb ? mb | 1024 : mb; ea = Math.max(ea, 1); eb = Math.max(eb, 1);
  ma *= 8; mb *= 8;
  if (ea < eb || (ea === eb && ma < mb)) { [sa, ea, ma, sb, eb, mb] = [sb, eb, mb, sa, ea, ma]; }
  const d = ea - eb, dd = Math.min(d, 20);
  const lost = mb % 2 ** dd; mb = Math.floor(mb / 2 ** dd) + (lost ? 1 : 0);
  log.push(['对阶', '小的那个阶码是 ' + eb + '，大的是 ' + ea + '：小的尾数右移 ' + d + ' 位' + (lost ? '，移出去的位里有 1，粘在最低位（粘住位）' : ''), '对齐后：' + pad(ma.toString(2), 14) + ' 和 ' + pad(mb.toString(2), 14)]);
  const m = sa === sb ? ma + mb : ma - mb;
  log.push(['尾数' + (sa === sb ? '相加' : '相减'), pad(m.toString(2), 15), '最后 3 位是多留的保护位、舍入位、粘住位']);
  if (m === 0) { log.push(['结果是 0', '', '']); return (sa & sb) << 15; }
  return fMake(sa, ea, m, 13, log);
}
dev('#fpFig', fig => {
  const A = $('#fpA'), B = $('#fpB'), out = $('.steps5', fig), say = $('.say', fig);
  const PRE = [['9.75 + 0.40625', 9.75, .40625], ['0.1 + 0.2', .1, .2], ['1000 + 0.3', 1000, .3], ['65504 + 32', 65504, 32], ['1.5 − 1.5', 1.5, -1.5], ['3.5 + (−1.25)', 3.5, -1.25]];
  $('[data-m]', fig).innerHTML = PRE.map((p, i) => '<button class="btn" data-p="' + i + '">' + p[0] + '</button>').join('');
  $('[data-m]', fig).addEventListener('click', e => { const b = e.target.closest('[data-p]'); if (!b) return; A.value = PRE[+b.dataset.p][1]; B.value = PRE[+b.dataset.p][2]; draw(); });
  const fields = h => '<span class="mono">' + (h >> 15) + ' ' + pad(((h >> 10) & 31).toString(2), 5) + ' ' + pad((h & 1023).toString(2), 10) + '</span>';
  function draw(){
    const x = parseFloat(A.value), y = parseFloat(B.value);
    if (isNaN(x) || isNaN(y)) { say.textContent = '请填两个数。'; return; }
    const a = f2h(x), b = f2h(y), log = [];
    const r = faddTrace(a, b, log);
    let h = '<div class="tbl"><table class="t"><tr><th></th><th>放进 16 位以后</th><th>符号 阶码 尾数</th></tr>' +
      '<tr><td>a</td><td>' + h2f(a) + '</td><td>' + fields(a) + '</td></tr><tr><td>b</td><td>' + h2f(b) + '</td><td>' + fields(b) + '</td></tr></table></div>';
    h += '<ol class="steps">' + log.map(s => '<li><b>' + s[0] + '</b>：' + s[1] + (s[2] ? '<br><span class="dim" style="font-size:13px">' + s[2] + '</span>' : '') + '</li>').join('') + '</ol>';
    out.innerHTML = h;
    const exact = h2f(a) + h2f(b);
    say.innerHTML = '结果 ' + fields(r) + ' = 十六进制 ' + h16(r) + ' = <b>' + h2f(r) + '</b>。两个 16 位数真正的和是 ' + exact + (h2f(r) === exact ? '，一点不差。' : '，差了 ' + Math.abs(h2f(r) - exact).toPrecision(3) + '。') + (r === f2h(exact) ? '' : '（和直接舍入的结果不一样！）');
  }
  [A, B].forEach(x => x.addEventListener('change', draw));
  draw();
});
