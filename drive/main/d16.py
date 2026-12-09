# 第 16 步新写的代码
# ---------------- 运动规划：格子上的 A*、混合 A*、Frenet 坐标里的采样 ----------------
WHEELBASE = 2.7                    # 轴距
MAX_STEER = math.radians(35)       # 最大前轮转角：最小转弯半径 ≈ 2.7 / tan 35° ≈ 3.9 米


def parking_lot(res=0.25):
    """一个 40×24 米的停车场：上下两排停着的车，中间是通道；右下角留一个空车位。返回占用栅格。"""
    W, H = 40.0, 24.0
    g = np.zeros((int(H / res), int(W / res)), bool)

    def box(x0, y0, x1, y1):
        g[int(y0 / res):int(math.ceil(y1 / res)), int(x0 / res):int(math.ceil(x1 / res))] = True
    box(0, 0, W, 0.5); box(0, H - 0.5, W, H); box(0, 0, 0.5, H); box(W - 0.5, 0, W, H)
    for k in range(13):                            # 下面一排车位，每个 2.8 米宽、车身 4.6 米
        x = 2.0 + k * 2.8
        if k != 10:
            box(x + 0.4, 0.5, x + 2.4, 5.1)
    for k in range(13):                            # 上面一排
        box(2.0 + k * 2.8 + 0.4, H - 5.1, 2.0 + k * 2.8 + 2.4, H - 0.5)
    box(14, 10.5, 26, 13.5)                        # 中间一个花坛
    return g, res


def occupied(g, res, x, y):
    i, j = int(y / res), int(x / res)
    return not (0 <= i < g.shape[0] and 0 <= j < g.shape[1]) or bool(g[i, j])


def car_free(g, res, x, y, yaw):
    """车身用三个半径 1.1 米的圆近似：圆心在后轴、车身中部、前部。每个圆检查圆心和周围 8 个点。"""
    c, s = math.cos(yaw), math.sin(yaw)
    for f in (-0.2, 1.35, 2.9):
        cx, cy = x + f * c, y + f * s
        for a in range(0, 360, 45):
            if occupied(g, res, cx + 1.0 * math.cos(math.radians(a)), cy + 1.0 * math.sin(math.radians(a))):
                return False
        if occupied(g, res, cx, cy):
            return False
    return True


def grid_astar(g, res, start, goal, cell=0.5):
    """普通的 8 邻接 A*：把车当成一个点，只看位置不看朝向。返回路径点和展开的节点数。"""
    step = int(round(cell / res))
    G = g[::step, ::step]
    sx, sy, gx, gy = int(start[0] / cell), int(start[1] / cell), int(goal[0] / cell), int(goal[1] / cell)
    pq, came, cost, n = [(0.0, (sx, sy))], {}, {(sx, sy): 0.0}, 0
    while pq:
        _, u = heapq.heappop(pq)
        n += 1
        if u == (gx, gy):
            break
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == dy == 0:
                    continue
                v = (u[0] + dx, u[1] + dy)
                if not (0 <= v[1] < G.shape[0] and 0 <= v[0] < G.shape[1]) or G[v[1], v[0]]:
                    continue
                nc = cost[u] + math.hypot(dx, dy)
                if nc < cost.get(v, math.inf):
                    cost[v], came[v] = nc, u
                    heapq.heappush(pq, (nc + math.hypot(v[0] - gx, v[1] - gy), v))
    path, u = [], (gx, gy)
    while u in came or u == (sx, sy):
        path.append(((u[0] + .5) * cell, (u[1] + .5) * cell))
        if u == (sx, sy):
            break
        u = came[u]
    return path[::-1], n


def holo_dist(g, res, goal, cell=0.5):
    """从终点往外做一次迪杰斯特拉，得到每个格子到终点的“绕开障碍的距离”，当作混合 A* 的启发函数。"""
    step = int(round(cell / res))
    G = g[::step, ::step]
    D = np.full(G.shape, np.inf)
    gx, gy = int(goal[0] / cell), int(goal[1] / cell)
    D[gy, gx] = 0.0
    pq = [(0.0, gx, gy)]
    while pq:
        d, x, y = heapq.heappop(pq)
        if d > D[y, x]:
            continue
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                X, Y = x + dx, y + dy
                if (dx or dy) and 0 <= Y < G.shape[0] and 0 <= X < G.shape[1] and not G[Y, X]:
                    nd = d + math.hypot(dx, dy) * cell
                    if nd < D[Y, X]:
                        D[Y, X] = nd
                        heapq.heappush(pq, (nd, X, Y))
    return D, cell


