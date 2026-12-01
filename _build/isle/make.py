#!/usr/bin/env python3
"""《小岛工坊》：从总稿 isle.py 切出每一天的完整程序，测一遍，再拼成网页。

总稿里每一行末尾可以带一个标记：
    #@5     第 5 天起才有这一行
    #@6-10  第 6 天到第 9 天有这一行（第 10 天换成别的写法）
没有标记的行，第 1 天起就有。

    python3 _build/isle/make.py          # 切代码、测试、生成 isle/index.html
    python3 _build/isle/make.py --test   # 只切代码和测试

测试用一个假的 turtle 模块跑每一天的程序，再按一串键。第 9 天起，还会把
solve.py 找到的“金牌走法”放进真的程序里按一遍：必须赢，回合数必须等于
总稿里写的金牌回合数（求解器找到的最少回合）。
"""
import difflib, html, json, os, re, sys, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import solve  # noqa: E402

DAYS = 13
TITLE = {1: '一格', 2: '一片', 3: '地图', 4: '你和团团', 5: '走', 6: '挖', 7: '放', 8: '回合',
         9: '输和赢', 10: '撤销和重来', 11: '星星', 12: '关卡', 13: '水桶'}
TAG = re.compile(r'\s*#@(\d+)(?:-(\d+))?\s*$')
KEYNAME = {'U': 'Up', 'D': 'Down', 'L': 'Left', 'R': 'Right', 'S': 'space', 'B': 'b', 'P': 'w'}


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


# ---------- 假的 turtle：什么都不画，只记下按键和定时器 ----------
class Fake:
    def __init__(self, *a, **k):
        self.keys = {}; self.timers = []
    def __getattr__(self, name):
        return lambda *a, **k: Fake()
    def onkey(self, fn, key): self.keys[key] = fn
    def ontimer(self, fn, ms=0): self.timers.append(fn)


def load(n):
    src = day_source(n)
    scr = Fake()
    fake = types.ModuleType('turtle')
    fake.Screen = lambda: scr
    fake.Turtle = Fake
    fake.done = lambda: None
    sys.modules['turtle'] = fake
    g = {'__name__': '__main__'}
    exec(compile(src, f'day{n:02d}.py', 'exec'), g)
    return src, g, scr


def press(scr, keys):
    """按一串键：可以是 'Up Up Left' 这样的键名，也可以是求解器的 'UUL' 这样的走法"""
    names = keys.split() if ' ' in keys else [KEYNAME[c] for c in keys]
    for k in names:
        scr.keys[k]()
        while scr.timers:          # 水在流：一格一格流完
            scr.timers.pop(0)()


KEYS = {
    5: 'Up Up Left Left Down Right',
    6: 'Left Left Left Left Up Left space',
    7: 'Left Left Left Left Up Left space b',
    8: 'Up Up Left Left Left Left Left',
}


def check_day(n, src, g, scr, levels):
    keys = KEYS.get(n) or KEYS.get(max([k for k in KEYS if k <= n] or [0]), '')
    if n <= 8 and keys:
        press(scr, keys)
    if n == 6:
        assert g['wood'] == 1, '第 6 天：应该挖到一块木头'
    if n == 7:
        assert g['wood'] == 0 and g['grid'][6][4] == 'W', '第 7 天：木块应该放回去了'
    if n < 9:
        return
    # 第 9 天起：金牌走法必须能赢，回合数必须对
    lv0 = levels[0]
    keys0 = lv0['solution']
    if n >= 10:
        scr.keys['r']()
    press(scr, keys0)
    assert g['won'], f'第 {n} 天：第 1 关的金牌走法应该能赢'
    assert g['turns'] == lv0['gold'], (n, g['turns'], lv0['gold'])
    if n >= 11:
        assert g['stars']() == 3
    if n >= 10:   # 撤销一步，就不算赢了；再撤销到底，回到开局
        scr.keys['z']()
        assert not g['won'] and g['turns'] == lv0['gold'] - 1
        for i in range(40):
            scr.keys['z']()
        assert g['turns'] == 0 and len(g['history']) == 0
    # 走到团团旁边的草地上，团团走过来就被抓住
    if n >= 10:
        scr.keys['r']()
    g['grid'][5][8] = '.'
    g['px'], g['py'] = 8, 6
    g['turns'] = 1
    g['end_turn']()
    assert (g['mx'], g['my']) == (8, 5) and not g['caught']
    g['px'], g['py'] = 8, 6
    g['turns'] = 1
    g['end_turn']()
    assert g['caught'], f'第 {n} 天：团团走到你身上，应该被抓住'
    if n >= 12:   # 每一关都试一遍
        for i, lv in enumerate(levels):
            scr.keys['r']()
            while g['level'] != i:
                scr.keys['n']()
            press(scr, lv['solution'])
            assert g['won'] and g['turns'] == lv['gold'], (n, lv['name'], g['turns'], lv['gold'])
        scr.keys['n']()
        assert g['level'] == 0


