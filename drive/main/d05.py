# 第 5 步新写的代码
# ---------------- 从点云里找出车和人 ----------------
LIDAR_H = 1.9


def remove_ground(P, h=0.25):
    """地是平的：车身系里高度低于 h 的点当成地面。真实的路不平，要用 RANSAC 或网格里分块拟合。"""
    z = P[:, 2] + LIDAR_H
    return P[z > h], z[z > h]


def clusters(P, cell=0.4):
    """把点放进俯视的格子里，相邻（八个方向）的有点格子连成一团。返回每个点属于第几团。"""
    ij = np.floor(P[:, :2] / cell).astype(int)
    cells = {}
    for k, key in enumerate(map(tuple, ij)):
        cells.setdefault(key, []).append(k)
    lab, n = {}, 0
    for start in cells:
        if start in lab:
            continue
        stack, lab[start] = [start], n
        while stack:
            a, b = stack.pop()
            for da in (-1, 0, 1):
                for db in (-1, 0, 1):
                    q = (a + da, b + db)
                    if q in cells and q not in lab:
                        lab[q] = n
                        stack.append(q)
        n += 1
    out = np.empty(len(P), int)
    for key, idx in cells.items():
        out[idx] = lab[key]
    return out, n


def fit_box(Q, sensor=(0.0, 0.0), prior=None):
    """L 形拟合：在 0—90° 里找一个角度，让点尽量贴着矩形的两条边（“贴边程度”最高）。
    激光只能打到车朝着我们的一两个面，所以点云在俯视图里是一个 L 或一条线。
    prior=(长, 宽)：把框往远离传感器的方向撑到正常的大小。返回 (cx, cy, yaw, l, w)。"""
    best = None
    for a in np.radians(np.arange(0, 90, 1)):
        q = Q @ rot2(a)
        lo, hi = q.min(0), q.max(0)
        d = np.minimum(np.minimum(q[:, 0] - lo[0], hi[0] - q[:, 0]), np.minimum(q[:, 1] - lo[1], hi[1] - q[:, 1]))
        score = np.sum(1.0 / np.maximum(d, 0.05))
        if best is None or score > best[0]:
            best = (score, a, lo.copy(), hi.copy())
    _, a, lo, hi = best
    if prior is not None:
        s_loc = np.asarray(sensor) @ rot2(a)
        ext = hi - lo
        L, Wd = prior
        if ext.max() > Wd + 0.6:                       # 看见了长边：长的那根轴是车长
            want = np.array([L, Wd]) if ext[0] >= ext[1] else np.array([Wd, L])
        else:                                          # 只看见车头或车尾：车身朝远离我们的方向伸出去
            far = np.abs((lo + hi) / 2 - s_loc)
            want = np.array([L, Wd]) if far[0] >= far[1] else np.array([Wd, L])
        for k in range(2):
            if ext[k] < want[k]:
                if (lo[k] + hi[k]) / 2 > s_loc[k]:
                    hi[k] = lo[k] + want[k]
                else:
                    lo[k] = hi[k] - want[k]
    c = rot2(a) @ ((lo + hi) / 2)
    l, wd = hi - lo
    if wd > l:
        l, wd, a = wd, l, a + math.pi / 2
    return float(c[0]), float(c[1]), float(wrap(a)), float(l), float(wd)


def detect(P, prior=True):
    """返回检测结果列表：(类别, 分数, cx, cy, yaw, l, w)，都在激光雷达系（俯视）里。"""
    Q, z = remove_ground(P)
    lab, n = clusters(Q)
    dets = []
    for k in range(n):
        m = lab == k
        if m.sum() < 3:
            continue
        pts, zz = Q[m, :2], z[m]
        cx, cy, yaw, l, wd = fit_box(pts)
        top = zz.max()
        if l < 1.2 and wd < 1.2 and 1.2 < top < 2.2:
            cls, pr = 'ped', (0.6, 0.6)
        elif l < 6.5 and wd < 2.8 and top < 2.4 and top > 0.8:
            cls, pr = 'car', (4.5, 1.9)
        else:
            continue                                   # 楼、树、墙：不是我们要找的
        if prior:
            cx, cy, yaw, l, wd = fit_box(pts, prior=pr)
        dets.append((cls, min(1.0, m.sum() / 40.0), cx, cy, yaw, l, wd))
    return dets


