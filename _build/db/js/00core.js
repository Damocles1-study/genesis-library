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
const dev = (sel, fn) => { const el = $(sel); if (el) { try { fn(el); } catch (err) { console.error(sel, err); } } };
const kv = (box, rows) => { box.innerHTML = rows.map(r => '<div>' + r[0] + '<b>' + r[1] + '</b></div>').join(''); };
function txt(x, y, t, o){ o = o || {}; return '<text x="' + x + '" y="' + y + '" font-size="' + (o.s || 13) + '" fill="' + (o.c || 'var(--ink)') + '" text-anchor="' + (o.a || 'middle') + '"' + (o.w ? ' font-weight="700"' : '') + (o.mono ? ' font-family="IBM Plex Mono,monospace"' : '') + (o.halo === false ? '' : ' paint-order="stroke" stroke="' + (o.hc || 'var(--card)') + '" stroke-width="3.5" stroke-linejoin="round"') + '>' + t + '</text>'; }
/* 滑块：初始化时调一次回调，所以回调里用到的变量要先定义 */
function slider(id, f, cb){ const r = $('#' + id), o = $('#' + id + 'O'); const go = () => { if (o) o.textContent = f ? f(+r.value) : r.value; if (cb) cb(+r.value); }; r.addEventListener('input', go); go(); return () => +r.value; }
const pad = (s, n, c) => { s = String(s); while (s.length < n) s = (c || '0') + s; return s; };
const bin = (v, n) => pad((v >>> 0).toString(2), n).slice(-n);
const hex2 = v => pad((v & 255).toString(16).toUpperCase(), 2);
const grp = (s, k) => s.replace(new RegExp('(.{' + (k || 4) + '})(?=.)', 'g'), '$1 ');

