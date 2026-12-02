/* ---------- 第十四章：埃拉托斯特尼筛、迷你 RSA ---------- */
/* 大整数版的模快速幂（BigInt），网页里算 RSA 用 */
function powModB(a, e, m){ a = BigInt(a) % BigInt(m); e = BigInt(e); m = BigInt(m); let r = 1n; while (e > 0n) { if (e & 1n) r = r * a % m; a = a * a % m; e >>= 1n; } return r; }
function egcdJ(a, b){ if (b === 0) return [a, 1, 0]; const [g, x, y] = egcdJ(b, a % b); return [g, y, x - Math.floor(a / b) * y]; }
dev('#sieveFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const N = 120, COLS = ['var(--main)', 'var(--ter)', 'var(--l2)', 'var(--l1)', 'var(--l3)', 'var(--gold)'];
  let by = [], primesUsed = [], done = false;
  function reset(){ by = Array(N + 1).fill(-1); primesUsed = []; done = false; draw(); say.innerHTML = '1 不是质数也不是合数（灰色）。点“筛一次”，从 2 开始。'; }
  function step(){
    if (done) return false;
    let p = 2; while (p <= N && (by[p] >= 0 || primesUsed.includes(p))) p++;
    if (p * p > N) { done = true; return false; }
    primesUsed.push(p); const k = primesUsed.length - 1; let cnt = 0;
    for (let m = p * p; m <= N; m += p) if (by[m] < 0) { by[m] = k; cnt++; }
    say.innerHTML = '用 ' + p + ' 筛：从 ' + p + ' × ' + p + ' = ' + p * p + ' 开始划掉 ' + p + ' 的倍数，新划掉 ' + cnt + ' 个。（比 ' + p * p + ' 小的倍数，早被更小的质数划掉了。）';
    return true;
  }
  function draw(){
    let h = '';
    for (let n = 1; n <= N; n++) {
      const x = 8 + ((n - 1) % 15) * 41.5, y = 6 + Math.floor((n - 1) / 15) * 35, k = by[n], isP = n > 1 && k < 0, bold = done && isP;
      h += '<rect x="' + x + '" y="' + y + '" width="38" height="31" rx="4" fill="' + (n === 1 ? 'var(--paper-2)' : k >= 0 ? 'color-mix(in srgb,' + COLS[k % 6] + ' 35%,var(--card))' : bold || primesUsed.includes(n) ? 'var(--main)' : 'var(--card)') + '" stroke="var(--rule)"/>';
      h += txt(x + 19, y + 21, n, {s: 13, halo: false, w: isP, c: (bold || primesUsed.includes(n)) ? 'var(--paper)' : k >= 0 ? 'var(--ink-3)' : 'var(--ink)'});
      if (k >= 0) h += '<line x1="' + (x + 6) + '" y1="' + (y + 25) + '" x2="' + (x + 32) + '" y2="' + (y + 7) + '" stroke="' + COLS[k % 6] + '" stroke-width="1.6"/>';
    }
    svg.innerHTML = h;
  }
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-x]'); if (!b) return;
    if (b.dataset.x === 'reset') { reset(); return; }
    if (b.dataset.x === 'all') { while (step()); }
    else if (!step()) { done = true; }
    if (done) { const ps = []; for (let n = 2; n <= N; n++) if (by[n] < 0) ps.push(n); say.innerHTML = '筛完了！下一个没被划掉的是 ' + ([...Array(N + 1).keys()].find(n => n > primesUsed[primesUsed.length - 1] && by[n] < 0)) + '，可它的平方已经超过 120，没有新的可划了。剩下的 ' + ps.length + ' 个都是质数（实心的）。100 以内有 ' + ps.filter(p => p < 100).length + ' 个。'; }
    draw();
  });
  reset();
});
dev('#rsaFig', fig => {
  const sp = $('[data-k="p"]', fig), sq = $('[data-k="q"]', fig), keys = $('[data-k="keys"]', fig), mIn = $('[data-k="m"]', fig), work = $('[data-k="work"]', fig), say = $('.say', fig);
  const PR = [5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61];
  sp.innerHTML = PR.map(p => '<option' + (p === 5 ? ' selected' : '') + '>' + p + '</option>').join('');
  sq.innerHTML = PR.map(p => '<option' + (p === 11 ? ' selected' : '') + '>' + p + '</option>').join('');
  let n, phi, e, d, c = null;
  function keygen(){
    const p = +sp.value, q = +sq.value; c = null;
    if (p === q) { keys.innerHTML = ''; say.innerHTML = '<i>p</i> 和 <i>q</i> 要不一样。'; return false; }
    n = p * q; phi = (p - 1) * (q - 1);
    e = [3, 5, 7, 11, 13, 17].find(x => gcdJ(x, phi) === 1);
    d = ((egcdJ(e, phi)[1] % phi) + phi) % phi;
    kv(keys, [['n = p × q', n], ['φ = (p − 1)(q − 1)', phi], ['公钥 (n, e)', '(' + n + ', ' + e + ')'], ['私钥 d', d]]);
    work.innerHTML = 'e = ' + e + '（和 φ = ' + phi + ' 互质的最小的一个），d 满足 e × d 除以 φ 余 1：' + e + ' × ' + d + ' = ' + e * d + ' = ' + Math.floor(e * d / phi) + ' × ' + phi + ' + 1。';
    say.innerHTML = '钥匙生成好了。公钥可以告诉所有人，私钥 d 和 p、q 都要藏好。';
    return true;
  }
  sp.addEventListener('change', keygen); sq.addEventListener('change', keygen);
  fig.addEventListener('click', ev => {
    const b = ev.target.closest('[data-x]'); if (!b) return;
    if (!n) return;
    if (b.dataset.x === 'enc') {
      const m = Math.trunc(+mIn.value);
      if (!(m >= 0 && m < n)) { say.innerHTML = '信要是 0 到 ' + (n - 1) + ' 之间的整数（比 n 小）。'; return; }
      c = Number(powModB(m, e, n));
      work.innerHTML = '加密：' + m + '<sup>' + e + '</sup> = ' + (BigInt(m) ** BigInt(e)).toString() + '，除以 ' + n + ' 余 <b>' + c + '</b>。';
      say.innerHTML = '密文是 ' + c + '。截到它的人，只知道 n 和 e，算不回 ' + m + '（除非把 ' + n + ' 拆成两个质数：这里太容易了，真的 RSA 的 n 有六百多位）。';
    } else {
      if (c === null) { say.innerHTML = '先加密。'; return; }
      const back = Number(powModB(c, d, n));
      work.innerHTML = '解密：' + c + '<sup>' + d + '</sup> 除以 ' + n + ' 的余数 = <b>' + back + '</b>（用快速幂，一边乘一边取余，数不会变大）。';
      say.innerHTML = '变回来了：' + back + '。为什么一定能变回来？第二层用欧拉定理证明。';
    }
  });
  keygen();
});
