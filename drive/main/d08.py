# 第 8 步新写的代码
# ---------------- 卡尔曼滤波：把两个都不太准的消息合起来 ----------------
class KF:
    """线性卡尔曼滤波。x 是状态，P 是状态的协方差（“我对自己有多没把握”）。"""

    def __init__(self, x, P):
        self.x, self.P = np.asarray(x, float), np.asarray(P, float)

    def predict(self, F, Q):
        self.x = F @ self.x
        self.P = F @ self.P @ F.T + Q

    def update(self, z, H, R):
        y = z - H @ self.x                       # 新息：测到的 − 以为会测到的
        S = H @ self.P @ H.T + R                 # 新息的协方差
        K = self.P @ H.T @ np.linalg.inv(S)      # 卡尔曼增益：更信谁
        self.x = self.x + K @ y
        self.P = (np.eye(len(self.x)) - K @ H) @ self.P
        return float(y @ np.linalg.solve(S, y))  # NIS：归一化的新息平方，平均应该约等于测量的维数


def cv_model(dt, q):
    """匀速模型，状态 (x, y, vx, vy)。q 是“加速度有多大的随机性”（米²/秒³）。"""
    F = np.eye(4)
    F[0, 2] = F[1, 3] = dt
    G = np.array([[dt ** 3 / 3, dt ** 2 / 2], [dt ** 2 / 2, dt]])
    Q = np.zeros((4, 4))
    Q[np.ix_([0, 2], [0, 2])] = q * G
    Q[np.ix_([1, 3], [1, 3])] = q * G
    return F, Q


H_POS = np.array([[1.0, 0, 0, 0], [0, 1.0, 0, 0]])


def car_track(seed=3, T=40.0, dt=0.1, cid=0):
    """让小镇跑 T 秒，记下第 cid 辆车每 dt 秒的真实位置和速度。"""
    w = World(n_cars=6, seed=seed)
    c = w.cars[cid]
    out = []
    for _ in range(int(T / dt)):
        w.step(dt)
        out.append((c.x, c.y, c.v * math.cos(c.yaw), c.v * math.sin(c.yaw)))
    return np.array(out)


def run_kf(truth, meas, q, dt=0.1, sigma=0.5, drop=None):
    F, Q = cv_model(dt, q)
    R = np.eye(2) * sigma ** 2
    kf = KF([meas[0, 0], meas[0, 1], 0, 0], np.diag([sigma ** 2, sigma ** 2, 25, 25]))
    est, nis = [kf.x.copy()], []
    for k in range(1, len(meas)):
        kf.predict(F, Q)
        if drop is None or not drop[k]:
            nis.append(kf.update(meas[k], H_POS, R))
        est.append(kf.x.copy())
    return np.array(est), np.array(nis)


def rmse(a, b):
    return float(np.sqrt(np.mean(np.sum((a - b) ** 2, axis=1))))


def ekf_range_bearing(truth, rb, sensor, dt=0.1, q=1.0, sr=0.3, sb=math.radians(1.0)):
    """扩展卡尔曼：测量是距离和方位角（非线性），每一步在当前估计处把测量函数线性化。"""
    F, Q = cv_model(dt, q)
    R = np.diag([sr ** 2, sb ** 2])
    r0, b0 = rb[0]
    kf = KF([sensor[0] + r0 * math.cos(b0), sensor[1] + r0 * math.sin(b0), 0, 0], np.diag([4, 4, 25, 25]))
    est = [kf.x.copy()]
    for k in range(1, len(rb)):
        kf.predict(F, Q)
        dx, dy = kf.x[0] - sensor[0], kf.x[1] - sensor[1]
        r = math.hypot(dx, dy)
        h = np.array([r, math.atan2(dy, dx)])
        Hj = np.array([[dx / r, dy / r, 0, 0], [-dy / r ** 2, dx / r ** 2, 0, 0]])   # 雅可比矩阵
        y = rb[k] - h
        y[1] = wrap(y[1])
        S = Hj @ kf.P @ Hj.T + R
        K = kf.P @ Hj.T @ np.linalg.inv(S)
        kf.x = kf.x + K @ y
        kf.P = (np.eye(4) - K @ Hj) @ kf.P
        est.append(kf.x.copy())
    return np.array(est)


