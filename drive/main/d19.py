# 第 19 步新写的代码
# ---------------- 闭环仿真和场景：加塞、鬼探头、急刹、静止车；开环分数和闭环结果 ----------------
class Agent:
    """场景里的别人：一个沿 x 方向的方块。motion(t, a) 每一步更新自己的位置。"""

    def __init__(self, kind, x, y, v, l, w, motion=None):
        self.kind, self.x, self.y, self.v, self.l, self.w, self.motion = kind, x, y, v, l, w, motion
        self.vy = 0.0

    def step(self, t, dt):
        if self.motion:
            self.motion(self, t, dt)
        else:
            self.x += self.v * dt


def seg_hits_box(p, q, b, pad=0.0):
    """线段 p→q 是否穿过方块 b（轴对齐）：用来判断视线有没有被挡住。"""
    lo = (b.x - b.l / 2 - pad, b.y - b.w / 2 - pad)
    hi = (b.x + b.l / 2 + pad, b.y + b.w / 2 + pad)
    t0, t1 = 0.0, 1.0
    for k in range(2):
        d = q[k] - p[k]
        if abs(d) < 1e-9:
            if p[k] < lo[k] or p[k] > hi[k]:
                return False
            continue
        a, c = (lo[k] - p[k]) / d, (hi[k] - p[k]) / d
        a, c = min(a, c), max(a, c)
        t0, t1 = max(t0, a), min(t1, c)
        if t0 > t1:
            return False
    return True


def scenario(kind, p, seed=0):
    """造一个场景。直路沿 x 轴，右车道 y = 0，左车道 y = 3.5，路肩 y = −2.6。返回 (自车初速度, 别人列表, 触发函数)。"""
    if kind == 'cutin':                                  # 左车道一辆慢车，第 2 秒起用 2 秒切进来
        gap, dv = p
        v0 = 12.0
        def mv(a, t, dt):
            a.x += a.v * dt
            if 2.0 <= t <= 4.0:
                a.y -= 3.5 / 2.0 * dt
                a.vy = -3.5 / 2.0
            else:
                a.vy = 0.0
        return v0, [Agent('car', gap + Car.L + 2 * 12.0, 3.5, v0 - dv, Car.L, Car.W, mv)], None
    if kind == 'ghost':                                  # 路肩停着一辆车，车头前面冒出一个人
        D, v0 = p
        park = Agent('parked', 60.0, -2.6, 0.0, Car.L, Car.W)
        park.x0 = 60.0
        ped = Agent('ped', 60.0 + Car.L / 2 + 0.6, -3.9, 0.0, 0.6, 0.6)
        ped.go = False
        def mv(a, t, dt):
            if a.go and a.y < 6.0:
                a.y += 1.4 * dt
                a.vy = 1.4
        ped.motion = mv
        def trig(ego, ag, t):
            if not ped.go and ped.x - ego['x'] <= D:
                ped.go = True
        return v0, [park, ped], trig
    if kind == 'brake':                                  # 前车按时距 T 跟着，第 3 秒用 dec 急刹
        dec, T = p
        v0 = 14.0
        def mv(a, t, dt):
            if t >= 3.0:
                a.v = max(0.0, a.v - dec * dt)
            a.x += a.v * dt
        return v0, [Agent('car', Car.L + T * v0, 0.0, v0, Car.L, Car.W, mv)], None
    if kind == 'static':                                 # 右车道 70 米外停着一辆抛锚的车；左车道也许有车
        v0, busy = p
        ag = [Agent('stopped', 70.0, 0.0, 0.0, Car.L, Car.W)]
        if busy:
            ag.append(Agent('car', -20.0, 3.5, 16.0, Car.L, Car.W))
        return v0, ag, None


