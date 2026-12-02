# 《算筹》主线总稿：方格岛的数学引擎。
# “#>> N” 下面的段落属于第 N 步；make.py 把它切成 math/main/s00.py … 。
# 每一步的完整文件 = 第 0—N 步的段落按顺序拼起来；后面的步骤可以重新定义前面的函数（后写的算数）。
# 每一步最后都重新写一个 demo()，文件最末尾喊一次 demo()。
# 只用 Python 自带的东西；在 Python 3.9 上也能跑。

#>> 0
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


#>> 1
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


#>> 2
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


#>> 3
# ---------- 第 3 步 · 不变式 ----------
# 怎样相信一个循环是对的？找一句“每转一圈都还成立”的话（循环不变式），
# 开始时它成立，每转一圈它还成立，循环结束时它就告诉我们答案。这就是数学归纳法。
# 这一步把不变式写成 assert：一旦不成立，程序马上停下来喊。
def sum_to(n):
    s, i = 0, 0
    while i < n:
        assert s == i * (i + 1) // 2          # 不变式：s 是 1 + 2 + … + i
        i += 1
        s += i
    assert s == n * (n + 1) // 2
    return s


def power(a, n):
    """快速幂：每次把指数砍一半"""
    result, base, e = 1, a, n
    while e > 0:
        assert result * base ** e == a ** n   # 不变式：result × base^e 一直等于 aⁿ
        if e % 2 == 1:
            result *= base
        base *= base
        e //= 2
    assert result == a ** n
    return result


