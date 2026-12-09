# 第 12 步新写的代码
# ---------------- 地图：车道图、地图匹配、从车流里长出一张图 ----------------
def lane_index(lanes, step=1.0):
    """把所有车道切成每米一个点，记下每个点属于哪条车道、朝向多少，方便查“离我最近的车道”。"""
    P, L, Hd = [], [], []
    for ln in lanes:
        for s in np.arange(0, ln.length, step):
            x, y, h = ln.pose(s)
            P.append((x, y))
            L.append(ln.id)
            Hd.append(h)
    return np.array(P), np.array(L), np.array(Hd)


def nearest_lane(P, L, Hd, xy, heading=None, w_head=4.0):
    d = np.hypot(P[:, 0] - xy[0], P[:, 1] - xy[1])
    if heading is not None:
        d = d + w_head * np.abs(np.sin((Hd - heading) / 2))
    k = int(np.argmin(d))
    return int(L[k])


def hmm_match(lanes, P, L, Hd, obs, sigma=4.0, heads=None, w_head=4.0):
    """隐马尔可夫地图匹配：每个时刻的候选车道是附近的车道；相邻两个时刻，只能留在原车道或走到接着的车道。
    用维特比算法找出整条最可能的车道序列。"""
    nxt = {ln.id: {ln.id} | {n.id for n in ln.nexts} | {m.id for n in ln.nexts for m in n.nexts} for ln in lanes}
    cands, scores = [], []
    cand_r = 3 * sigma + 3
    for t, xy in enumerate(obs):
        d = np.hypot(P[:, 0] - xy[0], P[:, 1] - xy[1])
        if heads is not None:                          # 朝向也是观测：用卫星定位的速度方向就能估
            d = d + w_head * sigma * np.abs(np.sin((Hd - heads[t]) / 2))
        best = {}
        for k in np.where(d < cand_r)[0]:
            lid = int(L[k])
            if lid not in best or d[k] < best[lid]:
                best[lid] = d[k]
        if not best:
            best = {int(L[np.argmin(d)]): float(d.min())}
        cands.append(list(best))
        scores.append(np.array([-(best[c] / sigma) ** 2 / 2 for c in best]))
    V, back = scores[0].copy(), []
    for t in range(1, len(obs)):
        nv = np.full(len(cands[t]), -np.inf)
        bk = np.zeros(len(cands[t]), int)
        for j, c in enumerate(cands[t]):
            for i, p in enumerate(cands[t - 1]):
                tr = 0.0 if c == p else (-1.0 if c in nxt[p] else -np.inf)
                if V[i] + tr > nv[j]:
                    nv[j], bk[j] = V[i] + tr, i
        V = nv + scores[t]
        back.append(bk)
    j = int(np.argmax(V))
    path = [cands[-1][j]]
    for t in range(len(obs) - 1, 0, -1):
        j = back[t - 1][j]
        path.append(cands[t - 1][j])
    return path[::-1]


def demo():
    w = World(n_cars=0, seed=0)
    lanes = w.lanes
    P, L, Hd = lane_index(lanes)
    print('车道图：%d 条车道、%d 个“下一条”连接；每米一个点，一共 %d 个点' % (len(lanes), sum(len(l.nexts) for l in lanes), len(P)))
    tr = ego_drive(T=120.0, dt=0.1, seed=4)
    lane_true = []
    w2 = World(n_cars=0, seed=4)
    car = w2.ego
    for k in range(len(tr)):
        car.v = 8.5 + 2.5 * math.sin(2 * math.pi * (k * 0.1) / 37.0)
        car.step(0.1)
        lane_true.append(car.lane.id)
    rng = np.random.default_rng(2)
    print('\n一、地图匹配：自车开 120 秒，每秒一个卫星定位读数，我在哪条车道上？')
    print('  定位误差   最近的车道   最近 + 朝向   隐马尔可夫   隐马尔可夫 + 朝向')
    for sigma in (1.0, 3.0, 6.0):
        idx = np.arange(9, len(tr), 10)
        obs = tr[idx, 1:3] + rng.normal(0, sigma, (len(idx), 2))
        truth = [lane_true[k] for k in idx]
        hd = tr[idx, 3]
        a = np.mean([nearest_lane(P, L, Hd, o) == t for o, t in zip(obs, truth)])
        b = np.mean([nearest_lane(P, L, Hd, o, h) == t for o, h, t in zip(obs, hd, truth)])
        c = np.mean([p == t for p, t in zip(hmm_match(lanes, P, L, Hd, obs, sigma=max(sigma, 1.0)), truth)])
        e = np.mean([p == t for p, t in zip(hmm_match(lanes, P, L, Hd, obs, sigma=max(sigma, 1.0), heads=hd), truth)])
        print('  %4.1f 米     %5.1f%%       %5.1f%%       %5.1f%%        %5.1f%%' % (sigma, 100 * a, 100 * b, 100 * c, 100 * e))
    print('  （两个方向的车道只隔 3.5 米：只看距离，一半时间会配到对面车道上）')

    print('\n二、没有地图，能不能从别的车走过的地方“长”出一张图？')
    wc = World(n_cars=20, seed=7)
    res = 0.5
    n = int(144 / res)
    cnt = np.zeros((n, n), int)
    rng = np.random.default_rng(7)
    for k in range(3000):
        wc.step(0.1)
        if True:
            for c in wc.cars:
                x, y = c.x + rng.normal(0, 0.3), c.y + rng.normal(0, 0.3)
                i, j = int((x + 12) / res), int((y + 12) / res)
                if 0 <= i < n and 0 <= j < n:
                    cnt[i, j] += 1
    xs = -12 + (np.arange(n) + .5) * res
    X, Y = np.meshgrid(xs, xs, indexing='ij')
    road = np.zeros((n, n), bool)
    for ln in lanes:
        for x, y in ln.pts:
            road |= np.hypot(X - x, Y - y) < LANE_W / 2
    for th in (1, 3, 10):
        m = cnt >= th
        prec = (m & road).sum() / max(m.sum(), 1)
        rec = (m & road).sum() / road.sum()
        print('  5 分钟车流，一格被车经过 ≥ %2d 次就算“能开”：精确率 %.2f，召回率 %.2f' % (th, prec, rec))
    seen = np.array([ln.id for ln in lanes if any(cnt[min(n - 1, int((x + 12) / res)), min(n - 1, int((y + 12) / res))] >= 3 for x, y in ln.pts[::3])])
    print('  有车走过（至少 3 次）的车道 %d / %d 条；召回率上不去，是因为车的中心只压在车道中间那一条上' % (len(seen), len(lanes)))
