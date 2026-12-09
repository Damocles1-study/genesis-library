# 第 9 步新写的代码
# ---------------- 多目标跟踪：每一帧的检测结果，谁是谁 ----------------
def hungarian(C):
    """匈牙利算法（Kuhn–Munkres 的 O(n³) 写法）：在代价矩阵 C（行 ≤ 列）里，给每一行挑一个不同的列，让总代价最小。"""
    C = np.asarray(C, float)
    n, m = C.shape
    flip = n > m
    if flip:
        C, n, m = C.T, m, n
    u, v = np.zeros(n + 1), np.zeros(m + 1)
    p, way = np.zeros(m + 1, int), np.zeros(m + 1, int)
    for i in range(1, n + 1):
        p[0], j0 = i, 0
        minv, used = np.full(m + 1, np.inf), np.zeros(m + 1, bool)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], np.inf, 0
            for j in range(1, m + 1):
                if not used[j]:
                    cur = C[i0 - 1, j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
    pairs = [(p[j] - 1, j - 1) for j in range(1, m + 1) if p[j]]
    return [(b, a) for a, b in pairs] if flip else pairs


def assign(C, gate):
    """用匈牙利算法配对，再扔掉代价超过门限的。"""
    if C.size == 0:
        return []
    big = gate * 10 + 1
    pairs = hungarian(np.minimum(C, big))
    return [(i, j) for i, j in pairs if C[i, j] <= gate]


def greedy(C, gate):
    """贪心：每次挑全表里最小的一对。"""
    C = C.copy()
    out = []
    while C.size and C.min() <= gate:
        i, j = np.unravel_index(np.argmin(C), C.shape)
        out.append((int(i), int(j)))
        C[i, :] = np.inf
        C[:, j] = np.inf
    return out


class Track:
    def __init__(self, tid, xy, dt):
        self.id, self.hits, self.miss, self.age = tid, 1, 0, 1
        self.kf = KF([xy[0], xy[1], 0, 0], np.diag([0.5, 0.5, 30, 30]))
        self.F, self.Q = cv_model(dt, 2.0)
        self.confirmed = False

    def predict(self):
        self.kf.predict(self.F, self.Q)
        self.age += 1

    def pos(self):
        return self.kf.x[:2]


class Tracker:
    """检测 → 预测 → 配对 → 更新 → 生死。mode 选“怎样配对”。"""

    def __init__(self, dt=0.1, mode='kf', gate=3.0, birth=2, death=5):
        self.dt, self.mode, self.gate, self.birth, self.death = dt, mode, gate, birth, death
        self.tracks, self.next = [], 0

    def step(self, dets):
        if self.mode != 'last':
            for t in self.tracks:
                t.predict()
        P = np.array([t.pos() for t in self.tracks]).reshape(-1, 2)
        D = np.array(dets).reshape(-1, 2)
        C = np.hypot(P[:, None, 0] - D[None, :, 0], P[:, None, 1] - D[None, :, 1]) if len(P) and len(D) else np.zeros((len(P), len(D)))
        pairs = greedy(C, self.gate) if self.mode in ('greedy', 'last') else assign(C, self.gate)
        hit_t, hit_d = set(), set()
        R = np.eye(2) * 0.3 ** 2
        for i, j in pairs:
            t = self.tracks[i]
            if self.mode == 'last':
                t.kf.x[:2] = D[j]
            else:
                t.kf.update(D[j], H_POS, R)
            t.hits += 1
            t.miss = 0
            if t.hits >= self.birth:
                t.confirmed = True
            hit_t.add(i)
            hit_d.add(j)
        for i, t in enumerate(self.tracks):
            if i not in hit_t:
                t.miss += 1
        self.tracks = [t for t in self.tracks if t.miss < (self.death if t.confirmed else 2)]
        for j in range(len(D)):
            if j not in hit_d:
                self.tracks.append(Track(self.next, D[j], self.dt))
                self.next += 1
        return [(t.id, t.pos().copy()) for t in self.tracks if t.confirmed and t.miss == 0]


def mot_sequence(n=150, seed=1, n_cars=20, n_peds=0):
    """每 0.1 秒一帧：激光雷达检测出的车（换到世界系），和看得见的车的真值（带编号）。"""
    seq = []
    for w, ft, P, hit, boxes in frames(n=n, seed=seed, every=1, n_cars=n_cars, n_peds=n_peds):
        T = ft.lookup('world', 'lidar')
        dets = [d for d in detect(P) if d[0] == 'car' and math.hypot(d[2], d[3]) <= 50]
        D = apply(T, np.array([[d[2], d[3], 0.0] for d in dets]).reshape(-1, 3))[:, :2] if dets else np.zeros((0, 2))
        gts = []
        for k, b in enumerate(boxes):
            if b.kind == 'car' and (hit == k).sum() >= 5 and math.hypot(b.x - w.ego.x, b.y - w.ego.y) <= 50:
                gts.append((b.id, b.x, b.y))
        seq.append((D, gts))
    return seq


def mot_metrics(seq, outs, thr=2.0):
    """MOTA、IDF1、ID 跳变。每一帧在真值和输出之间做一次 2 米以内的最优配对。"""
    fn = fp = sw = n_gt = 0
    last = {}
    pair_count = {}
    gt_frames, tr_frames = {}, {}
    for (D, gts), out in zip(seq, outs):
        n_gt += len(gts)
        for g in gts:
            gt_frames[g[0]] = gt_frames.get(g[0], 0) + 1
        for tid, _ in out:
            tr_frames[tid] = tr_frames.get(tid, 0) + 1
        if gts and out:
            G = np.array([[g[1], g[2]] for g in gts])
            O = np.array([p for _, p in out])
            C = np.hypot(G[:, None, 0] - O[None, :, 0], G[:, None, 1] - O[None, :, 1])
            pairs = assign(C, thr)
        else:
            pairs = []
        for i, j in pairs:
            gid, tid = gts[i][0], out[j][0]
            if gid in last and last[gid] != tid:
                sw += 1
            last[gid] = tid
            pair_count[(gid, tid)] = pair_count.get((gid, tid), 0) + 1
        fn += len(gts) - len(pairs)
        fp += len(out) - len(pairs)
    gids, tids = sorted(gt_frames), sorted(tr_frames)
    M = np.zeros((len(gids), len(tids)))
    for (g, t), c in pair_count.items():
        M[gids.index(g), tids.index(t)] = c
    idtp = sum(M[i, j] for i, j in hungarian(-M)) if M.size else 0
    idf1 = 2 * idtp / (sum(gt_frames.values()) + sum(tr_frames.values()))
    return dict(MOTA=1 - (fn + fp + sw) / max(n_gt, 1), IDF1=idf1, FN=fn, FP=fp, IDSW=sw, GT=n_gt, ids=len(tids))


def demo():
    print('一、匈牙利算法和贪心')
    C = np.array([[1.0, 2.0], [1.5, 9.0]])
    print('  代价表（行是轨迹、列是检测）：', C.tolist())
    print('  贪心先拿最小的 1.0，剩下只能配 9.0：总代价 %.1f' % sum(C[i, j] for i, j in greedy(C, 99)))
    print('  匈牙利：%s，总代价 %.1f' % ([(int(i), int(j)) for i, j in hungarian(C)], sum(C[i, j] for i, j in hungarian(C))))
    rng = np.random.default_rng(0)
    for n in (5, 30):
        A = rng.random((n, n))
        best = min(sum(A[i, j] for i, j in hungarian(A)), 1e9)
        g = sum(A[i, j] for i, j in greedy(A, 9))
        print('  随机 %d×%d 的表：匈牙利总代价 %.2f，贪心 %.2f' % (n, n, best, g))

    seq = mot_sequence()
    nd = sum(len(D) for D, _ in seq)
    print('\n二、15 秒、150 帧：激光雷达检测出车 %d 次，看得见的车（真值）%d 次' % (nd, sum(len(g) for _, g in seq)))
    print('\n  做法                         MOTA    IDF1   漏检   误检   ID 跳变   一共发了几个编号')
    for name, kw in (('不预测 + 贪心（用上一帧位置）', dict(mode='last')),
                     ('卡尔曼预测 + 贪心', dict(mode='greedy')),
                     ('卡尔曼预测 + 匈牙利', dict(mode='kf')),
                     ('卡尔曼 + 匈牙利，门限 8 米', dict(mode='kf', gate=8.0)),
                     ('卡尔曼 + 匈牙利，丢 1 帧就删', dict(mode='kf', death=1))):
        tr = Tracker(**kw)
        outs = [tr.step(D) for D, _ in seq]
        m = mot_metrics(seq, outs)
        print('  %-26s %6.3f  %6.3f  %5d  %5d  %6d   %6d' % (name, m['MOTA'], m['IDF1'], m['FN'], m['FP'], m['IDSW'], m['ids']))
    true_ids = len({g[0] for _, gts in seq for g in gts})
    print('  （真值里一共出现过 %d 辆车）' % true_ids)

    print('\n三、检测时有时无：随机扔掉 30% 的检测')
    rng = np.random.default_rng(5)
    seq2 = [(D[rng.random(len(D)) > 0.3], g) for D, g in seq]
    for name, kw in (('丢 1 帧就删', dict(death=1)), ('丢 5 帧才删', dict(death=5))):
        tr = Tracker(**kw)
        m = mot_metrics(seq2, [tr.step(D) for D, _ in seq2])
        print('  %-12s MOTA %.3f  IDF1 %.3f  ID 跳变 %d  发了 %d 个编号' % (name, m['MOTA'], m['IDF1'], m['IDSW'], m['ids']))
