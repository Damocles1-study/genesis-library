#!/usr/bin/env python3
"""把“主线 · 第 N 步”框插进《表》各章（放在“这一章的新词”前面）。可以反复运行：旧框会被换掉。
用法：python3 _build/db/main/boxes.py
框的页脚（看代码、下载、做好了、进度条）由 js/05main.js 生成。"""
import os, re, json
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)

# 步号: (标题, 这一步给引擎加了什么, 正文, 第二层)
# 文字放在 boxes_data.json 里（Python 的分词器读到很长的中文字面量行会误报编码错误）
S = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'boxes_data.json'), encoding='utf-8')).items()}

KID_SKIP = set()
LONG = {3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27}


def box(n):
    t, part, body, l2 = S[n]
    k1 = '自己打：点下面的“这一步的新代码”，照着加进 ku.py（加在最后那两行的上面），运行，和“应该看到”对一对。打错了找不出来，就下载“到这一步的完整文件”。'
    if n == 0:
        k1 = '新建一个文件夹，下载“到这一步的完整文件”，改名叫 ku.py，运行，和“应该看到”对一对。以后每一步都往这个文件里加一段。'
    elif n in LONG:
        k1 = '这一步的代码长：先下载“到这一步的完整文件”运行，看懂输出，再对着“这一步的新代码”读新加的那一段。想挑战就自己打。'
    if n in KID_SKIP:
        k1 = '这一章第一层可以先跳过；这一步也可以直接下载完整文件运行，看看输出就好。'
    return ('  <div class="main" data-step="%d">\n'
            '    <div class="mh"><b>主线 · 第 %d 步</b><span>%s</span></div>\n'
            '    <div class="mb">\n'
            '      <p class="part-of">这一步给岛库加上：<i>%s</i></p>\n'
            '      <p>%s</p>\n'
            '      <div class="who1"><b>第一层</b>%s</div>\n'
            '      <div class="who2"><b>第二层</b>%s</div>\n'
            '    </div>\n'
            '  </div>\n') % (n, n, t, part, body, k1, l2)


def fname(n):
    if n <= 7:
        return 'a%02d.html' % (n + 1)
    if n <= 14:
        return 'b%02d.html' % (n - 7)
    if n <= 20:
        return 'c%02d.html' % (n - 14)
    return 'd%02d.html' % (n - 20)


done = 0
for n in S:
    p = os.path.join(BASE, fname(n))
    if not os.path.exists(p):
        continue
    s = open(p, encoding='utf-8').read()
    s = re.sub(r'  <div class="main" data-step="\d+">.*?\n  </div>\n(?=  <div class="words">)', '', s, flags=re.S)
    assert ('id="c%d"' % n) in s, (n, p)
    k = s.index('  <div class="words">')
    s = s[:k] + box(n) + s[k:]
    open(p, 'w', encoding='utf-8').write(s)
    done += 1
print('ok', done, '个框')
