/* ---------- 第零章：分级、流水线 ---------- */
dev('#levelFig', fig => {
  const H = '人', S = '系统';
  const L = [
    {n: 'L0', t: '应急辅助', r: [H, H, H, '—'], e: '系统只报警或在紧急时短暂介入，比如碰撞预警、自动紧急刹车。开车的完全是人。'},
    {n: 'L1', t: '部分驾驶辅助', r: ['人 + 系统（只管一个方向）', H, H, '有限'], e: '系统管转向或者加减速其中一样，比如自适应巡航（只管加减速）或者车道居中（只管转向）。'},
    {n: 'L2', t: '组合驾驶辅助', r: ['系统（两个方向都管）', H, H, '有限'], e: '系统同时管转向和加减速，但人必须一直盯着路、随时接管。市面上的“辅助驾驶”“领航辅助”都在这一级。'},
    {n: 'L3', t: '有条件自动驾驶', r: [S, S, '人（系统请求时接管）', '有限'], e: '在运行设计域里，系统负责开车和盯路；系统请求接管时，人要在规定时间内接过去。'},
    {n: 'L4', t: '高度自动驾驶', r: [S, S, S, '有限'], e: '在运行设计域里，系统连兜底也自己做：出了状况自己靠边停下（最小风险策略），不需要人接管。Robotaxi 属于这一级。'},
    {n: 'L5', t: '完全自动驾驶', r: [S, S, S, '不限'], e: '在任何人能开的条件下都能开。目前没有人做到。'}
  ];
  const cols = ['转向和加减速', '盯着路（监视环境）', '出状况谁兜底', '能在哪儿用'];
  let cur = 2;
  const draw = () => {
    const x = L[cur];
    $('.lvt', fig).innerHTML = '<tr><th>' + x.n + ' · ' + x.t + '</th><th>归谁</th></tr>' + cols.map((c, i) => '<tr><td>' + c + '</td><td' + (x.r[i].indexOf('系统') === 0 ? ' style="color:var(--ter);font-weight:700"' : '') + '>' + x.r[i] + '</td></tr>').join('');
    $('.lvs', fig).textContent = x.e;
  };
  btnRow($('.lv', fig), L.map(x => x.n), cur, i => { cur = i; draw(); });
  draw();
  const Q = [
    ['高速上开着自适应巡航，车自己跟着前车加减速，方向盘你自己打。', 1, '只管加减速一个方向，L1。'],
    ['城市领航辅助开着，车自己过路口、变道，但仪表盘要求你双手扶方向盘、眼睛看路。', 2, '要求人一直盯着路，就是 L2，不管功能多多。'],
    ['在批准的一段快速路上开启后，你可以不看路；系统提示接管时，你有几秒钟时间接过方向盘。', 3, '系统盯路、人接管兜底，L3。'],
    ['城区里的无人出租车，主驾驶座上没有人；遇到故障它自己打双闪靠边停。', 4, '系统自己兜底，并且只在它的运营区域里，L4。'],
    ['前方突然有人横穿，车自己猛踩一脚刹车，平时什么都不管。', 0, '只在紧急时短暂介入，L0（应急辅助）。']
  ];
  const box = $('.lvq', fig);
  box.innerHTML = Q.map((q, i) => '<div style="margin:6px 0"><p style="margin:0 0 4px;font-size:14.5px">' + (i + 1) + '. ' + q[0] + '</p><div class="btns" data-q="' + i + '">' + L.map((x, k) => '<button class="btn" data-k="' + k + '">' + x.n + '</button>').join('') + '</div><p class="say" data-e="' + i + '"></p></div>').join('');
  box.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    const row = b.parentNode, i = +row.dataset.q, k = +b.dataset.k, ok = k === Q[i][1];
    $$('button', row).forEach(x => x.classList.toggle('on', x === b));
    $('[data-e="' + i + '"]', box).textContent = (ok ? '对。' : '不对，应该是 ' + L[Q[i][1]].n + '。') + Q[i][2];
  });
});

