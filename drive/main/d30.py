# 第 30 步新写的代码
# ---------------- 放手之前：把一整套连起来，在小镇里开一圈 ----------------
STEPS = ['小镇、车和人', '坐标变换', '相机投影和标定', '激光雷达和毫米波', '外参和时间同步', '几何检测和 AP', '占用栅格和俯视图', '学一个检测器',
         '卡尔曼滤波', '多目标跟踪', '融合定位', 'ICP 和位姿图', '车道图和地图匹配', '规则预测', '学出来的预测',
         '路线、跟车和状态机', '混合 A* 和 Frenet', '平滑和速度规划', '控制和延迟补偿', '闭环场景', '消息总线和 CAN', '安全监控',
         '数据闭环', '评测', '模仿学习和 DAgger', '世界模型', '语言接口', '金标准和实验记录', '作品集', '一个小研究', '开一圈']


def grand_tour(delay=0.2, dt=0.02, log_every=3.0):
    """第 15 步的路线 + 第 18 步带延迟补偿的 MPC + 第 15 步的 IDM 跟车 + 一个过马路的人 + 第 21 步的监控。"""
    lanes = build_town()
    a, b = node_lane(lanes, (0, 0), (1, 0)), node_lane(lanes, (2, 1), (2, 2))
    path, _ = route(lanes, a.id, b.id)
    pts = np.concatenate([lanes[i].pts for i in path])
    keep = np.concatenate([[True], np.hypot(*np.diff(pts, axis=0).T) > 1e-6])
    ref = RefPath(pts[keep], v_set=12.0)
    car = Bicycle(ref.P[0, 0], ref.P[0, 1], ref.yaw[0], 6.0, delay=delay, dt=dt)
    car._i, integ = 0, 0.0
    s_lead, v_lead = 30.0, 8.0                           # 前面一辆车，沿同一条路线开
    ped_s, ped_t0, ped_on = 150.0, None, False           # 第 150 米处有人过马路，车靠近到 25 米时开始走，4 秒走完
    log, emax, gmin, dmax, t = [], 0.0, math.inf, 0.0, 0.0
    nxt = 0.0
    while t < 120:
        i, e = ref.nearest(car.x, car.y, car._i)
        car._i = i
        s = 0.5 * i
        if i >= ref.n - 3:
            break
        # 横向：带延迟补偿的 MPC
        gx, gy, gyaw, gd = car.x, car.y, car.yaw, car.delta
        for qd in car.queue:
            gd += (min(max(qd, -MAX_STEER), MAX_STEER) - gd) * dt / car.tau
            gx += car.v * math.cos(gyaw) * dt
            gy += car.v * math.sin(gyaw) * dt
            gyaw = wrap(gyaw + car.v * math.tan(gd) / WHEELBASE * dt)
        gi, ge = ref.nearest(gx, gy, i)
        d = mpc_lqr(Bicycle(gx, gy, gyaw, car.v), ref, gi, ge)
        # 前车：在第 12—15 秒刹停，然后再走
        al = -4.0 if 12.0 <= t < 14.0 else min(max(0.8 * (ref.v[min(ref.n - 1, int(s_lead / 0.5))] * 0.8 - v_lead), -2.0), 1.0)
        v_lead = max(0.0, v_lead + al * dt)
        s_lead += v_lead * dt
        # 过马路的人
        if ped_t0 is None and ped_s - s < 25:
            ped_t0 = t
        ped_on = ped_t0 is not None and t - ped_t0 < 4.0
        # 纵向：跟限速（PI）、跟前车（IDM）、给人让路（IDM 当成停着的东西），取最保守的
        vref = ref.v[min(ref.n - 1, i + 4)]
        ev = vref - car.v
        integ = min(max(integ + ev * dt, -5), 5)
        cands = [(1.0 * ev + 0.3 * integ, '跟限速 %.1f 米/秒' % vref)]
        gap = s_lead - s - Car.L
        cands.append((idm(car.v, vref, gap, car.v - v_lead), '跟前车（车距 %.0f 米）' % gap))
        if ped_on and ped_s > s:
            cands.append((idm(car.v, vref, ped_s - s - 3.0, car.v), '给过马路的人让路（%.0f 米）' % (ped_s - s)))
        acc, why = min(cands)
        car.step(d, acc)
        emax, gmin, dmax = max(emax, abs(e)), min(gmin, gap), max(dmax, -min(acc, 0.0))
        # 第 21 步的监控：偏离太多或追尾风险就请求接管
        if abs(e) > 1.0 or gap < 1.0:
            log.append((t, s, car.v, e, '监控：越界或车距过小，请求接管'))
            break
        if t >= nxt:
            log.append((t, s, car.v, e, why))
            nxt += log_every
        t += dt
    return dict(log=log, t=t, s=0.5 * car._i, L=0.5 * ref.n, emax=emax, gmin=gmin, dmax=min(dmax, 6.0), ok=car._i >= ref.n - 3)


def demo():
    r = grand_tour()
    print('一、开一圈：第 15 步的路线（三个路口），带延迟补偿的 MPC 管方向盘，IDM 管跟车和让人，第 21 步的监控在旁边看着')
    print('  前面有一辆车（第 12 秒急刹停下又走），第 150 米处有人过马路；方向盘延迟 0.2 秒')
    print('   时刻    位置     车速    横向误差   这时在做什么')
    for t, s, v, e, why in r['log']:
        print('  %5.1f 秒 %5.0f 米  %4.1f 米/秒  %+5.2f 米   %s' % (t, s, v, e, why))
    print('  %s：用了 %.1f 秒开完 %.0f 米；横向误差最大 %.2f 米，离前车最近 %.1f 米，最大减速度 %.1f 米/秒²'
          % ('开完了' if r['ok'] else '没开完', r['t'], r['s'], r['emax'], r['gmin'], r['dmax']))
    r2 = grand_tour(delay=0.5)
    print('  同样的一圈，方向盘延迟换成 0.5 秒：%s，横向误差最大 %.2f 米' % ('开完了' if r2['ok'] else '监控请求了接管', r2['emax']))

    print('\n二、全书主线三十一步：')
    for k in range(0, 31, 4):
        print('  ' + '　'.join('%2d %s' % (j, STEPS[j]) for j in range(k, min(k + 4, 31))))
    print('\n三、这一圈只用到其中几步：路线、跟车、控制、监控。感知、定位、预测都假设是完美的；把它们一样一样接进来、')
    print('  看哪一样最先让这一圈开不完，就是你接下来最好的练习')
