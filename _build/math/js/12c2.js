/* ---------- 第二章：检查岛规、反例猎人 ---------- */
const isleT = (x, y) => (x >= 0 && x < 16 && y >= 0 && y < 10) ? (ISLAND[y][x] === '@' ? '.' : ISLAND[y][x]) : '~';
const NB4 = (x, y) => [[x, y - 1], [x + 1, y], [x, y + 1], [x - 1, y]];
const ME = (() => { for (let y = 0; y < 10; y++) { const x = ISLAND[y].indexOf('@'); if (x >= 0) return [x, y]; } })();
dev('#ruleFig', fig => {
  const map = $('[data-k="map"]', fig), say = $('.say', fig), grid = isleGrid(ISLAND);
  const all = []; for (let y = 0; y < 10; y++) for (let x = 0; x < 16; x++) all.push([x, y]);
  const RULES = [
    {t: '所有的树（∀），旁边都有草', q: 'A', dom: c => isleT(...c) === 'T', p: c => NB4(...c).some(n => isleT(...n) === '.')},
    {t: '所有的沙子（∀），旁边都有水', q: 'A', dom: c => isleT(...c) === ':', p: c => NB4(...c).some(n => isleT(...n) === '~')},
    {t: '有一块石头（∃），四面都是石头', q: 'E', dom: c => isleT(...c) === '#', p: c => NB4(...c).every(n => isleT(...n) === '#')},
    {t: '有一格草（∃），四面都是草', q: 'E', dom: c => isleT(...c) === '.', p: c => NB4(...c).every(n => isleT(...n) === '.')},
    {t: '所有的陆地（∀），离你都不超过 8 步', q: 'A', dom: c => isleT(...c) !== '~', p: c => Math.abs(c[0] - ME[0]) + Math.abs(c[1] - ME[1]) <= 8}
  ];
  let k = 0, timer = 0, checked = new Set(), hit = null;
  btnRow($('[data-k="rules"]', fig), RULES.map(r => r.t), 0, i => { k = i; reset(); });
  function draw(){
    const R = RULES[k];
    isleDraw(map, grid, {px: ME[0], py: ME[1], mark: (x, y) => { if (hit && hit[0] === x && hit[1] === y) return R.q === 'A' ? 'path' : 'ok'; if (checked.has(x + ',' + y)) return 'ck'; return R.dom([x, y]) ? 'hl' : ''; }});
  }
  function reset(){ clearInterval(timer); checked = new Set(); hit = null; draw(); const R = RULES[k]; say.innerHTML = '红框是要检查的格子（一共 ' + all.filter(R.dom).length + ' 格）。' + (R.q === 'A' ? '“所有的”：一格一格查，碰到一个不满足的就是反例。' : '“有一个”：一格一格找，碰到一个满足的就是证据。'); }
  function finish(){
    const R = RULES[k]; clearInterval(timer); draw();
    const n = checked.size;
    if (R.q === 'A') say.innerHTML = hit ? '查了 ' + n + ' 格，在 (' + hit + ') 找到<b>反例</b>：这一格不满足。所以这条岛规是<b>假</b>的，后面的格子不用查了。' : '要查的 ' + n + ' 格<b>全部</b>满足，这条岛规是<b>真</b>的。（“所有的”要查完才能说真。）';
    else say.innerHTML = hit ? '查了 ' + n + ' 格，在 (' + hit + ') 找到<b>证据</b>（绿框）。所以这条岛规是<b>真</b>的。' : '要查的 ' + n + ' 格<b>一个也不</b>满足，这条岛规是<b>假</b>的。（“有一个”要查完才能说假。）';
  }
  function step(cells){
    const R = RULES[k];
    while (cells.length) { const c = cells.shift(); if (!R.dom(c)) continue; checked.add(c + ''); const ok = R.p(c); if ((R.q === 'A' && !ok) || (R.q === 'E' && ok)) { hit = c; return true; } return false; }
    return true;
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    reset(); const cells = all.slice();
    if (b.dataset.x === 'now') { while (!step(cells)); finish(); return; }
    timer = setInterval(() => { const end = step(cells); draw(); if (end) finish(); }, 160);
  });
  reset();
});
dev('#cexFig', fig => {
  const isp = n => { if (n < 2) return false; for (let d = 2; d * d <= n; d++) if (n % d === 0) return false; return true; };
  const fac = n => { for (let d = 2; d * d <= n; d++) if (n % d === 0) return d + ' × ' + n / d; return ''; };
  const gold = n => { for (let p = 2; p <= n / 2; p++) if (isp(p) && isp(n - p)) return p; return 0; };
  const CL = [
    {t: '所有的质数都是奇数。', test: n => !isp(n) || n % 2 === 1, show: n => isp(n) ? n + ' 是质数，' + (n % 2 ? '也是奇数' : '可它是偶数') : n + ' 不是质数，这句话管不着它', lim: 1e5},
    {t: '所有的 n，n² + n + 41 都是质数。', test: n => isp(n * n + n + 41), show: n => { const v = n * n + n + 41; return 'n = ' + n + '：' + v + (isp(v) ? ' 是质数' : ' = ' + fac(v) + '，不是质数'); }, lim: 1e4},
    {t: '所有的质数 p，2ᵖ − 1 都是质数。', test: n => !isp(n) || n > 40 || isp(2 ** n - 1), show: n => !isp(n) ? n + ' 不是质数，这句话管不着它' : n > 40 ? '这个数太大了，换一个 40 以内的' : 'p = ' + n + '：2^' + n + ' − 1 = ' + (2 ** n - 1) + (isp(2 ** n - 1) ? ' 是质数' : ' = ' + fac(2 ** n - 1) + '，不是质数'), lim: 40},
    {t: '所有大于 2 的偶数，都能写成两个质数相加。', test: n => n <= 2 || n % 2 === 1 || gold(n) > 0, show: n => { if (n <= 2 || n % 2) return n + ' 不是大于 2 的偶数，这句话管不着它'; const p = gold(n); return p ? n + ' = ' + p + ' + ' + (n - p) : n + ' 找不到！'; }, lim: 2e4, open: true}
  ];
  const claim = $('[data-k="claim"]', fig), inp = $('[data-k="n"]', fig), say = $$('.say', fig)[1];
  let k = 0;
  btnRow($('[data-k="cl"]', fig), ['质数都是奇数', 'n² + n + 41', '2ᵖ − 1', '偶数 = 质数 + 质数'], 0, i => { k = i; claim.innerHTML = '“' + CL[k].t + '”'; say.textContent = ''; });
  claim.innerHTML = '“' + CL[0].t + '”';
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    const C = CL[k];
    if (b.dataset.x === 'try') { const n = Math.max(0, Math.floor(+inp.value || 0)); say.innerHTML = C.show(n) + '。'; return; }
    for (let n = 0; n <= C.lim; n++) if (!C.test(n)) { inp.value = n; say.innerHTML = '找到反例：' + C.show(n) + '。一个反例，这句话就是<b>假</b>的。'; return; }
    say.innerHTML = '从 0 试到 ' + C.lim.toLocaleString() + '，一个反例也没有。' + (C.open ? '这就是<b>哥德巴赫猜想</b>：电脑已经验证到 4 × 10¹⁸ 这么大，但还没有人证明它对所有的偶数都对。试过很多次，不等于证明。' : '');
  });
});
