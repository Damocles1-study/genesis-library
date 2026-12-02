# 第 20 步新写的代码
# ---------- 第 20 步 · 哪种策略更好 ----------
# 给团团换一种更凶的走法（每步 0.6 的机会朝你走），你赢的机会真的变小了吗？还是只是运气？
# 假设检验回答“这个差别是不是巧合”；最大似然从记录里估出看不见的参数。
def two_prop_z(w1, n1, w2, n2):
    """两个比例的差别，换算成“标准差的倍数” z，再算双侧 p 值"""
    p1, p2, p = w1 / n1, w2 / n2, (w1 + w2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se
    return z, 2 * (1 - statistics.NormalDist().cdf(abs(z)))


def chi_square_uniform(xs, bins):
    """卡方检验：落在每个箱子里的个数和“均匀时应有的个数”差多少"""
    c = Counter(min(bins - 1, int(x * bins)) for x in xs)
    e = len(xs) / bins
    return sum((c[b] - e) ** 2 / e for b in range(bins))


def demo():
    print('第 20 步 · 哪种策略更好')
    rng = random.Random(20)
    for n in (50, 400):
        a = sum(play(0.5, rng) for _ in range(n))
        b = sum(play(0.6, rng) for _ in range(n))
        z, pv = two_prop_z(a, n, b, n)
        print(f'\n各玩 {n} 局：团团 0.5 时你赢 {a}（{a / n:.1%}），0.6 时你赢 {b}（{b / n:.1%}）')
        print(f'  z = {z:.2f}，p 值 = {pv:.3f}：' + ('差别不大可能是巧合（p < 0.05），可以说更凶的团团让你更难赢。' if pv < 0.05 else '差别可能只是运气（p ≥ 0.05），局数太少，还不能下结论。'))
    log = [1 if rng.random() < 0.13 else 0 for _ in range(300)]
    k = sum(log)
    print(f'\n最大似然：记录了 300 次挖树，掉了 {k} 个苹果。让“这份记录出现的可能性”最大的 p 是多少？')
    best = max((i / 1000 for i in range(1, 1000)), key=lambda p: k * math.log(p) + (300 - k) * math.log(1 - p))
    print(f'  一个个试 p，似然最大的是 {best:.3f}；公式 k / n = {k / 300:.3f}')
    half = 1.96 * math.sqrt(best * (1 - best) / 300)
    print(f'  95% 置信区间：{best - half:.3f} 到 {best + half:.3f}（真实的 p 是 0.13，我们假装不知道）')
    lcg = LCG(2026)
    xs = [lcg.rand() for _ in range(10000)]
    bad = [(x * 7) % 1 if x < 0.5 else x for x in xs]
    crit = 16.92                                       # 9 个自由度、0.05 水平的临界值
    print(f'\n卡方检验第 13 步的随机数够不够均匀（10 个箱子，临界值 {crit}）：')
    print(f'  LCG：χ² = {chi_square_uniform(xs, 10):.2f} → ' + ('看不出不均匀' if chi_square_uniform(xs, 10) < crit else '不均匀'))
    print(f'  一个故意弄坏的生成器：χ² = {chi_square_uniform(bad, 10):.2f} → ' + ('看不出不均匀' if chi_square_uniform(bad, 10) < crit else '不均匀'))
