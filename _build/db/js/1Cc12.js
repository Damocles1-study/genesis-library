/* ---------- 第十二章 · 散列索引 ---------- */
const SEQ12 = [6, 13, 9, 10, 7, 4, 15, 12];
const b2 = (v, n) => n ? pad((v >>> 0).toString(2), n).slice(-n) : '';

dev('#extFig', box => {
  const CAP = 2;
  let gd, dir, log, last;
  const reset = () => { gd = 0; dir = [{ld: 0, k: [], id: 0}]; log = []; last = null; };
  let nid = 1;
  const put = k => {
    log = []; last = k;
    for (let guard = 0; guard < 12; guard++) {
      const b = dir[k & ((1 << gd) - 1)];
      if (b.k.includes(k)) { log.push(k + ' 已经在里面了。'); return; }
      if (b.k.length < CAP) { b.k.push(k); log.push(k + '（二进制 ' + k.toString(2) + '）看最后 ' + gd + ' 位' + (gd ? '“' + b2(k, gd) + '”' : '') + '，放进桶 [' + b.k.join(', ') + ']。'); return; }
      if (b.ld === gd) { dir = dir.concat(dir); gd++; log.push('桶 [' + b.k.join(', ') + '] 满了，它的局部深度 ' + b.ld + ' 等于全局深度，<b>目录翻倍</b>成 ' + dir.length + ' 项（看最后 ' + gd + ' 位）。'); }
      const bit = 1 << b.ld, b0 = {ld: b.ld + 1, k: [], id: nid++}, b1 = {ld: b.ld + 1, k: [], id: nid++};
      b.k.forEach(x => (x & bit ? b1 : b0).k.push(x));
      dir = dir.map((x, i) => x === b ? (i & bit ? b1 : b0) : x);
      log.push('把桶劈成两个，按倒数第 ' + (b.ld + 1) + ' 位分：[' + b0.k.join(', ') + '] 和 [' + b1.k.join(', ') + ']，局部深度都是 ' + (b.ld + 1) + '。');
    }
    log.push('劈了太多次还分不开：这些数最后几位都一样，真的系统这时只能挂溢出页。');
  };
  const draw = () => {
    const svg = $('[data-k="svg"]', box), n = dir.length, bs = [...new Set(dir)];
    const RH = 26, top = 30, H = Math.max(n, bs.length) * RH + top + 16;
    svg.setAttribute('viewBox', '0 0 640 ' + H);
    let s = txt(60, 18, '目录 · 全局深度 ' + gd, {s: 12.5, c: 'var(--ink-3)'}) + txt(430, 18, '桶（最多 ' + CAP + ' 个）· 局部深度', {s: 12.5, c: 'var(--ink-3)'});
    const by = new Map(); bs.forEach((b, j) => by.set(b, top + j * (H - top - 16) / bs.length + ((H - top - 16) / bs.length - 22) / 2));
    dir.forEach((b, i) => {
      const y = top + i * RH;
      s += '<rect x="30" y="' + y + '" width="64" height="22" rx="3" fill="var(--card)" stroke="var(--ink-3)"/>' + txt(62, y + 16, gd ? b2(i, gd) : '（全部）', {s: 12.5, mono: true, halo: false});
      s += '<line x1="94" y1="' + (y + 11) + '" x2="318" y2="' + (by.get(b) + 11) + '" stroke="var(--rule)" stroke-width="1.3"/>';
    });
    bs.forEach(b => {
      const y = by.get(b), hit = last !== null && b.k.includes(last);
      s += '<rect x="320" y="' + y + '" width="180" height="22" rx="3" fill="' + (hit ? 'var(--hl)' : 'color-mix(in srgb,var(--ter) 14%,var(--card))') + '" stroke="' + (hit ? 'var(--main)' : 'var(--ink-3)') + '"/>';
      s += txt(410, y + 16, b.k.length ? b.k.map(x => x + '<tspan fill="var(--ink-3)" font-size="10">(' + b2(x, Math.max(1, b.ld)) + ')</tspan>').join('  ') : '（空）', {s: 12.5, mono: true, halo: false});
      s += txt(530, y + 16, '深度 ' + b.ld, {s: 12, c: 'var(--ink-3)', a: 'start', halo: false});
    });
    svg.innerHTML = s;
    $('.say', box).innerHTML = log.length ? log.join('<br>') : '一个空桶，全局深度 0：现在所有的数都进这个桶。';
  };
  const val = () => { const v = parseInt($('[data-k="key"]', box).value, 10); return isNaN(v) || v < 0 ? null : Math.min(v, 1023); };
  $('[data-x="put"]', box).onclick = () => { const k = val(); if (k === null) return; put(k); draw(); };
  $('[data-x="seq"]', box).onclick = () => { reset(); const all = []; SEQ12.forEach(k => { put(k); all.push(...log); }); log = ['依次放进 ' + SEQ12.join('、') + '：'].concat(all.filter(x => /翻倍|劈/.test(x))).concat(['最后全局深度 ' + gd + '，' + new Set(dir).size + ' 个桶。再放 14 试试。']); last = null; draw(); };
  $('[data-x="reset"]', box).onclick = () => { reset(); draw(); };
  reset(); draw();
});

