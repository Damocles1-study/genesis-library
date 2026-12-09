# 第 6 步新写的代码
# ---------------- 占用栅格：哪里有东西、哪里是空的、哪里不知道 ----------------
class OccGrid:
    """世界系里固定的一张格子地图，每格记一个对数几率（log-odds）：正数是“有东西”，负数是“空的”，0 是不知道。"""

    def __init__(self, x0=-20.0, y0=-20.0, size=160.0, res=0.5):
        self.x0, self.y0, self.res = x0, y0, res
        self.n = int(size / res)
        self.L = np.zeros((self.n, self.n))
        self.hit_l, self.miss_l, self.lim = 0.85, -0.4, 4.0

    def ij(self, xy):
        return np.floor((np.asarray(xy) - [self.x0, self.y0]) / self.res).astype(int)

    def update(self, origin, ends, hit_mask):
        """origin：传感器在世界系的位置；ends：每条射线的终点（N×2）；hit_mask：终点是不是打到了东西。
        射线经过的格子更“空”，打到东西的终点格子更“满”。"""
        step = self.res / 2
        free = np.zeros_like(self.L)
        for e, h in zip(ends, hit_mask):
            d = e - origin
            L = np.hypot(*d)
            m = max(1, int(L / step))
            ts = np.arange(m) / m
            pts = origin + ts[:, None] * d
            if h:
                pts = pts[np.hypot(*(pts - e).T) > self.res]
            ij = self.ij(pts)
            ok = (ij >= 0).all(1) & (ij < self.n).all(1)
            free[ij[ok, 0], ij[ok, 1]] = 1                  # 同一帧里同一格只记一次
        hits = np.zeros_like(self.L)
        ij = self.ij(ends[hit_mask])
        ok = (ij >= 0).all(1) & (ij < self.n).all(1)
        hits[ij[ok, 0], ij[ok, 1]] = 1
        free[hits > 0] = 0
        self.L = np.clip(self.L + self.miss_l * free + self.hit_l * hits, -self.lim, self.lim)

    def classes(self):
        return np.where(self.L > 0.4, 2, np.where(self.L < -0.3, 0, 1))   # 0 空、1 不知道、2 有东西

    def save_pgm(self, path):
        c = self.classes()
        img = np.choose(c, [235, 128, 20]).astype(np.uint8).T[::-1]
        with open(path, 'wb') as fh:
            fh.write(b'P5 %d %d 255\n' % (self.n, self.n) + img.tobytes())


def scan2d(P, T_world_lidar, bins=360, max_r=60.0):
    """把三维点云压成一圈二维扫描：每个方位角里，取最近的一个“障碍物点”（离地 0.3—2.5 米）。
    没有障碍物的方向，就用地面点最远能看到哪儿，那一段算空的。"""
    z = P[:, 2] + LIDAR_H
    az = np.arctan2(P[:, 1], P[:, 0])
    r = np.hypot(P[:, 0], P[:, 1])
    k = ((az + math.pi) / (2 * math.pi) * bins).astype(int) % bins
    obst = (z > 0.3) & (z < 2.5)
    ends, hits = [], []
    for b in range(bins):
        m = k == b
        if not m.any():
            continue
        mo = m & obst
        if mo.any():
            j = np.where(mo)[0][np.argmin(r[mo])]
            if r[j] <= max_r:
                ends.append(P[j, :2])
                hits.append(True)
                continue
        mg = m & (z <= 0.3)
        if mg.any():
            j = np.where(mg)[0][np.argmax(r[mg])]
            ends.append(P[j, :2] * min(1.0, max_r / max(r[j], 1e-6)))
            hits.append(False)
    ends = apply(T_world_lidar[[0, 1, 3]][:, [0, 1, 3]], np.array(ends))
    return ends, np.array(hits)


def gt_raster(grid, boxes):
    occ = np.zeros_like(grid.L, bool)
    xs = grid.x0 + (np.arange(grid.n) + .5) * grid.res
    X, Y = np.meshgrid(xs, xs, indexing='ij')
    for b in boxes:
        c, s = math.cos(b.yaw), math.sin(b.yaw)
        dx, dy = X - b.x, Y - b.y
        occ |= (np.abs(c * dx + s * dy) <= b.l / 2 + grid.res / 2) & (np.abs(-s * dx + c * dy) <= b.w / 2 + grid.res / 2)
    return occ


