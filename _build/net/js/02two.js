/* ---------- 第二部封面：信封换了，地址没换 ---------- */
dev('#hopFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const N = [['甲', '10.0.1.10', '…:0a'], ['R1', '10.0.1.1 / 10.0.12.1', '…:65 / …:66'], ['R2', '10.0.12.2 / 10.0.2.1', '…:c9 / …:ca'], ['丙', '10.0.2.20', '…:14']];
  const SEG = [{s: '…:0a', d: '…:65', ttl: 64}, {s: '…:66', d: '…:c9', ttl: 63}, {s: '…:ca', d: '…:14', ttl: 62}];
  let k = 0;
  function draw(){
    const X = [60, 240, 420, 590];
    let h = '';
    X.forEach((x, i) => {
      h += '<rect x="' + (x - 42) + '" y="16" width="84" height="40" rx="6" fill="' + (i === k || (k === 3 && i === 3) ? 'var(--main)' : 'var(--card)') + '" stroke="var(--ink-3)"/>' + txt(x, 34, N[i][0], {s: 14, w: true, c: i === k ? 'var(--paper)' : 'var(--ink)', halo: false}) + txt(x, 50, N[i][2], {s: 10, mono: true, c: i === k ? 'var(--paper)' : 'var(--ink-3)', halo: false});
      h += txt(x, 72, N[i][1], {s: 10, mono: true, c: 'var(--ink-3)'});
      if (i < 3) h += '<path d="M' + (x + 42) + ' 36H' + (X[i + 1] - 42) + '" stroke="' + (i < k ? 'var(--ter)' : 'var(--rule)') + '" stroke-width="' + (i < k ? 4 : 2) + '"/>';
    });
    SEG.slice(0, k).forEach((g, i) => {
      const y = 96 + i * 56, x0 = 70;
      h += txt(x0 - 8, y + 22, '第 ' + (i + 1) + ' 段', {a: 'end', s: 11, c: 'var(--ink-3)'});
      const box = (x, w, t, c) => '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="34" fill="' + c + '" stroke="var(--card)"/>' + txt(x + w / 2, y + 21, t, {s: 11, c: 'var(--paper)', halo: false});
      h += box(x0, 170, '以太网：' + g.s + ' → ' + g.d, 'var(--main)') + box(x0 + 170, 250, 'IP：10.0.1.10 → 10.0.2.20，TTL ' + g.ttl, 'var(--ter)') + box(x0 + 420, 80, '“你好”', 'var(--l1)') + box(x0 + 500, 40, 'CRC', 'var(--main)');
    });
    svg.innerHTML = h;
    say.innerHTML = ['甲要发给丙。它一看：丙不在自己的网里，得先交给网关 R1。', '第 1 段：以太网首部写的是甲和 R1 的 MAC 地址，IP 首部写的却是甲和丙。', 'R1 拆掉旧信封，查转发表，TTL 减一，套上新信封：这一段的 MAC 换成了 R1 和 R2 的。', '到丙了。三段线上，MAC 换了三回，IP 地址一直没变。MAC 只管“这一站到下一站”（第一部），IP 管“从头到尾”（这一部）。'][k];
  }
  $('[data-x="step"]', fig).addEventListener('click', () => { k = Math.min(3, k + 1); draw(); });
  $('[data-x="reset"]', fig).addEventListener('click', () => { k = 0; draw(); });
  draw();
});
