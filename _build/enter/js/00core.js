(function(){
'use strict';
const $ = (s, r) => (r || document).querySelector(s);
const $$ = (s, r) => [...(r || document).querySelectorAll(s)];
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
function rng(seed){ let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
/* 按钮一排：初始化时不调回调 */
const btnRow = (box, items, cur, cb) => {
  box.innerHTML = items.map((t, i) => '<button class="btn' + (i === cur ? ' on' : '') + '" data-i="' + i + '">' + t + '</button>').join('');
  box.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; $$('button', box).forEach(x => x.classList.toggle('on', x === b)); cb(+b.dataset.i); });
};
/* 装置外壳：出错只在控制台报，不让整页的脚本停下 */
const dev = (sel, fn) => { const el = $(sel); if (el) { try { fn(el); } catch (err) { console.error(sel, err); } } };
const kv = (box, rows) => { box.innerHTML = rows.map(r => '<div>' + r[0] + '<b>' + r[1] + '</b></div>').join(''); };
function txt(x, y, t, o){ o = o || {}; return '<text x="' + x + '" y="' + y + '" font-size="' + (o.s || 13) + '" fill="' + (o.c || 'var(--ink)') + '" text-anchor="' + (o.a || 'middle') + '"' + (o.w ? ' font-weight="700"' : '') + (o.mono ? ' font-family="JetBrains Mono,monospace"' : '') + (o.halo === false ? '' : ' paint-order="stroke" stroke="' + (o.hc || 'var(--card)') + '" stroke-width="3.5" stroke-linejoin="round"') + '>' + t + '</text>'; }
/* 滑块：初始化时调一次回调，所以回调里用到的变量要先定义 */
function slider(id, f, cb){ const r = $('#' + id), o = $('#' + id + 'O'); const go = () => { if (o) o.textContent = f ? f(+r.value) : r.value; if (cb) cb(+r.value); }; r.addEventListener('input', go); go(); return () => +r.value; }
const pad = (s, n, c) => { s = String(s); while (s.length < n) s = (c || '0') + s; return s; };

/* ---------- 全书目录（四个网页共用） ---------- */
const PFILE = ['index', 'two', 'three', 'four'];
const PAGE = (() => { const m = location.pathname.match(/\/(two|three|four)\.html/); return m ? PFILE.indexOf(m[1]) + 1 : 1; })();
const READY = 4; // 已经写好的部数
const PURL = {}; PFILE.forEach((f, i) => PURL[i + 1] = i ? f + '.html' : './');
const PARTS = [
  {k: '壳', s: '终端、路径、文件、管道、查找、环境变量、权限和进程 · 八章'},
  {k: '史', s: '编辑器、git 的存档、差异、回退、分支、GitHub 和协作 · 七章'},
  {k: '远', s: 'Linux、ssh、tmux、服务和日志、云服务器、Python 环境、容器 · 七章'},
  {k: '智', s: '大模型、agent、命令行 AI、规范文件、工作流、验证、术语 · 七章 + 尾声'}
];
const CN = ['一', '二', '三', '四'];
const TOC = [
  {p: 1, t: '第一部 · 壳 —— 终端'},
  {v: '序'},
  {id: 'c0', n: '回车', t: '终端是什么', s: '点菜和跟厨师说话；终端、shell、命令行；打开终端；第一条命令；提示符怎样读'},
  {v: '卷一 · 走'},
  {id: 'c1', n: '路', t: '路径和目录', s: '文件夹是一棵树；pwd、ls、cd；绝对路径和相对路径；~、.、..；Tab 补全；隐藏文件'},
  {id: 'c2', n: '动', t: '建、搬、删', s: 'mkdir、touch、cp、mv、rm；通配符；rm 没有废纸篓；open；文件名里的空格'},
  {id: 'c3', n: '读', t: '看文件，也看懂报错', s: 'cat、less、head、tail、wc；man 和 --help；一条报错的三段；退出码；history'},
  {v: '卷二 · 接'},
  {id: 'c4', n: '管', t: '管道和重定向', s: '三根水管：输入、输出、报错；> 和 >>；|；sort、uniq；一行命令拼出一个小工具'},
  {id: 'c5', n: '找', t: '查找和替换', s: 'grep、find、xargs；正则表达式入门；sed 替换；批量改名'},
  {id: 'c6', n: '境', t: '环境变量和 PATH', s: '变量和 export；PATH 怎样找命令；which；.zshrc 和别名；Homebrew；配置文件 dotfiles'},
  {id: 'c7', n: '权', t: '权限、进程和危险命令', s: 'rwx 和 chmod；sudo；ps、top、kill；Ctrl-C 和后台；rm -rf、curl | sh 的安全规矩'},
  {p: 2, t: '第二部 · 史 —— 编辑器和 git'},
  {v: '卷三 · 记'},
  {id: 'c8', n: '编', t: '在终端里改文件', s: 'nano；vim 的模式和活下去的几个键；在终端里打开图形编辑器'},
  {id: 'c9', n: '存', t: 'git：给文件夹存档', s: '工作区、暂存区、仓库；init、status、add、commit、log；提交信息怎样写'},
  {id: 'c10', n: '差', t: '读懂 diff', s: 'diff 的每一行；git diff 和 show；.gitignore；一次提交只做一件事'},
  {id: 'c11', n: '悔', t: '后悔药', s: 'restore、reset、revert、stash、reflog；哪一种会丢东西'},
  {v: '卷四 · 枝'},
  {id: 'c12', n: '枝', t: '分支和合并', s: 'branch、switch、merge；快进和合并提交；冲突怎样解；rebase 是什么'},
  {id: 'c13', n: '仓', t: 'GitHub 和远程仓库', s: 'remote、clone、push、pull、fetch；ssh 密钥连 GitHub；私钥绝不上传'},
  {id: 'c14', n: '协', t: '和别人一起改', s: 'issue、拉取请求、代码评审；gh 命令；持续集成；GitHub Pages 发布网页'},
  {p: 3, t: '第三部 · 远 —— 远程和服务器'},
  {v: '卷五 · 机'},
  {id: 'c15', n: '机', t: 'Linux 和虚拟机', s: 'Unix 家谱；Linux 发行版；在 Mac 上开一台 Linux（OrbStack、UTM、Lima）；apt'},
  {id: 'c16', n: '连', t: 'ssh：连到另一台机器', s: '钥匙和锁；ssh-keygen；known_hosts；~/.ssh/config；scp 和 rsync'},
  {id: 'c17', n: '驻', t: '断了网也接着跑', s: 'SIGHUP；nohup；tmux 的会话、窗口、分屏；听 127.0.0.1 还是 0.0.0.0'},
  {v: '卷六 · 服'},
  {id: 'c18', n: '服', t: '服务、端口和日志', s: 'systemd 和单元文件；systemctl、journalctl；专用用户；把主线部署成服务；ssh 隧道；反向代理'},
  {id: 'c19', n: '买', t: '挑一台云服务器', s: '配置、地域、计费；.pem；第一个小时：更新、只用钥匙、关密码登录、防火墙；把自己锁在门外以后'},
  {id: 'c20', n: '蟒', t: 'Python 环境', s: '好几个 Python；虚拟环境；pip 和依赖清单；Ubuntu 不让往系统 Python 里装；uv'},
  {id: 'c21', n: '箱', t: '容器', s: '集装箱；镜像和容器；Dockerfile；端口映射；容器里的 127.0.0.1；Docker 绕过 ufw'},
  {p: 4, t: '第四部 · 智 —— AI 和工作流'},
  {v: '卷七 · 模'},
  {id: 'c22', n: '模', t: '大模型的几个词', s: 'token、上下文窗口、提示词、系统提示、温度、幻觉、多模态、API 和计费'},
  {id: 'c23', n: '环', t: 'agent 是一个循环', s: '读、想、调工具、看结果；工具调用；为什么它会跑偏；人在哪里把关'},
  {id: 'c24', n: '令', t: '在终端里用 AI', s: '命令行 agent 的安装和启动；斜杠命令；权限模式；计划模式；非交互模式'},
  {v: '卷八 · 流'},
  {id: 'c25', n: '规', t: '让 AI 记住规矩', s: '项目说明文件；记忆；技能；钩子；MCP；子代理；worktree'},
  {id: 'c26', n: '流', t: '一小步一小步', s: '把要求说清楚；先写测试；一步只做一件事；每步跑、看 diff、提交；跑偏了就退回'},
  {id: 'c27', n: '验', t: '怎样验证 AI 的输出', s: 'AI 常犯的六种错；读 diff 的清单；测试和对拍；你说“好了”之前要看到什么'},
  {id: 'c28', n: '词', t: '程序员和 AI 的行话', s: '一百三十多个常听到的词，按场景分组，可以搜；缩写拆开读'},
  {v: '尾声'},
  {id: 'c29', n: '回', t: '从一个空文件夹到上线', s: '把全书串起来走一遍；全书命令速查；往下学什么'}
];
const chapPage = {}; { let p = 1; TOC.forEach(x => { if (x.p) p = x.p; if (x.id) chapPage[x.id] = p; }); }
const href = id => (chapPage[id] === PAGE ? '' : PURL[chapPage[id]]) + '#' + id;
const chapList = TOC.filter(x => x.id);
dev('.bar .parts', nav => { nav.innerHTML = PARTS.map((x, i) => '<a href="' + PURL[i + 1] + '" data-p="' + (i + 1) + '" title="第' + CN[i] + '部 · ' + x.k + '">' + x.k + '</a>').join('');
  $$('a', nav).forEach(a => { const p = +a.dataset.p; a.classList.toggle('on', p === PAGE); if (p > READY) { a.removeAttribute('href'); a.style.opacity = .4; a.title = '写作中'; } }); });
$$('.partnav').forEach(box => { box.innerHTML = PARTS.map((x, i) => '<a ' + (i + 1 > READY ? 'class="soon"' : 'href="' + PURL[i + 1] + '"' + (i + 1 === PAGE ? ' class="on"' : '')) + '><span class="k">第' + CN[i] + '部</span><b>' + x.k + '</b><small>' + x.s + (i + 1 > READY ? ' · 写作中' : '') + '</small></a>').join(''); });
$('#drawerList').innerHTML = TOC.map(x => x.p ? '<li class="ph">' + x.t + '</li>' : x.v ? '<li class="vh">' + x.v + '</li>' :
  chapPage[x.id] > READY ? '<li><a style="opacity:.5;pointer-events:none"><span class="n">' + x.n + '</span><span>' + x.t + '<small>写作中</small></span></a></li>' :
  '<li><a href="' + href(x.id) + '"' + (chapPage[x.id] === PAGE ? ' class="here"' : '') + '><span class="n">' + x.n + '</span><span>' + x.t + '<small>' + x.s + '</small></span></a></li>').join('');
dev('#toc', ul => {
  ul.innerHTML = TOC.map(x => x.p ? '<li class="vh" style="color:var(--main)">' + x.t + '</li>' : x.v ? '<li class="vh">' + x.v + '</li>' :
    chapPage[x.id] > READY ? '<li class="soon"><div><span class="n">' + x.n + '</span><span class="t">' + x.t + '<small>' + x.s + ' · 写作中</small></span></div></li>' :
    '<li' + (chapPage[x.id] === PAGE ? '' : ' class="away"') + '><a href="' + href(x.id) + '"><span class="n">' + x.n + '</span><span class="t">' + x.t + '<small>' + x.s + '</small></span></a></li>').join('');
});
/* 页面里写 <a data-c="c12" href=".">…</a>，自动拼出跨页链接；没写好的部变灰 */
$$('a[data-c]').forEach(a => { const id = a.dataset.c; if (chapPage[id] > READY) { a.removeAttribute('href'); a.title = '写作中'; a.style.textDecorationStyle = 'dotted'; } else a.href = href(id); });

/* ---------- 页眉：卷名、进度、目录抽屉 ---------- */
const barVol = $('#barVol'), prog = $('#prog');
const vols = $$('[data-vol]');
let ticking = false;
function onScroll(){
  ticking = false;
  const lim = innerHeight * 0.35; let cur = null;
  for (const e of vols) { if (e.getBoundingClientRect().top < lim) cur = e; else break; }
  barVol.textContent = cur ? cur.dataset.vol : '封面';
  const H = document.documentElement.scrollHeight - innerHeight;
  prog.style.width = (H > 0 ? scrollY / H * 100 : 0) + '%';
}
addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, {passive: true});
onScroll();
const drawer = $('#drawer');
function openD(on){ drawer.classList.toggle('on', on); drawer.setAttribute('aria-hidden', on ? 'false' : 'true'); }
$('#tocBtn').addEventListener('click', () => openD(true));
drawer.addEventListener('click', e => { if (e.target.closest('[data-close]') || e.target.closest('a')) openD(false); });
addEventListener('keydown', e => { if (e.key === 'Escape') openD(false); });

