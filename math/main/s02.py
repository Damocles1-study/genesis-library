# 第 2 步（共 28 步）的完整代码：包含第 0—2 步
# ---------- 第 0 步 · 算筹数字和岛 ----------
# 前几本书里，方格岛跑在小芯上、被内核调度、能两个人联机。
# 这一本给它写一个“数学引擎”：逻辑、计数、概率、矩阵，一章加一样本事。
import math
import random
import itertools
from fractions import Fraction
from collections import Counter, deque

ISLAND = [
    '~~~~~~~~~~~~~~~~',
    '~~....TT..::~~~~',
    '~...T.....:::~~~',
    '~..##..@...::~~~',
    '~..###......~~~~',
    '~~..~~~.....T.~~',
    '~~..~~~..T....~~',
    '~~~.......##..~~',
    '~~~~~::....~~~~~',
    '~~~~~~~~~~~~~~~~',
]
W, H = len(ISLAND[0]), len(ISLAND)
NAME = {'~': '水', '.': '草', '#': '石', 'T': '树', ':': '沙', '@': '你'}


def tile(x, y):
    """(x, y) 这一格是什么；出了地图算水"""
    if 0 <= x < W and 0 <= y < H:
        t = ISLAND[y][x]
        return '.' if t == '@' else t
    return '~'


def cells():
    """岛上的每一格，从左上角开始一行一行"""
    for y in range(H):
        for x in range(W):
            yield x, y


def start():
    """你站在哪儿"""
    for x, y in cells():
        if ISLAND[y][x] == '@':
            return x, y


def show(mark=None, title=None):
    """把岛画出来；mark(x, y) 返回一个字符就用它盖住那一格"""
    if title:
        print(title)
    for y in range(H):
        row = ''
        for x in range(W):
            m = mark(x, y) if mark else None
            row += m if m else ISLAND[y][x]
        print('  ' + row)


# 算筹：个位竖着摆（纵式），十位横着摆（横式），百位又竖着……一竖一横，免得看错位。
# 一到五：摆几根就是几；六到九：上面一根横的（或竖的）当“五”，下面再摆几根。零：空一格。
def rod_digit(d, vertical):
    """一个数字的算筹样子：5 行 × 5 列的小图"""
    g = [[' '] * 5 for _ in range(5)]
    if d == 0:
        return [''.join(r) for r in g]
    five, ones = (1, d - 5) if d > 5 else (0, d)
    if vertical:                       # 纵式：竖棍并排；“五”是顶上一根横的
        top = 1 if five else 0
        if five:
            g[0] = list('─────')
        xs = [2] if ones == 1 else [0, 4] if ones == 2 else [0, 2, 4] if ones == 3 else [0, 1, 3, 4] if ones == 4 else [0, 1, 2, 3, 4]
        for x in xs:
            for y in range(top, 5):
                g[y][x] = '│'
    else:                              # 横式：横棍叠起来；“五”是顶上一根竖的
        ys = list(range(5 - ones, 5))
        if five:
            for y in range(0, 5 - ones):
                g[y][2] = '│'
        for y in ys:
            g[y] = list('─────')
    return [''.join(r) for r in g]


def rods(n):
    """把一个整数摆成算筹，返回 5 行字符串"""
    s = str(n)
    rows = [''] * 5
    for i, ch in enumerate(s):
        place = len(s) - 1 - i         # 0 是个位
        pic = rod_digit(int(ch), vertical=(place % 2 == 0))
        for r in range(5):
            rows[r] += pic[r] + '  '
    return rows


DIGITS = '0123456789ABCDEF'


def to_base(n, b):
    """把非负整数 n 写成 b 进制：一直除以 b，余数倒着读"""
    if n == 0:
        return '0'
    out = ''
    while n:
        n, r = divmod(n, b)
        out = DIGITS[r] + out
    return out


def demo():
    print('第 0 步 · 算筹数字和岛')
    for n in (7, 36, 2026):
        print(f'\n{n} 摆成算筹（个位竖、十位横、百位竖……）：')
        for r in rods(n):
            print('  ' + r)
    print('\n同一个数，换几种写法：')
    for n in (7, 36, 255, 2026):
        print(f'  {n:>5}  二进制 {to_base(n, 2):>12}  八进制 {to_base(n, 8):>5}  十六进制 {to_base(n, 16):>4}')
    print('\n方格岛（16 × 10）：')
    show()
    c = Counter(tile(x, y) for x, y in cells())
    print('  ' + '，'.join(f'{NAME[k]} {v} 格' for k, v in c.most_common()))
    print(f'  你站在 {start()}；陆地一共 {sum(v for k, v in c.items() if k != "~")} 格')


