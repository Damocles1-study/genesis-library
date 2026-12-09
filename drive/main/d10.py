# 第 10 步新写的代码
# ---------------- 融合定位：卫星、惯导、轮速 ----------------
def ego_drive(T=120.0, dt=0.01, seed=4):
    """自车在小镇里开 T 秒（路口随机转弯），速度在 6—11 米/秒之间慢慢变。返回每 dt 秒的真值 (t, x, y, yaw, v, yaw_rate, a)。"""
    w = World(n_cars=0, seed=seed)
    car = w.ego
    out = []
    for k in range(int(T / dt)):
        t = k * dt
        car.v = 8.5 + 2.5 * math.sin(2 * math.pi * t / 37.0)
        car.step(dt)
        out.append((t + dt, car.x, car.y, car.yaw, car.v))
    a = np.array(out)
    yaw_u = np.unwrap(a[:, 3])
    yr = np.gradient(yaw_u, dt)
    acc = np.gradient(a[:, 4], dt)
    return np.column_stack([a, yr, acc])


def sensors(tr, seed=0, imu_bias=math.radians(0.5), scale=1.02, gnss_sigma=1.5, outage=(40.0, 70.0), jumps=3):
    """从真值造出传感器读数：IMU 角速度 100 Hz（带零偏和噪声）、轮速 100 Hz（比例误差 2%）、卫星定位 1 Hz（噪声、几次多路径跳变、一段收不到）。"""
    rng = np.random.default_rng(seed)
    n = len(tr)
    gyro = tr[:, 5] + imu_bias + rng.normal(0, math.radians(0.3), n)
    wheel = tr[:, 4] * scale + rng.normal(0, 0.05, n)
    gnss = []
    jump_at = set(rng.choice(np.arange(10, 120), jumps, replace=False).tolist())
    for k in range(99, n, 100):
        t = tr[k, 0]
        if outage[0] <= t < outage[1]:
            continue
        e = rng.normal(0, gnss_sigma, 2)
        if int(round(t)) in jump_at:
            e += rng.normal(0, 8.0, 2)                  # 楼宇反射：偶尔差出去很远
        gnss.append((k, tr[k, 1] + e[0], tr[k, 2] + e[1]))
    return gyro, wheel, gnss


def dead_reckon(tr, gyro, wheel, dt=0.01):
    x, y, th = tr[0, 1], tr[0, 2], tr[0, 3]
    out = [(x, y)]
    for k in range(1, len(tr)):
        th += gyro[k] * dt
        x += wheel[k] * math.cos(th) * dt
        y += wheel[k] * math.sin(th) * dt
        out.append((x, y))
    return np.array(out)


def ekf_loc(tr, gyro, wheel, gnss, dt=0.01, est_bias=True, gate=True, gnss_sigma=1.5):
    """状态 (x, y, 朝向, 角速度零偏, 轮速比例)。IMU 和轮速做预测，卫星定位做更新；新息太大的卫星读数扔掉。"""
    x = np.array([tr[0, 1], tr[0, 2], tr[0, 3], 0.0, 1.0])
    P = np.diag([4.0, 4.0, math.radians(5) ** 2, math.radians(1) ** 2, 0.03 ** 2])
    Qd = np.diag([0.01, 0.01, math.radians(0.3) ** 2, (math.radians(0.002) if est_bias else 0) ** 2, (1e-5 if est_bias else 0) ** 2]) * dt
    if not est_bias:
        P[3, 3] = P[4, 4] = 0.0
    R = np.eye(2) * gnss_sigma ** 2
    H = np.array([[1.0, 0, 0, 0, 0], [0, 1.0, 0, 0, 0]])
    gk = {k: (gx, gy) for k, gx, gy in gnss}
    out, rejected = [x[:2].copy()], 0
    for k in range(1, len(tr)):
        th, b, s = x[2], x[3], x[4]
        v = wheel[k] / s
        x = x + np.array([v * math.cos(th) * dt, v * math.sin(th) * dt, (gyro[k] - b) * dt, 0, 0])
        F = np.eye(5)
        F[0, 2], F[1, 2] = -v * math.sin(th) * dt, v * math.cos(th) * dt
        F[0, 4], F[1, 4] = -v / s * math.cos(th) * dt, -v / s * math.sin(th) * dt
        F[2, 3] = -dt
        P = F @ P @ F.T + Qd
        if k in gk:
            z = np.array(gk[k])
            y = z - H @ x
            S = H @ P @ H.T + R
            d2 = float(y @ np.linalg.solve(S, y))
            if gate and d2 > 13.8:                      # 卡方分布 2 自由度、99.9%：这么离谱的读数不信
                rejected += 1
            else:
                K = P @ H.T @ np.linalg.inv(S)
                x = x + K @ y
                P = (np.eye(5) - K @ H) @ P
        out.append(x[:2].copy())
    return np.array(out), x, rejected


