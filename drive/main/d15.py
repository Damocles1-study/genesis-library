# 第 15 步新写的代码
# ---------------- 路线和行为：车道图上找路、跟车模型、有限状态机 ----------------
import heapq


def node_lane(lanes, a, b):
    """从路口 a 开到相邻路口 b 的那条车道。"""
    for ln in lanes:
        if ln.kind == 'road' and ln.start_node == a and ln.end_node == b:
            return ln
    return None


def route(lanes, start, goal, turn_cost=None):
    """车道图上的最短路线（迪杰斯特拉）。代价 = 车道长度，转弯可以另加罚分（米）。
    start、goal 是车道编号；返回车道编号的列表和总代价。"""
    turn_cost = turn_cost or {}
    dist, prev, pq, done = {start: 0.0}, {}, [(0.0, start)], set()
    while pq:
        d, u = heapq.heappop(pq)
        if u in done:
            continue
        done.add(u)
        if u == goal:
            break
        for v in lanes[u].nexts:
            nd = d + lanes[u].length + turn_cost.get(v.turn if v.kind == 'turn' else 'S', 0.0)
            if nd < dist.get(v.id, math.inf):
                dist[v.id], prev[v.id] = nd, u
                heapq.heappush(pq, (nd, v.id))
    if goal not in done:
        return None, math.inf
    path = [goal]
    while path[-1] != start:
        path.append(prev[path[-1]])
    return path[::-1], dist[goal] + lanes[goal].length


def route_text(lanes, path):
    names = {'S': '直行', 'L': '左转', 'R': '右转'}
    turns = [names[lanes[i].turn] for i in path if lanes[i].kind == 'turn']
    length = sum(lanes[i].length for i in path)
    return '%d 条车道、%.0f 米，路口依次：%s' % (len(path), length, '、'.join(turns))


def idm(v, v0, gap, dv, T=1.5, s0=2.0, a=1.5, b=2.0):
    """智能驾驶员模型（IDM）：v 自己的速度，v0 想开的速度，gap 到前车车尾的距离，dv = v − 前车速度。
    T 是时距（秒），s0 是停下时留的最小距离，a 最大舒适加速度，b 舒适减速度。返回加速度。"""
    s_star = s0 + max(0.0, v * T + v * dv / (2 * math.sqrt(a * b)))
    return a * (1 - (v / v0) ** 4 - (s_star / max(gap, 0.1)) ** 2)


def follow_sim(policy, T_head=1.5, delay=0.0, dt=0.05, t_end=30.0, gap0=40.0, v0=15.0,
               brake_at=8.0, lead_dec=6.0, a_min=-8.0, a_max=2.0):
    """一维跟车：前车 15 米/秒，第 brake_at 秒用 lead_dec 的减速度刹到停。自车按 policy 开。
    delay 是反应延迟（秒）。返回最小车距、最小碰撞时间、是否相撞、最大减速度。"""
    xl, vl, xe, ve = gap0 + Car.L, v0, 0.0, v0
    buf = [0.0] * max(1, int(round(delay / dt)))
    min_gap, min_ttc, max_dec, hit = math.inf, math.inf, 0.0, False
    for k in range(int(t_end / dt)):
        t = k * dt
        al = -lead_dec if (t >= brake_at and vl > 0) else 0.0
        gap = xl - xe - Car.L
        if policy == 'const':                           # 只盯住“保持 10 米”，不看速度
            cmd = 0.8 * (gap - 10.0) + 1.2 * (vl - ve)
        else:
            cmd = idm(ve, v0, gap, ve - vl, T=T_head)
        buf.append(cmd)
        a = min(max(buf.pop(0), a_min), a_max)
        vl = max(0.0, vl + al * dt)
        xl += vl * dt
        ve = max(0.0, ve + a * dt)
        xe += ve * dt
        gap = xl - xe - Car.L
        min_gap = min(min_gap, gap)
        if ve > vl + 1e-6 and gap > 0:
            min_ttc = min(min_ttc, gap / (ve - vl))
        max_dec = max(max_dec, -a)
        if gap <= 0:
            hit = True
            break
    return min_gap, min_ttc, hit, max_dec


class Light:
    """红绿灯：绿 g 秒、黄 y 秒、红 r 秒，从 offset 开始循环。"""

    def __init__(self, g=20.0, y=3.0, r=20.0, offset=0.0):
        self.g, self.y, self.r, self.offset = g, y, r, offset

    def state(self, t):
        u = (t - self.offset) % (self.g + self.y + self.r)
        return 'green' if u < self.g else ('yellow' if u < self.g + self.y else 'red')


