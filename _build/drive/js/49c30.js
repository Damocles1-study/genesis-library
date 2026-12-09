/* ---------- 尾声：主线三十一步、全书的词 ---------- */
GLOSS.push(
  ['数据闭环', 'data loop / data flywheel', '收集、标注、训练、发布、再收集', 'c22'], ['触发条件', 'trigger', '车上判断“这一段值得留”的信号', 'c22'], ['影子模式', 'shadow mode', '只算不开，和实际开车的版本比', 'c22'], ['难例', 'hard case', '模型容易错的样本', 'c22'],
  ['自动标注', 'auto-labeling', '离线用更多信息算出训练用的答案', 'c22'], ['数据泄漏', 'data leakage', '测试信息混进训练，分数虚高', 'c22'], ['平衡准确率', 'balanced accuracy', '两类各自的准确率取平均', 'c22'], ['长尾', 'long tail', '无数种各自罕见、加起来不罕见的情况', 'c22'], ['主动学习', 'active learning', '让模型挑它最没把握的样本去标', 'c22'],
  ['PDM 分数', 'PDMS', 'NAVSIM 的规划综合分数', 'c23'], ['前进', 'ego progress', '走了多远，防止“停着最安全”', 'c23'], ['置信区间', 'confidence interval', '结果可能晃到哪儿', 'c23'], ['自助法', 'bootstrap', '有放回重抽，看平均怎样晃', 'c23'], ['配对比较', 'paired comparison', '同一批样本上逐个相减', 'c23'],
  ['验证集', 'validation set', '挑超参数用的', 'c23'], ['测试集', 'test set', '最后只考一次', 'c23'], ['多重比较', 'multiple comparisons', '试得多，总有一个碰巧显著', 'c23'], ['非反应式仿真', 'non-reactive simulation', '别人按录像走、不理你', 'c23'],
  ['端到端', 'end-to-end', '从传感器一路学到轨迹或控制', 'c24'], ['模仿学习', 'imitation learning', '从专家示范里学', 'c24'], ['行为克隆', 'behavior cloning', '把示范当监督学习', 'c24'], ['分布偏移', 'distribution shift', '用的时候遇到的和训练时见过的不一样', 'c24'], ['复合误差', 'compounding error', '一步错引出下一步更错', 'c24'],
  ['DAgger', 'DAgger', '学生开、专家补标注、聚合再学', 'c24'], ['特权专家', 'privileged expert', '仿真里能看到真实状态的专家', 'c24'], ['扩散模型', 'diffusion model', '一步步去噪生成样本', 'c24'], ['辅助任务', 'auxiliary task', '为了帮主任务一起学的任务', 'c24'],
  ['世界模型', 'world model', '预测“做了这个动作以后世界会怎样”', 'c25'], ['多步预测', 'rollout', '把预测接着喂回去，一步步往前推', 'c25'], ['随机射击', 'random shooting', '在模型里试很多动作序列，挑最好的', 'c25'], ['模型利用', 'model exploitation', '规划器钻进模型错得乐观的地方', 'c25'],
  ['集成', 'ensemble', '几个模型一起，分歧代表不确定', 'c25'], ['占用预测', 'occupancy forecasting', '预测未来哪些格子会被占', 'c25'], ['隐空间', 'latent space', '网络内部的一组数', 'c25'], ['基于模型的强化学习', 'model-based RL', '在学出来的模型里试错', 'c25'],
  ['大语言模型', 'LLM', '读过海量文字、会接着写的模型', 'c26'], ['视觉-语言模型', 'VLM', '能看图、能回答的模型', 'c26'], ['视觉-语言-动作模型', 'VLA', '再接上动作输出', 'c26'], ['词元', 'token', '模型一次输出的一小块文字', 'c26'], ['幻觉', 'hallucination', '自信地说错', 'c26'],
  ['结构化输出', 'structured output', '按约定格式输出，便于核对', 'c26'], ['快慢两套', 'dual system', '慢的想意图，快的兜底', 'c26'], ['思维链', 'chain of thought', '先写出推理过程再给答案', 'c26'], ['可解释性', 'interpretability', '说得清为什么这样做', 'c26'],
  ['金标准测试', 'golden test', '关键结果不许悄悄变', 'c27'], ['可复现', 'reproducible', '同样的东西再跑一次结果一样', 'c27'], ['实验记录', 'experiment log', '每次实验的参数、结果、版本', 'c27'], ['随机种子', 'random seed', '让随机数可重复', 'c27'], ['代码指纹', 'code hash', '代码的散列，或者 git 提交号', 'c27'],
  ['性质测试', 'property-based test', '随机输入下检查必须成立的性质', 'c27'], ['持续集成', 'CI', '每次提交自动跑测试', 'c27'],
  ['作品集', 'portfolio', '能让人几分钟看懂的项目展示', 'c28'], ['基线', 'baseline', '最简单的对照方法', 'c28'], ['失败案例分析', 'failure analysis', '把错的样本拿出来逐个看', 'c28'], ['项目深挖', 'deep dive', '面试里对一个项目连续追问', 'c28'], ['上下游', 'upstream / downstream', '你的输入从哪来、输出给谁', 'c28'],
  ['三遍法', 'three-pass reading', '读论文分三遍，一遍比一遍深', 'c29'], ['消融实验', 'ablation study', '去掉一个部件，看结果变多少', 'c29'], ['假设', 'hypothesis', '事先写下、可以被数据否定的猜测', 'c29'], ['预先登记', 'preregistration', '做实验前写下假设、指标和样本量', 'c29'], ['局限', 'limitations', '结论可能不成立的地方', 'c29']
);
dev('#glossAll', box => glossBox(box, null));
dev('#gloss4', box => glossBox(box, [4]));

