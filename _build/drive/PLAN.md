# 《放手》写作底稿（给续写的人看，不上网页）

书名：放手 · 自动驾驶，从一辆小车到一个世界模型。目录 `drive/`，网页 index / two / three / four。
网页上的读者说法：写给想入门并动手做自动驾驶的学生和工程师；以一台 Apple 芯片 Mac（16 GB）加一台带 NVIDIA 显卡的 Windows 笔记本为主，手机当传感器，平板当第二屏。
是《回车》的姊妹篇：终端、git、ssh、Python 虚拟环境、AI 命令行助手都在《回车》讲过，这里只一句话加链接（`../enter/…#cN`）。
数学和计算机基础引用书房里别的书：《算筹》（概率 c15–c21、线代 c22–c27）、《链与树》（图搜索 c17–c18、堆 c12）、《调度》、《包》、《芯》，只讲一句加链接。

配色：主色路锥橙 `--main #9a3f14`，对色传感器蓝 `--ter #2c5c82`，琥珀 `--amber`。字体 Noto Serif SC + Noto Sans SC + JetBrains Mono。
本机记录 localStorage：`genesis-drive-log`（task / quiz / claim / flag，主线 `flag.mN`）。

## 每章的样子
`.chead`（`.cap[data-k]` 大字、标题、讲什么、`.kit` 本章用到的设备与工具、时长）→ `.want` 便签“你想……”→ 正文（h3 小节）
→ 装置 `.fig`（大量 SVG/canvas，可拖可调）→ `.math` 从直觉到公式 → `.hw` 在你的设备上（Mac / 拯救者 / iPhone / 平板）
→ `.real` 真事与出处 → `details.deep` 往深处 → `.myth` → `.ai` 让 AI 干活 → `.claim` 信不信（AI 交来一个结论：信 / 先复现 / 不信）
→ `.talk` 面试时怎样讲 → `.task` → `.pass` → `.words`（`data-say`）→ `.main[data-step]` 主线 → `.seal` 两样带走（技术 / 做法）。
部末：这一部的作品（能演示、能写进简历）+ 面试时怎样讲 + 本部术语（可搜）+ 哪些是真的 / 存疑 / 出处。

## 主线 minidrive
一个只用 Python + numpy 的迷你自动驾驶栈，在一个合成的小镇里跑（第四部的学习部分 numpy 自写，另给 PyTorch 版，作者在本机 CPU/MPS 上跑过）。
总稿 `_build/drive/main/minidrive.py`（`#>> N` 分步），`python3 _build/drive/main/make.py --test [步号]` 切出 `drive/main/sNN.py`、`dNN.py`、`oNN.txt` 并逐个运行。
主线框文字在 `_build/drive/main/boxes_data.json`，`boxes.py` 插到各章 `.words` 前。
第 0—7 步第一部，8—14 第二部，15—21 第三部，22—30 第四部。

## 目录（c0—c30）见 js/00core.js 的 TOC

## 核对过的行业事实（2026-12-09 网络搜索，写进书里要带日期和出处）
- 中国 L3：2025-12-15 工信部首批 L3 有条件自动驾驶准入：长安（重庆部分快速路和主干道）、北汽极狐（北京部分高速路段），限定路段、限定主体（新华社 2025-12-16）。
- GB 44721-2026《自动驾驶系统安全要求》（L3、L4），2026-07 发布，2027-07-01 实施（CnEVPost 2026-08-04 等）。有说法称它让此前准入失效，未见官方证实，不写。
- GB 47955-2026《智能网联汽车 组合驾驶辅助系统安全要求》（L2），2026-06-27 批准，2027-01-01 起实施（新申请车型），在产车型 2028-01-01（过渡安排来自二手报道）；分基础单车道、基础多车道、领航（NOA）三类。报道称 2026 年新车组合驾驶辅助渗透率约 70%，NOA 超 30%。
- Robotaxi（二手统计，数字只写约）：Waymo 2026 年 9 月约在 14 个美国都会区收费运营、每周约数十万单，目标年底每周一百万；2026-02 发布 Waymo World Model（基于 DeepMind Genie 3），自称近两亿英里完全自动驾驶里程。萝卜快跑约二十多个城市，2026-04 迪拜无人商业运营。特斯拉 Robotaxi 2026-11 在第八个城市开放，部分无安全员，数据不透明。Zoox 2026-08 在一个城市开始商业运营。
- CARLA：0.9.16（UE4.26，2025-09-16）；0.10.0（UE5.5，2024-12-19）官方建议至少 16 GB 显存，12 GB 以下可能装不下默认地图 Town10；0.9.x 一般 6—8 GB 显存可用。
- ROS 2：Jazzy（2024，LTS 到 2029）；Kilted（2025）；Lyrical Luth 2026-05-22 发布，LTS 到 2031-05，Ubuntu 26.04 一级平台。
- 芯片：NVIDIA DRIVE AGX Orin 254 TOPS；Thor 官方 1000+ INT8 TOPS（2000 FP4 TFLOPS）；地平线征程 6P 官方 560 TOPS（注明是 1/2 稀疏的等效值），HSD 基于它，2025 年底起量产交付。
- 数据集许可：nuScenes CC BY-NC-SA 4.0 + 使用条款（要注册）；Argoverse 2 数据 CC BY-NC-SA 4.0、代码 MIT；Waymo Open Dataset 自有非商业许可（2025-03 版）；KITTI CC BY-NC-SA 3.0（待核）。
- NAVSIM：PDMS = NC × DAC × (5·EP + 5·TTC + 2·C)/12；v2 EPDMS 加 DDC、TLC、LK、HC、EC。
- Alpamayo-R1（NVIDIA，arXiv 2511.00088，CES 2026 称 Alpamayo 1，约 10B 参数推理型 VLA，基于 Cosmos-Reason，开放权重但非商业）。
- ISO/PAS 8800:2024（道路车辆 安全与 AI，2024-12）；UN R171 DCAS（L2，2024-09-22 生效）；UN R157 ALKS（修正案后 130 km/h）。
- iPhone 采集：Sensor Logger（iOS，加速度、陀螺仪、GPS 等，导出 CSV/JSON，部分格式付费）；Record3D（LiDAR 深度视频，导出 EXR+JPG 时 metadata.json 带每帧位姿：四元数 + 位置）。