def fsm_sim(light, stop_x=150.0, lead=None, dt=0.05, t_end=60.0, v0=13.0, b_ok=3.0):
    """一条直路上的行为状态机：巡航、跟车、停车等灯、起步通过。
    黄灯时：如果按 b_ok 的减速度停得住就停，否则通过（“两难区”）。返回状态切换记录。"""
    x, v, state, log, passed = 0.0, 8.0, '巡航', [], False
    xl, vl = (lead if lead else (None, None))
    decide_yellow = None
    for k in range(int(t_end / dt)):
        t = k * dt
        ls = light.state(t)
        gap_line = stop_x - x
        must_stop = False
        if not passed and gap_line > 0:
            if ls == 'red':
                must_stop = True
                decide_yellow = None
            elif ls == 'yellow':
                if decide_yellow is None:
                    decide_yellow = v * v / (2 * b_ok) < gap_line
                must_stop = decide_yellow
            else:
                decide_yellow = None
        targets = [(math.inf, v0)]
        if xl is not None:
            targets.append((xl - x - Car.L, vl))
        if must_stop:
            targets.append((gap_line - 1.0, 0.0))
        gap, vt = min(targets, key=lambda g: g[0])
        a = idm(v, v0, gap, v - vt) if gap < math.inf else idm(v, v0, 1e9, 0.0)
        a = min(max(a, -8.0), 2.0)
        new = ('停车等灯' if v < 0.3 else '减速停车') if (must_stop and gap == targets[-1][0]) else \
              ('跟车' if (xl is not None and xl - x - Car.L < 3 * max(v, 1) + 10) else '巡航')
        if ls == 'green' and state == '停车等灯':
            new = '起步'
        if state == '起步' and v < 5 and ls == 'green':
            new = '起步'
        if new != state:
            log.append((t, state, new, ls, x, v))
            state = new
        v = max(0.0, v + a * dt)
        x += v * dt
        if xl is not None:
            xl += vl * dt
        if x > stop_x and not passed:
            passed = True
            log.append((t, state, '（过停止线）', ls, x, v))
    return log


def demo():
    lanes = build_town()
    a = node_lane(lanes, (0, 0), (1, 0))
    b = node_lane(lanes, (2, 1), (2, 2))
    print('一、在车道图上找路线：从左下角往东的那条车道，到右边一列往北、通向右上角的那条车道')
    p1, c1 = route(lanes, a.id, b.id)
    print('  只看长度：', route_text(lanes, p1))
    p2, c2 = route(lanes, a.id, b.id, {'L': 30.0})
    print('  左转罚 30 米：', route_text(lanes, p2))
    c = node_lane(lanes, (1, 0), (0, 0))
    p3, c3 = route(lanes, a.id, c.id)
    print('  掉头回到起点旁边那条反向车道：', route_text(lanes, p3), '（小镇的路口不许掉头，只能绕一个街区）')

    print('\n二、跟车：前车 15 米/秒，第 8 秒用 6 米/秒² 刹到停。自车起始车距 40 米、15 米/秒，最大减速度 8 米/秒²')
    print('  自车怎么开                    最小车距    最小碰撞时间   最大减速度   结果')
    rows = [('只保持 10 米（不看时距）', 'const', 1.5, 0.0), ('IDM 时距 1.0 秒', 'idm', 1.0, 0.0),
            ('IDM 时距 1.5 秒', 'idm', 1.5, 0.0), ('IDM 时距 2.0 秒', 'idm', 2.0, 0.0),
            ('IDM 时距 1.0 秒、反应慢 0.5 秒', 'idm', 1.0, 0.5), ('IDM 时距 1.5 秒、反应慢 0.5 秒', 'idm', 1.5, 0.5),
            ('IDM 时距 1.5 秒、反应慢 1.0 秒', 'idm', 1.5, 1.0), ('IDM 时距 1.0 秒、反应慢 1.5 秒', 'idm', 1.0, 1.5)]
    for name, pol, T, dl in rows:
        g, ttc, hit, dec = follow_sim(pol, T, dl)
        print('  %-26s %6.1f 米    %6s      %4.1f 米/秒²   %s' % (name, max(g, 0.0), ('%.1f 秒' % ttc) if ttc < 99 else '—', dec, '相撞' if hit else '没撞'))
    print('  15 米/秒时，1.5 秒时距 = 22.5 米；反应慢 1 秒，等于白白多开 15 米才开始刹')

    print('\n三、行为状态机：一条直路，150 米处有红绿灯（绿 20 秒、黄 3 秒、红 20 秒）')
    for title, off in (('灯在第 10 秒变黄（离停止线还有 34 米，停得住）：', -10.0), ('灯在第 12 秒变黄（离停止线只有 9 米，停不住）：', -8.0)):
        print(' ', title)
        for t, s0, s1, ls, x, v in fsm_sim(Light(offset=off)):
            print('    %5.1f 秒  %-6s → %-6s  灯：%-6s 位置 %5.1f 米  速度 %4.1f 米/秒' % (t, s0, s1, {'green': '绿', 'yellow': '黄', 'red': '红'}[ls], x, v))
