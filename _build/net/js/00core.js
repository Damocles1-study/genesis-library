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
const BOOK = 'net';   // 系列共用的本机记录里，id 前缀是 net-
const PFILE = ['index', 'two', 'three', 'four'];
const PAGE = (() => { const m = location.pathname.match(/\/(two|three|four)\.html/); return m ? PFILE.indexOf(m[1]) + 1 : 1; })();
const READY = 2; // 已经写好的部数
const PURL = {}; PFILE.forEach((f, i) => PURL[i + 1] = i ? f + '.html' : './');
const PARTS = [
  {k: '线', s: '网络是什么、编码、带宽、帧、差错检测、可靠传输、抢着说话、以太网和交换机 · 八章'},
  {k: '路', s: 'IP 分组、子网和转发、ARP 和 ICMP、NAT 和 IPv6、三种路由协议 · 七章'},
  {k: '传', s: '端口和 UDP、TCP 的连接、可靠传输、流量控制、拥塞控制、套接字、聊天室 · 七章'},
  {k: '用', s: 'DNS、HTTP、电子邮件、文件传输和 P2P、安全 · 五章 + 尾声'}
];
const CN = ['一', '二', '三', '四'];
const TOC = [
  {p: 1, t: '第一部 · 线 —— 物理层和数据链路层'},
  {v: '序'},
  {id: 'c0', n: '网', t: '网络是什么', s: '寄一封信要经过谁；五层一句话回顾；四种时延和时延带宽积；两台小芯，一根线'},
  {v: '卷一 · 信号'},
  {id: 'c1', n: '码', t: '0 和 1 怎样走过一根线', s: '不归零、曼彻斯特、差分曼彻斯特；调幅、调频、调相；接收方怎样对表'},
  {id: 'c2', n: '速', t: '一根线有多快', s: '带宽和码元；奈奎斯特和香农；双绞线、光纤、无线；中继器和集线器'},
  {v: '卷二 · 链路'},
  {id: 'c3', n: '帧', t: '组帧', s: '一段从哪儿开始、到哪儿结束；字节填充、比特填充、长度字段'},
  {id: 'c4', n: '错', t: '差错检测', s: '奇偶校验、校验和、CRC；检错和纠错；为什么 CRC 几乎抓得住所有错'},
  {id: 'c5', n: '停', t: '可靠传输', s: '停等、回退 N、选择重传；窗口要多大；信道利用率怎样算'},
  {id: 'c6', n: '抢', t: '大家共用一根线', s: '频分、时分、码分；ALOHA、CSMA、CSMA/CD；最短帧长和退避；Wi-Fi 的 CSMA/CA'},
  {id: 'c7', n: '交', t: '以太网和交换机', s: 'MAC 地址和帧格式；集线器和交换机；自学习；冲突域和广播域；VLAN 和生成树'},
  {p: 2, t: '第二部 · 路 —— 网络层'},
  {v: '卷三 · 地址'},
  {id: 'c8', n: '址', t: 'IP 分组', s: '为什么还要一层；IPv4 首部的每一格；TTL；分片和重组'},
  {id: 'c9', n: '分', t: '子网和转发', s: '子网掩码和 CIDR；最长前缀匹配；路由器怎样转发一个分组'},
  {id: 'c10', n: '邻', t: 'ARP、DHCP 和 ICMP', s: 'IP 地址换 MAC 地址；开机要一个地址；ping 和 traceroute 是怎样做的'},
  {id: 'c11', n: '借', t: 'NAT 和 IPv6', s: '一个公网地址给一家人用；端口转换；IPv6 的首部和过渡'},
  {v: '卷四 · 路由'},
  {id: 'c12', n: '距', t: '距离向量和 RIP', s: '只听邻居的；贝尔曼-福特；坏消息传得慢；水平分割'},
  {id: 'c13', n: '图', t: '链路状态和 OSPF', s: '每人一张全图；泛洪；迪杰斯特拉；区域'},
  {id: 'c14', n: '域', t: '自治系统和 BGP', s: '网络的网络；路径向量和策略；路由器里面长什么样；组播'},
  {p: 3, t: '第三部 · 传 —— 传输层'},
  {v: '卷五 · 端口'},
  {id: 'c15', n: '口', t: '端口和 UDP', s: '一台机器上好几个程序；复用和分用；套接字；UDP 首部和校验和'},
  {id: 'c16', n: '握', t: 'TCP 的连接', s: 'TCP 首部；三次握手；四次挥手；状态机和 TIME_WAIT'},
  {v: '卷六 · 可靠'},
  {id: 'c17', n: '靠', t: 'TCP 的可靠传输', s: '序号和确认；累积确认；超时重传和 RTT 估计；快重传'},
  {id: 'c18', n: '流', t: '流量控制', s: '接收窗口；零窗口和探测；糊涂窗口综合征'},
  {id: 'c19', n: '堵', t: '拥塞控制', s: '慢开始、拥塞避免、快重传和快恢复；408 大题；CUBIC 和 BBR'},
  {v: '卷七 · 编程'},
  {id: 'c20', n: '套', t: '套接字编程', s: 'Python 和 C 的 socket；客户端和服务器；在 Mac 上用 nc 和 curl'},
  {id: 'c21', n: '聊', t: '聊天室', s: '好几个客户一起连；select；自己定一个应用层协议'},
  {p: 4, t: '第四部 · 用 —— 应用层'},
  {v: '卷八 · 应用'},
  {id: 'c22', n: '名', t: 'DNS', s: '名字的层次；递归和迭代；缓存；记录的种类'},
  {id: 'c23', n: '页', t: 'HTTP 和万维网', s: 'URL；请求和响应；状态码；持久连接和 Cookie；写一个小 Web 服务器'},
  {id: 'c24', n: '信', t: '电子邮件', s: 'SMTP、POP3、IMAP；信封和信纸；MIME'},
  {id: 'c25', n: '传', t: '文件传输和 P2P', s: 'FTP 的两条连接；客户端服务器和对等；BitTorrent 分块'},
  {id: 'c26', n: '密', t: '安全', s: '对称加密和公钥；TLS 握手；证书；中间人'},
  {v: '尾声'},
  {id: 'c27', n: '回', t: '方格岛联机', s: '两个人一起玩方格岛；全书地图；408 计算机网络清单；往下读什么'}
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

/* 章首的课程标签：组成 系统 网络 结构 数学 物理 */
const COURSES = [['组成', '计算机组成'], ['系统', '操作系统'], ['网络', '计算机网络'], ['结构', '数据结构'], ['数学', '数学'], ['物理', '物理和电']];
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
