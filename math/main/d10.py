# 第 10 步新写的代码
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
