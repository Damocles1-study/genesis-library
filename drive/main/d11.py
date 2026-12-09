# 第 11 步新写的代码
# ---------------- 扫描匹配和位姿图：自己画地图、自己找到自己 ----------------
class RouteCar(Car):
    """按给定的转弯顺序开（'L'、'R'、'S' 循环用），用来绕一个街区。"""

    def __init__(self, cid, lane, s, v, turns):
        super().__init__(cid, lane, s, v, 0)
        self.turns, self.k = turns, 0

    def step(self, dt):
        self.s += self.v * dt
        while self.s > self.lane.length:
            self.s -= self.lane.length
            nx = self.lane.nexts
            if self.lane.kind == 'road':
                want = self.turns[self.k % len(self.turns)]
                self.k += 1
                pick = [n for n in nx if n.turn == want] or nx
                self.lane = pick[0]
            else:
                self.lane = nx[0]
            self.hops += 1
        self.x, self.y, self.yaw = self.lane.pose(self.s)


def icp(A, B, init=(0.0, 0.0, 0.0), iters=30, max_d=2.0):
    """点到点 ICP：找 (x, y, yaw)，让 B 里的点变换以后贴到 A 上。返回位姿和最后的平均距离。"""
    x, y, th = init
    for _ in range(iters):
        c, s = math.cos(th), math.sin(th)
        Bt = B @ np.array([[c, s], [-s, c]]) + [x, y]
        d2 = ((Bt[:, None, :] - A[None, :, :]) ** 2).sum(-1)
        j = d2.argmin(1)
        dist = np.sqrt(d2[np.arange(len(B)), j])
        m = dist < max_d
        if m.sum() < 10:
            break
        P, Q = Bt[m], A[j[m]]
        pc, qc = P.mean(0), Q.mean(0)
        Hm = (P - pc).T @ (Q - qc)
        a = math.atan2(Hm[0, 1] - Hm[1, 0], Hm[0, 0] + Hm[1, 1])
        R = rot2(a)
        t = qc - R @ pc
        # 把这一小步合进总的位姿
        x, y = R @ np.array([x, y]) + t
        th += a
    c, s = math.cos(th), math.sin(th)
    Bt = B @ np.array([[c, s], [-s, c]]) + [x, y]
    d = np.sqrt(((Bt[:, None, :] - A[None, :, :]) ** 2).sum(-1).min(1))
    return np.array([x, y, wrap(th)]), float(np.mean(d[d < max_d])) if (d < max_d).any() else 9.9


def compose(a, b):
    c, s = math.cos(a[2]), math.sin(a[2])
    return np.array([a[0] + c * b[0] - s * b[1], a[1] + s * b[0] + c * b[1], wrap(a[2] + b[2])])


def relative(a, b):
    """b 在 a 的坐标系里的位姿。"""
    c, s = math.cos(a[2]), math.sin(a[2])
    d = b[:2] - a[:2]
    return np.array([c * d[0] + s * d[1], -s * d[0] + c * d[1], wrap(b[2] - a[2])])


def pose_graph(X, edges, iters=10):
    """位姿图优化（高斯—牛顿）：调整所有位姿，让每条边（两个位姿的相对关系）都尽量满足。第一个位姿固定。"""
    X = X.copy()
    n = len(X)
    for _ in range(iters):
        Hm = np.zeros((3 * n, 3 * n))
        b = np.zeros(3 * n)
        for i, j, z, w in edges:
            xi, xj = X[i], X[j]
            c, s = math.cos(xi[2]), math.sin(xi[2])
            d = xj[:2] - xi[:2]
            e = np.array([c * d[0] + s * d[1] - z[0], -s * d[0] + c * d[1] - z[1], wrap(xj[2] - xi[2] - z[2])])
            A = np.array([[-c, -s, -s * d[0] + c * d[1]], [s, -c, -c * d[0] - s * d[1]], [0, 0, -1.0]])
            B = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]])
            Om = np.diag(w)
            I, J = slice(3 * i, 3 * i + 3), slice(3 * j, 3 * j + 3)
            Hm[I, I] += A.T @ Om @ A
            Hm[I, J] += A.T @ Om @ B
            Hm[J, I] += B.T @ Om @ A
            Hm[J, J] += B.T @ Om @ B
            b[I] += A.T @ Om @ e
            b[J] += B.T @ Om @ e
        Hm[:3, :3] += np.eye(3) * 1e6
        dx = np.linalg.solve(Hm, -b)
        X += dx.reshape(-1, 3)
        X[:, 2] = (X[:, 2] + math.pi) % (2 * math.pi) - math.pi
    return X