dev('#linFig', box => {
  const N0 = 2, CAP = 2;
  let L, p, b, log, last;
  const reset = () => { L = 0; p = 0; b = [[], []]; log = []; last = null; };
  const addr = k => { let i = k % (N0 << L); if (i < p) i = k % (N0 << (L + 1)); return i; };
  const put = k => {
    log = []; last = k;
    if (b.some(x => x.includes(k))) { log.push(k + ' 已经在里面了。'); return; }
    const m0 = N0 << L, i0 = k % m0, i = addr(k);
    log.push(k + ' mod ' + m0 + ' = ' + i0 + (i !== i0 ? '，比指针 ' + p + ' 小，说明这一桶这一轮已经分过了，改用 mod ' + (m0 * 2) + ' = ' + i : '') + '，放进桶 ' + i + '。');
    b[i].push(k);
    if (b[i].length > CAP) {
      const old = b[p], from = p, ms = (N0 << L) * 2; b.push([]); b[p] = []; p++;
      if (p === N0 << L) { L++; p = 0; }
      old.forEach(x => b[addr(x)].push(x));
      log.push('桶 ' + i + ' 溢出了（挂了一页）。于是分裂<b>指针指着的桶 ' + from + '</b>' + (from === i ? '（正好就是它）' : '（不是溢出的那个！）') + '：用 mod ' + ms + ' 重新分到桶 ' + from + ' 和新的桶 ' + (b.length - 1) + '。' + (p === 0 ? '这一轮分完了，桶数翻倍成 ' + b.length + '，级 L 变成 ' + L + '，指针回到 0。' : '指针挪到 ' + p + '。'));
    }
  };
  const draw = () => {
    const m = N0 << L;
    let h = '<div class="dbts">';
    b.forEach((x, i) => {
      const main = x.slice(0, CAP), over = x.slice(CAP);
      h += '<table class="dbt"><caption><b>桶 ' + i + '</b>' + (i === p ? ' ◀ 指针' : '') + '</caption>';
      for (let j = 0; j < CAP; j++) h += '<tr><td class="' + (main[j] === undefined ? 'null' : 'n') + (main[j] === last ? ' hi' : '') + '" style="min-width:3em">' + (main[j] === undefined ? '空' : main[j]) + '</td></tr>';
      over.forEach(v => { h += '<tr class="bad"><td class="n' + (v === last ? ' hi' : '') + '">' + v + ' ↳溢出</td></tr>'; });
      h += '</table>';
    });
    $('[data-k="buckets"]', box).innerHTML = h + '</div><p class="dim" style="font-size:13.5px;margin:4px 0">级 L = ' + L + '，指针 p = ' + p + '；先用 mod ' + m + '，算出的桶号小于 p 时改用 mod ' + (m * 2) + '。</p>';
    $('.say', box).innerHTML = log.length ? log.join('<br>') : '两个空桶。偶数进桶 0，奇数进桶 1。';
  };
  const val = () => { const v = parseInt($('[data-k="key"]', box).value, 10); return isNaN(v) || v < 0 ? null : Math.min(v, 999); };
  $('[data-x="put"]', box).onclick = () => { const k = val(); if (k === null) return; put(k); draw(); };
  $('[data-x="seq"]', box).onclick = () => { reset(); const all = []; SEQ12.forEach(k => { put(k); all.push(...log.filter(x => /溢出/.test(x))); }); log = ['依次放进 ' + SEQ12.join('、') + '，一共分裂了 ' + all.length + ' 次：'].concat(all); last = null; draw(); };
  $('[data-x="reset"]', box).onclick = () => { reset(); draw(); };
  reset(); draw();
});
