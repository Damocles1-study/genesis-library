# 第 18 步新写的代码
# ---------- 第 18 步 · 地形的高度 ----------
# 给岛上每一格一个“高度”。很多小的随机数加起来，会变成钟形（正态分布）；团团多久冒出来一次，是指数分布。
def heights(rng):
    """每格先给一个 0—1 的随机数，再和邻居平均几次，让地形平滑；最后标准化"""
    h = {c: rng.random() for c in cells()}
    for _ in range(3):
        h = {c: (h[c] + sum(h.get(n, h[c]) for n in nbrs(*c))) / 5 for c in cells()}
    vals = list(h.values())
    m, s = statistics.mean(vals), statistics.pstdev(vals)
    return {c: (v - m) / s for c, v in h.items()}


def hist(xs, lo, hi, bins, width=50):
    out = Counter(min(bins - 1, max(0, int((x - lo) / (hi - lo) * bins))) for x in xs)
    top = max(out.values())
    for b in range(bins):
        a = lo + (hi - lo) * b / bins
        print(f'  {a:+.1f} ' + '█' * (out[b] * width // top))


def demo():
    print('第 18 步 · 地形的高度')
    rng = random.Random(18)
    sums = [sum(rng.random() for _ in range(12)) - 6 for _ in range(20000)]
    print('\n12 个 0—1 的随机数加起来再减 6（每个数的分布是平的，加起来却成了钟形）：')
    hist(sums, -3.5, 3.5, 14)
    print(f'  平均 {statistics.mean(sums):+.3f}（理论 0），标准差 {statistics.pstdev(sums):.3f}（理论 1）')
    N = statistics.NormalDist(0, 1)
    for k in (1, 2, 3):
        inside = sum(1 for x in sums if abs(x) <= k) / len(sums)
        print(f'  落在 ±{k} 个标准差以内：模拟 {inside:.3f}，正态分布 {N.cdf(k) - N.cdf(-k):.3f}')
    h = heights(rng)
    print('\n岛的高度（标准化以后：0 是平均，每差 1 是一个标准差；画成 0—9）：')
    show(lambda x, y: str(max(0, min(9, int((h[(x, y)] + 2.5) * 2)))) if tile(x, y) != '~' else None)
    rate = 1 / 20                                      # 平均每 20 回合冒出来一只
    gaps = [rng.expovariate(rate) for _ in range(20000)]
    print(f'\n团团冒出来的间隔（指数分布，平均每 20 回合一只）：模拟平均 {statistics.mean(gaps):.1f} 回合')
    long = [g for g in gaps if g > 30]
    print(f'  等了 30 回合还没来，再等 20 回合以内来的机会：{sum(1 for g in long if g <= 50) / len(long):.3f}；'
          f'从头等 20 回合以内来的机会：{sum(1 for g in gaps if g <= 20) / len(gaps):.3f}（无记忆性：一样！理论 1 − e⁻¹ = {1 - math.exp(-1):.3f}）')
