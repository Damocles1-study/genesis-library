# 第 17 步新写的代码
# ---------------- 优化和速度规划：把路径抹平、按弯道限速、S-T 图上的动态规划 ----------------
def smooth_matrix(n, w_s, w_r):
    """代价 = w_s·Σ|p[i-1] − 2p[i] + p[i+1]|² + w_r·Σ|p[i] − r[i]|²，两端固定。
    对每个坐标这是一个二次函数，最小值满足线性方程 A p = w_r·r（再加上两端的约束）。返回 A。"""
    D = np.zeros((n - 2, n))
    for i in range(n - 2):
        D[i, i:i + 3] = (1, -2, 1)
    return w_s * D.T @ D + w_r * np.eye(n)


def smooth_path(R, w_s=10.0, w_r=1.0):
    """最小二乘一步解出平滑后的路径（两端不动）。"""
    R = np.asarray(R, float)
    n = len(R)
    A = smooth_matrix(n, w_s, w_r)
    P = R.copy()
    inner = slice(1, n - 1)
    for k in range(2):
        b = w_r * R[:, k] - A[:, 0] * R[0, k] - A[:, -1] * R[-1, k]
        P[inner, k] = np.linalg.solve(A[inner, inner], b[inner])
    return P


def smooth_gd(R, w_s=10.0, w_r=1.0, lr=None, tol=1e-3, max_it=200000):
    """同一个代价，用梯度下降一步一步走。学习率取能保证收敛的最大值 1 / (最大特征值)。返回路径和走了多少步。"""
    R = np.asarray(R, float)
    n = len(R)
    A = smooth_matrix(n, w_s, w_r)
    Ai = A[1:-1, 1:-1]
    lr = lr or 1.0 / np.linalg.eigvalsh(Ai).max()
    target = smooth_path(R, w_s, w_r)
    P = R.copy()
    for it in range(1, max_it + 1):
        grad = A @ P - w_r * R
        P[1:-1] -= lr * grad[1:-1]
        if np.abs(P - target).max() < tol:
            return P, it, float(np.linalg.cond(Ai))
    return P, max_it, float(np.linalg.cond(Ai))


def curvature(P):
    P = np.asarray(P, float)
    d1 = np.gradient(P, axis=0)
    d2 = np.gradient(d1, axis=0)
    return np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum(np.hypot(d1[:, 0], d1[:, 1]) ** 3, 1e-9)


def resample(P, step=0.5):
    P = np.asarray(P, float)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    u = np.arange(0, s[-1] + 1e-9, step)
    return np.stack([np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])], 1)


def st_dp(blocked, v_want=12.0, v_max=15.0, dt=0.5, T=8.0, ds=1.0, S=110.0, v0=12.0, w_v=1.0, w_a=4.0, a_lim=4.0):
    """S-T 图上的动态规划：横轴时间（每 0.5 秒一列），纵轴沿路线的距离（每 1 米一格）。
    blocked(t, s) 为真表示那一刻那个位置被别人占着（再加上安全距离）。
    每一列的每一格记住“最便宜的来路”；从上一格到这一格的速度 = 距离 / 0.5 秒，加速度用上一格记下的速度算
    （这是一个近似，不完全精确，但很常用）。代价 = w_v·(速度 − 想开的速度)² + w_a·加速度²。"""
    nt, ns = int(round(T / dt)) + 1, int(round(S / ds)) + 1
    INF = math.inf
    cost = np.full((nt, ns), INF)
    vel = np.zeros((nt, ns))
    par = np.full((nt, ns), -1, int)
    cost[0, 0], vel[0, 0] = 0.0, v0
    for i in range(1, nt):
        t = i * dt
        for j in range(ns):
            if blocked(t, j * ds):
                continue
            best, bv, bp = INF, 0.0, -1
            lo = max(0, j - int(v_max * dt / ds))
            for k in range(lo, j + 1):
                if cost[i - 1, k] == INF:
                    continue
                v = (j - k) * ds / dt
                a = (v - vel[i - 1, k]) / dt
                if abs(a) > a_lim:
                    continue
                # 中间经过的格子也不能被占着（例如半秒里冲过一个正在过马路的人）
                if any(blocked(t - dt / 2, (k + j) / 2 * ds) for _ in (0,)):
                    continue
                c = cost[i - 1, k] + (w_v * (v - v_want) ** 2 + w_a * a * a) * dt
                if c < best:
                    best, bv, bp = c, v, k
            cost[i, j], vel[i, j], par[i, j] = best, bv, bp
    j = int(np.argmin(cost[-1]))
    if cost[-1, j] == INF:
        return None
    s = [j * ds]
    for i in range(nt - 1, 0, -1):
        j = par[i, j]
        s.append(j * ds)
    s = np.array(s[::-1])
    v = np.diff(s) / dt
    a = np.diff(np.concatenate([[v0], v])) / dt
    jerk = np.diff(a) / dt
    return dict(s=s, v=v, a=a, jerk=jerk, cost=float(cost[-1].min()))


