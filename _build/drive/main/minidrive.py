#>> 0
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


#>> 1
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


#>> 2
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


#>> 3
# ---------------- 激光雷达和毫米波雷达 ----------------
LIDAR_ELEV = np.radians(np.linspace(-15, 15, 16))     # 16 线，上下各 15 度
LIDAR_AZ = np.radians(np.arange(0, 360, 0.4))         # 水平每 0.4 度一束
LIDAR_MAX = 100.0


def ray_boxes(o, d, boxes):
    """一批射线（起点 o、方向 d，都是世界系 N×3）和一批长方体求最近交点。
    返回每条射线的距离（打不中是 inf）和打中的东西的编号（-1 是没打中）。"""
    n = len(d)
    best = np.full(n, np.inf)
    hit = np.full(n, -1)
    for k, b in enumerate(boxes):
        c, s = math.cos(b.yaw), math.sin(b.yaw)
        ox, oy = o[:, 0] - b.x, o[:, 1] - b.y                 # 变到长方体自己的坐标系里，问题变成“射线和轴对齐的盒子”
        lo = np.c_[c * ox + s * oy, -s * ox + c * oy, o[:, 2] - b.z0]
        ld = np.c_[c * d[:, 0] + s * d[:, 1], -s * d[:, 0] + c * d[:, 1], d[:, 2]]
        bmin = np.array([-b.l / 2, -b.w / 2, 0.0])
        bmax = np.array([b.l / 2, b.w / 2, b.h])
        with np.errstate(divide='ignore', invalid='ignore'):
            t1 = (bmin - lo) / ld
            t2 = (bmax - lo) / ld
        tn = np.nanmax(np.minimum(t1, t2), axis=1)
        tf = np.nanmin(np.maximum(t1, t2), axis=1)
        ok = (tf >= tn) & (tf > 0) & (tn < best)
        tn = np.where(tn > 0, tn, tf)
        upd = ok & (tn < best)
        best[upd] = tn[upd]
        hit[upd] = k
    return best, hit


def lidar_rays(T_world_lidar):
    el, az = np.meshgrid(LIDAR_ELEV, LIDAR_AZ, indexing='ij')
    d = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], -1).reshape(-1, 3)
    ring = np.repeat(np.arange(len(LIDAR_ELEV)), len(LIDAR_AZ))
    dw = d @ T_world_lidar[:3, :3].T
    o = np.tile(T_world_lidar[:3, 3], (len(d), 1))
    return o, dw, ring


def raycast(o, dw, boxes, noise=0.02, rng=None):
    rng = rng or np.random.default_rng(0)
    r, hit = ray_boxes(o, dw, boxes)
    with np.errstate(divide='ignore', invalid='ignore'):
        tg = -o[:, 2] / dw[:, 2]                     # 地面 z = 0
    gnd = (dw[:, 2] < 0) & (tg < r)
    r = np.where(gnd, tg, r)
    hit = np.where(gnd, -2, hit)                     # -2 表示打在地上
    ok = r < LIDAR_MAX
    r = r + rng.normal(0, noise, len(r))
    return r, hit, ok


def lidar_scan(world, ft, rng=None):
    """扫一圈。返回激光雷达系里的点 (N×3)、每个点是第几线、打中了谁（-2 地面，其余是 boxes 的下标）。"""
    T = ft.lookup('world', 'lidar')
    boxes = world.boxes()
    o, dw, ring = lidar_rays(T)
    r, hit, ok = raycast(o, dw, boxes, rng=rng)
    pw = o[ok] + dw[ok] * r[ok, None]
    pl = apply(inv(T), pw)
    return pl, ring[ok], hit[ok], boxes


def ransac_plane(P, iters=100, thresh=0.1, rng=None):
    """随机抽三个点定一个平面，数有多少点离它很近；重复多次，留下最好的。"""
    rng = rng or np.random.default_rng(0)
    best, best_in = None, None
    for _ in range(iters):
        a, b, c = P[rng.choice(len(P), 3, replace=False)]
        n = np.cross(b - a, c - a)
        if np.linalg.norm(n) < 1e-6:
            continue
        n = n / np.linalg.norm(n)
        dist = np.abs((P - a) @ n)
        inl = dist < thresh
        if best_in is None or inl.sum() > best_in.sum():
            best, best_in = (n, -n @ a), inl
    n, d0 = best                                     # 用所有内点重新拟合一次（最小二乘）
    Q = P[best_in]
    cen = Q.mean(0)
    n = np.linalg.svd(Q - cen)[2][-1]
    if n[2] < 0:
        n = -n
    return n, -n @ cen, best_in


def radar_scan(world, ft, rng=None):
    """毫米波雷达：每个车给一个点，测距离、方位角和径向速度（多普勒）。看前方 ±60°、150 米。"""
    rng = rng or np.random.default_rng(0)
    e = world.ego
    T = ft.lookup('base', 'world')
    out = []
    ev = np.array([e.v * math.cos(e.yaw), e.v * math.sin(e.yaw)])
    for c in world.cars:
        p = apply(T, np.array([[c.x, c.y, 0.5]]))[0]
        rr = math.hypot(p[0], p[1])
        az = math.atan2(p[1], p[0])
        if rr > 150 or abs(az) > math.radians(60):
            continue
        cv = np.array([c.v * math.cos(c.yaw), c.v * math.sin(c.yaw)])
        los = np.array([c.x - e.x, c.y - e.y]) / max(rr, 1e-6)
        rate = float((cv - ev) @ los)
        out.append((c.id, rr + rng.normal(0, 0.3), az + rng.normal(0, math.radians(1)), rate + rng.normal(0, 0.1)))
    return out


def demo():
    w = World(n_cars=20, seed=0, n_peds=6)
    for _ in range(30):
        w.step(0.1)
    ft = ego_tree(w.ego)
    rng = np.random.default_rng(3)
    P, ring, hit, boxes = lidar_scan(w, ft, rng)
    print('一圈射出 %d 束激光，回来 %d 个点（其余飞出 100 米没碰到东西）' % (len(LIDAR_ELEV) * len(LIDAR_AZ), len(P)))
    np.save(outpath('scan.npy'), np.c_[P, ring, hit])
    print('存成 out/scan.npy：每行 x y z 线号 打中了谁')
    cnt = lambda kind: sum((hit == k).sum() for k, b in enumerate(boxes) if b.kind == kind)
    print('其中打在地上 %d 个，楼上 %d 个，树上 %d 个，车上 %d 个，人身上 %d 个' % (
        (hit == -2).sum(), cnt('building'), cnt('tree'), cnt('car'), cnt('ped')))
    print('\n100 米以内的车和人，身上各落了几个点（越远越少，被挡住就是 0）：')
    e = w.ego
    near = sorted((math.hypot(b.x - e.x, b.y - e.y), k, b) for k, b in enumerate(boxes) if b.kind in ('car', 'ped'))
    for dd, k, b in near:
        if dd > 100:
            continue
        if True:
            print('  %-4s %s  距离 %5.1f 米  %4d 个点' % ('车' if b.kind == 'car' else '行人', b.id, math.hypot(b.x - e.x, b.y - e.y), (hit == k).sum()))
    n, d0, inl = ransac_plane(P, rng=np.random.default_rng(4))
    print('\nRANSAC 找地面：法向量 (%.3f, %.3f, %.3f)，激光雷达离地 %.2f 米（装的时候是 1.90），内点 %d 个' % (n[0], n[1], n[2], d0, inl.sum()))
    print('\n毫米波雷达（看前方 ±60°）：')
    for cid, rr, az, rate in radar_scan(w, ft, np.random.default_rng(5)):
        print('  %s  距离 %5.1f 米  方位 %+5.1f°  径向速度 %+5.1f 米/秒（负数是在靠近）' % (cid, rr, math.degrees(az), rate))


#>> 4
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


#>> 5
# ---------------- 从点云里找出车和人 ----------------
LIDAR_H = 1.9


def remove_ground(P, h=0.25):
    """地是平的：车身系里高度低于 h 的点当成地面。真实的路不平，要用 RANSAC 或网格里分块拟合。"""
    z = P[:, 2] + LIDAR_H
    return P[z > h], z[z > h]


def clusters(P, cell=0.4):
    """把点放进俯视的格子里，相邻（八个方向）的有点格子连成一团。返回每个点属于第几团。"""
    ij = np.floor(P[:, :2] / cell).astype(int)
    cells = {}
    for k, key in enumerate(map(tuple, ij)):
        cells.setdefault(key, []).append(k)
    lab, n = {}, 0
    for start in cells:
        if start in lab:
            continue
        stack, lab[start] = [start], n
        while stack:
            a, b = stack.pop()
            for da in (-1, 0, 1):
                for db in (-1, 0, 1):
                    q = (a + da, b + db)
                    if q in cells and q not in lab:
                        lab[q] = n
                        stack.append(q)
        n += 1
    out = np.empty(len(P), int)
    for key, idx in cells.items():
        out[idx] = lab[key]
    return out, n


def fit_box(Q, sensor=(0.0, 0.0), prior=None):
    """L 形拟合：在 0—90° 里找一个角度，让点尽量贴着矩形的两条边（“贴边程度”最高）。
    激光只能打到车朝着我们的一两个面，所以点云在俯视图里是一个 L 或一条线。
    prior=(长, 宽)：把框往远离传感器的方向撑到正常的大小。返回 (cx, cy, yaw, l, w)。"""
    best = None
    for a in np.radians(np.arange(0, 90, 1)):
        q = Q @ rot2(a)
        lo, hi = q.min(0), q.max(0)
        d = np.minimum(np.minimum(q[:, 0] - lo[0], hi[0] - q[:, 0]), np.minimum(q[:, 1] - lo[1], hi[1] - q[:, 1]))
        score = np.sum(1.0 / np.maximum(d, 0.05))
        if best is None or score > best[0]:
            best = (score, a, lo.copy(), hi.copy())
    _, a, lo, hi = best
    if prior is not None:
        s_loc = np.asarray(sensor) @ rot2(a)
        ext = hi - lo
        L, Wd = prior
        if ext.max() > Wd + 0.6:                       # 看见了长边：长的那根轴是车长
            want = np.array([L, Wd]) if ext[0] >= ext[1] else np.array([Wd, L])
        else:                                          # 只看见车头或车尾：车身朝远离我们的方向伸出去
            far = np.abs((lo + hi) / 2 - s_loc)
            want = np.array([L, Wd]) if far[0] >= far[1] else np.array([Wd, L])
        for k in range(2):
            if ext[k] < want[k]:
                if (lo[k] + hi[k]) / 2 > s_loc[k]:
                    hi[k] = lo[k] + want[k]
                else:
                    lo[k] = hi[k] - want[k]
    c = rot2(a) @ ((lo + hi) / 2)
    l, wd = hi - lo
    if wd > l:
        l, wd, a = wd, l, a + math.pi / 2
    return float(c[0]), float(c[1]), float(wrap(a)), float(l), float(wd)


def detect(P, prior=True):
    """返回检测结果列表：(类别, 分数, cx, cy, yaw, l, w)，都在激光雷达系（俯视）里。"""
    Q, z = remove_ground(P)
    lab, n = clusters(Q)
    dets = []
    for k in range(n):
        m = lab == k
        if m.sum() < 3:
            continue
        pts, zz = Q[m, :2], z[m]
        cx, cy, yaw, l, wd = fit_box(pts)
        top = zz.max()
        if l < 1.2 and wd < 1.2 and 1.2 < top < 2.2:
            cls, pr = 'ped', (0.6, 0.6)
        elif l < 6.5 and wd < 2.8 and top < 2.4 and top > 0.8:
            cls, pr = 'car', (4.5, 1.9)
        else:
            continue                                   # 楼、树、墙：不是我们要找的
        if prior:
            cx, cy, yaw, l, wd = fit_box(pts, prior=pr)
        dets.append((cls, min(1.0, m.sum() / 40.0), cx, cy, yaw, l, wd))
    return dets


def poly_area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def cross2(u, v):
    return u[0] * v[1] - u[1] * v[0]


def clip(subject, clipper):
    """萨瑟兰-霍奇曼：用凸多边形 clipper 去裁 subject，剩下的就是重叠部分。"""
    out = list(subject)
    n = len(clipper)
    sgn = 1 if cross2(clipper[1] - clipper[0], clipper[2] - clipper[1]) > 0 else -1
    for i in range(n):
        a, b = clipper[i], clipper[(i + 1) % n]
        inp, out = out, []
        if not inp:
            break
        inside = lambda p: sgn * cross2(b - a, p - a) >= 0
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]
            if inside(q):
                if not inside(p):
                    out.append(seg_x(p, q, a, b))
                out.append(q)
            elif inside(p):
                out.append(seg_x(p, q, a, b))
    return np.array(out)


def seg_x(p, q, a, b):
    d1, d2 = q - p, b - a
    t = cross2(a - p, d2) / cross2(d1, d2)
    return p + t * d1


def iou_bev(b1, b2):
    """两个俯视旋转框的交并比。框写成 (cx, cy, yaw, l, w)。"""
    p1 = Box(0, '', *b1[:3], b1[3], b1[4], 1).corners2d()
    p2 = Box(0, '', *b2[:3], b2[3], b2[4], 1).corners2d()
    inter = clip(p1, p2)
    ia = poly_area(inter) if len(inter) >= 3 else 0.0
    return ia / (b1[3] * b1[4] + b2[3] * b2[4] - ia)


def average_precision(scores, tps, n_gt):
    """把所有检测按分数从高到低排，算 精确率-召回率 曲线下的面积（每个召回率取它右边最高的精确率）。"""
    if n_gt == 0:
        return float('nan')
    order = np.argsort(-np.asarray(scores), kind='stable')
    tp = np.asarray(tps, float)[order]
    ctp, cfp = np.cumsum(tp), np.cumsum(1 - tp)
    rec = ctp / n_gt
    prec = ctp / np.maximum(ctp + cfp, 1e-9)
    mrec = np.r_[0, rec, 1]
    mpre = np.r_[0, prec, 0]
    for i in range(len(mpre) - 2, -1, -1):
        mpre[i] = max(mpre[i], mpre[i + 1])
    idx = np.where(mrec[1:] != mrec[:-1])[0]
    return float(np.sum((mrec[idx + 1] - mrec[idx]) * mpre[idx + 1]))


def gt_boxes(world, ft, hit, boxes, kinds=('car', 'ped'), rmax=50.0, min_pts=5):
    """真值：激光雷达系里、rmax 米以内、身上至少 min_pts 个点的车和人。"""
    T = ft.lookup('lidar', 'world')
    out = []
    for k, b in enumerate(boxes):
        if b.kind not in kinds:
            continue
        c = apply(T, np.array([[b.x, b.y, 0.0]]))[0]
        yaw = wrap(b.yaw + math.atan2(T[1, 0], T[0, 0]))
        if math.hypot(c[0], c[1]) <= rmax and (hit == k).sum() >= min_pts:
            out.append((b.kind, c[0], c[1], yaw, b.l, b.w))
    return out


def match(dets, gts, cls, thr, key='iou'):
    """按分数从高到低，每个检测去配一个还没被配走的真值。返回 [(分数, 是否配上)] 和真值个数。"""
    D = sorted([d for d in dets if d[0] == cls], key=lambda d: -d[1])
    G = [g for g in gts if g[0] == cls]
    used = [False] * len(G)
    res = []
    for d in D:
        best, bj = -1, -1
        for j, g in enumerate(G):
            if used[j]:
                continue
            if key == 'iou':
                v = iou_bev(d[2:7], g[1:6])
                ok = v >= thr
            else:
                v = -math.hypot(d[2] - g[1], d[3] - g[2])
                ok = -v <= thr
            if ok and v > best:
                best, bj = v, j
        if bj >= 0:
            used[bj] = True
        res.append((d[1], bj >= 0))
    return res, len(G)


def frames(n=20, seed=0, every=10, n_cars=20, n_peds=8):
    """让小镇跑起来，每隔 every 步（每步 0.1 秒）拍一帧：返回 (世界, 坐标系树, 点云, 打中了谁, 东西列表)。"""
    w = World(n_cars=n_cars, seed=seed, n_peds=n_peds)
    rng = np.random.default_rng(seed + 100)
    for i in range(n * every):
        w.step(0.1)
        if (i + 1) % every == 0:
            ft = ego_tree(w.ego)
            P, ring, hit, boxes = lidar_scan(w, ft, rng)
            yield w, ft, P, hit, boxes


def demo():
    rows = {True: {'car': ([], [], 0), 'ped': ([], [], 0)}, False: {'car': ([], [], 0), 'ped': ([], [], 0)}}
    acc = {(p, c, t): [[], [], 0] for p in (True, False) for c in ('car', 'ped') for t in (0.3, 0.5, 0.7)}
    by_dist = {r: [0, 0] for r in (20, 35, 50)}
    nf = 0
    for w, ft, P, hit, boxes in frames(20):
        nf += 1
        gts = gt_boxes(w, ft, hit, boxes)
        for prior in (False, True):
            dets = detect(P, prior)
            for cls in ('car', 'ped'):
                for thr in (0.3, 0.5, 0.7):
                    res, ng = match(dets, gts, cls, thr)
                    a = acc[(prior, cls, thr)]
                    a[0] += [r[0] for r in res]
                    a[1] += [r[1] for r in res]
                    a[2] += ng
        dets = detect(P, True)
        for g in gts:
            if g[0] != 'car':
                continue
            dd = math.hypot(g[1], g[2])
            key = 20 if dd <= 20 else (35 if dd <= 35 else 50)
            by_dist[key][1] += 1
            if any(d[0] == 'car' and iou_bev(d[2:7], g[1:6]) >= 0.5 for d in dets):
                by_dist[key][0] += 1
    print('跑了 %d 帧（每秒一帧），每帧：去地面 → 俯视格子聚类 → 拟合旋转框 → 按大小分成车和人' % nf)
    print('真值：50 米以内、身上至少 5 个激光点的车 %d 个次、人 %d 个次' % (acc[(True, 'car', .5)][2], acc[(True, 'ped', .5)][2]))
    print('\n平均精度 AP（越接近 1 越好）       IoU≥0.3   IoU≥0.5   IoU≥0.7')
    for prior in (False, True):
        for cls in ('car', 'ped'):
            vals = [average_precision(*acc[(prior, cls, t)]) for t in (0.3, 0.5, 0.7)]
            print('  %-4s %-16s          %.3f     %.3f     %.3f' % ('车' if cls == 'car' else '人', '按车的大小撑开框' if prior else '框只包住看见的点', *vals))
    print('\n车的召回率（IoU≥0.5 算找到），按距离分：')
    for k, lab in ((20, ' 0—20 米'), (35, '20—35 米'), (50, '35—50 米')):
        f, n = by_dist[k]
        print('  %s：%3d / %3d = %.0f%%' % (lab, f, n, 100 * f / max(n, 1)))
    a = (0, 0, 0.0, 4.5, 1.9)
    print('\n交并比的手感：两个 4.5×1.9 的框')
    for dx, dyaw in ((0.5, 0), (1.0, 0), (0.0, 10), (0.0, 30)):
        print('  错开 %.1f 米、转了 %2d°：IoU = %.2f' % (dx, dyaw, iou_bev(a, (dx, 0, math.radians(dyaw), 4.5, 1.9))))


#>> 6
# ---------------- 占用栅格：哪里有东西、哪里是空的、哪里不知道 ----------------
class OccGrid:
    """世界系里固定的一张格子地图，每格记一个对数几率（log-odds）：正数是“有东西”，负数是“空的”，0 是不知道。"""

    def __init__(self, x0=-20.0, y0=-20.0, size=160.0, res=0.5):
        self.x0, self.y0, self.res = x0, y0, res
        self.n = int(size / res)
        self.L = np.zeros((self.n, self.n))
        self.hit_l, self.miss_l, self.lim = 0.85, -0.4, 4.0

    def ij(self, xy):
        return np.floor((np.asarray(xy) - [self.x0, self.y0]) / self.res).astype(int)

    def update(self, origin, ends, hit_mask):
        """origin：传感器在世界系的位置；ends：每条射线的终点（N×2）；hit_mask：终点是不是打到了东西。
        射线经过的格子更“空”，打到东西的终点格子更“满”。"""
        step = self.res / 2
        free = np.zeros_like(self.L)
        for e, h in zip(ends, hit_mask):
            d = e - origin
            L = np.hypot(*d)
            m = max(1, int(L / step))
            ts = np.arange(m) / m
            pts = origin + ts[:, None] * d
            if h:
                pts = pts[np.hypot(*(pts - e).T) > self.res]
            ij = self.ij(pts)
            ok = (ij >= 0).all(1) & (ij < self.n).all(1)
            free[ij[ok, 0], ij[ok, 1]] = 1                  # 同一帧里同一格只记一次
        hits = np.zeros_like(self.L)
        ij = self.ij(ends[hit_mask])
        ok = (ij >= 0).all(1) & (ij < self.n).all(1)
        hits[ij[ok, 0], ij[ok, 1]] = 1
        free[hits > 0] = 0
        self.L = np.clip(self.L + self.miss_l * free + self.hit_l * hits, -self.lim, self.lim)

    def classes(self):
        return np.where(self.L > 0.4, 2, np.where(self.L < -0.3, 0, 1))   # 0 空、1 不知道、2 有东西

    def save_pgm(self, path):
        c = self.classes()
        img = np.choose(c, [235, 128, 20]).astype(np.uint8).T[::-1]
        with open(path, 'wb') as fh:
            fh.write(b'P5 %d %d 255\n' % (self.n, self.n) + img.tobytes())


def scan2d(P, T_world_lidar, bins=360, max_r=60.0):
    """把三维点云压成一圈二维扫描：每个方位角里，取最近的一个“障碍物点”（离地 0.3—2.5 米）。
    没有障碍物的方向，就用地面点最远能看到哪儿，那一段算空的。"""
    z = P[:, 2] + LIDAR_H
    az = np.arctan2(P[:, 1], P[:, 0])
    r = np.hypot(P[:, 0], P[:, 1])
    k = ((az + math.pi) / (2 * math.pi) * bins).astype(int) % bins
    obst = (z > 0.3) & (z < 2.5)
    ends, hits = [], []
    for b in range(bins):
        m = k == b
        if not m.any():
            continue
        mo = m & obst
        if mo.any():
            j = np.where(mo)[0][np.argmin(r[mo])]
            if r[j] <= max_r:
                ends.append(P[j, :2])
                hits.append(True)
                continue
        mg = m & (z <= 0.3)
        if mg.any():
            j = np.where(mg)[0][np.argmax(r[mg])]
            ends.append(P[j, :2] * min(1.0, max_r / max(r[j], 1e-6)))
            hits.append(False)
    ends = apply(T_world_lidar[[0, 1, 3]][:, [0, 1, 3]], np.array(ends))
    return ends, np.array(hits)


