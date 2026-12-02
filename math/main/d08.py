# 第 8 步新写的代码
# ---------- 第 8 步 · 数路径 ----------
# 从你这儿到那棵树，只往右、往下走，有多少条路？一条一条数太慢；排列组合一下就算出来。
def fact(n):
    r = 1
    for k in range(2, n + 1):
        r *= k
    return r


def perm(n, k):
    """排列：从 n 个里挑 k 个排成一排"""
    r = 1
    for i in range(n, n - k, -1):
        r *= i
    return r


def comb(n, k):
    """组合：从 n 个里挑 k 个，不管顺序"""
    if k < 0 or k > n:
        return 0
    return perm(n, k) // fact(k)


def pascal(rows):
    """帕斯卡三角（杨辉三角）：每个数是它肩上两个数之和"""
    r = [1]
    out = [r]
    for _ in range(rows - 1):
        r = [1] + [r[i] + r[i + 1] for i in range(len(r) - 1)] + [1]
        out.append(r)
    return out


def paths_grid(dx, dy):
    """一张空白方格纸上，只往右和往下，走 dx 步右、dy 步下：一步一步填表"""
    t = [[1] * (dx + 1) for _ in range(dy + 1)]
    for y in range(1, dy + 1):
        for x in range(1, dx + 1):
            t[y][x] = t[y - 1][x] + t[y][x - 1]
    return t[dy][dx]


def shortest_paths(src, dst, ok):
    """岛上从 src 到 dst 的最短路有几条：广度优先，每一格记“最短距离”和“有几条最短路”"""
    dist, ways = {src: 0}, {src: 1}
    q = deque([src])
    while q:
        c = q.popleft()
        for n in nbrs(*c):
            if not ok(*n):
                continue
            if n not in dist:
                dist[n], ways[n] = dist[c] + 1, ways[c]
                q.append(n)
            elif dist[n] == dist[c] + 1:
                ways[n] += ways[c]
    return dist.get(dst), ways.get(dst, 0)


def demo():
    print('第 8 步 · 数路径')
    print('\n帕斯卡三角（第 n 行第 k 个就是 C(n, k)）：')
    for r in pascal(8):
        print('  ' + ' '.join(f'{v:>3}' for v in r).center(48))
    me, tree = start(), (12, 5)
    dx, dy = tree[0] - me[0], tree[1] - me[1]
    print(f'\n从你 {me} 到树 {tree}：要往右 {dx} 步、往下 {dy} 步，一共 {dx + dy} 步。')
    print(f'  在空白方格纸上，只往右往下的路：C({dx + dy}, {dy}) = {comb(dx + dy, dy)}，一格一格填表也是 {paths_grid(dx, dy)}')
    d, w = shortest_paths(me, (11, 5), lambda x, y: tile(x, y) in '.:')
    print(f'  在岛上（只走草和沙）走到树左边那格 (11, 5)：最短 {d} 步，最短的路有 {w} 条')
    print('\n几种数法：')
    print(f'  4 位数字密码：10⁴ = {10 ** 4} 种；4 位小写字母：26⁴ = {26 ** 4} 种')
    print(f'  5 个人排队：5! = {fact(5)} 种；从 10 种方块里挑 3 种排成一排：P(10, 3) = {perm(10, 3)}')
    print(f'  从 10 种方块里挑 3 种（不管顺序）：C(10, 3) = {comb(10, 3)}')
    brute = len({tuple(sorted(c)) for c in itertools.product(range(5), repeat=3)})
    print(f'  从 5 种东西里挑 3 个，可以重复：C(5 + 3 − 1, 3) = {comb(7, 3)}，挨个数也是 {brute}')
    n = 5 ** (W * H)
    print(f'  每格 5 种地形，16 × 10 的地图一共有 5¹⁶⁰ 种：这个数有 {len(str(n))} 位')
    print(f'  二项式定理：(1 + 1)⁸ = C(8,0) + … + C(8,8) = {sum(comb(8, k) for k in range(9))} = 2⁸')