dev('#pipeFig', fig => {
  const M = {
    sensor: ['传感器', '相机、激光雷达、毫米波雷达、GNSS、IMU、轮速', '吐出：图像、点云、雷达目标、位置和加速度，每样都带时间戳', 'c2'],
    perc: ['感知', '吃进：原始传感器数据', '吐出：每个物体的类别、三维框、速度；车道线；红绿灯', 'c5'],
    track: ['跟踪', '吃进：每一帧的框', '吐出：带编号的轨迹（同一辆车在每一帧里是同一个编号）', 'c9'],
    loc: ['定位与地图', '吃进：GNSS、IMU、轮速、点云，加上地图', '吐出：自车在地图上的位姿（位置 + 朝向），在哪条车道', 'c10'],
    pred: ['预测', '吃进：轨迹、地图', '吐出：每个物体未来几秒的几条可能轨迹，各有多大概率', 'c13'],
    plan: ['规划', '吃进：自车位姿、地图路线、别人的预测', '吐出：自车未来几秒的轨迹（每个时刻在哪、多快）', 'c16'],
    ctrl: ['控制', '吃进：轨迹、自车当前状态', '吐出：方向盘角度、油门、刹车（每秒几十次）', 'c18'],
    e2e: ['端到端网络', '吃进：多个相机的图像（有的也吃点云、导航指令）', '吐出：自车未来几秒的轨迹；中间可能顺带输出框、地图、占用，用来帮着学和查错', 'c24'],
    joint: ['感知预测一体', '吃进：传感器数据', '吐出：物体、地图元素和它们未来的运动，一个网络里一起算', 'c14'],
    vla: ['视觉-语言-动作模型', '吃进：图像、导航指令，甚至一句人话（“前面靠边停”）', '吐出：轨迹，外加一段文字解释“为什么这样开”', 'c26'],
    safe: ['安全层', '吃进：网络给的轨迹 + 感知结果', '吐出：检查过的轨迹；不安全就换成保守的动作（减速、停车）', 'c21']
  };
  const A = [
    ['模块化', ['sensor', 'perc', 'track', 'loc', 'pred', 'plan', 'ctrl'], '每两块之间传的都是人看得懂的东西，可以单独测、单独换。缺点：上游扔掉的信息，下游再也拿不回来；每块各自优化，加起来不一定最好。'],
    ['半端到端', ['sensor', 'joint', 'loc', 'plan', 'ctrl'], '把感知和预测合成一个网络一起学，规划仍然用规则或优化。很多量产系统走过这一步。'],
    ['端到端', ['sensor', 'e2e', 'safe', 'ctrl'], '一个网络从图像直接出轨迹，外面通常还套一层规则写的安全检查。好处是整体朝“开得好”一起学，难处是出错难查、需要大量数据。'],
    ['VLA', ['sensor', 'vla', 'safe', 'ctrl'], '在端到端网络里放进一个大语言模型，让它能听懂指令、用文字解释决策。难处是模型大、延迟高，还可能“一本正经地说错”（第二十六章）。']
  ];
  let a = 0, sel = null;
  const draw = () => {
    const ids = A[a][1];
    $('.boxes', fig).innerHTML = ids.map((id, i) => '<button data-id="' + id + '"' + (id === sel ? ' class="on"' : '') + '><b>' + M[id][0] + '</b><small>' + (i < ids.length - 1 ? '→' : '') + '</small></button>').join('');
    const s = sel && ids.includes(sel) ? M[sel] : null;
    $('.pinfo', fig).innerHTML = s ? '<b>' + s[0] + '</b>：' + s[1] + '。' + s[2] + '。<a data-c="' + s[3] + '" href=".">本书第 ' + s[3].slice(1) + ' 章</a>' : A[a][2];
    $$('.pinfo a[data-c]', fig).forEach(x => { const id = x.dataset.c; if (chapPage[id] > READY) { x.removeAttribute('href'); x.title = '写作中'; } else x.href = href(id); });
  };
  btnRow($('.arch', fig), A.map(x => x[0]), 0, i => { a = i; sel = null; draw(); });
  $('.boxes', fig).addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; sel = sel === b.dataset.id ? null : b.dataset.id; draw(); });
  draw();
});
