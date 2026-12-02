# 第 24 步新写的代码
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
