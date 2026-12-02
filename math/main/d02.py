# 第 2 步新写的代码
# ---------- 第 2 步 · 检查岛规 ----------
# “每一棵树旁边都有草”“有一块石头四面都是石头”——这种话说的是“所有格子”或“某一格”，
# 要用量词：∀（任意、所有的）和 ∃（存在、有一个）。电脑检查的办法很老实：一格一格看。
DIRS = [(0, -1), (1, 0), (0, 1), (-1, 0)]          # 上 右 下 左


def nbrs(x, y):
    """上下左右四个邻居（出了地图也算，tile 会说那是水）"""
    return [(x + dx, y + dy) for dx, dy in DIRS]


def forall(xs, p):
    """∀x P(x)：都满足就返回 (True, None)；有一个不满足就把它交出来当反例"""
    for x in xs:
        if not p(x):
            return False, x
    return True, None


def exists(xs, p):
    """∃x P(x)：找到一个满足的就把它交出来当证据"""
    for x in xs:
        if p(x):
            return True, x
    return False, None


def of(kind):
    return [c for c in cells() if tile(*c) == kind]


def say(s, r):
    ok, w = r
    print(f'  {s:<34} {"真" if ok else "假"}' + (f'（{"证据" if ok else "反例"}：{w}）' if w is not None else ''))


def dist(a, b):
    """走格子的距离：横着走几步加竖着走几步（曼哈顿距离）"""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def demo():
    print('第 2 步 · 检查岛规')
    trees, stones, water, sand = of('T'), of('#'), of('~'), of(':')
    land = [c for c in cells() if tile(*c) != '~']
    print()
    say('∀树 ∃邻居：邻居是草', forall(trees, lambda t: any(tile(*n) == '.' for n in nbrs(*t))))
    say('∃石头 ∀邻居：邻居是石头', exists(stones, lambda s: all(tile(*n) == '#' for n in nbrs(*s))))
    say('∀沙 ∃邻居：邻居是水（沙子都在岸边？）', forall(sand, lambda s: any(tile(*n) == '~' for n in nbrs(*s))))
    say('∀陆地：离你不超过 10 步', forall(land, lambda c: dist(c, start()) <= 10))
    print('\n否定要把量词翻过来：¬∀x P(x) 等于 ∃x ¬P(x)。')
    ok, w = forall(land, lambda c: dist(c, start()) <= 8)
    print(f'  “所有陆地都离你 8 步以内”是{"真" if ok else "假"}的；它的否定“有一格陆地离你超过 8 步”的证据就是 {w}。')
    print('\n量词的顺序不能随便换：')
    say('∀树 ∃水：这块水离那棵树 ≤ 3 步', forall(trees, lambda t: exists(water, lambda w: dist(t, w) <= 3)[0]))
    say('∃水 ∀树：这块水离每一棵树都 ≤ 3 步', exists(water, lambda w: forall(trees, lambda t: dist(t, w) <= 3)[0]))
    print('  第一句：每棵树各有各的近水；第二句：有一块水同时靠近所有的树。前一句真，后一句假。')
