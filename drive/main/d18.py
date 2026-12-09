# 第 18 步新写的代码
# ---------------- 控制：自行车模型、PID、纯追踪、Stanley、模型预测控制 ----------------
class Bicycle:
    """运动学自行车模型：(x, y) 是后轴中心，yaw 朝向，v 速度。
    方向盘有一阶滞后（时间常数 tau）和纯延迟 delay；前轮转角、转角速度都有上限。"""

    def __init__(self, x, y, yaw, v, tau=0.1, delay=0.0, dt=0.02):
        self.x, self.y, self.yaw, self.v = x, y, yaw, v
        self.delta, self.tau, self.dt = 0.0, tau, dt
        self.queue = [0.0] * int(round(delay / dt))

    def step(self, delta_cmd, a_cmd, slope_acc=0.0):
        self.queue.append(delta_cmd)
        d = min(max(self.queue.pop(0), -MAX_STEER), MAX_STEER)
        rate = math.radians(40) * self.dt                  # 转角速度上限 40°/秒
        self.delta += min(max((d - self.delta) * self.dt / self.tau, -rate), rate)
        self.v = max(0.0, self.v + (min(max(a_cmd, -6.0), 3.0) + slope_acc) * self.dt)
        self.x += self.v * math.cos(self.yaw) * self.dt
        self.y += self.v * math.sin(self.yaw) * self.dt
        self.yaw = wrap(self.yaw + self.v * math.tan(self.delta) / WHEELBASE * self.dt)


class RefPath:
    """参考路径：每 0.5 米一个点，带朝向、曲率和限速。"""

    def __init__(self, pts, v_set=10.0, a_lat=2.5, a_dec=2.0):
        P = resample(pts, 0.5)
        self.P = P
        d = np.diff(P, axis=0)
        self.yaw = np.concatenate([np.arctan2(d[:, 1], d[:, 0]), [math.atan2(d[-1, 1], d[-1, 0])]])
        k = curvature(P)
        sign = np.sign(np.concatenate([[0.0], [wrap(b - a) for a, b in zip(self.yaw[:-1], self.yaw[1:])]]))
        self.kappa = np.convolve(k * sign, np.ones(5) / 5, mode='same')
        v = np.minimum(v_set, np.sqrt(a_lat / np.maximum(np.abs(self.kappa), 1e-6)))
        for i in range(len(v) - 2, -1, -1):                # 往回扫一遍：进弯前要提前减速
            v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * a_dec * 0.5))
        self.v = v
        self.n = len(P)

    def nearest(self, x, y, i0=0, win=40):
        lo, hi = max(0, i0 - 5), min(self.n, i0 + win)
        d = np.hypot(self.P[lo:hi, 0] - x, self.P[lo:hi, 1] - y)
        i = lo + int(np.argmin(d))
        t = self.yaw[i]
        e = -(x - self.P[i, 0]) * math.sin(t) + (y - self.P[i, 1]) * math.cos(t)   # 在路径左边为正
        return i, e


def pure_pursuit(car, ref, i, Ld):
    j = min(ref.n - 1, i + int(Ld / 0.5))
    tx, ty = ref.P[j]
    alpha = wrap(math.atan2(ty - car.y, tx - car.x) - car.yaw)
    return math.atan2(2 * WHEELBASE * math.sin(alpha), Ld)


def stanley(car, ref, k=1.5):
    fx, fy = car.x + WHEELBASE * math.cos(car.yaw), car.y + WHEELBASE * math.sin(car.yaw)
    j, e = ref.nearest(fx, fy, car._i)
    return wrap(ref.yaw[j] - car.yaw) - math.atan2(k * e, car.v + 1.0)


def mpc_lqr(car, ref, i, e, N=20, dt=0.1, q_e=1.0, q_h=2.0, r=4.0):
    """无约束的模型预测控制：在当前速度下把横向误差 e 和朝向误差线性化，
    往前看 N 步（2 秒），用黎卡提递推求出代价最小的反馈；再加上按路径曲率算的前馈转角。
    （带约束的版本要解二次规划；这里没有约束，等价于有限时域的线性二次调节器。）"""
    v = max(car.v, 1.0)
    A = np.array([[1.0, v * dt], [0.0, 1.0]])
    B = np.array([[0.0], [v * dt / WHEELBASE]])
    Q, R = np.diag([q_e, q_h]), np.array([[r]])
    Pm = Q.copy()
    for _ in range(N):
        K = np.linalg.solve(R + B.T @ Pm @ B, B.T @ Pm @ A)
        Pm = Q + A.T @ Pm @ (A - B @ K)
    eh = wrap(car.yaw - ref.yaw[i])
    j = min(ref.n - 1, i + int(v * 0.3 / 0.5))                # 前馈看稍微前面一点的曲率
    return math.atan(WHEELBASE * ref.kappa[j]) - float((K @ np.array([e, eh]))[0])


