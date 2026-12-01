/* ---------- 第四章 ---------- */
/* CRC-32：查表法（和主线一位一位算的结果一样） */
const CRCT = (() => { const t = []; for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t.push(c >>> 0); } return t; })();
function crc32js(u8){ let c = 0xFFFFFFFF; for (let i = 0; i < u8.length; i++) c = CRCT[(c ^ u8[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
/* 模 2 除法，记下每一步：返回 {steps:[{at, before, after}], rem} */
function mod2(bits, g){
  const a = bits.slice(), r = g.length - 1, steps = [];
  for (let i = 0; i + r < a.length; i++) {
    if (!a[i]) { steps.push({at: i, skip: true}); continue; }
    const before = a.slice();
    for (let j = 0; j < g.length; j++) a[i + j] ^= g[j];
    steps.push({at: i, before, after: a.slice()});
  }
  return {steps, rem: a.slice(-r), all: a};
}
dev('#crcFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let G = [1, 1, 0, 1], val = 0b101001, shown = 0, flip = -1;
  const br = bitRow($('.cf-bits', fig), {n: 6, val, labels: i => '', onChange: v => { val = v; shown = 0; flip = -1; draw(); }});
  function draw(){
    const r = G.length - 1, data = Array.from({length: 6}, (_, k) => (val >> (5 - k)) & 1);
    const dv = data.concat(Array(r).fill(0)), res = mod2(dv, G), xs = res.steps.filter(s => !s.skip);
    const CW = 22, X0 = 150;
    const row = (y, bits, from, col, bold) => bits.map((b, i) => i < from ? '' : txt(X0 + i * CW, y, b, {s: 16, mono: true, c: col || 'var(--ink)', w: bold})).join('');
    let h = txt(X0 - 14, 26, '除数 ' + G.join(''), {a: 'end', s: 13, c: 'var(--ter)', w: true}) + row(26, dv, 0, 'var(--ink)', true);
    for (let i = 6; i < dv.length; i++) h += txt(X0 + i * CW, 44, '补', {s: 10, c: 'var(--ink-3)'});
    let y = 26;
    xs.slice(0, shown).forEach((s, k) => {
      y += 24; h += row(y, Array(s.at).fill(0).concat(G), s.at, 'var(--ter)') + txt(X0 - 14, y, '第 ' + (s.at + 1) + ' 位是 1', {a: 'end', s: 11, c: 'var(--ink-3)'});
      y += 4; h += '<path d="M' + (X0 + s.at * CW - 8) + ' ' + y + 'H' + (X0 + (dv.length - 1) * CW + 8) + '" stroke="var(--ink-3)"/>';
      y += 18; const last = k === xs.length - 1; h += row(y, s.after, last ? dv.length - r : s.at + 1, last ? 'var(--red)' : 'var(--ink)', last);
    });
    const done = shown >= xs.length;
    if (done && flip >= 0) {
      const sent = data.concat(res.rem), got = sent.slice(); got[flip] ^= 1;
      const chk = mod2(got, G).rem;
      y += 36; h += txt(X0 - 14, y, '发出去', {a: 'end', s: 12}) + row(y, sent, 0, 'var(--ink)');
      y += 24; h += txt(X0 - 14, y, '收到（翻了一位）', {a: 'end', s: 12}) + got.map((b, i) => txt(X0 + i * CW, y, b, {s: 16, mono: true, c: i === flip ? 'var(--red)' : 'var(--ink)', w: i === flip})).join('');
      say.innerHTML = '接收方把收到的整串除以 ' + G.join('') + '，余数是 <b>' + chk.join('') + '</b>，' + (chk.some(x => x) ? '不是全 0：发现出错，扔掉这一帧。' : '竟然是全 0？（这个除数抓不住这种错。）') + '再点一次“在线上翻一位”换一位翻。';
    } else say.innerHTML = done ? '余数是 <b style="color:var(--red)">' + res.rem.join('') + '</b>。发出去的是数据后面接上它：<code>' + data.join('') + res.rem.join('') + '</code>。接收方把这一整串除以 ' + G.join('') + '，余数应该是全 0。' : '还要做 ' + (xs.length - shown) + ' 次异或。最前面是 0 的位，直接跳过（相当于商 0）。';
    svg.setAttribute('viewBox', '0 0 640 ' + Math.max(120, y + 20));
    svg.innerHTML = h;
  }
  $$('[data-g]', fig).forEach(b => b.addEventListener('click', () => { $$('[data-g]', fig).forEach(x => x.classList.toggle('on', x === b)); G = b.dataset.g.split('').map(Number); shown = 0; flip = -1; draw(); }));
  $('[data-x="step"]', fig).addEventListener('click', () => { shown++; draw(); });
  $('[data-x="all"]', fig).addEventListener('click', () => { shown = 99; draw(); });
  $('[data-x="flip"]', fig).addEventListener('click', () => { shown = 99; flip = (flip + 1 + Math.floor(Math.random() * 5)) % (6 + G.length - 1); draw(); });
  draw();
});
dev('#detFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let K = 2, seed = 1;
  function run(){
    const r = rng(seed * 7919 + K), miss = [0, 0, 0];
    for (let f = 0; f < 1000; f++) {
      const d = new Uint8Array(64); for (let i = 0; i < 64; i++) d[i] = r() * 256 | 0;
      const par = d.reduce((s, x) => s ^ x, 0), bitpar = (par.toString(2).match(/1/g) || []).length & 1;
      const sum = d.reduce((s, x) => (s + x) & 255, 0), c = crc32js(d);
      const e = d.slice(), at = r() * (512 - K) | 0;
      for (let b = at; b < at + K; b++) e[b >> 3] ^= 128 >> (b & 7);
      const p2 = (e.reduce((s, x) => s ^ x, 0).toString(2).match(/1/g) || []).length & 1;
      if (p2 === bitpar) miss[0]++;
      if (e.reduce((s, x) => (s + x) & 255, 0) === sum) miss[1]++;
      if (crc32js(e) === c) miss[2]++;
    }
    return miss;
  }
  function draw(){
    const m = run(), N = ['奇偶校验（1 位）', '字节加起来（8 位）', 'CRC-32（32 位）'], C = ['var(--l2)', 'var(--l1)', 'var(--main)'];
    let h = '';
    m.forEach((v, i) => { const y = 12 + i * 40; h += txt(150, y + 19, N[i], {a: 'end', s: 12}) + '<rect x="160" y="' + y + '" width="' + Math.max(1, v / 1000 * 420).toFixed(1) + '" height="26" fill="' + C[i] + '"/>' + txt(168 + v / 1000 * 420, y + 18, '漏掉 ' + v + ' 帧', {a: 'start', s: 12, w: true}); });
    svg.innerHTML = h;
    say.innerHTML = '每帧翻 ' + K + ' 位（挨在一起）。' + (K % 2 === 0 ? '翻偶数位，奇偶校验全漏。' : '翻奇数位，奇偶校验倒是全抓住了。') + (m[1] ? ' 字节加起来也会被“正好抵消”的错骗过去。' : '') + ' CRC-32 对 32 位以内挨在一起的错，一个都不会漏。';
  }
  slider('dfK', v => v + ' 位', v => { K = v; draw(); });
  $('[data-x="go"]', fig).addEventListener('click', () => { seed++; draw(); });
});
