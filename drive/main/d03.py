# 第 3 步新写的代码
# ---------------- 激光雷达和毫米波雷达 ----------------
LIDAR_ELEV = np.radians(np.linspace(-15, 15, 16))     # 16 线，上下各 15 度
LIDAR_AZ = np.radians(np.arange(0, 360, 0.4))         # 水平每 0.4 度一束
LIDAR_MAX = 100.0


def ray_boxes(o, d, boxes):
    """一批射线（起点 o、方向 d，都是世界系 N×3）和一批长方体求最近交点。
    返回每条射线的距离（打不中是 inf）和打中的东西的编号（-1 是没打中）。"""
    n = len(d)
    best = np.full(n, np.inf)
    hit = np.full(n, -1)
    for k, b in enumerate(boxes):
        c, s = math.cos(b.yaw), math.sin(b.yaw)
        ox, oy = o[:, 0] - b.x, o[:, 1] - b.y                 # 变到长方体自己的坐标系里，问题变成“射线和轴对齐的盒子”
        lo = np.c_[c * ox + s * oy, -s * ox + c * oy, o[:, 2] - b.z0]
        ld = np.c_[c * d[:, 0] + s * d[:, 1], -s * d[:, 0] + c * d[:, 1], d[:, 2]]
        bmin = np.array([-b.l / 2, -b.w / 2, 0.0])
        bmax = np.array([b.l / 2, b.w / 2, b.h])
        with np.errstate(divide='ignore', invalid='ignore'):
            t1 = (bmin - lo) / ld
            t2 = (bmax - lo) / ld
        tn = np.nanmax(np.minimum(t1, t2), axis=1)
        tf = np.nanmin(np.maximum(t1, t2), axis=1)
        ok = (tf >= tn) & (tf > 0) & (tn < best)
        tn = np.where(tn > 0, tn, tf)
        upd = ok & (tn < best)
        best[upd] = tn[upd]
        hit[upd] = k
    return best, hit


def lidar_rays(T_world_lidar):
    el, az = np.meshgrid(LIDAR_ELEV, LIDAR_AZ, indexing='ij')
    d = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], -1).reshape(-1, 3)
    ring = np.repeat(np.arange(len(LIDAR_ELEV)), len(LIDAR_AZ))
    dw = d @ T_world_lidar[:3, :3].T
    o = np.tile(T_world_lidar[:3, 3], (len(d), 1))
    return o, dw, ring


def raycast(o, dw, boxes, noise=0.02, rng=None):
    rng = rng or np.random.default_rng(0)
    r, hit = ray_boxes(o, dw, boxes)
    with np.errstate(divide='ignore', invalid='ignore'):
        tg = -o[:, 2] / dw[:, 2]                     # 地面 z = 0
    gnd = (dw[:, 2] < 0) & (tg < r)
    r = np.where(gnd, tg, r)
    hit = np.where(gnd, -2, hit)                     # -2 表示打在地上
    ok = r < LIDAR_MAX
    r = r + rng.normal(0, noise, len(r))
    return r, hit, ok


def lidar_scan(world, ft, rng=None):
    """扫一圈。返回激光雷达系里的点 (N×3)、每个点是第几线、打中了谁（-2 地面，其余是 boxes 的下标）。"""
    T = ft.lookup('world', 'lidar')
    boxes = world.boxes()
    o, dw, ring = lidar_rays(T)
    r, hit, ok = raycast(o, dw, boxes, rng=rng)
    pw = o[ok] + dw[ok] * r[ok, None]
    pl = apply(inv(T), pw)
    return pl, ring[ok], hit[ok], boxes


