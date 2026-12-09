# 第 1 步的完整代码：包含第 0—1 步（全书主线共第 0—30 步）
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


# ---------------- 坐标系和变换 ----------------
# 约定：世界系 world（地图），车身系 base（后轴中心贴地，x 朝前、y 朝左、z 朝上），
# 每个传感器有自己的系。T_a_b 是“b 在 a 里的位姿”，它把 b 系里的点变到 a 系：p_a = T_a_b · p_b。

def rot2(yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([[c, -s], [s, c]])


def se2(x, y, yaw):
    T = np.eye(3)
    T[:2, :2] = rot2(yaw)
    T[:2, 2] = (x, y)
    return T


def rotx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def roty(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rotz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def se3(R, t):
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = t
    return T


def inv(T):
    """刚体变换的逆：旋转转置，平移反着转回去。比 np.linalg.inv 快，也更准。"""
    n = T.shape[0] - 1
    Ti = np.eye(n + 1)
    R = T[:n, :n]
    Ti[:n, :n] = R.T
    Ti[:n, n] = -R.T @ T[:n, n]
    return Ti


def apply(T, pts):
    """把一组点（N×2 或 N×3）用齐次变换 T 变过去。"""
    pts = np.asarray(pts, float)
    n = T.shape[0] - 1
    return pts @ T[:n, :n].T + T[:n, n]


def quat_from_R(R):
    """旋转矩阵 → 单位四元数 (w, x, y, z)。"""
    w = math.sqrt(max(0.0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    x = math.copysign(math.sqrt(max(0.0, 1 + R[0, 0] - R[1, 1] - R[2, 2])) / 2, R[2, 1] - R[1, 2])
    y = math.copysign(math.sqrt(max(0.0, 1 - R[0, 0] + R[1, 1] - R[2, 2])) / 2, R[0, 2] - R[2, 0])
    z = math.copysign(math.sqrt(max(0.0, 1 - R[0, 0] - R[1, 1] + R[2, 2])) / 2, R[1, 0] - R[0, 1])
    return np.array([w, x, y, z])


def R_from_quat(q):
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


# 相机光学系：z 朝前、x 朝右、y 朝下。下面三列是它的三根轴在车身系里的方向。
R_BASE_OPTICAL = np.array([[0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])


class FrameTree:
    """一棵坐标系树（ROS 里叫 tf）：每个系记着它的父系和 T_父_子。"""

    def __init__(self):
        self.parent = {'world': None}
        self.T = {'world': np.eye(4)}

    def set(self, child, parent, T):
        self.parent[child], self.T[child] = parent, T

    def to_root(self, f):
        T = np.eye(4)
        while f != 'world':
            T = self.T[f] @ T
            f = self.parent[f]
        return T

    def lookup(self, a, b):
        """T_a_b：b 系里的点变到 a 系。"""
        return inv(self.to_root(a)) @ self.to_root(b)

    def show(self):
        kids = {}
        for c, p in self.parent.items():
            if p:
                kids.setdefault(p, []).append(c)
        lines = []

        def walk(f, d):
            T = self.T[f]
            extra = '' if f == 'world' else '  平移 (%.2f, %.2f, %.2f)' % tuple(T[:3, 3])
            lines.append('  ' * d + f + extra)
            for c in kids.get(f, []):
                walk(c, d + 1)
        walk('world', 0)
        return '\n'.join(lines)


def ego_tree(car):
    """自车的坐标系树：world → base → lidar / camera。传感器装在哪儿是写死的（外参）。"""
    ft = FrameTree()
    ft.set('base', 'world', se3(rotz(car.yaw), (car.x, car.y, 0.0)))
    ft.set('lidar', 'base', se3(np.eye(3), (1.2, 0.0, 1.9)))
    ft.set('camera', 'base', se3(R_BASE_OPTICAL @ rotx(math.radians(4)), (1.8, 0.0, 1.45)))
    return ft


def box_corners3d(b):
    """长方体的 8 个角（世界系）：前 4 个在底面，后 4 个在顶面。"""
    c2 = b.corners2d()
    lo = np.c_[c2, np.full(4, b.z0)]
    hi = np.c_[c2, np.full(4, b.z0 + b.h)]
    return np.vstack([lo, hi])


def demo():
    w = World(n_cars=20, seed=0, n_peds=6)
    for _ in range(30):
        w.step(0.1)
    e = w.ego
    ft = ego_tree(e)
    print('自车在世界系里：x = %.2f  y = %.2f  朝向 %.1f°' % (e.x, e.y, math.degrees(e.yaw)))
    print('\n坐标系树（括号里是子系原点在父系里的位置）：')
    print(ft.show())
    near = min(w.cars, key=lambda c: math.hypot(c.x - e.x, c.y - e.y))
    p_world = np.array([[near.x, near.y, 0.8]])
    T_base_world = ft.lookup('base', 'world')
    p_base = apply(T_base_world, p_world)
    p_cam = apply(ft.lookup('camera', 'world'), p_world)
    print('\n最近的车 %s 的中心：' % near.id)
    print('  世界系 (%.2f, %.2f, %.2f)' % tuple(p_world[0]))
    print('  车身系 (%.2f, %.2f, %.2f)   x 朝前、y 朝左' % tuple(p_base[0]))
    print('  相机系 (%.2f, %.2f, %.2f)   z 朝前、x 朝右、y 朝下' % tuple(p_cam[0]))
    back = apply(ft.lookup('world', 'camera'), p_cam)
    print('  从相机系变回世界系，误差 %.1e 米' % np.abs(back - p_world).max())
    wrong = apply(ft.lookup('world', 'base'), p_world)     # 常见错误：方向弄反
    print('  把 T 用反了（拿 T_world_base 去变世界系的点），会差 %.1f 米' % np.linalg.norm(wrong - p_base))
    q = quat_from_R(ft.T['camera'][:3, :3])
    print('\n相机相对车身的旋转，写成四元数 (w, x, y, z) = (%.4f, %.4f, %.4f, %.4f)' % tuple(q))
    print('四元数变回矩阵，最大误差 %.1e' % np.abs(R_from_quat(q) - ft.T['camera'][:3, :3]).max())
    R1 = rotz(math.radians(90)) @ rotx(math.radians(90))
    R2 = rotx(math.radians(90)) @ rotz(math.radians(90))
    print('先绕 x 转 90° 再绕 z 转 90°，和反过来的顺序，矩阵一样吗？', bool(np.allclose(R1, R2)))


if __name__ == '__main__':
    demo()
