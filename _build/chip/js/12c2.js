/* ---------- 第二章：进位什么时候到 ---------- */
dev('#claFig', fig => {
  const bars = $('.growbars', fig), box = $('.kv', fig), say = $('.say', fig);
  const KINDS = [['排队传话（行波进位）', rippleG, 'var(--red)'], ['四个一组（组内先行、组间串行）', claRippleG, 'var(--gold)'], ['两层都先行', claTwoG, 'var(--main)']];
  btnRow($('[data-m]', fig), ['16 位', '32 位', '64 位'], 0, i => draw([16, 32, 64][i]));
  function draw(n){
    const out = KINDS.map(k => { GT.n = 0; const r = k[1](wiresOf(0, n), wiresOf(0, n)); return {times: r.c.slice(1).map(w => w[1]), sum: valueOf(r.s)[1], gates: GT.n}; });
    const maxT = Math.max(...out.map(o => Math.max(o.sum, ...o.times)));
    const W = 640, H = 240, L = 34, B = 26, T = 10, R = 10;
    const x = i => L + (W - L - R) * (i - 1) / (n - 1), y = t => H - B - (H - B - T) * t / maxT;
    let svg = '<svg viewBox="0 0 ' + W + ' ' + H + '" style="width:100%;height:auto;max-width:640px">';
    for (let t = 0; t <= maxT; t += maxT > 60 ? 20 : 10) svg += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y(t) + '" y2="' + y(t) + '" stroke="var(--rule)" stroke-width="1"/>' + txt(L - 4, y(t) + 4, t, {s: 10, a: 'end', c: 'var(--ink-3)'});
    [1, n / 4, n / 2, 3 * n / 4, n].forEach(i => { svg += txt(x(i), H - 8, '第' + i + '位', {s: 10, c: 'var(--ink-3)'}); });
    out.forEach((o, k) => { svg += '<polyline fill="none" stroke="' + KINDS[k][2] + '" stroke-width="2.5" points="' + o.times.map((t, i) => x(i + 1) + ',' + y(t)).join(' ') + '"/>'; });
    svg += txt(L + 4, T + 10, '进位到达的时间（穿过几个门）', {s: 11, a: 'start', c: 'var(--ink-2)'}) + '</svg>';
    bars.innerHTML = svg + '<div class="legend">' + KINDS.map(k => '<span style="--c:' + k[2] + '">' + k[0] + '</span>').join('') + '</div>';
    kv(box, KINDS.map((k, i) => [k[0], '最慢 ' + out[i].sum + ' 级 · ' + out[i].gates + ' 个门']));
    say.textContent = n + ' 位：排队传话的线越往左越高（越晚），斜着一路往上；两层先行的线几乎是平的。门的个数是 ' + out[0].gates + ' → ' + out[2].gates + '：用门换时间。';
  }
  draw(16);
});