def latlon_to_enu(lat, lon, lat0, lon0):
    """经纬度换成以 (lat0, lon0) 为原点的“东、北”米数。几公里以内用这个近似就够了。"""
    R = 6378137.0
    e = np.radians(np.asarray(lon) - lon0) * R * math.cos(math.radians(lat0))
    nn = np.radians(np.asarray(lat) - lat0) * R
    return e, nn


def demo():
    tr = ego_drive()
    gyro, wheel, gnss = sensors(tr)
    t = tr[:, 0]
    print('自车开 %.0f 秒、%.0f 米；IMU 角速度零偏 0.5°/秒，轮速偏大 2%%；卫星定位每秒一次、误差 1.5 米，第 40—70 秒收不到（像进了隧道）' % (t[-1], np.sum(tr[:, 4]) * 0.01))
    truth = tr[:, 1:3]
    dr = dead_reckon(tr, gyro, wheel)
    e_dr = np.hypot(*(dr - truth).T)
    print('\n一、只用 IMU 和轮速（航位推算）：第 10 秒误差 %.1f 米，第 30 秒 %.1f 米，第 120 秒 %.1f 米' % (e_dr[999], e_dr[2999], e_dr[-1]))
    g = np.array([(gx, gy) for _, gx, gy in gnss])
    gi = np.array([k for k, _, _ in gnss])
    e_g = np.hypot(*(g - truth[gi]).T)
    print('二、只用卫星定位：误差平均 %.1f 米、最大 %.1f 米；第 40—70 秒没有读数' % (e_g.mean(), e_g.max()))
    print('\n三、扩展卡尔曼滤波把它们融合起来')
    print('  做法                               平均误差   隧道里最大误差   扔掉的卫星读数')
    gap = (t >= 40) & (t < 70)
    for name, kw in (('融合，不估零偏，不扔离谱读数', dict(est_bias=False, gate=False)),
                     ('融合，不估零偏', dict(est_bias=False)),
                     ('融合，估零偏和轮速比例', dict())):
        est, xf, rej = ekf_loc(tr, gyro, wheel, gnss, **kw)
        e = np.hypot(*(est - truth).T)
        print('  %-24s %6.2f 米   %8.2f 米    %d' % (name, e[500:].mean(), e[gap].max(), rej))
    print('  估出来的角速度零偏 %.2f°/秒（真值 0.50），轮速比例 %.3f（真值 1.020）' % (math.degrees(xf[3]), xf[4]))

    # 一个手机记录文件的样子：本书自己造的小样本，列名是示意，真实应用导出的列名请对照它自己的说明改
    os.makedirs(outpath('phone'), exist_ok=True)
    lat0, lon0 = 31.0, 121.0
    with open(os.path.join(outpath('phone'), 'gps.csv'), 'w') as f:
        f.write('time_s,latitude,longitude,speed_mps\n')
        for k, gx, gy in gnss[:20]:
            f.write('%.2f,%.7f,%.7f,%.2f\n' % (tr[k, 0], lat0 + math.degrees(gy / 6378137.0),
                                              lon0 + math.degrees(gx / (6378137.0 * math.cos(math.radians(lat0)))), tr[k, 4]))
    rows = np.loadtxt(os.path.join(outpath('phone'), 'gps.csv'), delimiter=',', skiprows=1)
    e, nn = latlon_to_enu(rows[:, 1], rows[:, 2], lat0, lon0)
    print('\n四、读一个手机记录的 CSV（out/phone/gps.csv，%d 行），经纬度换成米：' % len(rows))
    print('  第 1 行 (%.7f, %.7f) → 东 %.2f 米、北 %.2f 米' % (rows[0, 1], rows[0, 2], e[0], nn[0]))
    print('  纬度差 0.00001° ≈ %.2f 米；经度差 0.00001° 在北纬 31° ≈ %.2f 米' % (math.radians(1e-5) * 6378137, math.radians(1e-5) * 6378137 * math.cos(math.radians(31))))