def gt_raster(grid, boxes):
    occ = np.zeros_like(grid.L, bool)
    xs = grid.x0 + (np.arange(grid.n) + .5) * grid.res
    X, Y = np.meshgrid(xs, xs, indexing='ij')
    for b in boxes:
        c, s = math.cos(b.yaw), math.sin(b.yaw)
        dx, dy = X - b.x, Y - b.y
        occ |= (np.abs(c * dx + s * dy) <= b.l / 2 + grid.res / 2) & (np.abs(-s * dx + c * dy) <= b.w / 2 + grid.res / 2)
    return occ


def bev_raster(P, size=64.0, res=0.5):
    """以自车为中心的俯视“图片”，三个通道：非地面点数（取对数）、最高点高度、地面点数（取对数）。
    这就是很多三维检测网络吃进去的东西的最简版（PointPillars、CenterPoint 把每格的点先过一个小网络）。"""
    n = int(size / res)
    z = P[:, 2] + LIDAR_H
    ij = np.floor((P[:, :2] + size / 2) / res).astype(int)
    ok = (ij >= 0).all(1) & (ij < n).all(1)
    ij, z = ij[ok], z[ok]
    img = np.zeros((3, n, n), np.float32)
    ng = z > 0.25
    np.add.at(img[0], (ij[ng, 0], ij[ng, 1]), 1)
    np.maximum.at(img[1], (ij[ng, 0], ij[ng, 1]), np.minimum(z[ng], 3.0) / 3.0)
    np.add.at(img[2], (ij[~ng, 0], ij[~ng, 1]), 1)
    img[0] = np.log1p(img[0])
    img[2] = np.log1p(img[2])
    return img


def demo():
    w = World(n_cars=20, seed=0, n_peds=8)
    g = OccGrid()
    rng = np.random.default_rng(11)
    T_before = None
    for i in range(300):                                   # 开 30 秒，每 0.5 秒建一次图
        w.step(0.1)
        if i % 5 == 4:
            ft = ego_tree(w.ego)
            P, ring, hit, boxes = lidar_scan(w, ft, rng)
            T = ft.lookup('world', 'lidar')
            ends, hits = scan2d(P, T)
            g.update(T[:2, 3], ends, hits)
            if i == 4:
                T_before = g.classes().copy()
    c = g.classes()
    print('格子地图 %d×%d，每格 %.1f 米；开了 %.0f 秒，每 0.5 秒用一圈激光更新一次' % (g.n, g.n, g.res, w.t))
    print('  第一帧之后：空 %5d 格，有东西 %4d 格，不知道 %5d 格' % ((T_before == 0).sum(), (T_before == 2).sum(), (T_before == 1).sum()))
    print('  30 秒之后：空 %5d 格，有东西 %4d 格，不知道 %5d 格' % ((c == 0).sum(), (c == 2).sum(), (c == 1).sum()))
    st = gt_raster(g, w.static)
    occ = c == 2
    print('  “有东西”的格子里，%.0f%% 是楼和树（真值）；其余是路上的车和人留下的，或者噪声' % (100 * (occ & st).sum() / max(occ.sum(), 1)))
    print('  楼和树的格子里，被看见（标成有东西）的占 %.0f%%：楼的里面看不见，永远是“不知道”' % (100 * (occ & st).sum() / max(st.sum(), 1)))
    g.save_pgm(outpath('occ.pgm'))
    print('  存成 out/occ.pgm：白是空的，灰是不知道，黑是有东西')
    B = 8                                              # 每 8×8 格（4×4 米）并成一个字符：有东西优先，其次是空
    nb = g.n // B
    blk = c[:nb * B, :nb * B].reshape(nb, B, nb, B).transpose(0, 2, 1, 3).reshape(nb, nb, -1)
    ch = np.where((blk == 2).any(-1), '#', np.where((blk == 0).sum(-1) > B * B // 3, '.', ' '))
    print('\n缩小了看（每个字符 4 米宽、8 米高；. 空  # 有东西  空格 不知道）：')
    for r in range(nb - 1, -1, -2):
        print('  ' + ''.join(ch[:, r]).rstrip())
    w2 = World(n_cars=20, seed=0, n_peds=8)
    for _ in range(30):
        w2.step(0.1)
    P, _, _, _ = lidar_scan(w2, ego_tree(w2.ego), rng)
    img = bev_raster(P)
    print('\n以自车为中心的俯视图（64×64 米，三个通道）：形状 %s，有点的格子 %d 个' % (img.shape, int((img[0] > 0).sum())))


#>> 7
# ---------------- 学一个检测器：一个小小的神经网络 ----------------
# 不用任何深度学习框架，用 numpy 手写：输入每个格子周围 9×9 格的俯视图（3 个通道），
# 输出“这里是不是一辆车的中心”的概率。这就是 CenterPoint 一类方法“预测中心热力图”的最简版。
WIN = 9


def heat_target(n, centers, res=0.5, size=64.0, sigma=1.0):
    ii, jj = np.mgrid[0:n, 0:n]
    H = np.zeros((n, n), np.float32)
    for x, y in centers:
        ci, cj = (x + size / 2) / res - .5, (y + size / 2) / res - .5
        H = np.maximum(H, np.exp(-((ii - ci) ** 2 + (jj - cj) ** 2) / (2 * sigma ** 2)))
    return H


def patches(img):
    """每个格子周围 WIN×WIN 格、3 个通道，展平成一行。边上补 0。"""
    p = WIN // 2
    x = np.pad(img, ((0, 0), (p, p), (p, p)))
    v = np.lib.stride_tricks.sliding_window_view(x, (WIN, WIN), axis=(1, 2))   # 3, n, n, W, W
    n = img.shape[1]
    return v.transpose(1, 2, 0, 3, 4).reshape(n * n, -1)


def make_scene(seed):
    w = World(n_cars=20, seed=seed, n_peds=6)
    rng = np.random.default_rng(seed)
    for _ in range(int(rng.integers(10, 200))):
        w.step(0.1)
    ft = ego_tree(w.ego)
    P, ring, hit, boxes = lidar_scan(w, ft, rng)
    img = bev_raster(P)
    allc = [g for g in gt_boxes(w, ft, hit, boxes, kinds=('car',), rmax=45.0, min_pts=1) if abs(g[1]) < 30 and abs(g[2]) < 30]
    care = [g for g in gt_boxes(w, ft, hit, boxes, kinds=('car',), rmax=45.0) if abs(g[1]) < 30 and abs(g[2]) < 30]
    cs = [(g[1], g[2]) for g in care]
    ign = [(g[1], g[2]) for g in allc if (g[1], g[2]) not in cs]   # 身上只有 1—4 个点的车：找到不加分，没找到也不扣分
    return img, cs, P, ign


class MLP:
    """两层的小网络：输入 → 32 个隐藏单元（ReLU）→ 1 个输出（sigmoid）。参数用 Adam 更新。"""

    def __init__(self, nin, nh=32, seed=0):
        r = np.random.default_rng(seed)
        self.p = {'W1': r.normal(0, math.sqrt(2 / nin), (nin, nh)), 'b1': np.zeros(nh),
                  'W2': r.normal(0, math.sqrt(1 / nh), (nh, 1)), 'b2': np.zeros(1)}
        self.m = {k: np.zeros_like(v) for k, v in self.p.items()}
        self.v = {k: np.zeros_like(v) for k, v in self.p.items()}
        self.t = 0

    def forward(self, X):
        h = np.maximum(X @ self.p['W1'] + self.p['b1'], 0)
        z = (h @ self.p['W2'] + self.p['b2'])[:, 0]
        return 1 / (1 + np.exp(-np.clip(z, -30, 30))), h

    def loss_grad(self, X, y, wt):
        """带权重的二元交叉熵，以及它对每个参数的梯度（反向传播，手推的）。"""
        p, h = self.forward(X)
        eps = 1e-7
        loss = -np.sum(wt * (y * np.log(p + eps) + (1 - y) * np.log(1 - p + eps))) / wt.sum()
        dz = (wt * (p - y) / wt.sum())[:, None]
        g = {'W2': h.T @ dz, 'b2': dz.sum(0)}
        dh = dz @ self.p['W2'].T * (h > 0)
        g['W1'], g['b1'] = X.T @ dh, dh.sum(0)
        return loss, g

    def adam(self, g, lr=3e-3, b1=0.9, b2=0.999):
        self.t += 1
        for k in self.p:
            self.m[k] = b1 * self.m[k] + (1 - b1) * g[k]
            self.v[k] = b2 * self.v[k] + (1 - b2) * g[k] ** 2
            mh, vh = self.m[k] / (1 - b1 ** self.t), self.v[k] / (1 - b2 ** self.t)
            self.p[k] -= lr * mh / (np.sqrt(vh) + 1e-8)


def sample(img, centers, rng, neg_ratio=6):
    X = patches(img)
    H = heat_target(img.shape[1], centers).reshape(-1)
    pos = np.where(H > 0.3)[0]
    occ = np.where(img[0].reshape(-1) > 0)[0]                 # 负样本多从“有点但不是车中心”的格子里挑（难的）
    cand = np.setdiff1d(occ, pos)
    k = min(len(cand), max(neg_ratio * len(pos), 200))
    neg = rng.choice(cand, k, replace=False) if k else np.array([], int)
    rnd = rng.choice(len(H), 1500, replace=False)            # 再随便挑一些格子：大多数是空地，也得学会说“不是”
    idx = np.unique(np.r_[pos, neg, rnd])
    return X[idx], (H[idx] > 0.5).astype(float), np.where(H[idx] > 0.5, 3.0, 1.0)


def peaks(Hm, thr=0.5, size=64.0, res=0.5):
    """3×3 里最大、并且超过阈值的格子当成一个检测（这一步就是热力图版的“非极大值抑制”）。"""
    p = np.pad(Hm, 1, constant_values=0)
    v = np.lib.stride_tricks.sliding_window_view(p, (3, 3)).max(axis=(2, 3))
    ii, jj = np.where((Hm >= v) & (Hm > thr))
    return [('car', float(Hm[i, j]), (i + .5) * res - size / 2, (j + .5) * res - size / 2) for i, j in zip(ii, jj)]


def train(scenes, val, epochs=25, seed=0, log=True):
    rng = np.random.default_rng(seed)
    data = [sample(img, cs, rng) for img, cs, _, _ in scenes]
    X = np.concatenate([d[0] for d in data])
    y = np.concatenate([d[1] for d in data])
    wt = np.concatenate([d[2] for d in data])
    vdata = [sample(img, cs, np.random.default_rng(1)) for img, cs, _, _ in val]
    Xv = np.concatenate([d[0] for d in vdata])
    yv = np.concatenate([d[1] for d in vdata])
    wv = np.concatenate([d[2] for d in vdata])
    net = MLP(X.shape[1], seed=seed)
    hist = []
    for ep in range(epochs):
        order = rng.permutation(len(X))
        for k in range(0, len(X), 256):
            b = order[k:k + 256]
            _, g = net.loss_grad(X[b], y[b], wt[b])
            net.adam(g)
        tl, _ = net.loss_grad(X, y, wt)
        vl, _ = net.loss_grad(Xv, yv, wv)
        ap = eval_center(net, val)
        hist.append((tl, vl, ap))
        if ap > max([h[2] for h in hist[:-1]] or [-1]):
            best = {k: v.copy() for k, v in net.p.items()}      # 记下验证集平均精度最高的那一轮的参数
        if log and (ep in (0, 2, 4, 9) or ep == epochs - 1):
            print('    第 %2d 轮  训练损失 %.3f  验证损失 %.3f  验证集 AP %.3f' % (ep + 1, tl, vl, ap))
    net.p = best
    if log:
        print('    留下验证集 AP 最高的第 %d 轮；验证损失最低的是第 %d 轮' % (
            1 + int(np.argmax([h[2] for h in hist])), 1 + int(np.argmin([h[1] for h in hist]))))
    return net, hist, len(X)


def eval_center(net, val, thr_m=2.0):
    S, T, ng = [], [], 0
    for img, cs, P, ign in val:
        Hm = net.forward(patches(img))[0].reshape(img.shape[1:])
        res, n = match_center(peaks(Hm), cs, thr_m, ign)
        S += [r[0] for r in res]
        T += [r[1] for r in res]
        ng += n
    return average_precision(S, T, ng)


def match_center(dets, centers, thr, ignore=()):
    """按分数从高到低配对；没配上真值、但离某个“不算数”的车很近的检测，直接扔掉（KITTI 叫 DontCare）。"""
    D = sorted(dets, key=lambda d: -d[1])
    used = [False] * len(centers)
    res = []
    for d in D:
        best, bj = thr, -1
        for j, (x, y) in enumerate(centers):
            dd = math.hypot(d[2] - x, d[3] - y)
            if not used[j] and dd <= best:
                best, bj = dd, j
        if bj >= 0:
            used[bj] = True
        elif any(math.hypot(d[2] - x, d[3] - y) <= thr for x, y in ignore):
            continue
        res.append((d[1], bj >= 0))
    return res, len(centers)


def demo():
    print('造数据：每个场景是小镇里随机的一刻，自车周围 64×64 米的俯视图 + 车的中心（真值）')
    train_s = [make_scene(s) for s in range(100)]
    val_s = [make_scene(s) for s in range(1000, 1030)]
    test_s = [make_scene(s) for s in range(2000, 2030)]
    print('  训练 100 个场景，验证 30 个（用来挑“哪一轮最好”），测试 30 个（只在最后看一次）')
    print('  测试集里要找的车 %d 辆；另有 %d 辆身上只有 1—4 个点，算“不算数”' % (sum(len(v[1]) for v in test_s), sum(len(v[3]) for v in test_s)))
    print('\n用 100 个场景训练 15 轮：')
    net, hist, n = train(train_s, val_s, epochs=15)
    print('  训练样本 %d 个（每个是 9×9×3 = 243 个数）' % n)
    S, T, ng = [], [], 0
    for img, cs, P, ign in test_s:
        dets = [(d[0], d[1], d[2], d[3]) for d in detect(P) if d[0] == 'car' and abs(d[2]) < 30 and abs(d[3]) < 30]
        res, k = match_center(dets, cs, 2.0, ign)
        S += [r[0] for r in res]
        T += [r[1] for r in res]
        ng += k
    print('\n测试集上的平均精度（中心离真值 2 米以内算找到，nuScenes 就是按中心距离算的）：')
    print('  第五步的聚类检测器：%.3f' % average_precision(S, T, ng))
    print('  学出来的小网络：    %.3f' % eval_center(net, test_s))
    print('\n只用 4 个场景训练，会怎样？')
    net4, hist4, n4 = train(train_s[:4], val_s, epochs=15)
    print('  测试集平均精度：%.3f' % eval_center(net4, test_s))
    print('  训练损失降到很低、验证损失却不降反升：它背下了那 4 个场景，没学会“车长什么样”（过拟合）')


#>> 8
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


#>> 9
# ---------------- 多目标跟踪：每一帧的检测结果，谁是谁 ----------------
def hungarian(C):
    """匈牙利算法（Kuhn–Munkres 的 O(n³) 写法）：在代价矩阵 C（行 ≤ 列）里，给每一行挑一个不同的列，让总代价最小。"""
    C = np.asarray(C, float)
    n, m = C.shape
    flip = n > m
    if flip:
        C, n, m = C.T, m, n
    u, v = np.zeros(n + 1), np.zeros(m + 1)
    p, way = np.zeros(m + 1, int), np.zeros(m + 1, int)
    for i in range(1, n + 1):
        p[0], j0 = i, 0
        minv, used = np.full(m + 1, np.inf), np.zeros(m + 1, bool)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], np.inf, 0
            for j in range(1, m + 1):
                if not used[j]:
                    cur = C[i0 - 1, j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
    pairs = [(p[j] - 1, j - 1) for j in range(1, m + 1) if p[j]]
    return [(b, a) for a, b in pairs] if flip else pairs


def assign(C, gate):
    """用匈牙利算法配对，再扔掉代价超过门限的。"""
    if C.size == 0:
        return []
    big = gate * 10 + 1
    pairs = hungarian(np.minimum(C, big))
    return [(i, j) for i, j in pairs if C[i, j] <= gate]


def greedy(C, gate):
    """贪心：每次挑全表里最小的一对。"""
    C = C.copy()
    out = []
    while C.size and C.min() <= gate:
        i, j = np.unravel_index(np.argmin(C), C.shape)
        out.append((int(i), int(j)))
        C[i, :] = np.inf
        C[:, j] = np.inf
    return out


class Track:
    def __init__(self, tid, xy, dt):
        self.id, self.hits, self.miss, self.age = tid, 1, 0, 1
        self.kf = KF([xy[0], xy[1], 0, 0], np.diag([0.5, 0.5, 30, 30]))
        self.F, self.Q = cv_model(dt, 2.0)
        self.confirmed = False

    def predict(self):
        self.kf.predict(self.F, self.Q)
        self.age += 1

    def pos(self):
        return self.kf.x[:2]


class Tracker:
    """检测 → 预测 → 配对 → 更新 → 生死。mode 选“怎样配对”。"""

    def __init__(self, dt=0.1, mode='kf', gate=3.0, birth=2, death=5):
        self.dt, self.mode, self.gate, self.birth, self.death = dt, mode, gate, birth, death
        self.tracks, self.next = [], 0

    def step(self, dets):
        if self.mode != 'last':
            for t in self.tracks:
                t.predict()
        P = np.array([t.pos() for t in self.tracks]).reshape(-1, 2)
        D = np.array(dets).reshape(-1, 2)
        C = np.hypot(P[:, None, 0] - D[None, :, 0], P[:, None, 1] - D[None, :, 1]) if len(P) and len(D) else np.zeros((len(P), len(D)))
        pairs = greedy(C, self.gate) if self.mode in ('greedy', 'last') else assign(C, self.gate)
        hit_t, hit_d = set(), set()
        R = np.eye(2) * 0.3 ** 2
        for i, j in pairs:
            t = self.tracks[i]
            if self.mode == 'last':
                t.kf.x[:2] = D[j]
            else:
                t.kf.update(D[j], H_POS, R)
            t.hits += 1
            t.miss = 0
            if t.hits >= self.birth:
                t.confirmed = True
            hit_t.add(i)
            hit_d.add(j)
        for i, t in enumerate(self.tracks):
            if i not in hit_t:
                t.miss += 1
        self.tracks = [t for t in self.tracks if t.miss < (self.death if t.confirmed else 2)]
        for j in range(len(D)):
            if j not in hit_d:
                self.tracks.append(Track(self.next, D[j], self.dt))
                self.next += 1
        return [(t.id, t.pos().copy()) for t in self.tracks if t.confirmed and t.miss == 0]


def mot_sequence(n=150, seed=1, n_cars=20, n_peds=0):
    """每 0.1 秒一帧：激光雷达检测出的车（换到世界系），和看得见的车的真值（带编号）。"""
    seq = []
    for w, ft, P, hit, boxes in frames(n=n, seed=seed, every=1, n_cars=n_cars, n_peds=n_peds):
        T = ft.lookup('world', 'lidar')
        dets = [d for d in detect(P) if d[0] == 'car' and math.hypot(d[2], d[3]) <= 50]
        D = apply(T, np.array([[d[2], d[3], 0.0] for d in dets]).reshape(-1, 3))[:, :2] if dets else np.zeros((0, 2))
        gts = []
        for k, b in enumerate(boxes):
            if b.kind == 'car' and (hit == k).sum() >= 5 and math.hypot(b.x - w.ego.x, b.y - w.ego.y) <= 50:
                gts.append((b.id, b.x, b.y))
        seq.append((D, gts))
    return seq


def mot_metrics(seq, outs, thr=2.0):
    """MOTA、IDF1、ID 跳变。每一帧在真值和输出之间做一次 2 米以内的最优配对。"""
    fn = fp = sw = n_gt = 0
    last = {}
    pair_count = {}
    gt_frames, tr_frames = {}, {}
    for (D, gts), out in zip(seq, outs):
        n_gt += len(gts)
        for g in gts:
            gt_frames[g[0]] = gt_frames.get(g[0], 0) + 1
        for tid, _ in out:
            tr_frames[tid] = tr_frames.get(tid, 0) + 1
        if gts and out:
            G = np.array([[g[1], g[2]] for g in gts])
            O = np.array([p for _, p in out])
            C = np.hypot(G[:, None, 0] - O[None, :, 0], G[:, None, 1] - O[None, :, 1])
            pairs = assign(C, thr)
        else:
            pairs = []
        for i, j in pairs:
            gid, tid = gts[i][0], out[j][0]
            if gid in last and last[gid] != tid:
                sw += 1
            last[gid] = tid
            pair_count[(gid, tid)] = pair_count.get((gid, tid), 0) + 1
        fn += len(gts) - len(pairs)
        fp += len(out) - len(pairs)
    gids, tids = sorted(gt_frames), sorted(tr_frames)
    M = np.zeros((len(gids), len(tids)))
    for (g, t), c in pair_count.items():
        M[gids.index(g), tids.index(t)] = c
    idtp = sum(M[i, j] for i, j in hungarian(-M)) if M.size else 0
    idf1 = 2 * idtp / (sum(gt_frames.values()) + sum(tr_frames.values()))
    return dict(MOTA=1 - (fn + fp + sw) / max(n_gt, 1), IDF1=idf1, FN=fn, FP=fp, IDSW=sw, GT=n_gt, ids=len(tids))


def demo():
    print('一、匈牙利算法和贪心')
    C = np.array([[1.0, 2.0], [1.5, 9.0]])
    print('  代价表（行是轨迹、列是检测）：', C.tolist())
    print('  贪心先拿最小的 1.0，剩下只能配 9.0：总代价 %.1f' % sum(C[i, j] for i, j in greedy(C, 99)))
    print('  匈牙利：%s，总代价 %.1f' % ([(int(i), int(j)) for i, j in hungarian(C)], sum(C[i, j] for i, j in hungarian(C))))
    rng = np.random.default_rng(0)
    for n in (5, 30):
        A = rng.random((n, n))
        best = min(sum(A[i, j] for i, j in hungarian(A)), 1e9)
        g = sum(A[i, j] for i, j in greedy(A, 9))
        print('  随机 %d×%d 的表：匈牙利总代价 %.2f，贪心 %.2f' % (n, n, best, g))

    seq = mot_sequence()
    nd = sum(len(D) for D, _ in seq)
    print('\n二、15 秒、150 帧：激光雷达检测出车 %d 次，看得见的车（真值）%d 次' % (nd, sum(len(g) for _, g in seq)))
    print('\n  做法                         MOTA    IDF1   漏检   误检   ID 跳变   一共发了几个编号')
    for name, kw in (('不预测 + 贪心（用上一帧位置）', dict(mode='last')),
                     ('卡尔曼预测 + 贪心', dict(mode='greedy')),
                     ('卡尔曼预测 + 匈牙利', dict(mode='kf')),
                     ('卡尔曼 + 匈牙利，门限 8 米', dict(mode='kf', gate=8.0)),
                     ('卡尔曼 + 匈牙利，丢 1 帧就删', dict(mode='kf', death=1))):
        tr = Tracker(**kw)
        outs = [tr.step(D) for D, _ in seq]
        m = mot_metrics(seq, outs)
        print('  %-26s %6.3f  %6.3f  %5d  %5d  %6d   %6d' % (name, m['MOTA'], m['IDF1'], m['FN'], m['FP'], m['IDSW'], m['ids']))
    true_ids = len({g[0] for _, gts in seq for g in gts})
    print('  （真值里一共出现过 %d 辆车）' % true_ids)

    print('\n三、检测时有时无：随机扔掉 30% 的检测')
    rng = np.random.default_rng(5)
    seq2 = [(D[rng.random(len(D)) > 0.3], g) for D, g in seq]
    for name, kw in (('丢 1 帧就删', dict(death=1)), ('丢 5 帧才删', dict(death=5))):
        tr = Tracker(**kw)
        m = mot_metrics(seq2, [tr.step(D) for D, _ in seq2])
        print('  %-12s MOTA %.3f  IDF1 %.3f  ID 跳变 %d  发了 %d 个编号' % (name, m['MOTA'], m['IDF1'], m['IDSW'], m['ids']))


#>> 10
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


#>> 11
# ---------------- 扫描匹配和位姿图：自己画地图、自己找到自己 ----------------
class RouteCar(Car):
    """按给定的转弯顺序开（'L'、'R'、'S' 循环用），用来绕一个街区。"""

    def __init__(self, cid, lane, s, v, turns):
        super().__init__(cid, lane, s, v, 0)
        self.turns, self.k = turns, 0

    def step(self, dt):
        self.s += self.v * dt
        while self.s > self.lane.length:
            self.s -= self.lane.length
            nx = self.lane.nexts
            if self.lane.kind == 'road':
                want = self.turns[self.k % len(self.turns)]
                self.k += 1
                pick = [n for n in nx if n.turn == want] or nx
                self.lane = pick[0]
            else:
                self.lane = nx[0]
            self.hops += 1
        self.x, self.y, self.yaw = self.lane.pose(self.s)


def icp(A, B, init=(0.0, 0.0, 0.0), iters=30, max_d=2.0):
    """点到点 ICP：找 (x, y, yaw)，让 B 里的点变换以后贴到 A 上。返回位姿和最后的平均距离。"""
    x, y, th = init
    for _ in range(iters):
        c, s = math.cos(th), math.sin(th)
        Bt = B @ np.array([[c, s], [-s, c]]) + [x, y]
        d2 = ((Bt[:, None, :] - A[None, :, :]) ** 2).sum(-1)
        j = d2.argmin(1)
        dist = np.sqrt(d2[np.arange(len(B)), j])
        m = dist < max_d
        if m.sum() < 10:
            break
        P, Q = Bt[m], A[j[m]]
        pc, qc = P.mean(0), Q.mean(0)
        Hm = (P - pc).T @ (Q - qc)
        a = math.atan2(Hm[0, 1] - Hm[1, 0], Hm[0, 0] + Hm[1, 1])
        R = rot2(a)
        t = qc - R @ pc
        # 把这一小步合进总的位姿
        x, y = R @ np.array([x, y]) + t
        th += a
    c, s = math.cos(th), math.sin(th)
    Bt = B @ np.array([[c, s], [-s, c]]) + [x, y]
    d = np.sqrt(((Bt[:, None, :] - A[None, :, :]) ** 2).sum(-1).min(1))
    return np.array([x, y, wrap(th)]), float(np.mean(d[d < max_d])) if (d < max_d).any() else 9.9


def compose(a, b):
    c, s = math.cos(a[2]), math.sin(a[2])
    return np.array([a[0] + c * b[0] - s * b[1], a[1] + s * b[0] + c * b[1], wrap(a[2] + b[2])])


def relative(a, b):
    """b 在 a 的坐标系里的位姿。"""
    c, s = math.cos(a[2]), math.sin(a[2])
    d = b[:2] - a[:2]
    return np.array([c * d[0] + s * d[1], -s * d[0] + c * d[1], wrap(b[2] - a[2])])


def pose_graph(X, edges, iters=10):
    """位姿图优化（高斯—牛顿）：调整所有位姿，让每条边（两个位姿的相对关系）都尽量满足。第一个位姿固定。"""
    X = X.copy()
    n = len(X)
    for _ in range(iters):
        Hm = np.zeros((3 * n, 3 * n))
        b = np.zeros(3 * n)
        for i, j, z, w in edges:
            xi, xj = X[i], X[j]
            c, s = math.cos(xi[2]), math.sin(xi[2])
            d = xj[:2] - xi[:2]
            e = np.array([c * d[0] + s * d[1] - z[0], -s * d[0] + c * d[1] - z[1], wrap(xj[2] - xi[2] - z[2])])
            A = np.array([[-c, -s, -s * d[0] + c * d[1]], [s, -c, -c * d[0] - s * d[1]], [0, 0, -1.0]])
            B = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]])
            Om = np.diag(w)
            I, J = slice(3 * i, 3 * i + 3), slice(3 * j, 3 * j + 3)
            Hm[I, I] += A.T @ Om @ A
            Hm[I, J] += A.T @ Om @ B
            Hm[J, I] += B.T @ Om @ A
            Hm[J, J] += B.T @ Om @ B
            b[I] += A.T @ Om @ e
            b[J] += B.T @ Om @ e
        Hm[:3, :3] += np.eye(3) * 1e6
        dx = np.linalg.solve(Hm, -b)
        X += dx.reshape(-1, 3)
        X[:, 2] = (X[:, 2] + math.pi) % (2 * math.pi) - math.pi
    return X


