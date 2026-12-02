/* ---------- 主线：岛语和它的编译器，一章一步 ----------
   每章末尾的 <div class="main" data-step="N"> 由 _build/lang/main/boxes.py 插入；
   分步代码由 _build/lang/main/make.py 生成到 lang/main/：sNN.py（第 0—N 步的完整文件）、dNN.py（第 N 步新写的）、oNN.txt（运行结果）。
   “做好了”记在系列共用的 genesis-layer-log 里：G.d.flag['lang-mN']。 */
const MAIN_N = 28;
const MAIN_PART = ['翻译官的工作台', '手写词法分析器', '正则生成词法分析器', '文法和推导', 'LL(1) 分析表', 'LR 分析表', '语法树',
  '符号表', '类型检查', '类型推断', '语法制导翻译', '树遍历解释器', '闭包', '字节码虚拟机',
  '三地址码', '控制流和回填', '栈帧', '生成小芯汇编', '垃圾回收', '基本块和窥孔', '数据流分析',
  '全局优化', '静态单赋值', '寄存器分配', '指令调度', '即时编译', '自举', '方格岛'];
const MAIN_SKIP = [];                 // 小学生可以先跳过的章（写到时再填）
const MAIN_ADULT = [2, 4, 5];         // 第一层要大人陪着多一点的章
const MAIN_RAMP = [];                 // 第二层开头有“入门版”的章（这本书没有）
const mainDone = n => !!G.d.flag['lang-m' + n];
const mPad = n => (n < 10 ? '0' : '') + n;
function mainBar(me){ let h = ''; for (let i = 0; i < MAIN_N; i++) h += '<i class="' + (mainDone(i) ? 'on' : '') + (i === me ? ' me' : '') + '" title="第 ' + i + ' 步 · ' + MAIN_PART[i] + '"></i>'; return h; }
function mEsc(s){ return s.replace(/&/g, '&amp;').replace(/</g, '&lt;'); }
$$('.main[data-step]').forEach(box => {
  const n = +box.dataset.step;
  const done = () => Object.keys(G.d.flag).filter(k => /^lang-m\d+$/.test(k)).length;
  $('.mh', box).insertAdjacentHTML('beforeend', '<small>第 ' + n + ' / ' + (MAIN_N - 1) + ' 步</small>');
  const f = document.createElement('div'); f.className = 'mf';
  f.innerHTML = '<button class="btn" data-v="d">这一步的新代码</button><button class="btn" data-v="o">应该看到</button>' +
    '<a class="btn" href="main/s' + mPad(n) + '.py" download="dao_s' + mPad(n) + '.py">到这一步的完整文件</a>' +
    '<button class="btn" data-x="done"></button><span class="mbar"></span><span class="mcnt"></span>';
  box.appendChild(f);
  const view = document.createElement('div'); view.className = 'mview'; view.hidden = true; box.appendChild(view);
  const b = $('[data-x="done"]', f);
  const show = () => { const on = mainDone(n); b.textContent = on ? '✓ 做好了' : '我做好了'; b.classList.toggle('done', on); $('.mbar', f).innerHTML = mainBar(n); $('.mcnt', f).textContent = '已做 ' + done() + ' / ' + MAIN_N; };
  box._show = show;
  b.addEventListener('click', () => { const k = 'lang-m' + n; if (G.d.flag[k]) delete G.d.flag[k]; else G.d.flag[k] = TODAY(); G.save(); });
  let cur = '';
  $$('[data-v]', f).forEach(btn => btn.addEventListener('click', () => {
    const v = btn.dataset.v;
    if (cur === v) { view.hidden = true; cur = ''; return; }
    cur = v; view.hidden = false; view.innerHTML = '<p class="dim" style="font-size:13px">读取中……</p>';
    const url = 'main/' + (v === 'd' ? 'd' : 'o') + mPad(n) + (v === 'd' ? '.py' : '.txt');
    fetch(url).then(r => { if (!r.ok) throw 0; return r.text(); }).then(t => {
      view.innerHTML = '<pre class="' + (v === 'd' ? 'code' : 'out') + '" data-k="' + (v === 'd' ? 'dao.py · 第 ' + n + ' 步新加的' : '运行 dao_s' + mPad(n) + '.py') + '">' + mEsc(t) + '</pre>';
      const pre = $('pre', view);
      if (v === 'd') { const c = document.createElement('button'); c.className = 'cp'; c.type = 'button'; c.textContent = '复制'; c.addEventListener('click', () => { (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(() => { c.textContent = '已复制'; setTimeout(() => c.textContent = '复制', 1200); }, () => { c.textContent = '请手动选中'; }); }); pre.appendChild(c); }
    }).catch(() => { view.innerHTML = '<p class="dim" style="font-size:14px">读不到这个文件（直接双击打开网页时会这样）。可以点“到这一步的完整文件”下载，或者去 <code>lang/main/</code> 文件夹里找。</p>'; });
  }));
  show();
});
/* 封面：方格岛的功能表 */
dev('#kitFig', box => {
  const rows = [[0, 6, '第一部 · 读'], [7, 13, '第二部 · 懂'], [14, 20, '第三部 · 写'], [21, 27, '第四部 · 快']];
  const draw = () => {
    let h = '';
    rows.forEach(r => { h += '<div class="kh">' + r[2] + '</div>'; for (let i = r[0]; i <= r[1]; i++) h += chapPage['c' + i] > READY ? '<a class="soon" style="opacity:.5"><b>第 ' + i + ' 步</b>' + MAIN_PART[i] + '</a>' : '<a href="' + href('c' + i) + '" class="' + (mainDone(i) ? 'on' : '') + '"><b>第 ' + i + ' 步</b>' + MAIN_PART[i] + '</a>'; });
    box.innerHTML = h;
    const say = $('#kitSay'); if (say) { const k = Object.keys(G.d.flag).filter(x => /^lang-m\d+$/.test(x)).length; say.textContent = k ? '已经做好 ' + k + ' / ' + MAIN_N + ' 步。' + (k === MAIN_N ? '岛语的编译器写好了：方格岛用岛语重写，在小芯上跑起来了！' : '') : '还没开始。从第零章末尾的“主线 · 第 0 步”开始。灰色的格子还在写。'; }
  };
  box._show = draw; draw();
});
/* 封面：读法里的章节小签 */
$$('.chips[data-route]').forEach(box => {
  const kind = box.dataset.route;
  box.innerHTML = chapList.map(x => {
    const n = +x.id.slice(1);
    let cls = 'k1', tag = '';
    if (kind === 'kid') { if (MAIN_SKIP.includes(n)) { cls = 'ks'; tag = ' · 先跳过'; } else if (MAIN_ADULT.includes(n)) { cls = 'ko'; tag = ' · 大人陪着'; } }
    if (kind === 'uni') { if (MAIN_RAMP.includes(n)) { cls = 'ko'; tag = ' · 先读入门版'; } else cls = ''; }
    return '<a class="' + cls + '" href="' + href(x.id) + '">' + n + ' ' + x.t + tag + '</a>';
  }).join('');
});
{ const _ra = refreshAchv; refreshAchv = function(){ _ra(); $$('.main[data-step]').forEach(b => b._show && b._show()); const k = $('#kitFig'); if (k && k._show) k._show(); }; }
