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
const READY = 1; // 已经写好的部数
const MAIN_N = 31; // 主线一共 31 步（第 0—30 步）
const PURL = {}; PFILE.forEach((f, i) => PURL[i + 1] = i ? f + '.html' : './');
const PARTS = [
  {k: '眼', s: '坐标系、相机、激光雷达、标定与同步、检测和指标、俯视图、学一个检测器 · 八章'},
  {k: '知', s: '卡尔曼滤波、多目标跟踪、融合定位、里程计与 SLAM、地图、轨迹预测 · 七章'},
  {k: '手', s: '路线与行为、运动规划、优化、控制、闭环仿真、车上的计算机、安全与法规 · 七章'},
  {k: '学', s: '数据闭环、评测、端到端、世界模型、语言与 VLA、AI 工作流、岗位、论文 · 八章 + 尾声'}
];
const CN = ['一', '二', '三', '四'];
const TOC = [
  {p: 1, t: '第一部 · 眼 —— 看见世界'},
  {v: '序'},
  {id: 'c0', n: '放', t: '自动驾驶是什么', s: '分级；一辆车里的流水线；模块化和端到端；纯视觉和多传感器；谁在做；你手上的设备能做什么；主线项目'},
  {v: '卷一 · 看'},
  {id: 'c1', n: '坐', t: '坐标系和变换', s: '世界系、车身系、传感器系；旋转矩阵、齐次变换、四元数；坐标系树；最常见的错是方向弄反'},
  {id: 'c2', n: '相', t: '相机', s: '针孔模型；内参和外参；畸变；把三维的框投到照片上；棋盘格标定；手机当相机'},
  {id: 'c3', n: '光', t: '激光雷达和毫米波雷达', s: '飞行时间；线数和点云；遮挡；RANSAC 找地面；多普勒测速；三种传感器比一比；手机上的激光雷达'},
  {id: 'c4', n: '校', t: '标定和时间同步', s: '外参怎样求；错 0.5° 偏多少像素；时间戳和插值；运动畸变；硬件同步'},
  {v: '卷二 · 认'},
  {id: 'c5', n: '框', t: '检测和指标', s: '聚类、L 形拟合、先验；交并比；精确率和召回率；平均精度 mAP；nuScenes 的 NDS'},
  {id: 'c6', n: '格', t: '俯视图和占用栅格', s: '对数几率；空、满、不知道；动态物体的拖影；BEV 是什么；占用网络'},
  {id: 'c7', n: '网', t: '学一个检测器', s: '手写一个小网络；训练、验证、测试；过拟合和早停；从 PointPillars 到 BEVFormer；在 Mac 上用 MPS 训练'},
  {p: 2, t: '第二部 · 知 —— 我在哪、别人要去哪'},
  {v: '卷三 · 跟'},
  {id: 'c8', n: '滤', t: '卡尔曼滤波', s: '两个都不太准的消息怎样合起来；预测和更新；协方差；扩展卡尔曼；调参'},
  {id: 'c9', n: '跟', t: '多目标跟踪', s: '关联；匈牙利算法；轨迹的出生和死亡；ID 跳变；MOTA、IDF1、HOTA'},
  {id: 'c10', n: '位', t: '融合定位', s: 'GNSS 和 RTK；IMU；轮速计；航位推算会漂；把它们融合起来；手机采一段数据'},
  {v: '卷四 · 图'},
  {id: 'c11', n: '图', t: '里程计和 SLAM', s: '扫描匹配 ICP；视觉里程计；误差越积越大；回环和位姿图优化'},
  {id: 'c12', n: '道', t: '地图', s: '高精地图和车道图；地图匹配；“重地图”和“无图”；在线建图'},
  {id: 'c13', n: '测', t: '轨迹预测', s: '匀速、匀转、跟车道；多种可能；ADE、FDE、minADE、错失率'},
  {id: 'c14', n: '互', t: '学出来的预测', s: '特征和模型；交互；Transformer 预测器；为什么离线指标好、上车不一定好'},
  {p: 3, t: '第三部 · 手 —— 怎样开、开得稳不稳'},
  {v: '卷五 · 规'},
  {id: 'c15', n: '路', t: '路线和行为', s: '车道图上找路线；有限状态机；跟车、让行、停车；时距和安全距离'},
  {id: 'c16', n: '规', t: '运动规划', s: 'A* 回顾；混合 A*；采样和格子规划；Frenet 坐标；代价函数'},
  {id: 'c17', n: '优', t: '优化和速度规划', s: '梯度下降和二次规划的直觉；平滑一条轨迹；S-T 图；舒适度和加加速度'},
  {id: 'c18', n: '控', t: '控制', s: '自行车模型；PID；纯追踪；Stanley；模型预测控制；横向误差'},
  {v: '卷六 · 车'},
  {id: 'c19', n: '仿', t: '闭环仿真和场景', s: '开环和闭环；场景库；加塞、鬼探头、静止车；CARLA 和别的仿真器；在 Windows 笔记本上跑'},
  {id: 'c20', n: '车', t: '车上的计算机', s: 'ROS 2 和中间件；话题、时间戳、录包回放；延迟预算；车规芯片和算力；CAN 总线'},
  {id: 'c21', n: '安', t: '安全和法规', s: '功能安全 ISO 26262；预期功能安全 SOTIF；运行设计域；最小风险策略；分级和各地规定（截至 2026 年 12 月）'},
  {p: 4, t: '第四部 · 学 —— 数据、模型和你'},
  {v: '卷七 · 数'},
  {id: 'c22', n: '数', t: '数据闭环', s: '记录、挖难例、自动标注、按场景切分；公开数据集和许可证；256 GB 硬盘怎样放'},
  {id: 'c23', n: '评', t: '评测', s: '开环和闭环的分歧；PDMS；随机种子和置信区间；别在测试集上调参'},
  {id: 'c24', n: '端', t: '端到端', s: '模仿学习；分布偏移和 DAgger；UniAD、VAD、扩散规划；开环分数高不等于会开'},
  {id: 'c25', n: '世', t: '世界模型', s: '学一个会预测下一刻的模型；用想象来规划；视频生成和占用预测；它能做什么、不能做什么'},
  {id: 'c26', n: '言', t: '语言和 VLA', s: '大模型上车；视觉-语言-动作模型；用语言下指令、解释决策；延迟和幻觉'},
  {v: '卷八 · 人'},
  {id: 'c27', n: '流', t: '用 AI 做自动驾驶项目', s: '让 AI 干活、用数据验收；金标准测试；实验记录；可复现；把主线拆成一个包'},
  {id: 'c28', n: '职', t: '岗位、作品和面试', s: '岗位地图；每个岗位要会什么；作品集；项目怎样写进简历；原创面试题'},
  {id: 'c29', n: '研', t: '论文和选题', s: '读论文的办法；在这些设备上能做的选题：问题、数据、基线、指标、风险'},
  {v: '尾声'},
  {id: 'c30', n: '回', t: '放手之前', s: '把整条主线跑一遍；全书的词（可以搜）；往下学什么'}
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
const GKEY = 'genesis-drive-log';
const TODAY = () => Math.floor((Date.now() - new Date().getTimezoneOffset() * 6e4) / 864e5);
const G = (() => {
  let d = {};
  try { d = JSON.parse(localStorage.getItem(GKEY) || '{}') || {}; } catch (e) { d = {}; }
  ['task', 'quiz', 'claim', 'flag'].forEach(k => { if (!d[k] || typeof d[k] !== 'object' || Array.isArray(d[k])) d[k] = {}; });
  const save = () => { try { localStorage.setItem(GKEY, JSON.stringify(d)); } catch (e) {} refreshAchv(); };
  return {d, save};
})();
$$('.task[data-id]').forEach(t => {
  const id = t.dataset.id, f = document.createElement('div'); f.className = 'tf';
  f.innerHTML = '<button class="btn">我做完了</button><small></small>';
  t.appendChild(f);
  const b = $('button', f), sm = $('small', f);
  const show = () => { const on = !!G.d.task[id]; t.classList.toggle('isdone', on); b.classList.toggle('done', on); b.textContent = on ? '✓ 做完了' : '我做完了'; sm.textContent = on ? '记在这台电脑的浏览器里，再点一下可以取消。' : '真的做完了再点。'; };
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
/* 信不信：AI 交来一个结论
   <div class="claim" data-id="k1">
     <div class="gq" data-a="re"><p class="why">AI 说：……</p><pre>它给的东西（可选）</pre><p class="ex">讲解</p></div>
   </div>
   data-a 是 yes（可以信）、re（先自己复现一遍）或 no（别信，有明显的毛病） */
$$('.claim[data-id]').forEach(box => {
  const id = box.dataset.id, qs = $$('.gq', box);
  box.insertAdjacentHTML('afterbegin', '<div class="gh">信不信？AI 交来一个结论<span></span></div>');
  const sc = $('.gh span', box);
  const res = G.d.claim[id] || {};
  const upd = () => { const n = Object.keys(res).length, r = Object.values(res).filter(Boolean).length; sc.textContent = n ? r + ' / ' + qs.length + ' 判对' : qs.length + ' 条'; };
  qs.forEach((q, i) => {
    const ex = $('.ex', q);
    const gb = document.createElement('div'); gb.className = 'gb';
    gb.innerHTML = '<button data-v="yes">信</button><button data-v="re">先复现一遍</button><button data-v="no">不信</button>';
    q.insertBefore(gb, ex);
    gb.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b || q.classList.contains('shown')) return;
      const ok = b.dataset.v === q.dataset.a;
      b.classList.add(ok ? 'right' : 'wrong');
      if (!ok) $('[data-v="' + q.dataset.a + '"]', gb).classList.add('right');
      q.classList.add('shown');
      res[i] = ok; G.d.claim[id] = res; G.save(); upd();
    });
  });
  upd();
});
function refreshAchv(){
  $$('.achv').forEach(box => {
    const tk = $$('.task[data-id]'), qz = $$('.pass[data-id]'), gt = $$('.claim[data-id] .gq');
    const gOk = Object.values(G.d.claim).reduce((s, r) => s + Object.values(r).filter(Boolean).length, 0);
    const mOk = Object.keys(G.d.flag).filter(x => /^m\d+$/.test(x)).length;
    box.innerHTML = '<div><b>' + tk.filter(t => G.d.task[t.dataset.id]).length + ' / ' + tk.length + '</b>这一部做完的任务</div>' +
      '<div><b>' + qz.filter(q => G.d.quiz[q.dataset.id]).length + ' / ' + qz.length + '</b>这一部过的关</div>' +
      '<div><b>' + gt.length + '</b>这一部的“信不信”</div>' +
      '<div><b>' + gOk + '</b>全书判对的结论</div>' +
      '<div><b>' + mOk + ' / ' + MAIN_N + '</b>主线做到的步数</div>';
  });
  $$('.main[data-step]').forEach(b => b._show && b._show());
  const k = $('#kitFig'); if (k && k._show) k._show();
}
refreshAchv();