def loop_scans(every=5, laps=1.0, seed=0):
    """自车右转、右转、右转、右转，绕左下角那个街区一圈；每 every 步（0.1 秒一步）扫一圈，压成二维点（车身系）。"""
    w = World(n_cars=0, seed=seed)
    start = w.roads[0]
    w.ego = RouteCar('ego', start, 2.0, 8.0, ['L'])
    rng = np.random.default_rng(seed + 1)
    poses, scans = [], []
    T_total = 0
    while True:
        w.ego.step(0.1)
        T_total += 1
        if T_total % every == 0:
            ft = ego_tree(w.ego)
            P, ring, hit, boxes = lidar_scan(w, ft, rng)
            Pl = P[(P[:, 2] + LIDAR_H > 0.3) & (P[:, 2] + LIDAR_H < 2.5) & (np.hypot(P[:, 0], P[:, 1]) < 40)]
            pts = Pl[:, :2] + [1.2, 0.0]                 # 激光雷达装在车身前方 1.2 米处
            if len(pts) > 400:
                pts = pts[rng.choice(len(pts), 400, replace=False)]
            poses.append(np.array([w.ego.x, w.ego.y, w.ego.yaw]))
            scans.append(pts)
            if w.ego.hops >= 8 * laps:
                break
    return np.array(poses), scans


def demo():
    poses, scans = loop_scans()
    n = len(poses)
    L = np.sum(np.hypot(*np.diff(poses[:, :2], axis=0).T))
    print('自车左转、左转、左转、左转，绕一个街区一圈，%.0f 米；每 0.5 秒扫一圈激光，一共 %d 圈' % (L, n))
    rng = np.random.default_rng(3)
    odo = [poses[0].copy()]
    wheel = [poses[0].copy()]
    rels, fits = [], []
    for k in range(1, n):
        true_rel = relative(poses[k - 1], poses[k])
        noisy = true_rel * [1.02, 1.0, 1.0] + [0, 0, math.radians(0.4)] + rng.normal(0, [0.05, 0.05, math.radians(0.2)])
        wheel.append(compose(wheel[-1], noisy))
        rel, fit = icp(scans[k - 1], scans[k], init=tuple(noisy))
        rels.append(rel)
        fits.append(fit)
        odo.append(compose(odo[-1], rel))
    odo, wheel = np.array(odo), np.array(wheel)
    e_w = np.hypot(*(wheel[:, :2] - poses[:, :2]).T)
    e_o = np.hypot(*(odo[:, :2] - poses[:, :2]).T)
    print('\n一、相邻两圈之间的相对运动')
    print('  轮速 + 陀螺仪（比例偏 2%%、每步多转 0.4°）：绕一圈回来，位置差 %.1f 米' % e_w[-1])
    print('  扫描匹配 ICP：相邻两圈的平均贴合距离 %.3f 米；绕一圈回来，位置差 %.2f 米、朝向差 %.2f°' % (
        np.mean(fits), e_o[-1], math.degrees(abs(wrap(odo[-1, 2] - poses[-1, 2])))))
    print('  （误差一圈一圈往上累：一段一段的小误差加起来，叫“漂移”）')

    rel_loop, fit_loop = icp(scans[0], scans[-1], init=tuple(relative(odo[0], odo[-1])), max_d=4.0)
    print('\n二、回环：最后一圈和第一圈很像（回到了起点）')
    print('  用 ICP 把最后一圈贴到第一圈上：贴合距离 %.3f 米 → 得到一条“回环边”' % fit_loop)
    wrels = [relative(wheel[k], wheel[k + 1]) for k in range(n - 1)]
    loop = (0, n - 1, rel_loop, (100.0, 100.0, 1000.0))
    g1 = pose_graph(wheel, [(k, k + 1, wrels[k], (10.0, 10.0, 100.0)) for k in range(n - 1)] + [loop])
    e1 = np.hypot(*(g1[:, :2] - poses[:, :2]).T)
    print('  轮速里程计 + 这一条回环边，做位姿图优化：全程平均误差 %.2f 米 → %.2f 米，最大 %.2f 米 → %.2f 米' % (
        e_w.mean(), e1.mean(), e_w.max(), e1.max()))
    edges = [(k, k + 1, rels[k], (100.0, 100.0, 1000.0)) for k in range(n - 1)] + [loop]
    opt = pose_graph(odo, edges)
    e_p = np.hypot(*(opt[:, :2] - poses[:, :2]).T)
    print('  ICP 里程计 + 回环边：终点误差 %.2f 米 → %.2f 米；全程平均 %.2f 米 → %.2f 米（ICP 本来就准，回环只把终点拉回来，中间反而摊上了一点）' % (
        e_o[-1], e_p[-1], e_o.mean(), e_p.mean()))
    bad = pose_graph(odo, edges[:-1] + [(0, n - 1, rel_loop + [6.0, 0, 0], (100.0, 100.0, 1000.0))])
    print('  如果回环边是错的（两个地方长得像、配错了，差 6 米）：ICP 那一组的全程平均误差变成 %.2f 米' % np.hypot(*(bad[:, :2] - poses[:, :2]).T).mean())


#>> 12
# ---------------- 地图：车道图、地图匹配、从车流里长出一张图 ----------------
def lane_index(lanes, step=1.0):
    """把所有车道切成每米一个点，记下每个点属于哪条车道、朝向多少，方便查“离我最近的车道”。"""
    P, L, Hd = [], [], []
    for ln in lanes:
        for s in np.arange(0, ln.length, step):
            x, y, h = ln.pose(s)
            P.append((x, y))
            L.append(ln.id)
            Hd.append(h)
    return np.array(P), np.array(L), np.array(Hd)


def nearest_lane(P, L, Hd, xy, heading=None, w_head=4.0):
    d = np.hypot(P[:, 0] - xy[0], P[:, 1] - xy[1])
    if heading is not None:
        d = d + w_head * np.abs(np.sin((Hd - heading) / 2))
    k = int(np.argmin(d))
    return int(L[k])


def hmm_match(lanes, P, L, Hd, obs, sigma=4.0, heads=None, w_head=4.0):
    """隐马尔可夫地图匹配：每个时刻的候选车道是附近的车道；相邻两个时刻，只能留在原车道或走到接着的车道。
    用维特比算法找出整条最可能的车道序列。"""
    nxt = {ln.id: {ln.id} | {n.id for n in ln.nexts} | {m.id for n in ln.nexts for m in n.nexts} for ln in lanes}
    cands, scores = [], []
    cand_r = 3 * sigma + 3
    for t, xy in enumerate(obs):
        d = np.hypot(P[:, 0] - xy[0], P[:, 1] - xy[1])
        if heads is not None:                          # 朝向也是观测：用卫星定位的速度方向就能估
            d = d + w_head * sigma * np.abs(np.sin((Hd - heads[t]) / 2))
        best = {}
        for k in np.where(d < cand_r)[0]:
            lid = int(L[k])
            if lid not in best or d[k] < best[lid]:
                best[lid] = d[k]
        if not best:
            best = {int(L[np.argmin(d)]): float(d.min())}
        cands.append(list(best))
        scores.append(np.array([-(best[c] / sigma) ** 2 / 2 for c in best]))
    V, back = scores[0].copy(), []
    for t in range(1, len(obs)):
        nv = np.full(len(cands[t]), -np.inf)
        bk = np.zeros(len(cands[t]), int)
        for j, c in enumerate(cands[t]):
            for i, p in enumerate(cands[t - 1]):
                tr = 0.0 if c == p else (-1.0 if c in nxt[p] else -np.inf)
                if V[i] + tr > nv[j]:
                    nv[j], bk[j] = V[i] + tr, i
        V = nv + scores[t]
        back.append(bk)
    j = int(np.argmax(V))
    path = [cands[-1][j]]
    for t in range(len(obs) - 1, 0, -1):
        j = back[t - 1][j]
        path.append(cands[t - 1][j])
    return path[::-1]


def demo():
    w = World(n_cars=0, seed=0)
    lanes = w.lanes
    P, L, Hd = lane_index(lanes)
    print('车道图：%d 条车道、%d 个“下一条”连接；每米一个点，一共 %d 个点' % (len(lanes), sum(len(l.nexts) for l in lanes), len(P)))
    tr = ego_drive(T=120.0, dt=0.1, seed=4)
    lane_true = []
    w2 = World(n_cars=0, seed=4)
    car = w2.ego
    for k in range(len(tr)):
        car.v = 8.5 + 2.5 * math.sin(2 * math.pi * (k * 0.1) / 37.0)
        car.step(0.1)
        lane_true.append(car.lane.id)
    rng = np.random.default_rng(2)
    print('\n一、地图匹配：自车开 120 秒，每秒一个卫星定位读数，我在哪条车道上？')
    print('  定位误差   最近的车道   最近 + 朝向   隐马尔可夫   隐马尔可夫 + 朝向')
    for sigma in (1.0, 3.0, 6.0):
        idx = np.arange(9, len(tr), 10)
        obs = tr[idx, 1:3] + rng.normal(0, sigma, (len(idx), 2))
        truth = [lane_true[k] for k in idx]
        hd = tr[idx, 3]
        a = np.mean([nearest_lane(P, L, Hd, o) == t for o, t in zip(obs, truth)])
        b = np.mean([nearest_lane(P, L, Hd, o, h) == t for o, h, t in zip(obs, hd, truth)])
        c = np.mean([p == t for p, t in zip(hmm_match(lanes, P, L, Hd, obs, sigma=max(sigma, 1.0)), truth)])
        e = np.mean([p == t for p, t in zip(hmm_match(lanes, P, L, Hd, obs, sigma=max(sigma, 1.0), heads=hd), truth)])
        print('  %4.1f 米     %5.1f%%       %5.1f%%       %5.1f%%        %5.1f%%' % (sigma, 100 * a, 100 * b, 100 * c, 100 * e))
    print('  （两个方向的车道只隔 3.5 米：只看距离，一半时间会配到对面车道上）')

    print('\n二、没有地图，能不能从别的车走过的地方“长”出一张图？')
    wc = World(n_cars=20, seed=7)
    res = 0.5
    n = int(144 / res)
    cnt = np.zeros((n, n), int)
    rng = np.random.default_rng(7)
    for k in range(3000):
        wc.step(0.1)
        if True:
            for c in wc.cars:
                x, y = c.x + rng.normal(0, 0.3), c.y + rng.normal(0, 0.3)
                i, j = int((x + 12) / res), int((y + 12) / res)
                if 0 <= i < n and 0 <= j < n:
                    cnt[i, j] += 1
    xs = -12 + (np.arange(n) + .5) * res
    X, Y = np.meshgrid(xs, xs, indexing='ij')
    road = np.zeros((n, n), bool)
    for ln in lanes:
        for x, y in ln.pts:
            road |= np.hypot(X - x, Y - y) < LANE_W / 2
    for th in (1, 3, 10):
        m = cnt >= th
        prec = (m & road).sum() / max(m.sum(), 1)
        rec = (m & road).sum() / road.sum()
        print('  5 分钟车流，一格被车经过 ≥ %2d 次就算“能开”：精确率 %.2f，召回率 %.2f' % (th, prec, rec))
    seen = np.array([ln.id for ln in lanes if any(cnt[min(n - 1, int((x + 12) / res)), min(n - 1, int((y + 12) / res))] >= 3 for x, y in ln.pts[::3])])
    print('  有车走过（至少 3 次）的车道 %d / %d 条；召回率上不去，是因为车的中心只压在车道中间那一条上' % (len(seen), len(lanes)))


#>> 13
# ---------------- 轨迹预测：别人接下来三秒去哪 ----------------
HIST, FUT, PDT = 10, 30, 0.1          # 看过去 1 秒，预测未来 3 秒，每 0.1 秒一个点


def pred_dataset(seed=11, T=240.0, n_cars=20, every=1.0, speed=(5, 10)):
    """让车流跑 T 秒，每隔 every 秒、对每辆车切一个样本：过去 1 秒的轨迹、未来 3 秒的真轨迹、当时在哪条车道、走了多远。"""
    w = World(n_cars=n_cars, seed=seed)
    rng = np.random.default_rng(seed)
    for c in w.cars:
        c.v = float(rng.uniform(*speed))
    logs = {c.id: [] for c in w.cars}
    lane_log = {c.id: [] for c in w.cars}
    steps = int(T / PDT)
    for k in range(steps):
        w.step(PDT)
        for c in w.cars:
            logs[c.id].append((c.x, c.y, c.yaw))
            lane_log[c.id].append((c.lane, c.s, c.v))
    samples = []
    stride = int(every / PDT)
    for cid, tr in logs.items():
        tr = np.array(tr)
        for k in range(HIST, steps - FUT, stride):
            ln, s, v = lane_log[cid][k - 1]
            samples.append(dict(hist=tr[k - HIST:k, :2], fut=tr[k:k + FUT, :2], yaw=tr[k - 1, 2], lane=ln, s=s, v=v,
                                junc=ln.kind == 'turn' or ln.length - s < v * 3.0))
    return samples


def noisy_hist(S, sigma=0.15, seed=0):
    rng = np.random.default_rng(seed)
    for d in S:
        d['obs'] = d['hist'] + rng.normal(0, sigma, d['hist'].shape)
    return S


def est_state(h):
    """从观测到的过去 1 秒，估当前位置、速度、朝向、角速度（用最小二乘拟合直线和朝向变化）。"""
    t = np.arange(len(h)) * PDT
    A = np.column_stack([np.ones_like(t), t - t[-1]])
    cx = np.linalg.lstsq(A, h[:, 0], rcond=None)[0]
    cy = np.linalg.lstsq(A, h[:, 1], rcond=None)[0]
    v = math.hypot(cx[1], cy[1])
    yaw = math.atan2(cy[1], cx[1])
    a1 = math.atan2(h[4, 1] - h[0, 1], h[4, 0] - h[0, 0])
    a2 = math.atan2(h[-1, 1] - h[-5, 1], h[-1, 0] - h[-5, 0])
    wr = wrap(a2 - a1) / (5 * PDT)
    return np.array([cx[0], cy[0]]), v, yaw, wr


def pred_cv(d):
    p, v, yaw, _ = est_state(d['obs'])
    t = (np.arange(FUT) + 1)[:, None] * PDT
    return [p + t * v * np.array([math.cos(yaw), math.sin(yaw)])]


def pred_ctrv(d):
    p, v, yaw, wr = est_state(d['obs'])
    out, x, y, th = [], p[0], p[1], yaw
    for _ in range(FUT):
        th += wr * PDT
        x += v * math.cos(th) * PDT
        y += v * math.sin(th) * PDT
        out.append((x, y))
    return [np.array(out)]


def lane_paths(ln, s, dist):
    """从车道 ln 的 s 处往前走 dist 米，所有可能的走法（遇到路口就分叉）。返回 [(车道序列, 每米的点)]。"""
    out = []

    def go(ln, s, left, seq):
        if ln.length - s >= left or not ln.nexts:
            out.append(seq + [(ln, s, s + left)])
            return
        for n in ln.nexts:
            go(n, 0.0, left - (ln.length - s), seq + [(ln, s, ln.length)])
    go(ln, s, dist, [])
    return out


def pred_lane(d, K=3):
    """沿车道走：把车投到最近的车道上，按现在的速度沿车道往前走；路口有几条路就给几种可能。"""
    p, v, yaw, _ = est_state(d['obs'])
    ln = d['lane_est']
    s0 = d['s_est']
    modes = []
    for seq in lane_paths(ln, s0, v * FUT * PDT + 1):
        pts = []
        for l, a, b in seq:
            for s in np.arange(a, b, 0.25):
                pts.append(l.pose(s)[:2])
        pts = np.array(pts)
        seg = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        want = (np.arange(FUT) + 1) * PDT * v
        modes.append(np.column_stack([np.interp(want, seg, pts[:, 0]), np.interp(want, seg, pts[:, 1])]))
    return modes[:K]


