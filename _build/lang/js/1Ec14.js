/* ---------- 第十四章：拆成三地址码；数组住在哪儿 ---------- */
/* 把一句赋值（岛语的语法）翻译成三地址码；返回 [{op, d, a, b}] */
function stmtTac(src){
  const prog = daoParse('fn main() { ' + src.replace(/;\s*$/, '') + '; }');
  const s = prog.decls[0].body.stmts[0];
  const code = []; let n = 0;
  const T = () => 't' + (++n);
  const E = e => { switch (e.k) {
    case 'Num': return String(e.v); case 'Bool': return e.v ? '1' : '0'; case 'Name': return e.id;
    case 'Un': { const a = E(e.e); const t = T(); code.push({op: e.op === '-' ? 'minus' : 'not', a, d: t}); return t; }
    case 'Bin': { const a = E(e.l), b = E(e.r); const t = T(); code.push({op: e.op, a, b, d: t}); return t; }
    case 'Index': { const a = E(e.arr), i = E(e.idx); const t = T(); code.push({op: '=[]', a, b: i, d: t}); return t; }
    default: throw new Error('这个装置只拆赋值和算式'); } };
  if (s.k === 'Assign') { if (s.target.k === 'Index') { const a = E(s.target.arr), i = E(s.target.idx), v = E(s.value); code.push({op: '[]=', a, b: i, v}); } else { const v = E(s.value); code.push({op: '=', a: v, d: s.target.id}); } }
  else if (s.k === 'ExprStmt') E(s.expr);
  else throw new Error('写一句赋值，比如 x = a + b');
  return code;
}
const tacLine = c => c.op === '[]=' ? c.a + '[' + c.b + '] = ' + c.v : c.op === '=[]' ? c.d + ' = ' + c.a + '[' + c.b + ']' : c.op === '=' ? c.d + ' = ' + c.a : c.b === undefined ? c.d + ' = ' + (c.op === 'minus' ? '-' : 'not ') + c.a : c.d + ' = ' + c.a + ' ' + c.op + ' ' + c.b;
dev('#tacFig', fig => {
  const inp = $('input', fig), view = $('[data-k="view"]', fig), say = $('.say', fig), st = $('.stages', fig);
  const EX = ['a[i] = b * -c + b * -c', 'x = (a + b) * (a - c)', 'y = (x * x + 1) * (x * x - 1)', 'm[y * 16 + x] = m[y * 16 + x] + 1', 'ok = a < b and not done'];
  let ex = 0, v = 0;
  st.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; v = +b.dataset.v; $$('button', st).forEach(x => x.classList.toggle('on', x === b)); draw(); });
  const draw = () => {
    let code; try { code = stmtTac(inp.value); } catch (e) { view.innerHTML = ''; say.innerHTML = '<span class="err">' + esc(e.message) + '</span>'; return; }
    const temps = code.filter(c => c.d && /^t\d+$/.test(c.d)).length;
    if (v === 0) { view.innerHTML = '<div class="asm">' + code.map((c, i) => '<div><span class="a">' + String(i + 1).padStart(2) + '  </span>' + esc(tacLine(c)) + '</div>').join('') + '</div>'; say.textContent = code.length + ' 条三地址码，用了 ' + temps + ' 个临时变量。'; }
    if (v === 1) { view.innerHTML = '<div class="tbl"><table class="t"><tr><th></th><th>运算符</th><th>对象 1</th><th>对象 2</th><th>结果</th></tr>' + code.map((c, i) => '<tr><td>(' + i + ')</td><td>' + esc(c.op) + '</td><td>' + esc(c.op === '[]=' ? c.b : c.a) + '</td><td>' + esc(c.op === '[]=' ? c.v : c.b === undefined ? '_' : c.b) + '</td><td>' + esc(c.op === '[]=' ? c.a : c.d) + '</td></tr>').join('') + '</table></div>'; say.textContent = '四元式：每条都写着结果的名字。'; }
    if (v === 2) { const where = {}, rows = []; const ref = x => where[x] !== undefined ? '(' + where[x] + ')' : x;
      code.forEach(c => { if (c.op === '[]=') { rows.push(['[]=', ref(c.a), ref(c.b)]); rows.push(['=', '(' + (rows.length - 1) + ')', ref(c.v)]); }
        else if (c.op === '=') rows.push(['=', c.d, ref(c.a)]); else { rows.push([c.op, ref(c.a), c.b === undefined ? '_' : ref(c.b)]); where[c.d] = rows.length - 1; } });
      view.innerHTML = '<div class="tbl"><table class="t"><tr><th></th><th>运算符</th><th>对象 1</th><th>对象 2</th></tr>' + rows.map((r, i) => '<tr><td>(' + i + ')</td><td>' + esc(r[0]) + '</td><td>' + esc(r[1]) + '</td><td>' + esc(r[2]) + '</td></tr>').join('') + '</table></div>'; say.textContent = '三元式：不写结果，用编号 (0)、(1) 指代前面某一条的结果。临时变量的名字都不见了。'; }
  };
  inp.addEventListener('input', draw);
  $('[data-ex]', fig).addEventListener('click', () => { ex = (ex + 1) % EX.length; inp.value = EX[ex]; draw(); });
  draw();
});
dev('#arrFig', fig => {
  const R = $('[data-k="r"]', fig), C = $('[data-k="c"]', fig), W = $('[data-k="w"]', fig), O = $('[data-k="o"]', fig), grid = $('[data-k="grid"]', fig), line = $('[data-k="line"]', fig), say = $('.say', fig);
  let pick = [1, 2];
  const draw = () => {
    const r = Math.max(1, Math.min(6, +R.value || 1)), c = Math.max(1, Math.min(8, +C.value || 1)), w = +W.value, row = O.value === 'r';
    pick = [Math.min(pick[0], r - 1), Math.min(pick[1], c - 1)];
    const idx = (i, j) => row ? i * c + j : j * r + i;
    let h = '<table class="gtab"><tr><th></th>' + Array.from({length: c}, (_, j) => '<th>列 ' + j + '</th>').join('') + '</tr>';
    for (let i = 0; i < r; i++) { h += '<tr><th>行 ' + i + '</th>'; for (let j = 0; j < c; j++) h += '<td data-i="' + i + '" data-j="' + j + '" style="cursor:pointer" class="' + (pick[0] === i && pick[1] === j ? 'hi' : '') + '">' + (1000 + idx(i, j) * w) + '</td>'; h += '</tr>'; }
    grid.innerHTML = h + '</table>';
    const k = idx(pick[0], pick[1]);
    line.innerHTML = Array.from({length: r * c}, (_, q) => '<i class="' + (q === k ? 'on' : q < k ? 'al' : '') + '">' + (1000 + q * w) + '</i>').join('');
    const [i, j] = pick;
    say.innerHTML = '第 ' + i + ' 行第 ' + j + ' 列：' + (row ? '1000 + (' + i + ' × ' + c + ' + ' + j + ')' : '1000 + (' + j + ' × ' + r + ' + ' + i + ')') + (w > 1 ? ' × ' + w : '') + ' = <b>' + (1000 + k * w) + '</b>。下面那一排是内存里真正的样子：' + (row ? '按行存放，一行接一行。' : '按列存放，一列接一列。') + '绿色的格子排在它前面。';
  };
  grid.addEventListener('click', e => { const td = e.target.closest('td[data-i]'); if (!td) return; pick = [+td.dataset.i, +td.dataset.j]; draw(); });
  [R, C, W, O].forEach(x => x.addEventListener('input', draw));
  [W, O].forEach(x => x.addEventListener('change', draw));
  draw();
});