/* ---------- 全书目录（四个网页共用） ---------- */
const BOOK = 'db';   // 系列共用的本机记录里，id 前缀是 db-
const PFILE = ['index', 'two', 'three', 'four'];
const PAGE = (() => { const m = location.pathname.match(/\/(two|three|four)\.html/); return m ? PFILE.indexOf(m[1]) + 1 : 1; })();
const READY = 2; // 已经写好的部数
const PURL = {}; PFILE.forEach((f, i) => PURL[i + 1] = i ? f + '.html' : './');
const PARTS = [
  {k: '问', s: '关系模型、关系代数、SQL、分组和子查询、约束和视图、ER 图、范式 · 八章'},
  {k: '存', s: '页、缓冲池、堆文件、B+ 树、散列索引、LSM 树、列存储 · 七章'},
  {k: '算', s: '外部排序、连接算法、执行模型、查询改写、代价估计、执行计划 · 六章'},
  {k: '守', s: '事务和调度、两段锁、多版本和隔离级别、日志和恢复、复制、分片 · 六章 + 尾声'}
];
const CN = ['一', '二', '三', '四'];
const TOC = [
  {p: 1, t: '第一部 · 问 —— 关系和 SQL'},
  {v: '序'},
  {id: 'c0', n: '表', t: '数据库是什么', s: '存档文件的四个麻烦；数据库管理系统；三级模式和数据独立性；岛库长什么样；主线第 0 步'},
  {v: '卷一 · 关系'},
  {id: 'c1', n: '键', t: '关系模型', s: '表、行、列、域；超键、候选键、主键、外键；NULL；三类完整性'},
  {id: 'c2', n: '代', t: '关系代数', s: '选择、投影、并、差、积；连接和自然连接；改名；除；查询树'},
  {id: 'c3', n: '问', t: 'SQL 查询', s: 'SELECT、FROM、WHERE；DISTINCT；LIKE 和 BETWEEN；包和集合；在 Mac 上用 sqlite3'},
  {id: 'c4', n: '组', t: '分组、连接和子查询', s: '聚合函数；GROUP BY 和 HAVING；内连接和外连接；IN、EXISTS 和相关子查询；NULL 的三值逻辑'},
  {v: '卷二 · 设计'},
  {id: 'c5', n: '改', t: '建表、修改和约束', s: 'CREATE、INSERT、UPDATE、DELETE；主键、唯一、检查、外键和级联；视图；权限；SQL 注入'},
  {id: 'c6', n: '图', t: '实体联系图', s: '实体、属性、联系；一对一、一对多、多对多；弱实体；把 ER 图变成表'},
  {id: 'c7', n: '范', t: '函数依赖和范式', s: '插入删除修改异常；函数依赖和闭包；候选键；1NF 到 BCNF；无损分解和保持依赖；最小覆盖'},
  {p: 2, t: '第二部 · 存 —— 存储和索引'},
  {v: '卷三 · 页'},
  {id: 'c8', n: '页', t: '磁盘和页', s: '内存和磁盘差多少；页；槽页；一行在页里长什么样；变长记录'},
  {id: 'c9', n: '缓', t: '缓冲池', s: '固定和脏页；LRU 和时钟；顺序扫描冲掉缓存；LRU-K；为什么数据库不全靠操作系统'},
  {id: 'c10', n: '堆', t: '堆文件和目录', s: '一张表放在哪些页里；空闲空间；行号；全表扫描；系统目录'},
  {v: '卷四 · 索引'},
  {id: 'c11', n: '树', t: 'B+ 树索引', s: '查找、插入、分裂、删除；聚簇索引和二级索引；联合索引和最左前缀；覆盖索引'},
  {id: 'c12', n: '散', t: '散列索引', s: '静态散列；可扩展散列；线性散列；什么时候用散列、什么时候用树'},
  {id: 'c13', n: '层', t: 'LSM 树', s: '先写内存再一层层合并；布隆过滤器；读放大、写放大、空间放大'},
  {id: 'c14', n: '列', t: '列存储和压缩', s: '按行存和按列存；联机事务和联机分析；游程编码、字典编码、位图索引'},
  {p: 3, t: '第三部 · 算 —— 查询的执行和优化'},
  {v: '卷五 · 执行'},
  {id: 'c15', n: '排', t: '外部排序', s: '内存装不下怎么排；归并的趟数；读写多少页'},
  {id: 'c16', n: '连', t: '连接算法', s: '嵌套循环、块嵌套循环、索引嵌套循环、排序归并、散列连接；代价怎样算'},
  {id: 'c17', n: '迭', t: '执行模型', s: '迭代器（火山）模型；流水线和物化；向量化；把查询编译成代码'},
  {v: '卷六 · 优化'},
  {id: 'c18', n: '推', t: '等价变换和启发式优化', s: '关系代数的等价规则；选择下推；投影下推；优化查询树'},
  {id: 'c19', n: '估', t: '代价和连接顺序', s: '统计信息和直方图；选择率；动态规划选连接顺序；估错了会怎样'},
  {id: 'c20', n: '计', t: '执行计划', s: 'EXPLAIN；用不用索引；慢查询；预编译语句'},
  {p: 4, t: '第四部 · 守 —— 事务、恢复和分布式'},
  {v: '卷七 · 事务'},
  {id: 'c21', n: '事', t: '事务和调度', s: 'ACID；调度；冲突可串行化和前驱图；可恢复和无级联'},
  {id: 'c22', n: '锁', t: '两段锁和死锁', s: '共享锁和排他锁；两段锁和严格两段锁；死锁检测和预防；意向锁；幻读'},
  {id: 'c23', n: '版', t: '多版本和隔离级别', s: '多版本并发控制；快照隔离；四种隔离级别和异常；写偏斜'},
  {id: 'c24', n: '志', t: '日志和恢复', s: '先写日志；撤销和重做；检查点；ARIES；备份'},
  {v: '卷八 · 分布'},
  {id: 'c25', n: '复', t: '复制', s: '主从复制；同步和异步；故障切换；共识和 Raft；读写法定人数'},
  {id: 'c26', n: '分', t: '分片和分布式事务', s: '散列分片和范围分片；两阶段提交；CAP；NoSQL 和 NewSQL'},
  {v: '尾声'},
  {id: 'c27', n: '回', t: '方格岛的存档服务器', s: '把全书的零件装成一台真的数据库服务器；全书地图；课程对照；往下读什么'}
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
/* 页面里写 <a data-c="c12">…</a>，自动拼出跨页链接；没写好的部变灰 */
$$('a[data-c]').forEach(a => { const id = a.dataset.c; if (chapPage[id] > READY) { a.removeAttribute('href'); a.title = '写作中'; a.style.textDecorationStyle = 'dotted'; } else a.href = href(id); });

/* ---------- 页眉：卷名、进度、目录抽屉 ---------- */
const barVol = $('#barVol'), prog = $('#prog');
const vols = $$('[data-vol]');
let ticking = false;
function onScroll(){
  ticking = false;
  const lim = innerHeight * 0.35; let cur = null;
  for (const e of vols) { if (e.getBoundingClientRect().top < lim) cur = e; else break; }
  barVol.textContent = cur ? cur.dataset.vol : '序';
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

/* ---------- 三层 ----------
   <section class="ly" data-l="2"><div class="lyh"><b>…</b><span class="tg">…</span><span class="tm">约 30 分钟</span><span class="sum">收起时显示的一句话</span></div><div class="lyb">…</div></section>
   html[data-depth] 决定默认展开到哪一层；没展开的层可以单独点开。 */
const LNAME = {1: '第一层 · 入门', 2: '第二层 · 本科', 3: '第三层 · 深入'};
function setDepth(d){ d = String(clamp(+d || 1, 1, 3)); document.documentElement.dataset.depth = d; try { localStorage.setItem('genesis-layer', d); } catch (e) {} $$('.who button').forEach(b => b.classList.toggle('on', b.dataset.d === d)); }
$$('.depth button').forEach(b => b.addEventListener('click', () => setDepth(b.dataset.d)));
$$('.who button').forEach(b => { b.classList.toggle('on', b.dataset.d === document.documentElement.dataset.depth); b.addEventListener('click', () => setDepth(b.dataset.d)); });
$$('.ly').forEach(ly => {
  const h = $('.lyh', ly); if (!h) return;
  const b = document.createElement('button'); b.className = 'open'; b.textContent = '展开这一层';
  b.addEventListener('click', () => { const on = !ly.classList.contains('open'); ly.classList.toggle('open', on); b.textContent = on ? '收起' : '展开这一层'; });
  h.appendChild(b);
});
/* 章首的“三层”小标签：点了跳到那一层并展开 */
$$('.lvs a[data-l]').forEach(a => a.addEventListener('click', () => { const t = $(a.getAttribute('href')); if (t && t.classList.contains('ly')) { t.classList.add('open'); const b = $('.lyh .open', t); if (b) b.textContent = '收起'; } }));
/* 第一层结尾的“可以停”：自动接上下一章 */
$$('.stop').forEach(s => {
  const sec = s.closest('.chap'); const i = chapList.findIndex(x => x.id === (sec && sec.id));
  const nx = chapList[i + 1];
  if (nx && chapPage[nx.id] <= READY) s.insertAdjacentHTML('beforeend', ' <a href="' + href(nx.id) + '">去下一章：' + nx.t + ' →</a>');
});
/* 代码框：复制按钮（只给要输入的框；输出框 .out 不加） */
$$('pre.sh, pre.code').forEach(p => {
  const b = document.createElement('button'); b.className = 'cp'; b.textContent = '复制'; b.type = 'button';
  b.addEventListener('click', () => {
    const lines = [...p.childNodes].filter(n => n !== b).map(n => n.textContent).join('');
    const t = p.classList.contains('sh') ? lines.split('\n').filter(l => /^\s*% /.test(l)).map(l => l.replace(/^\s*% /, '')).join('\n') || lines : lines;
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
  const u = new SpeechSynthesisUtterance(String(text)); u.lang = 'en-US'; if (enVoice) u.voice = enVoice; u.rate = .85;
  if (el) { el.classList.add('speaking'); u.onend = u.onerror = () => el.classList.remove('speaking'); }
  speechSynthesis.speak(u);
}
document.addEventListener('click', e => { const el = e.target.closest('[data-say]'); if (!el) return; e.preventDefault(); speak(el.dataset.say || el.textContent.trim(), el); });

/* ---------- 本机记录：任务、闯关（整个系列共用一个键） ---------- */
const GKEY = 'genesis-layer-log';
const TODAY = () => Math.floor((Date.now() - new Date().getTimezoneOffset() * 6e4) / 864e5);
const G = (() => {
  let d = {};
  try { d = JSON.parse(localStorage.getItem(GKEY) || '{}') || {}; } catch (e) { d = {}; }
  ['task', 'quiz', 'flag'].forEach(k => { if (!d[k] || typeof d[k] !== 'object' || Array.isArray(d[k])) d[k] = {}; });
  const save = () => { try { localStorage.setItem(GKEY, JSON.stringify(d)); } catch (e) {} refreshAchv(); };
  return {d, save};
})();
$$('.task[data-id]').forEach(t => {
  const id = t.dataset.id, f = document.createElement('div'); f.className = 'tf';
  f.innerHTML = '<button class="btn">我做完了</button><small></small>';
  t.appendChild(f);
  const b = $('button', f), sm = $('small', f);
  const show = () => { const on = !!G.d.task[id]; t.classList.toggle('isdone', on); b.classList.toggle('done', on); b.textContent = on ? '✓ 做完了' : '我做完了'; sm.textContent = on ? '记在这台电脑的浏览器里，再点一下可以取消。' : '真的在电脑上做完了再点。'; };
  b.addEventListener('click', () => { if (G.d.task[id]) delete G.d.task[id]; else G.d.task[id] = TODAY(); G.save(); show(); });
  show();
});
/* 闯关：
   <div class="pass" data-id="base-q1a">
     <div class="qq" data-a="1"><p>题目</p><ol><li>选项0</li><li>选项1</li></ol><p class="ex">讲解</p></div>
     <div class="qq" data-in="答案|另一种写法"><p>填空题</p><p class="ex">讲解</p></div>
   </div> */
const norm = s => String(s).trim().toLowerCase().replace(/\s+/g, ' ').replace(/[，]/g, ',').replace(/[（]/g, '(').replace(/[）]/g, ')').replace(/[－—]/g, '-');
$$('.pass[data-id]').forEach(box => {
  const id = box.dataset.id, qs = $$('.qq', box);
  const body = document.createElement('div'); body.className = 'pb';
  qs.forEach(q => body.appendChild(q));
  const ly = box.closest('.ly');
  box.innerHTML = '<div class="ph">闯关' + (ly ? ' · ' + LNAME[ly.dataset.l].split(' · ')[0] : '') + '<span class="sc"></span></div>';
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
function refreshAchv(){
  $$('.achv').forEach(box => {
    const tk = $$('.task[data-id]'), out = [];
    out.push('<div><b>' + tk.filter(t => G.d.task[t.dataset.id]).length + ' / ' + tk.length + '</b>这一部做完的任务</div>');
    [1, 2, 3].forEach(l => { const qz = $$('.ly[data-l="' + l + '"] .pass[data-id]'); if (qz.length) out.push('<div><b>' + qz.filter(q => G.d.quiz[q.dataset.id]).length + ' / ' + qz.length + '</b>这一部' + LNAME[l].split(' · ')[0] + '的关</div>'); });
    out.push('<div><b>' + Object.keys(G.d.quiz).length + '</b>整个系列过的关</div>');
    box.innerHTML = out.join('');
  });
}
refreshAchv();

/* 章首的课程标签：数据库 离散 结构 系统 网络 编译 */
const COURSES = [['数据库', '数据库系统'], ['离散', '离散数学'], ['结构', '数据结构'], ['系统', '操作系统'], ['网络', '计算机网络'], ['编译', '编译原理']];
$$('.crs').forEach(w => { const on = (w.dataset.c || '').split(/\s+/); w.innerHTML = '<span style="border:0;padding-left:0">对应：</span>' + COURSES.map(c => '<span' + (on.includes(c[0]) ? ' class="on"' : '') + ' title="' + c[1] + '">' + c[0] + '</span>').join(''); });

/* ---------- 装置小件 ---------- */
/* 一排可点的比特：opt = {n, val, labels(i)->小字, cls(i)->额外类名, onChange(val)}；返回 {get, set} */
function bitRow(box, opt){
  const n = opt.n; let v = opt.val || 0;
  const draw = () => { box.innerHTML = Array.from({length: n}, (_, k) => { const i = n - 1 - k, on = (v >>> i) & 1; return '<button class="bit' + (on ? ' on' : '') + (opt.cls ? ' ' + (opt.cls(i) || '') : '') + '" data-i="' + i + '" aria-label="第 ' + i + ' 位，现在是 ' + on + '"><b>' + on + '</b><small>' + (opt.labels ? opt.labels(i) : '') + '</small></button>'; }).join(''); };
  box.classList.add('bitrow');
  box.addEventListener('click', e => { const b = e.target.closest('.bit'); if (!b) return; v = (v ^ (1 << +b.dataset.i)) >>> 0; if (n < 32) v &= (2 ** n - 1); draw(); if (opt.onChange) opt.onChange(v); });
  draw();
  return {get: () => v, set: x => { v = n < 32 ? (x >>> 0) & (2 ** n - 1) : x >>> 0; draw(); }};
}

/* ---------- 方格岛：全书共用的地图 ---------- */
const ISLAND = [
  '~~~~~~~~~~~~~~~~',
  '~~....TT..::~~~~',
  '~...T.....:::~~~',
  '~..##..@...::~~~',
  '~..###......~~~~',
  '~~..~~~.....T.~~',
  '~~..~~~..T....~~',
  '~~~.......##..~~',
  '~~~~~::....~~~~~',
  '~~~~~~~~~~~~~~~~'
];
const TILE = {'~': '水', '.': '草', '#': '石', 'T': '树', ':': '沙', '=': '路', 'H': '屋'};
const isleGrid = rows => rows.map(r => r.replace('@', '.').split(''));
/* 画一张方格地图。opt：{px, py 你的位置, ducks:[[x,y]], mobs:[[x,y]], mark(x,y)->类名, label(x,y)->小字, click(x,y)} */
function isleDraw(box, grid, opt){
  opt = opt || {};
  const H = grid.length, W = grid[0].length;
  box.classList.add('isle'); box.style.setProperty('--w', W);
  const duck = {}, mob = {};
  (opt.ducks || []).forEach(d => duck[d[0] + ',' + d[1]] = 1);
  (opt.mobs || []).forEach(d => mob[d[0] + ',' + d[1]] = 1);
  let h = '';
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const t = grid[y][x], k = x + ',' + y;
    let cls = '', lab = '';
    if (opt.px === x && opt.py === y) { cls = 'me'; lab = '你'; }
    else if (duck[k]) { cls = 'duck'; lab = '鸭'; }
    else if (mob[k]) { cls = 'mob'; lab = '团'; }
    if (opt.mark) { const m = opt.mark(x, y); if (m) cls += ' ' + m; }
    if (opt.label) { const l = opt.label(x, y); if (l !== undefined && l !== null && l !== '') lab = l; }
    h += '<i data-t="' + (t === '"' ? '' : t) + '" data-x="' + x + '" data-y="' + y + '" class="' + cls + '" title="' + (TILE[t] || '') + ' (' + x + ', ' + y + ')">' + lab + '</i>';
  }
  box.innerHTML = h;
  if (opt.click && !box._clk) { box._clk = 1; box.classList.add('click'); box.addEventListener('click', e => { const c = e.target.closest('i[data-x]'); if (c) box._onclick(+c.dataset.x, +c.dataset.y); }); }
  if (opt.click) box._onclick = opt.click;
}
const isleLegend = keys => '<div class="legend">' + keys.map(k => '<span style="--c:var(' + ({'.': '--t-g', '~': '--t-w', '#': '--t-s', 'T': '--t-t', ':': '--t-d', '@': '--t-p', 'd': '--t-k', 'o': '--t-o', '=': '--t-r'}[k]) + ')">' + ({'@': '你', 'd': '鸭子', 'o': '团团'}[k] || TILE[k]) + '</span>').join('') + '</div>';