def attach_lane(S, lanes):
    """预测时不许偷看真车道：用观测到的最后一个位置和朝向，找最近的车道和在上面的位置。"""
    P, L, Hd = lane_index(lanes, step=0.5)
    byid = {l.id: l for l in lanes}
    for d in S:
        p, v, yaw, _ = est_state(d['obs'])
        dd = np.hypot(P[:, 0] - p[0], P[:, 1] - p[1]) + 4.0 * np.abs(np.sin((Hd - yaw) / 2))
        k = int(np.argmin(dd))
        ln = byid[int(L[k])]
        ss = np.arange(0, ln.length, 0.5)
        pts = np.array([ln.pose(s)[:2] for s in ss])
        d['lane_est'] = ln
        d['s_est'] = float(ss[np.argmin(np.hypot(*(pts - p).T))])
    return S


def metrics(S, fn, K=1):
    ade, fde, mina, minf, miss = [], [], [], [], []
    for d in S:
        modes = fn(d)
        errs = [np.hypot(*(m - d['fut']).T) for m in modes]
        ade.append(errs[0].mean())
        fde.append(errs[0][-1])
        best = min(errs[:K], key=lambda e: e[-1])
        mina.append(min(e.mean() for e in errs[:K]))
        minf.append(best[-1])
        miss.append(best[-1] > 2.0)
    return np.mean(ade), np.mean(fde), np.mean(mina), np.mean(minf), np.mean(miss)


def demo():
    S = noisy_hist(pred_dataset())
    lanes = World(n_cars=0).lanes
    S = attach_lane(S, lanes)
    J = [d for d in S if d['junc']]
    St = [d for d in S if not d['junc']]
    print('样本 %d 个（每辆车每秒一个）：其中三秒内会进路口的 %d 个；观测到的过去 1 秒带 0.15 米的噪声' % (len(S), len(J)))
    print('\n  预测方法          全部 ADE   全部 FDE   直路 FDE   路口 FDE   路口 minFDE@3   路口错失率@3')
    for name, fn in (('匀速直线', pred_cv), ('匀速转弯 CTRV', pred_ctrv), ('沿车道（一种）', lambda d: pred_lane(d, 1)), ('沿车道（三种）', pred_lane)):
        a, f, _, _, _ = metrics(S, fn)
        _, fs, _, _, _ = metrics(St, fn)
        _, fj, _, mfj, mrj = metrics(J, fn, K=3)
        print('  %-14s  %6.2f 米  %6.2f 米  %6.2f 米  %6.2f 米   %8.2f 米     %5.1f%%' % (name, a, f, fs, fj, mfj, 100 * mrj))
    print('  （ADE：未来 30 个点的平均误差；FDE：第 3 秒那一点的误差；minFDE@3：给三种可能，取最好的那种；错失率：最好的那种也差 2 米以上）')


#>> 14
# ---------------- 学出来的预测：好在哪、坏在哪 ----------------
def agent_frame(d, lanefeat=False):
    """以车自己为原点、车头朝 x 轴：历史和未来都换到这个坐标系，网络就不用学“小镇的哪一块”。
    lanefeat=True 时，再把“沿车道走”的那条轨迹也放进输入：等于把地图告诉网络。"""
    p, v, yaw, _ = est_state(d['obs'])
    c, s = math.cos(yaw), math.sin(yaw)
    R = np.array([[c, s], [-s, c]])
    h = (d['obs'] - p) @ R.T
    f = (d['fut'] - p) @ R.T
    left = d['lane_est'].length - d['s_est']
    x = np.concatenate([h.ravel(), [v, min(left, 40.0) / 10.0, float(d['lane_est'].kind == 'turn')]])
    if lanefeat:
        x = np.concatenate([x, ((pred_lane(d, 1)[0] - p) @ R.T).ravel()])
    return x, f.ravel(), p, R


class Reg:
    """两层的回归网络：输入特征，输出未来 30 个点的 (x, y)。用均方误差训练，Adam。"""

    def __init__(self, n_in, n_out, hid=64, seed=0):
        r = np.random.default_rng(seed)
        self.W1 = r.normal(0, math.sqrt(2 / n_in), (n_in, hid))
        self.b1 = np.zeros(hid)
        self.W2 = r.normal(0, math.sqrt(1 / hid), (hid, n_out))
        self.b2 = np.zeros(n_out)
        self.ps = [self.W1, self.b1, self.W2, self.b2]
        self.m = [np.zeros_like(p) for p in self.ps]
        self.v = [np.zeros_like(p) for p in self.ps]
        self.t = 0

    def forward(self, X):
        self.X = X
        self.h = np.maximum(X @ self.W1 + self.b1, 0)
        return self.h @ self.W2 + self.b2

    def step(self, X, Y, lr=1e-3):
        out = self.forward(X)
        g = 2 * (out - Y) / len(X)
        gW2, gb2 = self.h.T @ g, g.sum(0)
        gh = g @ self.W2.T * (self.h > 0)
        gW1, gb1 = X.T @ gh, gh.sum(0)
        self.t += 1
        for p, gr, m, v in zip(self.ps, [gW1, gb1, gW2, gb2], self.m, self.v):
            m *= 0.9
            m += 0.1 * gr
            v *= 0.999
            v += 0.001 * gr * gr
            p -= lr * (m / (1 - 0.9 ** self.t)) / (np.sqrt(v / (1 - 0.999 ** self.t)) + 1e-8)
        return float(np.mean((out - Y) ** 2))


def fit_models(Str, Sva, epochs=60, seed=0, lanefeat=False):
    Xtr = np.array([agent_frame(d, lanefeat)[0] for d in Str])
    Ytr = np.array([agent_frame(d, lanefeat)[1] for d in Str])
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    A = np.column_stack([(Xtr - mu) / sd, np.ones(len(Xtr))])
    Wlin = np.linalg.solve(A.T @ A + 1.0 * np.eye(A.shape[1]), A.T @ Ytr)
    net = Reg(Xtr.shape[1], Ytr.shape[1], seed=seed)
    rng = np.random.default_rng(seed)
    Xn = (Xtr - mu) / sd
    best, bw = 1e9, None
    for ep in range(epochs):
        idx = rng.permutation(len(Xn))
        for b in range(0, len(idx), 64):
            j = idx[b:b + 64]
            net.step(Xn[j], Ytr[j])
        if ep % 5 == 4:
            e = metrics(Sva, lambda d: pred_learned(d, net, mu, sd, lanefeat))[1]
            if e < best:
                best, bw = e, [p.copy() for p in net.ps]
    for p, q in zip(net.ps, bw):
        p[...] = q
    return Wlin, net, mu, sd


def pred_linear(d, W, mu, sd):
    x, _, p, R = agent_frame(d)
    y = np.append((x - mu) / sd, 1.0) @ W
    return [y.reshape(-1, 2) @ R + p]


def pred_learned(d, net, mu, sd, lanefeat=False):
    x, _, p, R = agent_frame(d, lanefeat)
    y = net.forward(((x - mu) / sd)[None])[0]
    return [y.reshape(-1, 2) @ R + p]


def demo():
    lanes = World(n_cars=0).lanes
    Str = attach_lane(noisy_hist(pred_dataset(seed=11, T=600.0), seed=1), lanes)
    Sva = attach_lane(noisy_hist(pred_dataset(seed=12, T=200.0), seed=2), lanes)
    Ste = attach_lane(noisy_hist(pred_dataset(seed=13, T=240.0), seed=3), lanes)
    print('训练 %d 个样本、验证 %d 个、测试 %d 个（三份用不同的随机种子造，车速 5—10 米/秒）' % (len(Str), len(Sva), len(Ste)))
    W, net, mu, sd = fit_models(Str, Sva)
    _, net2, mu2, sd2 = fit_models(Str, Sva, lanefeat=True)
    J = [d for d in Ste if d['junc']]
    St = [d for d in Ste if not d['junc']]
    rows = (('匀速直线', pred_cv), ('沿车道（一种）', lambda d: pred_lane(d, 1)),
            ('线性回归', lambda d: pred_linear(d, W, mu, sd)), ('小网络', lambda d: pred_learned(d, net, mu, sd)),
            ('小网络 + 车道', lambda d: pred_learned(d, net2, mu2, sd2, True)))
    print('\n一、测试集（和训练集同一个“世界”）')
    print('  方法            全部 ADE   直路 FDE   路口 FDE')
    for name, fn in rows:
        print('  %-12s  %6.2f 米  %6.2f 米  %6.2f 米' % (name, metrics(Ste, fn)[0], metrics(St, fn)[1], metrics(J, fn)[1]))
    d = [e for e in J if e['lane_est'].kind == 'road' and len(pred_lane(e, 3)) == 3 and e['lane_est'].length - e['s_est'] < 8][0]
    modes = pred_lane(d, 3)
    nn = pred_learned(d, net, mu, sd)[0]
    mid = np.mean([m[-1] for m in modes], axis=0)
    print('\n二、一个路口前的样本：三条路（直行、左转、右转）的第 3 秒终点，和小网络给的终点')
    for m, nm in zip(modes, ('可能一', '可能二', '可能三')):
        print('  %s：(%.1f, %.1f)' % (nm, m[-1, 0], m[-1, 1]))
    print('  小网络：(%.1f, %.1f)；三个终点的平均：(%.1f, %.1f)；真的走了：(%.1f, %.1f)' % (nn[-1, 0], nn[-1, 1], mid[0], mid[1], d['fut'][-1, 0], d['fut'][-1, 1]))
    print('  在路口它学会了“取平均”：均方误差最小的答案，是几条路中间那块没有路的地方')

    Sfast = attach_lane(noisy_hist(pred_dataset(seed=14, T=240.0, speed=(2, 4)), seed=4), lanes)
    Sf = [d for d in Sfast if not d['junc']]
    print('\n三、换一个世界：堵车了，车速 2—4 米/秒（训练时没见过这么慢的）。只看直路')
    print('  方法            直路 FDE（原来的世界）   直路 FDE（堵车的世界）')
    for name, fn in rows:
        print('  %-12s       %6.2f 米              %6.2f 米' % (name, metrics(St, fn)[1], metrics(Sf, fn)[1]))
    print('  离线测试集上分数好，不等于换个地方、换个车速还好：这就是“分布偏移”')


#>> 15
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


#>> 16
# ---------------- 运动规划：格子上的 A*、混合 A*、Frenet 坐标里的采样 ----------------
WHEELBASE = 2.7                    # 轴距
MAX_STEER = math.radians(35)       # 最大前轮转角：最小转弯半径 ≈ 2.7 / tan 35° ≈ 3.9 米


def parking_lot(res=0.25):
    """一个 40×24 米的停车场：上下两排停着的车，中间是通道；右下角留一个空车位。返回占用栅格。"""
    W, H = 40.0, 24.0
    g = np.zeros((int(H / res), int(W / res)), bool)

    def box(x0, y0, x1, y1):
        g[int(y0 / res):int(math.ceil(y1 / res)), int(x0 / res):int(math.ceil(x1 / res))] = True
    box(0, 0, W, 0.5); box(0, H - 0.5, W, H); box(0, 0, 0.5, H); box(W - 0.5, 0, W, H)
    for k in range(13):                            # 下面一排车位，每个 2.8 米宽、车身 4.6 米
        x = 2.0 + k * 2.8
        if k != 10:
            box(x + 0.4, 0.5, x + 2.4, 5.1)
    for k in range(13):                            # 上面一排
        box(2.0 + k * 2.8 + 0.4, H - 5.1, 2.0 + k * 2.8 + 2.4, H - 0.5)
    box(14, 10.5, 26, 13.5)                        # 中间一个花坛
    return g, res


def occupied(g, res, x, y):
    i, j = int(y / res), int(x / res)
    return not (0 <= i < g.shape[0] and 0 <= j < g.shape[1]) or bool(g[i, j])


def car_free(g, res, x, y, yaw):
    """车身用三个半径 1.1 米的圆近似：圆心在后轴、车身中部、前部。每个圆检查圆心和周围 8 个点。"""
    c, s = math.cos(yaw), math.sin(yaw)
    for f in (-0.2, 1.35, 2.9):
        cx, cy = x + f * c, y + f * s
        for a in range(0, 360, 45):
            if occupied(g, res, cx + 1.0 * math.cos(math.radians(a)), cy + 1.0 * math.sin(math.radians(a))):
                return False
        if occupied(g, res, cx, cy):
            return False
    return True


def grid_astar(g, res, start, goal, cell=0.5):
    """普通的 8 邻接 A*：把车当成一个点，只看位置不看朝向。返回路径点和展开的节点数。"""
    step = int(round(cell / res))
    G = g[::step, ::step]
    sx, sy, gx, gy = int(start[0] / cell), int(start[1] / cell), int(goal[0] / cell), int(goal[1] / cell)
    pq, came, cost, n = [(0.0, (sx, sy))], {}, {(sx, sy): 0.0}, 0
    while pq:
        _, u = heapq.heappop(pq)
        n += 1
        if u == (gx, gy):
            break
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == dy == 0:
                    continue
                v = (u[0] + dx, u[1] + dy)
                if not (0 <= v[1] < G.shape[0] and 0 <= v[0] < G.shape[1]) or G[v[1], v[0]]:
                    continue
                nc = cost[u] + math.hypot(dx, dy)
                if nc < cost.get(v, math.inf):
                    cost[v], came[v] = nc, u
                    heapq.heappush(pq, (nc + math.hypot(v[0] - gx, v[1] - gy), v))
    path, u = [], (gx, gy)
    while u in came or u == (sx, sy):
        path.append(((u[0] + .5) * cell, (u[1] + .5) * cell))
        if u == (sx, sy):
            break
        u = came[u]
    return path[::-1], n


def holo_dist(g, res, goal, cell=0.5):
    """从终点往外做一次迪杰斯特拉，得到每个格子到终点的“绕开障碍的距离”，当作混合 A* 的启发函数。"""
    step = int(round(cell / res))
    G = g[::step, ::step]
    D = np.full(G.shape, np.inf)
    gx, gy = int(goal[0] / cell), int(goal[1] / cell)
    D[gy, gx] = 0.0
    pq = [(0.0, gx, gy)]
    while pq:
        d, x, y = heapq.heappop(pq)
        if d > D[y, x]:
            continue
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                X, Y = x + dx, y + dy
                if (dx or dy) and 0 <= Y < G.shape[0] and 0 <= X < G.shape[1] and not G[Y, X]:
                    nd = d + math.hypot(dx, dy) * cell
                    if nd < D[Y, X]:
                        D[Y, X] = nd
                        heapq.heappush(pq, (nd, X, Y))
    return D, cell


def hybrid_astar(g, res, start, goal, use_holo=True, step=1.5, rev_cost=2.0, switch_cost=5.0, max_n=60000):
    """混合 A*：状态是连续的 (x, y, 朝向)，但按 (1 米, 1 米, 10°) 的格子去重。
    每一步往前或往后开一段 1.5 米的圆弧，转角取五档。终点允许 0.7 米、10° 的误差。"""
    D, dc = holo_dist(g, res, goal) if use_holo else (None, None)

    def h(x, y):
        e = math.hypot(x - goal[0], y - goal[1])
        if D is None:
            return e
        i, j = int(y / dc), int(x / dc)
        hd = D[i, j] if (0 <= i < D.shape[0] and 0 <= j < D.shape[1]) else math.inf
        return max(e, hd if hd < math.inf else e)

    key = lambda x, y, th: (int(x), int(y), int(round(math.degrees(wrap(th)) / 10)) % 36)
    steers = [-MAX_STEER, -MAX_STEER / 2, 0.0, MAX_STEER / 2, MAX_STEER]
    s0 = (start[0], start[1], start[2], 1)
    pq, best, came, n = [(h(*start[:2]), 0.0, s0)], {key(*start): 0.0}, {s0: None}, 0
    goal_state = None
    while pq and n < max_n:
        f, gc, st = heapq.heappop(pq)
        n += 1
        x, y, th, d0 = st
        if math.hypot(x - goal[0], y - goal[1]) < 0.7 and abs(wrap(th - goal[2])) < math.radians(10):
            goal_state = st
            break
        for d in (1, -1):
            for dl in steers:
                X, Y, TH, ok = x, y, th, True
                for _ in range(3):                    # 一段弧分三小步检查碰撞
                    X += d * step / 3 * math.cos(TH)
                    Y += d * step / 3 * math.sin(TH)
                    TH = wrap(TH + d * step / 3 * math.tan(dl) / WHEELBASE)
                    if not car_free(g, res, X, Y, TH):
                        ok = False
                        break
                if not ok:
                    continue
                c = gc + step * (1 if d > 0 else rev_cost) + (switch_cost if d != d0 else 0.0) + 0.3 * abs(dl)
                k = key(X, Y, TH)
                if c < best.get(k, math.inf):
                    best[k] = c
                    ns = (X, Y, TH, d)
                    came[ns] = st
                    heapq.heappush(pq, (c + h(X, Y), c, ns))
    if goal_state is None:
        return None, n
    path, u = [], goal_state
    while u is not None:
        path.append(u)
        u = came[u]
    return path[::-1], n


def hybrid_stats(Ph, step=1.5):
    """混合 A* 路径的长度和最小转弯半径：只在同一个挡位的相邻两段之间算朝向变化，换挡的那一下不算。"""
    L = step * (len(Ph) - 1)
    k = [abs(wrap(b[2] - a[2])) / step for a, b in zip(Ph[1:], Ph[2:]) if a[3] == b[3]]
    k += [abs(wrap(Ph[1][2] - Ph[0][2])) / step]
    return L, max(k)


def path_stats(P):
    P = np.asarray([(p[0], p[1]) for p in P])
    L = float(np.sum(np.hypot(*np.diff(P, axis=0).T)))
    hd = np.arctan2(*np.diff(P, axis=0).T[::-1])
    ds = np.hypot(*np.diff(P, axis=0).T)[1:]
    kappa = np.abs([wrap(a) for a in np.diff(hd)]) / np.maximum(ds, 1e-6)
    return L, float(kappa.max()) if len(kappa) else 0.0


# ---- Frenet 坐标里的采样规划 ----
def quintic(x0, v0, a0, x1, v1, a1, T):
    """五次多项式：0 时刻位置、速度、加速度是 (x0, v0, a0)，T 时刻是 (x1, v1, a1)。返回系数（从常数项起）。"""
    A = np.array([[T ** 3, T ** 4, T ** 5], [3 * T ** 2, 4 * T ** 3, 5 * T ** 4], [6 * T, 12 * T ** 2, 20 * T ** 3]])
    b = np.array([x1 - (x0 + v0 * T + a0 * T * T / 2), v1 - (v0 + a0 * T), a1 - a0])
    c3, c4, c5 = np.linalg.solve(A, b)
    return np.array([x0, v0, a0 / 2, c3, c4, c5])


def quartic(x0, v0, a0, v1, a1, T):
    """四次多项式：只规定终点的速度和加速度，不规定终点位置（速度保持类的纵向规划）。"""
    A = np.array([[3 * T ** 2, 4 * T ** 3], [6 * T, 12 * T ** 2]])
    b = np.array([v1 - (v0 + a0 * T), a1 - a0])
    c3, c4 = np.linalg.solve(A, b)
    return np.array([x0, v0, a0 / 2, c3, c4, 0.0])


def poly_eval(c, t, der=0):
    c = np.asarray(c, float)
    for _ in range(der):
        c = c[1:] * np.arange(1, len(c))
    return sum(ci * t ** i for i, ci in enumerate(c))


def frenet_plan(ego, obstacles, v_want=12.0, dt=0.1, horizon=5.0):
    """直路上的采样规划。ego = (s, v, a, d, d', d'')；obstacles 是 [(s, d, v)]，按匀速往前推。
    终点横向位置取 {0, 1.75, 3.5} 米，时长取 {2, 3, 4, 5} 秒，终点速度取 {0, 4, 8, 12} 米/秒。
    返回所有候选（带被淘汰的原因）和代价最小的那条。"""
    s0, v0, a0, d0, dd0, ddd0 = ego
    out = []
    for dT in (0.0, 1.75, 3.5):
        for T in (2.0, 3.0, 4.0, 5.0):
            for vT in (0.0, 4.0, 8.0, 12.0):
                lat = quintic(d0, dd0, ddd0, dT, 0.0, 0.0, T)
                lon = quartic(s0, v0, a0, vT, 0.0, T)
                t = np.arange(0, T + 1e-9, dt)
                d = poly_eval(lat, t); s = poly_eval(lon, t)
                v = poly_eval(lon, t, 1); a = poly_eval(lon, t, 2)
                jl = poly_eval(lat, t, 3); js = poly_eval(lon, t, 3)
                # 碰撞要看同样长的一段时间（5 秒）：T 以后按终点速度、终点车道接着开
                te = np.arange(T + dt, horizon + 1e-9, dt)
                se = s[-1] + vT * (te - T)
                tc, sc, dc = np.concatenate([t, te]), np.concatenate([s, se]), np.concatenate([d, np.full(len(te), dT)])
                why = None
                if v.min() < -0.1:
                    why = '倒车'
                elif np.abs(a).max() > 4.0:
                    why = '加速度太大'
                elif abs(dT - 1.75) < 1e-6:
                    why = '停在两条车道中间'
                else:
                    for so, do, vo in obstacles:
                        sx = so + vo * tc
                        if np.any((np.abs(sc - sx) < Car.L + 1.0) & (np.abs(dc - do) < Car.W + 0.4)):
                            why = '会撞'
                            break
                cost = 0.1 * float(np.sum(jl ** 2 + js ** 2) * dt) + 2.0 / T + 1.0 * dT ** 2 / 3.5 + 1.5 * (v_want - vT) ** 2 / 12
                out.append(dict(dT=dT, T=T, vT=vT, cost=cost, why=why, s=s, d=d))
    ok = [c for c in out if c['why'] is None]
    return out, (min(ok, key=lambda c: c['cost']) if ok else None)


