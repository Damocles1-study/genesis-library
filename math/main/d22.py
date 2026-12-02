# 第 22 步新写的代码
# ---------- 第 22 步 · 视线 ----------
# 位置和方向都可以写成一对数（向量）。点积告诉我们两个方向夹角多大：团团只能看见前方 90° 以内的东西；
# 叉积的正负告诉我们在左边还是右边；沿着连线一点一点走过去，碰到树和石头就是被挡住了。
def vsub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def cross(a, b):
    """二维叉积（只取 z 分量）：正说明 b 在 a 的逆时针一侧"""
    return a[0] * b[1] - a[1] * b[0]


def norm(a):
    return math.hypot(a[0], a[1])


def angle(a, b):
    return math.degrees(math.acos(max(-1, min(1, dot(a, b) / (norm(a) * norm(b))))))


def blocked(a, b):
    """从格子 a 的中心到格子 b 的中心画一条线，线经过树或石头就被挡住"""
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 4) + 1
    for k in range(1, n):
        t = k / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        c = (int(round(x)), int(round(y)))
        if c not in (a, b) and tile(*c) in 'T#':
            return c
    return None


def sees(tuan, facing, target, fov=90, reach=8):
    """团团在 tuan、面朝 facing，能看见 target 吗：够近、在视野角度里、没被挡住"""
    d = vsub(target, tuan)
    if d == (0, 0):
        return True, '就在脚下'
    if norm(d) > reach:
        return False, f'太远（{norm(d):.1f} 格 > {reach}）'
    a = angle(facing, d)
    if a > fov / 2:
        return False, f'不在视野里（夹角 {a:.0f}° > {fov // 2}°）'
    b = blocked(tuan, target)
    if b:
        return False, f'被 {NAME[tile(*b)]} {b} 挡住了'
    return True, f'看见了（距离 {norm(d):.1f}，夹角 {a:.0f}°）'


def cos_sim(u, v):
    return dot_n(u, v) / (math.sqrt(dot_n(u, u)) * math.sqrt(dot_n(v, v)))


def dot_n(u, v):
    """任意维的点积"""
    return sum(a * b for a, b in zip(u, v))


def demo():
    print('第 22 步 · 视线')
    a, b = (3, 4), (2, -1)
    print(f'\n向量 a = {a}，b = {b}：a + b = {(a[0] + b[0], a[1] + b[1])}，2a = {(2 * a[0], 2 * a[1])}，|a| = {norm(a)}')
    print(f'  点积 a·b = {dot(a, b)}，夹角 {angle(a, b):.1f}°；叉积 {cross(a, b)}（负的：b 在 a 的顺时针一侧）')
    me = start()
    print(f'\n你在 {me}。团团的视野：前方 90° 以内、8 格以内、不被树和石头挡住。')
    for tuan, facing in [((10, 3), (-1, 0)), ((10, 3), (1, 0)), ((7, 7), (0, -1)), ((2, 3), (1, 0)), ((7, 8), (0, -1)), ((12, 6), (-1, -1))]:
        ok, why = sees(tuan, facing, me)
        print(f'  团团在 {tuan} 面朝 {facing}：{why}')
    seen = setof(lambda x, y: tile(x, y) in '.:' and sees((10, 3), (-1, 0), (x, y))[0])
    print('\n团团在 (10, 3) 面朝西（←）能看见的格子（* 标出）：')
    show(lambda x, y: '团' if (x, y) == (10, 3) else '*' if seen & bit(x, y) else None)
    feats = ['木头', '石头', '煤', '沙子']
    rec = {'木镐': [3, 0, 0, 0], '石镐': [2, 3, 0, 0], '火把': [1, 0, 1, 0], '玻璃': [0, 0, 1, 4], '石剑': [1, 2, 0, 0]}
    print(f'\n把合成配方写成“用了多少{"、".join(feats)}”的向量，用余弦相似度找最像石镐的：')
    for k, v in sorted(rec.items(), key=lambda kv: -cos_sim(rec['石镐'], kv[1])):
        print(f'  {k:<3} {v}  相似度 {cos_sim(rec["石镐"], v):.3f}')
