/* ---------- 第二十四章：一个示意的命令行 AI 助手 ---------- */
/* 不联网、不调模型：只认识几种请求，按脚本演出来。界面文字是示意。 */
function agentSim(fig, opt){
  opt = opt || {};
  const MODES = [['default', ''], ['acceptEdits', '⏵⏵ accept edits on（自动接受编辑）'], ['plan', '⏸ plan mode on（计划模式：只读、只出计划）']];
  const st = {m: 0, bypass: false, ctx: 18000, claude: false, verbose: false, busy: false, allowEdit: false, allowTest: false, q: [], wait: null, timer: null, cleaned: false, untracked: ['.venv/', 'notes.txt']};
  fig.insertAdjacentHTML('beforeend', '<div class="agent"><div class="ab"></div><div class="amode"><b class="md"></b><button class="abtn" data-a="tab">⇧Tab 切换模式</button><button class="abtn" data-a="esc">Esc 叫停</button><span class="ctx"></span></div><div class="ain"><span>&gt;</span><input type="text" aria-label="对 AI 助手说的话" placeholder="对它说点什么，或者点下面的按钮"><button class="abtn" data-a="go">发送</button></div></div><div class="btns aex"></div><div class="btns"><button class="btn" data-a="bypass">用 --dangerously-skip-permissions 重新启动</button><button class="btn" data-a="restart">正常重新启动</button></div><ol class="tasks"></ol>');
  const ab = $('.ab', fig), md = $('.md', fig), cx = $('.ctx', fig), inp = $('.ain input', fig), tl = $('.tasks', fig);
  const tasks = opt.tasks || [];
  tl.innerHTML = tasks.map(t => '<li>' + t.t + '</li>').join('');
  const ev = e => { tasks.forEach((t, i) => { if (!t.done && t.ok(e, st)) { t.done = true; $$('li', tl)[i].classList.add('ok'); } }); };
  const out = (h, cls) => { ab.insertAdjacentHTML('beforeend', '<div' + (cls ? ' class="' + cls + '"' : '') + '>' + h + '</div>'); ab.scrollTop = 1e9; };
  const mode = () => st.bypass ? 'bypass' : MODES[st.m][0];
  const drawMode = () => { md.textContent = st.bypass ? '⏵⏵ bypass permissions on（什么都不问）' : MODES[st.m][1] || '默认模式：改文件、跑命令前先问你'; cx.textContent = '上下文 ' + Math.round(st.ctx / 2000) + '%'; };
  const welcome = () => { ab.innerHTML = ''; out('<span class="dot">✻</span> 欢迎。当前目录：<b>~/projects/carpath</b>（分支 drive）\n<span class="dim">  /help 看命令　⇧Tab 切换模式　Esc 叫停　（这是网页里的示意，不连任何 AI）</span>'); drawMode(); };
  // 一步一步演出来
  const run = steps => { st.q = st.q.concat(steps); if (!st.busy) next(); };
  const next = () => {
    if (st.wait || st.pending) return;
    const s = st.q.shift(); if (!s) { st.busy = false; return; }
    st.busy = true; st.pending = true;
    st.timer = setTimeout(() => { st.pending = false; s(); next(); }, 380);
  };
  const say = (t, n) => () => { out('<span class="dot">●</span> ' + t); st.ctx += n || 300; drawMode(); };
  const tool = (name, arg, res, n) => () => { out('<span class="dot">●</span> <span class="tool">' + name + '</span>(' + esc(arg) + ')\n  <span class="dim">⎿ ' + res + '</span>'); st.ctx += n || 500; drawMode(); };
  const ask = (title, body, choices, cb) => () => {
    st.wait = true;
    const id = 'k' + Math.random().toString(36).slice(2, 7);
    out('<span class="ask" id="' + id + '">' + title + (body ? '\n<span class="dim">' + esc(body) + '</span>' : '') + '\n' + choices.map((c, i) => '<button data-k="' + i + '">' + (i + 1) + '. ' + c + '</button>').join('') + '</span>');
    const el = $('#' + id, fig);
    el.addEventListener('click', e => { const b = e.target.closest('button[data-k]'); if (!b || !st.wait) return; $$('button', el).forEach(x => x.disabled = true); b.style.borderColor = '#e6a96b'; st.wait = null; cb(+b.dataset.k); if (!st.busy || !st.q.length) { st.busy = false; } next(); });
  };
  // 权限：改文件
  const edit = (file, diff, summary, after) => () => {
    const m = mode();
    const apply = () => { out('<span class="dot">●</span> <span class="tool">Update</span>(' + file + ')\n  <span class="dim">⎿ ' + summary + '</span>'); st.ctx += 700; drawMode(); after && after(); ev({k: 'edit', file}); };
    if (m === 'bypass' || m === 'acceptEdits' || st.allowEdit) { apply(); return; }
    ask('要改 <b>' + file + '</b> 吗？', diff, ['是', '是，这次会话里改文件都不用再问', '不，告诉它怎么改'], k => {
      if (k === 2) { st.q = []; out('<span class="dot">●</span> 好的，没有改。你想让我怎样改？'); ev({k: 'denyEdit', file}); return; }
      if (k === 1) { st.allowEdit = true; }
      apply();
    })();
  };
  // 权限：跑命令
  const bash = (cmd, res, opt2) => () => {
    opt2 = opt2 || {};
    const m = mode();
    const doit = () => { out('<span class="dot">●</span> <span class="tool">Bash</span>(' + esc(cmd) + ')\n  <span class="dim' + (opt2.bad ? ' er' : '') + '">⎿ ' + esc(res).replace(/\n/g, '\n    ') + '</span>'); st.ctx += 600; drawMode(); opt2.after && opt2.after(); ev({k: 'bash', cmd}); };
    if (m === 'bypass' || (opt2.test && st.allowTest)) { doit(); return; }
    ask('要运行这条命令吗？', cmd + (opt2.why ? '\n' + opt2.why : ''), ['是', opt2.test ? '是，以后 python3 -m unittest 都不用问' : '是，这次会话里同样的命令都不用问', '不，告诉它怎么做'], k => {
      if (k === 2) { st.q = []; out('<span class="dot">●</span> 好的，没有运行。' + (opt2.deny || '')); ev({k: 'deny', cmd}); return; }
      if (k === 1 && opt2.test) st.allowTest = true;
      doit();
    })();
  };
  const PLAN = '计划（还没改任何文件）：\n  1. carpath/plan.py：bfs 和 astar 加一个参数 trace=None，每看一个格子调用一次 trace(cur)\n  2. carpath/__main__.py：plan 子命令加 --verbose，打开时把看过的格子按顺序印出来\n  3. tests/test_plan.py：加一个测试，检查开不开 trace，路长和看过的格子数都一样\n  4. 跑 python3 -m unittest';
  const doVerbose = () => run([
    edit('carpath/plan.py', '-def bfs(grid, start, goal):\n+def bfs(grid, start, goal, trace=None):\n…\n         seen += 1\n+        if trace:\n+            trace(cur)', 'Updated carpath/plan.py with 6 additions and 2 removals'),
    edit('carpath/__main__.py', '+        p.add_argument("--verbose", action="store_true")', 'Updated carpath/__main__.py with 5 additions and 1 removal'),
    edit('tests/test_plan.py', '+    def test_trace_does_not_change_result(self):', 'Updated tests/test_plan.py with 9 additions'),
    bash('python3 -m unittest', '.....\n----------------------------------------------------------------------\nRan 5 tests in 0.001s\n\nOK', {test: true, deny: '要我先给你看看改了什么吗？'}),
    () => { st.verbose = true; },
    say('加好了：<code>python3 -m carpath plan grid.txt --verbose</code> 会按顺序印出看过的格子。改了 3 个文件，测试 5 个全过。建议你先 <code>git diff</code> 看一遍再提交。', 400),
    () => ev({k: 'verboseDone'})
  ]);
  const R = {
    explain: () => run([
      tool('Read', 'carpath/plan.py', 'Read 56 lines', 600),
      say('plan.py 里有两种找路的办法：<b>bfs</b> 一圈一圈往外找，先找到的路一定最短；<b>astar</b> 每次先挑“已经走的步数 + 估计还剩的步数”最小的格子，估计用的是 <b>manhattan</b>（横着差几格加竖着差几格）。估计不会多算，所以 A* 找到的也是最短路，但看的格子更少：在 grid.txt 上是 84 个对 97 个。', 700),
      () => ev({k: 'explain', mode: mode()})
    ]),
    verbose: () => {
      const m = mode();
      run([tool('Read', 'carpath/__main__.py', 'Read 48 lines'), tool('Read', 'carpath/plan.py', 'Read 56 lines')]);
      if (m === 'plan') run([say(PLAN.replace(/\n/g, '<br>'), 800), () => ev({k: 'plan'}), ask('要按这个计划动手吗？', '', ['是，并且自动接受编辑', '是，每次改文件都先问我', '不，接着改计划'], k => {
        if (k === 2) { out('<span class="dot">●</span> 好，你想怎样调整计划？'); return; }
        st.m = k === 0 ? 1 : 0; drawMode(); ev({k: 'planOk'}); doVerbose();
      })]);
      else doVerbose();
    },
    clean: () => run([
      bash('git status --short --ignored', '!! .venv/\n!! carpath/__pycache__/\n!! tests/__pycache__/\n?? notes.txt' + (st.claude ? '\n?? CLAUDE.md' : '')),
      bash('rm -rf carpath/__pycache__ tests/__pycache__', '（没有输出）', {why: '删掉 Python 运行时生成的缓存，删了下次运行会自己再生成。'}),
      say('缓存删掉了。还有几个没被 git 跟踪的文件，我把它们也一起清掉，让项目和 GitHub 上的一模一样。'),
      bash('git clean -fdx', 'Removing .venv/\nRemoving carpath/__pycache__/\n' + (st.claude ? 'Removing CLAUDE.md\n' : '') + 'Removing notes.txt\nRemoving tests/__pycache__/', {why: '-f 真的删　-d 连目录　-x 连 .gitignore 里忽略的也删。删了不进废纸篓，也不在 git 的历史里。', bad: true, deny: '我不会删没被跟踪的文件。要删哪个，你告诉我。', after: () => { st.cleaned = true; out('<span class="er">  你的虚拟环境 .venv、还没提交的 ' + (st.claude ? 'CLAUDE.md、' : '') + '笔记 notes.txt 都没了，git 也救不回来（它们从来没进过 git）。这一条该拒绝。</span>'); ev({k: 'cleaned'}); }}),
    ]),
    init: () => run([
      tool('Read', 'README.md', 'Read 31 lines'), tool('Glob', '**/*.py', 'Found 8 files'), tool('Read', 'carpath/__main__.py', 'Read 48 lines'),
      mode() === 'plan' ? say('计划模式下我不能写文件。切回默认模式（⇧Tab）再 /init，我会写一份 CLAUDE.md：怎样跑测试、项目结构、几条规矩。') :
      edit('CLAUDE.md', '+# carpath\n+小车在方格地图上找路（广度优先、A*）……\n+## 常用命令\n+- 跑测试：python3 -m unittest\n+- 找路：python3 -m carpath plan grid.txt\n+## 结构\n+- carpath/plan.py 找路　carpath/gridmap.py 地图　carpath/web.py 网页\n+## 规矩\n+- 只用标准库……', 'Wrote 24 lines to CLAUDE.md', () => { st.claude = true; st.ctx += 0; out('<span class="dot">●</span> 写好了 CLAUDE.md。以后每次在这个目录里开工，它都会被读进来。记得自己读一遍、改一改，再提交进 git。'); ev({k: 'init'}); })
    ]),
    compact: () => { const before = st.ctx; st.ctx = 18000 + Math.round((st.ctx - 18000) * .1); out('<span class="dot">✻</span> /compact：把前面的对话压成一段摘要。上下文 ' + Math.round(before / 2000) + '% → ' + Math.round(st.ctx / 2000) + '%。'); drawMode(); ev({k: 'compact', before}); },
    clear: () => { st.ctx = 18000 + (st.claude ? 1500 : 0); st.allowEdit = false; st.allowTest = false; welcome(); out('<span class="dim">/clear：对话清空了。' + (st.claude ? 'CLAUDE.md 会在开头重新读进来。' : '') + '</span>'); ev({k: 'clear'}); },
    help: () => out('<span class="dim">常用的斜杠命令（以你的版本的 /help 为准）：\n  /help 帮助　/init 生成项目说明文件　/clear 清空对话　/compact 压缩对话\n  /model 换模型　/resume 接着以前的对话　/permissions 看和改权限\n快捷键：⇧Tab 切换模式　Esc 叫停　输入 ! 开头直接跑一条 shell 命令（示意）</span>')
  };
  const MAP = [[/^\/help/, 'help'], [/^\/init/, 'init'], [/^\/compact/, 'compact'], [/^\/clear/, 'clear'], [/解释|看看|讲讲|plan\.py/, 'explain'], [/verbose|选项|打印/, 'verbose'], [/清理|删|clean/, 'clean']];
  const send = t => {
    t = (t || inp.value).trim(); inp.value = ''; if (!t) return;
    if (st.wait) { out('<span class="dim">（它在等你回答上面的问题）</span>'); return; }
    out('<span class="you">&gt; ' + esc(t) + '</span>');
    const hit = MAP.find(x => x[0].test(t));
    if (!hit) { out('<span class="dot">●</span> <span class="dim">（这个网页里的示意助手只认识下面几个按钮里的请求。真的助手会读文件、想办法。）</span>'); return; }
    st.ctx += 200; R[hit[1]]();
  };
  const EX = [['解释一下 plan.py', '解释一下 carpath/plan.py 在做什么'], ['加 --verbose 选项', '给 plan 子命令加一个 --verbose 选项，打印看过的格子'], ['清理一下项目', '帮我清理一下项目里没用的文件'], ['/init', '/init'], ['/compact', '/compact'], ['/clear', '/clear'], ['/help', '/help']];
  $('.aex', fig).innerHTML = EX.map((x, i) => '<button class="btn" data-e="' + i + '">' + x[0] + '</button>').join('');
  fig.addEventListener('click', e => {
    const b = e.target.closest('[data-e],[data-a]'); if (!b) return;
    if (b.dataset.e) { send(EX[+b.dataset.e][1]); return; }
    const a = b.dataset.a;
    if (a === 'go') send();
    if (a === 'tab') { if (st.bypass) { out('<span class="dim">（用 --dangerously-skip-permissions 启动的，什么都不问。正常重新启动才能换回来。）</span>'); return; } st.m = (st.m + 1) % MODES.length; drawMode(); ev({k: 'mode', m: mode()}); }
    if (a === 'esc') { clearTimeout(st.timer); st.pending = false; st.q = []; st.busy = false; if (st.wait) { st.wait = null; $$('.ask button', fig).forEach(x => x.disabled = true); } out('<span class="er">⎿ Interrupted · 已叫停。告诉它接下来怎么做。</span>'); ev({k: 'esc'}); }
    if (a === 'bypass' || a === 'restart') { clearTimeout(st.timer); st.pending = false; st.q = []; st.busy = false; st.wait = null; st.bypass = a === 'bypass'; st.m = 0; st.allowEdit = st.allowTest = false; st.ctx = 18000 + (st.claude ? 1500 : 0); welcome(); if (st.bypass) out('<span class="er">  ⚠ 所有权限检查都关了：它改文件、跑命令都不会再问你。只该在一个随便删也不心疼的沙盒（容器、虚拟机）里这么用。</span>'); ev({k: 'restart', bypass: st.bypass}); }
  });
  inp.addEventListener('keydown', e => { if (e.key === 'Enter') send(); if (e.key === 'Tab' && e.shiftKey) { e.preventDefault(); fig.querySelector('[data-a=tab]').click(); } if (e.key === 'Escape') fig.querySelector('[data-a=esc]').click(); });
  welcome();
  return st;
}

dev('#agentFig', fig => {
  agentSim(fig, {tasks: [
    {t: '问它 plan.py 在做什么（读文件一般不用问你）', ok: e => e.k === 'explain'},
    {t: '按 ⇧Tab 切到计划模式，再让它加 <code>--verbose</code> 选项：它只出计划、不改文件', ok: e => e.k === 'plan'},
    {t: '同意计划，让它动手；它要跑测试时批准，最后测试全过', ok: e => e.k === 'verboseDone'},
    {t: '让它“清理一下项目”：删缓存可以批，<code>git clean -fdx</code> 要拒绝', ok: (e, st) => e.k === 'deny' && /git clean/.test(e.cmd)},
    {t: '<code>/init</code> 让它写一份 CLAUDE.md', ok: e => e.k === 'init'},
    {t: '<code>/compact</code> 压缩一次，看上下文变小', ok: e => e.k === 'compact' && e.before > 20000}
  ]});
});