# ---------- 第 1 步 · 真值表 ----------
# 一句话要么真、要么假，这样的话叫“命题”。用 非 与 或 蕴涵 等价 把命题连起来，
# 就能把岛上的规矩写成式子，再让电脑把每一种情况都试一遍。
# 支持的写法：非 ¬ not ~ ；与 ∧ and & ；或 ∨ or | ；蕴涵 → -> ；等价 ↔ <->；括号。
# 优先级从高到低：非 > 与 > 或 > 蕴涵 > 等价；蕴涵从右往左结合（p → q → r 是 p → (q → r)）。
OPS = {'¬': '非', 'not': '非', '~': '非', '非': '非',
       '∧': '与', 'and': '与', '&': '与', '与': '与',
       '∨': '或', 'or': '或', '|': '或', '或': '或',
       '→': '则', '->': '则', '⇒': '则',
       '↔': '同', '<->': '同', '⇔': '同'}


def tokens(s):
    """把一行式子切成一个个记号"""
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c.isspace():
            i += 1
        elif s.startswith('<->', i):
            out.append('同'); i += 3
        elif s.startswith('->', i):
            out.append('则'); i += 2
        elif c in '()':
            out.append(c); i += 1
        elif c in OPS:
            out.append(OPS[c]); i += 1
        elif c.isalnum() or c == '_':
            j = i
            while j < len(s) and (s[j].isalnum() or s[j] == '_') and s[j] not in OPS:
                j += 1
            w = s[i:j]
            out.append(OPS.get(w, w)); i = j
        else:
            raise SyntaxError(f'看不懂的字符：{c!r}')
    return out


def parse(s):
    """把式子读成一棵树：('var', 名字) / ('非', a) / ('与', a, b) / …"""
    t, pos = tokens(s), [0]

    def peek():
        return t[pos[0]] if pos[0] < len(t) else None

    def eat(x=None):
        tok = peek()
        if x is not None and tok != x:
            raise SyntaxError(f'这里应该是 {x}，却是 {tok}')
        pos[0] += 1
        return tok

    def iff():
        a = imp()
        while peek() == '同':
            eat(); a = ('同', a, imp())
        return a

    def imp():
        a = disj()
        if peek() == '则':
            eat(); return ('则', a, imp())   # 右结合
        return a

    def disj():
        a = conj()
        while peek() == '或':
            eat(); a = ('或', a, conj())
        return a

    def conj():
        a = neg()
        while peek() == '与':
            eat(); a = ('与', a, neg())
        return a

    def neg():
        if peek() == '非':
            eat(); return ('非', neg())
        if peek() == '(':
            eat('('); a = iff(); eat(')'); return a
        tok = eat()
        if tok is None or tok in ('与', '或', '则', '同', ')'):
            raise SyntaxError('少了一个命题')
        if tok in ('真', 'T', '1'):
            return ('const', True)
        if tok in ('假', 'F', '0'):
            return ('const', False)
        return ('var', tok)

    tree = iff()
    if peek() is not None:
        raise SyntaxError(f'多出来的：{peek()}')
    return tree


def names(tree, acc=None):
    """式子里出现的命题变量，按第一次出现的顺序"""
    acc = [] if acc is None else acc
    if tree[0] == 'var':
        if tree[1] not in acc:
            acc.append(tree[1])
    elif tree[0] != 'const':
        for sub in tree[1:]:
            names(sub, acc)
    return acc


def value(tree, env):
    """在一种真假情况 env（名字 → True/False）下，算出整句的真假"""
    op = tree[0]
    if op == 'var':
        return env[tree[1]]
    if op == 'const':
        return tree[1]
    if op == '非':
        return not value(tree[1], env)
    a, b = value(tree[1], env), value(tree[2], env)
    return {'与': a and b, '或': a or b, '则': (not a) or b, '同': a == b}[op]


def rows_of(vs):
    """所有真假组合：n 个变量就有 2ⁿ 行（先全真，像教科书那样）"""
    for bits in itertools.product([True, False], repeat=len(vs)):
        yield dict(zip(vs, bits))


