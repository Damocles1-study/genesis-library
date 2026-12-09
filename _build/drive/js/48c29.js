/* ---------- 第二十九章：选题卡片、种子和消融（数据来自主线第 29 步） ---------- */
const TOPICS = [
  {t: '手机上的融合定位：城市峡谷和隧道里误差怎样长', dev: ['mac', 'phone'], c: ['c10', 'c8'], q: '只用手机的惯导、卫星定位和（可选）计步，能把遮挡区里的定位误差压到多少？误差随遮挡时间怎样增长？', data: '自己用手机录：同一条路线开（坐车）或走十几遍，有遮挡段（隧道、高楼下）；用地图上已知的路线当“真值”的近似', base: '只用卫星定位；卫星加航位推算', m: '平均和最大误差、遮挡 N 秒后的误差曲线、NIS', risk: '真值不准；不同手机传感器差别大；注意安全，不要边开车边操作手机'},
  {t: '用手机深度视频做小场景占用栅格，并量化误差', dev: ['mac', 'phone'], c: ['c6', 'c3'], q: '手机的深度相机加每帧位姿，建出的俯视占用栅格和手量的真实尺寸差多少？距离、光照、材质怎样影响？', data: '有深度相机的手机录的深度视频（例如能导出深度和位姿的应用），在停车场或房间里，用卷尺量几个参照物', base: '单帧栅格；多帧累计不做位姿修正', m: '占用的 IoU、参照物尺寸误差、按距离分组', risk: '手机深度的量程短；位姿漂移；室外强光'},
  {t: '参数化场景库上的规划器评测：触发条件挖掘与样本量', dev: ['mac'], c: ['c19', 'c21', 'c23'], q: '在给定的场景参数空间里，均匀采样、自适应采样、对抗搜索三种办法，找到失败区域边界各要多少次仿真？', data: '本书主线的场景，或 CARLA 里自己写的参数化场景', base: '均匀网格；均匀随机', m: '找到失败区域的仿真次数、边界的准确度、失败率估计的区间宽度', risk: '一维直路太简单，结论能否推广要说清楚'},
  {t: '模仿学习的分布偏移：能不能提前发现学生“开进没学过的地方”', dev: ['gpu'], c: ['c24', 'c22'], q: '用“离训练数据的距离”或集成分歧当信号，能提前多少秒预警学生要出错？据此请专家补标注，比 DAgger 省多少标签？', data: 'CARLA 里规则专家的示范和学生的闭环轨迹', base: '行为克隆；完整 DAgger', m: '闭环撞车率、所需专家标签数、预警的提前量和误报率', risk: 'CARLA 的显存要求；专家本身也会犯错'},
  {t: '世界模型的不确定性和规划：集成能否减少“钻空子”', dev: ['mac'], c: ['c25'], q: '世界模型用集成以后，规划时取悲观的那一个，能否在数据稀少区避免过度贴近？代价是多慢？', data: '本书第 25 步的跟车世界，或更复杂的二维世界', base: '单个模型；写死的物理模型', m: '最小车距分布、撞车率、平均速度、规划用时', risk: '世界太简单；要换几种数据覆盖程度来验证'},
  {t: '开环指标和闭环结果有多相关', dev: ['gpu'], c: ['c19', 'c23', 'c24'], q: '一批规划模型的开环误差、非反应式分数、闭环结果之间的排名相关有多高？哪种开环指标最能预测闭环？', data: 'NAVSIM 或 CARLA 的公开基准，加上自己训练的若干个小模型', base: '只报开环 L2 误差', m: '排名相关系数（带区间）、不一致的典型案例', risk: '要训练多个模型，算力有限；数据要注册和遵守许可'},
  {t: '小检测器在边缘设备上的延迟—精度权衡', dev: ['mac', 'gpu'], c: ['c7', 'c20'], q: '同一个检测器在 Mac 的 GPU（MPS）、笔记本显卡和 CPU 上，量化和不量化，延迟的 99 分位和精度怎样变？', data: 'KITTI 或 nuScenes mini 的一个子集', base: '浮点、批大小 1、CPU', m: '中位数和 99 分位延迟、AP、功耗（能测的话）', risk: '不同框架的算子支持不同；计时要排除第一次的预热'},
  {t: '自然语言指令的结构化解析与安全核对', dev: ['mac'], c: ['c26', 'c27'], q: '本地小语言模型把驾驶指令解析成结构化意图，在刁钻、违法、自相矛盾的指令上能有多可靠？核对层拦住了多少？', data: '自己写的指令集（含对抗样本），按类型标注正确的意图', base: '关键词规则', m: '意图准确率、违法指令放行率（应为 0）、延迟', risk: '指令集的覆盖面；模型许可和大小'},
  {t: '激光雷达和相机外参的在线检查', dev: ['mac', 'gpu'], c: ['c4', 'c2', 'c3'], q: '车开着的时候，能不能从点云投影和图像边缘的对齐程度，及时发现外参被碰歪了几度？', data: '主线的合成数据（可以人为加外参误差），再用公开数据集验证', base: '不检查；固定阈值', m: '能检出的最小角度误差、误报率、检出所需时间', risk: '纹理少的场景；时间同步误差会被误判成外参误差'},
  {t: '轨迹预测的分布外检测', dev: ['gpu'], c: ['c14', 'c13'], q: '预测模型在没见过的城市或交通状况下会变差，能否用模型自己的信号判断“这一次预测别信”？', data: 'Argoverse 2 的子集，按城市切分', base: '不检测；用 minFDE 事后判断', m: '分布外检测的 AUROC、拒绝一部分预测后的错失率', risk: '数据量大；按城市切分要遵守数据集的使用条款'}];
