/* ---------- 第零章 ---------- */
const DIG = '0123456789ABCDEF';
const toBase = (n, b) => { if (n === 0) return '0'; let s = ''; while (n > 0) { s = DIG[n % b] + s; n = Math.floor(n / b); } return s; };
dev('#baseFig', fig => {
  const cells = $('[data-k="cells"]', fig), eq = $('[data-k="eq"]', fig), say = $('.say', fig);
  let n = 36, b = 2;
  function draw(){
    const s = toBase(n, b), L = s.length;
    cells.innerHTML = s.split('').map((d, i) => { const w = b ** (L - 1 - i); return '<i class="' + (d !== '0' ? 'on' : '') + '" style="display:inline-flex;flex-direction:column;line-height:1.3;padding:3px 6px"><b style="font-size:17px">' + d + '</b><small style="font-size:10.5px;opacity:.85">×' + w + '</small></i>'; }).join('');
    const parts = s.split('').map((d, i) => [DIG.indexOf(d), b ** (L - 1 - i)]).filter(p => p[0]);
    eq.textContent = (parts.length ? parts.map(p => p[0] + '×' + p[1]).join(' + ') : '0') + ' = ' + n;
    say.innerHTML = '<b>' + n + '</b> 写成 ' + b + ' 进制是 <b>' + s + '</b>，一共 ' + L + ' 位。' +
      (b === 2 ? '二进制每一位只有 0 和 1，所以位数最多。' : b === 10 ? '这就是我们平常写的样子。' : b === 16 ? '十六进制一位能装 0—15，10 到 15 用 A—F 表示；一位正好等于二进制的四位。' : b > 10 ? '超过 9 的数字用字母补：A 是 10，B 是 11……' : '每一位最大只能是 ' + (b - 1) + '，满 ' + b + ' 就进一位。');
  }
  slider('bsN', null, v => { n = v; draw(); });
  slider('bsB', v => v + ' 进制', v => { b = v; draw(); });
});
/* 通用的“选一个类”小测验：items = [[题目, 正确的类下标, 讲解]], cats = [类名] */
function pickQuiz(fig, items, cats, done){
  const q = $('[data-k="q"]', fig), ops = $('[data-k="ops"]', fig), kvb = $('.kv', fig);
  let i = 0, right = 0, tried = false;
  function show(){
    if (i >= items.length) { q.innerHTML = '答完了！第一次就答对 <b>' + right + ' / ' + items.length + '</b>。' + (done ? done(right) : ''); ops.innerHTML = '<button class="btn" data-r>再来一遍</button>'; kv(kvb, []); return; }
    q.innerHTML = '<b>第 ' + (i + 1) + ' 题</b>　' + items[i][0];
    ops.innerHTML = cats.map((c, k) => '<button class="btn" data-k="' + k + '">' + c + '</button>').join('');
    kv(kvb, [['第一次答对', right + ' / ' + i]]);
    tried = false;
  }
  ops.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.hasAttribute('data-r')) { i = 0; right = 0; show(); return; }
    if (b.disabled) return;
    const k = +b.dataset.k, ok = k === items[i][1];
    if (ok) { if (!tried) right++; b.classList.add('on'); $$('button', ops).forEach(x => x.disabled = true); q.innerHTML += '<br><span style="color:var(--l1)">✓ ' + items[i][2] + '</span>'; setTimeout(() => { i++; show(); }, 1400); }
    else { tried = true; b.disabled = true; b.style.opacity = .45; }
  });
  show();
}
dev('#whichFig', fig => pickQuiz(fig, [
  ['游戏里“要是天黑了而且没有火把，就会刷怪”，程序怎样写这个判断？', 0, '“而且”“要是……就”：这是逻辑。'],
  ['一个四位数字密码，一共有多少种可能？', 1, '数有多少种：计数。'],
  ['挖一棵树有十分之一的机会掉苹果，挖二十棵平均能得几个？', 2, '碰运气的事：概率。'],
  ['转动视角时，算出每个方块在屏幕上该画在哪儿。', 3, '旋转和投影：矩阵。'],
  ['网上银行怎样保证别人截到你的数据也看不懂？', 1, '加密靠的是整数（数论），在第二部。'],
  ['一万封邮件里，怎样猜出哪些是垃圾邮件？', 2, '从数据里猜：概率和统计（贝叶斯）。'],
  ['合成表里，“木镐要用木棍，木棍要用木板”，排出一个合成顺序。', 0, '“要用”是一种关系，排顺序是偏序和拓扑排序。'],
  ['用一张大表，同时解出十个未知数。', 3, '线性方程组：线性代数。'],
  ['一个程序有两个开关，每个开关两种状态，一共有几种组合？', 1, '2 × 2 = 4：乘法原理，计数。'],
  ['视频网站根据你看过的东西，找出和它“方向最像”的视频。', 3, '把喜好写成一排数（向量），比它们的夹角。']
], ['理', '数', '率', '阵'], r => r >= 8 ? '你已经分得很清楚了。' : '没关系，读完这本书再来做一遍。'));