def policy_acc(pol, ego, agents, t, v_set, slow=7.0):
    """几种开法。'const'：匀速，什么都不管；'idm'：IDM 跟住本车道里看得见的东西；
    'careful'：在 idm 的基础上，路边有挡视线的车就先降到 slow（默认 7 米/秒），并且把正在往本车道切的车也算进来；
    遇到停着的车，左车道空就变道。返回 (加速度, 要去的车道)。"""
    if pol == 'const':
        return 0.0, ego['lane']
    if pol == 'mimic':                                   # 只学会了“路边有车就减速”，别的什么都不看
        near = any(a.kind == 'parked' and 0 < a.x - ego['x'] < 45 for a in agents)
        return idm(ego['v'], 7.0 if near else v_set, 1e9, 0.0), ego['lane']
    eye = (ego['x'] + 1.5, ego['y'])
    lead_gap, lead_v, target_lane = math.inf, 0.0, ego['lane']
    vmax = v_set
    for a in agents:
        if a.kind == 'parked':
            if pol == 'careful' and 0 < a.x - ego['x'] < 45:
                vmax = min(vmax, slow)
            continue
        dx = a.x - ego['x']
        if dx < -Car.L or dx > 80:
            continue
        if any(seg_hits_box(eye, (a.x, a.y), b) for b in agents if b is not a and b.kind == 'parked'):
            continue                                     # 被挡住了，看不见
        in_lane = abs(a.y - ego['y']) < (Car.W + a.w) / 2 + 0.3
        if pol == 'careful' and not in_lane:             # 预测 1.5 秒以后它在哪
            in_lane = abs(a.y + a.vy * 1.5 - ego['y']) < (Car.W + a.w) / 2 + 0.3
        if not in_lane or dx < 0:
            continue
        gap = dx - (Car.L + a.l) / 2
        if a.kind == 'stopped' and pol != 'const' and ego['lane'] == 0 and gap < 50:
            left_free = all(not (abs(b.y - 3.5) < 1.5 and -25 < b.x - ego['x'] < 30) for b in agents if b is not a)
            if left_free:
                target_lane = 1
                continue
        if gap < lead_gap:
            lead_gap, lead_v = gap, a.v
    a = idm(ego['v'], vmax, lead_gap, ego['v'] - lead_v) if lead_gap < math.inf else idm(ego['v'], vmax, 1e9, 0.0)
    return a, target_lane


def run_scenario(kind, p, pol, dt=0.05, T=14.0, delay=0.2, log=False):
    v0, agents, trig = scenario(kind, p)
    ego = dict(x=0.0, y=0.0, v=v0, lane=0)
    buf = [0.0] * int(round(delay / dt))
    hit, min_ttc, max_dec, rec = False, math.inf, 0.0, []
    for k in range(int(T / dt)):
        t = k * dt
        if trig:
            trig(ego, agents, t)
        acc, lane = policy_acc(pol, ego, agents, t, v0)
        ego['lane'] = lane
        buf.append(acc)
        a = min(max(buf.pop(0), -8.0), 2.0)
        ego['v'] = max(0.0, ego['v'] + a * dt)
        ego['x'] += ego['v'] * dt
        ty = 3.5 * ego['lane']
        ego['y'] += max(-1.2 * dt, min(1.2 * dt, ty - ego['y']))
        for ag in agents:
            ag.step(t, dt)
        max_dec = max(max_dec, -a)
        if log:
            rec.append((t, ego['x'], ego['y'], ego['v'], [(g.x, g.y) for g in agents]))
        for ag in agents:
            dx, dy = ag.x - ego['x'], ag.y - ego['y']
            if abs(dx) < (Car.L + ag.l) / 2 and abs(dy) < (Car.W + ag.w) / 2:
                hit = True
            if abs(dy) < (Car.W + ag.w) / 2 and dx > 0 and ego['v'] > ag.v + 0.1:
                min_ttc = min(min_ttc, max(0.0, dx - (Car.L + ag.l) / 2) / (ego['v'] - ag.v))
        if hit:
            break
    return dict(hit=hit, ttc=min_ttc, dec=max_dec, rec=rec)


GRIDS = {'cutin': [(g, dv) for g in (2, 6, 10, 15) for dv in (2, 5, 8)],
         'ghost': [(D, v) for D in (12, 18, 24, 30, 40) for v in (8, 11, 14)],
         'brake': [(d, T) for d in (4, 6, 8) for T in (0.6, 1.0, 1.5)],
         'static': [(v, b) for v in (10, 14) for b in (False, True)]}