def hybrid_astar(g, res, start, goal, use_holo=True, step=1.5, rev_cost=2.0, switch_cost=5.0, max_n=60000):
    """混合 A*：状态是连续的 (x, y, 朝向)，但按 (1 米, 1 米, 10°) 的格子去重。
    每一步往前或往后开一段 1.5 米的圆弧，转角取五档。终点允许 0.7 米、10° 的误差。"""
    D, dc = holo_dist(g, res, goal) if use_holo else (None, None)

    def h(x, y):
        e = math.hypot(x - goal[0], y - goal[1])
        if D is None:
            return e
        i, j = int(y / dc), int(x / dc)
        hd = D[i, j] if (0 <= i < D.shape[0] and 0 <= j < D.shape[1]) else math.inf
        return max(e, hd if hd < math.inf else e)

    key = lambda x, y, th: (int(x), int(y), int(round(math.degrees(wrap(th)) / 10)) % 36)
    steers = [-MAX_STEER, -MAX_STEER / 2, 0.0, MAX_STEER / 2, MAX_STEER]
    s0 = (start[0], start[1], start[2], 1)
    pq, best, came, n = [(h(*start[:2]), 0.0, s0)], {key(*start): 0.0}, {s0: None}, 0
    goal_state = None
    while pq and n < max_n:
        f, gc, st = heapq.heappop(pq)
        n += 1
        x, y, th, d0 = st
        if math.hypot(x - goal[0], y - goal[1]) < 0.7 and abs(wrap(th - goal[2])) < math.radians(10):
            goal_state = st
            break
        for d in (1, -1):
            for dl in steers:
                X, Y, TH, ok = x, y, th, True
                for _ in range(3):                    # 一段弧分三小步检查碰撞
                    X += d * step / 3 * math.cos(TH)
                    Y += d * step / 3 * math.sin(TH)
                    TH = wrap(TH + d * step / 3 * math.tan(dl) / WHEELBASE)
                    if not car_free(g, res, X, Y, TH):
                        ok = False
                        break
                if not ok:
                    continue
                c = gc + step * (1 if d > 0 else rev_cost) + (switch_cost if d != d0 else 0.0) + 0.3 * abs(dl)
                k = key(X, Y, TH)
                if c < best.get(k, math.inf):
                    best[k] = c
                    ns = (X, Y, TH, d)
                    came[ns] = st
                    heapq.heappush(pq, (c + h(X, Y), c, ns))
    if goal_state is None:
        return None, n
    path, u = [], goal_state
    while u is not None:
        path.append(u)
        u = came[u]
    return path[::-1], n


def hybrid_stats(Ph, step=1.5):
    """混合 A* 路径的长度和最小转弯半径：只在同一个挡位的相邻两段之间算朝向变化，换挡的那一下不算。"""
    L = step * (len(Ph) - 1)
    k = [abs(wrap(b[2] - a[2])) / step for a, b in zip(Ph[1:], Ph[2:]) if a[3] == b[3]]
    k += [abs(wrap(Ph[1][2] - Ph[0][2])) / step]
    return L, max(k)


def path_stats(P):
    P = np.asarray([(p[0], p[1]) for p in P])
    L = float(np.sum(np.hypot(*np.diff(P, axis=0).T)))
    hd = np.arctan2(*np.diff(P, axis=0).T[::-1])
    ds = np.hypot(*np.diff(P, axis=0).T)[1:]
    kappa = np.abs([wrap(a) for a in np.diff(hd)]) / np.maximum(ds, 1e-6)
    return L, float(kappa.max()) if len(kappa) else 0.0


# ---- Frenet 坐标里的采样规划 ----
def quintic(x0, v0, a0, x1, v1, a1, T):
    """五次多项式：0 时刻位置、速度、加速度是 (x0, v0, a0)，T 时刻是 (x1, v1, a1)。返回系数（从常数项起）。"""
    A = np.array([[T ** 3, T ** 4, T ** 5], [3 * T ** 2, 4 * T ** 3, 5 * T ** 4], [6 * T, 12 * T ** 2, 20 * T ** 3]])
    b = np.array([x1 - (x0 + v0 * T + a0 * T * T / 2), v1 - (v0 + a0 * T), a1 - a0])
    c3, c4, c5 = np.linalg.solve(A, b)
    return np.array([x0, v0, a0 / 2, c3, c4, c5])


def quartic(x0, v0, a0, v1, a1, T):
    """四次多项式：只规定终点的速度和加速度，不规定终点位置（速度保持类的纵向规划）。"""
    A = np.array([[3 * T ** 2, 4 * T ** 3], [6 * T, 12 * T ** 2]])
    b = np.array([v1 - (v0 + a0 * T), a1 - a0])
    c3, c4 = np.linalg.solve(A, b)
    return np.array([x0, v0, a0 / 2, c3, c4, 0.0])


def poly_eval(c, t, der=0):
    c = np.asarray(c, float)
    for _ in range(der):
        c = c[1:] * np.arange(1, len(c))
    return sum(ci * t ** i for i, ci in enumerate(c))


