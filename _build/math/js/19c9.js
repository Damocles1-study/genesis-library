/* ---------- 第九章：鸽子进笼、交换礼物 ---------- */
function shuffleArr(a, R){ R = R || Math.random; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(R() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
dev('#pigeonFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  let n = 13, m = 12, box = [];
  const fly = () => { box = Array.from({length: m}, () => 0); for (let i = 0; i < n; i++) box[Math.floor(Math.random() * m)]++; };
  const even = () => { box = Array.from({length: m}, (_, i) => Math.floor(n / m) + (i < n % m ? 1 : 0)); };
  function draw(){
    const bw = Math.min(50, 620 / m), X0 = (640 - bw * m) / 2, mx = Math.max(...box), need = Math.ceil(n / m);
    let h = '';
    box.forEach((c, i) => {
      const x = X0 + i * bw;
      h += '<rect x="' + (x + 2) + '" y="20" width="' + (bw - 4) + '" height="160" rx="4" fill="' + (c === mx ? 'var(--hl)' : 'var(--card)') + '" stroke="var(--rule)"/>';
      for (let k = 0; k < c; k++) { const r = Math.min(7, (bw - 8) / 4), cols = Math.max(1, Math.floor((bw - 6) / (2 * r + 2))); const cx = x + 6 + r + (k % cols) * (2 * r + 2), cy = 172 - r - Math.floor(k / cols) * (2 * r + 2); h += '<circle cx="' + cx.toFixed(1) + '" cy="' + cy.toFixed(1) + '" r="' + r.toFixed(1) + '" fill="var(--ter)"/>'; }
      h += txt(x + bw / 2, 198, c, {s: 12, w: c === mx});
    });
    svg.innerHTML = h;
    say.innerHTML = n + ' 只鸽子、' + m + ' 个笼子：最挤的笼子这次有 <b>' + mx + '</b> 只。鸽笼原理保证至少 ⌈' + n + ' ÷ ' + m + '⌉ = <b>' + need + '</b> 只' + (n <= m ? '（鸽子不比笼子多，可能每个笼子最多 1 只，原理什么也保证不了）。' : '，再怎么飞也不会更少；“尽量摆匀”就正好是 ' + need + ' 只。');
  }
  slider('pgN', null, v => { n = v; fly(); draw(); });
  slider('pgM', null, v => { m = v; fly(); draw(); });
  fig.addEventListener('click', e => { const b = e.target.closest('[data-x]'); if (!b) return; if (b.dataset.x === 'fly') fly(); else even(); draw(); });
});
dev('#giftFig', fig => {
  const svg = $('svg', fig), kvb = $('.kv', fig), say = $('.say', fig);
  let n = 6, p = [], runs = 0, good = 0;
  const NM = ['甲', '乙', '丙', '丁', '戊', '己', '庚', '辛', '壬', '癸', '子', '丑'];
  const one = () => { p = shuffleArr(Array.from({length: n}, (_, i) => i)); };
  let D = [1, 0]; for (let k = 2; k <= 12; k++) D[k] = (k - 1) * (D[k - 1] + D[k - 2]);
  const fact = k => k < 2 ? 1 : k * fact(k - 1);
  function draw(){
    const gap = 600 / n, X = i => 20 + gap * (i + .5);
    let h = arrowDefs('gfArr', 'var(--ter)') + arrowDefs('gfRed', 'var(--red)');
    for (let i = 0; i < n; i++) {
      const same = p[i] === i;
      h += '<line x1="' + X(i) + '" y1="44" x2="' + X(p[i]) + '" y2="122" stroke="' + (same ? 'var(--red)' : 'var(--ter)') + '" stroke-width="' + (same ? 2.6 : 1.5) + '" marker-end="url(#gf' + (same ? 'Red' : 'Arr') + ')"/>';
      h += '<circle cx="' + X(i) + '" cy="28" r="14" fill="var(--card)" stroke="var(--ink-2)"/>' + txt(X(i), 33, NM[i], {s: 13, halo: false});
      h += '<rect x="' + (X(i) - 14) + '" y="128" width="28" height="22" rx="3" fill="' + (p.indexOf(i) === i ? 'var(--red)' : 'var(--gold)') + '" opacity=".8"/>' + txt(X(i), 144, NM[i], {s: 11, c: 'var(--paper)', halo: false});
    }
    svg.innerHTML = h;
    const fixed = p.filter((v, i) => v === i).length;
    kv(kvb, [['这一次抽到自己的', fixed + ' 人'], ['抽了几次', runs], ['没人抽到自己的比例', runs ? (good / runs * 100).toFixed(1) + '%' : '—'], ['公式 Dₙ/n!', (D[n] / fact(n) * 100).toFixed(1) + '%']]);
    say.innerHTML = fixed === 0 ? '这一次<b>没有一个人</b>抽到自己带的礼物：一个错排。' : fixed + ' 个人抽到了自己带的（红色）。';
  }
  slider('gfN', null, v => { n = v; runs = good = 0; one(); draw(); });
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    const times = b.dataset.x === 'many' ? 1000 : 1;
    for (let t = 0; t < times; t++) { one(); runs++; if (p.every((v, i) => v !== i)) good++; }
    draw();
    if (times > 1) say.innerHTML += ' 抽了 ' + runs + ' 次，' + good + ' 次没人抽到自己：' + (good / runs * 100).toFixed(1) + '%，和 1/e ≈ 36.8% 很接近。';
  });
});