def bev_raster(P, size=64.0, res=0.5):
    """以自车为中心的俯视“图片”，三个通道：非地面点数（取对数）、最高点高度、地面点数（取对数）。
    这就是很多三维检测网络吃进去的东西的最简版（PointPillars、CenterPoint 把每格的点先过一个小网络）。"""
    n = int(size / res)
    z = P[:, 2] + LIDAR_H
    ij = np.floor((P[:, :2] + size / 2) / res).astype(int)
    ok = (ij >= 0).all(1) & (ij < n).all(1)
    ij, z = ij[ok], z[ok]
    img = np.zeros((3, n, n), np.float32)
    ng = z > 0.25
    np.add.at(img[0], (ij[ng, 0], ij[ng, 1]), 1)
    np.maximum.at(img[1], (ij[ng, 0], ij[ng, 1]), np.minimum(z[ng], 3.0) / 3.0)
    np.add.at(img[2], (ij[~ng, 0], ij[~ng, 1]), 1)
    img[0] = np.log1p(img[0])
    img[2] = np.log1p(img[2])
    return img


def demo():
    w = World(n_cars=20, seed=0, n_peds=8)
    g = OccGrid()
    rng = np.random.default_rng(11)
    T_before = None
    for i in range(300):                                   # 开 30 秒，每 0.5 秒建一次图
        w.step(0.1)
        if i % 5 == 4:
            ft = ego_tree(w.ego)
            P, ring, hit, boxes = lidar_scan(w, ft, rng)
            T = ft.lookup('world', 'lidar')
            ends, hits = scan2d(P, T)
            g.update(T[:2, 3], ends, hits)
            if i == 4:
                T_before = g.classes().copy()
    c = g.classes()
    print('格子地图 %d×%d，每格 %.1f 米；开了 %.0f 秒，每 0.5 秒用一圈激光更新一次' % (g.n, g.n, g.res, w.t))
    print('  第一帧之后：空 %5d 格，有东西 %4d 格，不知道 %5d 格' % ((T_before == 0).sum(), (T_before == 2).sum(), (T_before == 1).sum()))
    print('  30 秒之后：空 %5d 格，有东西 %4d 格，不知道 %5d 格' % ((c == 0).sum(), (c == 2).sum(), (c == 1).sum()))
    st = gt_raster(g, w.static)
    occ = c == 2
    print('  “有东西”的格子里，%.0f%% 是楼和树（真值）；其余是路上的车和人留下的，或者噪声' % (100 * (occ & st).sum() / max(occ.sum(), 1)))
    print('  楼和树的格子里，被看见（标成有东西）的占 %.0f%%：楼的里面看不见，永远是“不知道”' % (100 * (occ & st).sum() / max(st.sum(), 1)))
    g.save_pgm(outpath('occ.pgm'))
    print('  存成 out/occ.pgm：白是空的，灰是不知道，黑是有东西')
    B = 8                                              # 每 8×8 格（4×4 米）并成一个字符：有东西优先，其次是空
    nb = g.n // B
    blk = c[:nb * B, :nb * B].reshape(nb, B, nb, B).transpose(0, 2, 1, 3).reshape(nb, nb, -1)
    ch = np.where((blk == 2).any(-1), '#', np.where((blk == 0).sum(-1) > B * B // 3, '.', ' '))
    print('\n缩小了看（每个字符 4 米宽、8 米高；. 空  # 有东西  空格 不知道）：')
    for r in range(nb - 1, -1, -2):
        print('  ' + ''.join(ch[:, r]).rstrip())
    w2 = World(n_cars=20, seed=0, n_peds=8)
    for _ in range(30):
        w2.step(0.1)
    P, _, _, _ = lidar_scan(w2, ego_tree(w2.ego), rng)
    img = bev_raster(P)
    print('\n以自车为中心的俯视图（64×64 米，三个通道）：形状 %s，有点的格子 %d 个' % (img.shape, int((img[0] > 0).sum())))