def ransac_plane(P, iters=100, thresh=0.1, rng=None):
    """随机抽三个点定一个平面，数有多少点离它很近；重复多次，留下最好的。"""
    rng = rng or np.random.default_rng(0)
    best, best_in = None, None
    for _ in range(iters):
        a, b, c = P[rng.choice(len(P), 3, replace=False)]
        n = np.cross(b - a, c - a)
        if np.linalg.norm(n) < 1e-6:
            continue
        n = n / np.linalg.norm(n)
        dist = np.abs((P - a) @ n)
        inl = dist < thresh
        if best_in is None or inl.sum() > best_in.sum():
            best, best_in = (n, -n @ a), inl
    n, d0 = best                                     # 用所有内点重新拟合一次（最小二乘）
    Q = P[best_in]
    cen = Q.mean(0)
    n = np.linalg.svd(Q - cen)[2][-1]
    if n[2] < 0:
        n = -n
    return n, -n @ cen, best_in


def radar_scan(world, ft, rng=None):
    """毫米波雷达：每个车给一个点，测距离、方位角和径向速度（多普勒）。看前方 ±60°、150 米。"""
    rng = rng or np.random.default_rng(0)
    e = world.ego
    T = ft.lookup('base', 'world')
    out = []
    ev = np.array([e.v * math.cos(e.yaw), e.v * math.sin(e.yaw)])
    for c in world.cars:
        p = apply(T, np.array([[c.x, c.y, 0.5]]))[0]
        rr = math.hypot(p[0], p[1])
        az = math.atan2(p[1], p[0])
        if rr > 150 or abs(az) > math.radians(60):
            continue
        cv = np.array([c.v * math.cos(c.yaw), c.v * math.sin(c.yaw)])
        los = np.array([c.x - e.x, c.y - e.y]) / max(rr, 1e-6)
        rate = float((cv - ev) @ los)
        out.append((c.id, rr + rng.normal(0, 0.3), az + rng.normal(0, math.radians(1)), rate + rng.normal(0, 0.1)))
    return out


def demo():
    w = World(n_cars=20, seed=0, n_peds=6)
    for _ in range(30):
        w.step(0.1)
    ft = ego_tree(w.ego)
    rng = np.random.default_rng(3)
    P, ring, hit, boxes = lidar_scan(w, ft, rng)
    print('一圈射出 %d 束激光，回来 %d 个点（其余飞出 100 米没碰到东西）' % (len(LIDAR_ELEV) * len(LIDAR_AZ), len(P)))
    np.save(outpath('scan.npy'), np.c_[P, ring, hit])
    print('存成 out/scan.npy：每行 x y z 线号 打中了谁')
    cnt = lambda kind: sum((hit == k).sum() for k, b in enumerate(boxes) if b.kind == kind)
    print('其中打在地上 %d 个，楼上 %d 个，树上 %d 个，车上 %d 个，人身上 %d 个' % (
        (hit == -2).sum(), cnt('building'), cnt('tree'), cnt('car'), cnt('ped')))
    print('\n100 米以内的车和人，身上各落了几个点（越远越少，被挡住就是 0）：')
    e = w.ego
    near = sorted((math.hypot(b.x - e.x, b.y - e.y), k, b) for k, b in enumerate(boxes) if b.kind in ('car', 'ped'))
    for dd, k, b in near:
        if dd > 100:
            continue
        if True:
            print('  %-4s %s  距离 %5.1f 米  %4d 个点' % ('车' if b.kind == 'car' else '行人', b.id, math.hypot(b.x - e.x, b.y - e.y), (hit == k).sum()))
    n, d0, inl = ransac_plane(P, rng=np.random.default_rng(4))
    print('\nRANSAC 找地面：法向量 (%.3f, %.3f, %.3f)，激光雷达离地 %.2f 米（装的时候是 1.90），内点 %d 个' % (n[0], n[1], n[2], d0, inl.sum()))
    print('\n毫米波雷达（看前方 ±60°）：')
    for cid, rr, az, rate in radar_scan(w, ft, np.random.default_rng(5)):
        print('  %s  距离 %5.1f 米  方位 %+5.1f°  径向速度 %+5.1f 米/秒（负数是在靠近）' % (cid, rr, math.degrees(az), rate))
