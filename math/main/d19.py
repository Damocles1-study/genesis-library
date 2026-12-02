# 第 19 步新写的代码
# ---------- 第 19 步 · 跑一千局 ----------
# 一局小游戏：你从家出发，沿最短路走到树旁边去挖树；团团从东南角 (13, 7) 出来，每一步有 q 的机会朝你走，否则随便走。
# 它走到你旁边（或你身上）就算你被抓住。赢的机会是多少？跑一千局，看平均怎样越来越稳。
def bfs_next(src, dst):
    """从 src 往 dst 走最短路，下一步该走哪一格（走不到就原地不动）"""
    prev, q = {src: None}, deque([src])
    while q:
        c = q.popleft()
        if c == dst:
            break
        for n in NB[c]:
            if n not in prev:
                prev[n] = c; q.append(n)
    if dst not in prev or dst == src:
        return src
    c = dst
    while prev[c] != src:
        c = prev[c]
    return c


GOAL = (11, 5)
ROUTE = [start()]
while ROUTE[-1] != GOAL:
    ROUTE.append(bfs_next(ROUTE[-1], GOAL))


GAME_T = (13, 7)                                   # 这一局团团从东南角出来


def play(q, rng, tuan_start=GAME_T):
    """玩一局：赢了返回 1，被抓住返回 0"""
    tuan = tuan_start
    for me in ROUTE[1:]:
        tuan = bfs_next(tuan, me) if rng.random() < q else rng.choice(NB[tuan])
        if dist(tuan, me) <= 1:
            return 0
    return 1


def demo():
    print('第 19 步 · 跑一千局')
    rng = random.Random(19)
    q = 0.5
    print(f'\n你的路线（{len(ROUTE) - 1} 步）：{" → ".join(map(str, ROUTE))}')
    wins, marks = 0, {10, 100, 1000, 10000}
    print(f'团团每步有 {q} 的机会朝你走。赢的比例随着局数增加：')
    for n in range(1, 10001):
        wins += play(q, rng)
        if n in marks:
            p = wins / n
            half = 1.96 * math.sqrt(p * (1 - p) / n)
            print(f'  {n:>5} 局：赢 {wins:>5}，比例 {p:.3f}，大约在 {max(0, p - half):.3f} 到 {min(1, p + half):.3f} 之间（95% 置信区间）' + ('（局数太少，这个估计很粗）' if n < 30 else ''))
    p = wins / 10000
    print(f'\n大数定律：局数越多，比例越稳。切比雪夫不等式保证：100 局的比例偏离真值超过 0.1 的机会不超过 p(1−p)/(100 × 0.1²) = {p * (1 - p) / 1:.2f}')
    means = [sum(play(q, rng) for _ in range(50)) / 50 for _ in range(1000)]
    print(f'\n中心极限定理：每 50 局算一个赢的比例，算 1000 次，这 1000 个比例的分布（钟形）：')
    hist(means, 0.0, 1.0, 20, 40)
    print(f'  平均 {statistics.mean(means):.3f}，标准差 {statistics.pstdev(means):.3f}；理论标准差 √(p(1−p)/50) = {math.sqrt(p * (1 - p) / 50):.3f}')
