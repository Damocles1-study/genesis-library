# 《回车》写作底稿（给续写的人看，不上网页）

书名：回车 · 从点鼠标到敲命令，再到指挥 AI。目录 `enter/`，网页 index / two / three / four。
读者（网页上的说法）：写给习惯点鼠标、想学会终端和 AI 工作流的人。以 Apple Silicon Mac 为主。
配色：主色玫红 `--main #9b2f4e`（像窗口左上角的红灯），对色终端绿 `--ter #2b6a45`，黄灯 `--amber`。
字体：Noto Serif SC（标题）+ Noto Sans SC + JetBrains Mono。
本机记录 localStorage：`genesis-enter-log`（任务、闯关、批不批）。

## 每章的样子
`.chead`（键帽大字 `.cap`、标题、讲什么、`.cmds` 本章命令、时长）→ `.want` 便签“你想……”（一件具体的小事）
→ 正文（h3 小节，`pre.sh` 里 `%` 开头的是要输入的行，复制按钮只取这些行；`pre.out` 是输出）
→ `.vs` 点鼠标 / 敲命令 对照 → `.try` 在你的 Mac 上试 → 装置 `.fig`（常常是能输入的虚构终端 `.term`）
→ `.warn` 安全规矩 → `details.deep` 往深处 → `.myth` 常见误会 → `.ai` 和 AI 一起用
→ `.gate` 批不批（AI 想跑这条命令，你批不批？）→ `.task` → `.pass` 闯关 → `.words` 新词（`data-say` 念英文）
→ `.main` 主线 → `.seal` 两样带走（命令 / 道理）。

## 主线「小车找路」
一个只用 Python 标准库的小项目 `carpath`：读一张字符画栅格地图，用广度优先和 A* 找路，让一辆有转弯限制的小车沿路开，
最后做成一个小网页服务，放到 Linux 上用 systemd 常驻。参考代码在 `_build/enter/main/carpath/`，构建时拷到 `enter/main/`。
第一部：用终端搭工作台（建文件夹、写 README、写第一个脚本）；第二部：git 管起来、分支、推到 GitHub；
第三部：ssh 到 Linux 虚拟机、部署服务；第四部：交给 agent 一步一步加功能、写测试、审 diff。

## 公用件（js）
- `00core.js`：TOC、PARTS、READY、目录抽屉、闯关、任务、复制、念英文、批不批 `.gate`。
- `01sh.js`：虚构文件系统 + zsh 解释器 `makeWorld()` / `Shell`，`term(box, opt)` 能输入的终端。
- `02mac.js`：虚构 Mac 桌面（菜单栏、程序坞、访达窗口跟着终端走）。
- `03cover.js` 第一部封面装置；`19cover2.js` 第二部封面装置。
- `04git.js`：git 模型（对象、暂存区、分支、合并、冲突、reflog、stash）、`git` 命令和提交图 `gitGraph()`。
- `05edit.js`：网页里的 nano 和 vim。
- `06gh.js`：假 GitHub（远程仓库、`gh`、issue、PR、CI，`ghCI.rules` 可加检查规则）。
- `07proj.js` / `08proj.js`：主线项目文件和 `cpWorld({git, gh})`，按进度造出 carpath 的仓库状态。
- `09gitui.js`：提交图和 diff 的界面件。
- 章节脚本：第一部 `10c0`…`17c7` + `18end1`；第二部 `20c8`…`26c14` + `27end2`；第三部用 `30c15`…；第四部用 `40c22`…。
- `zz_end.js` 只有收尾。主线下载包由 `python3 _build/enter/main/snap.py` 生成；`main/mkproj.py` 辅助造项目文件。
- 第四部的 agent 循环演示待写。

## 目录（c0—c29）
见 `js/00core.js` 的 TOC。
