# 第 23 步新写的代码
# ---------- 第 23 步 · 转动地图 ----------
# 矩阵是一张数表；矩阵乘向量，就是把一个点搬到新的位置。旋转、缩放、错切、翻转都是矩阵；
# 加一维（齐次坐标）以后，连平移也能写成矩阵。几步变换合起来就是矩阵相乘，顺序不能换。
def matmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0]))] for i in range(len(A))]


def matvec(A, v):
    return [sum(A[i][k] * v[k] for k in range(len(v))) for i in range(len(A))]


def transpose(A):
    return [list(r) for r in zip(*A)]


def eye(n):
    return [[1 if i == j else 0 for j in range(n)] for i in range(n)]


def rot(deg):
    t = math.radians(deg)
    return [[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]]


def scale(sx, sy):
    return [[sx, 0, 0], [0, sy, 0], [0, 0, 1]]


def shear(k):
    return [[1, k, 0], [0, 1, 0], [0, 0, 1]]


def move(tx, ty):
    return [[1, 0, tx], [0, 1, ty], [0, 0, 1]]


def render(M, w=34, h=18, cx=7.5, cy=4.5):
    """把岛按矩阵 M（以岛中心为原点）变换以后画出来：屏幕上每一格，用 M 的逆找回原来是哪一格（最近邻）"""
    Mi = inv3(M)
    out = []
    for sy in range(h):
        row = ''
        for sx in range(w):
            u, v, _ = matvec(Mi, [sx - w / 2 + 0.5, sy - h / 2 + 0.5, 1])
            x, y = int(round(u + cx)), int(round(v + cy))
            row += ISLAND[y][x] if 0 <= x < W and 0 <= y < H else ' '
        out.append(row.rstrip())
    return out


def inv3(M):
    """3 × 3 矩阵的逆：伴随矩阵除以行列式（第 25 步细讲）"""
    a = M
    det = (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
           + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))
    cof = [[(a[(i + 1) % 3][(j + 1) % 3] * a[(i + 2) % 3][(j + 2) % 3] - a[(i + 1) % 3][(j + 2) % 3] * a[(i + 2) % 3][(j + 1) % 3]) for j in range(3)] for i in range(3)]
    return [[cof[j][i] / det for j in range(3)] for i in range(3)]


def demo():
    print('第 23 步 · 转动地图')
    p = [2, 1, 1]
    R90 = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
    print(f'\n点 (2, 1) 转 90°：{matvec(R90, p)[:2]}；放大 2 倍：{matvec(scale(2, 2), p)[:2]}；错切：{matvec(shear(1), p)[:2]}；平移 (5, 0)：{matvec(move(5, 0), p)[:2]}')
    A, B = matmul(move(5, 0), R90), matmul(R90, move(5, 0))
    print(f'  先转后移：{matvec(A, p)[:2]}；先移后转：{matvec(B, p)[:2]}：顺序换了，结果不一样（AB ≠ BA）')
    print(f'  转 30° 再转 60° = 转 90° 吗？{all(abs(x - y) < 1e-12 for r1, r2 in zip(matmul(rot(60), rot(30)), rot(90)) for x, y in zip(r1, r2))}')
    for title, M in [('转 30°（每格画成两个字符宽，所以先把 x 放大 2 倍）', matmul(scale(2, 1), rot(30))),
                     ('错切（像平行四边形一样斜过去）', matmul(scale(2, 1), shear(0.6))),
                     ('左右翻转', matmul(scale(2, 1), [[-1, 0, 0], [0, 1, 0], [0, 0, 1]]))]:
        print('\n' + title + '：')
        for r in render(M):
            if r.strip():
                print('  ' + r)
