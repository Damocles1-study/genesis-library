# 第 4 步新写的代码
# ---------------- 标定和同步 ----------------
def kabsch(A, B):
    """找旋转 R 和平移 t，让 R·A + t 尽量贴近 B（A、B 是一一对应的 N×3 点）。"""
    ca, cb = A.mean(0), B.mean(0)
    H = (A - ca).T @ (B - cb)
    U, _, Vt = np.linalg.svd(H)
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    return R, cb - R @ ca


def rot_err_deg(R1, R2):
    c = (np.trace(R1.T @ R2) - 1) / 2
    return math.degrees(math.acos(min(1.0, max(-1.0, c))))


def pose_on_arc(t, v=10.0, w=0.3):
    """一辆以速度 v、角速度 w 转弯的车，t 秒时的位姿 (x, y, yaw)。"""
    yaw = w * t
    return v / w * math.sin(yaw), v / w * (1 - math.cos(yaw)), yaw


def lerp_pose(p0, p1, a):
    """两个位姿之间插值：位置线性插，角度走短的那边。"""
    return (p0[0] + a * (p1[0] - p0[0]), p0[1] + a * (p1[1] - p0[1]), p0[2] + a * wrap(p1[2] - p0[2]))


def tree_at(pose):
    class _C:
        pass
    c = _C()
    c.x, c.y, c.yaw = pose
    return ego_tree(c)


def demo():
    rng = np.random.default_rng(7)
    # 1) 外参：激光雷达和相机都看见同一块标定板上的 24 个点，求“相机在激光雷达系里的位姿”
    ft = tree_at((0.0, 0.0, 0.0))
    T_true = ft.lookup('lidar', 'camera')
    pts_l = np.c_[rng.uniform(4, 10, 24), rng.uniform(-3, 3, 24), rng.uniform(-1.5, 1.0, 24)]
    pts_c = apply(inv(T_true), pts_l)
    print('外参标定：同一组 24 个点，激光雷达量一遍（噪声 2 厘米），相机量一遍（噪声 1 厘米）')
    for k in (4, 24):
        A = pts_c[:k] + rng.normal(0, 0.01, (k, 3))
        B = pts_l[:k] + rng.normal(0, 0.02, (k, 3))
        R, t = kabsch(A, B)
        print('  用 %2d 个点：旋转差 %.2f°，平移差 %.1f 厘米' % (k, rot_err_deg(R, T_true[:3, :3]), 100 * np.linalg.norm(t - T_true[:3, 3])))
    print('\n外参错一点点，激光点投到照片上会偏多少？')
    print('  距离     旋转错 0.5°    平移错 5 厘米')
    for z in (5, 20, 60):
        print('  %2d 米    %5.1f 像素     %5.1f 像素' % (z, K_CAM[0, 0] * math.tan(math.radians(0.5)), K_CAM[0, 0] * 0.05 / z))
    print('  旋转错误在图上的偏移和距离无关；平移错误越远越不要紧。')

    # 2) 时间同步：相机比激光雷达晚 50 毫秒拍照，车在转弯
    w = World(n_cars=0, seed=0)
    pts_w = np.concatenate([box_corners3d(b) for b in w.static])
    print('\n时间同步：车以 10 米/秒、0.3 弧度/秒转弯；激光雷达在 t=0 扫描，相机在 t=Δ 拍照')
    for dt in (0.01, 0.05, 0.1):
        T_cam_true = tree_at(pose_on_arc(dt)).lookup('camera', 'world')
        T_cam_wrong = tree_at(pose_on_arc(0.0)).lookup('camera', 'world')
        a, za = project(K_CAM, apply(T_cam_true, pts_w))
        b, zb = project(K_CAM, apply(T_cam_wrong, pts_w))
        ok = (za > 2) & (zb > 2) & (a[:, 0] > 0) & (a[:, 0] < IMG_W) & (a[:, 1] > 0) & (a[:, 1] < IMG_H)
        err = np.linalg.norm(a[ok] - b[ok], axis=1)
        mid = lerp_pose(pose_on_arc(0.0), pose_on_arc(0.2), dt / 0.2)   # 用前后两帧位姿插值出拍照时刻的位姿
        c, _ = project(K_CAM, apply(tree_at(mid).lookup('camera', 'world'), pts_w))
        err2 = np.linalg.norm(a[ok] - c[ok], axis=1)
        print('  Δ = %3.0f 毫秒：不管时差，平均偏 %5.1f 像素；按时间插值位姿后，偏 %.2f 像素' % (dt * 1000, err.mean(), err2.mean()))

    # 3) 运动畸变：激光雷达转一圈要 0.1 秒，车以 20 米/秒往前开，前方 30 米有一堵墙
    wall = [Box('wall', 'building', 32, 0, 0, 4, 60, 6)]
    az = np.radians(np.arange(-40, 40, 0.4))
    tt = (np.mod(az, 2 * math.pi)) / (2 * math.pi) * 0.1          # 每一束激光是在这一圈里的哪个时刻打出去的
    v = 20.0
    o = np.c_[v * tt, np.zeros_like(tt), np.full_like(tt, 1.9)]
    d = np.c_[np.cos(az), np.sin(az), np.zeros_like(az)]
    r, hit = ray_boxes(o, d, wall)
    raw = d * r[:, None]                                            # 传感器报上来的：各自时刻的雷达系里的点
    end = raw + o - [v * 0.1, 0, 1.9]                               # 去畸变：都变到这一圈结束时的雷达系
    for name, P in (('不去畸变', raw), ('去畸变后', end)):
        print('  %s：墙面上的点前后散开 %.2f 米' % (name, P[:, 0].max() - P[:, 0].min()))
