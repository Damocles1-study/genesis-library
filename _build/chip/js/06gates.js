/* ---------- 会数时间的门（和主线第 1—4 步是同一个模型） ----------
   一根线 = [值, 时间]；与非门可以多输入，延迟 1；时间取最慢的输入再加 1。 */
const GT = {n: 0};
const Z0 = [0, 0];
function NANDg(...ins){ GT.n++; let all = 1, t = 0; for (const x of ins) { if (!x[0]) all = 0; if (x[1] > t) t = x[1]; } return [all ? 0 : 1, t + 1]; }
const NOTg = a => NANDg(a);
const ANDg = (a, b) => NOTg(NANDg(a, b));
const ORg = (a, b) => NANDg(NOTg(a), NOTg(b));
const XORg = (a, b) => { const n = NANDg(a, b); return NANDg(NANDg(a, n), NANDg(b, n)); };
const wiresOf = (v, n) => Array.from({length: n || 16}, (_, i) => [(v >>> i) & 1, 0]);
const valueOf = ws => { let v = 0, t = 0; ws.forEach((w, i) => { v += w[0] * 2 ** i; if (w[1] > t) t = w[1]; }); return [v, t]; };
function fullAdd(a, b, c){ const s1 = XORg(a, b); return [XORg(s1, c), NANDg(NANDg(a, b), NANDg(s1, c)), s1]; }
/* 行波进位：返回 {s: 和的线, c: 每一位的进位线（c[0] 是进来的）} */
function rippleG(a, b, c0){ const c = [c0 || Z0], s = []; for (let i = 0; i < a.length; i++) { const r = fullAdd(a[i], b[i], c[i]); s.push(r[0]); c.push(r[1]); } return {s, c}; }
const andOr = terms => NANDg(...terms.map(t => NANDg(...t)));
function carries4(g, p, c0){
  return [andOr([[g[0]], [p[0], c0]]),
    andOr([[g[1]], [p[1], g[0]], [p[1], p[0], c0]]),
    andOr([[g[2]], [p[2], g[1]], [p[2], p[1], g[0]], [p[2], p[1], p[0], c0]]),
    andOr([[g[3]], [p[3], g[2]], [p[3], p[2], g[1]], [p[3], p[2], p[1], g[0]], [p[3], p[2], p[1], p[0], c0]])];
}
const groupGP = (g, p) => [andOr([[g[3]], [p[3], g[2]], [p[3], p[2], g[1]], [p[3], p[2], p[1], g[0]]]), NOTg(NANDg(p[0], p[1], p[2], p[3]))];
function genProp(a, b){ const g = [], p = []; for (let i = 0; i < a.length; i++) { g.push(ANDg(a[i], b[i])); p.push(XORg(a[i], b[i])); } return [g, p]; }
function claRippleG(a, b, c0){ const [g, p] = genProp(a, b); let c = [c0 || Z0]; for (let k = 0; k < a.length; k += 4) c = c.concat(carries4(g.slice(k, k + 4), p.slice(k, k + 4), c[c.length - 1])); return {s: p.map((x, i) => XORg(x, c[i])), c}; }
function claTwoG(a, b, c0){
  const [g, p] = genProp(a, b), c = new Array(a.length + 1); c[0] = c0 || Z0;
  for (let blk = 0; blk < a.length; blk += 16) {
    const Gs = [], Ps = [];
    for (let k = blk; k < blk + 16; k += 4) { const gp = groupGP(g.slice(k, k + 4), p.slice(k, k + 4)); Gs.push(gp[0]); Ps.push(gp[1]); }
    const outer = carries4(Gs, Ps, c[blk]), ins = [c[blk]].concat(outer.slice(0, 3));
    for (let j = 0; j < 4; j++) { const k = blk + 4 * j, inner = carries4(g.slice(k, k + 4), p.slice(k, k + 4), ins[j]); for (let i = 0; i < 3; i++) c[k + 1 + i] = inner[i]; c[k + 4] = outer[j]; }
  }
  return {s: p.map((x, i) => XORg(x, c[i])), c};
}
/* 小芯 ALU 的“快版本”（和主线 alu_quick 一样） */
const ALUN = ['ADD', 'SUB', 'AND', 'OR', 'XOR', 'SHL', 'SHR', 'SAR'];
const u16 = v => ((v % 65536) + 65536) % 65536;
const s16 = v => { v = u16(v); return v >= 32768 ? v - 65536 : v; };
function aluQ(op, x, y){
  x = u16(x); y = u16(y); let r, c = 0, v = 0;
  if (op === 0) { r = x + y; c = r >> 16; r = u16(r); v = +((x >> 15) === (y >> 15) && (r >> 15) !== (x >> 15)); }
  else if (op === 1) { r = u16(x - y); c = +(x < y); v = +((x >> 15) !== (y >> 15) && (r >> 15) !== (x >> 15)); }
  else if (op === 2) r = x & y; else if (op === 3) r = x | y; else if (op === 4) r = x ^ y;
  else if (op === 5) r = u16(x << (y & 15)); else if (op === 6) r = x >>> (y & 15); else r = u16(s16(x) >> (y & 15));
  return {r, N: (r >> 15) & 1, Z: +(r === 0), C: c, V: v};
}
const b16 = (v, n) => pad((v >>> 0).toString(2), n || 16).slice(-(n || 16));
const h16 = v => pad(u16(v).toString(16).toUpperCase(), 4);
/* 一排比特：cls(i) 决定第 i 位（从右数）的样式 */
const binRow = (lab, v, n, cls) => '<div class="binrow"><span class="lb">' + lab + '</span>' + Array.from({length: n}, (_, k) => { const i = n - 1 - k; return (k && k % 4 === 0 ? '<b class="sp"></b>' : '') + '<b class="' + (cls ? cls(i) || '' : '') + '">' + ((v >>> i) & 1) + '</b>'; }).join('') + '</div>';
const parseNum = s => { s = String(s).trim().toLowerCase(); if (/^-?0x[0-9a-f]+$/.test(s)) return s[0] === '-' ? -parseInt(s.slice(1), 16) : parseInt(s, 16); if (/^-?0b[01]+$/.test(s)) return s[0] === '-' ? -parseInt(s.slice(3), 2) : parseInt(s.slice(2), 2); const v = parseInt(s, 10); return isNaN(v) ? 0 : v; };