def demo():
    print('一、两个不准的读数怎样合起来')
    a, va, b, vb = 10.4, 0.5 ** 2, 9.8, 0.3 ** 2
    k = va / (va + vb)
    print('  激光说 %.1f 米（标准差 0.5），雷达说 %.1f 米（标准差 0.3）' % (a, b))
    print('  合起来：%.2f 米，标准差 %.2f（比两个都小）；更信雷达，权重 %.2f' % (a + k * (b - a), math.sqrt(va * vb / (va + vb)), k))

    truth = car_track()
    rng = np.random.default_rng(8)
    sigma = 0.5
    meas = truth[:, :2] + rng.normal(0, sigma, (len(truth), 2))
    print('\n二、跟一辆车 40 秒（每 0.1 秒测一次位置，测量误差标准差 %.1f 米）' % sigma)
    print('  直接用测量值：位置误差（均方根）%.2f 米' % rmse(meas, truth[:, :2]))
    vfd = np.diff(meas, axis=0) / 0.1
    print('  用相邻两次测量相减估速度：速度误差 %.2f 米/秒' % rmse(vfd, truth[1:, 2:]))
    print('\n  过程噪声 q    位置误差    速度误差    平均 NIS（应接近 2）')
    for q in (0.01, 0.1, 1.0, 10.0, 100.0):
        est, nis = run_kf(truth, meas, q)
        print('  %8.2f     %6.2f 米   %6.2f 米/秒   %6.2f' % (q, rmse(est[20:, :2], truth[20:, :2]), rmse(est[20:, 2:], truth[20:, 2:]), nis[20:].mean()))
    est, nis = run_kf(truth, meas, 1.0)
    turn = np.abs(np.diff(np.unwrap(np.arctan2(truth[:, 3], truth[:, 2])))) > 1e-3
    turn = np.concatenate([[False], turn])
    err = np.hypot(*(est[:, :2] - truth[:, :2]).T)
    print('  q = 1 时：直路上位置误差 %.2f 米，转弯时 %.2f 米（匀速模型不知道车在转弯）' % (err[20:][~turn[20:]].mean(), err[20:][turn[20:]].mean()))

    drop = rng.random(len(truth)) < 0.3
    est_d, _ = run_kf(truth, meas, 1.0, drop=drop)
    print('\n三、随机丢掉 30%% 的测量：位置误差 %.2f 米（丢了就只预测，不更新）' % rmse(est_d[20:, :2], truth[20:, :2]))
    head = np.unwrap(np.arctan2(truth[:, 3], truth[:, 2]))
    for a0, what in ((60, '直路上'), (int(np.argmax(np.abs(np.diff(head)) > 1e-3)) - 5, '刚要转弯时')):
        gap = np.zeros(len(truth), bool)
        gap[a0:a0 + 30] = True
        est_g, _ = run_kf(truth, meas, 1.0, drop=gap)
        e = np.hypot(*(est_g[a0:a0 + 30, :2] - truth[a0:a0 + 30, :2]).T)
        print('  %s连续 3 秒收不到：第 1 秒末误差 %.2f 米，第 3 秒末 %.2f 米' % (what, e[9], e[29]))

    sensor = np.array([60.0, 60.0])
    d = truth[:, :2] - sensor
    rb = np.stack([np.hypot(d[:, 0], d[:, 1]) + rng.normal(0, 0.3, len(d)),
                   np.arctan2(d[:, 1], d[:, 0]) + rng.normal(0, math.radians(1.0), len(d))], 1)
    xy = sensor + np.stack([rb[:, 0] * np.cos(rb[:, 1]), rb[:, 0] * np.sin(rb[:, 1])], 1)
    print('\n四、路口中间立一台雷达，测距离（标准差 0.3 米）和方位角（标准差 1°）')
    print('  直接换算成 x、y：位置误差 %.2f 米' % rmse(xy, truth[:, :2]))
    est_e = ekf_range_bearing(truth, rb, sensor)
    print('  扩展卡尔曼：位置误差 %.2f 米' % rmse(est_e[20:, :2], truth[20:, :2]))
    far = np.hypot(*d.T) > 40
    print('  离雷达 40 米以外的时刻：换算 %.2f 米，扩展卡尔曼 %.2f 米（方位角 1° 的误差，40 米外就是 0.7 米）' % (
        rmse(xy[far], truth[far, :2]), rmse(est_e[far, :2], truth[far, :2])))
