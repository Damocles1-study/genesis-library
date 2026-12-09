/* ---------- 主线 minidrive：一章一步 ----------
   每章末尾写 <div class="main" data-step="N"><b class="t">主线 · 第 N 步 · 标题</b><p>……</p></div>，
   这里给它加上页脚：这一步的新代码、应该看到、下载完整文件、我做好了、进度条。
   分步代码由 _build/drive/main/make.py 生成到 drive/main/：sNN.py、dNN.py、oNN.txt。 */
const MAIN_PART = ['小镇', '坐标系树', '针孔相机和标定', '激光雷达和雷达', '外参和时间同步', '聚类检测和 AP', '占用栅格', '学一个检测器',
  '卡尔曼滤波', '多目标跟踪', '融合定位', '扫描匹配和回环', '地图和地图匹配', '轨迹预测基线', '学出来的预测',
  '路线和行为', '运动规划', '速度规划', '控制器', '闭环仿真', '消息总线和录包', '安全监控',
  '数据闭环', '评测台', '模仿学习', '世界模型', '语言指令', '金标准测试', '作品报告', '研究小实验', '全栈'];
const mainDone = n => !!G.d.flag['m' + n];
const mPad = n => (n < 10 ? '0' : '') + n;
function mainBar(me){ let h = ''; for (let i = 0; i < MAIN_N; i++) h += '<i class="' + (mainDone(i) ? 'on' : '') + (i === me ? ' me' : '') + '" title="第 ' + i + ' 步 · ' + MAIN_PART[i] + '"></i>'; return h; }
function mEsc(s){ return s.replace(/&/g, '&amp;').replace(/</g, '&lt;'); }
$$('.main[data-step]').forEach(box => {
  const n = +box.dataset.step;
  const done = () => Object.keys(G.d.flag).filter(k => /^m\d+$/.test(k)).length;
  const f = document.createElement('div'); f.className = 'mf';
  f.innerHTML = '<button class="btn" data-v="d">这一步的新代码</button><button class="btn" data-v="o">应该看到</button>' +
    '<a class="btn" href="main/s' + mPad(n) + '.py" download="minidrive_s' + mPad(n) + '.py">下载到这一步的完整文件</a>' +
    '<button class="btn" data-x="done"></button><span class="mbar"></span><span class="mcnt dim" style="font-size:12.5px"></span>';
  box.appendChild(f);
  const view = document.createElement('div'); view.className = 'mview'; view.hidden = true; box.appendChild(view);
  const b = $('[data-x="done"]', f);
  const show = () => { const on = mainDone(n); b.textContent = on ? '✓ 这一步做好了' : '这一步我做好了'; b.classList.toggle('done', on); $('.mbar', f).innerHTML = mainBar(n); $('.mcnt', f).textContent = '主线 ' + done() + ' / ' + MAIN_N; };
  box._show = show;
  b.addEventListener('click', () => { const k = 'm' + n; if (G.d.flag[k]) delete G.d.flag[k]; else G.d.flag[k] = TODAY(); G.save(); });
  let cur = '';
  $$('[data-v]', f).forEach(btn => btn.addEventListener('click', () => {
    const v = btn.dataset.v;
    if (cur === v) { view.hidden = true; cur = ''; return; }
    cur = v; view.hidden = false; view.innerHTML = '<p class="dim" style="font-size:13px">读取中……</p>';
    const url = 'main/' + (v === 'd' ? 'd' : 'o') + mPad(n) + (v === 'd' ? '.py' : '.txt');
    fetch(url).then(r => { if (!r.ok) throw 0; return r.text(); }).then(t => {
      view.innerHTML = '<pre class="' + (v === 'd' ? 'code' : 'out') + '" data-lab="' + (v === 'd' ? 'minidrive.py · 第 ' + n + ' 步新加的' : 'python3 minidrive_s' + mPad(n) + '.py 的输出') + '">' + mEsc(t) + '</pre>';
      const pre = $('pre', view);
      if (v === 'd') { const c = document.createElement('button'); c.className = 'cp'; c.type = 'button'; c.textContent = '复制'; c.addEventListener('click', () => { (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(() => { c.textContent = '已复制'; setTimeout(() => c.textContent = '复制', 1200); }, () => { c.textContent = '请手动选中'; }); }); pre.appendChild(c); }
    }).catch(() => { view.innerHTML = '<p class="dim" style="font-size:14px">读不到这个文件（直接双击打开网页时会这样）。可以点“下载到这一步的完整文件”，或者去 <code>drive/main/</code> 文件夹里找。</p>'; });
  }));
  show();
});
/* 封面：主线三十一步 */
dev('#kitFig', box => {
  const rows = [[0, 7, '第一部 · 眼'], [8, 14, '第二部 · 知'], [15, 21, '第三部 · 手'], [22, 30, '第四部 · 学']];
  const draw = () => {
    let h = '';
    rows.forEach(r => { h += '<div class="p">' + r[2] + '</div>'; for (let i = r[0]; i <= r[1]; i++) h += chapPage['c' + i] > READY ? '<div style="opacity:.5"><span class="n">第 ' + i + ' 步</span>' + MAIN_PART[i] + '</div>' : '<a href="' + href('c' + i) + '" class="' + (mainDone(i) ? 'on' : '') + '"><span class="n">第 ' + i + ' 步</span>' + MAIN_PART[i] + '</a>'; });
    box.innerHTML = h;
    const say = $('#kitSay'); if (say) { const k = Object.keys(G.d.flag).filter(x => /^m\d+$/.test(x)).length; say.textContent = k ? '已经做好 ' + k + ' / ' + MAIN_N + ' 步。' : '还没开始。从第零章末尾的“主线 · 第 0 步”开始；灰色的还在写。'; }
  };
  box._show = draw; draw();
});
