# 第 21 步新写的代码
# ---------- 第 21 步 · 团团的习惯 ----------
# 团团随便走：下一步只看现在在哪儿，不管以前走过哪儿。这叫马尔可夫链。走了很久以后，它在每一格的时间比例会稳定下来。
def step_dist(d, lazy):
    """分布走一步：lazy 时有一半机会原地不动"""
    nd = {c: (d[c] * 0.5 if lazy else 0.0) for c in WALK}
    for c, p in d.items():
        share = p * (0.5 if lazy else 1.0) / len(NB[c])
        for n in NB[c]:
            nd[n] += share
    return nd


def hitting_time(target, iters=3000):
    """从每一格出发，随便走，平均要几步第一次到 target：h(c) = 1 + 平均(h(邻居))，反复代入直到不变"""
    h = {c: 0.0 for c in WALK}
    for _ in range(iters):
        h = {c: 0.0 if c == target else 1 + sum(h[n] for n in NB[c]) / len(NB[c]) for c in WALK}
    return h


def pagerank(V, E, damp=0.85, iters=100):
    out = {v: [b for a, b in E if a == v] + [a for a, b in E if b == v] for v in V}
    r = {v: 1 / len(V) for v in V}
    for _ in range(iters):
        r = {v: (1 - damp) / len(V) + damp * sum(r[u] / len(out[u]) for u in V if v in out[u]) for v in V}
    return r


def demo():
    print('第 21 步 · 团团的习惯')
    d0 = {c: 1.0 if c == TUAN0 else 0.0 for c in WALK}
    E2 = sum(len(NB[c]) for c in WALK)
    pi = {c: len(NB[c]) / E2 for c in WALK}
    for lazy in (False, True):
        d = d0
        for t in range(1, 401):
            d = step_dist(d, lazy)
            if t in (399, 400):
                gap = sum(abs(d[c] - pi[c]) for c in WALK) / 2
                print(f'  {"懒惰版（一半机会不动）" if lazy else "普通版"}走 {t} 步后，和“度数 / 总度数”的差距 {gap:.4f}')
    print('  普通版一直在两种分布之间跳：岛上的格子是二分图（第 11 步），奇数步和偶数步待在不同颜色的格子上。懒惰版就稳定了。')
    rng = random.Random(21)
    cnt = Counter(random_walk(TUAN0, 200000, rng))
    worst = max(WALK, key=lambda c: abs(cnt[c] / 200001 - pi[c]))
    print(f'\n平稳分布：团团待在某一格的时间比例 = 这格的邻居数 / 所有格子的邻居数之和（{E2}）')
    print(f'  走 20 万步数出来的比例和公式最多差 {abs(cnt[worst] / 200001 - pi[worst]):.4f}（在 {worst}）')
    show(lambda x, y: str(len(NB[(x, y)])) if (x, y) in pi else None, '  每格的邻居数（团团最爱待在 4 的地方）：')
    h = hitting_time(start())
    sims = []
    for _ in range(2000):
        c, k = TUAN0, 0
        while c != start():
            c = rng.choice(NB[c]); k += 1
        sims.append(k)
    print(f'\n从窝里随便走，平均要 {h[TUAN0]:.0f} 步才第一次走到你那一格（解方程）；模拟 2000 次平均 {statistics.mean(sims):.0f} 步')
    r = pagerank(PLACES, ROADS)
    print('\n第 11 步那张路网的“网页排名”（随便走，85% 的时候沿路走，15% 的时候随便跳到一个地方）：')
    for v in sorted(PLACES, key=r.get, reverse=True):
        print(f'  {v}：{r[v]:.3f}  ' + '█' * int(r[v] * 100))
