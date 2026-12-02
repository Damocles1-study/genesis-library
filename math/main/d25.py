# 第 25 步新写的代码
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
