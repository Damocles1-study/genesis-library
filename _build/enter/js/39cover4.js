/* ===================== 第四部：AI 和工作流 ===================== */
/* 通用小测验：items = [{q, a: 正确选项下标, ex}], opts = 选项文字 */
function pickQuiz(box, items, opts, onDone){
  box.innerHTML = '<div class="pq">' + items.map((it, i) => '<div class="q" data-i="' + i + '"><p>' + (i + 1) + '. ' + it.q + '</p><div class="btns">' + (it.opts || opts).map((o, j) => '<button class="btn" data-j="' + j + '">' + o + '</button>').join('') + '</div><p class="ex">' + it.ex + '</p></div>').join('') + '</div><p class="pqs" style="font-size:14px;color:var(--ink-2);margin:4px 0 0"></p>';
  const say = box.querySelector('.pqs');
  let right = 0, done = 0;
  box.addEventListener('click', e => {
    const b = e.target.closest('button[data-j]'); if (!b) return;
    const q = b.closest('.q'); if (q.classList.contains('done')) return;
    const it = items[+q.dataset.i], ok = +b.dataset.j === it.a;
    q.classList.add('done'); b.classList.add(ok ? 'right' : 'wrong');
    if (!ok) q.querySelectorAll('button')[it.a].classList.add('right');
    done++; if (ok) right++;
    say.textContent = '答了 ' + done + ' / ' + items.length + '，对了 ' + right + ' 道。';
    if (done === items.length && onDone) onDone(right);
  });
}
const tk = n => n >= 10000 ? (n / 1000).toFixed(n >= 100000 ? 0 : 1) + 'K' : String(n);

/* ---------- 第四部封面：上下文窗口 ---------- */
dev('#ctxFig', fig => {
  const CAP = 200000;
  const KINDS = [['说明书和工具清单', '--ink-3'], ['项目说明', '--blue'], ['你说的话', '--ter'], ['它的回答', '--amber'], ['读的文件', '--main'], ['命令的输出', '--red']];
  let st;
  const reset = () => { st = [16000, 1500, 0, 0, 0, 0]; };
  reset();
  const bar = $('.ctxbar', fig), leg = $('.ctxleg', fig), log = $('.ctxlog', fig);
  leg.innerHTML = KINDS.map(k => '<span style="--c:var(' + k[1] + ')">' + k[0] + '</span>').join('');
  const say = (t, cls) => { log.innerHTML += (cls ? '<span style="color:' + cls + '">' : '') + esc(t) + (cls ? '</span>' : '') + '\n'; log.scrollTop = 1e9; };
  const total = () => st.reduce((a, b) => a + b, 0);
  const draw = () => {
    bar.innerHTML = st.map((v, i) => v ? '<i class="k' + i + '" style="width:' + (v / CAP * 100) + '%" title="' + KINDS[i][0] + ' ' + v + '">' + (v / CAP > .07 ? KINDS[i][0] : '') + '</i>' : '').join('');
    const t = total();
    leg.innerHTML = KINDS.map(k => '<span style="--c:var(' + k[1] + ')">' + k[0] + '</span>').join('') + ('<b style="margin-left:auto;font-family:var(--f-mono)">' + tk(t) + ' / ' + tk(CAP) + ' token（' + Math.round(t / CAP * 100) + '%）</b>');
  };
  const compact = auto => {
    const keep = st[2] + st[3] + st[4] + st[5];
    const sum = Math.max(1500, Math.round(keep * .08));
    st = [st[0], st[1], 0, sum, 0, 0];
    say((auto ? '工作台满了，工具自动做了一次压缩' : '/compact') + '：把前面的对话和读过的东西写成一段约 ' + tk(sum) + ' token 的摘要。细节（比如文件里的原话、报错的第几行）就丢了，它要的话得重新读。', '#e6a96b');
  };
  const add = (k, n, msg) => {
    if (n > CAP - st[0] - st[1]) { say(msg + '：大约 ' + tk(n) + ' token，比整个工作台还大，根本放不下。工具一般只读前面一截，或者直接报错。先用 tail、grep 挑出有用的几十行再给它。', '#ef7a6a'); return; }
    st[k] += n; say(msg + '　+' + tk(n));
    if (total() > CAP) compact(true);
    else if (total() > CAP * .8) say('已经用了八成。再往下，回答会变慢、变贵，前面的细节也更容易被忽略。', '#e6a96b');
    draw();
  };
  const A = [
    ['你说一句话', () => { add(2, 150, '你：“帮我看看 A* 为什么比广度优先快”'); add(3, 900, 'AI 回答了一段'); }],
    ['读 plan.py', () => add(4, 600, '读文件 carpath/plan.py（1.4 KB）')],
    ['读整个项目', () => add(4, 3000, '读了项目里所有 .py（约 9 KB）')],
    ['跑一次测试', () => add(5, 400, '运行 python3 -m unittest')],
    ['在仓库里搜一个词', () => add(5, 2500, '搜索 “heuristic”，返回几十处匹配')],
    ['粘贴一大段报错', () => add(2, 3500, '你粘贴了 200 行报错')],
    ['让它写一个新文件', () => add(3, 2800, 'AI 写了 drive.py，内容也留在对话里')],
    ['cat 一份 5 MB 的日志', () => add(5, 1400000, 'cat server.log（5 MB）')],
    ['再装 5 个 MCP 服务器', () => { st[0] += 25000; say('每个 MCP 服务器都会把自己的工具说明放进说明书，5 个大约 +25K（示意，不同服务器差很多）。不用的别装。'); if (total() > CAP) compact(true); draw(); }]
  ];
  const F = [
    ['/compact 压缩', () => { compact(false); draw(); }],
    ['/clear 清空，换下一个任务', () => { const s0 = st[0], s1 = st[1]; reset(); st[0] = s0; st[1] = s1; say('/clear：对话全部清掉，只留说明书和项目说明。上一个任务里学到的东西，要靠项目说明文件和你重新交代。', '#8fc2a0'); draw(); }],
    ['用子代理去搜', () => add(5, 400, '派一个子代理在它自己的工作台上搜，只把结论（约 400 token）带回来')],
    ['tail -n 50 代替 cat', () => add(5, 700, 'tail -n 50 server.log：只读最后 50 行')]
  ];
  const mk = (box, L) => { box.innerHTML = L.map((x, i) => '<button class="btn" data-i="' + i + '">' + x[0] + '</button>').join(''); box.addEventListener('click', e => { const b = e.target.closest('button'); if (b) L[+b.dataset.i][1](); }); };
  mk($('[data-r=add]', fig), A); mk($('[data-r=fix]', fig), F);
  say('新开一次对话：说明书和工具清单约 16K，项目说明约 1.5K（都是示意的数字）。上限按 20 万 token 算。');
  draw();
});