NAMES = {'cutin': '加塞', 'ghost': '鬼探头', 'brake': '前车急刹', 'static': '静止车'}
PNAMES = {'const': '匀速（不管别人）', 'idm': 'IDM 跟车', 'careful': 'IDM + 小心', 'mimic': '只学会路边减速'}


def open_loop_l2(pol, kind='ghost', horizon=3.0, dt=0.05):
    """开环评测：拿“小心”开法的录像当标准答案。每隔 0.5 秒，从录像里那一刻的状态出发，
    让待评的开法自己往前开 3 秒（别人照录像里的位置放），算它和录像里自车位置差多少。"""
    errs = []
    for p in GRIDS[kind]:
        rec = run_scenario(kind, p, 'careful', log=True)['rec']
        n = int(horizon / dt)
        for i in range(0, len(rec) - n, 10):
            t, x, y, v, _ = rec[i]
            ego = dict(x=x, y=y, v=v, lane=0)
            for k in range(n):
                ags = []
                for (ax, ay), proto in zip(rec[i + k][4], scenario(kind, p)[1]):
                    g = Agent(proto.kind, ax, ay, 0.0, proto.l, proto.w)
                    if k > 0:
                        px, py = rec[i + k - 1][4][len(ags)]
                        g.v, g.vy = (ax - px) / dt, (ay - py) / dt
                    ags.append(g)
                a, _ = policy_acc(pol, ego, ags, t + k * dt, 8.0 if p[1] == 8 else (11.0 if p[1] == 11 else 14.0))
                ego['v'] = max(0.0, ego['v'] + min(max(a, -8.0), 2.0) * dt)
                ego['x'] += ego['v'] * dt
            errs.append(abs(ego['x'] - rec[i + n][1]))
    return float(np.mean(errs))


def demo():
    print('一、四类场景、%d 组参数，三种开法都跑一遍（自车反应延迟 0.2 秒、最大减速度 8 米/秒²）' % sum(len(v) for v in GRIDS.values()))
    print('  场景（参数组数）   ' + ''.join('%-18s' % PNAMES[p] for p in ('const', 'idm', 'careful')))
    worst = {}
    for kind, grid in GRIDS.items():
        cells = []
        for pol in ('const', 'idm', 'careful'):
            rs = [run_scenario(kind, p, pol) for p in grid]
            nh = sum(r['hit'] for r in rs)
            cells.append('撞 %2d / %2d' % (nh, len(grid)))
            worst[(kind, pol)] = [p for p, r in zip(grid, rs) if r['hit']]
        print('  %-6s（%2d）       ' % (NAMES[kind], len(grid)) + ''.join('%-18s' % c for c in cells))
    print('\n二、“IDM + 小心”还会撞的参数：')
    for kind in GRIDS:
        w = worst[(kind, 'careful')]
        if w:
            print('  %s：%s' % (NAMES[kind], '；'.join(str(x) for x in w)))
    print('  鬼探头的参数是（人冒出来时离自车多远，自车速度）；加塞是（切进来时的车距，速度差）；急刹是（减速度，时距）')
    print('  “IDM 跟车”撞了的鬼探头：%s' % '；'.join(str(x) for x in worst[('ghost', 'idm')]))

    print('\n三、开环分数和闭环结果：拿“小心”开法的鬼探头录像当标准答案')
    print('  开法                3 秒后位置误差（开环）   鬼探头闭环撞车')
    for pol in ('const', 'idm', 'mimic', 'careful'):
        l2 = open_loop_l2(pol)
        nh = len(worst[('ghost', pol)]) if ('ghost', pol) in worst else sum(run_scenario('ghost', p, pol)['hit'] for p in GRIDS['ghost'])
        print('  %-16s     %5.2f 米               %d / %d' % (PNAMES[pol], l2, nh, len(GRIDS['ghost'])))
    print('  “只学会路边减速”的开环误差比 IDM 还小：录像里很多时刻，标准答案做的也就是在停着的车旁边减速。')
    print('  可它从来不看人，闭环里撞得比 IDM 多。按开环分数挑，会挑错。开环只问“你和录像像不像”，从不让你自己的选择产生后果')