def poly_area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def cross2(u, v):
    return u[0] * v[1] - u[1] * v[0]


def clip(subject, clipper):
    """萨瑟兰-霍奇曼：用凸多边形 clipper 去裁 subject，剩下的就是重叠部分。"""
    out = list(subject)
    n = len(clipper)
    sgn = 1 if cross2(clipper[1] - clipper[0], clipper[2] - clipper[1]) > 0 else -1
    for i in range(n):
        a, b = clipper[i], clipper[(i + 1) % n]
        inp, out = out, []
        if not inp:
            break
        inside = lambda p: sgn * cross2(b - a, p - a) >= 0
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]
            if inside(q):
                if not inside(p):
                    out.append(seg_x(p, q, a, b))
                out.append(q)
            elif inside(p):
                out.append(seg_x(p, q, a, b))
    return np.array(out)


def seg_x(p, q, a, b):
    d1, d2 = q - p, b - a
    t = cross2(a - p, d2) / cross2(d1, d2)
    return p + t * d1


def iou_bev(b1, b2):
    """两个俯视旋转框的交并比。框写成 (cx, cy, yaw, l, w)。"""
    p1 = Box(0, '', *b1[:3], b1[3], b1[4], 1).corners2d()
    p2 = Box(0, '', *b2[:3], b2[3], b2[4], 1).corners2d()
    inter = clip(p1, p2)
    ia = poly_area(inter) if len(inter) >= 3 else 0.0
    return ia / (b1[3] * b1[4] + b2[3] * b2[4] - ia)


def average_precision(scores, tps, n_gt):
    """把所有检测按分数从高到低排，算 精确率-召回率 曲线下的面积（每个召回率取它右边最高的精确率）。"""
    if n_gt == 0:
        return float('nan')
    order = np.argsort(-np.asarray(scores), kind='stable')
    tp = np.asarray(tps, float)[order]
    ctp, cfp = np.cumsum(tp), np.cumsum(1 - tp)
    rec = ctp / n_gt
    prec = ctp / np.maximum(ctp + cfp, 1e-9)
    mrec = np.r_[0, rec, 1]
    mpre = np.r_[0, prec, 0]
    for i in range(len(mpre) - 2, -1, -1):
        mpre[i] = max(mpre[i], mpre[i + 1])
    idx = np.where(mrec[1:] != mrec[:-1])[0]
    return float(np.sum((mrec[idx + 1] - mrec[idx]) * mpre[idx + 1]))


def gt_boxes(world, ft, hit, boxes, kinds=('car', 'ped'), rmax=50.0, min_pts=5):
    """真值：激光雷达系里、rmax 米以内、身上至少 min_pts 个点的车和人。"""
    T = ft.lookup('lidar', 'world')
    out = []
    for k, b in enumerate(boxes):
        if b.kind not in kinds:
            continue
        c = apply(T, np.array([[b.x, b.y, 0.0]]))[0]
        yaw = wrap(b.yaw + math.atan2(T[1, 0], T[0, 0]))
        if math.hypot(c[0], c[1]) <= rmax and (hit == k).sum() >= min_pts:
            out.append((b.kind, c[0], c[1], yaw, b.l, b.w))
    return out


def match(dets, gts, cls, thr, key='iou'):
    """按分数从高到低，每个检测去配一个还没被配走的真值。返回 [(分数, 是否配上)] 和真值个数。"""
    D = sorted([d for d in dets if d[0] == cls], key=lambda d: -d[1])
    G = [g for g in gts if g[0] == cls]
    used = [False] * len(G)
    res = []
    for d in D:
        best, bj = -1, -1
        for j, g in enumerate(G):
            if used[j]:
                continue
            if key == 'iou':
                v = iou_bev(d[2:7], g[1:6])
                ok = v >= thr
            else:
                v = -math.hypot(d[2] - g[1], d[3] - g[2])
                ok = -v <= thr
            if ok and v > best:
                best, bj = v, j
        if bj >= 0:
            used[bj] = True
        res.append((d[1], bj >= 0))
    return res, len(G)


