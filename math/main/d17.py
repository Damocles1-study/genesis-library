# 第 17 步新写的代码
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