def frenet_plan(ego, obstacles, v_want=12.0, dt=0.1, horizon=5.0):
    """直路上的采样规划。ego = (s, v, a, d, d', d'')；obstacles 是 [(s, d, v)]，按匀速往前推。
    终点横向位置取 {0, 1.75, 3.5} 米，时长取 {2, 3, 4, 5} 秒，终点速度取 {0, 4, 8, 12} 米/秒。
    返回所有候选（带被淘汰的原因）和代价最小的那条。"""
    s0, v0, a0, d0, dd0, ddd0 = ego
    out = []
    for dT in (0.0, 1.75, 3.5):
        for T in (2.0, 3.0, 4.0, 5.0):
            for vT in (0.0, 4.0, 8.0, 12.0):
                lat = quintic(d0, dd0, ddd0, dT, 0.0, 0.0, T)
                lon = quartic(s0, v0, a0, vT, 0.0, T)
                t = np.arange(0, T + 1e-9, dt)
                d = poly_eval(lat, t); s = poly_eval(lon, t)
                v = poly_eval(lon, t, 1); a = poly_eval(lon, t, 2)
                jl = poly_eval(lat, t, 3); js = poly_eval(lon, t, 3)
                # 碰撞要看同样长的一段时间（5 秒）：T 以后按终点速度、终点车道接着开
                te = np.arange(T + dt, horizon + 1e-9, dt)
                se = s[-1] + vT * (te - T)
                tc, sc, dc = np.concatenate([t, te]), np.concatenate([s, se]), np.concatenate([d, np.full(len(te), dT)])
                why = None
                if v.min() < -0.1:
                    why = '倒车'
                elif np.abs(a).max() > 4.0:
                    why = '加速度太大'
                elif abs(dT - 1.75) < 1e-6:
                    why = '停在两条车道中间'
                else:
                    for so, do, vo in obstacles:
                        sx = so + vo * tc
                        if np.any((np.abs(sc - sx) < Car.L + 1.0) & (np.abs(dc - do) < Car.W + 0.4)):
                            why = '会撞'
                            break
                cost = 0.1 * float(np.sum(jl ** 2 + js ** 2) * dt) + 2.0 / T + 1.0 * dT ** 2 / 3.5 + 1.5 * (v_want - vT) ** 2 / 12
                out.append(dict(dT=dT, T=T, vT=vT, cost=cost, why=why, s=s, d=d))
    ok = [c for c in out if c['why'] is None]
    return out, (min(ok, key=lambda c: c['cost']) if ok else None)


def demo():
    g, res = parking_lot()
    start, goal = (4.0, 9.0, 0.0), (31.6, 2.6, math.pi / 2)
    print('一、停车场 40×24 米，从左边开进右下角的空车位，倒车入位（停好时车头朝外）')
    P, n = grid_astar(g, res, start[:2], goal[:2])
    L, k = path_stats(P)
    print('  格子 A*（车当成一个点）：展开 %d 个格子，路径 %.1f 米，最急处每米转 %.2f 弧度（半径 %.1f 米）' % (n, L, k, 1 / k))
    print('  可是车的最小转弯半径约 %.1f 米：这条路车开不出来，而且它没管车有多宽' % (WHEELBASE / math.tan(MAX_STEER)))
    for title, uh in (('混合 A*，启发函数只用直线距离：', False), ('混合 A*，启发函数用“绕开障碍的距离”：', True)):
        Ph, n = hybrid_astar(g, res, start, goal, use_holo=uh)
        if Ph is None:
            print('  %s展开 %d 个节点，没找到' % (title, n))
            continue
        L, k = hybrid_stats(Ph)
        sw = sum(1 for a, b in zip(Ph[1:], Ph[2:]) if a[3] != b[3])
        rv = sum(1 for p in Ph[1:] if p[3] < 0)
        print('  %s展开 %d 个节点，%d 段弧、其中倒车 %d 段，换挡 %d 次，路径 %.1f 米，最急处半径 %.1f 米' % (title, n, len(Ph) - 1, rv, sw, L, 1 / max(k, 1e-6)))
    with open(outpath('hybrid_path.csv'), 'w') as f:
        f.write('x,y,yaw,dir\n')
        for p in Ph:
            f.write('%.2f,%.2f,%.3f,%d\n' % p)
    print('  路径写到 out/hybrid_path.csv')

    print('\n二、直路上超一辆停着的车：自车 s = 0、12 米/秒、在右车道（d = 0）；40 米外右车道停着一辆车')
    for title, obs in (('左车道（d = 3.5）没车：', [(40.0, 0.0, 0.0)]),
                       ('左车道有一辆车从后面 15 米处以 16 米/秒超上来：', [(40.0, 0.0, 0.0), (-15.0, 3.5, 16.0)])):
        allc, best = frenet_plan((0.0, 12.0, 0.0, 0.0, 0.0, 0.0), obs)
        why = {}
        for c in allc:
            why[c['why'] or '可行'] = why.get(c['why'] or '可行', 0) + 1
        print(' ', title, '候选 %d 条：' % len(allc) + '，'.join('%s %d' % kv for kv in why.items()))
        if best:
            print('    选中：终点横向 %.2f 米、用 %.0f 秒、终点速度 %.0f 米/秒，代价 %.2f' % (best['dT'], best['T'], best['vT'], best['cost']))
