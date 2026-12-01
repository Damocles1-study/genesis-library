#!/usr/bin/env python3
"""《小岛工坊》：从总稿 isle.py 切出每一天的完整程序，测一遍，再拼成网页。

总稿里每一行末尾可以带一个标记：
    #@5     第 5 天起才有这一行
    #@6-10  第 6 天到第 9 天有这一行（第 10 天换成别的写法）
没有标记的行，第 1 天起就有。

    python3 _build/isle/make.py          # 切代码、测试、生成 isle/index.html
    python3 _build/isle/make.py --test   # 只切代码和测试
"""
import difflib, html, os, re, sys, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DAYS = 13
TITLE = {1: '一格', 2: '一片', 3: '地图', 4: '你', 5: '走', 6: '挖', 7: '放', 8: '设计你的岛',
         9: '团团', 10: '抓住了', 11: '撤销', 12: '倒水', 13: '围住它'}
TAG = re.compile(r'\s*#@(\d+)(?:-(\d+))?\s*$')


def day_source(n):
    out = []
    for line in open(os.path.join(HERE, 'isle.py'), encoding='utf-8').read().split('\n'):
        m = TAG.search(line)
        a, b = 1, 999
        if m:
            a = int(m.group(1)); b = int(m.group(2)) if m.group(2) else 999
            line = line[:m.start()]
        if a <= n < b:
            out.append(line.rstrip())
    # 连着的空行最多留两行；开头结尾不留空行
    text = re.sub(r'\n{4,}', '\n\n\n', '\n'.join(out)).strip('\n')
    head = f'# 小岛工坊 · 第 {n} 天：{TITLE[n]}\n# 保存成 isle.py，按 F5 运行。按键没反应时，先用鼠标点一下小岛的窗口。\n\n'
    return head + text + '\n'


# ---------- 测试：用一个假的 turtle 模块跑每一天的程序，再按一串键 ----------
class Fake:
    def __init__(self, *a, **k): self.keys = {}; self.timers = []
    def __getattr__(self, name): return lambda *a, **k: None
    def onkey(self, fn, key): self.keys[key] = fn
    def ontimer(self, fn, ms=0): self.timers.append(fn)


KEYS = {
    5: 'Right Right Down Down Left Up',
    6: 'Left Left Left space Up space Right space',
    7: 'Left Left Left space b Down b Right Right b',
    9: 'Right Right Right Down Down Down Right Right',
    10: 'Right Right Right Right Down Down Down Right Right Down',
    11: 'Right Right Right Right Down Down Down Right z z z z z z z z z z z z',
    12: 'Up w Down Down w z w',
    13: '',
}


def run_day(n):
    src = day_source(n)
    scr = Fake()
    fake = types.ModuleType('turtle')
    fake.Screen = lambda: scr
    fake.Turtle = Fake
    fake.done = lambda: None
    sys.modules['turtle'] = fake
    g = {'__name__': '__main__'}
    exec(compile(src, f'day{n:02d}.py', 'exec'), g)
    keys = KEYS.get(n) or KEYS.get(max([k for k in KEYS if k <= n] or [0]), '')
    for k in keys.split():
        scr.keys[k]()
        while scr.timers:
            scr.timers.pop(0)()
    if n >= 13:   # 第 13 天：把团团用木块围起来，看能不能赢
        g['wood'] = 4
        g['mx'], g['my'] = 6, 2
        g['px'], g['py'] = 6, 4
        g['grid'][3][6] = '.'
        for (x, y) in [(5, 2), (7, 2), (6, 1)]:
            g['grid'][y][x] = 'W'
        g['fx'], g['fy'] = 0, -1
        scr.keys['b']()
        assert g['won'], '围住团团以后应该赢'
    if n >= 10:   # 走到团团身上会被抓住
        g['won'] = False; g['caught'] = False; g['history'].clear() if 'history' in g else None
        g['grid'][1][6] = '.'; g['grid'][2][5] = '.'
        g['px'], g['py'], g['mx'], g['my'] = 5, 1, 6, 1
        scr.keys['Right']()
        assert g['caught'], '走到团团那一格应该被抓住'
    return src


def test():
    os.makedirs(os.path.join(ROOT, 'isle', 'code'), exist_ok=True)
    srcs = {}
    for n in range(1, DAYS + 1):
        srcs[n] = run_day(n)
        open(os.path.join(ROOT, 'isle', 'code', f'day{n:02d}.py'), 'w', encoding='utf-8').write(srcs[n])
        print(f'第 {n:2} 天  {len(srcs[n].splitlines()):3} 行  ok')
    return srcs


# ---------- 网页 ----------
def code_block(n, srcs):
    """第 n 天的完整程序，新加或改过的行标出来"""
    new = srcs[n].split('\n')
    old = srcs[n - 1].split('\n') if n > 1 else []
    sm = difflib.SequenceMatcher(None, old[2:], new[2:], autojunk=False)
    mark = set()
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ('replace', 'insert'):
            mark.update(range(j1 + 2, j2 + 2))
    rows = []
    for i, line in enumerate(new):
        e = html.escape(line) or ' '
        rows.append(f'<span class="ln{" nw" if i in mark and line.strip() else ""}">{e}</span>')
    added = sum(1 for i in mark if new[i].strip())
    return added, '<pre class="code">' + ''.join(rows) + '</pre>'


def page(srcs):
    tpl = open(os.path.join(HERE, 'page.html'), encoding='utf-8').read()
    def rep(m):
        n = int(m.group(1))
        added, block = code_block(n, srcs)
        if n == 8:
            return block
        lines = len(srcs[n].splitlines())
        return (f'<div class="codehead"><span>第 {n} 天的程序 · {lines} 行 · 黄底的 {added} 行是今天新加或改过的</span>'
                f'<span><button class="tbtn" type="button" data-only-new>只看今天新加的行</button> <a class="dl" href="code/day{n:02d}.py" download="isle.py">下载这一天的完整程序</a></span></div>' + block)
    out = re.sub(r'<!--CODE (\d+)-->', rep, tpl)
    js = open(os.path.join(HERE, 'app.js'), encoding='utf-8').read()
    out = out.replace('<!--APP-->', '<script>\n' + js + '\n</script>')
    ids = re.findall(r'\sid="([^"]+)"', out)
    dup = sorted({i for i in ids if ids.count(i) > 1})
    missing = sorted(a for a in set(re.findall(r'href="#([^"]+)"', out)) if a not in ids and a != 'top')
    if dup or missing:
        print('重复 id:', dup, '缺失锚点:', missing); sys.exit(1)
    open(os.path.join(ROOT, 'isle', 'index.html'), 'w', encoding='utf-8').write(out)
    print('ok isle/index.html', len(out.encode()) // 1024, 'KB')


if __name__ == '__main__':
    s = test()
    if '--test' not in sys.argv:
        page(s)
