# 第 4 步新写的代码
# ---------- 第 4 步 · 位集合 ----------
# 一个集合 = 一串开关：岛上 160 格，每格对应一位，在集合里就是 1。
# Python 的整数要多长有多长，正好当 160 位的开关用。并、交、差、补变成 | & 和取反。
N = W * H
ALL = (1 << N) - 1                                  # 全集：所有格子


def bit(x, y):
    return 1 << (y * W + x)


def setof(pred):
    """满足条件的格子组成的集合（一个整数）"""
    s = 0
    for x, y in cells():
        if pred(x, y):
            s |= bit(x, y)
    return s


def members(s):
    """集合里的格子"""
    return [(i % W, i // W) for i in range(N) if s >> i & 1]


def size(s):
    return bin(s).count('1')


def comp(s):
    return ALL & ~s


# 往四个方向“挪一格”：整串位左移、右移。左右挪的时候要防止从一行的头跑到上一行的尾。
COL0 = setof(lambda x, y: x == 0)
COLW = setof(lambda x, y: x == W - 1)


def shift(s, dx, dy):
    if dx == 1:
        s = (s & ~COLW) << 1
    elif dx == -1:
        s = (s & ~COL0) >> 1
    if dy == 1:
        s = s << W
    elif dy == -1:
        s = s >> W
    return s & ALL


def grow(s):
    """往外长一圈：自己并上四个方向挪一格"""
    return s | shift(s, 1, 0) | shift(s, -1, 0) | shift(s, 0, 1) | shift(s, 0, -1)


def drawset(s, ch='█'):
    show(lambda x, y: ch if s & bit(x, y) else None)


def powerset(xs):
    """幂集：所有子集。n 个元素有 2ⁿ 个子集，正好对应 0 到 2ⁿ − 1 的每一个数"""
    return [[xs[i] for i in range(len(xs)) if m >> i & 1] for m in range(1 << len(xs))]


def demo():
    print('第 4 步 · 位集合')
    G, S, T, R, Wt = (setof(lambda x, y, k=k: tile(x, y) == k) for k in '.:T#~')
    print(f'\n草 {size(G)} 格，沙 {size(S)} 格，树 {size(T)} 格，石 {size(R)} 格，水 {size(Wt)} 格；加起来 {size(G | S | T | R | Wt)} = 全集 {N}')
    walk = G | S
    print(f'能走 = 草 ∪ 沙：{size(walk)} 格；陆地 = 水的补集：{size(comp(Wt))} 格；陆地 − 能走 = {size(comp(Wt) & ~walk)} 格（树和石头）')
    shore = comp(Wt) & grow(Wt)
    print(f'\n岸边 = 陆地 ∩（水往外长一圈）：{size(shore)} 格（用 █ 标出）')
    drawset(shore)
    print(f'不靠水的沙子 = 沙 − 岸边：{size(S & ~shore)} 格（沙子都在岸边吗？{"是" if S & ~shore == 0 else "不是"}）')
    me = bit(*start())
    reach = me
    for step in range(1, 30):
        nxt = grow(reach) & walk
        if nxt == reach:
            break
        reach = nxt
    print(f'\n从你这儿一圈一圈往外长、只长在能走的格子上：{step - 1} 圈后不再变，一共 {size(reach)} 格')
    print('\n幂集：{木头, 石头, 沙子} 的全部子集：')
    print('  ' + '  '.join('{' + '、'.join(p) + '}' for p in powerset(['木头', '石头', '沙子'])))
    a, b = set(members(T)), set(members(grow(T) & G))
    print(f'\n和 Python 自带的 set 对一对：树旁边的草有 {len(b)} 格，两种算法一样吗？{b == set(members(grow(T) & G))}；'
          f'整数版只占 {(ALL.bit_length() + 7) // 8} 个字节')
