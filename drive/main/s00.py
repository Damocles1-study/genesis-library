# 第 0 步的完整代码：包含第 0—0 步（全书主线共第 0—30 步）
"""minidrive：一个只用 Python 和 numpy 写成的迷你自动驾驶栈。
它跑在一个合成的小镇里：3×3 个路口、两车道的路、几栋楼、几棵树、几辆车。
每一步往这个文件里加一段：先造世界，再给车装上眼睛（相机、激光雷达），
然后感知、定位、跟踪、预测、规划、控制、仿真、数据、评测，最后学一个会开车的小模型。

运行：python3 s00.py    （需要 numpy：python3 -m pip install numpy）
输出的图片和数据放在当前文件夹的 out/ 下。
"""
import math
import os
import warnings
import numpy as np

# 某些 numpy 2.x 版本在 Apple 芯片上做矩阵乘法时会误报“divide by zero encountered in matmul”，结果是对的，这里把它关掉
warnings.filterwarnings('ignore', message='.*encountered in matmul')

OUT = 'out'


def outpath(name):
    os.makedirs(OUT, exist_ok=True)
    return os.path.join(OUT, name)


def wrap(a):
    """把角度折回 (-π, π]。"""
    return (a + math.pi) % (2 * math.pi) - math.pi


# ---------------- 地图：3×3 个路口的小镇 ----------------
GRID = 3          # 每边 3 个路口
BLOCK = 60.0      # 路口之间 60 米
LANE_W = 3.5      # 车道宽 3.5 米
JUNC = 7.0        # 路口中心到停止线 7 米


class Lane:
    """一条车道：一串中心线上的点（大约每米一个），沿着行驶方向排好。"""

    def __init__(self, lid, pts, kind, turn='S'):
        self.id, self.kind, self.turn = lid, kind, turn
        self.pts = np.asarray(pts, float)
        seg = np.diff(self.pts, axis=0)
        self.s = np.concatenate([[0.0], np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))])
        self.length = float(self.s[-1])
        self.nexts = []          # 接在后面的车道
        self.start_node = self.end_node = None

    def pose(self, s):
        """沿车道走 s 米处的 (x, y, 朝向)。"""
        s = min(max(s, 0.0), self.length)
        k = int(np.searchsorted(self.s, s, side='right')) - 1
        k = min(max(k, 0), len(self.pts) - 2)
        a, b = self.pts[k], self.pts[k + 1]
        t = (s - self.s[k]) / max(self.s[k + 1] - self.s[k], 1e-9)
        p = a + t * (b - a)
        return float(p[0]), float(p[1]), math.atan2(b[1] - a[1], b[0] - a[0])


def bezier(p0, p1, p2, step=1.0):
    approx = np.hypot(*(p1 - p0)) + np.hypot(*(p2 - p1))
    n = max(4, int(math.ceil(approx / step)))
    t = np.linspace(0, 1, n + 1)[:, None]
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2


def line_cross(p, d, q, e):
    """直线 p + a·d 和 q + b·e 的交点；平行时返回 None。"""
    den = d[0] * e[1] - d[1] * e[0]
    if abs(den) < 1e-9:
        return None
    a = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den
    return p + a * d


def build_town():
    nodes = {(i, j): np.array([i * BLOCK, j * BLOCK]) for i in range(GRID) for j in range(GRID)}
    lanes = []
    roads = [((i, j), (i + 1, j)) for i in range(GRID - 1) for j in range(GRID)] + \
            [((i, j), (i, j + 1)) for i in range(GRID) for j in range(GRID - 1)]
    for a, b in roads:
        for u, v in ((a, b), (b, a)):              # 一条路两个方向各一条车道
            A, B = nodes[u], nodes[v]
            d = (B - A) / np.linalg.norm(B - A)
            n = np.array([d[1], -d[0]])            # 靠右行驶：车道在路中心线的右边
            p0 = A + d * JUNC + n * LANE_W / 2
            p1 = B - d * JUNC + n * LANE_W / 2
            k = int(round(np.linalg.norm(p1 - p0)))
            ln = Lane(len(lanes), np.linspace(p0, p1, k + 1), 'road')
            ln.start_node, ln.end_node, ln.dir = u, v, d
            lanes.append(ln)
    roads_only = list(lanes)
    for li in roads_only:                          # 在路口里接上直行、左转、右转
        for lo in roads_only:
            if lo.start_node != li.end_node or lo.end_node == li.start_node:
                continue
            p0, p2 = li.pts[-1], lo.pts[0]
            c = line_cross(p0, li.dir, p2, lo.dir)
            p1 = (p0 + p2) / 2 if c is None else c
            cr = li.dir[0] * lo.dir[1] - li.dir[1] * lo.dir[0]
            turn = 'S' if abs(cr) < 1e-6 else ('L' if cr > 0 else 'R')
            cn = Lane(len(lanes), bezier(p0, p1, p2), 'turn', turn)
            cn.start_node = cn.end_node = li.end_node
            cn.nexts = [lo]
            li.nexts.append(cn)
            lanes.append(cn)
    return lanes


