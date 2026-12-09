# 第 13 步新写的代码
# ---------------- 轨迹预测：别人接下来三秒去哪 ----------------
HIST, FUT, PDT = 10, 30, 0.1          # 看过去 1 秒，预测未来 3 秒，每 0.1 秒一个点


def pred_dataset(seed=11, T=240.0, n_cars=20, every=1.0, speed=(5, 10)):
    """让车流跑 T 秒，每隔 every 秒、对每辆车切一个样本：过去 1 秒的轨迹、未来 3 秒的真轨迹、当时在哪条车道、走了多远。"""
    w = World(n_cars=n_cars, seed=seed)
    rng = np.random.default_rng(seed)
    for c in w.cars:
        c.v = float(rng.uniform(*speed))
    logs = {c.id: [] for c in w.cars}
    lane_log = {c.id: [] for c in w.cars}
    steps = int(T / PDT)
    for k in range(steps):
        w.step(PDT)
        for c in w.cars:
            logs[c.id].append((c.x, c.y, c.yaw))
            lane_log[c.id].append((c.lane, c.s, c.v))
    samples = []
    stride = int(every / PDT)
    for cid, tr in logs.items():
        tr = np.array(tr)
        for k in range(HIST, steps - FUT, stride):
            ln, s, v = lane_log[cid][k - 1]
            samples.append(dict(hist=tr[k - HIST:k, :2], fut=tr[k:k + FUT, :2], yaw=tr[k - 1, 2], lane=ln, s=s, v=v,
                                junc=ln.kind == 'turn' or ln.length - s < v * 3.0))
    return samples


def noisy_hist(S, sigma=0.15, seed=0):
    rng = np.random.default_rng(seed)
    for d in S:
        d['obs'] = d['hist'] + rng.normal(0, sigma, d['hist'].shape)
    return S


def est_state(h):
    """从观测到的过去 1 秒，估当前位置、速度、朝向、角速度（用最小二乘拟合直线和朝向变化）。"""
    t = np.arange(len(h)) * PDT
    A = np.column_stack([np.ones_like(t), t - t[-1]])
    cx = np.linalg.lstsq(A, h[:, 0], rcond=None)[0]
    cy = np.linalg.lstsq(A, h[:, 1], rcond=None)[0]
    v = math.hypot(cx[1], cy[1])
    yaw = math.atan2(cy[1], cx[1])
    a1 = math.atan2(h[4, 1] - h[0, 1], h[4, 0] - h[0, 0])
    a2 = math.atan2(h[-1, 1] - h[-5, 1], h[-1, 0] - h[-5, 0])
    wr = wrap(a2 - a1) / (5 * PDT)
    return np.array([cx[0], cy[0]]), v, yaw, wr


def pred_cv(d):
    p, v, yaw, _ = est_state(d['obs'])
    t = (np.arange(FUT) + 1)[:, None] * PDT
    return [p + t * v * np.array([math.cos(yaw), math.sin(yaw)])]


def pred_ctrv(d):
    p, v, yaw, wr = est_state(d['obs'])
    out, x, y, th = [], p[0], p[1], yaw
    for _ in range(FUT):
        th += wr * PDT
        x += v * math.cos(th) * PDT
        y += v * math.sin(th) * PDT
        out.append((x, y))
    return [np.array(out)]


def lane_paths(ln, s, dist):
    """从车道 ln 的 s 处往前走 dist 米，所有可能的走法（遇到路口就分叉）。返回 [(车道序列, 每米的点)]。"""
    out = []

    def go(ln, s, left, seq):
        if ln.length - s >= left or not ln.nexts:
            out.append(seq + [(ln, s, s + left)])
            return
        for n in ln.nexts:
            go(n, 0.0, left - (ln.length - s), seq + [(ln, s, ln.length)])
    go(ln, s, dist, [])
    return out


def pred_lane(d, K=3):
    """沿车道走：把车投到最近的车道上，按现在的速度沿车道往前走；路口有几条路就给几种可能。"""
    p, v, yaw, _ = est_state(d['obs'])
    ln = d['lane_est']
    s0 = d['s_est']
    modes = []
    for seq in lane_paths(ln, s0, v * FUT * PDT + 1):
        pts = []
        for l, a, b in seq:
            for s in np.arange(a, b, 0.25):
                pts.append(l.pose(s)[:2])
        pts = np.array(pts)
        seg = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        want = (np.arange(FUT) + 1) * PDT * v
        modes.append(np.column_stack([np.interp(want, seg, pts[:, 0]), np.interp(want, seg, pts[:, 1])]))
    return modes[:K]


def attach_lane(S, lanes):
    """预测时不许偷看真车道：用观测到的最后一个位置和朝向，找最近的车道和在上面的位置。"""
    P, L, Hd = lane_index(lanes, step=0.5)
    byid = {l.id: l for l in lanes}
    for d in S:
        p, v, yaw, _ = est_state(d['obs'])
        dd = np.hypot(P[:, 0] - p[0], P[:, 1] - p[1]) + 4.0 * np.abs(np.sin((Hd - yaw) / 2))
        k = int(np.argmin(dd))
        ln = byid[int(L[k])]
        ss = np.arange(0, ln.length, 0.5)
        pts = np.array([ln.pose(s)[:2] for s in ss])
        d['lane_est'] = ln
        d['s_est'] = float(ss[np.argmin(np.hypot(*(pts - p).T))])
    return S


def metrics(S, fn, K=1):
    ade, fde, mina, minf, miss = [], [], [], [], []
    for d in S:
        modes = fn(d)
        errs = [np.hypot(*(m - d['fut']).T) for m in modes]
        ade.append(errs[0].mean())
        fde.append(errs[0][-1])
        best = min(errs[:K], key=lambda e: e[-1])
        mina.append(min(e.mean() for e in errs[:K]))
        minf.append(best[-1])
        miss.append(best[-1] > 2.0)
    return np.mean(ade), np.mean(fde), np.mean(mina), np.mean(minf), np.mean(miss)


def demo():
    S = noisy_hist(pred_dataset())
    lanes = World(n_cars=0).lanes
    S = attach_lane(S, lanes)
    J = [d for d in S if d['junc']]
    St = [d for d in S if not d['junc']]
    print('样本 %d 个（每辆车每秒一个）：其中三秒内会进路口的 %d 个；观测到的过去 1 秒带 0.15 米的噪声' % (len(S), len(J)))
    print('\n  预测方法          全部 ADE   全部 FDE   直路 FDE   路口 FDE   路口 minFDE@3   路口错失率@3')
    for name, fn in (('匀速直线', pred_cv), ('匀速转弯 CTRV', pred_ctrv), ('沿车道（一种）', lambda d: pred_lane(d, 1)), ('沿车道（三种）', pred_lane)):
        a, f, _, _, _ = metrics(S, fn)
        _, fs, _, _, _ = metrics(St, fn)
        _, fj, _, mfj, mrj = metrics(J, fn, K=3)
        print('  %-14s  %6.2f 米  %6.2f 米  %6.2f 米  %6.2f 米   %8.2f 米     %5.1f%%' % (name, a, f, fs, fj, mfj, 100 * mrj))
    print('  （ADE：未来 30 个点的平均误差；FDE：第 3 秒那一点的误差；minFDE@3：给三种可能，取最好的那种；错失率：最好的那种也差 2 米以上）')
