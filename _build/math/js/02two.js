/* ---------- 第二部封面：长得有多快 ---------- */
/* 大数的以 10 为底的对数（n! 用累加 log，避免溢出） */
const lg10fact = n => { let s = 0; for (let k = 2; k <= n; k++) s += Math.log10(k); return s; };
const fmtYears = sec => { if (sec < 1) return '不到 1 秒'; if (sec < 60) return Math.round(sec) + ' 秒'; if (sec < 3600) return Math.round(sec / 60) + ' 分钟'; if (sec < 86400) return Math.round(sec / 3600) + ' 小时'; const y = sec / 3.156e7; if (sec < 3.156e7) return Math.round(sec / 86400) + ' 天'; if (y < 1e4) return Math.round(y).toLocaleString() + ' 年'; const L = Math.log10(y); return '约 10^' + Math.floor(L) + ' 年'; };
dev('#growFig', fig => {
  const svg = $('svg', fig), say = $('.say', fig);
  const F = [
    ['n', 'n 个人排一队，站在哪', n => Math.log10(n)],
    ['n²', '差不多是两两握手的次数', n => 2 * Math.log10(n)],
    ['斐波那契', '长 n 的桥用木板铺的方法', n => (n + 1) * Math.log10((1 + Math.sqrt(5)) / 2) - Math.log10(Math.sqrt(5))],
    ['2ⁿ', 'n 个开关的全部组合', n => n * Math.log10(2)],
    ['C(2n, n)', '网格上走 n 右 n 下的路', n => lg10fact(2 * n) - 2 * lg10fact(n)],
    ['n!', 'n 个人排队的方法', n => lg10fact(n)],
    ['nⁿ', 'n 个人各挑一个座位（可以重）', n => n * Math.log10(n)]
  ];
  slider('grN', null, n => {
    let h = '';
    const max = Math.max(...F.map(f => f[2](60)));
    F.forEach((f, i) => {
      const L = Math.max(0, f[2](n)), y = 14 + i * 33, w = Math.max(2, L / max * 300);
      h += txt(8, y + 15, f[0], {a: 'start', s: 13, w: true});
      h += '<rect x="86" y="' + y + '" width="' + w.toFixed(1) + '" height="20" rx="3" fill="' + ['var(--main)', 'var(--ter)', 'var(--l2)', 'var(--l1)', 'var(--l3)', 'var(--gold)', 'var(--red)'][i] + '" opacity=".8"/>';
      h += txt(92 + w, y + 15, L < 15 ? Math.round(10 ** L).toLocaleString() : (L + 1 | 0) + ' 位数', {a: 'start', s: 12});
      h += txt(632, y + 15, fmtYears(10 ** L / 1e9), {a: 'end', s: 12, c: L > 26.6 ? 'var(--red)' : 'var(--ink-2)'});
    });
    svg.innerHTML = h;
    say.innerHTML = 'n = ' + n + ' 时，2ⁿ 有 ' + (Math.floor(n * Math.log10(2)) + 1) + ' 位，n! 有 ' + (Math.floor(lg10fact(n)) + 1) + ' 位。' + (n >= 25 ? '红字的那几行，比宇宙的年龄（约 1.38 × 10¹⁰ 年）还长。一旦变成指数和阶乘，“挨个试”很快就试不完了：要么数学上找到公式，要么换一种不用全试的算法。' : '小的时候大家都差不多；把 n 拖大一点看看。');
  });
});
