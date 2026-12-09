# 第 2 步新写的代码
# ---------------- 相机：针孔模型 ----------------
IMG_W, IMG_H = 640, 400
K_CAM = np.array([[400.0, 0.0, 320.0], [0.0, 400.0, 200.0], [0.0, 0.0, 1.0]])
DIST = (-0.12, 0.02)       # 径向畸变 k1、k2：广角镜头边上的直线会弯


def project(K, pts_cam, dist=None):
    """相机系里的点 → 像素 (u, v) 和深度 z。z ≤ 0（在相机后面）的点 u、v 记成 nan。"""
    pts_cam = np.asarray(pts_cam, float)
    z = pts_cam[:, 2]
    with np.errstate(divide='ignore', invalid='ignore'):
        x, y = pts_cam[:, 0] / z, pts_cam[:, 1] / z
    if dist is not None:
        r2 = x * x + y * y
        f = 1 + dist[0] * r2 + dist[1] * r2 * r2
        x, y = x * f, y * f
    u = K[0, 0] * x + K[0, 2]
    v = K[1, 1] * y + K[1, 2]
    bad = z <= 0.05
    u[bad] = np.nan
    v[bad] = np.nan
    return np.c_[u, v], z


def boxes_in_image(world, ft, max_range=80.0):
    """每个看得见的长方体在图上的二维框（左、上、右、下）和到相机的距离。"""
    T = ft.lookup('camera', 'world')
    out = []
    for b in world.boxes():
        c = apply(T, box_corners3d(b))
        if (c[:, 2] < 0.5).any() or np.linalg.norm(c.mean(0)) > max_range:
            continue
        uv, _ = project(K_CAM, c)
        l, t = uv.min(0)
        r, btm = uv.max(0)
        if r < 0 or l > IMG_W or btm < 0 or t > IMG_H:
            continue
        out.append((b, (max(l, 0), max(t, 0), min(r, IMG_W), min(btm, IMG_H)), float(c[:, 2].mean())))
    return out


FACES = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
COLORS = {'car': (200, 70, 40), 'building': (150, 140, 120), 'tree': (60, 120, 60), 'ped': (60, 90, 200)}


def fill_poly(img, poly, color):
    """把一个凸多边形涂进图里（逐像素判断在不在多边形内）。"""
    l, t = np.floor(poly.min(0)).astype(int)
    r, b = np.ceil(poly.max(0)).astype(int)
    l, t, r, b = max(l, 0), max(t, 0), min(r, IMG_W - 1), min(b, IMG_H - 1)
    if l > r or t > b:
        return
    yy, xx = np.mgrid[t:b + 1, l:r + 1]
    inside = np.ones(xx.shape, bool)
    sign = 0
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        cr = (x1 - x0) * (yy - y0) - (y1 - y0) * (xx - x0)
        if sign == 0:
            sign = 1 if np.sum(cr > 0) >= np.sum(cr < 0) else -1
        inside &= cr * sign >= 0
    img[yy[inside], xx[inside]] = color


def render(world, ft, path=None):
    """画一张相机照片：地面、车道中心线的点、各个长方体（远的先画，近的盖上去）。"""
    img = np.zeros((IMG_H, IMG_W, 3), np.uint8)
    img[:] = (176, 196, 222)                               # 天
    T = ft.lookup('camera', 'world')
    Tc = ft.lookup('world', 'camera')
    vv, uu = np.mgrid[0:IMG_H, 0:IMG_W]                     # 地面：从每个像素射一条线，看它落在哪儿
    rays = np.stack([(uu - K_CAM[0, 2]) / K_CAM[0, 0], (vv - K_CAM[1, 2]) / K_CAM[1, 1], np.ones_like(uu, float)], -1)
    dw = rays @ Tc[:3, :3].T
    oz = Tc[2, 3]
    with np.errstate(divide='ignore', invalid='ignore'):
        lam = -oz / dw[..., 2]
    ground = (lam > 0) & (lam < 400)
    shade = np.clip(1 - lam / 400, 0.35, 1)
    img[ground] = (np.array([120, 115, 100]) * shade[ground, None]).astype(np.uint8)
    pts = np.concatenate([l.pts[::2] for l in world.lanes])
    pc = apply(T, np.c_[pts, np.zeros(len(pts))])
    uv, z = project(K_CAM, pc)
    ok = (z > 1) & (uv[:, 0] >= 0) & (uv[:, 0] < IMG_W - 1) & (uv[:, 1] >= 0) & (uv[:, 1] < IMG_H - 1)
    for (u, v) in uv[ok].astype(int):
        img[v:v + 2, u:u + 2] = (235, 215, 120)
    items = []
    for b in world.boxes():
        c = apply(T, box_corners3d(b))
        if (c[:, 2] < 0.3).any():
            continue
        uvc, _ = project(K_CAM, c)
        for f in FACES:
            items.append((float(c[list(f), 2].mean()), uvc[list(f)], b.kind, f))
    items.sort(key=lambda it: -it[0])
    for depth, poly, kind, f in items:
        base = np.array(COLORS[kind], float)
        k = 0.75 if f in ((0, 1, 2, 3), (4, 5, 6, 7)) else (1.0 if f[0] % 2 == 0 else 0.85)
        fill_poly(img, poly, tuple((base * k).astype(np.uint8)))
    if path:
        with open(path, 'wb') as fh:
            fh.write(b'P6 %d %d 255\n' % (IMG_W, IMG_H) + img.tobytes())
    return img


