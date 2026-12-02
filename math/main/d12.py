# 第 12 步新写的代码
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
