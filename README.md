# 创世书房

**[进入书房](https://damocles1-study.github.io/genesis-library/)** · [计算机系列](https://damocles1-study.github.io/genesis-library/#cs) · [试用终端](https://damocles1-study.github.io/genesis-library/enter/#t4Fig) · [视觉实验室](https://damocles1-study.github.io/genesis-library/labs/vision/) · [下载视觉实验包](https://github.com/Damocles1-study/genesis-library/raw/main/labs/vision/vision-lab.zip)

一间能边读边试的中文网页书房。把加法器停在进位到一半的时刻，拆开一次数据库查询，或者坐到一辆模拟汽车里，看它怎样估计前车的距离。

[![创世书房首页，搜索框、五组书架和八部计算机系列](docs-preview/shelf.jpg)](https://damocles1-study.github.io/genesis-library/)

*书架有 30 个阅读入口。输入「缓存」，可以在不同书中找同一个概念。点顶部的分类，直接去想读的那一架。*

## 从一盏灯，到一台小电脑

读[《芯》的进位接力](https://damocles1-study.github.io/genesis-library/chip/#rippleFig)，选「全是 1 再加 1」。先别把时间拖到最后。刚刚变化的低位、还在等待进位的高位，分别显示了什么？

[![十六位加法器正在逐位传递进位，高位用问号表示结果还没到达](docs-preview/ripple.jpg)](https://damocles1-study.github.io/genesis-library/chip/#rippleFig)

*装置把门电路的延迟变成可拖动的时间。想看算完以后怎样解释结果，继续翻到[算术逻辑单元](https://damocles1-study.github.io/genesis-library/chip/#aluFig)，试一试 30000 加 30000。*

从[《地基》](https://damocles1-study.github.io/genesis-library/base/)开始，计算机系列把同一台玩具电脑和同一个方格岛游戏带过八本书。换一个层次再看，就有了新的问题。游戏里的一样物品如何存进数据库？多名玩家的记录怎样汇总？

[![《表》里的 SQL 查询，选择平均分超过 12 的人，停在分组这一步](docs-preview/group.jpg)](https://damocles1-study.github.io/genesis-library/db/#groupFig)

*[在《表》里拆查询](https://damocles1-study.github.io/genesis-library/db/#groupFig)。点 GROUP BY，观察同色记录怎样聚在一起，再切到 HAVING 看哪些组被留下。*

## 换到命令行，自己查一次

[《回车》](https://damocles1-study.github.io/genesis-library/enter/#t4Fig)第四章先给出一个能动手输入的终端。选「日志里几行 ERROR」，再试着把管道末尾的一段拿掉，看看上一步实际交给下一步什么。

[![回车的管道练习，筛出日志里的 ERROR，再数有多少行](docs-preview/terminal.jpg)](https://damocles1-study.github.io/genesis-library/enter/#t4Fig)

*命令只作用于书里的模拟目录。需要连续练习、故障复现和换题复测，可以再去[栖山](https://damocles1-study.github.io/qishan/#alerts)。*

## 同一辆车，两个距离

[《放手》第八章](https://damocles1-study.github.io/genesis-library/drive/two.html#fuseFig)中，激光读到 10.4 米，雷达读到 9.8 米。把两次测量的标准差设为 0.50 米和 0.30 米，结果会更接近哪一个？

[![激光与雷达两条钟形曲线，以及合成后更窄的黑色曲线](docs-preview/screen.jpg)](https://damocles1-study.github.io/genesis-library/drive/two.html#fuseFig)

*合成读数约 9.96 米。缩小激光的不确定度，保留两次读数，黑色曲线会移动。可以对照[这一章新增的代码](drive/main/d08.py)，或运行包含前置定义的[完整第 8 步](drive/main/s08.py)。*

## 视觉实验室

[![持续反光的三帧合成孔图，检查一个好孔怎样进入复判队列](docs-preview/vision.jpg)](https://damocles1-study.github.io/genesis-library/labs/vision/)

*[三帧补查](https://damocles1-study.github.io/genesis-library/labs/vision/)中，把阈值从 0.25 调到 0.40。新增排队的反光好孔从 34 个减到 0 个，极窄缺口组里放过的坏孔却从 14 个增至 38 个。这里的 576 个孔全部为合成样本。*

[![24 行导出记录，选中第 21 行，查看收紧容差后的差异](docs-preview/model.jpg)](https://damocles1-study.github.io/genesis-library/labs/vision/model.html)

*[复查导出误差](https://damocles1-study.github.io/genesis-library/labs/vision/model.html)。把上限收紧到 0.00001，第 3、21 行越界。下方另一组图片的漏检数并没有跟着变化。浏览器读的是历史数值记录。*

原来两页的地址和[离线包说明](labs/vision/README.md)都保留了。想换一组输入，可以分别打开[微孔测量与复判](https://damocles1-study.github.io/pcb-microvia/)、[车辆检测与导出](https://damocles1-study.github.io/qujing-vision/)和[图像对齐实验](https://damocles1-study.github.io/microsight/)。

## 书架目录

| 书架 | 打开阅读 |
| --- | --- |
| 一层一层 · 计算机学习系列 | [地基](https://damocles1-study.github.io/genesis-library/base/) · [链与树](https://damocles1-study.github.io/genesis-library/tree/) · [芯](https://damocles1-study.github.io/genesis-library/chip/) · [调度](https://damocles1-study.github.io/genesis-library/sched/) · [包](https://damocles1-study.github.io/genesis-library/net/) · [算筹](https://damocles1-study.github.io/genesis-library/math/) · [翻译](https://damocles1-study.github.io/genesis-library/lang/) · [表](https://damocles1-study.github.io/genesis-library/db/) |
| 工具和手艺 | [回车](https://damocles1-study.github.io/genesis-library/enter/) · [放手](https://damocles1-study.github.io/genesis-library/drive/) |
| 给四年级左右的读者 | [小岛工坊](https://damocles1-study.github.io/genesis-library/isle/) · [一块一块](https://damocles1-study.github.io/genesis-library/block/) |
| 历史和社会 | [计算机创世记](https://damocles1-study.github.io/genesis-library/computer/) · [第二次创世](https://damocles1-study.github.io/genesis-library/computer/second.html) · [点石成金](https://damocles1-study.github.io/genesis-library/money/) · [柜台里外](https://damocles1-study.github.io/genesis-library/finance/) · [是，大人](https://damocles1-study.github.io/genesis-library/yes/) · [铁打的营盘](https://damocles1-study.github.io/genesis-library/civil/) · [谁说了算](https://damocles1-study.github.io/genesis-library/power/) · [轮到谁了](https://damocles1-study.github.io/genesis-library/turn/) · [城里城外](https://damocles1-study.github.io/genesis-library/city/) · [上梁](https://damocles1-study.github.io/genesis-library/beam/) · [吃了吗](https://damocles1-study.github.io/genesis-library/eat/) · [苇城书记](https://damocles1-study.github.io/genesis-library/reed/) · [几点了](https://damocles1-study.github.io/genesis-library/time/) |
| 生活和自己 | [值不值](https://damocles1-study.github.io/genesis-library/worth/) · [开张](https://damocles1-study.github.io/genesis-library/open/) · [红与绿](https://damocles1-study.github.io/genesis-library/stock/) · [能不能](https://damocles1-study.github.io/genesis-library/can/) · [回宿舍的路](https://damocles1-study.github.io/genesis-library/walk/) |

书房从[迁入《计算机创世记》和加入《点石成金》](https://github.com/Damocles1-study/genesis-library/commit/3c67520)开始。书变多后，[分卷和目录](https://github.com/Damocles1-study/genesis-library/commit/8289334)需要照顾长文阅读，后来又有了能持续运行的[驾驶实验室](https://damocles1-study.github.io/drive-demo/)。现在[书架数据](_build/shelf.py)和各书的分段源文件分开维护，原始双卷的[独立地址](https://damocles1-study.github.io/computer-genesis/)也能继续使用。

## 从源码打开

```sh
git clone https://github.com/Damocles1-study/genesis-library
cd genesis-library
python3 -m http.server 8080 --bind 127.0.0.1
```

浏览器打开 `http://127.0.0.1:8080/` 即可阅读，不需要先构建。部分书页会请求 Google Fonts，无法加载时使用后备字体。历史题材的虚构情节、资料和争议在各书中分别说明，正文与交互开发有 AI 协助。

要复算上面的例子，在另一个终端进入项目目录。前两条命令只校验书架和分卷。最后一行会在本地执行合成驾驶示例，需要 NumPy。

```sh
python3 -B _build/shelf.py --check
python3 -B _build/build.py --check
python3 -m venv .venv
.venv/bin/python -m pip install numpy
.venv/bin/python drive/main/s08.py
```

[修改一本书](docs/editing.md) · [视觉实验脚本与边界](labs/vision/README.md)