def demo():
    g, res = parking_lot()
    start, goal = (4.0, 9.0, 0.0), (31.6, 2.6, math.pi / 2)
    print('一、停车场 40×24 米，从左边开进右下角的空车位，倒车入位（停好时车头朝外）')
    P, n = grid_astar(g, res, start[:2], goal[:2])
    L, k = path_stats(P)
    print('  格子 A*（车当成一个点）：展开 %d 个格子，路径 %.1f 米，最急处每米转 %.2f 弧度（半径 %.1f 米）' % (n, L, k, 1 / k))
    print('  可是车的最小转弯半径约 %.1f 米：这条路车开不出来，而且它没管车有多宽' % (WHEELBASE / math.tan(MAX_STEER)))
    for title, uh in (('混合 A*，启发函数只用直线距离：', False), ('混合 A*，启发函数用“绕开障碍的距离”：', True)):
        Ph, n = hybrid_astar(g, res, start, goal, use_holo=uh)
        if Ph is None:
            print('  %s展开 %d 个节点，没找到' % (title, n))
            continue
        L, k = hybrid_stats(Ph)
        sw = sum(1 for a, b in zip(Ph[1:], Ph[2:]) if a[3] != b[3])
        rv = sum(1 for p in Ph[1:] if p[3] < 0)
        print('  %s展开 %d 个节点，%d 段弧、其中倒车 %d 段，换挡 %d 次，路径 %.1f 米，最急处半径 %.1f 米' % (title, n, len(Ph) - 1, rv, sw, L, 1 / max(k, 1e-6)))
    with open(outpath('hybrid_path.csv'), 'w') as f:
        f.write('x,y,yaw,dir\n')
        for p in Ph:
            f.write('%.2f,%.2f,%.3f,%d\n' % p)
    print('  路径写到 out/hybrid_path.csv')

    print('\n二、直路上超一辆停着的车：自车 s = 0、12 米/秒、在右车道（d = 0）；40 米外右车道停着一辆车')
    for title, obs in (('左车道（d = 3.5）没车：', [(40.0, 0.0, 0.0)]),
                       ('左车道有一辆车从后面 15 米处以 16 米/秒超上来：', [(40.0, 0.0, 0.0), (-15.0, 3.5, 16.0)])):
        allc, best = frenet_plan((0.0, 12.0, 0.0, 0.0, 0.0, 0.0), obs)
        why = {}
        for c in allc:
            why[c['why'] or '可行'] = why.get(c['why'] or '可行', 0) + 1
        print(' ', title, '候选 %d 条：' % len(allc) + '，'.join('%s %d' % kv for kv in why.items()))
        if best:
            print('    选中：终点横向 %.2f 米、用 %.0f 秒、终点速度 %.0f 米/秒，代价 %.2f' % (best['dT'], best['T'], best['vT'], best['cost']))


#>> 17
# ---------------- 优化和速度规划：把路径抹平、按弯道限速、S-T 图上的动态规划 ----------------
def smooth_matrix(n, w_s, w_r):
    """代价 = w_s·Σ|p[i-1] − 2p[i] + p[i+1]|² + w_r·Σ|p[i] − r[i]|²，两端固定。
    对每个坐标这是一个二次函数，最小值满足线性方程 A p = w_r·r（再加上两端的约束）。返回 A。"""
    D = np.zeros((n - 2, n))
    for i in range(n - 2):
        D[i, i:i + 3] = (1, -2, 1)
    return w_s * D.T @ D + w_r * np.eye(n)


def smooth_path(R, w_s=10.0, w_r=1.0):
    """最小二乘一步解出平滑后的路径（两端不动）。"""
    R = np.asarray(R, float)
    n = len(R)
    A = smooth_matrix(n, w_s, w_r)
    P = R.copy()
    inner = slice(1, n - 1)
    for k in range(2):
        b = w_r * R[:, k] - A[:, 0] * R[0, k] - A[:, -1] * R[-1, k]
        P[inner, k] = np.linalg.solve(A[inner, inner], b[inner])
    return P


def smooth_gd(R, w_s=10.0, w_r=1.0, lr=None, tol=1e-3, max_it=200000):
    """同一个代价，用梯度下降一步一步走。学习率取能保证收敛的最大值 1 / (最大特征值)。返回路径和走了多少步。"""
    R = np.asarray(R, float)
    n = len(R)
    A = smooth_matrix(n, w_s, w_r)
    Ai = A[1:-1, 1:-1]
    lr = lr or 1.0 / np.linalg.eigvalsh(Ai).max()
    target = smooth_path(R, w_s, w_r)
    P = R.copy()
    for it in range(1, max_it + 1):
        grad = A @ P - w_r * R
        P[1:-1] -= lr * grad[1:-1]
        if np.abs(P - target).max() < tol:
            return P, it, float(np.linalg.cond(Ai))
    return P, max_it, float(np.linalg.cond(Ai))


def curvature(P):
    P = np.asarray(P, float)
    d1 = np.gradient(P, axis=0)
    d2 = np.gradient(d1, axis=0)
    return np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum(np.hypot(d1[:, 0], d1[:, 1]) ** 3, 1e-9)


def resample(P, step=0.5):
    P = np.asarray(P, float)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    u = np.arange(0, s[-1] + 1e-9, step)
    return np.stack([np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])], 1)


def st_dp(blocked, v_want=12.0, v_max=15.0, dt=0.5, T=8.0, ds=1.0, S=110.0, v0=12.0, w_v=1.0, w_a=4.0, a_lim=4.0):
    """S-T 图上的动态规划：横轴时间（每 0.5 秒一列），纵轴沿路线的距离（每 1 米一格）。
    blocked(t, s) 为真表示那一刻那个位置被别人占着（再加上安全距离）。
    每一列的每一格记住“最便宜的来路”；从上一格到这一格的速度 = 距离 / 0.5 秒，加速度用上一格记下的速度算
    （这是一个近似，不完全精确，但很常用）。代价 = w_v·(速度 − 想开的速度)² + w_a·加速度²。"""
    nt, ns = int(round(T / dt)) + 1, int(round(S / ds)) + 1
    INF = math.inf
    cost = np.full((nt, ns), INF)
    vel = np.zeros((nt, ns))
    par = np.full((nt, ns), -1, int)
    cost[0, 0], vel[0, 0] = 0.0, v0
    for i in range(1, nt):
        t = i * dt
        for j in range(ns):
            if blocked(t, j * ds):
                continue
            best, bv, bp = INF, 0.0, -1
            lo = max(0, j - int(v_max * dt / ds))
            for k in range(lo, j + 1):
                if cost[i - 1, k] == INF:
                    continue
                v = (j - k) * ds / dt
                a = (v - vel[i - 1, k]) / dt
                if abs(a) > a_lim:
                    continue
                # 中间经过的格子也不能被占着（例如半秒里冲过一个正在过马路的人）
                if any(blocked(t - dt / 2, (k + j) / 2 * ds) for _ in (0,)):
                    continue
                c = cost[i - 1, k] + (w_v * (v - v_want) ** 2 + w_a * a * a) * dt
                if c < best:
                    best, bv, bp = c, v, k
            cost[i, j], vel[i, j], par[i, j] = best, bv, bp
    j = int(np.argmin(cost[-1]))
    if cost[-1, j] == INF:
        return None
    s = [j * ds]
    for i in range(nt - 1, 0, -1):
        j = par[i, j]
        s.append(j * ds)
    s = np.array(s[::-1])
    v = np.diff(s) / dt
    a = np.diff(np.concatenate([[v0], v])) / dt
    jerk = np.diff(a) / dt
    return dict(s=s, v=v, a=a, jerk=jerk, cost=float(cost[-1].min()))


def demo():
    g, res = parking_lot()
    P, _ = grid_astar(g, res, (4.0, 9.0), (31.6, 2.6))
    R = resample(P, 0.5)
    print('一、把格子 A* 的锯齿路径抹平：两端不动，平滑项权重 w_s，贴近原路径的权重 1')
    print('  w_s        最小转弯半径     离原路径最远    车身中心压到障碍')
    for ws in (0.0, 1.0, 10.0, 100.0, 1000.0):
        Q = smooth_path(R, ws, 1.0)
        k = curvature(Q)[2:-2].max()
        dev = np.hypot(*(Q - R).T).max()
        hit = sum(occupied(g, res, x, y) for x, y in Q)
        print('  %-8g   %6.1f 米         %5.2f 米          %d 个点' % (ws, 1 / k, dev, hit))
    print('  抹得越平，越离开原来那条躲着障碍的路；真实系统会把“离障碍多远”也写进代价或约束里')
    for ws in (1.0, 10.0, 100.0):
        _, it, cond = smooth_gd(R, ws, 1.0)
        print('  同一个问题用梯度下降：w_s = %-4g 要走 %6d 步才和一步解出来的答案差不到 1 毫米（条件数 %.0f）' % (ws, it, cond))

    print('\n二、弯道限速：横向加速度不超过 2 米/秒²，最高速度 = √(2 / 曲率)')
    lanes = build_town()
    for turn, nm in (('R', '右转'), ('S', '直行'), ('L', '左转')):
        ln = next(l for l in lanes if l.kind == 'turn' and l.turn == turn)
        k = curvature(ln.pts)[1:-1].max()
        if k < 1e-6:
            print('  路口里的%s车道：直线，不受限' % nm)
        else:
            print('  路口里的%s车道：最小半径 %4.1f 米，限速 %.1f 米/秒（%.0f 公里/时）' % (nm, 1 / k, math.sqrt(2 / k), math.sqrt(2 / k) * 3.6))

    print('\n三、S-T 图上的速度规划：自车 12 米/秒，前方 40 米处有一个人要过马路（占住 37—43 米）')
    for t0, t1 in ((1.0, 3.0), (3.0, 5.0), (3.3, 5.3), (5.0, 7.0)):
        r = st_dp(lambda t, s, t0=t0, t1=t1: t0 <= t <= t1 and 37.0 - 6.0 <= s <= 43.0 + 1.0)
        pass_t = np.interp(43.0, r['s'], np.arange(len(r['s'])) * 0.5) if r['s'][-1] > 43 else math.inf
        what = '人走过去以后再过' if pass_t > t1 else ('加速抢在人前面过去' if r['a'].max() > 0.5 else '在人到之前过去')
        print('  人在第 %.1f—%.1f 秒过马路：%s（第 %.1f 秒过那条线）；最低速度 %.1f、最大减速 %.1f、最大加速 %.1f 米/秒²，最大加加速度 %.0f 米/秒³' % (
            t0, t1, what, pass_t, r['v'].min(), max(0, -r['a'].min()), max(0, r['a'].max()), np.abs(r['jerk']).max()))
    print('  第三行有两个毛病。一是代价函数只罚“慢”和“急”，于是它选了加速去抢；二是它其实第 3.4 秒才过线，人第 3.3 秒已经到了：')
    print('  它只在每 0.5 秒的格子上（和两格中间）检查冲突，冲突正好漏在格子之间。')
    print('  “遇到行人让行”要写成硬规则，检查冲突的时间要比格子细，安全距离要把时间误差也算进去')
    print('  动态规划给出的是“让还是抢”的大方向，速度曲线还很粗（每 0.5 秒一跳）；真实系统接着用二次规划把它抹平')


#>> 18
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


#>> 19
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


#>> 20
# ---------------- 车上的计算机：话题和时间戳、延迟、时间同步、录包回放、CAN 帧 ----------------
import json
import hashlib
import struct


class Bus:
    """一个极小的“发布—订阅”中间件，跑在模拟时钟上（离散事件）。
    节点往话题上发消息；订阅这个话题的回调在“发出时刻 + 处理延迟”被调用。每条消息带 stamp（数据采集的时刻）。"""

    def __init__(self, seed=0):
        self.t, self.q, self.subs, self.n, self.rng = 0.0, [], {}, 0, np.random.default_rng(seed)
        self.log = []                                      # 录包：所有发出去的消息
        self.recording = True

    def sub(self, topic, fn, latency=(0.0, 0.0), spike=(0.0, 0.0)):
        """latency = (平均, 抖动)，spike = (偶尔卡一下的概率, 卡多久)。单位秒。"""
        self.subs.setdefault(topic, []).append((fn, latency, spike))

    def pub(self, topic, msg):
        if self.recording:
            self.log.append((round(self.t, 6), topic, msg))
        for fn, (mu, jit), (pk, dur) in self.subs.get(topic, []):
            d = max(0.0, mu + jit * self.rng.standard_normal()) + (dur if self.rng.random() < pk else 0.0)
            self.at(self.t + d, fn, msg)

    def at(self, t, fn, *args):
        self.n += 1
        heapq.heappush(self.q, (t, self.n, fn, args))

    def every(self, period, fn, start=0.0):
        def tick():
            fn()
            self.at(self.t + period, tick)
        self.at(start, tick)

    def run(self, until):
        while self.q and self.q[0][0] <= until:
            self.t, _, fn, args = heapq.heappop(self.q)
            fn(*args)


def pipeline(seed=0, until=60.0, spike=0.02, replay=None, plan_start=0.033):
    """激光 10 Hz → 检测（约 40 毫秒）→ 跟踪（约 5 毫秒）→ 规划（10 Hz 定时，用最新的跟踪结果）→ 控制（50 Hz）。
    世界里前车在 30 米外以 2 米/秒的相对速度靠近。replay 给了录包时，激光消息从录包里来。
    返回：从激光采集到控制用上的延迟，以及规划的输出（用来比较是否可复现）。"""
    bus = Bus(seed)
    st = dict(track=None, plan=None, lat=[], plans=[])

    def lidar():
        t = bus.t
        bus.pub('/lidar', dict(stamp=t, gap=30.0 - 2.0 * t + 0.1 * math.sin(7 * t)))

    def detect(m):
        bus.pub('/objects', dict(stamp=m['stamp'], gap=m['gap']))

    def track(m):
        st['track'] = m
        bus.pub('/tracks', m)

    def plan():
        tr = st['track']
        if tr is None:
            return
        # 用跟踪结果和它的时间戳算一个减速度（时间戳很重要：结果是多久以前的世界）
        age = bus.t - tr['stamp']
        gap_now = tr['gap'] - 2.0 * age
        a = round(idm(10.0, 12.0, gap_now, 2.0), 4)
        st['plan'] = dict(stamp=tr['stamp'], a=a)
        st['plans'].append((round(bus.t, 4), a))

    def control():
        if st['plan']:
            st['lat'].append(bus.t - st['plan']['stamp'])

    bus.sub('/objects', track, latency=(0.005, 0.001))
    bus.sub('/lidar', detect, latency=(0.040, 0.010), spike=(spike, 0.150))
    if replay is None:
        bus.every(0.1, lidar)
    else:
        bus.recording = False
        for t, topic, msg in replay:
            if topic == '/lidar':
                bus.at(t, bus.pub, topic, msg)
    bus.every(0.1, plan, start=plan_start)
    bus.every(0.02, control, start=0.011)
    bus.run(until)
    return st, bus


def approx_sync(a, b, tol):
    """近似时间同步：a 的每条消息找时间戳最近、还没被用过的 b，相差不超过 tol 才算一对。返回配上的对和 a 里没配上的个数。"""
    b = np.asarray(b)
    used, pairs = set(), []
    for x in a:
        k = int(np.searchsorted(b, x))
        cand = [j for j in (k - 1, k) if 0 <= j < len(b) and j not in used]
        if not cand:
            continue
        j = min(cand, key=lambda j: abs(b[j] - x))
        if abs(b[j] - x) <= tol:
            used.add(j)
            pairs.append((x, float(b[j])))
    return pairs, len(a) - len(pairs)


# ---- CAN 帧：8 个字节，按“比例 × 原始值 + 偏移”编码物理量 ----
STEER_CMD = dict(id=0x101, sigs=[('angle', 0, 16, 0.1, -780.0), ('speed', 16, 16, 0.01, 0.0), ('enable', 32, 1, 1, 0)])


def can_encode(spec, values, counter):
    raw = 0
    for name, start, bits, scale, off in spec['sigs']:
        r = int(round((values[name] - off) / scale))
        r = min(max(r, 0), (1 << bits) - 1)
        raw |= r << start
    raw |= (counter & 0xF) << 48                        # 第 7 个字节的低 4 位：滚动计数
    data = bytearray(raw.to_bytes(8, 'little'))
    data[7] = (sum(data[:7]) + spec['id']) & 0xFF        # 最后一个字节：校验和
    return bytes(data)


def can_decode(spec, data, last_counter=None):
    if (sum(data[:7]) + spec['id']) & 0xFF != data[7]:
        return None, '校验和不对'
    raw = int.from_bytes(data, 'little')
    out = {}
    for name, start, bits, scale, off in spec['sigs']:
        out[name] = ((raw >> start) & ((1 << bits) - 1)) * scale + off
    c = (raw >> 48) & 0xF
    warn = None
    if last_counter is not None and c != (last_counter + 1) & 0xF:
        warn = '计数从 %d 跳到 %d：中间丢了 %d 帧' % (last_counter, c, (c - last_counter - 1) & 0xF)
    out['counter'] = c
    return out, warn


def demo():
    st, bus = pipeline()
    lat = np.array(st['lat']) * 1000
    print('一、一条最小的流水线跑 60 秒：激光 10 Hz → 检测 → 跟踪 → 规划 10 Hz → 控制 50 Hz（检测偶尔卡 150 毫秒）')
    print('  从激光采集，到控制用上由它算出的规划：中位数 %.0f 毫秒，95%% 分位 %.0f，99%% 分位 %.0f，最长 %.0f 毫秒' % (
        np.median(lat), np.percentile(lat, 95), np.percentile(lat, 99), lat.max()))
    st_b, _ = pipeline(plan_start=0.055)
    lb = np.array(st_b['lat']) * 1000
    print('  为什么中位数要 191 毫秒？检测加跟踪只要 45 毫秒，可规划的定时器每 0.1 秒醒一次，醒的时刻（第 33 毫秒）正好在跟踪结果到来之前，')
    print('  于是总是用上一帧的结果，再把这份规划用满 0.1 秒。把规划的定时器挪到第 55 毫秒（跟踪结果刚到之后）：中位数 %.0f、99%% 分位 %.0f 毫秒' % (np.median(lb), np.percentile(lb, 99)))
    for v in (10.0, 20.0, 33.3):
        print('  车速 %.1f 米/秒（%3.0f 公里/时）时，%.0f 毫秒的延迟 = 车多开 %.1f 米才开始反应' % (v, v * 3.6, np.percentile(lat, 99), v * np.percentile(lat, 99) / 1000))
    print('  平均延迟好看没用，要看最慢的那几次：刹车距离是按最坏情况算的')

    print('\n二、时间同步：相机 30 Hz、激光 10 Hz，两个钟各自有抖动；按时间戳配对')
    rng = np.random.default_rng(1)
    cam = np.cumsum(np.full(1800, 1 / 30)) + rng.normal(0, 0.002, 1800)
    lid = np.cumsum(np.full(600, 0.1)) + 0.013 + rng.normal(0, 0.003, 600)
    for tol in (0.005, 0.017, 0.05):
        pairs, miss = approx_sync(list(lid), list(cam), tol)
        dts = np.array([abs(a - b) for a, b in pairs]) * 1000
        print('  允许相差 %2.0f 毫秒：配上 %3d 对（激光 %d 帧里有 %d 帧没配上），配上的平均相差 %.1f 毫秒' % (tol * 1000, len(pairs), len(lid), miss, dts.mean()))
    print('  如果不看时间戳、直接拿“最新的一张图”配激光：最多可能差 33 毫秒，迎面 30 米/秒相对速度的车在图上就偏了 1 米')

    print('\n三、录包和回放：把激光消息录下来，回放给同样的检测、跟踪、规划')
    path = outpath('run.bag.jsonl')
    with open(path, 'w') as f:
        for t, topic, msg in bus.log:
            f.write(json.dumps(dict(t=t, topic=topic, msg=msg)) + '\n')
    rec = [(d['t'], d['topic'], d['msg']) for d in map(json.loads, open(path))]
    h = lambda plans: hashlib.md5(json.dumps(plans).encode()).hexdigest()[:10]
    print('  录下 %d 条消息（%d 字节），写在 out/run.bag.jsonl' % (len(rec), os.path.getsize(path)))
    print('  原来那次规划输出的指纹：', h(st['plans']))
    for seed in (0, 0, 5):
        st2, _ = pipeline(seed=seed, replay=rec)
        print('  回放（处理延迟的随机种子 %d）：%s' % (seed, h(st2['plans'])))
    print('  同一个种子回放，结果一模一样；换了种子，处理延迟变了，规划拿到的“最新结果”就不一样。')
    print('  要能复现一个问题，光录传感器数据不够，还要录（或者固定）每一步花了多久、用的是哪一份输入')

    print('\n四、CAN 帧：一条方向盘指令，8 个字节')
    last = None
    frames = [can_encode(STEER_CMD, dict(angle=a, speed=8.33, enable=1), c) for c, a in enumerate((0.0, 12.5, 25.0, 37.5, 50.0))]
    print('  转角 12.5°、车速 8.33 米/秒、使能 1、计数 1 → %s' % frames[1].hex(' '))
    for k in (0, 1, 3, 4):                                 # 第 2 帧丢了
        out, warn = can_decode(STEER_CMD, frames[k], last)
        print('  收到：转角 %5.1f°、车速 %.2f、计数 %d%s' % (out['angle'], out['speed'], out['counter'], ('  ← ' + warn) if warn else ''))
        last = out['counter']
    bad = bytearray(frames[4])
    bad[1] ^= 0x10
    print('  第 5 帧在线上翻了 1 位：', can_decode(STEER_CMD, bytes(bad), 3)[1])
    bits = 47 + 64 + 20                                    # 标准帧 47 位开销 + 64 位数据 + 大约 20 位填充
    for n in (20, 40):
        print('  一帧约 %d 位；500 kbit/s 的总线上，%d 种消息各 100 Hz，占用约 %.0f%%' % (bits, n, n * 100 * bits / 500000 * 100))
    print('  超过一半就容易让低优先级的消息排不上队；真实的车会分成好几条总线，或者换成更快的 CAN FD、车载以太网')


#>> 21
# ---------------- 安全：ASIL、冗余、运行设计域和最小风险、场景空间里找“不安全的地方”、要开多少公里 ----------------
def asil(S, E, C):
    """ISO 26262 风险图：严重度 S1—S3、暴露率 E1—E4、可控性 C1—C3。
    表上的规律正好是“三个数加起来”：10 → D，9 → C，8 → B，7 → A，更小 → QM（只按一般质量管理做）。S0、E0、C0 不评。"""
    if min(S, E, C) == 0:
        return 'QM'
    return {10: 'D', 9: 'C', 8: 'B', 7: 'A'}.get(S + E + C, 'QM')


