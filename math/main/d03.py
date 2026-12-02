# 第 3 步新写的代码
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