def truth_table(s, vs=None):
    tree = parse(s)
    vs = vs or names(tree)
    return vs, [(env, value(tree, env)) for env in rows_of(vs)]


def wid(v):
    """在终端里占几格：汉字占两格"""
    return sum(2 if ord(c) > 0x2E80 else 1 for c in v)


def print_table(s):
    vs, rows = truth_table(s)
    ws = [max(2, wid(v)) for v in vs]
    print('  ' + ' '.join(v + ' ' * (w - wid(v)) for v, w in zip(vs, ws)) + ' │ ' + s)
    for env, r in rows:
        print('  ' + ' '.join(('真' if env[v] else '假') + ' ' * (w - 2) for v, w in zip(vs, ws)) + ' │ ' + ('真' if r else '假'))


def equivalent(s1, s2):
    """两句话在每一种情况下真假都一样吗？不一样就给出一个反例"""
    t1, t2 = parse(s1), parse(s2)
    vs = names(t1, names(t2))
    for env in rows_of(vs):
        if value(t1, env) != value(t2, env):
            return False, env
    return True, None


def tautology(s):
    ok, env = equivalent(s, '真')
    return ok


def satisfy(s):
    """可满足性（SAT）：找出所有让它为真的情况。笨办法：2ⁿ 种都试一遍"""
    vs, rows = truth_table(s)
    return [env for env, r in rows if r]


def pdnf(s):
    """主析取范式：把每一行“真”写成一个小项，再用“或”连起来"""
    vs, rows = truth_table(s)
    terms = ['(' + ' ∧ '.join(v if env[v] else '¬' + v for v in vs) + ')' for env, r in rows if r]
    return ' ∨ '.join(terms) if terms else '假'


def pcnf(s):
    """主合取范式：每一行“假”写成一个大项（让那一行为假的“或”），再用“与”连起来"""
    vs, rows = truth_table(s)
    terms = ['(' + ' ∨ '.join('¬' + v if env[v] else v for v in vs) + ')' for env, r in rows if not r]
    return ' ∧ '.join(terms) if terms else '真'


def demo():
    print('第 1 步 · 真值表')
    rule = '(草 ∨ 沙) ∧ ¬团团'
    print('\n岛规：“能走” = 这一格是草或沙，而且上面没有团团。')
    print_table(rule)
    print('\n几组等值（每一行都试过）：')
    for a, b in [('¬(p ∧ q)', '¬p ∨ ¬q'), ('¬(p ∨ q)', '¬p ∧ ¬q'), ('p → q', '¬p ∨ q'),
                 ('p → q', '¬q → ¬p'), ('p → q', 'q → p'), ('p ↔ q', '(p → q) ∧ (q → p)')]:
        ok, env = equivalent(a, b)
        print(f'  {a:<12} 和 {b:<20} ' + ('等值' if ok else '不等值，反例：' + '，'.join(f'{k}={"真" if v else "假"}' for k, v in env.items())))
    print('\n永真式（重言式）吗？')
    for s in ['p ∨ ¬p', 'p ∧ ¬p', '((p → q) ∧ p) → q', '((p → q) ∧ q) → p']:
        print(f'  {s:<22} {"永真" if tautology(s) else "不是"}')
    print('\n主析取范式和主合取范式：')
    print('  p → q =', pdnf('p → q'))
    print('  p → q =', pcnf('p → q'))
    # 岛上三个人：每个人要么总说真话（骑士），要么总说假话（骗子）
    # 甲说：“乙是骗子。”  乙说：“丙是骗子。”  丙说：“甲和乙都是骗子。”
    # “甲是骑士”和“甲说的话是真的”同真同假，所以每句话写成 甲 ↔ （甲说的话）
    puzzle = '(甲 ↔ ¬乙) ∧ (乙 ↔ ¬丙) ∧ (丙 ↔ (¬甲 ∧ ¬乙))'
    print('\n骑士和骗子：甲说“乙是骗子”，乙说“丙是骗子”，丙说“甲和乙都是骗子”。')
    print('  写成式子：' + puzzle)
    for env in satisfy(puzzle):
        print('  一种可能：' + '，'.join(f'{k}是{"骑士" if v else "骗子"}' for k, v in env.items()))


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


if __name__ == '__main__':
    demo()