def frames(n=20, seed=0, every=10, n_cars=20, n_peds=8):
    """让小镇跑起来，每隔 every 步（每步 0.1 秒）拍一帧：返回 (世界, 坐标系树, 点云, 打中了谁, 东西列表)。"""
    w = World(n_cars=n_cars, seed=seed, n_peds=n_peds)
    rng = np.random.default_rng(seed + 100)
    for i in range(n * every):
        w.step(0.1)
        if (i + 1) % every == 0:
            ft = ego_tree(w.ego)
            P, ring, hit, boxes = lidar_scan(w, ft, rng)
            yield w, ft, P, hit, boxes


def demo():
    rows = {True: {'car': ([], [], 0), 'ped': ([], [], 0)}, False: {'car': ([], [], 0), 'ped': ([], [], 0)}}
    acc = {(p, c, t): [[], [], 0] for p in (True, False) for c in ('car', 'ped') for t in (0.3, 0.5, 0.7)}
    by_dist = {r: [0, 0] for r in (20, 35, 50)}
    nf = 0
    for w, ft, P, hit, boxes in frames(20):
        nf += 1
        gts = gt_boxes(w, ft, hit, boxes)
        for prior in (False, True):
            dets = detect(P, prior)
            for cls in ('car', 'ped'):
                for thr in (0.3, 0.5, 0.7):
                    res, ng = match(dets, gts, cls, thr)
                    a = acc[(prior, cls, thr)]
                    a[0] += [r[0] for r in res]
                    a[1] += [r[1] for r in res]
                    a[2] += ng
        dets = detect(P, True)
        for g in gts:
            if g[0] != 'car':
                continue
            dd = math.hypot(g[1], g[2])
            key = 20 if dd <= 20 else (35 if dd <= 35 else 50)
            by_dist[key][1] += 1
            if any(d[0] == 'car' and iou_bev(d[2:7], g[1:6]) >= 0.5 for d in dets):
                by_dist[key][0] += 1
    print('跑了 %d 帧（每秒一帧），每帧：去地面 → 俯视格子聚类 → 拟合旋转框 → 按大小分成车和人' % nf)
    print('真值：50 米以内、身上至少 5 个激光点的车 %d 个次、人 %d 个次' % (acc[(True, 'car', .5)][2], acc[(True, 'ped', .5)][2]))
    print('\n平均精度 AP（越接近 1 越好）       IoU≥0.3   IoU≥0.5   IoU≥0.7')
    for prior in (False, True):
        for cls in ('car', 'ped'):
            vals = [average_precision(*acc[(prior, cls, t)]) for t in (0.3, 0.5, 0.7)]
            print('  %-4s %-16s          %.3f     %.3f     %.3f' % ('车' if cls == 'car' else '人', '按车的大小撑开框' if prior else '框只包住看见的点', *vals))
    print('\n车的召回率（IoU≥0.5 算找到），按距离分：')
    for k, lab in ((20, ' 0—20 米'), (35, '20—35 米'), (50, '35—50 米')):
        f, n = by_dist[k]
        print('  %s：%3d / %3d = %.0f%%' % (lab, f, n, 100 * f / max(n, 1)))
    a = (0, 0, 0.0, 4.5, 1.9)
    print('\n交并比的手感：两个 4.5×1.9 的框')
    for dx, dyaw in ((0.5, 0), (1.0, 0), (0.0, 10), (0.0, 30)):
        print('  错开 %.1f 米、转了 %2d°：IoU = %.2f' % (dx, dyaw, iou_bev(a, (dx, 0, math.radians(dyaw), 4.5, 1.9))))
