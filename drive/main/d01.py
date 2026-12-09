# 第 1 步新写的代码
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