def calib_points():
    """一个“标定架”：两块互相垂直的棋盘格，每块 8×6 个角点，格子 0.1 米。"""
    g = np.array([(i * 0.1, j * 0.1) for j in range(6) for i in range(8)])
    a = np.c_[g[:, 0], np.zeros(len(g)), g[:, 1]]          # 竖在 x-z 平面
    b = np.c_[np.zeros(len(g)), g[:, 0] + 0.1, g[:, 1]]    # 竖在 y-z 平面
    return np.vstack([a, b])


def dlt(X, uv):
    """直接线性变换：由 ≥6 对 三维点↔像素，解出 3×4 投影矩阵 P（差一个比例）。"""
    rows = []
    for (x, y, z), (u, v) in zip(X, uv):
        rows.append([x, y, z, 1, 0, 0, 0, 0, -u * x, -u * y, -u * z, -u])
        rows.append([0, 0, 0, 0, x, y, z, 1, -v * x, -v * y, -v * z, -v])
    _, _, Vt = np.linalg.svd(np.array(rows))
    return Vt[-1].reshape(3, 4)


def rq(M):
    """把 M 分解成 上三角 K × 正交 R（用 QR 倒过来做）。"""
    P = np.flipud(np.eye(3))
    Q, U = np.linalg.qr((P @ M).T)
    K = P @ U.T @ P
    R = P @ Q.T
    S = np.diag(np.sign(np.diag(K)))
    return K @ S, S @ R


def calibrate(X, uv):
    P = dlt(X, uv)
    K, R = rq(P[:, :3])
    if np.linalg.det(R) < 0:
        R, P = -R, -P
    t = np.linalg.solve(K, P[:, 3])
    K = K / K[2, 2]
    return K, R, t


def demo():
    w = World(n_cars=20, seed=0, n_peds=6)
    for _ in range(30):
        w.step(0.1)
    ft = ego_tree(w.ego)
    img = render(w, ft, outpath('cam.ppm'))
    print('画了一张 %d×%d 的相机照片：out/cam.ppm（用“预览”就能打开）' % (IMG_W, IMG_H))
    print('照片里能看到的东西（二维框：左 上 右 下，像素）：')
    for b, (l, t, r, bt), d in sorted(boxes_in_image(w, ft), key=lambda x: x[2]):
        print('  %-8s %-6s 距离 %5.1f 米   框 (%3.0f, %3.0f, %3.0f, %3.0f)  高 %3.0f 像素' % (b.kind, b.id, d, l, t, r, bt, bt - t))
    print('\n同一辆车，离得越远在图上越小：高 1.6 米的车，在 10、20、40 米处有多高？')
    for z in (10, 20, 40):
        print('  %2d 米：%.0f 像素' % (z, K_CAM[1, 1] * Car.H / z))
    corner = np.array([[0.75 * IMG_W / 2 / K_CAM[0, 0] * 6, 0.75 * IMG_H / 2 / K_CAM[1, 1] * 6, 6.0]])
    a, _ = project(K_CAM, corner)
    b, _ = project(K_CAM, corner, DIST)
    print('\n镜头畸变：图像右下角附近的一个点被挪了 %.1f 像素' % np.linalg.norm(a - b))
    rng = np.random.default_rng(1)
    X = calib_points()
    T_cam_board = se3(rotx(math.radians(-100)) @ rotz(math.radians(40)), (-0.3, 0.4, 2.0))
    Xc = apply(T_cam_board, X)
    uv, _ = project(K_CAM, Xc)
    uv_noisy = uv + rng.normal(0, 0.5, uv.shape)
    K, R, t = calibrate(X, uv_noisy)
    re, _ = project(K, apply(se3(R, t), X))
    print('\n标定：两块棋盘格共 %d 个角点，像素噪声 0.5 像素' % len(X))
    print('  真值   fx=%.1f fy=%.1f cx=%.1f cy=%.1f' % (K_CAM[0, 0], K_CAM[1, 1], K_CAM[0, 2], K_CAM[1, 2]))
    print('  解出来 fx=%.1f fy=%.1f cx=%.1f cy=%.1f' % (K[0, 0], K[1, 1], K[0, 2], K[1, 2]))
    print('  重投影误差（均方根）%.2f 像素' % np.sqrt(np.mean(np.sum((re - uv_noisy) ** 2, 1))))
    print('  相机到标定架的距离：真值 %.3f 米，解出来 %.3f 米' % (np.linalg.norm(T_cam_board[:3, 3]), np.linalg.norm(t)))