# ---------------- 世界里的东西 ----------------
class Box:
    """一个长方体：中心 (x, y)、朝向 yaw、长宽高、底面高度 z0。"""

    def __init__(self, oid, kind, x, y, yaw, l, w, h, z0=0.0):
        self.id, self.kind = oid, kind
        self.x, self.y, self.yaw, self.l, self.w, self.h, self.z0 = x, y, yaw, l, w, h, z0

    def corners2d(self):
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        dx, dy = self.l / 2, self.w / 2
        loc = np.array([[dx, dy], [-dx, dy], [-dx, -dy], [dx, -dy]])
        return loc @ np.array([[c, s], [-s, c]]) + [self.x, self.y]


class Car:
    """沿着车道开的车。v 是速度（米/秒）。"""
    L, W, H = 4.5, 1.9, 1.6

    def __init__(self, cid, lane, s, v, seed):
        self.id, self.lane, self.s, self.v = cid, lane, s, v
        self.rng = np.random.default_rng(seed)
        self.x, self.y, self.yaw = lane.pose(s)
        self.hops = 0

    def step(self, dt):
        self.s += self.v * dt
        while self.s > self.lane.length:
            self.s -= self.lane.length
            nx = self.lane.nexts
            self.lane = nx[int(self.rng.integers(len(nx)))] if len(nx) > 1 else nx[0]
            self.hops += 1
        self.x, self.y, self.yaw = self.lane.pose(self.s)

    def box(self):
        return Box(self.id, 'car', self.x, self.y, self.yaw, self.L, self.W, self.H)


class Ped:
    """沿人行道来回走的行人：在一条路段右边 3.2 米处，走到头就掉头。"""
    L, W, H = 0.6, 0.6, 1.75

    def __init__(self, pid, lane, s, v, seed):
        self.id, self.lane, self.s, self.v = pid, lane, s, v
        self.dir = 1.0
        self.hops = 0
        self.step(0.0)

    def step(self, dt):
        self.s += self.dir * self.v * dt
        if self.s > self.lane.length or self.s < 0:
            self.dir = -self.dir
            self.s = min(max(self.s, 0.0), self.lane.length)
        x, y, yaw = self.lane.pose(self.s)
        self.x, self.y = x + 3.2 * math.sin(yaw), y - 3.2 * math.cos(yaw)
        self.yaw = yaw if self.dir > 0 else wrap(yaw + math.pi)

    def box(self):
        return Box(self.id, 'ped', self.x, self.y, self.yaw, self.L, self.W, self.H)