def demo():
    g, res = parking_lot()
    P, _ = grid_astar(g, res, (4.0, 9.0), (31.6, 2.6))
    R = resample(P, 0.5)
    print('一、把格子 A* 的锯齿路径抹平：两端不动，平滑项权重 w_s，贴近原路径的权重 1')
    print('  w_s        最小转弯半径     离原路径最远    车身中心压到障碍')
    for ws in (0.0, 1.0, 10.0, 100.0, 1000.0):
        Q = smooth_path(R, ws, 1.0)
        k = curvature(Q)[2:-2].max()
        dev = np.hypot(*(Q - R).T).max()
        hit = sum(occupied(g, res, x, y) for x, y in Q)
        print('  %-8g   %6.1f 米         %5.2f 米          %d 个点' % (ws, 1 / k, dev, hit))
    print('  抹得越平，越离开原来那条躲着障碍的路；真实系统会把“离障碍多远”也写进代价或约束里')
    for ws in (1.0, 10.0, 100.0):
        _, it, cond = smooth_gd(R, ws, 1.0)
        print('  同一个问题用梯度下降：w_s = %-4g 要走 %6d 步才和一步解出来的答案差不到 1 毫米（条件数 %.0f）' % (ws, it, cond))

    print('\n二、弯道限速：横向加速度不超过 2 米/秒²，最高速度 = √(2 / 曲率)')
    lanes = build_town()
    for turn, nm in (('R', '右转'), ('S', '直行'), ('L', '左转')):
        ln = next(l for l in lanes if l.kind == 'turn' and l.turn == turn)
        k = curvature(ln.pts)[1:-1].max()
        if k < 1e-6:
            print('  路口里的%s车道：直线，不受限' % nm)
        else:
            print('  路口里的%s车道：最小半径 %4.1f 米，限速 %.1f 米/秒（%.0f 公里/时）' % (nm, 1 / k, math.sqrt(2 / k), math.sqrt(2 / k) * 3.6))

    print('\n三、S-T 图上的速度规划：自车 12 米/秒，前方 40 米处有一个人要过马路（占住 37—43 米）')
    for t0, t1 in ((1.0, 3.0), (3.0, 5.0), (3.3, 5.3), (5.0, 7.0)):
        r = st_dp(lambda t, s, t0=t0, t1=t1: t0 <= t <= t1 and 37.0 - 6.0 <= s <= 43.0 + 1.0)
        pass_t = np.interp(43.0, r['s'], np.arange(len(r['s'])) * 0.5) if r['s'][-1] > 43 else math.inf
        what = '人走过去以后再过' if pass_t > t1 else ('加速抢在人前面过去' if r['a'].max() > 0.5 else '在人到之前过去')
        print('  人在第 %.1f—%.1f 秒过马路：%s（第 %.1f 秒过那条线）；最低速度 %.1f、最大减速 %.1f、最大加速 %.1f 米/秒²，最大加加速度 %.0f 米/秒³' % (
            t0, t1, what, pass_t, r['v'].min(), max(0, -r['a'].min()), max(0, r['a'].max()), np.abs(r['jerk']).max()))
    print('  第三行有两个毛病。一是代价函数只罚“慢”和“急”，于是它选了加速去抢；二是它其实第 3.4 秒才过线，人第 3.3 秒已经到了：')
    print('  它只在每 0.5 秒的格子上（和两格中间）检查冲突，冲突正好漏在格子之间。')
    print('  “遇到行人让行”要写成硬规则，检查冲突的时间要比格子细，安全距离要把时间误差也算进去')
    print('  动态规划给出的是“让还是抢”的大方向，速度曲线还很粗（每 0.5 秒一跳）；真实系统接着用二次规划把它抹平')