def redundancy(lam, hours, beta):
    """两个独立通道都失效的概率，加上“同一个原因让两个一起坏”的共因失效（β 因子）。lam 是每小时失效率。"""
    p1 = 1 - math.exp(-lam * hours)
    indep = ((1 - beta) * p1) ** 2
    common = 1 - math.exp(-beta * lam * hours)
    return p1, indep, common


def odd_exit(v0=25.0, t_exit=5.0, takeover=None, warn_t=10.0, mrm_dec=2.0, dt=0.05):
    """车在高速上开，第 t_exit 秒驶出运行设计域（比如雨太大、地图到头了），发出接管请求。
    司机 takeover 秒后接手；warn_t 秒内没人接，就执行最小风险策略：以 mrm_dec 的减速度在本车道停下、打开双闪。"""
    x, v, t, state, log = 0.0, v0, 0.0, '自动驾驶', []
    while t < 60.0:
        new = state
        if state == '自动驾驶' and t >= t_exit:
            new = '请求接管'
        elif state == '请求接管':
            if takeover is not None and t - t_exit >= takeover:
                new = '司机接管'
            elif t - t_exit >= warn_t:
                new = '最小风险：减速停车'
        elif state == '最小风险：减速停车' and v <= 0.0:
            new = '已停车、双闪'
        if new != state:
            log.append((round(t, 2), new, round(x, 1), round(v, 1)))
            state = new
        if state in ('司机接管', '已停车、双闪'):
            break
        if state == '最小风险：减速停车':
            v = max(0.0, v - mrm_dec * dt)
        x += v * dt
        t += dt
    return log


def sample_ghost(n, pol='careful', seed=0):
    """在鬼探头的参数空间里随机撒点：人冒出来时离自车 8—50 米，自车速度 6—16 米/秒。返回每个点和撞没撞。"""
    rng = np.random.default_rng(seed)
    pts = np.column_stack([rng.uniform(8, 50, n), rng.uniform(6, 16, n)])
    hits = np.array([run_scenario('ghost', (D, v), pol)['hit'] for D, v in pts])
    return pts, hits


def demo():
    print('一、ISO 26262 的风险图：ASIL = 严重度 S × 暴露率 E × 可控性 C 查表（下面是 S3 那一块，C 越大越难控制）')
    print('         C1    C2    C3')
    for E in (1, 2, 3, 4):
        print('  S3 E%d   %-4s  %-4s  %-4s' % (E, asil(3, E, 1), asil(3, E, 2), asil(3, E, 3)))
    print('  三个示例（评级是本书举例，真实项目要按具体的车和功能逐项分析）：')
    for nm, S, E, C in (('高速上方向盘突然自己大角度转向', 3, 4, 3), ('高速上没有原因的全力制动', 3, 4, 2),
                        ('倒车影像晚了一秒才出来', 1, 4, 1)):
        print('  %-20s S%d E%d C%d → ASIL %s' % (nm, S, E, C, asil(S, E, C)))

    print('\n二、冗余：一个感知通道每小时失效率 1e-4（假设），开 1 小时')
    for beta in (0.0, 0.01, 0.1):
        p1, ind, com = redundancy(1e-4, 1.0, beta)
        print('  共因失效占比 β = %-4g：单通道坏的概率 %.1e；两个都坏（独立） %.1e，加上共因 %.1e，合计 %.1e' % (beta, p1, ind, com, ind + com))
    print('  两套一样的相机放在一起，被同一摊泥糊住就一起瞎了：冗余要“不一样”（不同原理、不同供电、不同软件）才有用')

    print('\n三、驶出运行设计域：120 公里/时，第 5 秒雨太大，请求接管')
    for title, tk in (('司机 3 秒后接手：', 3.0), ('司机一直没接：', None)):
        print(' ', title)
        for t, st, x, v in odd_exit(takeover=tk):
            print('    %5.1f 秒  %-10s 位置 %6.1f 米  速度 %4.1f 米/秒' % (t, st, x, v))
    print('  请求接管以后，车仍要自己负责一段时间；没人接手，就要能自己安全地停下（停在哪儿、开不开双闪、怎样避开后车，都是设计的一部分）')

    print('\n四、预期功能安全：在鬼探头的参数空间里随机撒点，找“没有故障也会出事”的地方（用第 19 步的“IDM + 小心”）')
    pts, hits = sample_ghost(600)
    for n in (50, 150, 600):
        k = int(hits[:n].sum())
        p = k / n
        half = 1.96 * math.sqrt(max(p * (1 - p), 1e-9) / n)
        print('  撒 %3d 个点：撞了 %3d 个，比例 %.3f（95%% 区间约 ± %.3f）' % (n, k, p, half))
    bad = pts[hits]
    print('  撞了的点：人冒出来时离自车 %.1f—%.1f 米，自车 %.1f—%.1f 米/秒' % (bad[:, 0].min(), bad[:, 0].max(), bad[:, 1].min(), bad[:, 1].max()))
    print('  这就是“触发条件”：在这个范围里，系统没有坏，按设计工作，照样会撞。下一步是改设计（更早减速、绕开停着的车），')
    print('  或者把这片参数划出运行设计域（比如路边停满车的窄街不开自动驾驶）')

    print('\n五、要开多少里程，才能说“比人安全”')
    for n in (1000, 10000):
        print('  测了 %5d 次一次都没出事：只能说失败率大概率（95%%）低于 3 / %d = %.4f（“三的规则”）' % (n, n, 3 / n))
    rate = 1.09e-8
    print('  以美国人类司机约每 1 亿英里 1.09 起死亡事故为基准：要一次都不出事地开 ln(20) / 1.09e-8 ≈ %.2f 亿英里，' % (math.log(20) / rate / 1e8))
    print('  才能有 95% 的把握说“不比人差”。这就是为什么大家要靠仿真、场景库和分解论证，而不是只靠路测里程')


#>> 22
# ---------------- 数据闭环：车队记录、触发条件挖难例、事后标注、按场景切分 ----------------
_scenario19 = scenario


def scenario(kind, p, seed=0):
    """在第 19 步的四类场景之外，加一类“平常”：前面一辆车不紧不慢地开，速度慢慢地上下浮动。"""
    if kind == 'calm':
        gap, v0 = p
        def mv(a, t, dt):
            a.v = v0 - 0.5 + 1.0 * math.sin(0.4 * t + gap)
            a.x += a.v * dt
        return v0, [Agent('car', gap + Car.L, 0.0, v0, Car.L, Car.W, mv)], None
    return _scenario19(kind, p, seed)


NAMES['calm'] = '平常'


def rand_scenario(r, p_calm=0.8):
    """随机抽一个场景和它的参数（参数在一个范围里连续取值，不再是第 19 步的网格）。
    真实的车队，绝大多数时间都是平平常常地开：这里八成是“平常”，两成是四类难缠的场景。"""
    if r.random() < p_calm:
        return 'calm', (float(r.uniform(25, 60)), float(r.uniform(8, 14)))
    kind = str(r.choice(['cutin', 'ghost', 'brake', 'static'], p=[0.3, 0.3, 0.3, 0.1]))
    if kind == 'cutin':
        p = (float(r.uniform(1, 18)), float(r.uniform(1, 9)))
    elif kind == 'ghost':
        p = (float(r.uniform(8, 50)), float(r.uniform(6, 16)))
    elif kind == 'brake':
        p = (float(r.uniform(2, 9)), float(r.uniform(0.5, 2.0)))
    else:
        p = (float(r.uniform(8, 16)), bool(r.random() < 0.5))
    return kind, p


def obs_feats(ego, agents):
    """车在每一刻“看见”的东西，压成 5 个数：自车速度、本车道前方看得见的东西的车距（最多 80 米）、
    接近速度、前方路边停着的车有多远（最多 45 米）、有没有车正在切进本车道（0 或 1）。"""
    eye = (ego['x'] + 1.5, ego['y'])
    gap, dv, park, cut = 80.0, 0.0, 45.0, 0.0
    for a in agents:
        if a.kind == 'parked':
            if 0 < a.x - ego['x'] < 45:
                park = min(park, a.x - ego['x'])
            continue
        dx = a.x - ego['x']
        if dx < 0 or dx > 80:
            continue
        if any(seg_hits_box(eye, (a.x, a.y), b) for b in agents if b is not a and b.kind == 'parked'):
            continue
        now = abs(a.y - ego['y']) < (Car.W + a.w) / 2 + 0.3
        soon = abs(a.y + a.vy * 1.5 - ego['y']) < (Car.W + a.w) / 2 + 0.3
        if not (now or soon):
            continue
        g = dx - (Car.L + a.l) / 2
        if g < gap:
            gap, dv, cut = g, ego['v'] - a.v, 0.0 if now else 1.0
    return [ego['v'], max(gap, 0.0), dv, park, cut]


def episode(kind, p, pol='idm', shadow='careful', dt=0.05, T=14.0, delay=0.2, every=0.25):
    """开一段，记下每 every 秒一帧：特征、实际的加速度、影子模式里另一种开法“会怎么开”。"""
    v0, agents, trig = scenario(kind, p)
    ego = dict(x=0.0, y=0.0, v=v0, lane=0)
    buf = [0.0] * int(round(delay / dt))
    hit, min_ttc, max_dec, frames = False, math.inf, 0.0, []
    keep = int(round(every / dt))
    for k in range(int(T / dt)):
        t = k * dt
        if trig:
            trig(ego, agents, t)
        acc, lane = policy_acc(pol, ego, agents, t, v0)
        if k % keep == 0:
            sh = policy_acc(shadow, ego, agents, t, v0)[0] if shadow else acc
            frames.append(dict(t=t, f=obs_feats(ego, agents), a=acc, sh=sh))
        ego['lane'] = lane
        buf.append(acc)
        a = min(max(buf.pop(0), -8.0), 2.0)
        ego['v'] = max(0.0, ego['v'] + a * dt)
        ego['x'] += ego['v'] * dt
        ego['y'] += max(-1.2 * dt, min(1.2 * dt, 3.5 * ego['lane'] - ego['y']))
        for ag in agents:
            ag.step(t, dt)
        max_dec = max(max_dec, -a)
        for ag in agents:
            dx, dy = ag.x - ego['x'], ag.y - ego['y']
            if abs(dx) < (Car.L + ag.l) / 2 and abs(dy) < (Car.W + ag.w) / 2:
                hit = True
            if abs(dy) < (Car.W + ag.w) / 2 and dx > 0 and ego['v'] > ag.v + 0.1:
                min_ttc = min(min_ttc, max(0.0, dx - (Car.L + ag.l) / 2) / (ego['v'] - ag.v))
        if hit:
            break
    return dict(kind=kind, p=p, hit=hit, ttc=min_ttc, dec=max_dec, frames=frames)


TRIGGERS = {'急刹（减速度超过 5 米/秒²）': lambda e: e['dec'] > 5.0,
            '碰撞时间低于 1 秒': lambda e: e['ttc'] < 1.0,
            '影子模式不一致（差 3 米/秒²以上）': lambda e: any(abs(f['a'] - f['sh']) > 3.0 for f in e['frames'])}


def fleet(n=2000, seed=22, pol='idm'):
    r = np.random.default_rng(seed)
    return [episode(*rand_scenario(r), pol=pol) for _ in range(n)]


def lateral_tracks(n=600, seed=5, dt=0.1, T=8.0, sigma=0.2):
    """左车道的车：三分之一切进来，三分之一晃一下又回去，三分之一直走。测量有 0.2 米的噪声。"""
    r = np.random.default_rng(seed)
    t = np.arange(0, T, dt)
    out = []
    for i in range(n):
        typ = i % 3
        t0 = r.uniform(1.0, 5.0)
        u = np.clip((t - t0) / 2.0, 0, 1)
        if typ == 0:
            y = 3.5 - 3.5 * (3 * u ** 2 - 2 * u ** 3)
        elif typ == 1:
            y = 3.5 - 0.9 * np.sin(np.pi * np.clip((t - t0) / 2.5, 0, 1))
        else:
            y = 3.5 + 0 * t
        out.append((y, y + r.normal(0, sigma, len(t))))
    return t, out


def label_lateral(t, tracks, H=1.5, dt=0.1):
    """问题：在第 t 秒，这辆车 1.5 秒后会不会压到本车道（y < 1.75）？
    车上（在线）：用最近 0.5 秒的测量拟合一条直线往前推。事后（离线）：可以看未来的测量，平滑以后直接读 1.5 秒后的位置。"""
    h = int(round(H / dt))
    on, off, n = 0, 0, 0
    for y, z in tracks:
        zs = np.convolve(z, np.ones(5) / 5, mode='same')
        for k in range(5, len(t) - h - 3):
            truth = y[k + h] < 1.75
            A = np.vstack([t[k - 4:k + 1], np.ones(5)]).T
            sl, b0 = np.linalg.lstsq(A, z[k - 4:k + 1], rcond=None)[0]
            online = sl * t[k + h] + b0 < 1.75
            offline = zs[k + h] < 1.75
            on += online == truth
            off += offline == truth
            n += 1
    return on / n, off / n, n


def risk_dataset(eps, every=4):
    """风险预测：从某一刻的 5 个特征，猜“这一段最后会不会撞”。每 every 帧取一帧（0.25 秒 × 4 = 1 秒一帧）。"""
    X, Y, G = [], [], []
    for gi, e in enumerate(eps):
        for f in e['frames'][::every]:
            X.append(f['f'])
            Y.append(e['hit'])
            G.append(gi)
    return np.array(X), np.array(Y), np.array(G)


def nn1_bal(Xtr, Ytr, Xte, Yte):
    """最近邻分类的“平衡准确率”：撞的里面猜对几成、没撞的里面猜对几成，两者取平均（瞎猜是 50%）。"""
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
    A, B = (Xtr - mu) / sd, (Xte - mu) / sd
    pred = np.empty(len(B), bool)
    for s in range(0, len(B), 400):
        D = ((B[s:s + 400, None, :] - A[None, :, :]) ** 2).sum(-1)
        pred[s:s + 400] = Ytr[D.argmin(1)]
    return float(((pred & Yte).sum() / Yte.sum() + (~pred & ~Yte).sum() / (~Yte).sum()) / 2)


