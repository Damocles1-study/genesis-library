# 怎样修改网页书

[回到书架](https://damocles1-study.github.io/genesis-library/) · [阅读入口和本地运行](../README.md)

下文命令从仓库根目录执行。先在独立副本里改分段源文件，按书构建，再检查生成页的差异。跨分卷共享脚本时，应重建这本书的所有部分，避免较早的分卷保留旧逻辑。

```sh
python3 -B _build/shelf.py --check
python3 -B _build/build.py --check
```

两个命令都只比对现有页面。前者核对目录文件与链接，后者重新拼接各分卷并比对字节。去掉 `--check` 会重新写入生成页。

## 维护笔记

书架首页 `index.html` 是 `python3 _build/shelf.py` 生成的（数据在脚本里的 `BOOKS`）。分部的书构建时会自动插入 `_build/slim.js`：封面目录和目录抽屉只展开当前这一部，抽屉里能搜章节。《小岛工坊》用 `python3 _build/isle/make.py` 生成（会先测试每一天的程序）。


《点石成金》《是，大人》《苇城书记》《柜台里外》《回宿舍的路》《几点了》都是分段源文件拼出来的，别直接改生成页。只改 `_build/money/`、`_build/yes/`、`_build/reed/`、`_build/finance/`、`_build/walk/` 或 `_build/time/` 下的源文件（`head.html` 样式、`sNN.html` 各段正文、`app.js` 装置脚本），然后运行：

    python3 _build/build.py          # 全部
    python3 _build/build.py yes      # 只建一本
    python3 _build/build.py finance --draft   # 写到一半时：跳过缺失段落和锚点检查

脚本会检查重复 id 和失效锚点。《苇城书记》是平行世界故事传：蓝框 `.real` 里是真实历史，章末 `.ledger` 是“记一笔”凭证，卷末有故事与历史的对照表。《是，大人》的漫画人物是 `app.js` 里的 `fig()` 函数画的 SVG 线稿，每格画面在 `PANELS` 里，对白气泡是 HTML。

- 眉批 `<aside class="echo" data-k="轮回|讽刺|联系|存疑|生活" data-year data-pat data-title>` 会被尾声的时间轴自动收集。
- 对白 `.scene`、戏里戏外 `.drama`、带走一句 `.takeaway`。

《柜台里外》每章开头的虚线框「柜台前」是发生在真实年代的虚构小故事，“有人问”是读者的问题，`.word` 是“柜台词典”，卷末 `.bill` 是“结账”。装置 17 的轮回表自动收集全书眉批。

《回宿舍的路》的卡片写在 `_build/walk/src/t1.txt`…`t9.txt`（一种很简单的逐行格式，说明在 `gen.py` 开头），先跑 `python3 _build/walk/gen.py` 生成 `s01`–`s09.html`，再跑 `python3 _build/build.py walk`。每张卡是一个 `<article class="cd" data-t="主题" data-k="讲|猜|辩|假|玩" data-p="场景">`，`app.js` 负责抽卡、按主题/类型/地点筛选和“讲过了”（存在浏览器本地）。各卡的“存疑”会被自动汇总到书末“哪些是真的”。

《几点了》按十二时辰分章（`c1`–`c12` 对应子—亥，`c13` 尾声），每章依次是章首钟面 `.hour`（`svg.dial[data-h]` 由脚本画）→ 虚线框 `.now`“此刻 · 你的一天”（虚构）→ 朱红边 `.then`“那一刻”（真事，框底 `.fact` 写明真的部分）→ 正文、蓝框 `.box`、眉批 `.echo`、装置 → 章末 `.tick`“滴答”卡。

浅色模式统一用护眼暖色底（取值范围见项目须知）。

《谁说了算》分三部，每部一个网页，共用 `_build/power/css.html`（样式）、`bar.html`（页眉）和 `app.js`（装置与漫画）。第一部的段落是 `a00`–`a11.html`，第二部 `b..`，第三部 `c..`。构建用 `python3 _build/build.py power1 power2 power3`。章 id 是全书统一编号 `c0`–`c32`，跨页链接写 `two.html#c14` 这样。每章依次是章首 `.chead`（`.where[data-r]` 由脚本点亮地区）→“有人问”`.ask` → 河湾 `.river`（虚构）或漫画 `.comic` → 正文 → 别处 `.globe` → 告示/白话 `.spin` → 那时的一天 `.life` → 装置 → 章末 `.seal`“史/世”。漫画人物是 `app.js` 里的 `who(种类, {era, e})`：六种人物 × 六个时代的装束。道具和布景在 `PR` 里。往 `app.js` 加装置可以用 `_build/power/add.py 片段.js`（插到 `/* @@DEVICES */` 前面）。

《城里城外》也分三部，源文件在 `_build/city/`：`top1.html`/`top2.html`、`css.html`、`bar.html`，第一部 `a00`–`a10.html`，第二部 `b00`–`b12.html`，第三部 `c00`–`c12.html`（含尾声、哪些是真的、出处）。脚本拆在 `_build/city/js/*.js`，按文件名顺序拼接（`00core.js` 开头、`99end.js` 收尾，中间每章一个）。构建用 `python3 _build/build.py city1 city2 city3`。每章依次是章首 `.chead`（`.force[data-f]` 点亮“天 外 内 时”四种力）→“有人问”`.ask` → 柳渡地图 `svg[data-town=N]`（`town(stage)` 一层层画）和虚线框 `.liudu`（虚构）→ 正文 → 别处 `.globe` → 原文/白话 `.spin` → 两把椅子 `.seats`（图纸上 / 楼下）→ 装置 → 章末 `.yours`“你楼下”。`00core.js` 里的 `READY` 是已上架的部数，没写好的章节在目录里显示“写作中”。

计算机创世记迁自原仓库 computer-genesis，只加了回书房的链接。

纯静态网页，无框架，只从 Google Fonts 加载字体。正文由 Claude 协助写作，史实已尽量核对，争议之处列在各书书末。