const STEP_CH = ['c0', 'c1', 'c2', 'c3', 'c4', 'c5', 'c6', 'c7', 'c8', 'c9', 'c10', 'c11', 'c12', 'c13', 'c14', 'c15', 'c16', 'c17', 'c18', 'c19', 'c20', 'c21', 'c22', 'c23', 'c24', 'c25', 'c26', 'c27', 'c28', 'c29', 'c30'];
const STEP_NM = ['小镇、车和人', '坐标变换', '相机投影和标定', '激光雷达和毫米波', '外参和时间同步', '几何检测和 AP', '占用栅格和俯视图', '学一个检测器', '卡尔曼滤波', '多目标跟踪', '融合定位', 'ICP 和位姿图', '车道图和地图匹配', '规则预测', '学出来的预测',
  '路线、跟车和状态机', '混合 A* 和 Frenet', '平滑和速度规划', '控制和延迟补偿', '闭环场景', '消息总线和 CAN', '安全监控', '数据闭环', '评测', '模仿学习和 DAgger', '世界模型', '语言接口', '金标准和实验记录', '作品集', '一个小研究', '开一圈'];
dev('#tripFig', fig => {
  const box = $('.tripv', fig);
  function draw(){
    const done = STEP_NM.filter((_, i) => G.d.flag['m' + i]).length;
    box.innerHTML = '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:6px">' + STEP_NM.map((n, i) => { const on = !!G.d.flag['m' + i]; return '<a data-c="' + STEP_CH[i] + '" href="." style="display:block;padding:6px 8px;border:1px solid var(--rule);border-radius:6px;text-decoration:none;color:var(--ink);background:' + (on ? 'var(--paper-2)' : 'var(--card)') + ';border-left:4px solid ' + (on ? 'var(--ter)' : (i < 8 ? 'var(--main)' : i < 15 ? 'var(--ter)' : i < 22 ? 'var(--amber,#b07a12)' : 'var(--ink-3)')) + '"><small class="dim">第 ' + i + ' 步' + (on ? ' ✓' : '') + '</small><br>' + n + '</a>'; }).join('') + '</div>';
    $$('a[data-c]', box).forEach(a => { if (chapPage[a.dataset.c] > READY) { a.removeAttribute('href'); a.style.opacity = .5; } else a.href = href(a.dataset.c); });
    $('.say', fig).textContent = '你在这台电脑上标记做完了 ' + done + ' / 31 步。每章末尾的主线框里有“我做完了”。左边的色条：橙 = 第一部，蓝 = 第二部，黄 = 第三部，灰 = 第四部。';
  }
  draw();
});
