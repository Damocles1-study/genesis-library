# 第 26 步新写的代码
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