def bsearch(xs, target):
    """二分查找：在排好序的 xs 里找 target，返回下标或 -1"""
    lo, hi = 0, len(xs)                         # 要找的东西如果在，一定在 xs[lo:hi] 里
    while lo < hi:
        assert all(v < target for v in xs[:lo]) and all(v > target for v in xs[hi:])
        mid = (lo + hi) // 2
        if xs[mid] == target:
            return mid
        if xs[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return -1


def flood(sx, sy, ok):
    """从 (sx, sy) 出发能走到的格子（广度优先）"""
    seen, todo = {(sx, sy)}, deque([(sx, sy)])
    while todo:
        assert all(ok(*c) for c in seen)        # 不变式：seen 里的每一格都能走
        x, y = todo.popleft()
        for n in nbrs(x, y):
            if n not in seen and ok(*n):
                seen.add(n)
                todo.append(n)
    return seen


def stamps(n):
    """邮票问题：n ≥ 12 时，总能只用 4 分和 5 分的邮票凑出 n 分（强归纳：凑出 n − 4，再加一张 4 分）"""
    assert n >= 12
    if n in (12, 13, 14, 15):
        return {12: (3, 0), 13: (2, 1), 14: (1, 2), 15: (0, 3)}[n]
    a, b = stamps(n - 4)
    return a + 1, b


def demo():
    print('第 3 步 · 不变式')
    print('\n用不变式看着的循环：')
    print('  1 + 2 + … + 100 =', sum_to(100))
    print('  3 的 13 次方 =', power(3, 13))
    xs = sorted(random.Random(3).sample(range(100), 20))
    print('  在', xs, '里找 42 →', bsearch(xs, 42), '；找', xs[7], '→', bsearch(xs, xs[7]))
    walk = flood(*start(), lambda x, y: tile(x, y) in '.:')
    print(f'  从你站的地方，只走草和沙，能到 {len(walk)} 格')
    print('\n归纳法证明过的式子，让电脑从 1 一直验证到 1000：')
    print('  1 + 3 + … + (2n − 1) = n²            ', all(sum(range(1, 2 * n, 2)) == n * n for n in range(1, 1001)))
    print('  1³ + … + n³ = (1 + … + n)²            ', all(sum(k ** 3 for k in range(n + 1)) == (n * (n + 1) // 2) ** 2 for n in range(1, 1001)))
    print('  n ≥ 5 时 2ⁿ > n²                       ', all(2 ** n > n * n for n in range(5, 1001)))
    print('\n可是“试了很多个都对”不等于证明：')
    isprime = lambda m: m > 1 and all(m % d for d in range(2, int(m ** 0.5) + 1))
    bad = next(n for n in range(1000) if not isprime(n * n + n + 41))
    print(f'  n² + n + 41 从 n = 0 到 {bad - 1} 都是质数，n = {bad} 时等于 {bad * bad + bad + 41} = 41 × 41')
    print('\n强归纳：12 分以上都能用 4 分和 5 分凑出来：')
    for n in (12, 17, 23, 30):
        a, b = stamps(n)
        print(f'  {n} = 4 × {a} + 5 × {b}')


#>> 4
# ---------- 第 4 步 · 位集合 ----------
# 一个集合 = 一串开关：岛上 160 格，每格对应一位，在集合里就是 1。
# Python 的整数要多长有多长，正好当 160 位的开关用。并、交、差、补变成 | & 和取反。
N = W * H
ALL = (1 << N) - 1                                  # 全集：所有格子


def bit(x, y):
    return 1 << (y * W + x)


def setof(pred):
    """满足条件的格子组成的集合（一个整数）"""
    s = 0
    for x, y in cells():
        if pred(x, y):
            s |= bit(x, y)
    return s


def members(s):
    """集合里的格子"""
    return [(i % W, i // W) for i in range(N) if s >> i & 1]


def size(s):
    return bin(s).count('1')


def comp(s):
    return ALL & ~s


# 往四个方向“挪一格”：整串位左移、右移。左右挪的时候要防止从一行的头跑到上一行的尾。
COL0 = setof(lambda x, y: x == 0)
COLW = setof(lambda x, y: x == W - 1)


def shift(s, dx, dy):
    if dx == 1:
        s = (s & ~COLW) << 1
    elif dx == -1:
        s = (s & ~COL0) >> 1
    if dy == 1:
        s = s << W
    elif dy == -1:
        s = s >> W
    return s & ALL


def grow(s):
    """往外长一圈：自己并上四个方向挪一格"""
    return s | shift(s, 1, 0) | shift(s, -1, 0) | shift(s, 0, 1) | shift(s, 0, -1)


def drawset(s, ch='█'):
    show(lambda x, y: ch if s & bit(x, y) else None)


def powerset(xs):
    """幂集：所有子集。n 个元素有 2ⁿ 个子集，正好对应 0 到 2ⁿ − 1 的每一个数"""
    return [[xs[i] for i in range(len(xs)) if m >> i & 1] for m in range(1 << len(xs))]


def demo():
    print('第 4 步 · 位集合')
    G, S, T, R, Wt = (setof(lambda x, y, k=k: tile(x, y) == k) for k in '.:T#~')
    print(f'\n草 {size(G)} 格，沙 {size(S)} 格，树 {size(T)} 格，石 {size(R)} 格，水 {size(Wt)} 格；加起来 {size(G | S | T | R | Wt)} = 全集 {N}')
    walk = G | S
    print(f'能走 = 草 ∪ 沙：{size(walk)} 格；陆地 = 水的补集：{size(comp(Wt))} 格；陆地 − 能走 = {size(comp(Wt) & ~walk)} 格（树和石头）')
    shore = comp(Wt) & grow(Wt)
    print(f'\n岸边 = 陆地 ∩（水往外长一圈）：{size(shore)} 格（用 █ 标出）')
    drawset(shore)
    print(f'不靠水的沙子 = 沙 − 岸边：{size(S & ~shore)} 格（沙子都在岸边吗？{"是" if S & ~shore == 0 else "不是"}）')
    me = bit(*start())
    reach = me
    for step in range(1, 30):
        nxt = grow(reach) & walk
        if nxt == reach:
            break
        reach = nxt
    print(f'\n从你这儿一圈一圈往外长、只长在能走的格子上：{step - 1} 圈后不再变，一共 {size(reach)} 格')
    print('\n幂集：{木头, 石头, 沙子} 的全部子集：')
    print('  ' + '  '.join('{' + '、'.join(p) + '}' for p in powerset(['木头', '石头', '沙子'])))
    a, b = set(members(T)), set(members(grow(T) & G))
    print(f'\n和 Python 自带的 set 对一对：树旁边的草有 {len(b)} 格，两种算法一样吗？{b == set(members(grow(T) & G))}；'
          f'整数版只占 {(ALL.bit_length() + 7) // 8} 个字节')


#>> 5
# ---------- 第 5 步 · 关系和闭包 ----------
# “a 和 b 挨着”“a 要用 b 做”——两样东西之间的关系，就是一组有序对 (a, b)。
# 关系有没有自反、对称、传递，决定它能拿来干什么：等价关系把东西分成一堆一堆，偏序关系给东西排先后。
def props(A, R):
    """检查关系 R（有序对的集合）在 A 上是不是 自反 / 对称 / 反对称 / 传递"""
    refl = all((a, a) in R for a in A)
    sym = all((b, a) in R for a, b in R)
    anti = all(a == b or (b, a) not in R for a, b in R)
    trans = all((a, d) in R for a, b in R for c, d in R if b == c)
    return {'自反': refl, '对称': sym, '反对称': anti, '传递': trans}


def warshall(A, R):
    """沃舍尔算法：传递闭包。k 一个一个当“中转站”：能 i→k 又能 k→j，就记上 i→j"""
    idx = {a: i for i, a in enumerate(A)}
    n = len(A)
    M = [[False] * n for _ in range(n)]
    for a, b in R:
        M[idx[a]][idx[b]] = True
    for k in range(n):
        Mk = M[k]
        for i in range(n):
            if M[i][k]:
                Mi = M[i]
                for j in range(n):
                    if Mk[j]:
                        Mi[j] = True
    return {(A[i], A[j]) for i in range(n) for j in range(n) if M[i][j]}


def classes(A, R):
    """等价关系分出来的等价类（一堆一堆）"""
    left, out = list(A), []
    while left:
        a = left[0]
        cls = [b for b in left if (a, b) in R]
        out.append(cls)
        left = [b for b in left if b not in cls]
    return out


# 合成配方：左边的东西要用右边的东西做（“直接要用”）
NEED = {('木板', '木头'), ('木棍', '木板'), ('工作台', '木板'), ('木镐', '木棍'), ('木镐', '木板'),
        ('木镐', '工作台'), ('石镐', '木棍'), ('石镐', '石头'), ('石镐', '工作台'), ('火把', '木棍'), ('火把', '煤')}
ITEMS = ['木头', '石头', '煤', '木板', '木棍', '工作台', '火把', '木镐', '石镐']


def hasse(A, R):
    """哈斯图：偏序里去掉自己到自己、去掉能“绕过去”的边，只留下最直接的那些"""
    strict = {(a, b) for a, b in R if a != b}
    return {(a, b) for a, b in strict if not any((a, c) in strict and (c, b) in strict for c in A)}


def topo(A, R):
    """拓扑排序：每次挑一个“它要用的东西都已经排好了”的，排进去"""
    out, left = [], list(A)
    while left:
        for a in left:
            if all(b in out for (x, b) in R if x == a and b != a):
                out.append(a); left.remove(a); break
        else:
            raise ValueError('有圈，排不出来')
    return out


def demo():
    print('第 5 步 · 关系和闭包')
    walk = [c for c in cells() if tile(*c) in '.:']
    ws = set(walk)
    adj = {(a, b) for a in walk for b in nbrs(*a) if b in ws}
    print(f'\n能走的格子 {len(walk)} 个；“挨着”这个关系有 {len(adj)} 对')
    print('  “挨着”：', '，'.join(f'{k}{"✓" if v else "✗"}' for k, v in props(walk, adj).items()))
    reach = warshall(walk, adj | {(a, a) for a in walk})
    print('  “走得到”（自反传递闭包）：', '，'.join(f'{k}{"✓" if v else "✗"}' for k, v in props(walk, reach).items()), '→ 是等价关系')
    print('\n“同一片”：挨着而且是同一种地形，再取自反传递闭包——也是等价关系。')
    A = list(cells())
    same = {(a, b) for a in A for b in nbrs(*a) if b in set(A) and tile(*a) == tile(*b)} | {(a, a) for a in A}
    cls = classes(A, warshall(A, same))
    cnt = Counter(NAME[tile(*c[0])] for c in cls)
    print(f'  160 格分成 {len(cls)} 个等价类：' + '，'.join(f'{k} {v} 片' for k, v in cnt.most_common()))
    mark, k, wl = {}, 0, []
    for c in sorted(cls, key=len, reverse=True):
        if tile(*c[0]) in '~#:' and len(c) > 1:
            for cell in c:
                mark[cell] = 'abcdefghij'[k]
            if tile(*c[0]) == '~':
                wl.append('abcdefghij'[k])
            k += 1
    show(lambda x, y: mark.get((x, y)), f'  （水、石、沙每一片换一个字母：{wl[0]} 是大海，{wl[1]} 是被陆地围起来的湖）')
    print('\n“要用”关系：')
    need = warshall(ITEMS, NEED | {(a, a) for a in ITEMS})
    print('  直接要用：', '，'.join(f'{k}{"✓" if v else "✗"}' for k, v in props(ITEMS, NEED).items()))
    print('  间接也算（自反传递闭包）：', '，'.join(f'{k}{"✓" if v else "✗"}' for k, v in props(ITEMS, need).items()), '→ 是偏序关系')
    print('  木镐一共（直接或间接）要用：', '、'.join(b for a, b in sorted(need, key=lambda p: ITEMS.index(p[1])) if a == '木镐' and b != '木镐'))
    hs = hasse(ITEMS, need)
    print(f'  哈斯图只留 {len(hs)} 条边（原来直接要用的 {len(NEED)} 条里，“木镐 → 木板”被绕过去了）：')
    print('   ', '；'.join(f'{a}→{b}' for a, b in sorted(hs, key=lambda p: (ITEMS.index(p[0]), ITEMS.index(p[1])))))
    print('  一种合成顺序（拓扑排序）：', ' → '.join(topo(ITEMS, NEED)))


#>> 6
# ---------- 第 6 步 · 编号和配对 ----------
# 函数：每个输入对应恰好一个输出。格子 (x, y) ↔ 编号 y × 16 + x 是一一对应（双射），
# 所以存档里只记一个数就行。两个数也能“配成”一个数：康托尔配对。
def index_of(x, y):
    return y * W + x


def cell_of(i):
    return i % W, i // W


def kinds(f, A, B):
    """函数 f: A → B 是单射（不撞车）、满射（B 都被打到）、双射吗"""
    img = [f(a) for a in A]
    inj = len(set(img)) == len(img)
    surj = set(img) == set(B)
    return inj, surj


def pair(a, b):
    """康托尔配对：沿着对角线一条一条数过去。(0,0)→0，(1,0)→1，(0,1)→2，(2,0)→3 ……"""
    return (a + b) * (a + b + 1) // 2 + b


def unpair(z):
    w = (math.isqrt(8 * z + 1) - 1) // 2      # 第几条对角线
    b = z - w * (w + 1) // 2
    return w - b, b


def diagonal(rows):
    """对角线论证：第 i 行的第 i 位反过来，拼出一行和表里每一行都不一样的"""
    return ''.join('1' if r[i] == '0' else '0' for i, r in enumerate(rows))


def demo():
    print('第 6 步 · 编号和配对')
    A = list(cells())
    B = range(N)
    print('\n格子 → 编号 y × 16 + x：单射 %s，满射 %s' % kinds(lambda c: index_of(*c), A, B))
    print('  反过来 编号 → 格子，再走回来都是原样吗？', all(index_of(*cell_of(i)) == i for i in B))
    for m in (160, 97, 50):
        f = lambda c, m=m: (c[0] * 31 + c[1] * 17) % m
        inj, surj = kinds(f, A, range(m))
        img = Counter(f(c) for c in A)
        print(f'  “散列” (31x + 17y) mod {m}：单射 {inj}，满射 {surj}，最挤的一个编号上撞了 {max(img.values())} 格')
    print('  格子比编号多的时候（160 > 97），一定会撞车：这叫鸽笼原理（第九章）。')
    print('\n康托尔配对：两个数配成一个数，还能拆回去')
    for a, b in [(0, 0), (1, 0), (0, 1), (7, 3), (123, 456)]:
        z = pair(a, b)
        print(f'  ({a}, {b}) → {z} → {unpair(z)}')
    print('  前 10 个编号对应的数对：', [unpair(z) for z in range(10)])
    rows = ['0110', '1010', '0001', '1111']
    print('\n对角线论证：表里有', rows)
    d = diagonal(rows)
    print(f'  每行取第 i 位再反过来，得到 {d}：它在表里吗？{d in rows}。不管表多长，都能这样造出一个不在表里的。')


#>> 7
# ---------- 第 7 步 · 团团的状态机 ----------
# 团团心里只有几种状态：睡、逛、追、逃。听到一件事（天黑、看见你、被打……），按一张表换到下一个状态。
# 这就是有限状态机。再做一台“自动机”，检查玩家打的命令写得对不对：从正则表达式自动造出来。
class FSM:
    def __init__(self, start, table):
        self.state, self.table = start, table

    def feed(self, ev):
        """收到事件 ev：表里有这一格就换状态，没有就不动"""
        self.state = self.table.get((self.state, ev), self.state)
        return self.state


TUAN = {('睡', '天黑'): '逛', ('逛', '天亮'): '睡', ('逛', '看见你'): '追', ('追', '看不见'): '逛',
        ('追', '被打'): '逃', ('逛', '被打'): '逃', ('逃', '跑远了'): '逛', ('追', '天亮'): '睡', ('逃', '天亮'): '睡'}


def dfa_run(start, accept, delta, s):
    """确定的有限自动机：一个字一个字读，读完停在接受状态就“认”"""
    q = start
    for ch in s:
        q = delta.get((q, ch))
        if q is None:
            return False
    return q in accept


# 二进制数能不能被 3 整除：状态 = 到目前为止读到的数除以 3 的余数。读一位 b，新数 = 2 × 旧数 + b
DIV3 = {(r, b): (2 * r + int(b)) % 3 for r in range(3) for b in '01'}


# 正则表达式 → 不确定的自动机（汤普森构造）。支持：字、[0-9] 这样的一类字、括号、| * + ?
class NFA:
    def __init__(self):
        self.n = 0
        self.eps = {}      # 状态 → 不读字就能去的状态
        self.edge = {}     # 状态 → [(一类字, 下一个状态)]

    def new(self):
        self.n += 1
        return self.n - 1


def regex_to_nfa(rx):
    nfa, pos = NFA(), [0]

    def peek():
        return rx[pos[0]] if pos[0] < len(rx) else None

    def frag_char(test):
        a, b = nfa.new(), nfa.new()
        nfa.edge.setdefault(a, []).append((test, b))
        return a, b

    def eps(a, b):
        nfa.eps.setdefault(a, []).append(b)

    def alt():
        a, b = cat()
        while peek() == '|':
            pos[0] += 1
            c, d = cat()
            s, t = nfa.new(), nfa.new()
            eps(s, a); eps(s, c); eps(b, t); eps(d, t)
            a, b = s, t
        return a, b

    def cat():
        first = None
        while peek() is not None and peek() not in '|)':
            f = star()
            if first is None:
                first = f
            else:
                eps(first[1], f[0]); first = (first[0], f[1])
        if first is None:                     # 空串
            s = nfa.new(); return s, s
        return first

    def star():
        a, b = atom()
        while peek() in ('*', '+', '?'):
            op = rx[pos[0]]; pos[0] += 1
            s, t = nfa.new(), nfa.new()
            eps(s, a); eps(b, t)
            if op in '*?':
                eps(s, t)
            if op in '*+':
                eps(b, a)
            a, b = s, t
        return a, b

    def atom():
        c = rx[pos[0]]; pos[0] += 1
        if c == '(':
            f = alt(); pos[0] += 1; return f
        if c == '[':
            j = rx.index(']', pos[0]); body = rx[pos[0]:j]; pos[0] = j + 1
            lo, hi = body.split('-')
            return frag_char(lambda ch, lo=lo, hi=hi: lo <= ch <= hi)
        if c == '\\':
            c = rx[pos[0]]; pos[0] += 1
        return frag_char(lambda ch, c=c: ch == c)

    start, end = alt()
    return nfa, start, end


def closure(nfa, S):
    """ε 闭包：不读字就能到的所有状态"""
    S, todo = set(S), list(S)
    while todo:
        q = todo.pop()
        for r in nfa.eps.get(q, []):
            if r not in S:
                S.add(r); todo.append(r)
    return S


def nfa_match(m, s):
    """模拟不确定的自动机：同时站在好几个状态上，一起往前走"""
    nfa, start, end = m
    cur = closure(nfa, {start})
    for ch in s:
        nxt = {t for q in cur for test, t in nfa.edge.get(q, []) if test(ch)}
        cur = closure(nfa, nxt)
        if not cur:
            return False
    return end in cur


CMD = '(go|dig|put) (n|s|e|w)( [1-9][0-9]*)?'


def demo():
    print('第 7 步 · 团团的状态机')
    t = FSM('睡', TUAN)
    evs = ['天黑', '看见你', '看不见', '看见你', '被打', '跑远了', '天亮', '看见你']
    print('\n团团听到的事和它的状态：')
    print('  睡', end='')
    for ev in evs:
        print(f' -{ev}→ {t.feed(ev)}', end='')
    print('\n  （最后一件“看见你”时它在睡觉，表里没有这一格，所以没反应）')
    print('\n能被 3 整除的二进制数：一台只有 3 个状态的自动机')
    for n in (6, 7, 9, 10, 21, 2026):
        s = to_base(n, 2)
        print(f'  {s:>12}（{n}）  自动机说 {"认" if dfa_run(0, {0}, DIV3, s) else "不认"}，n % 3 = {n % 3}')
    m = regex_to_nfa(CMD)
    print(f'\n玩家的命令要符合 {CMD}')
    print(f'  从它造出的自动机有 {m[0].n} 个状态')
    import re
    for c in ['go n', 'dig w 3', 'put s 12', 'go north', 'jump n', 'go n 0', 'dig  e']:
        a = nfa_match(m, c)
        print(f'  {c!r:<12} {"√ 合格" if a else "× 不合格"}' + ('' if a == bool(re.fullmatch(CMD, c)) else '  （和 re 不一样！）'))


#>> 8
# ---------- 第 8 步 · 数路径 ----------
# 从你这儿到那棵树，只往右、往下走，有多少条路？一条一条数太慢；排列组合一下就算出来。
def fact(n):
    r = 1
    for k in range(2, n + 1):
        r *= k
    return r


def perm(n, k):
    """排列：从 n 个里挑 k 个排成一排"""
    r = 1
    for i in range(n, n - k, -1):
        r *= i
    return r


def comb(n, k):
    """组合：从 n 个里挑 k 个，不管顺序"""
    if k < 0 or k > n:
        return 0
    return perm(n, k) // fact(k)


def pascal(rows):
    """帕斯卡三角（杨辉三角）：每个数是它肩上两个数之和"""
    r = [1]
    out = [r]
    for _ in range(rows - 1):
        r = [1] + [r[i] + r[i + 1] for i in range(len(r) - 1)] + [1]
        out.append(r)
    return out


def paths_grid(dx, dy):
    """一张空白方格纸上，只往右和往下，走 dx 步右、dy 步下：一步一步填表"""
    t = [[1] * (dx + 1) for _ in range(dy + 1)]
    for y in range(1, dy + 1):
        for x in range(1, dx + 1):
            t[y][x] = t[y - 1][x] + t[y][x - 1]
    return t[dy][dx]


def shortest_paths(src, dst, ok):
    """岛上从 src 到 dst 的最短路有几条：广度优先，每一格记“最短距离”和“有几条最短路”"""
    dist, ways = {src: 0}, {src: 1}
    q = deque([src])
    while q:
        c = q.popleft()
        for n in nbrs(*c):
            if not ok(*n):
                continue
            if n not in dist:
                dist[n], ways[n] = dist[c] + 1, ways[c]
                q.append(n)
            elif dist[n] == dist[c] + 1:
                ways[n] += ways[c]
    return dist.get(dst), ways.get(dst, 0)


def demo():
    print('第 8 步 · 数路径')
    print('\n帕斯卡三角（第 n 行第 k 个就是 C(n, k)）：')
    for r in pascal(8):
        print('  ' + ' '.join(f'{v:>3}' for v in r).center(48))
    me, tree = start(), (12, 5)
    dx, dy = tree[0] - me[0], tree[1] - me[1]
    print(f'\n从你 {me} 到树 {tree}：要往右 {dx} 步、往下 {dy} 步，一共 {dx + dy} 步。')
    print(f'  在空白方格纸上，只往右往下的路：C({dx + dy}, {dy}) = {comb(dx + dy, dy)}，一格一格填表也是 {paths_grid(dx, dy)}')
    d, w = shortest_paths(me, (11, 5), lambda x, y: tile(x, y) in '.:')
    print(f'  在岛上（只走草和沙）走到树左边那格 (11, 5)：最短 {d} 步，最短的路有 {w} 条')
    print('\n几种数法：')
    print(f'  4 位数字密码：10⁴ = {10 ** 4} 种；4 位小写字母：26⁴ = {26 ** 4} 种')
    print(f'  5 个人排队：5! = {fact(5)} 种；从 10 种方块里挑 3 种排成一排：P(10, 3) = {perm(10, 3)}')
    print(f'  从 10 种方块里挑 3 种（不管顺序）：C(10, 3) = {comb(10, 3)}')
    brute = len({tuple(sorted(c)) for c in itertools.product(range(5), repeat=3)})
    print(f'  从 5 种东西里挑 3 个，可以重复：C(5 + 3 − 1, 3) = {comb(7, 3)}，挨个数也是 {brute}')
    n = 5 ** (W * H)
    print(f'  每格 5 种地形，16 × 10 的地图一共有 5¹⁶⁰ 种：这个数有 {len(str(n))} 位')
    print(f'  二项式定理：(1 + 1)⁸ = C(8,0) + … + C(8,8) = {sum(comb(8, k) for k in range(9))} = 2⁸')


#>> 9
# ---------- 第 9 步 · 容斥和错排 ----------
# 三支火把各照亮一片，合起来照亮了几格？加起来会把重叠的算重，要“减掉两两重叠的、再加回三个都重叠的”。
def lit(cx, cy, r):
    """火把照亮的格子：离它的走格子距离不超过 r（只算陆地）"""
    return setof(lambda x, y: abs(x - cx) + abs(y - cy) <= r and tile(x, y) != '~')


def union_size(sets):
    """容斥原理：|A₁ ∪ … ∪ Aₙ| = 加上单个的 − 两两的交 + 三三的交 − ……"""
    total = 0
    for k in range(1, len(sets) + 1):
        for group in itertools.combinations(sets, k):
            inter = ALL
            for s in group:
                inter &= s
            total += (-1) ** (k + 1) * size(inter)
    return total


def derange(n):
    """错排数：n 个人都不坐自己的位子。D(n) = (n − 1)(D(n − 1) + D(n − 2))"""
    d = [1, 0]
    for k in range(2, n + 1):
        d.append((k - 1) * (d[k - 1] + d[k - 2]))
    return d[n]


def surjections(m, n):
    """从 m 个东西到 n 个东西的满射有几个：容斥，减掉“漏掉某几个”的"""
    return sum((-1) ** k * comb(n, k) * (n - k) ** m for k in range(n + 1))


def demo():
    print('第 9 步 · 容斥和错排')
    A, B, C = lit(5, 3, 3), lit(9, 3, 3), lit(7, 6, 3)
    print(f'\n三支火把各照亮 {size(A)}、{size(B)}、{size(C)} 格（只算陆地）')
    print(f'  加起来 {size(A) + size(B) + size(C)}，两两重叠 {size(A & B)}、{size(A & C)}、{size(B & C)}，三个都照到 {size(A & B & C)}')
    print(f'  容斥原理算出：{union_size([A, B, C])} 格；直接数并集：{size(A | B | C)} 格')
    show(lambda x, y: ('3' if A & B & C & bit(x, y) else '2' if ((A & B) | (A & C) | (B & C)) & bit(x, y) else '1' if (A | B | C) & bit(x, y) else None), '  （数字是被几支火把照到）')
    print('\n错排：开局时 n 个玩家打乱出生点，没有一个人回到自己原来的点，有几种？')
    for n in range(1, 9):
        brute = sum(all(p[i] != i for i in range(n)) for p in itertools.permutations(range(n))) if n <= 7 else '—'
        print(f'  n = {n}：公式 {derange(n):>5}，挨个试 {brute!s:>5}，占所有排列的 {derange(n) / fact(n):.4f}')
    print(f'  越来越接近 1/e = {1 / math.e:.4f}')
    print('\n满射：5 样东西放进 3 个箱子，每个箱子都不空，有几种放法？')
    brute = sum(len(set(f)) == 3 for f in itertools.product(range(3), repeat=5))
    print(f'  容斥公式 {surjections(5, 3)}，挨个试 {brute}')
    print('\n鸽笼原理：160 格放进 97 个编号里，至少有一个编号上挤了 ⌈160 / 97⌉ =', -(-160 // 97), '格')


#>> 10
# ---------- 第 10 步 · 铺木板 ----------
# 一座长 n 格的桥，用长 1 格和长 2 格的木板铺满，有几种铺法？先铺最后一块：
# 最后是 1 格的，前面有 f(n − 1) 种；最后是 2 格的，前面有 f(n − 2) 种。这就是递推。
CALLS = [0]


def planks_slow(n):
    """直接照递推式写的递归：会把同样的事算很多遍"""
    CALLS[0] += 1
    if n <= 1:
        return 1
    return planks_slow(n - 1) + planks_slow(n - 2)


def planks(n):
    """从小往大填表：只要记住最后两个数"""
    a, b = 1, 1
    for _ in range(n - 1):
        a, b = b, a + b
    return b if n >= 1 else 1


def binet(n):
    """比内公式：用无理数写出的通项。fib(n) = (φⁿ − ψⁿ) / √5，这里 planks(n) = fib(n + 1)"""
    phi, psi = (1 + 5 ** 0.5) / 2, (1 - 5 ** 0.5) / 2
    return round((phi ** (n + 1) - psi ** (n + 1)) / 5 ** 0.5)


def solve2(c1, c2, a0, a1):
    """二阶线性递推 aₙ = c1·aₙ₋₁ + c2·aₙ₋₂：特征方程 x² = c1·x + c2 的两个整数根 r、s，
    通项 aₙ = A·rⁿ + B·sⁿ，用 a0、a1 解出 A、B（这里只处理两个不同整数根的情况）"""
    for r in range(-50, 51):
        if r * r == c1 * r + c2:
            s = c1 - r
            if s != r:
                B = Fraction(a1 - a0 * r, s - r)
                return r, s, a0 - B, B
    return None


def series_mul(a, b, N):
    """两个幂级数（系数列表）相乘，只留到 x^N"""
    out = [0] * (N + 1)
    for i, x in enumerate(a[:N + 1]):
        if x:
            for j, y in enumerate(b[:N + 1 - i]):
                out[i + j] += x * y
    return out


def coin_ways(coins, N):
    """生成函数：每种硬币贡献 1 + x^c + x^2c + …，乘起来，x^N 的系数就是凑出 N 的方法数"""
    g = [1] + [0] * N
    for c in coins:
        g = series_mul(g, [1 if k % c == 0 else 0 for k in range(N + 1)], N)
    return g


def catalan(n):
    return comb(2 * n, n) // (n + 1)


def brackets(n):
    """挨个生成 n 对括号的合法排法（递归）"""
    out = []

    def go(s, op, cl):
        if len(s) == 2 * n:
            out.append(s); return
        if op < n:
            go(s + '(', op + 1, cl)
        if cl < op:
            go(s + ')', op, cl + 1)
    go('', 0, 0)
    return out


def demo():
    print('第 10 步 · 铺木板')
    print('\n桥长 n 格，用 1 格和 2 格的木板铺：')
    for n in range(1, 11):
        print(f'  n = {n:>2}：{planks(n):>4} 种')
    for n in (20, 25, 30):
        CALLS[0] = 0
        planks_slow(n)
        print(f'  直接递归算 n = {n}：调用了 {CALLS[0]:>8} 次；填表只要循环 {n - 1} 次')
    bad = next(n for n in range(200) if binet(n) != planks(n))
    print(f'  比内公式用小数算，从 n = {bad} 开始出错（浮点数只有 53 位有效数字）；planks({bad}) = {planks(bad)}')
    r, s, A, B = solve2(5, -6, 2, 5)
    print(f'\naₙ = 5aₙ₋₁ − 6aₙ₋₂，a₀ = 2，a₁ = 5：特征根 {r} 和 {s}，aₙ = {A}·{r}ⁿ + {B}·{s}ⁿ')
    a = [2, 5]
    for k in range(2, 8):
        a.append(5 * a[-1] - 6 * a[-2])
    print('  递推算的前 8 项：', a)
    print('  通项算的前 8 项：', [int(A * r ** k + B * s ** k) for k in range(8)])
    g = coin_ways([1, 2, 5], 12)
    print('\n用 1、2、5 分硬币凑钱（生成函数 1/((1 − x)(1 − x²)(1 − x⁵)) 的系数）：')
    print('  ' + '，'.join(f'{n} 分 {g[n]} 种' for n in range(0, 13)))
    print('\n卡特兰数：n 对括号的合法排法')
    for n in range(1, 7):
        print(f'  n = {n}：公式 C(2n, n)/(n + 1) = {catalan(n):>3}，挨个生成 {len(brackets(n)):>3}' + (f'  例如 {brackets(n)}' if n <= 3 else ''))


#>> 11
# ---------- 第 11 步 · 走遍每条路 ----------
# 岛上有几个地方，地方之间有路。能不能每条路恰好走一次？欧拉在 1736 年给出了答案：看每个地方连着几条路。
PLACES = ['家', '树林', '石场', '沙滩', '湖边', '码头']
ROADS = [('家', '树林'), ('家', '石场'), ('家', '湖边'), ('树林', '石场'), ('树林', '沙滩'),
         ('石场', '湖边'), ('沙滩', '码头'), ('湖边', '码头'), ('树林', '湖边')]


def degrees(V, E):
    d = {v: 0 for v in V}
    for a, b in E:
        d[a] += 1
        d[b] += 1
    return d


def euler_path(V, E):
    """希尔霍尔策算法：奇数度的点有 0 个或 2 个才有欧拉路；从奇数点出发，走不动就退回来接上"""
    d = degrees(V, E)
    odd = [v for v in V if d[v] % 2]
    if len(odd) not in (0, 2):
        return None
    adj = {v: [] for v in V}
    for i, (a, b) in enumerate(E):
        adj[a].append((b, i))
        adj[b].append((a, i))
    used, stack, path = [False] * len(E), [odd[0] if odd else V[0]], []
    while stack:
        v = stack[-1]
        while adj[v] and used[adj[v][-1][1]]:
            adj[v].pop()
        if adj[v]:
            w, i = adj[v].pop()
            used[i] = True
            stack.append(w)
        else:
            path.append(stack.pop())
    return path[::-1]


def two_color(V, E):
    """二分图检查：广度优先，邻居涂另一种颜色；碰到同色的邻居就不是二分图"""
    adj = {v: [] for v in V}
    for a, b in E:
        adj[a].append(b)
        adj[b].append(a)
    col = {}
    for s in V:
        if s in col:
            continue
        col[s] = 0
        q = deque([s])
        while q:
            v = q.popleft()
            for w in adj[v]:
                if w not in col:
                    col[w] = 1 - col[v]; q.append(w)
                elif col[w] == col[v]:
                    return None, (v, w)
    return col, None


def regions():
    """按地形把岛分成一片一片（第 5 步的等价类，这里用广度优先，快得多），返回 {格子: 片号}"""
    rid, k = {}, 0
    for c in cells():
        if c in rid:
            continue
        t = tile(*c)
        q = deque([c]); rid[c] = k
        while q:
            v = q.popleft()
            for n in nbrs(*v):
                if 0 <= n[0] < W and 0 <= n[1] < H and n not in rid and tile(*n) == t:
                    rid[n] = k; q.append(n)
        k += 1
    return rid, k


def color_graph(n, edges, k):
    """回溯：用不超过 k 种颜色给 n 个点涂色，相邻的不同色"""
    adj = [set() for _ in range(n)]
    for a, b in edges:
        adj[a].add(b); adj[b].add(a)
    order = sorted(range(n), key=lambda v: -len(adj[v]))
    col = [-1] * n

    def go(i):
        if i == n:
            return True
        v = order[i]
        for c in range(k):
            if all(col[w] != c for w in adj[v]):
                col[v] = c
                if go(i + 1):
                    return True
        col[v] = -1
        return False
    return col if go(0) else None


def spanning_trees(V, E):
    """挨个试：从 E 里挑 |V| − 1 条边，连通而且没有圈的就是一棵生成树"""
    cnt = 0
    for es in itertools.combinations(E, len(V) - 1):
        parent = {v: v for v in V}

        def find(x):
            while parent[x] != x:
                x = parent[x]
            return x
        ok = True
        for a, b in es:
            ra, rb = find(a), find(b)
            if ra == rb:
                ok = False; break
            parent[ra] = rb
        cnt += ok
    return cnt


def demo():
    print('第 11 步 · 走遍每条路')
    d = degrees(PLACES, ROADS)
    print('\n岛上的路：', '，'.join(f'{a}—{b}' for a, b in ROADS))
    print('  每个地方连着几条路：', '，'.join(f'{v} {d[v]}' for v in PLACES))
    print(f'  度数加起来 {sum(d.values())} = 2 × 路数 {len(ROADS)}（握手定理）')
    p = euler_path(PLACES, ROADS)
    print('  奇数度的地方：', [v for v in PLACES if d[v] % 2], '→ 欧拉路：', ' → '.join(p) if p else '没有')
    more = ROADS + [('沙滩', '湖边')]
    print('  再修一条“沙滩—湖边”：奇数度的地方', [v for v in PLACES if degrees(PLACES, more)[v] % 2], '→', '有欧拉路' if euler_path(PLACES, more) else '没有欧拉路（奇数度的地方有 4 个）')
    walk = [c for c in cells() if tile(*c) in '.:']
    ws = set(walk)
    E = [(a, b) for a in walk for b in nbrs(*a) if b in ws and a < b]
    col, bad = two_color(walk, E)
    print(f'\n岛上能走的格子当成图：{len(walk)} 个点、{len(E)} 条边。二分图吗？{"是：像国际象棋盘一样涂两种颜色" if col else "不是"}')
    tri = [('a', 'b'), ('b', 'c'), ('c', 'a')]
    print('  三角形 a—b—c—a 是二分图吗？', '是' if two_color(['a', 'b', 'c'], tri)[0] else f'不是，{two_color(["a", "b", "c"], tri)[1]} 两头同色（奇数长的圈）')
    rid, n = regions()
    adjr = {(min(rid[a], rid[b]), max(rid[a], rid[b])) for a in cells() for b in nbrs(*a) if 0 <= b[0] < W and 0 <= b[1] < H and rid[a] != rid[b]}
    for k in (2, 3, 4):
        c = color_graph(n, adjr, k)
        print(f'  岛按地形分成 {n} 片，相邻的 {len(adjr)} 对片涂不同颜色：{k} 种颜色' + ('够了' if c else '不够'))
        if c:
            show(lambda x, y: 'ABCD'[c[rid[(x, y)]]])
            break
    K4 = ['1', '2', '3', '4']
    print(f'\n4 个点两两相连（K₄）有几棵生成树？挨个试：{spanning_trees(K4, list(itertools.combinations(K4, 2)))}，凯莱公式 4^(4−2) = {4 ** 2}')
    print(f'  岛上的路网有几棵生成树？{spanning_trees(PLACES, ROADS)}')


#>> 12
# ---------- 第 12 步 · 两只水桶 ----------
# 只有一只 3 升的桶和一只 5 升的桶，怎样量出 4 升水？能量出哪些量，由 3 和 5 的最大公约数决定。
def gcd(a, b):
    """欧几里得算法：gcd(a, b) = gcd(b, a mod b)"""
    while b:
        a, b = b, a % b
    return a


def gcd_steps(a, b):
    out = []
    while b:
        out.append(f'{a} = {a // b} × {b} + {a % b}')
        a, b = b, a % b
    return a, out


def egcd(a, b):
    """扩展欧几里得：返回 (g, x, y)，使 a·x + b·y = g = gcd(a, b)（贝祖等式）"""
    if b == 0:
        return a, 1, 0
    g, x, y = egcd(b, a % b)
    return g, y, x - (a // b) * y


def jugs(A, B, goal):
    """两只桶的所有状态 (a, b) 做广度优先：装满、倒空、互相倒。找最少的步骤量出 goal"""
    start_s = (0, 0)
    prev, q = {start_s: None}, deque([start_s])
    while q:
        a, b = s = q.popleft()
        if goal in (a, b):
            path = []
            while s:
                path.append(s); s = prev[s]
            return path[::-1]
        pour_ab, pour_ba = min(a, B - b), min(b, A - a)
        for t in [(A, b), (a, B), (0, b), (a, 0), (a - pour_ab, b + pour_ab), (a + pour_ba, b - pour_ba)]:
            if t not in prev:
                prev[t] = s; q.append(t)
    return None


def demo():
    print('第 12 步 · 两只水桶')
    g, steps = gcd_steps(1071, 462)
    print('\n欧几里得算法：gcd(1071, 462)')
    for s in steps:
        print('  ' + s)
    print('  最大公约数是', g)
    g, x, y = egcd(240, 46)
    print(f'\n扩展欧几里得：240 × ({x}) + 46 × ({y}) = {240 * x + 46 * y} = gcd(240, 46)')
    for A, B, goal in [(3, 5, 4), (4, 9, 6), (6, 9, 4)]:
        p = jugs(A, B, goal)
        print(f'\n{A} 升和 {B} 升的桶量 {goal} 升（gcd = {gcd(A, B)}）：', end='')
        if p:
            print(f'{len(p) - 1} 步')
            print('  ' + ' → '.join(f'({a},{b})' for a, b in p))
        else:
            print(f'做不到：两只桶能量出的量都是 {gcd(A, B)} 的倍数，{goal} 不是')
    print(f'\n两只团团巡逻：一只 6 步一圈，一只 10 步一圈，每隔 lcm(6, 10) = 6 × 10 / gcd = {6 * 10 // gcd(6, 10)} 步在起点碰头')
    fibs = [1, 1]
    while fibs[-1] < 200:
        fibs.append(fibs[-1] + fibs[-2])
    a, b = fibs[-2], fibs[-3]
    print(f'  200 以内，让欧几里得算法走最多步的一对数里有 ({a}, {b})：相邻的斐波那契数，{len(gcd_steps(a, b)[1])} 步（拉梅定理）')


#>> 13
# ---------- 第 13 步 · 种子和周期 ----------
# 钟面上 23 点再过 3 小时是 2 点：只看余数的算术叫“同余”。用它可以算模逆元、快速幂、中国剩余定理，
# 还能做一个“伪随机数生成器”：同一个种子，永远造出同一张岛。
def modinv(a, m):
    """模逆元：a·x ≡ 1 (mod m)，有解当且仅当 gcd(a, m) = 1"""
    g, x, _ = egcd(a % m, m)
    if g != 1:
        return None
    return x % m


def powmod(a, e, m):
    """快速幂（模 m 版）：第 3 步的不变式，每一步都取余，数永远不会变大"""
    r, a, k = 1, a % m, 0
    while e:
        if e & 1:
            r = r * a % m; k += 1
        a = a * a % m; e >>= 1; k += 1
    return r, k


def crt(rs, ms):
    """中国剩余定理：x ≡ rs[i] (mod ms[i])，模数两两互质时在 0 到 M − 1 里有唯一解"""
    M = 1
    for m in ms:
        M *= m
    x = 0
    for r, m in zip(rs, ms):
        Mi = M // m
        x += r * Mi * modinv(Mi, m)
    return x % M, M


class LCG:
    """线性同余生成器：x ← (a·x + c) mod m。参数取自一本常见的教科书（m = 2³²）"""
    def __init__(self, seed, a=1664525, c=1013904223, m=2 ** 32):
        self.x, self.a, self.c, self.m = seed % m, a, c, m

    def next(self):
        self.x = (self.a * self.x + self.c) % self.m
        return self.x

    def rand(self):
        return self.next() / self.m


def period(a, c, m, seed=0):
    x, seen = seed, {}
    for k in range(m + 1):
        if x in seen:
            return k - seen[x]
        seen[x] = k
        x = (a * x + c) % m


def make_island(seed):
    """用种子造一张岛：中间更可能是陆地，边上一圈是水"""
    g = LCG(seed)
    rows = []
    for y in range(H):
        row = ''
        for x in range(W):
            if x in (0, W - 1) or y in (0, H - 1):
                row += '~'; continue
            d = ((x - 7.5) / 7) ** 2 + ((y - 4.5) / 4.2) ** 2
            u = g.rand()
            if u < d * 0.9:
                row += '~'
            else:
                v = g.rand()
                row += '.' if v < .7 else 'T' if v < .82 else '#' if v < .92 else ':'
        rows.append(row)
    return rows


def demo():
    print('第 13 步 · 种子和周期')
    print(f'\n钟面：23 点过 3 小时是 {(23 + 3) % 24} 点；游戏里一天 24000 刻，第 100000 刻是当天的第 {100000 % 24000} 刻')
    print(f'模逆元：3 × {modinv(3, 7)} ≡ 1 (mod 7)；4 在模 8 下没有逆元：{modinv(4, 8)}')
    r, k = powmod(3, 200, 1000)
    print(f'快速幂：3²⁰⁰ mod 1000 = {r}，只做了 {k} 次乘法（Python 自带的 pow(3, 200, 1000) = {pow(3, 200, 1000)}）')
    x, M = crt([2, 3, 2], [3, 5, 7])
    print(f'\n《孙子算经》“物不知数”：三三数之剩二，五五数之剩三，七七数之剩二 → {x}（每隔 {M} 一个解）')
    print(f'三只团团巡逻：分别 4、7、9 步一圈，现在在第 1、4、0 步；再过几步同时回到起点？')
    first = next(t for t in range(1, 1000) if (1 + t) % 4 == 0 and (4 + t) % 7 == 0 and t % 9 == 0)
    print(f'  要 t ≡ 3 (mod 4)、t ≡ 3 (mod 7)、t ≡ 0 (mod 9)：中国剩余定理给出 {crt([3, 3, 0], [4, 7, 9])[0]}，挨个试也是 {first}')
    print('\n线性同余生成器的周期（m = 16）：')
    for a, c in [(5, 3), (5, 2), (3, 3), (1, 1), (4, 1)]:
        print(f'  a = {a}，c = {c}：周期 {period(a, c, 16)}' + ('（满周期：c 是奇数，a − 1 是 4 的倍数）' if period(a, c, 16) == 16 else ''))
    for seed in (2026, 7):
        print(f'\n种子 {seed} 造的岛：')
        for r in make_island(seed):
            print('  ' + r)
    print('  两次用种子 2026 造的岛一样吗？', make_island(2026) == make_island(2026))


#>> 14
# ---------- 第 14 步 · 签名的存档 ----------
# 排行榜上的分数存在本地文件里，谁都能改。给存档签个名：只有拿着私钥的人能签，谁都能用公钥验。
# 这里的 RSA 只有 128 位左右，是教学用的玩具；真正的程序用 2048 位以上，并且用标准库 ssl 或现成的密码库。
import hashlib


def sieve(n):
    """埃拉托斯特尼筛：从 2 开始，把每个质数的倍数划掉"""
    is_p = bytearray([1]) * (n + 1)
    is_p[0] = is_p[1] = 0
    for p in range(2, math.isqrt(n) + 1):
        if is_p[p]:
            is_p[p * p::p] = bytearray(len(range(p * p, n + 1, p)))
    return [i for i in range(n + 1) if is_p[i]]


def fermat_test(n, bases=(2, 3, 5, 7)):
    return all(pow(a, n - 1, n) == 1 for a in bases if a % n)


def miller_rabin(n, rng=None, rounds=20):
    """米勒-拉宾：n − 1 = 2ˢ·d，看 a^d、a^(2d)、…… 里有没有“不该出现的 1 的平方根”"""
    if n < 4:
        return n in (2, 3)
    if n % 2 == 0:
        return False
    s, d = 0, n - 1
    while d % 2 == 0:
        s += 1; d //= 2
    rng = rng or random.Random(1)
    for _ in range(rounds):
        a = rng.randrange(2, n - 1)
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def phi(n):
    """欧拉函数：1 到 n 里和 n 互质的数有几个"""
    r, m = n, n
    for p in range(2, math.isqrt(m) + 1):
        if m % p == 0:
            while m % p == 0:
                m //= p
            r -= r // p
    if m > 1:
        r -= r // m
    return r


def gen_prime(bits, rng):
    while True:
        n = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        if miller_rabin(n, rng):
            return n


def rsa_keys(bits, seed):
    rng = random.Random(seed)       # 固定种子只是为了每次运行结果一样；真的密钥要用 secrets 模块
    e = 65537
    while True:
        p, q = gen_prime(bits, rng), gen_prime(bits, rng)
        if p != q and math.gcd(e, (p - 1) * (q - 1)) == 1:
            break
    n, phin = p * q, (p - 1) * (q - 1)
    d = modinv(e, phin)
    return (n, e), (n, d), (p, q)


def digest(data, n):
    """把存档的内容压成一个比 n 小的数（散列）"""
    return int.from_bytes(hashlib.sha256(data.encode('utf-8')).digest(), 'big') % n


def sign(data, priv):
    n, d = priv
    return pow(digest(data, n), d, n)


def verify(data, sig, pub):
    n, e = pub
    return pow(sig, e, n) == digest(data, n)


def demo():
    print('第 14 步 · 签名的存档')
    ps = sieve(100000)
    print(f'\n筛法：10 万以内有 {len(ps)} 个质数（n / ln n 估计 {100000 / math.log(100000):.0f} 个），最大的是 {ps[-1]}')
    print(f'  前 15 个：{ps[:15]}')
    print(f'\n费马小定理：a^(p−1) ≡ 1 (mod p)。2^(101−1) mod 101 = {pow(2, 100, 101)}')
    print(f'  561 = 3 × 11 × 17 不是质数，可它骗过了费马测试（底数 2、5、7）：{fermat_test(561, (2, 5, 7))}')
    print(f'  米勒-拉宾识破了它：{miller_rabin(561)}；10⁹ + 7 是质数吗？{miller_rabin(10 ** 9 + 7)}')
    print(f'  欧拉函数：φ(12) = {phi(12)}，φ(101) = {phi(101)}；欧拉定理 7^φ(12) mod 12 = {pow(7, phi(12), 12)}')
    pub, priv, (p, q) = rsa_keys(64, 2026)
    print(f'\n生成 RSA 钥匙（每个质数 64 位）：')
    print(f'  p = {p}\n  q = {q}\n  n = p × q = {pub[0]}（{pub[0].bit_length()} 位）\n  公钥 e = {pub[1]}，私钥 d = {priv[1]}')
    m = int.from_bytes('团团'.encode('utf-8'), 'big')
    c = pow(m, pub[1], pub[0])
    back = pow(c, priv[1], priv[0])
    print(f'  加密“团团”：明文的数 {m} → 密文 {c} → 解密 {back.to_bytes((back.bit_length() + 7) // 8, "big").decode("utf-8")}')
    save = '玩家=小格；木头=12；石头=5；最快通关=93 秒'
    sig = sign(save, priv)
    print(f'\n存档：{save}\n  签名：{sig}')
    print(f'  用公钥验：{verify(save, sig, pub)}')
    cheat = save.replace('93', '9')
    print(f'  有人把通关时间改成 9 秒：{verify(cheat, sig, pub)}（签名对不上，改过的存档被发现了）')


#>> 15
# ---------- 第 15 步 · 随机走和蒙特卡洛 ----------
# 团团不再直直地走：每一步从能走的邻居里随便挑一个。它会走到哪儿？算不清的时候，就让电脑“试很多次”。
import statistics


def walkable(x, y):
    return tile(x, y) in '.:'


WALK = [c for c in cells() if walkable(*c)]
NB = {c: [n for n in nbrs(*c) if walkable(*n)] for c in WALK}
TUAN0 = (3, 7)                                     # 团团的窝


def random_walk(start, steps, rng):
    path = [start]
    for _ in range(steps):
        path.append(rng.choice(NB[path[-1]]))
    return path


def heat(counts, total):
    """把访问次数画成 0—9 的“热度”"""
    top = max(counts.values())
    return lambda x, y: str(min(9, counts[(x, y)] * 10 // (top + 1))) if (x, y) in counts else None


def dice_exact():
    """两个骰子点数之和：36 种等可能的情况，一个一个数"""
    c = Counter(a + b for a in range(1, 7) for b in range(1, 7))
    return {s: Fraction(c[s], 36) for s in range(2, 13)}


def estimate_pi(n, rng):
    """往一个 1 × 1 的正方形里随便扔 n 个点，落在四分之一圆里的比例 ≈ π/4"""
    hit = sum(1 for _ in range(n) if rng.random() ** 2 + rng.random() ** 2 <= 1)
    return 4 * hit / n


def demo():
    print('第 15 步 · 随机走和蒙特卡洛')
    rng = random.Random(15)
    ex = dice_exact()
    sim = Counter(rng.randint(1, 6) + rng.randint(1, 6) for _ in range(36000))
    print('\n两个骰子的点数和：古典概型（数等可能的情况）和扔 36000 次的频率')
    for s in range(2, 13):
        print(f'  {s:>2}：{str(ex[s]):>5} = {float(ex[s]):.3f}　扔出来 {sim[s] / 36000:.3f}  ' + '█' * (sim[s] // 300))
    path = random_walk(TUAN0, 2000, rng)
    cnt = Counter(path)
    print(f'\n团团从窝 {TUAN0} 出发随便走 2000 步，去过 {len(cnt)} / {len(WALK)} 格；每格的“热度”（0—9）：')
    show(heat(cnt, len(path)))
    print('\n蒙特卡洛：扔点估计 π')
    for n in (100, 1000, 10000, 100000):
        e = estimate_pi(n, rng)
        print(f'  扔 {n:>6} 个点：π ≈ {e:.4f}，误差 {abs(e - math.pi):.4f}')
    me, trials, hit = start(), 2000, 0
    for _ in range(trials):
        if me in random_walk(TUAN0, 30, rng):
            hit += 1
    print(f'\n团团 30 步之内碰巧走到你那一格的机会：试 {trials} 次，{hit} 次碰到，约 {hit / trials:.1%}')


#>> 16
# ---------- 第 16 步 · 迷雾里的团团 ----------
# 起了雾，看不见团团。每一回合你能“听”一下：它离你近（3 步以内）的时候，十次有九次能听到动静；
# 离得远的时候，也有两成的时候会听错。贝叶斯公式告诉我们：听到（或没听到）以后，团团在每一格的可能性该怎样改。
P_HEAR_NEAR, P_HEAR_FAR = 0.9, 0.2


def bayes_disease(prior, sens, false_pos):
    """经典的例子：先验 prior，查对的概率 sens，误报的概率 false_pos；查出阳性以后真有病的概率"""
    p_pos = prior * sens + (1 - prior) * false_pos            # 全概率公式
    return prior * sens / p_pos


def predict(belief):
    """团团随便走了一步：每一格的可能性平均分给它的邻居（全概率公式）"""
    nb = {c: 0.0 for c in WALK}
    for c, p in belief.items():
        for n in NB[c]:
            nb[n] += p / len(NB[c])
    return nb


def update(belief, heard, me):
    """听到动静（或没听到）以后，用贝叶斯公式改：新的 ∝ 旧的 × 似然"""
    post = {}
    for c, p in belief.items():
        near = dist(c, me) <= 3
        like = (P_HEAR_NEAR if near else P_HEAR_FAR) if heard else (1 - P_HEAR_NEAR if near else 1 - P_HEAR_FAR)
        post[c] = p * like
    z = sum(post.values())
    return {c: v / z for c, v in post.items()}


def demo():
    print('第 16 步 · 迷雾里的团团')
    print('\n先算一个经典的：一千人里有一人得病，检查查得出 99% 的病人，可也会把 5% 的健康人误报成阳性。')
    print(f'  查出阳性，真得病的概率 = {bayes_disease(0.001, 0.99, 0.05):.3%}（大多数阳性是误报！）')
    print(f'  再查一次又是阳性：{bayes_disease(bayes_disease(0.001, 0.99, 0.05), 0.99, 0.05):.1%}')
    rng = random.Random(16)
    me = start()
    belief = {c: 1 / len(WALK) for c in WALK}            # 一开始什么都不知道：每格一样
    tuan = (12, 6)
    print(f'\n迷雾里：团团真正在 {tuan}（你不知道）。你站在 {me}，每回合听一次。')
    for t in range(1, 9):
        tuan = rng.choice(NB[tuan])
        belief = predict(belief)
        near = dist(tuan, me) <= 3
        heard = rng.random() < (P_HEAR_NEAR if near else P_HEAR_FAR)
        belief = update(belief, heard, me)
        best = max(belief, key=belief.get)
        p_near = sum(p for c, p in belief.items() if dist(c, me) <= 3)
        print(f'  第 {t} 回合：{"听到了" if heard else "没听到"}；团团在 3 步以内的可能性 {p_near:.0%}；'
              f'最可能在 {best}（{belief[best]:.1%}）；它其实在 {tuan}')
    show(lambda x, y: ('团' if (x, y) == tuan else '你' if (x, y) == me else str(min(9, int(belief[(x, y)] * 200)))) if (x, y) in belief else None,
         '  最后的“相信程度”（每格的可能性 × 200，取整，最多 9）：')


#>> 17
# ---------- 第 17 步 · 掉落和期望 ----------
# 挖一棵树，十次里大约掉一次苹果。挖 20 棵掉几个？要挖多少棵才掉第一个？五种东西都集齐平均要挖多少次？
def binom_pmf(n, p, k):
    return comb(n, k) * p ** k * (1 - p) ** (n - k)


def mean_var(xs):
    m = sum(xs) / len(xs)
    return m, sum((x - m) ** 2 for x in xs) / len(xs)


def coupon_exact(n):
    """集齐 n 种（每种机会一样）平均要抽 n × (1 + 1/2 + … + 1/n) 次"""
    return n * sum(Fraction(1, k) for k in range(1, n + 1))


def birthday(n, days=365):
    """n 个人里至少两人同一天生日的概率：1 − 都不同的概率"""
    p = 1.0
    for k in range(n):
        p *= (days - k) / days
    return 1 - p


def demo():
    print('第 17 步 · 掉落和期望')
    rng = random.Random(17)
    n, p = 20, 0.1
    sims = [sum(rng.random() < p for _ in range(n)) for _ in range(20000)]
    sc = Counter(sims)
    print(f'\n挖 {n} 棵树，每棵掉苹果的机会 {p}：掉几个？（二项分布）')
    for k in range(0, 7):
        print(f'  {k} 个：公式 {binom_pmf(n, p, k):.3f}　模拟 {sc[k] / len(sims):.3f}  ' + '█' * int(binom_pmf(n, p, k) * 60))
    m, v = mean_var(sims)
    print(f'  期望 np = {n * p}，方差 np(1 − p) = {n * p * (1 - p):.2f}；模拟的平均 {m:.3f}、方差 {v:.3f}')
    waits = []
    for _ in range(20000):
        k = 1
        while rng.random() >= p:
            k += 1
        waits.append(k)
    print(f'\n挖到第一个苹果要挖几棵？（几何分布）期望 1/p = {1 / p:.0f}，模拟平均 {sum(waits) / len(waits):.2f}；挖 30 棵还没掉的机会 (0.9)³⁰ = {0.9 ** 30:.3f}')
    kinds = ['苹果', '树苗', '木棍', '羽毛', '种子']
    runs = []
    for _ in range(20000):
        got, k = set(), 0
        while len(got) < len(kinds):
            got.add(rng.choice(kinds)); k += 1
        runs.append(k)
    print(f'集齐五种掉落（每种机会一样）：期望 5 × (1 + 1/2 + … + 1/5) = {float(coupon_exact(5)):.2f} 次，模拟平均 {sum(runs) / len(runs):.2f} 次')
    fixed = [sum(1 for i, x in enumerate(rng.sample(range(10), 10)) if i == x) for _ in range(20000)]
    print(f'期望的线性性：10 个人打乱站位，平均有几个人站回原位？每人 1/10，加起来 = 1；模拟平均 {sum(fixed) / len(fixed):.3f}')
    print('\n生日问题：')
    for k in (10, 23, 40, 57):
        print(f'  {k} 个人里有两人同一天生日：{birthday(k):.1%}')
    q, need = 1.0, 0                                   # 一个一个加人，“都不同”的概率每次乘上 (N − k)/N
    while 1 - q < 0.5:
        q *= (2 ** 32 - need) / 2 ** 32
        need += 1
    print(f'  32 位的散列值，放到 {need} 个东西时，撞车的机会就过半了（约 √(2³²) 的 1.18 倍）')


#>> 18
# ---------- 第 18 步 · 地形的高度 ----------
# 给岛上每一格一个“高度”。很多小的随机数加起来，会变成钟形（正态分布）；团团多久冒出来一次，是指数分布。
def heights(rng):
    """每格先给一个 0—1 的随机数，再和邻居平均几次，让地形平滑；最后标准化"""
    h = {c: rng.random() for c in cells()}
    for _ in range(3):
        h = {c: (h[c] + sum(h.get(n, h[c]) for n in nbrs(*c))) / 5 for c in cells()}
    vals = list(h.values())
    m, s = statistics.mean(vals), statistics.pstdev(vals)
    return {c: (v - m) / s for c, v in h.items()}


def hist(xs, lo, hi, bins, width=50):
    out = Counter(min(bins - 1, max(0, int((x - lo) / (hi - lo) * bins))) for x in xs)
    top = max(out.values())
    for b in range(bins):
        a = lo + (hi - lo) * b / bins
        print(f'  {a:+.1f} ' + '█' * (out[b] * width // top))


def demo():
    print('第 18 步 · 地形的高度')
    rng = random.Random(18)
    sums = [sum(rng.random() for _ in range(12)) - 6 for _ in range(20000)]
    print('\n12 个 0—1 的随机数加起来再减 6（每个数的分布是平的，加起来却成了钟形）：')
    hist(sums, -3.5, 3.5, 14)
    print(f'  平均 {statistics.mean(sums):+.3f}（理论 0），标准差 {statistics.pstdev(sums):.3f}（理论 1）')
    N = statistics.NormalDist(0, 1)
    for k in (1, 2, 3):
        inside = sum(1 for x in sums if abs(x) <= k) / len(sums)
        print(f'  落在 ±{k} 个标准差以内：模拟 {inside:.3f}，正态分布 {N.cdf(k) - N.cdf(-k):.3f}')
    h = heights(rng)
    print('\n岛的高度（标准化以后：0 是平均，每差 1 是一个标准差；画成 0—9）：')
    show(lambda x, y: str(max(0, min(9, int((h[(x, y)] + 2.5) * 2)))) if tile(x, y) != '~' else None)
    rate = 1 / 20                                      # 平均每 20 回合冒出来一只
    gaps = [rng.expovariate(rate) for _ in range(20000)]
    print(f'\n团团冒出来的间隔（指数分布，平均每 20 回合一只）：模拟平均 {statistics.mean(gaps):.1f} 回合')
    long = [g for g in gaps if g > 30]
    print(f'  等了 30 回合还没来，再等 20 回合以内来的机会：{sum(1 for g in long if g <= 50) / len(long):.3f}；'
          f'从头等 20 回合以内来的机会：{sum(1 for g in gaps if g <= 20) / len(gaps):.3f}（无记忆性：一样！理论 1 − e⁻¹ = {1 - math.exp(-1):.3f}）')


#>> 19
# ---------- 第 19 步 · 跑一千局 ----------
# 一局小游戏：你从家出发，沿最短路走到树旁边去挖树；团团从东南角 (13, 7) 出来，每一步有 q 的机会朝你走，否则随便走。
# 它走到你旁边（或你身上）就算你被抓住。赢的机会是多少？跑一千局，看平均怎样越来越稳。
def bfs_next(src, dst):
    """从 src 往 dst 走最短路，下一步该走哪一格（走不到就原地不动）"""
    prev, q = {src: None}, deque([src])
    while q:
        c = q.popleft()
        if c == dst:
            break
        for n in NB[c]:
            if n not in prev:
                prev[n] = c; q.append(n)
    if dst not in prev or dst == src:
        return src
    c = dst
    while prev[c] != src:
        c = prev[c]
    return c


GOAL = (11, 5)
ROUTE = [start()]
while ROUTE[-1] != GOAL:
    ROUTE.append(bfs_next(ROUTE[-1], GOAL))


GAME_T = (13, 7)                                   # 这一局团团从东南角出来


def play(q, rng, tuan_start=GAME_T):
    """玩一局：赢了返回 1，被抓住返回 0"""
    tuan = tuan_start
    for me in ROUTE[1:]:
        tuan = bfs_next(tuan, me) if rng.random() < q else rng.choice(NB[tuan])
        if dist(tuan, me) <= 1:
            return 0
    return 1


def demo():
    print('第 19 步 · 跑一千局')
    rng = random.Random(19)
    q = 0.5
    print(f'\n你的路线（{len(ROUTE) - 1} 步）：{" → ".join(map(str, ROUTE))}')
    wins, marks = 0, {10, 100, 1000, 10000}
    print(f'团团每步有 {q} 的机会朝你走。赢的比例随着局数增加：')
    for n in range(1, 10001):
        wins += play(q, rng)
        if n in marks:
            p = wins / n
            half = 1.96 * math.sqrt(p * (1 - p) / n)
            print(f'  {n:>5} 局：赢 {wins:>5}，比例 {p:.3f}，大约在 {max(0, p - half):.3f} 到 {min(1, p + half):.3f} 之间（95% 置信区间）' + ('（局数太少，这个估计很粗）' if n < 30 else ''))
    p = wins / 10000
    print(f'\n大数定律：局数越多，比例越稳。切比雪夫不等式保证：100 局的比例偏离真值超过 0.1 的机会不超过 p(1−p)/(100 × 0.1²) = {p * (1 - p) / 1:.2f}')
    means = [sum(play(q, rng) for _ in range(50)) / 50 for _ in range(1000)]
    print(f'\n中心极限定理：每 50 局算一个赢的比例，算 1000 次，这 1000 个比例的分布（钟形）：')
    hist(means, 0.0, 1.0, 20, 40)
    print(f'  平均 {statistics.mean(means):.3f}，标准差 {statistics.pstdev(means):.3f}；理论标准差 √(p(1−p)/50) = {math.sqrt(p * (1 - p) / 50):.3f}')


#>> 20
# ---------- 第 20 步 · 哪种策略更好 ----------
# 给团团换一种更凶的走法（每步 0.6 的机会朝你走），你赢的机会真的变小了吗？还是只是运气？
# 假设检验回答“这个差别是不是巧合”；最大似然从记录里估出看不见的参数。
def two_prop_z(w1, n1, w2, n2):
    """两个比例的差别，换算成“标准差的倍数” z，再算双侧 p 值"""
    p1, p2, p = w1 / n1, w2 / n2, (w1 + w2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se
    return z, 2 * (1 - statistics.NormalDist().cdf(abs(z)))


def chi_square_uniform(xs, bins):
    """卡方检验：落在每个箱子里的个数和“均匀时应有的个数”差多少"""
    c = Counter(min(bins - 1, int(x * bins)) for x in xs)
    e = len(xs) / bins
    return sum((c[b] - e) ** 2 / e for b in range(bins))


def demo():
    print('第 20 步 · 哪种策略更好')
    rng = random.Random(20)
    for n in (50, 400):
        a = sum(play(0.5, rng) for _ in range(n))
        b = sum(play(0.6, rng) for _ in range(n))
        z, pv = two_prop_z(a, n, b, n)
        print(f'\n各玩 {n} 局：团团 0.5 时你赢 {a}（{a / n:.1%}），0.6 时你赢 {b}（{b / n:.1%}）')
        print(f'  z = {z:.2f}，p 值 = {pv:.3f}：' + ('差别不大可能是巧合（p < 0.05），可以说更凶的团团让你更难赢。' if pv < 0.05 else '差别可能只是运气（p ≥ 0.05），局数太少，还不能下结论。'))
    log = [1 if rng.random() < 0.13 else 0 for _ in range(300)]
    k = sum(log)
    print(f'\n最大似然：记录了 300 次挖树，掉了 {k} 个苹果。让“这份记录出现的可能性”最大的 p 是多少？')
    best = max((i / 1000 for i in range(1, 1000)), key=lambda p: k * math.log(p) + (300 - k) * math.log(1 - p))
    print(f'  一个个试 p，似然最大的是 {best:.3f}；公式 k / n = {k / 300:.3f}')
    half = 1.96 * math.sqrt(best * (1 - best) / 300)
    print(f'  95% 置信区间：{best - half:.3f} 到 {best + half:.3f}（真实的 p 是 0.13，我们假装不知道）')
    lcg = LCG(2026)
    xs = [lcg.rand() for _ in range(10000)]
    bad = [(x * 7) % 1 if x < 0.5 else x for x in xs]
    crit = 16.92                                       # 9 个自由度、0.05 水平的临界值
    print(f'\n卡方检验第 13 步的随机数够不够均匀（10 个箱子，临界值 {crit}）：')
    print(f'  LCG：χ² = {chi_square_uniform(xs, 10):.2f} → ' + ('看不出不均匀' if chi_square_uniform(xs, 10) < crit else '不均匀'))
    print(f'  一个故意弄坏的生成器：χ² = {chi_square_uniform(bad, 10):.2f} → ' + ('看不出不均匀' if chi_square_uniform(bad, 10) < crit else '不均匀'))


#>> 21
# ---------- 第 21 步 · 团团的习惯 ----------
# 团团随便走：下一步只看现在在哪儿，不管以前走过哪儿。这叫马尔可夫链。走了很久以后，它在每一格的时间比例会稳定下来。
def step_dist(d, lazy):
    """分布走一步：lazy 时有一半机会原地不动"""
    nd = {c: (d[c] * 0.5 if lazy else 0.0) for c in WALK}
    for c, p in d.items():
        share = p * (0.5 if lazy else 1.0) / len(NB[c])
        for n in NB[c]:
            nd[n] += share
    return nd


def hitting_time(target, iters=3000):
    """从每一格出发，随便走，平均要几步第一次到 target：h(c) = 1 + 平均(h(邻居))，反复代入直到不变"""
    h = {c: 0.0 for c in WALK}
    for _ in range(iters):
        h = {c: 0.0 if c == target else 1 + sum(h[n] for n in NB[c]) / len(NB[c]) for c in WALK}
    return h


def pagerank(V, E, damp=0.85, iters=100):
    out = {v: [b for a, b in E if a == v] + [a for a, b in E if b == v] for v in V}
    r = {v: 1 / len(V) for v in V}
    for _ in range(iters):
        r = {v: (1 - damp) / len(V) + damp * sum(r[u] / len(out[u]) for u in V if v in out[u]) for v in V}
    return r


def demo():
    print('第 21 步 · 团团的习惯')
    d0 = {c: 1.0 if c == TUAN0 else 0.0 for c in WALK}
    E2 = sum(len(NB[c]) for c in WALK)
    pi = {c: len(NB[c]) / E2 for c in WALK}
    for lazy in (False, True):
        d = d0
        for t in range(1, 401):
            d = step_dist(d, lazy)
            if t in (399, 400):
                gap = sum(abs(d[c] - pi[c]) for c in WALK) / 2
                print(f'  {"懒惰版（一半机会不动）" if lazy else "普通版"}走 {t} 步后，和“度数 / 总度数”的差距 {gap:.4f}')
    print('  普通版一直在两种分布之间跳：岛上的格子是二分图（第 11 步），奇数步和偶数步待在不同颜色的格子上。懒惰版就稳定了。')
    rng = random.Random(21)
    cnt = Counter(random_walk(TUAN0, 200000, rng))
    worst = max(WALK, key=lambda c: abs(cnt[c] / 200001 - pi[c]))
    print(f'\n平稳分布：团团待在某一格的时间比例 = 这格的邻居数 / 所有格子的邻居数之和（{E2}）')
    print(f'  走 20 万步数出来的比例和公式最多差 {abs(cnt[worst] / 200001 - pi[worst]):.4f}（在 {worst}）')
    show(lambda x, y: str(len(NB[(x, y)])) if (x, y) in pi else None, '  每格的邻居数（团团最爱待在 4 的地方）：')
    h = hitting_time(start())
    sims = []
    for _ in range(2000):
        c, k = TUAN0, 0
        while c != start():
            c = rng.choice(NB[c]); k += 1
        sims.append(k)
    print(f'\n从窝里随便走，平均要 {h[TUAN0]:.0f} 步才第一次走到你那一格（解方程）；模拟 2000 次平均 {statistics.mean(sims):.0f} 步')
    r = pagerank(PLACES, ROADS)
    print('\n第 11 步那张路网的“网页排名”（随便走，85% 的时候沿路走，15% 的时候随便跳到一个地方）：')
    for v in sorted(PLACES, key=r.get, reverse=True):
        print(f'  {v}：{r[v]:.3f}  ' + '█' * int(r[v] * 100))


#>> 22
# ---------- 第 22 步 · 视线 ----------
# 位置和方向都可以写成一对数（向量）。点积告诉我们两个方向夹角多大：团团只能看见前方 90° 以内的东西；
# 叉积的正负告诉我们在左边还是右边；沿着连线一点一点走过去，碰到树和石头就是被挡住了。
def vsub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def cross(a, b):
    """二维叉积（只取 z 分量）：正说明 b 在 a 的逆时针一侧"""
    return a[0] * b[1] - a[1] * b[0]


def norm(a):
    return math.hypot(a[0], a[1])


def angle(a, b):
    return math.degrees(math.acos(max(-1, min(1, dot(a, b) / (norm(a) * norm(b))))))


def blocked(a, b):
    """从格子 a 的中心到格子 b 的中心画一条线，线经过树或石头就被挡住"""
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 4) + 1
    for k in range(1, n):
        t = k / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        c = (int(round(x)), int(round(y)))
        if c not in (a, b) and tile(*c) in 'T#':
            return c
    return None


def sees(tuan, facing, target, fov=90, reach=8):
    """团团在 tuan、面朝 facing，能看见 target 吗：够近、在视野角度里、没被挡住"""
    d = vsub(target, tuan)
    if d == (0, 0):
        return True, '就在脚下'
    if norm(d) > reach:
        return False, f'太远（{norm(d):.1f} 格 > {reach}）'
    a = angle(facing, d)
    if a > fov / 2:
        return False, f'不在视野里（夹角 {a:.0f}° > {fov // 2}°）'
    b = blocked(tuan, target)
    if b:
        return False, f'被 {NAME[tile(*b)]} {b} 挡住了'
    return True, f'看见了（距离 {norm(d):.1f}，夹角 {a:.0f}°）'


def cos_sim(u, v):
    return dot_n(u, v) / (math.sqrt(dot_n(u, u)) * math.sqrt(dot_n(v, v)))


def dot_n(u, v):
    """任意维的点积"""
    return sum(a * b for a, b in zip(u, v))


def demo():
    print('第 22 步 · 视线')
    a, b = (3, 4), (2, -1)
    print(f'\n向量 a = {a}，b = {b}：a + b = {(a[0] + b[0], a[1] + b[1])}，2a = {(2 * a[0], 2 * a[1])}，|a| = {norm(a)}')
    print(f'  点积 a·b = {dot(a, b)}，夹角 {angle(a, b):.1f}°；叉积 {cross(a, b)}（负的：b 在 a 的顺时针一侧）')
    me = start()
    print(f'\n你在 {me}。团团的视野：前方 90° 以内、8 格以内、不被树和石头挡住。')
    for tuan, facing in [((10, 3), (-1, 0)), ((10, 3), (1, 0)), ((7, 7), (0, -1)), ((2, 3), (1, 0)), ((7, 8), (0, -1)), ((12, 6), (-1, -1))]:
        ok, why = sees(tuan, facing, me)
        print(f'  团团在 {tuan} 面朝 {facing}：{why}')
    seen = setof(lambda x, y: tile(x, y) in '.:' and sees((10, 3), (-1, 0), (x, y))[0])
    print('\n团团在 (10, 3) 面朝西（←）能看见的格子（* 标出）：')
    show(lambda x, y: '团' if (x, y) == (10, 3) else '*' if seen & bit(x, y) else None)
    feats = ['木头', '石头', '煤', '沙子']
    rec = {'木镐': [3, 0, 0, 0], '石镐': [2, 3, 0, 0], '火把': [1, 0, 1, 0], '玻璃': [0, 0, 1, 4], '石剑': [1, 2, 0, 0]}
    print(f'\n把合成配方写成“用了多少{"、".join(feats)}”的向量，用余弦相似度找最像石镐的：')
    for k, v in sorted(rec.items(), key=lambda kv: -cos_sim(rec['石镐'], kv[1])):
        print(f'  {k:<3} {v}  相似度 {cos_sim(rec["石镐"], v):.3f}')


#>> 23
# ---------- 第 23 步 · 转动地图 ----------
# 矩阵是一张数表；矩阵乘向量，就是把一个点搬到新的位置。旋转、缩放、错切、翻转都是矩阵；
# 加一维（齐次坐标）以后，连平移也能写成矩阵。几步变换合起来就是矩阵相乘，顺序不能换。
def matmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0]))] for i in range(len(A))]


def matvec(A, v):
    return [sum(A[i][k] * v[k] for k in range(len(v))) for i in range(len(A))]


def transpose(A):
    return [list(r) for r in zip(*A)]


def eye(n):
    return [[1 if i == j else 0 for j in range(n)] for i in range(n)]


def rot(deg):
    t = math.radians(deg)
    return [[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]]


def scale(sx, sy):
    return [[sx, 0, 0], [0, sy, 0], [0, 0, 1]]


def shear(k):
    return [[1, k, 0], [0, 1, 0], [0, 0, 1]]


def move(tx, ty):
    return [[1, 0, tx], [0, 1, ty], [0, 0, 1]]


def render(M, w=34, h=18, cx=7.5, cy=4.5):
    """把岛按矩阵 M（以岛中心为原点）变换以后画出来：屏幕上每一格，用 M 的逆找回原来是哪一格（最近邻）"""
    Mi = inv3(M)
    out = []
    for sy in range(h):
        row = ''
        for sx in range(w):
            u, v, _ = matvec(Mi, [sx - w / 2 + 0.5, sy - h / 2 + 0.5, 1])
            x, y = int(round(u + cx)), int(round(v + cy))
            row += ISLAND[y][x] if 0 <= x < W and 0 <= y < H else ' '
        out.append(row.rstrip())
    return out


def inv3(M):
    """3 × 3 矩阵的逆：伴随矩阵除以行列式（第 25 步细讲）"""
    a = M
    det = (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
           + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))
    cof = [[(a[(i + 1) % 3][(j + 1) % 3] * a[(i + 2) % 3][(j + 2) % 3] - a[(i + 1) % 3][(j + 2) % 3] * a[(i + 2) % 3][(j + 1) % 3]) for j in range(3)] for i in range(3)]
    return [[cof[j][i] / det for j in range(3)] for i in range(3)]


def demo():
    print('第 23 步 · 转动地图')
    p = [2, 1, 1]
    R90 = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
    print(f'\n点 (2, 1) 转 90°：{matvec(R90, p)[:2]}；放大 2 倍：{matvec(scale(2, 2), p)[:2]}；错切：{matvec(shear(1), p)[:2]}；平移 (5, 0)：{matvec(move(5, 0), p)[:2]}')
    A, B = matmul(move(5, 0), R90), matmul(R90, move(5, 0))
    print(f'  先转后移：{matvec(A, p)[:2]}；先移后转：{matvec(B, p)[:2]}：顺序换了，结果不一样（AB ≠ BA）')
    print(f'  转 30° 再转 60° = 转 90° 吗？{all(abs(x - y) < 1e-12 for r1, r2 in zip(matmul(rot(60), rot(30)), rot(90)) for x, y in zip(r1, r2))}')
    for title, M in [('转 30°（每格画成两个字符宽，所以先把 x 放大 2 倍）', matmul(scale(2, 1), rot(30))),
                     ('错切（像平行四边形一样斜过去）', matmul(scale(2, 1), shear(0.6))),
                     ('左右翻转', matmul(scale(2, 1), [[-1, 0, 0], [0, 1, 0], [0, 0, 1]]))]:
        print('\n' + title + '：')
        for r in render(M):
            if r.strip():
                print('  ' + r)


#>> 24
# ---------- 第 24 步 · 集市的账 ----------
# 岛上的集市不标价，只记着几笔交易。从交易反推每样东西值多少，就是解一组线性方程。
# 高斯消元：把方程排成一张表，一行一行消，用分数算，一点误差都没有。
def gauss(A, b):
    """解 Ax = b。返回 (解, 秩, 状态)：状态是“唯一解”“无穷多解”“无解”；无穷多解时自由变量取 0"""
    n, m = len(A), len(A[0])
    M = [[Fraction(x) for x in row] + [Fraction(bi)] for row, bi in zip(A, b)]
    piv, r = [], 0
    for c in range(m):
        p = next((i for i in range(r, n) if M[i][c] != 0), None)
        if p is None:
            continue
        M[r], M[p] = M[p], M[r]
        M[r] = [x / M[r][c] for x in M[r]]
        for i in range(n):
            if i != r and M[i][c] != 0:
                f = M[i][c]
                M[i] = [x - f * y for x, y in zip(M[i], M[r])]
        piv.append(c)
        r += 1
        if r == n:
            break
    if any(all(x == 0 for x in row[:m]) and row[m] != 0 for row in M):
        return None, r, '无解'
    x = [Fraction(0)] * m
    for i, c in enumerate(piv):
        x[c] = M[i][m]
    return x, r, '唯一解' if r == m else '无穷多解'


def fmt_eq(row, b, names):
    terms = [f'{c}·{v}' for c, v in zip(row, names) if c]
    return ' + '.join(terms) + f' = {b}'


def demo():
    print('第 24 步 · 集市的账')
    names = ['木头', '石头', '煤']
    trades = [([2, 1, 1], 12), ([1, 3, 0], 9), ([0, 2, 3], 16)]
    print('\n集市上记着三笔交易（单位：金币）：')
    for row, b in trades:
        print('  ' + fmt_eq(row, b, names))
    x, r, st = gauss([t[0] for t in trades], [t[1] for t in trades])
    print(f'  消元：{st}，秩 {r}。' + '，'.join(f'{n} {v} 金' for n, v in zip(names, x)))
    two = trades[:2]
    x, r, st = gauss([t[0] for t in two], [t[1] for t in two])
    print(f'\n只有前两笔：{st}（秩 {r} < 3 个未知数），比如煤取 0 时 ' + '，'.join(f'{n} {v}' for n, v in zip(names, x)))
    bad = trades + [([3, 4, 1], 25)]
    x, r, st = gauss([t[0] for t in bad], [t[1] for t in bad])
    print(f'再记一笔“3·木头 + 4·石头 + 1·煤 = 25”：{st}（按前三笔的价钱它应该是 3·3 + 4·2 + 1·4 = 21，账记错了）')
    print('\n第 21 步的首达时间也是一组方程：h(c) = 1 + 邻居的 h 的平均，h(你) = 0。68 个未知数，直接消元：')
    me = start()
    idx = {c: i for i, c in enumerate(WALK)}
    A = [[0] * len(WALK) for _ in WALK]
    bb = [0] * len(WALK)
    for c in WALK:
        i = idx[c]
        A[i][i] = 1
        if c == me:
            continue
        for n in NB[c]:
            A[i][idx[n]] -= Fraction(1, len(NB[c]))
        bb[i] = 1
    x, r, st = gauss(A, bb)
    v = x[idx[TUAN0]]
    print(f'  {st}；从窝 {TUAN0} 出发平均 {v.numerator // v.denominator} 又 {v - v.numerator // v.denominator} 步 ≈ {float(v):.2f} 步（第 21 步反复代入得 187）')


#>> 25
# ---------- 第 25 步 · 点回地图 ----------
# 地图画到屏幕上要经过一个矩阵（放大、转一点、挪到中间）。玩家点了屏幕上的一个像素，是哪一格？
# 用这个矩阵的逆矩阵算回去。行列式告诉我们面积放大了几倍、有没有翻面；它还能数生成树。
def det(A):
    """行列式：消元成上三角，对角线乘起来（交换两行变号）"""
    M = [[Fraction(x) for x in r] for r in A]
    n, s = len(M), Fraction(1)
    for c in range(n):
        p = next((i for i in range(c, n) if M[i][c] != 0), None)
        if p is None:
            return Fraction(0)
        if p != c:
            M[c], M[p] = M[p], M[c]
            s = -s
        s *= M[c][c]
        for i in range(c + 1, n):
            f = M[i][c] / M[c][c]
            M[i] = [x - f * y for x, y in zip(M[i], M[c])]
    return s


def shoelace(poly):
    """多边形面积（鞋带公式）：相邻两点的叉积加起来除以 2"""
    return abs(sum(cross(poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))) / 2


def inside_convex(poly, p):
    """点在凸多边形里：对每一条边，点都在同一侧（叉积同号）"""
    s = [cross(vsub(poly[(i + 1) % len(poly)], poly[i]), vsub(p, poly[i])) for i in range(len(poly))]
    return all(v >= 0 for v in s) or all(v <= 0 for v in s)


def laplacian_trees(V, E):
    """矩阵树定理：拉普拉斯矩阵（度数减邻接）删掉一行一列，行列式就是生成树的个数"""
    i = {v: k for k, v in enumerate(V)}
    L = [[0] * len(V) for _ in V]
    for a, b in E:
        L[i[a]][i[a]] += 1; L[i[b]][i[b]] += 1
        L[i[a]][i[b]] -= 1; L[i[b]][i[a]] -= 1
    return det([row[1:] for row in L[1:]])


def demo():
    print('第 25 步 · 点回地图')
    CAM = matmul(move(320, 200), matmul(rot(15), scale(24, 24)))       # 每格 24 像素、转 15°、挪到屏幕中间
    print(f'\n摄像机矩阵：格子 (x, y) → 屏幕像素。它的行列式 = {inv_det_round(CAM)}（= 24² = 576：面积放大 576 倍，没有翻面）')
    for cell in [(7, 3), (0, 0), (12, 5)]:
        sx, sy, _ = matvec(CAM, [cell[0], cell[1], 1])
        print(f'  格子 {cell} 画在像素 ({sx:.1f}, {sy:.1f})')
    Ci = inv3(CAM)
    for click in [(320, 200), (470, 300), (305, 270)]:
        u, v, _ = matvec(Ci, [click[0], click[1], 1])
        c = (int(round(u)), int(round(v)))
        print(f'  点了像素 {click} → 逆矩阵算回 ({u:.2f}, {v:.2f}) → 第 {c} 格（{NAME.get(tile(*c), "?")}）')
    I = matmul(CAM, Ci)
    print(f'  摄像机矩阵 × 它的逆 = 单位矩阵吗？{all(abs(I[i][j] - (i == j)) < 1e-9 for i in range(3) for j in range(3))}')
    fence = [(3, 2), (9, 2), (11, 5), (8, 8), (4, 6)]
    print(f'\n用 5 根柱子 {fence} 围一块地：鞋带公式算出面积 {shoelace(fence)} 平方格')
    for p in [(7, 4), (2, 2), (10, 7)]:
        print(f'  {p} 在这块地里吗？{inside_convex(fence, p)}')
    print(f'\n解二元一次方程组 2x + y = 5、x − 3y = −1（克拉默法则）：D = {det([[2, 1], [1, -3]])}，'
          f'x = {det([[5, 1], [-1, -3]]) / det([[2, 1], [1, -3]])}，y = {det([[2, 5], [1, -1]]) / det([[2, 1], [1, -3]])}')
    print(f'\n矩阵树定理：第 11 步的路网有 {laplacian_trees(PLACES, ROADS)} 棵生成树（挨个试也是 56）；K₅ 有 {laplacian_trees(list("12345"), list(itertools.combinations("12345", 2)))} 棵（凯莱公式 5³ = 125）')


def inv_det_round(M):
    return round(det([[Fraction(x).limit_denominator(10 ** 6) for x in r] for r in M]))


#>> 26
# ---------- 第 26 步 · 幂迭代 ----------
# 有些方向，矩阵乘上去只伸缩不转向：特征向量；伸缩的倍数是特征值。
# 反复乘同一个矩阵，向量会慢慢转到“最大特征值”的方向上：幂迭代。网页排名、平稳分布都是这样算的。
def power_iter(A, iters=200):
    v = [1.0] * len(A)
    lam = 0
    for _ in range(iters):
        w = matvec(A, v)
        lam = max(w, key=abs)
        v = [x / lam for x in w]
    return lam, v


def eig2(A):
    """2 × 2 矩阵的特征值：λ² − (迹)λ + 行列式 = 0"""
    tr, d = A[0][0] + A[1][1], A[0][0] * A[1][1] - A[0][1] * A[1][0]
    disc = tr * tr - 4 * d
    if disc < 0:
        return None
    return (tr + math.sqrt(disc)) / 2, (tr - math.sqrt(disc)) / 2


def matpow_mod(A, n, m):
    """矩阵快速幂（取模）：第 3 步的不变式，换成矩阵"""
    R = eye(len(A))
    while n:
        if n & 1:
            R = [[x % m for x in r] for r in matmul(R, A)]
        A = [[x % m for x in r] for r in matmul(A, A)]
        n >>= 1
    return R


def demo():
    print('第 26 步 · 幂迭代')
    A = [[2, 1], [1, 2]]
    print(f'\nA = {A}：特征值 {eig2(A)}；A × (1, 1) = {matvec(A, [1, 1])}（伸 3 倍），A × (1, −1) = {matvec(A, [1, -1])}（伸 1 倍）')
    v = [1.0, 0.0]
    for k in range(1, 6):
        v = matvec(A, v)
        print(f'  反复乘 {k} 次：({v[0]:.0f}, {v[1]:.0f})，方向越来越接近 (1, 1)：两个分量之比 {v[0] / v[1]:.4f}')
    print(f'  转 90° 的矩阵有实数特征值吗？{eig2([[0, -1], [1, 0]])}（没有：每个方向都被转走了）')
    P = [[0.8, 0.2], [0.4, 0.6]]
    l1, l2 = eig2(P)
    lam, vv = power_iter(transpose(P))
    print(f'\n第 21 步的天气链：P 的特征值 {l1:.1f} 和 {l2:.1f}。对 Pᵀ 做幂迭代，特征值 {lam:.4f}，特征向量归一化成 ({vv[0] / sum(vv):.4f}, {vv[1] / sum(vv):.4f}) = 平稳分布')
    print(f'  离平稳分布的差距每天乘第二个特征值 {l2:.1f}：10 天后剩 {l2 ** 10:.6f}')
    F = [[1, 1], [1, 0]]
    phi, psi = eig2(F)
    print(f'\n斐波那契矩阵 [[1, 1], [1, 0]] 的特征值 {phi:.6f} 和 {psi:.6f}（就是比内公式里的 φ 和 ψ）')
    big = matpow_mod(F, 10 ** 18, 10 ** 9 + 7)
    print(f'  用矩阵快速幂算第 10¹⁸ 个斐波那契数除以 10⁹ + 7 的余数：{big[0][1]}（只乘了约 120 次）')
    small = matpow_mod(F, 30, 10 ** 12)
    print(f'  检查：第 30 个是 {small[0][1]}，第 10 步的 planks(29) 也是 {planks(29)}')
    d = {c: 1.0 if c == TUAN0 else 0.0 for c in WALK}
    for _ in range(4000):
        d = step_dist(d, True)
    best = max(d, key=d.get)
    print(f'\n团团的懒惰随机走：把分布乘 4000 次转移矩阵（幂迭代；第二大的特征值很接近 1，所以要乘很多次），最大的一格 {best}，比例 {d[best]:.4f}，公式 {len(NB[best]) / sum(len(NB[c]) for c in WALK):.4f}')


#>> 27
# ---------- 第 27 步 · 拟合和压缩 ----------
# 团团跑过的位置记了一串，有点抖。找一条最贴近这些点的直线，就能预测它下一刻在哪：最小二乘。
# 把地形的高度表看成一个矩阵，只留“最重要的几个方向”（奇异值分解），就能用少得多的数大致还原它。
def lstsq_line(ts, xs):
    """最小二乘拟合 x = a + b·t：解法方程 (AᵀA)c = Aᵀx"""
    A = [[1, t] for t in ts]
    At = transpose(A)
    sol, _, _ = gauss(matmul(At, A), matvec(At, xs))
    return float(sol[0]), float(sol[1])


def gram_schmidt(vs):
    out = []
    for v in vs:
        w = list(v)
        for q in out:
            c = dot_n(w, q)
            w = [a - c * b for a, b in zip(w, q)]
        n = math.sqrt(dot_n(w, w))
        out.append([a / n for a in w])
    return out


def top_singular(A, k, iters=100):
    """用幂迭代逐个找最大的奇异值和奇异向量（每找到一个就从矩阵里减掉它）"""
    A = [row[:] for row in A]
    parts = []
    for _ in range(k):
        v = [1.0] * len(A[0])
        for _ in range(iters):
            u = matvec(A, v)
            v = matvec(transpose(A), u)
            n = math.sqrt(dot_n(v, v)) or 1
            v = [x / n for x in v]
        u = matvec(A, v)
        s = math.sqrt(dot_n(u, u))
        u = [x / s for x in u] if s else u
        parts.append((s, u, v))
        A = [[A[i][j] - s * u[i] * v[j] for j in range(len(A[0]))] for i in range(len(A))]
    return parts


def demo():
    print('第 27 步 · 拟合和压缩')
    rng = random.Random(27)
    ts = list(range(10))
    xs = [2 + 0.7 * t + rng.gauss(0, 0.6) for t in ts]
    a, b = lstsq_line(ts, xs)
    print('\n团团往东跑，每回合记一次 x 坐标（有误差）：', [round(x, 1) for x in xs])
    print(f'  最小二乘直线 x = {a:.2f} + {b:.2f}·t（真实的是 2 + 0.70·t）；预测第 15 回合在 x = {a + b * 15:.1f}')
    res = sum((x - (a + b * t)) ** 2 for t, x in zip(ts, xs))
    print(f'  残差平方和 {res:.3f}：换任何别的直线都只会更大（例如 x = 2 + 0.7t：{sum((x - (2 + 0.7 * t)) ** 2 for t, x in zip(ts, xs)):.3f}）')
    Q = gram_schmidt([[1, 1, 0], [1, 0, 1], [0, 1, 1]])
    print('\n格拉姆-施密特把三个向量变成两两垂直的单位向量：')
    for q in Q:
        print('  ' + str([round(x, 4) for x in q]))
    print('  两两点积：', [round(dot_n(Q[i], Q[j]), 10) for i in range(3) for j in range(i + 1, 3)])
    h = heights(random.Random(18))
    Hm = [[h[(x, y)] for x in range(W)] for y in range(H)]
    total = sum(v * v for r in Hm for v in r)
    parts = top_singular(Hm, 4)
    print(f'\n第 18 步的地形高度表：{H} × {W} = {H * W} 个数。奇异值分解，只留前 k 个“方向”：')
    for k in range(1, 5):
        approx = [[sum(s * u[i] * v[j] for s, u, v in parts[:k]) for j in range(W)] for i in range(H)]
        err = sum((Hm[i][j] - approx[i][j]) ** 2 for i in range(H) for j in range(W))
        print(f'  k = {k}：要存 {k * (H + W + 1):>3} 个数，还原出 {1 - err / total:.1%} 的“起伏”（奇异值 {parts[k - 1][0]:.2f}）')
    approx = [[sum(s * u[i] * v[j] for s, u, v in parts[:3]) for j in range(W)] for i in range(H)]
    print('  原来的高度（左）和只用 3 个方向还原的（右），画成 0—9：')
    for y in range(H):
        f = lambda v: str(max(0, min(9, int((v + 2.5) * 2))))
        print('    ' + ''.join(f(Hm[y][x]) for x in range(W)) + '    ' + ''.join(f(approx[y][x]) for x in range(W)))


#>> 28
# ---------- 第 28 步 · 数学引擎 ----------
# 把全书的本事装进一只“聪明的团团”：它用状态机换心情（第 7 步），用视线判断能不能看见你（第 22 步），
# 看不见时在迷雾里用贝叶斯猜你在哪（第 16 步），追的时候走最短路（第 19 步）；
# 你挖树掉东西（第 17 步），结束时存档签名（第 14 步）。先让电脑自己玩一局给你看。
def smart_game(rng, moves, verbose=True):
    me, tuan, facing = start(), GAME_T, (-1, 0)
    fsm = FSM('逛', TUAN)
    belief = {c: (1.0 if c == me else 0.0) for c in WALK}
    bag, log = Counter(), []
    for t, mv in enumerate(moves, 1):
        dx, dy = {'n': (0, -1), 's': (0, 1), 'e': (1, 0), 'w': (-1, 0)}[mv]
        nxt = (me[0] + dx, me[1] + dy)
        if tile(*nxt) == 'T' and rng.random() < 0.5:
            bag[rng.choice(['苹果', '树苗', '木棍'])] += 1
        elif walkable(*nxt):
            me = nxt
        ok, why = sees(tuan, facing, me)
        state = fsm.feed('看见你' if ok else '看不见')
        belief = predict(belief)
        if ok:
            belief = {c: (1.0 if c == me else 0.0) for c in WALK}
        guess = max(belief, key=belief.get)
        target = me if ok else guess
        chase = rng.random() < (0.8 if state == '追' else 0.3)
        step = bfs_next(tuan, target) if chase else rng.choice(NB[tuan])
        if step != tuan:
            facing = vsub(step, tuan)
        tuan = step
        log.append((t, mv, me, tuan, state, ok))
        if verbose:
            print(f'  第 {t:>2} 回合：你走 {mv} → {me}；团团{"看见你了" if ok else "没看见你"}，心情“{state}”，'
                  f'{"直奔你" if state == "追" else "猜你在 " + str(guess)}，走到 {tuan}')
        if dist(me, tuan) <= 1:
            return 'lose', t, bag, log
    return 'win', len(moves), bag, log


def demo():
    print('第 28 步 · 数学引擎')
    plan = 'eeeess' + 'eee' + 'nn' + 'wwww'
    seed = next(s for s in range(1000) if smart_game(random.Random(s), plan, False)[0] == 'win' and sum(smart_game(random.Random(s), plan, False)[2].values()) >= 2)
    print(f'\n电脑替你走：{plan}（去东边那棵树 (12, 5) 挖三下，再回家）。下面是种子 {seed} 的一局：')
    result, t, bag, log = smart_game(random.Random(seed), plan)
    print(f'\n结果：{"平安回家" if result == "win" else "被团团抓住了"}（{t} 回合），背包：{dict(bag) or "空的"}')
    wins = sum(smart_game(random.Random(s), plan, False)[0] == 'win' for s in range(1000))
    lo, hi = wins / 1000 - 1.96 * math.sqrt(wins / 1000 * (1 - wins / 1000) / 1000), wins / 1000 + 1.96 * math.sqrt(wins / 1000 * (1 - wins / 1000) / 1000)
    print(f'同样的走法跑一千局：平安回家 {wins} 局，赢的机会约 {wins / 10:.1f}%（95% 置信区间 {lo:.1%} 到 {hi:.1%}）')
    pub, priv, _ = rsa_keys(64, 2026)
    save = f'玩家=小格；回合={t}；背包={sum(bag.values())}'
    sig = sign(save, priv)
    print(f'存档“{save}”已签名，验证：{verify(save, sig, pub)}')
    print('\n这只团团用到的数学：状态机（第 7 步）、向量和视线（第 22 步）、贝叶斯猜位置（第 16 步）、广度优先找路（第 19 步）、')
    print('  随机数（第 13、15 步）、期望和置信区间（第 17、19 步）、RSA 签名（第 14 步）。')
    try:
        ans = input('\n要不要自己玩一局？（y/n）')
    except EOFError:
        ans = 'n'
    if not ans.strip().lower().startswith('y'):
        print('好的。想玩的时候再运行这个文件，回答 y。')
        return
    cmd = regex_to_nfa('(go )?(n|s|e|w)')
    print('每回合输入一个方向：n 北、s 南、e 东、w 西（也可以写 go n）。走到树上有一半机会挖到东西。空行结束。')
    moves = []
    while True:
        line = input('> ').strip()
        if not line:
            break
        if not nfa_match(cmd, line):
            print('  看不懂这个命令（第 7 步的自动机说不合格）。')
            continue
        moves.append(line[-1])
        result, t, bag, log = smart_game(random.Random(len(moves)), moves, False)
        _, mv, me, tuan, state, ok = log[-1]
        show(lambda x, y: '你' if (x, y) == me else '团' if (x, y) == tuan else ('.' if ISLAND[y][x] == '@' else None))
        print(f'  团团{"看见你了" if ok else "没看见你"}，心情“{state}”。背包：{dict(bag) or "空的"}')
        if result == 'lose':
            print('  被团团抓住了！')
            break


#>> 0
if __name__ == '__main__':
    demo()