const DEVN = {mac: 'Mac', gpu: 'NVIDIA 笔记本', phone: '手机'};

dev('#topicFig', fig => {
  const box = $('.topv', fig);
  let f = 'all';
  btnRow($('.btns', fig), ['全部', '只要 Mac', '要手机', '要显卡'], 0, i => { f = ['all', 'mac', 'phone', 'gpu'][i]; draw(); });
  function draw(){
    const L = TOPICS.filter(t => f === 'all' || (f === 'mac' ? t.dev.length === 1 && t.dev[0] === 'mac' : t.dev.includes(f)));
    box.innerHTML = L.map(t => '<details style="border:1px solid var(--rule);border-radius:8px;padding:8px 12px;margin:8px 0;background:var(--card)"><summary style="cursor:pointer"><b>' + t.t + '</b> <span class="dim" style="font-size:12.5px">（' + t.dev.map(d => DEVN[d]).join(' + ') + '）</span></summary>'
      + '<p><b>问题</b>：' + t.q + '</p><p><b>数据</b>：' + t.data + '</p><p><b>基线</b>：' + t.base + '</p><p><b>指标</b>：' + t.m + '</p><p><b>风险</b>：' + t.risk + '</p><p><b>先读</b>：' + t.c.map(c => '<a data-c="' + c + '" href=".">' + TOC.find(x => x.id === c).t + '</a>').join('、') + '</p></details>').join('');
    $$('a[data-c]', box).forEach(a => a.href = href(a.dataset.c));
  }
  draw();
});

dev('#seedFig', fig => {
  const svg = $('svg', fig);
  const A = [7.0, 7.0, 6.0, 6.5, 6.0], B = [9.0, 9.5, 8.0, 7.5, 7.5];
  let show = 5;
  function draw(){
    const X = i => 60 + i * 95, Y = v => 180 - v / 12 * 150;
    let h = '<line x1="40" x2="540" y1="180" y2="180" stroke="var(--rule)"/>';
    [0, 4, 8, 12].forEach(v => { h += '<line x1="40" x2="540" y1="' + Y(v) + '" y2="' + Y(v) + '" stroke="var(--rule)" opacity=".5"/>' + txt(34, Y(v) + 4, v + '%', {s: 10, a: 'end', c: 'var(--ink-3)', halo: false}); });
    for (let i = 0; i < show; i++) {
      h += '<rect x="' + X(i) + '" y="' + Y(A[i]) + '" width="32" height="' + (180 - Y(A[i])) + '" fill="var(--ter)"/><rect x="' + (X(i) + 36) + '" y="' + Y(B[i]) + '" width="32" height="' + (180 - Y(B[i])) + '" fill="var(--main)"/>';
      h += txt(X(i) + 34, 198, '种子 ' + i, {s: 11, c: 'var(--ink-3)', halo: false});
    }
    h += '<rect x="60" y="210" width="12" height="12" fill="var(--ter)"/>' + txt(78, 220, '全部特征', {s: 11, a: 'start', halo: false}) + '<rect x="170" y="210" width="12" height="12" fill="var(--main)"/>' + txt(188, 220, '蒙住“停着的车有多远”', {s: 11, a: 'start', halo: false});
    svg.innerHTML = h;
    const ma = A.slice(0, show).reduce((a, b) => a + b) / show, mb = B.slice(0, show).reduce((a, b) => a + b) / show;
    $('.say', fig).textContent = show + ' 个种子：全部特征平均撞车 ' + ma.toFixed(1) + '%，蒙住以后 ' + mb.toFixed(1) + '%。' + (show === 5 ? '五个种子方向一致，可是按场景重抽的 95% 区间是 [0.0, 3.9] 个百分点，碰到了 0；换 200 个鬼探头场景再考，区间 [−0.9, 7.5]。结论：作用如果有，也不大。' : '只看这几个种子，你会怎样写结论？');
  }
  slider('sdN', v => v + ' 个', v => { show = +v; draw(); });
});