class World:
    def __init__(self, n_cars=6, seed=0, n_peds=0):
        self.lanes = build_town()
        self.roads = [l for l in self.lanes if l.kind == 'road']
        rng = np.random.default_rng(seed)
        self.t = 0.0
        self.static = []
        for i in range(GRID - 1):                  # 每个街区中间一栋楼
            for j in range(GRID - 1):
                cx, cy = (i + .5) * BLOCK, (j + .5) * BLOCK
                self.static.append(Box('b%d%d' % (i, j), 'building', cx, cy, 0.0, 34, 34, 12))
        for k, ln in enumerate(self.roads[::3]):   # 路边种几棵树（细高的柱子）
            x, y, yaw = ln.pose(ln.length * 0.5)
            n = (math.sin(yaw), -math.cos(yaw))
            self.static.append(Box('t%d' % k, 'tree', x + 4.2 * n[0], y + 4.2 * n[1], 0.0, 0.5, 0.5, 5))
        self.ego = Car('ego', self.roads[0], 10.0, 8.0, seed=99)
        self.cars = []
        used = {self.roads[0].id}
        picks = rng.permutation(len(self.roads))
        for p in picks:
            if len(self.cars) >= n_cars:
                break
            ln = self.roads[p]
            if ln.id in used:
                continue
            used.add(ln.id)
            self.cars.append(Car('c%d' % len(self.cars), ln, float(rng.uniform(5, 35)),
                                 float(rng.uniform(5, 10)), seed=int(rng.integers(1 << 30))))
        self.peds = []
        for k in range(n_peds):
            ln = self.roads[int(rng.integers(len(self.roads)))]
            self.peds.append(Ped('p%d' % k, ln, float(rng.uniform(0, ln.length)), float(rng.uniform(1.0, 1.6)), 0))

    def step(self, dt):
        self.ego.step(dt)
        for c in self.cars + self.peds:
            c.step(dt)
        self.t += dt

    def boxes(self, with_ego=False):
        out = list(self.static) + [c.box() for c in self.cars] + [p.box() for p in self.peds]
        if with_ego:
            out.append(self.ego.box())
        return out


def ascii_map(world, cell=3.0, x0=-12.0, x1=132.0, y0=-12.0, y1=132.0):
    """俯视图：一个字符 cell 米宽、2·cell 米高。"""
    cols = int((x1 - x0) / cell)
    rows = int((y1 - y0) / (2 * cell))
    allpts = np.concatenate([l.pts for l in world.lanes])
    out = []
    for r in range(rows):
        y = y1 - (r + .5) * 2 * cell
        row = []
        for c in range(cols):
            x = x0 + (c + .5) * cell
            ch = ' '
            if np.min(np.hypot(allpts[:, 0] - x, allpts[:, 1] - y)) < LANE_W:
                ch = '·'
            for b in world.static:
                if b.kind == 'building' and abs(x - b.x) < b.l / 2 and abs(y - b.y) < b.w / 2:
                    ch = '#'
            row.append(ch)
        out.append(row)

    def put(x, y, ch):
        c, r = int((x - x0) / cell), int((y1 - y) / (2 * cell))
        if 0 <= r < rows and 0 <= c < cols:
            out[r][c] = ch
    for b in world.static:
        if b.kind == 'tree':
            put(b.x, b.y, 'T')
    for p in world.peds:
        put(p.x, p.y, '*')
    for k, car in enumerate(world.cars):
        put(car.x, car.y, chr(ord('a') + k))
    put(world.ego.x, world.ego.y, '@')
    return '\n'.join(''.join(r).rstrip() for r in out)


def demo():
    w = World(n_cars=10, seed=0, n_peds=4)
    kinds = {}
    for l in w.lanes:
        kinds[l.kind + l.turn] = kinds.get(l.kind + l.turn, 0) + 1
    print('车道 %d 条：路段 %d，路口里直行 %d、左转 %d、右转 %d' % (
        len(w.lanes), kinds['roadS'], kinds.get('turnS', 0), kinds.get('turnL', 0), kinds.get('turnR', 0)))
    print('车道总长 %.0f 米' % sum(l.length for l in w.lanes))
    print('静止的东西：%d 栋楼、%d 棵树；车 %d 辆（a、b、c……，@ 是我们自己）；行人 %d 个（*）' % (
        sum(b.kind == 'building' for b in w.static), sum(b.kind == 'tree' for b in w.static), len(w.cars), len(w.peds)))
    print('\nt = 0 秒')
    print(ascii_map(w))
    for _ in range(100):
        w.step(0.1)
    print('\nt = %.0f 秒' % w.t)
    print(ascii_map(w))
    print('\n十秒里，各车穿过路口的次数：', ' '.join('%s:%d' % (c.id, c.hops) for c in w.cars + [w.ego]))


if __name__ == '__main__':
    demo()
