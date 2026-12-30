#!/usr/bin/env python3
"""把 _build/<书>/ 下的分段源文件拼成网页。
只改 _build/<书>/*.html 和 app.js，然后运行：
    python3 _build/build.py --check  # 比对现有页面，不写文件
    python3 _build/build.py          # 全部重建
    python3 _build/build.py yes      # 只建一本
    python3 _build/build.py power1 power2 power3   # 《谁说了算》三部
    python3 _build/build.py city1                  # 《城里城外》第一部
    python3 _build/build.py turn1 turn2 turn3 turn4   # 《轮到谁了》四部
    python3 _build/build.py civil1 civil2 civil3      # 《铁打的营盘》三部
    python3 _build/build.py worth1 worth2             # 《值不值》两部
    python3 _build/build.py eat1 eat2 eat3            # 《吃了吗》三部
    python3 _build/build.py beam1 beam2 beam3         # 《上梁》三部
    python3 _build/build.py stock1 stock2 stock3      # 《红与绿》三部
    python3 _build/build.py open1 open2 open3         # 《开张》三部
    python3 _build/build.py can1 can2 can3            # 《能不能》三部
    python3 _build/build.py block1 block2 block3 block4      # 《一块一块》故事四部
    python3 _build/build.py block5 block6 block7 block8 block9 block10   # 《一块一块》指南六部
    python3 _build/build.py base1 base2 base3 base4   # 一层一层系列 ·《地基》四部
    python3 _build/build.py tree1 tree2 tree3 tree4   # 一层一层系列 ·《链与树》四部
    python3 _build/build.py chip1 chip2 chip3 chip4   # 一层一层系列 ·《芯》四部
    python3 _build/build.py sched1 sched2 sched3 sched4   # 一层一层系列 ·《调度》四部
    python3 _build/build.py net1 net2 net3 net4           # 一层一层系列 ·《包》四部
    python3 _build/build.py math1 math2 math3 math4       # 一层一层系列 ·《算筹》四部
    python3 _build/build.py lang1 lang2 lang3 lang4       # 一层一层系列 ·《翻译》四部
    python3 _build/build.py db1 db2 db3 db4               # 一层一层系列 ·《表》四部
    python3 _build/build.py enter1 enter2 enter3 enter4   # 《回车》四部（壳 / 史 / 远 / 智）
    python3 _build/build.py drive1 drive2 drive3 drive4   # 《放手》四部（眼 / 知 / 手 / 学）
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 书名: (源目录, 输出文件, 段落列表)
BOOKS = {
    'money': ('money', 'money/index.html', ['head.html'] + ['s%02d.html' % i for i in range(13)]),
    'yes': ('yes', 'yes/index.html', ['head.html'] + ['s%02d.html' % i for i in range(16)]),
    'reed': ('reed', 'reed/index.html', ['head.html'] + ['s%02d.html' % i for i in range(18)]),
    'finance': ('finance', 'finance/index.html', ['head.html'] + ['s%02d.html' % i for i in range(19)]),
    'walk': ('walk', 'walk/index.html', ['head.html'] + ['s%02d.html' % i for i in range(11)]),
    'time': ('time', 'time/index.html', ['head.html'] + ['s%02d.html' % i for i in range(14)]),
    # 《谁说了算》分三部三个网页，共用 css.html / bar.html / app.js
    'power1': ('power', 'power/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(12)]),
    'power2': ('power', 'power/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(14)]),
    'power3': ('power', 'power/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(14)]),
    # 《城里城外》也分三部，脚本拆在 _build/city/js/*.js，按文件名顺序拼接
    'city1': ('city', 'city/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(11)]),
    'city2': ('city', 'city/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(12)]),
    'city3': ('city', 'city/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(12)]),
    # 《轮到谁了》分四部（希腊 / 罗马 / 欧洲与英国 / 美国），脚本拆在 _build/turn/js/*.js
    'turn1': ('turn', 'turn/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(13)]),
    'turn2': ('turn', 'turn/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(15)]),
    'turn3': ('turn', 'turn/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(16)]),
    'turn4': ('turn', 'turn/four.html', ['top4.html', 'css.html', 'bar.html'] + ['d%02d.html' % i for i in range(15)]),
    # 《铁打的营盘》分三部（刀笔 / 机器 / 心法），脚本拆在 _build/civil/js/*.js
    'civil1': ('civil', 'civil/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(12)]),
    'civil2': ('civil', 'civil/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(12)]),
    'civil3': ('civil', 'civil/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(12)]),
    # 《值不值》分两部（算 / 人），脚本拆在 _build/worth/js/*.js
    'worth1': ('worth', 'worth/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(10)]),
    'worth2': ('worth', 'worth/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(8)]),
    # 《吃了吗》分三部（火与种 / 路与桌 / 厂与秤），脚本拆在 _build/eat/js/*.js
    'eat1': ('eat', 'eat/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(11)]),
    'eat2': ('eat', 'eat/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(10)]),
    'eat3': ('eat', 'eat/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(10)]),
    # 《上梁》分三部（土木 / 匠作 / 钢与玻璃），脚本拆在 _build/beam/js/*.js
    'beam1': ('beam', 'beam/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(11)]),
    'beam2': ('beam', 'beam/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(10)]),
    'beam3': ('beam', 'beam/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(10)]),
    # 《红与绿》分三部（盘 / 手 / 花），脚本拆在 _build/stock/js/*.js
    'stock1': ('stock', 'stock/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(11)]),
    'stock2': ('stock', 'stock/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(10)]),
    'stock3': ('stock', 'stock/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(10)]),
    # 《开张》分三部（摊 / 路 / 账），脚本拆在 _build/open/js/*.js
    'open1': ('open', 'open/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(11)]),
    'open2': ('open', 'open/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(10)]),
    'open3': ('open', 'open/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(10)]),
    # 《能不能》分三部（一起 / 接着 / 混用），脚本拆在 _build/can/js/*.js
    'can1': ('can', 'can/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(11)]),
    'can2': ('can', 'can/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(10)]),
    'can3': ('can', 'can/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(10)]),
    # 《一块一块》分三部（土 / 电 / 门），脚本拆在 _build/block/js/*.js
    'block1': ('block', 'block/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(11)]),
    'block2': ('block', 'block/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(10)]),
    'block3': ('block', 'block/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(10)]),
    'block4': ('block', 'block/four.html', ['top4.html', 'css.html', 'bar.html'] + ['d%02d.html' % i for i in range(10)]),
    # 第五部起是“指南”（手 / 令 / 词 / 数 / 理 / 程）
    'block5': ('block', 'block/five.html', ['top5.html', 'css.html', 'bar.html'] + ['e%02d.html' % i for i in range(10)]),
    'block6': ('block', 'block/six.html', ['top6.html', 'css.html', 'bar.html'] + ['f%02d.html' % i for i in range(12)]),
    'block7': ('block', 'block/seven.html', ['top7.html', 'css.html', 'bar.html'] + ['g%02d.html' % i for i in range(10)]),
    'block8': ('block', 'block/eight.html', ['top8.html', 'css.html', 'bar.html'] + ['h%02d.html' % i for i in range(10)]),
    'block9': ('block', 'block/nine.html', ['top9.html', 'css.html', 'bar.html'] + ['i%02d.html' % i for i in range(7)]),
    'block10': ('block', 'block/ten.html', ['top10.html', 'css.html', 'bar.html'] + ['j%02d.html' % i for i in range(13)]),
    # 一层一层 · 计算机学习系列第一本《地基》（位 / 门 / 程 / 系），脚本拆在 _build/base/js/*.js
    'base1': ('base', 'base/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(11)]),
    'base2': ('base', 'base/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(10)]),
    'base3': ('base', 'base/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(10)]),
    'base4': ('base', 'base/four.html', ['top4.html', 'css.html', 'bar.html'] + ['d%02d.html' % i for i in range(10)]),
    # 一层一层 · 第二本《链与树》（线 / 树 / 图 / 找），脚本拆在 _build/tree/js/*.js，主线代码在 _build/tree/main/
    'tree1': ('tree', 'tree/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(10)]),
    'tree2': ('tree', 'tree/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(10)]),
    'tree3': ('tree', 'tree/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(9)]),
    'tree4': ('tree', 'tree/four.html', ['top4.html', 'css.html', 'bar.html'] + ['d%02d.html' % i for i in range(9)]),
    # 一层一层 · 第三本《芯》（算 / 存 / 核 / 通），脚本拆在 _build/chip/js/*.js，主线代码在 _build/chip/main/
    'chip1': ('chip', 'chip/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(10)]),
    'chip2': ('chip', 'chip/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(9)]),
    'chip3': ('chip', 'chip/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(10)]),
    'chip4': ('chip', 'chip/four.html', ['top4.html', 'css.html', 'bar.html'] + ['d%02d.html' % i for i in range(8)]),
    # 一层一层 · 第四本《调度》（轮 / 锁 / 页 / 盘），脚本拆在 _build/sched/js/*.js，主线代码在 _build/sched/main/
    'sched1': ('sched', 'sched/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(11)]),
    'sched2': ('sched', 'sched/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(8)]),
    'sched3': ('sched', 'sched/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(9)]),
    'sched4': ('sched', 'sched/four.html', ['top4.html', 'css.html', 'bar.html'] + ['d%02d.html' % i for i in range(10)]),
    # 一层一层 · 第五本《包》（线 / 路 / 传 / 用），脚本拆在 _build/net/js/*.js，主线代码在 _build/net/main/
    'net1': ('net', 'net/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(10)]),
    'net2': ('net', 'net/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(9)]),
    'net3': ('net', 'net/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(9)]),
    'net4': ('net', 'net/four.html', ['top4.html', 'css.html', 'bar.html'] + ['d%02d.html' % i for i in range(8)]),
    # 一层一层 · 第六本《算筹》（理 / 数 / 率 / 阵），脚本拆在 _build/math/js/*.js，主线代码在 _build/math/main/
    'math1': ('math', 'math/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(10)]),
    'math2': ('math', 'math/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(9)]),
    'math3': ('math', 'math/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(9)]),
    'math4': ('math', 'math/four.html', ['top4.html', 'css.html', 'bar.html'] + ['d%02d.html' % i for i in range(9)]),
    # 一层一层 · 第七本《翻译》（读 / 懂 / 写 / 快），脚本拆在 _build/lang/js/*.js，主线代码在 _build/lang/main/
    'lang1': ('lang', 'lang/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(9)]),
    'lang2': ('lang', 'lang/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(9)]),
    'lang3': ('lang', 'lang/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(9)]),
    'lang4': ('lang', 'lang/four.html', ['top4.html', 'css.html', 'bar.html'] + ['d%02d.html' % i for i in range(9)]),
    'db1': ('db', 'db/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(10)]),
    'db2': ('db', 'db/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(9)]),
    'db3': ('db', 'db/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(8)]),
    'db4': ('db', 'db/four.html', ['top4.html', 'css.html', 'bar.html'] + ['d%02d.html' % i for i in range(9)]),
    # 《回车》：终端、git、远程和 AI 工作流（壳 / 史 / 远 / 智），脚本拆在 _build/enter/js/*.js，主线代码在 _build/enter/main/
    'enter1': ('enter', 'enter/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(10)]),
    'enter2': ('enter', 'enter/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(9)]),
    'enter3': ('enter', 'enter/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(9)]),
    'enter4': ('enter', 'enter/four.html', ['top4.html', 'css.html', 'bar.html'] + ['d%02d.html' % i for i in range(10)]),
    'drive1': ('drive', 'drive/index.html', ['top1.html', 'css.html', 'bar.html'] + ['a%02d.html' % i for i in range(10)]),
    'drive2': ('drive', 'drive/two.html', ['top2.html', 'css.html', 'bar.html'] + ['b%02d.html' % i for i in range(9)]),
    'drive3': ('drive', 'drive/three.html', ['top3.html', 'css.html', 'bar.html'] + ['c%02d.html' % i for i in range(9)]),
    'drive4': ('drive', 'drive/four.html', ['top4.html', 'css.html', 'bar.html'] + ['d%02d.html' % i for i in range(11)]),
}
DRAFT = '--draft' in sys.argv  # 写到一半时跳过缺失段落和锚点检查


def build(key):
    src_dir, out_rel, parts = BOOKS[key]
    src = os.path.join(ROOT, '_build', src_dir)
    if DRAFT:
        parts = [p for p in parts if os.path.exists(os.path.join(src, p))]
    html = ''.join(open(os.path.join(src, p), encoding='utf-8').read() for p in parts)
    jsdir = os.path.join(src, 'js')
    if os.path.isdir(jsdir):
        js = '\n'.join(open(os.path.join(jsdir, f), encoding='utf-8').read() for f in sorted(os.listdir(jsdir)) if f.endswith('.js'))
    else:
        js = open(os.path.join(src, 'app.js'), encoding='utf-8').read()
    # 分部的书：把书房公用的瘦身脚本（_build/slim.js）插到最外层 })(); 前面
    if 'chapPage' in js and 'const PAGE' in js and js.rstrip().endswith('})();'):
        k = js.rstrip().rfind('})();')
        js = js[:k] + open(os.path.join(ROOT, '_build', 'slim.js'), encoding='utf-8').read() + '\n' + js.rstrip()[k:]
    html += '\n<script>\n' + js + '\n</script>\n</body>\n</html>\n'

    # 简单自检：id 不重复、锚点都存在
    ids = re.findall(r'\sid="([^"]+)"', html)
    dup = sorted({i for i in ids if ids.count(i) > 1})
    anchors = set(re.findall(r'href="#([^"]+)"', html))
    missing = sorted(a for a in anchors if a not in ids and a != 'top' and "'" not in a)
    if dup or (missing and not DRAFT):
        print(key, '重复 id:', dup); print(key, '缺失锚点:', missing); sys.exit(1)

    out = os.path.join(ROOT, out_rel)
    if '--check' in sys.argv:
        with open(out, 'rb') as current:
            if current.read() != html.encode('utf-8'):
                sys.exit('分卷与源文件不同，请复核后重建 ' + out_rel)
    else:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'w', encoding='utf-8', newline='\n') as dest:
            dest.write(html)
    print('ok', out_rel, len(html.encode('utf-8')) // 1024, 'KB', '眉批', html.count('class="echo"'), '场戏', html.count('class="scene"'))


for k in ([a for a in sys.argv[1:] if not a.startswith('--')] or BOOKS):
    build(k)
