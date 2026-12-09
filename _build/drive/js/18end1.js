/* ---------- 部末：术语表（各部往 GLOSS 里加，尾声列出全书） ---------- */
const GLOSS = [
  // [中文, 英文或缩写, 一句话解释, 章]
  ['感知', 'perception', '从传感器数据里认出周围有什么', 'c0'], ['定位', 'localization', '知道自己在地图的哪里', 'c0'], ['预测', 'prediction', '估计别的交通参与者未来几秒去哪', 'c0'],
  ['规划', 'planning', '决定自己未来几秒的路线和速度', 'c0'], ['控制', 'control', '把轨迹变成方向盘、油门、刹车', 'c0'], ['运行设计域', 'ODD', '系统被设计成能工作的条件范围', 'c0'],
  ['驾驶自动化分级', 'SAE J3016 / GB/T 40429', '0 到 5 级，看谁操作、谁盯路、谁兜底', 'c0'], ['最小风险策略', 'minimal risk maneuver', '出状况时系统自己把车安全停下', 'c0'],
  ['端到端', 'end-to-end', '一个网络从传感器直接学到轨迹', 'c0'], ['领航辅助', 'NOA', '按导航自动跟车、变道、过路口的 L2 功能', 'c0'], ['自车', 'ego vehicle', '我们自己这辆车', 'c0'],
  ['视觉-语言-动作模型', 'VLA', '能看图、懂语言、输出动作的大模型', 'c0'], ['三分法则', 'rule of three', '零次失败、n 次试验，失败率 95% 上限约 3/n', 'c0'],
  ['坐标系', 'frame', '“从哪儿看、朝哪儿算前”的约定', 'c1'], ['位姿', 'pose', '位置加朝向', 'c1'], ['旋转矩阵', 'rotation matrix', '3×3，逆等于转置', 'c1'],
  ['齐次变换', 'homogeneous transform', '把旋转和平移放进一个 4×4 矩阵', 'c1'], ['四元数', 'quaternion', '四个数表示旋转，注意 wxyz 和 xyzw', 'c1'], ['欧拉角', 'Euler angles / roll pitch yaw', '绕三个轴各转多少，顺序要说清', 'c1'],
  ['外参', 'extrinsics', '传感器相对车身的位姿', 'c1'], ['坐标系树', 'tf tree / tf2', '坐标系之间关系组成的树', 'c1'], ['万向节锁', 'gimbal lock', '欧拉角在某些角度丢掉一个自由度', 'c1'], ['李群', 'Lie group / SO(3) / SE(3)', '旋转和刚体变换组成的集合，优化位姿要用', 'c1'],
  ['针孔模型', 'pinhole model', '把相机当成小孔来算投影', 'c2'], ['内参', 'intrinsics', 'fx、fy、cx、cy 和畸变', 'c2'], ['主点', 'principal point', '光轴穿过的像素', 'c2'], ['畸变', 'distortion', '镜头把直线拍弯', 'c2'],
  ['标定', 'calibration', '用已知图案量出传感器的参数', 'c2'], ['重投影误差', 'reprojection error', '按参数重新投影的点和观测差多少像素', 'c2'], ['投影矩阵', 'projection matrix / DLT', 'K[R|t]，11 个自由度；DLT 用线性方程解它', 'c2'],
  ['视差', 'disparity', '双目里同一点在左右图上的横向偏移', 'c2'], ['视场角', 'FOV', '相机能看到的角度范围', 'c2'], ['卷帘快门', 'rolling shutter', '照片逐行曝光，运动时会拍歪', 'c2'], ['高动态范围', 'HDR', '同时看清很亮和很暗的地方', 'c2'],
  ['激光雷达', 'LiDAR', '用激光测距的传感器', 'c3'], ['飞行时间', 'ToF / dToF', '靠往返时间测距离', 'c3'], ['点云', 'point cloud', '一堆带 xyz、强度、线号、时间的三维点', 'c3'], ['线数', 'channels / beams', '激光雷达竖直方向有几束激光', 'c3'],
  ['随机抽样一致', 'RANSAC', '反复随机挑点、数内点来拟合模型', 'c3'], ['内点', 'inlier', '符合模型的点；反之是外点 outlier', 'c3'], ['毫米波雷达', 'radar', '用毫米波测距离和径向速度', 'c3'],
  ['多普勒效应', 'Doppler', '物体靠近时回波频率变高', 'c3'], ['径向速度', 'radial velocity', '沿视线方向的速度分量', 'c3'], ['调频连续波', 'FMCW', '发射频率一直变化、靠频率差测距', 'c3'], ['4D 成像雷达', '4D imaging radar', '多了高度、角分辨率更高的毫米波雷达', 'c3'],
  ['外参标定', 'extrinsic calibration', '求传感器之间或到车身的位姿', 'c4'], ['Kabsch 算法', 'Kabsch / Umeyama', '用一次 SVD 求两组点之间的旋转和平移', 'c4'], ['时间戳', 'timestamp', '测量真正发生的时刻', 'c4'],
  ['时间同步', 'time synchronization', '让所有设备用同一个钟', 'c4'], ['精确时间协议', 'PTP / IEEE 1588', '在网络上把钟对到微秒级', 'c4'], ['秒脉冲', 'PPS', '卫星接收机每秒一次的精确脉冲', 'c4'],
  ['球面线性插值', 'slerp', '两个旋转之间的插值', 'c4'], ['运动畸变', 'motion distortion / deskew', '一圈里车在动导致的点云变形；去畸变', 'c4'], ['手眼标定', 'hand-eye calibration', '用两个传感器各自的运动解外参，AX = XB', 'c4'], ['在线标定', 'online calibration', '车开的时候持续检查和修正外参', 'c4'],
  ['框', 'bounding box', '中心、尺寸、朝向描述的长方体', 'c5'], ['交并比', 'IoU', '重叠面积除以合并面积', 'c5'], ['真阳性', 'TP / FP / FN', '找对 / 误检 / 漏检', 'c5'], ['精确率', 'precision', '报出来的里面对的比例', 'c5'],
  ['召回率', 'recall', '真的里面找到的比例', 'c5'], ['平均精度', 'AP / mAP', 'PR 曲线下的面积；各类平均是 mAP', 'c5'], ['nuScenes 检测分', 'NDS', 'mAP 和五项真阳性误差的加权', 'c5'], ['基线', 'baseline', '拿来比较的简单方法', 'c5'],
  ['非极大值抑制', 'NMS', '删掉重复的框，只留分数最高的', 'c5'], ['先验', 'prior', '事先知道的知识，比如车大约多大', 'c5'], ['不算数', 'DontCare / ignore', '评分时排除的真值', 'c5'], ['L 形拟合', 'L-shape fitting', '从只看见两面的点里拟合旋转框', 'c5'],
  ['占用栅格', 'occupancy grid', '每格记有没有东西的格子地图', 'c6'], ['对数几率', 'log-odds', 'ln(p/(1−p))，更新时直接相加', 'c6'], ['逆传感器模型', 'inverse sensor model', '从一次测量推每一格的状态', 'c6'],
  ['鸟瞰图', 'BEV', '俯视的格子表示', 'c6'], ['体素', 'voxel', '三维的小方格', 'c6'], ['三维占用', 'occupancy network', '每个体素是否被占、被什么占', 'c6'],
  ['神经网络', 'neural network', '一层层可调参数组成的函数', 'c7'], ['损失', 'loss', '输出和正确答案差多少', 'c7'], ['梯度下降', 'gradient descent', '沿着让损失变小的方向挪参数', 'c7'], ['反向传播', 'backpropagation', '用链式法则从后往前算梯度', 'c7'],
  ['过拟合', 'overfitting', '背下了训练数据，没学会规律', 'c7'], ['验证集', 'validation set', '用来做选择；测试集只看一次', 'c7'], ['热力图', 'heatmap', '每格一个“像不像目标”的分数', 'c7'], ['轮', 'epoch', '把训练数据完整过一遍', 'c7'],
  ['难例挖掘', 'hard negative mining', '专挑容易认错的负样本训练', 'c7'], ['焦点损失', 'focal loss', '降低简单样本的权重', 'c7'], ['苹果显卡加速', 'MPS', 'PyTorch 在 Apple 芯片上用显卡算的后端', 'c7'], ['Adam', 'Adam', '自动调步长的梯度下降', 'c7']
];
function glossBox(box, parts){
  const inp = $('input', box), list = $('.gl', box), cnt = $('.gln', box);
  const items = GLOSS.filter(g => !parts || parts.includes(chapPage[g[3]]));
  const draw = () => {
    const q = inp.value.trim().toLowerCase();
    const hit = items.filter(g => !q || (g[0] + ' ' + g[1] + ' ' + g[2]).toLowerCase().includes(q));
    list.innerHTML = hit.map(g => '<div class="w"><b>' + g[0] + '</b><i>' + esc(g[1]) + '</i>' + g[2] + (chapPage[g[3]] > READY ? '' : '<a href="' + href(g[3]) + '">第 ' + g[3].slice(1) + ' 章</a>') + '</div>').join('') || '<div class="dim" style="font-size:14px">没有找到。换个说法试试。</div>';
    cnt.textContent = hit.length + ' / ' + items.length + ' 个词';
  };
  inp.addEventListener('input', draw); draw();
}
dev('#gloss1', box => glossBox(box, [1]));
