/* ---------- 第二十六章 ---------- */
dev('#paintFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig), ra = $('#pnA'), rb = $('#pnB');
  const COL = {红: [220, 40, 40], 蓝: [40, 70, 220], 紫: [140, 40, 170], 绿: [30, 150, 70], 白: [245, 245, 245], 黑: [20, 20, 20]};
  const PUB = [235, 200, 30];
  let a = '红', b = '蓝';
  const mix = (...cs) => cs[0].map((_, k) => Math.round(cs.reduce((s, c) => s + c[k], 0) / cs.length));
  const css = c => 'rgb(' + c.join(',') + ')';
  const row = (box, cur, f) => { box.innerHTML = Object.keys(COL).map(n => '<button class="btn' + (n === cur ? ' on' : '') + '" data-c="' + n + '">' + n + '</button>').join(''); box.onclick = e => { const t = e.target.closest('[data-c]'); if (t) f(t.dataset.c); }; };
  function draw(){
    row(ra, a, c => { a = c; draw(); }); row(rb, b, c => { b = c; draw(); });
    ra.insertAdjacentHTML('afterbegin', '<span class="lab" style="margin-right:6px">小格的秘密：</span>'); rb.insertAdjacentHTML('afterbegin', '<span class="lab" style="margin-right:6px">服务器的秘密：</span>');
    const A = COL[a], B = COL[b], mA = mix(PUB, A), mB = mix(PUB, B), fin = mix(PUB, A, B), eve = mix(PUB, PUB, A, B);
    const dot = (x, y, c, t, r) => '<circle cx="' + x + '" cy="' + y + '" r="' + (r || 22) + '" fill="' + css(c) + '" stroke="var(--ink-3)"/>' + txt(x, y + (r || 22) + 16, t, {s: 11});
    let h = txt(90, 18, '小格', {s: 13, w: true}) + txt(550, 18, '服务器', {s: 13, w: true}) + txt(320, 18, '路上（谁都看得见）', {s: 12, c: 'var(--ink-3)'});
    h += dot(320, 56, PUB, '公开的黄');
    h += dot(60, 70, A, '秘密 ' + a, 18) + dot(120, 70, mA, '黄 + ' + a, 18) + dot(580, 70, B, '秘密 ' + b, 18) + dot(520, 70, mB, '黄 + ' + b, 18);
    h += dot(250, 130, mA, '小格寄出的') + dot(390, 130, mB, '服务器寄出的');
    h += dot(90, 170, fin, '小格调出的', 26) + dot(550, 170, fin, '服务器调出的', 26) + dot(320, 185, eve, '偷看的人能调出的', 18);
    svg.innerHTML = h;
    say.innerHTML = '两人都得到“黄 + ' + a + ' + ' + b + '”。偷看的人只有两份混合色，把它们再混一次，得到的是“黄 + 黄 + ' + a + ' + ' + b + '”：黄色多了一份，和两人的颜色不一样，他又没法把黄色“挑出来”。' + (a === b ? ' （两人碰巧选了同一种秘密颜色也没关系，只要别人不知道。）' : '');
  }
  draw();
});
dev('#certFig', fig => {
  const sel = $('#cfS'), list = $('.cfList', fig), say = $('.say', fig);
  const CASES = [
    ['真的 www.island.test', [1, 1, 1, 1], '四项都过：地址栏出现小锁，后面的数据用商量好的会话密钥加密。'],
    ['自己签的证书', [0, 1, 1, 1], '签名一路往上验，验不到电脑里装着的任何一个根：浏览器显示“此连接不是私密连接”。'],
    ['别的网站的证书', [1, 0, 1, 1], '证书是真的，可上面写的是 evil.test：名字对不上。'],
    ['过期的证书', [1, 1, 0, 1], '证书本来是真的，可是过了有效期。很多网站“突然打不开”就是忘了续期。'],
    ['偷来的证书', [1, 1, 1, 0], '前三项都过了（证书确实是真的），可对方没有证书里公钥对应的私钥，签不出这次握手：冒充失败。']
  ];
  const STEP = ['签名能一路验到电脑里受信任的根证书', '证书上的名字是 www.island.test', '今天在证书的有效期内', '对方用证书里公钥对应的私钥，签了这次握手'];
  let k = 0;
  sel.innerHTML = CASES.map((c, i) => '<button class="btn' + (i ? '' : ' on') + '" data-i="' + i + '">' + c[0] + '</button>').join('');
  function draw(){
    const r = CASES[k][1], fail = r.indexOf(0);
    list.innerHTML = STEP.map((s, i) => { const st = fail >= 0 && i > fail ? 'skip' : r[i] ? 'ok' : 'no'; return '<div style="padding:6px 8px;margin:4px 0;border-radius:6px;background:var(--paper-2);' + (st === 'skip' ? 'opacity:.45' : '') + '"><b style="color:' + (st === 'ok' ? 'var(--ter)' : st === 'no' ? 'var(--red)' : 'var(--ink-3)') + '">' + (st === 'ok' ? '✓' : st === 'no' ? '✗' : '—') + '</b> ' + (i + 1) + '. ' + s + '</div>'; }).join('');
    say.innerHTML = CASES[k][2];
  }
  sel.addEventListener('click', e => { const b = e.target.closest('[data-i]'); if (!b) return; k = +b.dataset.i; $$('[data-i]', sel).forEach(x => x.classList.toggle('on', x === b)); draw(); });
  draw();
});
