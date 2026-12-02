# 第 15 步新写的代码
# ---------- 第 15 步 · 随机走和蒙特卡洛 ----------
# 团团不再直直地走：每一步从能走的邻居里随便挑一个。它会走到哪儿？算不清的时候，就让电脑“试很多次”。
import statistics


def walkable(x, y):
    return tile(x, y) in '.:'


WALK = [c for c in cells() if walkable(*c)]
NB = {c: [n for n in nbrs(*c) if walkable(*n)] for c in WALK}
TUAN0 = (3, 7)                                     # 团团的窝


def random_walk(start, steps, rng):
    path = [start]
    for _ in range(steps):
        path.append(rng.choice(NB[path[-1]]))
    return path


def heat(counts, total):
    """把访问次数画成 0—9 的“热度”"""
    top = max(counts.values())
    return lambda x, y: str(min(9, counts[(x, y)] * 10 // (top + 1))) if (x, y) in counts else None


def dice_exact():
    """两个骰子点数之和：36 种等可能的情况，一个一个数"""
    c = Counter(a + b for a in range(1, 7) for b in range(1, 7))
    return {s: Fraction(c[s], 36) for s in range(2, 13)}


def estimate_pi(n, rng):
    """往一个 1 × 1 的正方形里随便扔 n 个点，落在四分之一圆里的比例 ≈ π/4"""
    hit = sum(1 for _ in range(n) if rng.random() ** 2 + rng.random() ** 2 <= 1)
    return 4 * hit / n


def demo():
    print('第 15 步 · 随机走和蒙特卡洛')
    rng = random.Random(15)
    ex = dice_exact()
    sim = Counter(rng.randint(1, 6) + rng.randint(1, 6) for _ in range(36000))
    print('\n两个骰子的点数和：古典概型（数等可能的情况）和扔 36000 次的频率')
    for s in range(2, 13):
        print(f'  {s:>2}：{str(ex[s]):>5} = {float(ex[s]):.3f}　扔出来 {sim[s] / 36000:.3f}  ' + '█' * (sim[s] // 300))
    path = random_walk(TUAN0, 2000, rng)
    cnt = Counter(path)
    print(f'\n团团从窝 {TUAN0} 出发随便走 2000 步，去过 {len(cnt)} / {len(WALK)} 格；每格的“热度”（0—9）：')
    show(heat(cnt, len(path)))
    print('\n蒙特卡洛：扔点估计 π')
    for n in (100, 1000, 10000, 100000):
        e = estimate_pi(n, rng)
        print(f'  扔 {n:>6} 个点：π ≈ {e:.4f}，误差 {abs(e - math.pi):.4f}')
    me, trials, hit = start(), 2000, 0
    for _ in range(trials):
        if me in random_walk(TUAN0, 30, rng):
            hit += 1
    print(f'\n团团 30 步之内碰巧走到你那一格的机会：试 {trials} 次，{hit} 次碰到，约 {hit / trials:.1%}')