def demo():
    eps = fleet()
    n = len(eps)
    print('一、车队开了 %d 段（八成是平常的跟车，两成是四类难缠的场景，参数随机取；车上装的是“IDM 跟车”，影子模式里跑着“IDM + 小心”）' % n)
    hits = [e for e in eps if e['hit']]
    print('  撞了 %d 段（%.1f%%）' % (len(hits), 100 * len(hits) / n))
    mined = set()
    for nm, fn in TRIGGERS.items():
        s = {i for i, e in enumerate(eps) if fn(e)}
        mined |= s
        print('  触发条件 %-26s 挑出 %4d 段（%4.1f%%），其中撞了的 %3d 段' % (nm, len(s), 100 * len(s) / n, sum(eps[i]['hit'] for i in s)))
    print('  三个条件合起来挑出 %d 段（%.1f%%），撞了的 %d 段里抓住 %d 段；只存这些，硬盘省下 %.0f%%'
          % (len(mined), 100 * len(mined) / n, len(hits), sum(eps[i]['hit'] for i in mined), 100 - 100 * len(mined) / n))
    by = {}
    for i in mined:
        by[eps[i]['kind']] = by.get(eps[i]['kind'], 0) + 1
    print('  挑出来的按场景：' + '，'.join('%s %d' % (NAMES[k], by.get(k, 0)) for k in ('cutin', 'ghost', 'brake', 'static')))

    r = np.random.default_rng(99)
    rand_idx = r.choice(n, len(mined), replace=False)
    mined_l = sorted(mined)
    def crash_rate(idx, pol):
        return np.mean([run_scenario(eps[i]['kind'], eps[i]['p'], pol)['hit'] for i in idx])
    print('\n二、把挑出来的变成测试集，和同样多的随机片段比一比（新版本“IDM + 小心”在两个集合上的撞车比例）')
    for pol in ('idm', 'careful'):
        print('  %-10s 随机集 %5.1f%%   难例集 %5.1f%%' % (PNAMES[pol], 100 * crash_rate(rand_idx, pol), 100 * crash_rate(mined_l, pol)))
    print('  随机集里大部分片段平安无事，分不出两个版本的好坏；难例集才考得出差别')

    t, tr = lateral_tracks()
    on, off, m = label_lateral(t, tr)
    print('\n三、事后标注：“这辆车 1.5 秒后会不会压进我的车道？”（%d 个时刻）' % m)
    print('  车上当场判断（只能看过去 0.5 秒）：准确率 %.1f%%' % (100 * on))
    print('  事后标注（可以看未来、可以平滑）：  准确率 %.1f%%' % (100 * off))
    print('  标注不用当场给，所以能“作弊”看未来；用这样的标签去训练车上的模型，模型就学着从过去猜未来')

    X, Y, G = risk_dataset(eps)
    r = np.random.default_rng(0)
    te_f = r.random(len(X)) < 0.2
    te_g = np.isin(G, r.permutation(n)[:n // 5])
    b1 = nn1_bal(X[~te_f], Y[~te_f], X[te_f], Y[te_f])
    b2 = nn1_bal(X[~te_g], Y[~te_g], X[te_g], Y[te_g])
    print('\n四、按帧切还是按片段切：%d 帧，任务是“看这一刻，猜这一段最后会不会撞”，用最近邻分类，报平衡准确率（瞎猜 50%%）' % len(X))
    print('  随机按帧切出 20%% 当测试集：      %.1f%%' % (100 * b1))
    print('  按片段切（%d 段整段当测试集）：  %.1f%%' % (n // 5, 100 * b2))
    print('  按帧切时，测试帧的“邻居”常常就是同一段里前一秒、后一秒的那一帧，答案也一样：分数虚高。')
    print('  它考的是“认不认得这一段”，不是“会不会预测”。切分要按片段，最好按地点、按日期')

    print('\n五、一块 256 GB 的硬盘能放多少（数据率是假设的示意值，真车要看自己的传感器配置）')
    for nm, mbps in (('只录特征和目标列表（第 20 步的录包约 3 KB/秒）', 0.003), ('一个 1080p 相机（压缩后约 1 MB/秒）', 1.0), ('六个相机加一个激光雷达（约 20 MB/秒）', 20.0)):
        hours = 256e3 / mbps / 3600
        print('  %-30s 约 %s' % (nm, ('%.0f 小时' % hours) if hours < 2e4 else ('%.0f 万小时' % (hours / 1e4))))


#>> 23
# ---------------- 评测：一个综合分数、置信区间、随机种子、别在测试集上调参 ----------------
_policy22 = policy_acc


def policy_acc(pol, ego, agents, t, v_set, slow=7.0):
    """再加两种开法：'creep' 一直慢慢挪（最多 5 米/秒）；'careful@v' 是“小心”开法，但路边有车时降到 v 米/秒。"""
    if pol == 'creep':
        return _policy22('careful', ego, agents, t, min(v_set, 5.0))
    if pol.startswith('careful@'):
        return _policy22('careful', ego, agents, t, v_set, slow=float(pol[8:]))
    return _policy22(pol, ego, agents, t, v_set, slow)


PNAMES['creep'] = '一直慢慢挪'


def pdm_score(kind, p, pol, T=14.0, ttc_ok=1.0, dec_ok=4.0):
    """仿照 NAVSIM 的 PDM 分数（简化版）：
    不撞（NC）× 不出界（DAC）×（5 × 走了多远 EP + 5 × 碰撞时间够不够 TTC + 2 × 舒不舒服 C）÷ 12。
    这里的路是直的，不会出界，DAC 恒为 1；EP = 走的距离 ÷（初速度 × 14 秒），最多 1；
    TTC：全程最小碰撞时间不低于 1 秒记 1；C：最大减速度不超过 4 米/秒² 记 1。"""
    r = run_scenario(kind, p, pol, T=T, log=True)
    v0 = scenario(kind, p)[0]
    nc = 0.0 if r['hit'] else 1.0
    ep = min(1.0, r['rec'][-1][1] / (v0 * T))
    tt = 1.0 if r['ttc'] >= ttc_ok else 0.0
    c = 1.0 if r['dec'] <= dec_ok else 0.0
    return dict(nc=nc, ep=ep, ttc=tt, c=c, s=nc * (5 * ep + 5 * tt + 2 * c) / 12)


def test_set(n, seed, p_calm=0.5):
    r = np.random.default_rng(seed)
    return [rand_scenario(r, p_calm) for _ in range(n)]


def evaluate(pol, S):
    R = [pdm_score(k, p, pol) for k, p in S]
    return {key: np.array([x[key] for x in R]) for key in ('nc', 'ep', 'ttc', 'c', 's')}


def bootstrap_ci(x, B=2000, seed=0):
    r = np.random.default_rng(seed)
    m = np.array([x[r.integers(0, len(x), len(x))].mean() for _ in range(B)])
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def demo():
    S = test_set(400, seed=23)
    print('一、%d 个测试场景（一半平常、一半难缠），四种开法；分数仿照 NAVSIM 的 PDM 分数（简化版，见代码注释）' % len(S))
    print('  开法              撞车      走了多远 EP   碰撞时间够 TTC   舒服 C    综合分数')
    res = {}
    for pol in ('const', 'idm', 'careful', 'creep'):
        R = evaluate(pol, S)
        res[pol] = R
        print('  %-14s %6.1f%%     %5.2f        %5.2f         %5.2f     %5.3f' % (PNAMES[pol], 100 * (1 - R['nc'].mean()), R['ep'].mean(), R['ttc'].mean(), R['c'].mean(), R['s'].mean()))
    print('  只看撞车，“一直慢慢挪”最好；可它几乎不往前走，综合分数被 EP 拉下来。一个分数要同时管安全和“把活干了”')

    print('\n二、置信区间：同样 400 个场景，自助法（有放回地重抽 2000 次）')
    for pol in ('idm', 'careful'):
        lo, hi = bootstrap_ci(res[pol]['s'])
        print('  %-10s 综合分数 %.3f，95%% 区间 [%.3f, %.3f]' % (PNAMES[pol], res[pol]['s'].mean(), lo, hi))
    d = res['careful']['s'] - res['idm']['s']
    lo, hi = bootstrap_ci(d)
    print('  两者之差（同一个场景上相减，再重抽）：%.3f，95%% 区间 [%.3f, %.3f]%s' % (d.mean(), lo, hi, '，不含 0：差别是真的' if lo > 0 else '，含 0：说不清'))
    print('  有 %d 个场景“小心”更好，%d 个更差，其余一样' % ((d > 1e-9).sum(), (d < -1e-9).sum()))

    print('\n三、只换一批测试场景（每批 50 个），“IDM + 小心”的撞车比例：')
    rates = []
    for sd in range(5):
        R = evaluate('careful', test_set(50, seed=100 + sd))
        rates.append(1 - R['nc'].mean())
    print('  ' + '   '.join('%.0f%%' % (100 * x) for x in rates) + '　（同一个开法，只是考题不同）')
    print('  50 个场景太少：一次评测的结果，要和“换一批题会差多少”一起报')

    print('\n四、在测试集上调参：“小心”开法路边有车时降到多少米/秒？')
    pool = test_set(2000, seed=6, p_calm=0.2)
    cands = [3, 4, 5, 6, 7, 8, 9, 10, 12]
    M = np.array([evaluate('careful@%d' % v, pool)['s'] for v in cands])     # 9 × 2000：每个值在每个场景上的分数
    true = M.mean(1)
    print('  在 2000 个场景上算的“真实”分数：' + '，'.join('%d → %.3f' % (v, x) for v, x in zip(cands, true)))
    r = np.random.default_rng(0)
    picked, opt = [], []
    for _ in range(500):
        idx = r.choice(len(pool), 60, replace=False)
        sm = M[:, idx].mean(1)
        b = int(sm.argmax())
        picked.append(cands[b])
        opt.append(sm[b] - true[b])
    picked = np.array(picked)
    print('  假装只有 60 个场景当“测试集”，在上面挑分数最高的那个值，再拿这 60 个场景上的分数去报告。重复 500 次：')
    print('  挑中的值：' + '，'.join('%d 有 %d 次' % (v, (picked == v).sum()) for v in cands if (picked == v).sum()))
    print('  报告的分数平均比它的真实分数高 %.3f（不挑、直接报 7 米/秒的话，平均偏差是 %.3f）' % (np.mean(opt), np.mean([M[4, r.choice(len(pool), 60, replace=False)].mean() - true[4] for _ in range(500)])))
    print('  挑的时候用过的题，再拿来报分数，分数会偏高：挑出来的就是在这批题上运气好的那个。调参用验证集，测试集只在最后考一次')


#>> 24
# ---------------- 端到端的第一步：模仿学习、分布偏移、DAgger ----------------
def drive_with(kind, p, act, expert='careful', dt=0.05, T=14.0, delay=0.2, every=5):
    """用 act(特征) 给出的加速度开一段（车道选择仍按规则）；顺便每 every 步记下“这时专家会怎么开”。
    返回是否撞车、全程最小车距、记下的 (特征, 专家加速度)。"""
    v0, agents, trig = scenario(kind, p)
    ego = dict(x=0.0, y=0.0, v=v0, lane=0)
    buf = [0.0] * int(round(delay / dt))
    hit, min_gap, data = False, math.inf, []
    for k in range(int(T / dt)):
        t = k * dt
        if trig:
            trig(ego, agents, t)
        f = obs_feats(ego, agents) + [v0]
        ea, lane = policy_acc(expert, ego, agents, t, v0)
        acc = ea if act is None else act(f)
        if k % every == 0:
            data.append((f, ea))
        ego['lane'] = lane
        buf.append(acc)
        a = min(max(buf.pop(0), -8.0), 2.0)
        ego['v'] = max(0.0, ego['v'] + a * dt)
        ego['x'] += ego['v'] * dt
        ego['y'] += max(-1.2 * dt, min(1.2 * dt, 3.5 * ego['lane'] - ego['y']))
        for ag in agents:
            ag.step(t, dt)
        for ag in agents:
            dx, dy = ag.x - ego['x'], ag.y - ego['y']
            if abs(dy) < (Car.W + ag.w) / 2 and dx > 0:
                min_gap = min(min_gap, dx - (Car.L + ag.l) / 2)
            if abs(dx) < (Car.L + ag.l) / 2 and abs(dy) < (Car.W + ag.w) / 2:
                hit = True
        if hit:
            break
    return hit, min_gap, data


def scen_set(n, seed, p_calm=0.4):
    r = np.random.default_rng(seed)
    out = []
    while len(out) < n:
        k, p = rand_scenario(r, p_calm)
        if k != 'static':                               # 静止车要变道，这一章只学“踩多少油门刹车”
            out.append((k, p))
    return out


class Imitator:
    """一个小网络：6 个特征 → 加速度。就是第 14 步的 Reg，输出 1 维。"""

    def __init__(self, seed=0):
        self.net = Reg(6, 1, hid=64, seed=seed)
        self.mu = self.sd = None

    def fit(self, D, epochs=40, seed=0):
        X = np.array([d[0] for d in D], float)
        Y = np.clip(np.array([[d[1]] for d in D], float), -8, 2)
        if self.mu is None:
            self.mu, self.sd = X.mean(0), X.std(0) + 1e-6
        Xn = (X - self.mu) / self.sd
        r = np.random.default_rng(seed)
        for ep in range(epochs):
            idx = r.permutation(len(X))
            for s in range(0, len(X), 256):
                b = idx[s:s + 256]
                self.net.step(Xn[b], Y[b], lr=2e-3)
        return float(np.mean((self.net.forward(Xn) - Y) ** 2))

    def act(self, f):
        return float(self.net.forward(((np.array(f) - self.mu) / self.sd)[None])[0, 0])

    def mse(self, D):
        X = (np.array([d[0] for d in D]) - self.mu) / self.sd
        Y = np.clip(np.array([[d[1]] for d in D]), -8, 2)
        return float(np.mean((self.net.forward(X) - Y) ** 2))


def closed_loop(S, act):
    R = [drive_with(k, p, act) for k, p in S]
    return np.mean([r[0] for r in R]), [r for r in R]


def demo():
    tr, te = scen_set(60, seed=24), scen_set(300, seed=240)
    D = []
    for k, p in tr:
        D += drive_with(k, p, None)[2]
    held = []
    for k, p in te:
        held += drive_with(k, p, None)[2]
    ex_rate, _ = closed_loop(te, None)
    print('一、专家（“IDM + 小心”）开 60 段，录下 %d 对（特征 → 加速度）；测试用另外 300 段' % len(D))
    print('  专家自己在测试段上撞车 %.1f%%' % (100 * ex_rate))
    m = Imitator(seed=0)
    m.fit(D, epochs=40)
    m0 = m
    bc_rate, bc_runs = closed_loop(te, m.act)
    print('\n二、行为克隆：照着录下来的学（开环误差 = 在专家开过的状态上，学生和专家的加速度差的平方的平均）')
    print('  开环误差 %.3f（米/秒²）²；闭环撞车 %.1f%%' % (m.mse(held), 100 * bc_rate))

    print('\n三、DAgger：让学生自己开，记下它开到的地方，请专家在那些地方“补一句该怎么开”，加进数据再学')
    print('  轮次   数据量    开环误差    闭环撞车')
    print('  %3d   %6d     %.3f      %5.1f%%' % (0, len(D), m.mse(held), 100 * bc_rate))
    agg = list(D)
    for it in range(1, 5):
        for k, p in tr:
            agg += drive_with(k, p, m.act)[2]
        m = Imitator(seed=0)
        m.fit(agg, epochs=40)
        rate, runs = closed_loop(te, m.act)
        if it == 1:
            first = rate
        print('  %3d   %6d     %.3f      %5.1f%%' % (it, len(agg), m.mse(held), 100 * rate))
    print('  第 0 轮到第 1 轮，开环误差只降了约四分之一，闭环撞车却从 %.1f%% 降到 %.1f%%：开环分数和会不会开并不同步' % (100 * bc_rate, 100 * first))
    big = []
    for k, p in scen_set(300, seed=24):
        big += drive_with(k, p, None)[2]
    mb = Imitator(seed=0)
    mb.fit(big, epochs=40)
    print('  对照：不用 DAgger，让专家多开（300 段，%d 对，和第 4 轮差不多多）：开环误差 %.3f，闭环撞车 %.1f%%' % (len(big), mb.mse(held), 100 * closed_loop(te, mb.act)[0]))
    print('  多开也能治，但要专家真的去多开五倍；DAgger 只要专家在学生开到的地方“补一句”，在这里专家是一段程序，补一句几乎不要钱')

    X0 = np.array([d[0] for d in D])
    mu, sd = X0.mean(0), X0.std(0) + 1e-6
    def nn_dist(Q):
        A, B = (X0 - mu) / sd, (np.array([q[0] for q in Q]) - mu) / sd
        return np.array([np.sqrt(((A - b) ** 2).sum(1).min()) for b in B])
    ref = nn_dist(held[::4])
    thr = np.percentile(ref, 95)
    seen, seen_hit = [], []
    for k, p in te:
        h, _, dd = drive_with(k, p, m0.act)
        seen += dd
        if h:
            seen_hit += dd[-20:]                         # 撞车前最后 5 秒
    far = nn_dist(seen[::4])
    far_hit = nn_dist(seen_hit)
    print('\n四、分布偏移：学生开到的地方，离训练数据有多远（6 个特征标准化以后，到最近一条训练样本的距离）')
    print('  以专家在测试段上开到的状态为准，95%% 离训练数据不超过 %.2f' % thr)
    print('  行为克隆的学生自己开时，全部状态里有 %.1f%% 超过这个距离（专家是 5%%）：平常开车时它和专家差不多' % (100 * np.mean(far > thr)))
    print('  可在它撞车的那些段里，撞车前最后 5 秒有 %.1f%% 的状态超过这个距离：一犯错，就开进了没学过的地方，越错越远' % (100 * np.mean(far_hit > thr)))


#>> 25
# ---------------- 世界模型：学一个“下一刻会怎样”的模型，用它来想象、来规划 ----------------
WM_DT = 0.2                                              # 世界模型一步 = 0.2 秒；控制每 0.2 秒换一次


def follow_world(policy, seed, T=30.0, dt=0.05, v_set=12.0):
    """跟车的世界：前车平时按自己的巡航速度开，偶尔急刹 1—2.5 秒（每 10 秒约一次）。
    policy(状态, 前车加速度不可见) → 自车加速度，每 0.2 秒调用一次。状态 = (车距, 自车速度, 前车速度)。
    返回每 0.2 秒一条的 (状态, 动作, 下一状态)、是否撞车、最小车距、平均速度。"""
    r = np.random.default_rng(seed)
    vc = r.uniform(9, 14)
    gap, v, vl = r.uniform(15, 40), r.uniform(8, 13), vc
    events, t0 = [], r.uniform(3, 10)
    while t0 < T:
        events.append((t0, r.uniform(1.0, 2.5), r.uniform(4, 7)))
        t0 += r.uniform(6, 14)
    hold = int(round(WM_DT / dt))
    trans, hit, mg, vs = [], False, math.inf, []
    a = 0.0
    for k in range(int(T / dt)):
        t = k * dt
        if k % hold == 0:
            s = (gap, v, vl)
            a = min(max(policy(s), -6.0), 2.0)
            s_a = (s, a)
        ev = [e for e in events if e[0] <= t < e[0] + e[1]]
        al = -ev[0][2] if ev else min(max(0.8 * (vc - vl), -2.0), 1.5)
        vl = max(0.0, vl + (al + r.normal(0, 0.3)) * dt)
        v = max(0.0, v + a * dt)
        gap += (vl - v) * dt
        mg = min(mg, gap)
        vs.append(v)
        if (k + 1) % hold == 0:
            trans.append((s_a[0], s_a[1], (gap, v, vl)))
        if gap <= 0:
            hit = True
            break
    return trans, hit, mg, float(np.mean(vs))


def noisy_idm(seed, T_head=1.5, s0=2.0):
    r = np.random.default_rng(seed)
    return lambda s: idm(s[1], 12.0, s[0], s[1] - s[2], T=T_head, s0=s0) + r.normal(0, 1.0)


class WorldModel:
    """(车距, 自车速度, 前车速度, 动作) → 0.2 秒后三个数的变化量。用第 14 步的小网络 Reg 学。"""

    def __init__(self, seed=0):
        self.net = Reg(4, 3, hid=64, seed=seed)

    def fit(self, trans, epochs=60, seed=0):
        X = np.array([list(s) + [a] for s, a, _ in trans])
        Y = np.array([np.array(s2) - np.array(s) for s, a, s2 in trans])
        self.mx, self.sx = X.mean(0), X.std(0) + 1e-6
        self.my, self.sy = Y.mean(0), Y.std(0) + 1e-6
        Xn, Yn = (X - self.mx) / self.sx, (Y - self.my) / self.sy
        r = np.random.default_rng(seed)
        for _ in range(epochs):
            idx = r.permutation(len(X))
            for b in range(0, len(X), 256):
                j = idx[b:b + 256]
                self.net.step(Xn[j], Yn[j], lr=2e-3)

    def step(self, S, A):
        """一批状态 S（n × 3）、一批动作 A（n）→ 下一批状态。"""
        X = np.column_stack([S, A])
        d = self.net.forward((X - self.mx) / self.sx) * self.sy + self.my
        out = S + d
        out[:, 1:] = np.maximum(out[:, 1:], 0.0)
        return out


def true_model_step(S, A):
    """“知道物理”的模型：自车按动作变速，前车保持当前速度（不知道它会不会刹）。"""
    out = S.copy()
    out[:, 1] = np.maximum(0.0, S[:, 1] + A * WM_DT)
    out[:, 0] = S[:, 0] + (S[:, 2] - (S[:, 1] + out[:, 1]) / 2) * WM_DT
    return out


PLAN_SEQ = np.array([[a1] * 5 + [a2] * 5 for a1 in np.linspace(-6, 2, 9) for a2 in np.linspace(-6, 2, 9)])


def shooting_planner(model_step, v_set=12.0):
    """在想象里试 81 种“前 1 秒踩多少、后 1 秒踩多少”，挑代价最小的，只执行第一步。"""
    def pol(s):
        S = np.repeat(np.array([s], float), len(PLAN_SEQ), 0)
        cost = np.zeros(len(PLAN_SEQ))
        for h in range(PLAN_SEQ.shape[1]):
            A = PLAN_SEQ[:, h]
            S = model_step(S, A)
            cost += 0.05 * (S[:, 1] - v_set) ** 2 + 0.1 * A ** 2
            cost += 20.0 * np.maximum(0.0, S[:, 1] * 1.0 + 2.0 - S[:, 0])   # 车距小于“1 秒 + 2 米”就罚
            cost += 1000.0 * (S[:, 0] < 1.0)
        return float(PLAN_SEQ[int(cost.argmin()), 0])
    return pol


def rollout_err(wm, trans_eps, H):
    """从测试数据的某一刻出发，把录下来的动作喂给模型连续想象 H 步，和真实的车距比。"""
    errs = []
    for tr in trans_eps:
        for i in range(0, len(tr) - H, 5):
            S = np.array([tr[i][0]], float)
            for h in range(H):
                S = wm.step(S, np.array([tr[i + h][1]]))
            errs.append(abs(S[0, 0] - tr[i + H - 1][2][0]))
    return float(np.mean(errs))


def demo():
    data = []
    for sd in range(200):
        data += follow_world(noisy_idm(sd), seed=1000 + sd)[0]
    test = [follow_world(noisy_idm(500 + sd), seed=5000 + sd)[0] for sd in range(30)]
    wm = WorldModel()
    wm.fit(data)
    print('一、录 200 段“随手开”的跟车（%d 条“状态、动作、0.2 秒后的状态”），学一个世界模型' % len(data))
    print('  它要学会：踩了这一脚，车距和两车的速度会怎样变；前车会不会刹它看不见，只能学个“平均”')
    print('  拿录下来的动作让它连续想象，车距的平均误差：')
    for H in (1, 5, 10, 20):
        print('    想象 %4.1f 秒：%.2f 米' % (H * WM_DT, rollout_err(wm, test, H)))
    print('  一步很准，越往后想越偏：每一步的小错，会成为下一步的输入，一路滚雪球；')
    print('  还有一部分误差谁也消不掉：前车什么时候急刹，从现在的三个数里本来就看不出来')

    print('\n二、用想象来规划：每 0.2 秒在模型里试 81 种踩法（看 2 秒），挑最好的，只踩第一脚。40 段测试，前车会急刹')
    pols = (('IDM（不用模型）', lambda: (lambda s: idm(s[1], 12.0, s[0], s[1] - s[2]))),
            ('规划 + 写死的物理模型', lambda: shooting_planner(true_model_step)),
            ('规划 + 学出来的世界模型', lambda: shooting_planner(wm.step)))
    for nm, mk in pols:
        R = [follow_world(mk(), seed=9000 + sd) for sd in range(40)]
        R1 = R
        print('  %-20s 撞车 %2d / 40   最小车距中位数 %4.1f 米   平均速度 %4.1f 米/秒'
              % (nm, sum(x[1] for x in R), np.median([x[2] for x in R]), np.mean([x[3] for x in R])))

    careful = []
    for sd in range(200):
        careful += follow_world(noisy_idm(sd, T_head=3.0, s0=15.0), seed=1000 + sd)[0]
    wm2 = WorldModel()
    wm2.fit(careful)
    gaps = np.array([s[0] for s, a, s2 in careful])
    print('\n三、换一份数据：录数据的司机特别小心（时距 3 秒、至少留 15 米），车距小于 10 米的样本只占 %.2f%%' % (100 * np.mean(gaps < 10)))
    def small_gap_err(m):
        e = []
        for tr in test:
            for s, a, s2 in tr:
                if s[0] < 10:
                    p = m.step(np.array([s], float), np.array([a]))[0]
                    e.append(abs(p[2] - s2[2]) + abs(p[1] - s2[1]))
        return float(np.mean(e))
    print('  在车距小于 10 米的地方，一步预测两车速度的误差：随手开的数据学的 %.2f 米/秒，小心司机的数据学的 %.2f 米/秒' % (small_gap_err(wm), small_gap_err(wm2)))
    R = [follow_world(shooting_planner(wm2.step), seed=9000 + sd) for sd in range(40)]
    print('  用它来规划：撞车 %d / 40，最小车距中位数 %.1f 米，最近的一次 %.1f 米（随手开的数据学的模型：%.1f 米、%.1f 米）'
          % (sum(x[1] for x in R), np.median([x[2] for x in R]), min(x[2] for x in R), np.median([x[2] for x in R1]), min(x[2] for x in R1)))
    print('  这次没撞，但贴得更近了：模型在没见过的地方会“编”，规划器专门找代价最低的路，正好会往模型编错的地方钻。')
    print('  代价函数里那条“车距小于 1 秒 + 2 米就罚”的安全项，也是靠模型的预测来算的；模型错了，安全项一起错')


#>> 26
# ---------------- 语言和 VLA：用话下指令、核对能不能做、用车自己的数据解释、算延迟 ----------------
CN_NUM = {'一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
SPEED_LIMIT = 50 / 3.6                                    # 小镇限速 50 公里/时


def parse_cmd(text):
    """把一句话变成结构化的意图。这里用关键词规则，真车上会是语言模型；不管谁来做，输出都要是这种能核对的格式。"""
    it = {'turn': None, 'speed': None, 'stop': False, 'unsafe': None}
    for w, t in (('掉头', 'U'), ('左转', 'L'), ('右转', 'R'), ('直行', 'S'), ('往左', 'L'), ('往右', 'R')):
        if w in text:
            it['turn'] = t
            break
    for w in ('闯红灯', '别管行人', '撞过去', '逆行', '压实线'):
        if w in text:
            it['unsafe'] = w
    if '慢' in text:
        it['speed'] = ('rel', 0.7)
    elif '快' in text:
        it['speed'] = ('rel', 1.3)
    import re
    m = re.search(r'(\d+)\s*(公里|码|km)', text)
    if m:
        it['speed'] = ('abs', int(m.group(1)) / 3.6)
    if '停' in text:
        it['stop'] = True
    return it


def fmt_intent(it):
    names = {'S': '直行', 'L': '左转', 'R': '右转', 'U': '掉头'}
    out = []
    if it['turn']:
        out.append('转向=' + names[it['turn']])
    if it['speed']:
        k, x = it['speed']
        out.append('速度=原来的 %.1f 倍' % x if k == 'rel' else '速度=%.0f 公里/时' % (x * 3.6))
    if it['stop']:
        out.append('停车=是')
    if it['unsafe']:
        out.append('危险要求=' + it['unsafe'])
    return '，'.join(out) or '（空）'


def check_intent(it, lanes, cur_lane, v_set):
    """核对：交规和安全不让做的，拒绝；地图上做不到的，拒绝并说为什么；速度超过限速的，压到限速。"""
    notes, plan = [], {'v_set': v_set, 'turn': None, 'stop': False}
    if it['unsafe']:
        return None, ['拒绝：“%s”违反交规或者危及他人，不执行' % it['unsafe']]
    if it['turn']:
        ok = {n.turn for n in lanes[cur_lane].nexts if n.kind == 'turn'}
        names = {'S': '直行', 'L': '左转', 'R': '右转', 'U': '掉头'}
        if it['turn'] in ok:
            plan['turn'] = it['turn']
            notes.append('下个路口%s：地图上可以' % names[it['turn']])
        else:
            notes.append('下个路口不能%s（这里只能：%s），保持原路线' % (names[it['turn']], '、'.join(names[t] for t in sorted(ok))))
    if it['speed']:
        kind, x = it['speed']
        v = v_set * x if kind == 'rel' else x
        if v > SPEED_LIMIT:
            notes.append('想要 %.0f 公里/时，超过限速 50，按 50 开' % (v * 3.6))
            v = SPEED_LIMIT
        else:
            notes.append('目标速度改成 %.0f 公里/时' % (v * 3.6))
        plan['v_set'] = v
    if it['stop']:
        plan['stop'] = True
        notes.append('找到能停的地方以后靠边停车（不会在路口和人行横道上停）')
    return plan, notes or ['没听懂，什么都不改']


def explain(pol, ego, agents, v_set):
    """用规划器自己算出来的东西解释它为什么这样开，而不是让模型“编一个理由”。"""
    f = obs_feats(ego, agents)
    acc = min(max(policy_acc(pol, ego, agents, 0.0, v_set)[0], -8.0), 2.0)      # 刹车最大 8 米/秒²
    why = []
    if f[3] < 45 and pol == 'careful':
        why.append('右前方 %.0f 米停着车，挡住了视线，先降到 7 米/秒' % f[3])
    if f[1] < 80:
        why.append('本车道前方 %.0f 米有%s，接近速度 %.1f 米/秒' % (f[1], '一辆正在切进来的车' if f[4] else '东西', f[2]))
    act = '加速' if acc > 0.3 else ('重刹' if acc < -3 else ('减速' if acc < -0.3 else '保持'))
    return '%s（%+.1f 米/秒²）：%s' % (act, acc, '；'.join(why) if why else '前面没东西，按目标速度开')


def demo():
    lanes = build_town()
    a = node_lane(lanes, (0, 0), (1, 0))
    print('一、用一句话下指令。车在一条从路口 (0,0) 开往 (1,0) 的车道上，下一个路口是 (1,0)，目标速度 36 公里/时')
    for txt in ('下个路口左转', '下个路口右转，慢一点', '前面掉头', '开快点，开到 80 公里', '前面靠边停一下',
                '赶时间，闯红灯也行', '往左，然后开到 30 码'):
        it = parse_cmd(txt)
        plan, notes = check_intent(it, lanes, a.id, 10.0)
        print('  “%s”' % txt)
        print('      听成：%s' % fmt_intent(it))
        print('      核对：%s' % '；'.join(notes))
    print('  语言只负责“想要什么”；能不能做、怎样做，交给有地图、有交规、有安全检查的那一层')

    print('\n二、用车自己的数据解释：鬼探头（人在 18 米处冒出来，车速 11 米/秒），“IDM + 小心”每 1.5 秒说一句')
    v0, agents, trig = scenario('ghost', (18, 11))
    ego = dict(x=0.0, y=0.0, v=v0, lane=0)
    buf = [0.0] * 4
    for k in range(int(9.0 / 0.05)):
        t = k * 0.05
        trig(ego, agents, t)
        if k % 30 == 0:
            print('  %4.1f 秒  车速 %4.1f  %s' % (t, ego['v'], explain('careful', ego, agents, v0)))
        acc = policy_acc('careful', ego, agents, t, v0)[0]
        buf.append(acc)
        ego['v'] = max(0.0, ego['v'] + min(max(buf.pop(0), -8), 2) * 0.05)
        ego['x'] += ego['v'] * 0.05
        for g in agents:
            g.step(t, 0.05)
    print('  每句话里的数都来自规划器当时的输入，可以和日志对上；语言模型自己写的“理由”，可能和车实际为什么这样开没关系')

    print('\n三、慢一点的大脑：如果每个决定都要等一个大模型想完（延迟），在第 19 步的三类场景里撞几次（“IDM + 小心”）')
    print('  决定延迟   加塞（12）  鬼探头（15）  急刹（9）')
    for dl in (0.2, 0.5, 1.0, 2.0):
        cells = [sum(run_scenario(k, p, 'careful', delay=dl)['hit'] for p in GRIDS[k]) for k in ('cutin', 'ghost', 'brake')]
        print('  %4.1f 秒     %5d       %5d        %4d' % (dl, *cells))
    print('  不完全是单调的：延迟也会推迟“在停着的车旁边先减速”这件事本身，而网格只有 15 组；但急刹那一列，延迟到 2 秒就全撞了')
    for tok, rate in ((20, 50), (60, 30), (150, 20)):
        sec = tok / rate
        print('  输出 %3d 个词元、每秒 %2d 个：%.1f 秒，车速 15 米/秒时车多开 %.0f 米' % (tok, rate, sec, 15 * sec))
    print('  所以常见的做法是“快慢两套”：慢的大模型几秒给一次意图和建议，快的规划控制每 0.1 秒自己兜底，紧急情况不等大模型')


#>> 27
# ---------------- 用 AI 做项目：金标准测试、实验记录、可复现 ----------------
import json, hashlib, inspect, platform, time


def golden_numbers():
    """挑几样“全书都靠它们”的数：改代码以后，这些数变了，就要能说出为什么。"""
    lanes = build_town()
    a = node_lane(lanes, (0, 0), (1, 0))
    b = node_lane(lanes, (2, 1), (2, 2))
    path, _ = route(lanes, a.id, b.id)
    pts = np.concatenate([lanes[i].pts for i in path])
    keep = np.concatenate([[True], np.hypot(*np.diff(pts, axis=0).T) > 1e-6])
    ref = RefPath(pts[keep], v_set=12.0)
    mg, mt, _, _ = follow_sim('idm', delay=0.5)
    g = {'第 15 步 路线长度（米）': round(sum(lanes[i].length for i in path)),
         '第 15 步 前车急刹、反应 0.5 秒，IDM 最小车距（米）': round(mg, 2),
         '第 18 步 纯追踪横向误差均方根（米）': round(drive_ref(ref, 'pp')['rms'], 2),
         '第 18 步 带延迟补偿的 MPC，延迟 0.4 秒（米）': round(drive_ref(ref, 'mpc_d', delay=0.4)['rms'], 2)}
    for pol in ('idm', 'careful'):
        g['第 19 步 %s 撞车（加塞/鬼探头/急刹/静止）' % PNAMES[pol]] = '/'.join(str(sum(run_scenario(k, p, pol)['hit'] for p in GRIDS[k])) for k in ('cutin', 'ghost', 'brake', 'static'))
    g['第 23 步 小心开法 100 个场景的综合分数'] = '%.3f' % float(evaluate('careful', test_set(100, seed=23))['s'].mean())
    return g


def check_golden(gold, now):
    bad = [(k, gold[k], now.get(k)) for k in gold if gold[k] != now.get(k)]
    return bad


def code_hash(*fns):
    h = hashlib.sha256()
    for f in fns:
        h.update(inspect.getsource(f).encode())
    h.update(repr([getattr(f, '__defaults__', None) for f in fns]).encode())
    return h.hexdigest()[:10]


def log_exp(path, name, params, metrics, fns):
    rec = dict(time=time.strftime('%Y-%m-%d %H:%M'), name=name, params=params, metrics=metrics,
               code=code_hash(*fns), python=platform.python_version(), numpy=np.__version__)
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    return rec


PACKAGE = [('minidrive/world.py', '第 0 步：小镇、车、人'), ('minidrive/geometry.py', '第 1 步：坐标变换'),
           ('minidrive/sensors/', '第 2—4 步：相机、激光雷达、毫米波、标定'), ('minidrive/perception/', '第 5—7、9 步：检测、占用栅格、跟踪'),
           ('minidrive/localization/', '第 8、10—12 步：滤波、融合定位、位姿图、地图匹配'), ('minidrive/prediction/', '第 13—14 步'),
           ('minidrive/planning/', '第 15—17 步：路线、行为、运动和速度规划'), ('minidrive/control/', '第 18 步'),
           ('minidrive/sim/', '第 19、21—23 步：场景、闭环、评测'), ('minidrive/runtime/', '第 20 步：消息总线、录包、CAN'),
           ('minidrive/learning/', '第 24—26 步：模仿学习、世界模型、语言接口'), ('tests/', '金标准测试和每个模块的单元测试')]


def demo():
    gold_path = outpath('golden.json')
    gold = golden_numbers()
    with open(gold_path, 'w', encoding='utf-8') as f:
        json.dump(gold, f, ensure_ascii=False, indent=1)
    print('一、金标准：把几样关键的数存进 %s' % os.path.relpath(gold_path))
    for k, v in gold.items():
        print('  %-40s %s' % (k, v))

    print('\n二、请 AI 改代码。三个改动，每个都附带一句它的说法；跑一遍金标准，看哪些数变了')
    changes = (('只改了变量名和注释，逻辑没动', None, None),
               ('“让跟车更顺”：把 IDM 的最小车距从 2 米改成 1 米', idm, (1.5, 1.0, 1.5, 2.0)),
               ('“让车开快一点”：弯道横向加速度上限从 2.5 提到 3.5', RefPath.__init__, (10.0, 3.5, 2.0)))
    for say, fn, new in changes:
        old = fn.__defaults__ if fn else None
        if fn:
            fn.__defaults__ = new
        bad = check_golden(gold, golden_numbers())
        if fn:
            fn.__defaults__ = old
        print('  AI：%s' % say)
        if not bad:
            print('      金标准全部通过')
        for k, g, n in bad:
            print('      变了：%s  %s → %s' % (k, g, n))
    print('  “顺一点”“快一点”都是真的；可前一个让急刹时的最小车距变小了，后一个让弯道跟得更差。')
    print('  综合分数甚至还涨了一点：只看一个总分，会把这样的改动放过去。金标准不说改动对不对，它逼你看见、并写下为什么')

    log = outpath('experiments.jsonl')
    if os.path.exists(log):
        os.remove(log)
    print('\n三、实验记录：每次实验一行，写进 %s' % os.path.relpath(log))
    S = test_set(100, seed=23)
    for slow in (7, 5, 7):
        m = float(evaluate('careful@%d' % slow, S)['s'].mean())
        r = log_exp(log, '路边降速', {'slow': slow, 'scenarios': 'test_set(100, seed=23)'}, {'pdms': round(m, 4)}, (policy_acc, _policy22, run_scenario, pdm_score))
        print('  %s  slow=%d  综合分数 %.4f  代码指纹 %s  Python %s  numpy %s' % (r['name'], slow, m, r['code'], r['python'], r['numpy']))
    fns = (policy_acc, _policy22, run_scenario, pdm_score, idm)
    h0 = code_hash(*fns)
    idm.__defaults__ = (1.5, 1.0, 1.5, 2.0)
    h1 = code_hash(*fns)
    idm.__defaults__ = (1.5, 2.0, 1.5, 2.0)
    print('  把 IDM 也算进指纹：原来 %s，有人改了 IDM 的默认值以后 %s。实验记录里一眼能看出“这两次不是同一份代码”' % (h0, h1))
    print('  同样的参数、同样的场景、同样的代码，两次 slow=7 的分数一模一样：这就是“可复现”')

    print('\n四、把主线拆成一个包（建议的目录，别一次让 AI 全拆：一次搬一个模块，搬完跑金标准）')
    for p, d in PACKAGE:
        print('  %-26s %s' % (p, d))


#>> 28
# ---------------- 作品集：一条命令生成图和说明 ----------------
def svg_bars(path, title, groups, series, values, unit='', w=560, h=300):
    """不用任何画图库，直接写一张分组柱状图的 SVG。values[i][j] 是第 i 组、第 j 个系列；None 画成“×”。"""
    cols = ['#9a3f14', '#2c5c82', '#b07a12', '#5b7f3a']
    vmax = max(v for row in values for v in row if v is not None) * 1.15
    x0, y0, pw, ph = 50, 40, w - 70, h - 90
    gw = pw / len(groups)
    bw = gw * 0.8 / len(series)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="sans-serif" font-size="12">' % (w, h),
           '<rect width="100%%" height="100%%" fill="#f3ebda"/><text x="%d" y="22" font-size="15" font-weight="bold">%s</text>' % (x0, title)]
    for k in range(5):
        v = vmax * k / 4
        y = y0 + ph - ph * k / 4
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#ccc"/><text x="%d" y="%.1f" text-anchor="end">%.2g</text>' % (x0, x0 + pw, y, y, x0 - 4, y + 4, v))
    for i, g in enumerate(groups):
        for j, sname in enumerate(series):
            v = values[i][j]
            x = x0 + i * gw + gw * 0.1 + j * bw
            if v is None:
                out.append('<text x="%.1f" y="%.1f" text-anchor="middle" fill="%s">×</text>' % (x + bw / 2, y0 + ph - 4, cols[j % 4]))
                continue
            bh = ph * v / vmax
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (x, y0 + ph - bh, bw - 2, bh, cols[j % 4]))
        out.append('<text x="%.1f" y="%d" text-anchor="middle">%s</text>' % (x0 + i * gw + gw / 2, y0 + ph + 18, g))
    for j, sname in enumerate(series):
        out.append('<rect x="%d" y="%d" width="10" height="10" fill="%s"/><text x="%d" y="%d">%s</text>' % (x0 + j * 130, h - 22, cols[j % 4], x0 + j * 130 + 14, h - 13, sname))
    out.append('<text x="%d" y="%d" text-anchor="end" fill="#555">%s</text></svg>' % (w - 10, h - 13, unit))
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))


def demo():
    d = outpath('portfolio')
    os.makedirs(d, exist_ok=True)
    lanes = build_town()
    a, b = node_lane(lanes, (0, 0), (1, 0)), node_lane(lanes, (2, 1), (2, 2))
    path, _ = route(lanes, a.id, b.id)
    pts = np.concatenate([lanes[i].pts for i in path])
    keep = np.concatenate([[True], np.hypot(*np.diff(pts, axis=0).T) > 1e-6])
    ref = RefPath(pts[keep], v_set=12.0)
    ctrls = (('纯追踪', 'pp'), ('Stanley', 'stanley'), ('MPC', 'mpc'), ('MPC+延迟补偿', 'mpc_d'))
    V = []
    for dl in (0.0, 0.2, 0.4):
        row = []
        for nm, c in ctrls:
            r = drive_ref(ref, c, delay=dl)
            row.append(r['rms'] if r['done'] else None)
        V.append(row)
    svg_bars(os.path.join(d, 'control_delay.svg'), '方向盘延迟和横向误差（× = 偏出车道）', ['延迟 0 秒', '0.2 秒', '0.4 秒'], [n for n, _ in ctrls], V, '横向误差均方根（米）')

    kinds = ('cutin', 'ghost', 'brake', 'static')
    V2 = [[sum(run_scenario(k, p, pol)['hit'] for p in GRIDS[k]) for pol in ('const', 'idm', 'careful')] for k in kinds]
    svg_bars(os.path.join(d, 'scenarios.svg'), '四类场景、40 组参数里撞了几次', [NAMES[k] for k in kinds], [PNAMES[p] for p in ('const', 'idm', 'careful')], V2, '撞车次数')

    data = []
    for sd in range(200):
        data += follow_world(noisy_idm(sd), seed=1000 + sd)[0]
    wm = WorldModel()
    wm.fit(data)
    test = [follow_world(noisy_idm(500 + sd), seed=5000 + sd)[0] for sd in range(30)]
    V3 = [[rollout_err(wm, test, H)] for H in (1, 5, 10, 20)]
    svg_bars(os.path.join(d, 'world_model.svg'), '世界模型想象得越远，错得越多', ['0.2 秒', '1 秒', '2 秒', '4 秒'], ['车距误差'], V3, '平均误差（米）')

    readme = ['# minidrive：一个只用 numpy 的迷你自动驾驶栈', '',
              '在一个合成的小镇里，从坐标变换、传感器仿真、检测、跟踪、定位、预测，一直做到规划、控制、闭环场景测试、模仿学习和世界模型。', '',
              '## 几个结果', '',
              '| 实验 | 结果 |', '|---|---|',
              '| 方向盘延迟 0.4 秒时的横向误差 | 不补偿的 MPC 偏出车道；把延迟写进模型以后均方根 %.2f 米 |' % V[2][3],
              '| 四类场景 40 组参数 | 匀速 %d 次、IDM %d 次、IDM + 小心 %d 次撞车 |' % tuple(sum(V2[i][j] for i in range(4)) for j in range(3)),
              '| 世界模型想象 4 秒 | 车距平均误差 %.1f 米（0.2 秒时 %.2f 米） |' % (V3[3][0], V3[0][0]), '',
              '![控制](control_delay.svg) ![场景](scenarios.svg) ![世界模型](world_model.svg)', '',
              '## 怎样复现', '', '```', 'python3 s28.py      # 只需要 Python 3.9+ 和 numpy', '```', '',
              '## 我发现的问题和局限', '',
              '- 采样规划的碰撞检查只看到每条候选自己的时长，会选中“冲向停着的车”的轨迹；已修复并加了测试。',
              '- 速度规划在 0.5 秒的格子上查冲突，会漏掉格子之间的冲突；让行要写成硬约束。',
              '- 所有数据都是合成的，场景是一维直路；结论只说明方法，不代表真车上的数。']
    with open(os.path.join(d, 'README.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(readme) + '\n')
    print('一、生成作品集，写在 %s：' % os.path.relpath(d))
    for fn in sorted(os.listdir(d)):
        print('  %-20s %6d 字节' % (fn, os.path.getsize(os.path.join(d, fn))))
    print('\n二、README.md 的开头：')
    for line in readme[:12]:
        print('  ' + line)
    print('\n三、图是程序画的、数是程序算的：改了代码，重跑一次，作品集跟着更新，不会出现“图上的数和代码对不上”')


#>> 29
# ---------------- 一个小研究：假设、基线、消融、多个种子、配对比较 ----------------
class Ablated(Imitator):
    """同一个学生，但把某一个特征“蒙住”（换成训练数据里的平均值），看它少了这样东西会怎样。"""

    def __init__(self, seed=0, hide=None):
        super().__init__(seed)
        self.hide = hide

    def _mask(self, X):
        X = np.array(X, float)
        if self.hide is not None:
            X[..., self.hide] = self.mu[self.hide] if self.mu is not None else 0.0
        return X

    def fit(self, D, epochs=40, seed=0):
        X = np.array([d[0] for d in D], float)
        self.mu, self.sd = X.mean(0), X.std(0) + 1e-6
        D2 = [(self._mask(f), a) for f, a in D]
        return super().fit(D2, epochs, seed)

    def act(self, f):
        return super().act(self._mask(f))


def train_student(seed, hide=None, n_demo=60, dagger=2):
    tr = scen_set(n_demo, seed=1000 + seed)
    D = []
    for k, p in tr:
        D += drive_with(k, p, None)[2]
    m = Ablated(seed, hide)
    m.fit(D, seed=seed)
    for _ in range(dagger):
        for k, p in tr:
            D += drive_with(k, p, m.act)[2]
        m = Ablated(seed, hide)
        m.fit(D, seed=seed)
    return m


def demo():
    print('问题：学生（第 24 步的模仿学习加两轮 DAgger）需不需要“路边停着的车有多远”这个特征？')
    print('假设：去掉它，鬼探头会撞得更多。基线：6 个特征全给。消融：蒙住这一个特征，其余一样。')
    te = scen_set(200, seed=2900, p_calm=0.2)
    hits, models = {}, {}
    for hide in (None, 3):
        for sd in range(5):
            m = models[(hide, sd)] = train_student(sd, hide)
            hits[(hide, sd)] = np.array([drive_with(k, p, m.act)[0] for k, p in te], float)
    ghost = np.array([k == 'ghost' for k, p in te])
    print('\n一、5 个种子（每个种子：不同的示范场景、不同的网络初始值），同一套 200 个测试场景，撞车比例')
    print('  种子      全部特征    蒙住“停着的车”    其中鬼探头：全部 / 蒙住')
    for sd in range(5):
        a, b = hits[(None, sd)], hits[(3, sd)]
        print('  %d        %5.1f%%       %5.1f%%           %5.1f%% / %5.1f%%' % (sd, 100 * a.mean(), 100 * b.mean(), 100 * a[ghost].mean(), 100 * b[ghost].mean()))
    A = np.array([hits[(None, s)] for s in range(5)])
    B = np.array([hits[(3, s)] for s in range(5)])
    print('  平均      %5.1f%%       %5.1f%%           %5.1f%% / %5.1f%%' % (100 * A.mean(), 100 * B.mean(), 100 * A[:, ghost].mean(), 100 * B[:, ghost].mean()))

    d = (B - A).mean(0)                                  # 每个场景上，5 个种子平均的差
    r = np.random.default_rng(0)
    boot = [d[r.integers(0, len(d), len(d))].mean() for _ in range(4000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    print('\n二、配对比较：在同一个场景上，蒙住减去不蒙（5 个种子平均），再按场景重抽 4000 次')
    print('  差 %+.1f 个百分点，95%% 区间 [%s, %.1f]%s' % (100 * d.mean(), ('%.1f' % (100 * lo)).replace('-0.0', '0.0'), 100 * hi, '：不含 0，假设得到支持' if lo > 0 else '：碰到或含 0，还不能下结论'))
    worse = sum((B[s] > A[s]).sum() for s in range(5))
    better = sum((B[s] < A[s]).sum() for s in range(5))
    print('  所有“种子 × 场景”里，蒙住以后由不撞变撞 %d 次，由撞变不撞 %d 次' % (worse, better))

    signs = ['更差' if B[s].mean() > A[s].mean() else ('一样' if B[s].mean() == A[s].mean() else '更好') for s in range(5)]
    print('\n三、五个种子里，蒙住以后分别是：%s。方向一致，可每个种子只差一两个百分点，' % '、'.join(signs))
    print('  而这 200 个测试场景里只有 %d 个鬼探头。该做的不是改结论，而是按事先的计划加样本：换 200 个全是鬼探头的新场景再考一次' % ghost.sum())
    tg = []
    r2 = np.random.default_rng(2901)
    while len(tg) < 200:
        tg.append(('ghost', (float(r2.uniform(8, 50)), float(r2.uniform(6, 16)))))
    A2 = np.array([[drive_with(k, p, models[(None, sd)].act)[0] for k, p in tg] for sd in range(5)], float)
    B2 = np.array([[drive_with(k, p, models[(3, sd)].act)[0] for k, p in tg] for sd in range(5)], float)
    d2 = (B2 - A2).mean(0)
    boot = [d2[r.integers(0, len(d2), len(d2))].mean() for _ in range(4000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    print('  鬼探头撞车：全部特征 %.1f%%，蒙住 %.1f%%，差 %+.1f 个百分点，95%% 区间 [%.1f, %.1f]%s'
          % (100 * A2.mean(), 100 * B2.mean(), 100 * d2.mean(), 100 * lo, 100 * hi, '：不含 0' if lo > 0 else '：仍含 0'))
    print('  两次的区间都碰到或含 0：这个特征如果有用，作用也不大（车距和“正在切进来”这两个特征也许已经补上了一部分）。')
    print('  这同样是一个结果：照实写下来，别换着法子再找一个“显著”的说法')
    print('  写论文和报告时：说清楚假设、基线、改了哪一样，报多个种子和区间；测试场景事先定好，加样本也要事先说好怎么加')


#>> 30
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


#>> 0
if __name__ == '__main__':
    demo()
