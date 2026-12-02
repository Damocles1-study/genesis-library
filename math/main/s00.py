# 第 0 步（共 28 步）的完整代码：包含第 0—0 步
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


if __name__ == '__main__':
    demo()
