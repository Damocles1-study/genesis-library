# 第 27 步新写的代码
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