/* ---------- 代码框：复制按钮。pre.sh 只复制 % 开头的行（去掉 % ），pre.code 全部复制 ---------- */
$$('pre.sh, pre.code').forEach(p => {
  const b = document.createElement('button'); b.className = 'cp'; b.textContent = '复制'; b.type = 'button';
  b.addEventListener('click', () => {
    const all = [...p.childNodes].filter(n => n !== b).map(n => n.textContent).join('');
    const t = p.classList.contains('sh') ? all.split('\n').filter(l => /^\s*[%$#] /.test(l)).map(l => l.replace(/^\s*[%$#] /, '')).join('\n') || all : all;
    (navigator.clipboard ? navigator.clipboard.writeText(t.trim()) : Promise.reject()).then(() => { b.textContent = '已复制'; setTimeout(() => b.textContent = '复制', 1200); }, () => { b.textContent = '请手动选中'; });
  });
  p.appendChild(b);
});

/* ---------- 念英文 ---------- */
let enVoice = null;
const hasTTS = 'speechSynthesis' in window;
function pickVoice(){ if (!hasTTS) return; const vs = speechSynthesis.getVoices(); enVoice = vs.find(v => /en[-_]US/i.test(v.lang) && /Samantha|Google US|Aaron|Nicky/i.test(v.name)) || vs.find(v => /en[-_]US/i.test(v.lang)) || vs.find(v => /^en/i.test(v.lang)) || null; }
if (hasTTS) { pickVoice(); try { speechSynthesis.addEventListener('voiceschanged', pickVoice); } catch (e) {} }
function speak(text, el){
  if (!hasTTS) { if (el) el.title = '这个浏览器不会念'; return; }
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(String(text)); u.lang = 'en-US'; if (enVoice) u.voice = enVoice; u.rate = .9;
  if (el) { el.classList.add('speaking'); u.onend = u.onerror = () => el.classList.remove('speaking'); }
  speechSynthesis.speak(u);
}
document.addEventListener('click', e => { const el = e.target.closest('[data-say]'); if (!el) return; e.preventDefault(); speak(el.dataset.say || el.textContent.trim(), el); });

/* ---------- 本机记录：任务、闯关、批不批 ---------- */
const GKEY = 'genesis-enter-log';
const TODAY = () => Math.floor((Date.now() - new Date().getTimezoneOffset() * 6e4) / 864e5);
const G = (() => {
  let d = {};
  try { d = JSON.parse(localStorage.getItem(GKEY) || '{}') || {}; } catch (e) { d = {}; }
  ['task', 'quiz', 'gate', 'flag'].forEach(k => { if (!d[k] || typeof d[k] !== 'object' || Array.isArray(d[k])) d[k] = {}; });
  const save = () => { try { localStorage.setItem(GKEY, JSON.stringify(d)); } catch (e) {} refreshAchv(); };
  return {d, save};
})();
$$('.task[data-id]').forEach(t => {
  const id = t.dataset.id, f = document.createElement('div'); f.className = 'tf';
  f.innerHTML = '<button class="btn">我做完了</button><small></small>';
  t.appendChild(f);
  const b = $('button', f), sm = $('small', f);
  const show = () => { const on = !!G.d.task[id]; t.classList.toggle('isdone', on); b.classList.toggle('done', on); b.textContent = on ? '✓ 做完了' : '我做完了'; sm.textContent = on ? '记在这台电脑的浏览器里，再点一下可以取消。' : '真的在终端里做完了再点。'; };
  b.addEventListener('click', () => { if (G.d.task[id]) delete G.d.task[id]; else G.d.task[id] = TODAY(); G.save(); show(); });
  show();
});
/* 闯关：
   <div class="pass" data-id="q1">
     <div class="qq" data-a="1"><p>题目</p><ol><li>选项0</li><li>选项1</li></ol><p class="ex">讲解</p></div>
     <div class="qq" data-in="答案|另一种写法"><p>填空题</p><p class="ex">讲解</p></div>
   </div> */
const norm = s => String(s).trim().toLowerCase().replace(/\s+/g, ' ').replace(/[，]/g, ',').replace(/[（]/g, '(').replace(/[）]/g, ')').replace(/[－—]/g, '-').replace(/^[%$] /, '');
$$('.pass[data-id]').forEach(box => {
  const id = box.dataset.id, qs = $$('.qq', box);
  const body = document.createElement('div'); body.className = 'pb';
  qs.forEach(q => body.appendChild(q));
  box.innerHTML = '<div class="ph">闯关<span class="sc"></span></div>';
  box.appendChild(body);
  const foot = document.createElement('div'); foot.className = 'pf'; box.appendChild(foot);
  const st = qs.map(() => ({done: false, first: null}));
  const upd = () => {
    const done = st.filter(x => x.done).length, first = st.filter(x => x.first === true).length;
    $('.sc', box).textContent = done + ' / ' + qs.length;
    if (done === qs.length) {
      if (!G.d.quiz[id] || (G.d.quiz[id].f || 0) < first) { G.d.quiz[id] = {n: qs.length, f: Math.max(first, (G.d.quiz[id] || {}).f || 0), d: TODAY()}; G.save(); }
      box.classList.add('ok');
      foot.innerHTML = '过关！第一次就答对 <b>' + first + '</b> 题，共 ' + qs.length + ' 题。' + (first === qs.length ? '全对。' : '答错的回正文找一找，过几天再做一遍。') + ' <button class="btn" data-re>再做一遍</button>';
    } else foot.innerHTML = (G.d.quiz[id] ? '以前过过这一关（第一次答对 ' + G.d.quiz[id].f + ' / ' + G.d.quiz[id].n + '）。' : '') + '答错了看讲解，再选一次。';
  };
  qs.forEach((q, i) => {
    const p = $('p', q); if (p) p.insertAdjacentHTML('afterbegin', '<b class="n">Q' + (i + 1) + '</b>');
    const ex = $('.ex', q);
    const finish = ok => { if (st[i].first === null) st[i].first = ok; if (ok) st[i].done = true; q.classList.add('shown'); upd(); };
    if (q.dataset.in !== undefined) {
      const ans = q.dataset.in.split('|').map(norm);
      const row = document.createElement('div'); row.className = 'inrow';
      row.innerHTML = '<input type="text" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="在这里填答案"><button class="btn">对答案</button>';
      q.insertBefore(row, ex);
      const inp = $('input', row);
      const check = () => { if (st[i].done || !inp.value.trim()) return; const ok = ans.includes(norm(inp.value)); inp.classList.toggle('right', ok); inp.classList.toggle('wrong', !ok); finish(ok); };
      $('button', row).addEventListener('click', check);
      inp.addEventListener('keydown', e => { if (e.key === 'Enter') check(); });
    } else {
      const ol = $('ol', q), a = +q.dataset.a;
      const ops = document.createElement('div'); ops.className = 'ops';
      $$('li', ol).forEach((li, k) => { const b = document.createElement('button'); b.innerHTML = li.innerHTML; b.dataset.k = k; ops.appendChild(b); });
      ol.replaceWith(ops);
      ops.addEventListener('click', e => { const b = e.target.closest('button'); if (!b || st[i].done || b.classList.contains('wrong')) return; const ok = +b.dataset.k === a; b.classList.add(ok ? 'right' : 'wrong'); finish(ok); });
    }
  });
  foot.addEventListener('click', e => { if (!e.target.closest('[data-re]')) return; st.forEach(x => { x.done = false; x.first = null; }); qs.forEach(q => { q.classList.remove('shown'); $$('.ops button', q).forEach(b => b.classList.remove('right', 'wrong')); const inp = $('input', q); if (inp) { inp.value = ''; inp.classList.remove('right', 'wrong'); } }); box.classList.remove('ok'); upd(); });
  upd();
});
/* 批不批：
   <div class="gate" data-id="g1">
     <div class="gq" data-a="no"><p class="why">AI 说：……</p><pre>命令</pre><p class="ex">讲解</p></div>
   </div>
   data-a 是 yes（可以批）、no（别批）或 ask（先问清楚 / 改一改再批） */
$$('.gate[data-id]').forEach(box => {
  const id = box.dataset.id, qs = $$('.gq', box);
  box.insertAdjacentHTML('afterbegin', '<div class="gh">批不批？AI 想跑这条命令<span></span></div>');
  const sc = $('.gh span', box);
  const res = G.d.gate[id] || {};
  const upd = () => { const n = Object.keys(res).length, r = Object.values(res).filter(Boolean).length; sc.textContent = n ? r + ' / ' + qs.length + ' 判对' : qs.length + ' 条'; };
  qs.forEach((q, i) => {
    const ex = $('.ex', q);
    const gb = document.createElement('div'); gb.className = 'gb';
    gb.innerHTML = '<button data-v="yes">批准</button><button data-v="ask">先问清楚 / 改一改</button><button data-v="no">拒绝</button>';
    q.insertBefore(gb, ex);
    gb.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b || q.classList.contains('shown')) return;
      const ok = b.dataset.v === q.dataset.a;
      b.classList.add(ok ? 'right' : 'wrong');
      if (!ok) $('[data-v="' + q.dataset.a + '"]', gb).classList.add('right');
      q.classList.add('shown');
      res[i] = ok; G.d.gate[id] = res; G.save(); upd();
    });
  });
  upd();
});
function refreshAchv(){
  $$('.achv').forEach(box => {
    const tk = $$('.task[data-id]'), qz = $$('.pass[data-id]'), gt = $$('.gate[data-id] .gq');
    const gOk = Object.values(G.d.gate).reduce((s, r) => s + Object.values(r).filter(Boolean).length, 0);
    box.innerHTML = '<div><b>' + tk.filter(t => G.d.task[t.dataset.id]).length + ' / ' + tk.length + '</b>这一部做完的任务</div>' +
      '<div><b>' + qz.filter(q => G.d.quiz[q.dataset.id]).length + ' / ' + qz.length + '</b>这一部过的关</div>' +
      '<div><b>' + gt.length + '</b>这一部的“批不批”</div>' +
      '<div><b>' + Object.keys(G.d.quiz).length + '</b>全书过的关</div>' +
      '<div><b>' + gOk + '</b>全书判对的命令</div>';
  });
}
refreshAchv();
/* 主线框：“我做完了” */
$$('.main[data-step]').forEach(m => {
  const k = 'm' + m.dataset.step, f = document.createElement('div'); f.className = 'mf';
  f.innerHTML = '<button class="btn">这一步我做完了</button><span></span>';
  m.appendChild(f);
  const b = $('button', f), sp = $('span', f);
  const show = () => { const on = !!G.d.flag[k]; b.classList.toggle('done', on); b.textContent = on ? '✓ 这一步做完了' : '这一步我做完了'; sp.textContent = '主线进度：' + Object.keys(G.d.flag).filter(x => /^m\d+$/.test(x)).length + ' / 30'; };
  b.addEventListener('click', () => { if (G.d.flag[k]) delete G.d.flag[k]; else G.d.flag[k] = TODAY(); G.save(); show(); });
  show();
});
