/* ---------- 第一章 ---------- */
/* 一串位的几种画法：返回半格电平（每位两个） */
const ENC = {
  nrz: b => b.flatMap(x => [x, x]),
  nrzi: b => { let v = 0; return b.flatMap(x => { if (x) v = 1 - v; return [v, v]; }); },
  man: b => b.flatMap(x => x ? [0, 1] : [1, 0]),
  dman: b => { let v = 1; return b.flatMap(x => { if (!x) v = 1 - v; const r = [v, 1 - v]; v = 1 - v; return r; }); }
};
/* 把半格电平画成一条折线 */
function wavePath(lv, x0, w, yHi, yLo){
  const step = w / lv.length; let p = 'M' + x0 + ' ' + (lv[0] ? yHi : yLo);
  lv.forEach((v, i) => { p += 'V' + (v ? yHi : yLo) + 'H' + (x0 + (i + 1) * step).toFixed(1); });
  return p;
}
dev('#encFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const ROWS = [['不归零', 'nrz'], ['反向不归零', 'nrzi'], ['曼彻斯特', 'man'], ['差分曼彻斯特', 'dman']];
  let val = 65;
  const br = bitRow($('.ef-bits', fig), {n: 8, val, labels: i => '', onChange: v => { val = v; draw(); }});
  function draw(){
    const bits = Array.from({length: 8}, (_, k) => (val >> (7 - k)) & 1);
    const X0 = 120, W = 504, bw = W / 8;
    let h = '';
    for (let k = 0; k <= 8; k++) h += '<path d="M' + (X0 + k * bw) + ' 10V290" stroke="var(--rule)" stroke-width="1"/>';
    for (let k = 0; k < 8; k++) { h += '<path d="M' + (X0 + k * bw + bw / 2) + ' 18V290" stroke="var(--rule)" stroke-width="1" stroke-dasharray="2 3"/>'; h += txt(X0 + k * bw + bw / 2, 14, bits[k], {s: 13, w: true, mono: true}); }
    ROWS.forEach((r, i) => {
      const y = 34 + i * 66;
      h += txt(X0 - 10, y + 28, r[0], {a: 'end', s: 12});
      h += '<path d="' + wavePath(ENC[r[1]](bits), X0, W, y + 8, y + 44) + '" fill="none" stroke="' + ['var(--l2)', 'var(--ter)', 'var(--main)', 'var(--l3)'][i] + '" stroke-width="2.4"/>';
    });
    svg.innerHTML = h;
    const zeros = bits.join('').match(/0+/g), run = zeros ? Math.max(...zeros.map(s => s.length)) : 0;
    say.innerHTML = '这串位是 <code>' + bits.join('') + '</code>（十进制 ' + val + (val >= 32 && val < 127 ? '，字母“' + String.fromCharCode(val) + '”' : '') + '）。' + (run >= 4 ? '有 ' + run + ' 个 0 连在一起：不归零和反向不归零那一段完全没有跳变。' : '') + ' 曼彻斯特和差分曼彻斯特每一位的虚线处都有一跳。';
  }
  $$('[data-p]', fig).forEach(b => b.addEventListener('click', () => { val = +b.dataset.p; br.set(val); draw(); }));
  draw();
});
/* 接收方：钟快了 drift，在一位的中间读；看到跳变就对表（和主线第 1 步一样） */
function edgesOf(sig){ const e = []; for (let i = 1; i < sig.length; i++) if (sig[i] !== sig[i - 1]) e.push(i); return e; }
function rxNRZ(sig, drift, per){
  const p = per * (1 - drift), e = edgesOf(sig), out = [], at = [];
  let t = p / 2, k = 0;
  while (t < sig.length) {
    out.push(sig[Math.floor(t)]); at.push(t);
    while (k < e.length && e[k] <= t) k++;
    t = (k < e.length && e[k] < t + p) ? e[k] + p / 2 : t + p;
  }
  return {out, at};
}
function rxMan(sig, drift, per){
  const p = per * (1 - drift), e = edgesOf(sig), out = [], at = [];
  if (!e.length) return {out, at};
  let cur = e[0];
  for (;;) {
    out.push(sig[cur]); at.push(cur);
    const near = e.filter(x => x >= cur + 0.7 * p && x <= cur + 1.3 * p);
    if (!near.length) break;
    cur = near.reduce((a, b) => Math.abs(b - cur - p) < Math.abs(a - cur - p) ? b : a);
  }
  return {out, at};
}
dev('#clockFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  const N = 24, PER = 20;
  const DATA = [[1].concat(Array(20).fill(0), [1, 0, 1]), Array.from({length: N}, (_, i) => i % 2), (() => { const r = rng(7); return Array.from({length: N}, () => r() < .5 ? 1 : 0); })()];
  let d = 0, drift = 0.04;
  function row(y, name, lv, rx, col){
    const sig = lv.flatMap(v => Array(PER / 2).fill(v)), X0 = 96, W = 528, sx = t => X0 + t / (N * PER) * W;
    const r = rx(sig, drift, PER);
    let h = txt(X0 - 8, y + 22, name, {a: 'end', s: 12});
    h += '<path d="' + wavePath(lv, X0, W, y + 6, y + 34) + '" fill="none" stroke="' + col + '" stroke-width="2"/>';
    r.at.forEach(t => { if (t < N * PER) h += '<circle cx="' + sx(t).toFixed(1) + '" cy="' + (y + 20) + '" r="3" fill="var(--red)"/>'; });
    const sent = DATA[d], got = r.out.slice(0, N);
    let err = 0;
    for (let k = 0; k < N; k++) { const ok = got[k] === sent[k]; if (!ok) err++; h += txt(X0 + (k + .5) * W / N, y + 56, got[k] === undefined ? '·' : got[k], {s: 12, mono: true, c: ok ? 'var(--ink-2)' : 'var(--red)', w: !ok}); }
    err += Math.max(0, r.out.length - N > 0 ? 0 : 0);
    return {h, err, extra: r.out.length - N};
  }
  function draw(){
    const bits = DATA[d], X0 = 96, W = 528;
    let h = txt(X0 - 8, 16, '发的', {a: 'end', s: 12});
    bits.forEach((b, k) => { h += txt(X0 + (k + .5) * W / N, 16, b, {s: 12, mono: true, w: true}); });
    const a = row(26, '不归零', ENC.nrz(bits), rxNRZ, 'var(--l2)'), b = row(124, '曼彻斯特', ENC.man(bits), rxMan, 'var(--main)');
    svg.innerHTML = h + a.h + b.h + txt(X0 - 8, 82, '读到', {a: 'end', s: 11, c: 'var(--ink-3)'}) + txt(X0 - 8, 180, '读到', {a: 'end', s: 11, c: 'var(--ink-3)'});
    kv(kvb, [['不归零读错', a.err + ' 位'], ['不归零多读了', Math.max(0, a.extra) + ' 位'], ['曼彻斯特读错', b.err + ' 位']]);
    say.innerHTML = a.err ? '不归零在没有跳变的那一段里，红点一个比一个往前挪，挪够一位就多读了一个，后面全错开了。' + (b.err ? '' : ' 曼彻斯特的红点每一位都落在中间那一跳上，一位也没错。') : (drift === 0 ? '两个钟一样快，谁都不会错。把滑块往右拖。' : '这串位跳变够多，不归零也能靠跳变对表。换成“一长串 0”试试。');
  }
  $$('[data-d]', fig).forEach(btn => btn.addEventListener('click', () => { $$('[data-d]', fig).forEach(x => x.classList.toggle('on', x === btn)); d = +btn.dataset.d; draw(); }));
  slider('cfD', v => v + '%', v => { drift = v / 100; draw(); });
});
