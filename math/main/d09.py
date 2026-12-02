# 第 9 步新写的代码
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