def drive_ref(ref, ctrl, delay=0.0, Ld=None, kp=1.0, ki=0.3, slope=None, dt=0.02, t_max=120.0):
    """沿参考路径开一遍。纵向用 PI 控制跟限速；横向用 ctrl。返回横向误差的均方根、最大值和最大转角速度。"""
    car = Bicycle(ref.P[0, 0], ref.P[0, 1], ref.yaw[0], ref.v[0], delay=delay, dt=dt)
    car._i, integ, errs, last_d, max_rate = 0, 0.0, [], 0.0, 0.0
    for k in range(int(t_max / dt)):
        i, e = ref.nearest(car.x, car.y, car._i)
        car._i = i
        if i >= ref.n - 3:
            break
        if ctrl == 'pp':
            d = pure_pursuit(car, ref, i, Ld if Ld else max(3.0, 0.8 * car.v))
        elif ctrl == 'stanley':
            d = stanley(car, ref)
        elif ctrl == 'mpc_d':
            # 把延迟写进模型：先按已经发出、还在路上的方向盘指令把车往前推，再对“那时的车”做控制
            gx, gy, gyaw, gd = car.x, car.y, car.yaw, car.delta
            for qd in car.queue:
                gd += (min(max(qd, -MAX_STEER), MAX_STEER) - gd) * dt / car.tau
                gx += car.v * math.cos(gyaw) * dt
                gy += car.v * math.sin(gyaw) * dt
                gyaw = wrap(gyaw + car.v * math.tan(gd) / WHEELBASE * dt)
            ghost = Bicycle(gx, gy, gyaw, car.v)
            gi, ge = ref.nearest(gx, gy, i)
            d = mpc_lqr(ghost, ref, gi, ge)
        else:
            d = mpc_lqr(car, ref, i, e)
        ev = ref.v[min(ref.n - 1, i + 4)] - car.v
        integ = min(max(integ + ev * dt, -5), 5)
        car.step(d, kp * ev + ki * integ, slope(k * dt) if slope else 0.0)
        errs.append(e)
        max_rate = max(max_rate, abs(d - last_d) / dt)
        last_d = d
        if abs(e) > 4.0:
            return dict(rms=math.inf, max=abs(e), done=False, rate=max_rate)
    errs = np.array(errs)
    return dict(rms=float(np.sqrt(np.mean(errs ** 2))), max=float(np.abs(errs).max()), done=True, rate=math.degrees(max_rate))


def speed_pid(kp, ki, slope_acc=-1.0, v_set=10.0, dt=0.02, T=30.0):
    """上坡（相当于一直有 1 米/秒² 往后拉）时，只用比例控制和加上积分的差别。"""
    v, integ, vs = 5.0, 0.0, []
    for k in range(int(T / dt)):
        e = v_set - v
        integ += e * dt
        a = min(max(kp * e + ki * integ, -6.0), 3.0)
        v += (a + slope_acc) * dt
        vs.append(v)
    vs = np.array(vs)
    return float(vs[-1]), float(vs.max() - v_set)


def demo():
    print('一、速度控制：上坡相当于一直有 1 米/秒² 的力往后拉，目标 10 米/秒，从 5 米/秒起步')
    for kp, ki, nm in ((0.5, 0.0, '只用比例 kp=0.5'), (2.0, 0.0, '只用比例 kp=2'), (0.5, 0.3, '比例加积分 kp=0.5 ki=0.3'), (2.0, 3.0, '比例加积分 kp=2 ki=3')):
        vf, ov = speed_pid(kp, ki)
        print('  %-24s 30 秒后速度 %5.2f 米/秒，最多冲过头 %.2f 米/秒' % (nm, vf, max(0.0, ov)))
    print('  只用比例，永远差一截（差多少，正好让 kp × 差 = 坡的拉力）；加上积分，差值会被一点点“攒”掉，但积分太猛会冲过头')

    lanes = build_town()
    a = node_lane(lanes, (0, 0), (1, 0))
    b = node_lane(lanes, (2, 1), (2, 2))
    path, _ = route(lanes, a.id, b.id)
    pts = np.concatenate([lanes[i].pts for i in path])
    keep = np.concatenate([[True], np.hypot(*np.diff(pts, axis=0).T) > 1e-6])
    ref = RefPath(pts[keep], v_set=12.0)
    print('\n二、沿第 15 步找到的路线开一遍（%.0f 米，三个路口：左转、右转、左转）；直路限速 12 米/秒，弯道按横向加速度 2.5 米/秒²限速' % (0.5 * ref.n))
    print('  横向控制                  方向盘延迟 0 秒              延迟 0.2 秒              延迟 0.4 秒')
    for nm, c, kw in (('纯追踪（前视 = 0.8 × 速度）', 'pp', {}), ('纯追踪（前视固定 3 米）', 'pp', {'Ld': 3.0}),
                      ('纯追踪（前视固定 10 米）', 'pp', {'Ld': 10.0}), ('Stanley', 'stanley', {}), ('模型预测控制', 'mpc', {}), ('模型预测控制（模型里有延迟）', 'mpc_d', {})):
        cells = []
        for dl in (0.0, 0.2, 0.4):
            r = drive_ref(ref, c, delay=dl, **kw)
            cells.append(('均方根 %.2f / 最大 %.2f 米' % (r['rms'], r['max'])) if r['done'] else '偏出 4 米以上，停')
        print('  %-22s %s' % (nm, '   '.join('%-22s' % x for x in cells)))
    print('  前视太短：车头像“盯着脚下走路”，一有延迟就来回摆；前视太长：抄近路切弯，但不怕延迟')
    print('  控制器里没有延迟的，一遇到延迟就摆；把延迟写进模型（先预测、再控制）的那一行，延迟 0.4 秒也能稳住')