def levels_with_solutions(n):
    """从第 n 天的程序里拿出关卡，用求解器算一遍金牌走法"""
    _, g, _ = load(n)
    if 'LEVELS' in g:
        raw = g['LEVELS']
    else:   # 第 12 天以前只有一张地图，就是第 1 关
        raw = [{'name': '第 1 关', 'kind': 'chase', 'gold': g.get('GOLD', 12), 'map': g['MAP']}]
    out = []
    for lv in raw:
        best, keys = solve.solve(lv)
        assert best is not None, f'{lv["name"]}：求解器没找到赢法'
        assert best == lv['gold'], f'{lv["name"]}：最少 {best} 回合，可总稿里写的金牌是 {lv["gold"]}'
        d = dict(lv); d['solution'] = keys; d.setdefault('buckets', 0)
        out.append(d)
    return out


def test():
    os.makedirs(os.path.join(ROOT, 'isle', 'code'), exist_ok=True)
    srcs = {}
    lv_all = levels_with_solutions(DAYS)
    for n in range(1, DAYS + 1):
        src, g, scr = load(n)
        levels = lv_all if n >= 12 else lv_all[:1]
        if n == 12:
            levels = lv_all[:2]
        check_day(n, src, g, scr, levels)
        srcs[n] = src
        open(os.path.join(ROOT, 'isle', 'code', f'day{n:02d}.py'), 'w', encoding='utf-8').write(src)
        print(f'第 {n:2} 天  {len(src.splitlines()):3} 行  ok')
    for lv in lv_all:
        print(f'  {lv["name"]}：金牌 {lv["gold"]} 回合  {lv["solution"]}')
    return srcs, lv_all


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


def page(srcs, levels):
    tpl = open(os.path.join(HERE, 'page.html'), encoding='utf-8').read()
    def rep(m):
        n = int(m.group(1))
        added, block = code_block(n, srcs)
        lines = len(srcs[n].splitlines())
        return (f'<div class="codehead"><span>第 {n} 天的程序 · {lines} 行 · 黄底的 {added} 行是今天新加或改过的</span>'
                f'<span><button class="tbtn" type="button" data-only-new>只看今天新加的行</button> <a class="dl" href="code/day{n:02d}.py" download="isle.py">下载这一天的完整程序</a></span></div>' + block)
    out = re.sub(r'<!--CODE (\d+)-->', rep, tpl)
    js = open(os.path.join(HERE, 'app.js'), encoding='utf-8').read()
    data = [{k: lv[k] for k in ('name', 'kind', 'gold', 'silver', 'buckets', 'tip', 'map', 'solution')} for lv in levels]
    js = js.replace('/*@LEVELS*/[]', json.dumps(data, ensure_ascii=False))
    out = out.replace('<!--APP-->', '<script>\n' + js + '\n</script>')
    ids = re.findall(r'\sid="([^"]+)"', out)
    dup = sorted({i for i in ids if ids.count(i) > 1})
    missing = sorted(a for a in set(re.findall(r'href="#([^"]+)"', out)) if a not in ids and a != 'top')
    if dup or missing:
        print('重复 id:', dup, '缺失锚点:', missing); sys.exit(1)
    open(os.path.join(ROOT, 'isle', 'index.html'), 'w', encoding='utf-8').write(out)
    print('ok isle/index.html', len(out.encode()) // 1024, 'KB')


if __name__ == '__main__':
    s, lv = test()
    if '--test' not in sys.argv:
        page(s, lv)