def loop_scans(every=5, laps=1.0, seed=0):
    """自车右转、右转、右转、右转，绕左下角那个街区一圈；每 every 步（0.1 秒一步）扫一圈，压成二维点（车身系）。"""
    w = World(n_cars=0, seed=seed)
    start = w.roads[0]
    w.ego = RouteCar('ego', start, 2.0, 8.0, ['L'])
    rng = np.random.default_rng(seed + 1)
    poses, scans = [], []
    T_total = 0
    while True:
        w.ego.step(0.1)
        T_total += 1
        if T_total % every == 0:
            ft = ego_tree(w.ego)
            P, ring, hit, boxes = lidar_scan(w, ft, rng)
            Pl = P[(P[:, 2] + LIDAR_H > 0.3) & (P[:, 2] + LIDAR_H < 2.5) & (np.hypot(P[:, 0], P[:, 1]) < 40)]
            pts = Pl[:, :2] + [1.2, 0.0]                 # 激光雷达装在车身前方 1.2 米处
            if len(pts) > 400:
                pts = pts[rng.choice(len(pts), 400, replace=False)]
            poses.append(np.array([w.ego.x, w.ego.y, w.ego.yaw]))
            scans.append(pts)
            if w.ego.hops >= 8 * laps:
                break
    return np.array(poses), scans


def demo():
    poses, scans = loop_scans()
    n = len(poses)
    L = np.sum(np.hypot(*np.diff(poses[:, :2], axis=0).T))
    print('自车左转、左转、左转、左转，绕一个街区一圈，%.0f 米；每 0.5 秒扫一圈激光，一共 %d 圈' % (L, n))
    rng = np.random.default_rng(3)
    odo = [poses[0].copy()]
    wheel = [poses[0].copy()]
    rels, fits = [], []
    for k in range(1, n):
        true_rel = relative(poses[k - 1], poses[k])
        noisy = true_rel * [1.02, 1.0, 1.0] + [0, 0, math.radians(0.4)] + rng.normal(0, [0.05, 0.05, math.radians(0.2)])
        wheel.append(compose(wheel[-1], noisy))
        rel, fit = icp(scans[k - 1], scans[k], init=tuple(noisy))
        rels.append(rel)
        fits.append(fit)
        odo.append(compose(odo[-1], rel))
    odo, wheel = np.array(odo), np.array(wheel)
    e_w = np.hypot(*(wheel[:, :2] - poses[:, :2]).T)
    e_o = np.hypot(*(odo[:, :2] - poses[:, :2]).T)
    print('\n一、相邻两圈之间的相对运动')
    print('  轮速 + 陀螺仪（比例偏 2%%、每步多转 0.4°）：绕一圈回来，位置差 %.1f 米' % e_w[-1])
    print('  扫描匹配 ICP：相邻两圈的平均贴合距离 %.3f 米；绕一圈回来，位置差 %.2f 米、朝向差 %.2f°' % (
        np.mean(fits), e_o[-1], math.degrees(abs(wrap(odo[-1, 2] - poses[-1, 2])))))
    print('  （误差一圈一圈往上累：一段一段的小误差加起来，叫“漂移”）')

    rel_loop, fit_loop = icp(scans[0], scans[-1], init=tuple(relative(odo[0], odo[-1])), max_d=4.0)
    print('\n二、回环：最后一圈和第一圈很像（回到了起点）')
    print('  用 ICP 把最后一圈贴到第一圈上：贴合距离 %.3f 米 → 得到一条“回环边”' % fit_loop)
    wrels = [relative(wheel[k], wheel[k + 1]) for k in range(n - 1)]
    loop = (0, n - 1, rel_loop, (100.0, 100.0, 1000.0))
    g1 = pose_graph(wheel, [(k, k + 1, wrels[k], (10.0, 10.0, 100.0)) for k in range(n - 1)] + [loop])
    e1 = np.hypot(*(g1[:, :2] - poses[:, :2]).T)
    print('  轮速里程计 + 这一条回环边，做位姿图优化：全程平均误差 %.2f 米 → %.2f 米，最大 %.2f 米 → %.2f 米' % (
        e_w.mean(), e1.mean(), e_w.max(), e1.max()))
    edges = [(k, k + 1, rels[k], (100.0, 100.0, 1000.0)) for k in range(n - 1)] + [loop]
    opt = pose_graph(odo, edges)
    e_p = np.hypot(*(opt[:, :2] - poses[:, :2]).T)
    print('  ICP 里程计 + 回环边：终点误差 %.2f 米 → %.2f 米；全程平均 %.2f 米 → %.2f 米（ICP 本来就准，回环只把终点拉回来，中间反而摊上了一点）' % (
        e_o[-1], e_p[-1], e_o.mean(), e_p.mean()))
    bad = pose_graph(odo, edges[:-1] + [(0, n - 1, rel_loop + [6.0, 0, 0], (100.0, 100.0, 1000.0))])
    print('  如果回环边是错的（两个地方长得像、配错了，差 6 米）：ICP 那一组的全程平均误差变成 %.2f 米' % np.hypot(*(bad[:, :2] - poses[:, :2]).T).mean())
