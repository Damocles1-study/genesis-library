/* ---------- 第三章：奇数拼正方形、循环的守门员 ---------- */
const LCOL = ['var(--main)', 'var(--ter)', 'var(--l2)', 'var(--l1)', 'var(--l3)', 'var(--gold)'];
dev('#oddFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  slider('odN', v => v, n => {
    const s = Math.min(22, 260 / n), X0 = 40, Y0 = 20;
    let h = '';
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const layer = Math.max(x, y);
      h += '<rect x="' + (X0 + x * s).toFixed(1) + '" y="' + (Y0 + y * s).toFixed(1) + '" width="' + (s - 2).toFixed(1) + '" height="' + (s - 2).toFixed(1) + '" rx="2" fill="' + LCOL[layer % LCOL.length] + '" opacity="' + (layer === n - 1 ? 1 : .55) + '"/>';
    }
    const sums = Array.from({length: n}, (_, i) => 2 * i + 1);
    let ty = 30;
    sums.forEach((v, i) => { if (n <= 12) { h += '<rect x="360" y="' + (ty - 11) + '" width="12" height="12" rx="2" fill="' + LCOL[i % LCOL.length] + '"/>' + txt(380, ty, '第 ' + (i + 1) + ' 层：' + v + ' 块', {a: 'start', s: 12}); ty += 20; } });
    svg.innerHTML = h;
    say.innerHTML = sums.join(' + ') + ' = <b>' + n * n + '</b> = ' + n + ' × ' + n + '。最外面一层（颜色最深）有 ' + (2 * n - 1) + ' 块：右边一列 ' + (n - 1) + ' 块、下面一行 ' + (n - 1) + ' 块、角上 1 块。';
  });
});
dev('#guardFig', fig => {
  const cells = $('[data-k="xs"]', fig), kvb = $('.kv', fig), say = $('.say', fig);
  let bug = false, xs = [], i = 0, best = 0, broken = false, seed = 7;
  const R = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  function newXs(){ const neg = bug || R() < .5; xs = Array.from({length: 8}, () => Math.floor(R() * 40) - (neg ? 50 : 10)); }
  function reset(){ i = 1; best = bug ? 0 : xs[0]; broken = false; if (bug) i = 0; draw(true); }
  btnRow($('[data-k="mode"]', fig), ['正确的写法：best = 第一个数', '有错的写法：best = 0'], 0, k => { bug = k === 1; newXs(); reset(); });
  function check(){ const pre = xs.slice(0, Math.max(i, 1)); return bug && i === 0 ? null : best === Math.max(...pre); }
  function draw(first){
    cells.innerHTML = xs.map((v, k) => '<i class="' + (k < i ? 'al' : '') + (v === best && k < Math.max(i, 1) ? ' on' : '') + '">' + v + '</i>').join('');
    const ok = check();
    kv(kvb, [['已经看过', (bug ? i : Math.max(i, 1)) + ' 个数'], ['best', best], ['前面这些里最大的', i || !bug ? Math.max(...xs.slice(0, Math.max(i, 1))) : '（还没看）'], ['守门员', ok === null ? '还没开始' : ok ? '✓ 对' : '✗ 不对！']]);
    if (first) say.innerHTML = bug ? '有错的写法：best 一开始是 0，从第 0 个数开始看。' : '正确的写法：best 一开始是第一个数，守门员已经满意了（前 1 个里最大的就是它）。';
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'reset') { reset(); return; }
    if (b.dataset.x === 'new') { newXs(); reset(); return; }
    if (i >= xs.length) { say.innerHTML = '转完了。best = <b>' + best + '</b>，真正最大的是 ' + Math.max(...xs) + '。' + (best === Math.max(...xs) ? '对了。' : '<span style="color:var(--red)">错了！</span>'); return; }
    if (xs[i] > best) best = xs[i];
    i++;
    const ok = check();
    draw();
    if (!ok && !broken) { broken = true; say.innerHTML = '<span style="color:var(--red)">守门员喊了：best 是 ' + best + '，可前 ' + i + ' 个数里最大的是 ' + Math.max(...xs.slice(0, i)) + '。</span>0 根本不在这排数里，它冒充了“最大的”。'; }
    else if (ok) say.innerHTML = '第 ' + i + ' 圈后：best = ' + best + '，确实是前 ' + i + ' 个里最大的。守门员满意。' + (i === xs.length ? '转完了：守门员的话变成“best 是全部里最大的”。' : '');
  });
  newXs(); reset();
});
