# 第 11 步新写的代码
# ---------- 第 11 步 · 走遍每条路 ----------
# 岛上有几个地方，地方之间有路。能不能每条路恰好走一次？欧拉在 1736 年给出了答案：看每个地方连着几条路。
PLACES = ['家', '树林', '石场', '沙滩', '湖边', '码头']
ROADS = [('家', '树林'), ('家', '石场'), ('家', '湖边'), ('树林', '石场'), ('树林', '沙滩'),
         ('石场', '湖边'), ('沙滩', '码头'), ('湖边', '码头'), ('树林', '湖边')]


def degrees(V, E):
    d = {v: 0 for v in V}
    for a, b in E:
        d[a] += 1
        d[b] += 1
    return d


def euler_path(V, E):
    """希尔霍尔策算法：奇数度的点有 0 个或 2 个才有欧拉路；从奇数点出发，走不动就退回来接上"""
    d = degrees(V, E)
    odd = [v for v in V if d[v] % 2]
    if len(odd) not in (0, 2):
        return None
    adj = {v: [] for v in V}
    for i, (a, b) in enumerate(E):
        adj[a].append((b, i))
        adj[b].append((a, i))
    used, stack, path = [False] * len(E), [odd[0] if odd else V[0]], []
    while stack:
        v = stack[-1]
        while adj[v] and used[adj[v][-1][1]]:
            adj[v].pop()
        if adj[v]:
            w, i = adj[v].pop()
            used[i] = True
            stack.append(w)
        else:
            path.append(stack.pop())
    return path[::-1]


def two_color(V, E):
    """二分图检查：广度优先，邻居涂另一种颜色；碰到同色的邻居就不是二分图"""
    adj = {v: [] for v in V}
    for a, b in E:
        adj[a].append(b)
        adj[b].append(a)
    col = {}
    for s in V:
        if s in col:
            continue
        col[s] = 0
        q = deque([s])
        while q:
            v = q.popleft()
            for w in adj[v]:
                if w not in col:
                    col[w] = 1 - col[v]; q.append(w)
                elif col[w] == col[v]:
                    return None, (v, w)
    return col, None


def regions():
    """按地形把岛分成一片一片（第 5 步的等价类，这里用广度优先，快得多），返回 {格子: 片号}"""
    rid, k = {}, 0
    for c in cells():
        if c in rid:
            continue
        t = tile(*c)
        q = deque([c]); rid[c] = k
        while q:
            v = q.popleft()
            for n in nbrs(*v):
                if 0 <= n[0] < W and 0 <= n[1] < H and n not in rid and tile(*n) == t:
                    rid[n] = k; q.append(n)
        k += 1
    return rid, k


def color_graph(n, edges, k):
    """回溯：用不超过 k 种颜色给 n 个点涂色，相邻的不同色"""
    adj = [set() for _ in range(n)]
    for a, b in edges:
        adj[a].add(b); adj[b].add(a)
    order = sorted(range(n), key=lambda v: -len(adj[v]))
    col = [-1] * n

    def go(i):
        if i == n:
            return True
        v = order[i]
        for c in range(k):
            if all(col[w] != c for w in adj[v]):
                col[v] = c
                if go(i + 1):
                    return True
        col[v] = -1
        return False
    return col if go(0) else None


def spanning_trees(V, E):
    """挨个试：从 E 里挑 |V| − 1 条边，连通而且没有圈的就是一棵生成树"""
    cnt = 0
    for es in itertools.combinations(E, len(V) - 1):
        parent = {v: v for v in V}

        def find(x):
            while parent[x] != x:
                x = parent[x]
            return x
        ok = True
        for a, b in es:
            ra, rb = find(a), find(b)
            if ra == rb:
                ok = False; break
            parent[ra] = rb
        cnt += ok
    return cnt


def demo():
    print('第 11 步 · 走遍每条路')
    d = degrees(PLACES, ROADS)
    print('\n岛上的路：', '，'.join(f'{a}—{b}' for a, b in ROADS))
    print('  每个地方连着几条路：', '，'.join(f'{v} {d[v]}' for v in PLACES))
    print(f'  度数加起来 {sum(d.values())} = 2 × 路数 {len(ROADS)}（握手定理）')
    p = euler_path(PLACES, ROADS)
    print('  奇数度的地方：', [v for v in PLACES if d[v] % 2], '→ 欧拉路：', ' → '.join(p) if p else '没有')
    more = ROADS + [('沙滩', '湖边')]
    print('  再修一条“沙滩—湖边”：奇数度的地方', [v for v in PLACES if degrees(PLACES, more)[v] % 2], '→', '有欧拉路' if euler_path(PLACES, more) else '没有欧拉路（奇数度的地方有 4 个）')
    walk = [c for c in cells() if tile(*c) in '.:']
    ws = set(walk)
    E = [(a, b) for a in walk for b in nbrs(*a) if b in ws and a < b]
    col, bad = two_color(walk, E)
    print(f'\n岛上能走的格子当成图：{len(walk)} 个点、{len(E)} 条边。二分图吗？{"是：像国际象棋盘一样涂两种颜色" if col else "不是"}')
    tri = [('a', 'b'), ('b', 'c'), ('c', 'a')]
    print('  三角形 a—b—c—a 是二分图吗？', '是' if two_color(['a', 'b', 'c'], tri)[0] else f'不是，{two_color(["a", "b", "c"], tri)[1]} 两头同色（奇数长的圈）')
    rid, n = regions()
    adjr = {(min(rid[a], rid[b]), max(rid[a], rid[b])) for a in cells() for b in nbrs(*a) if 0 <= b[0] < W and 0 <= b[1] < H and rid[a] != rid[b]}
    for k in (2, 3, 4):
        c = color_graph(n, adjr, k)
        print(f'  岛按地形分成 {n} 片，相邻的 {len(adjr)} 对片涂不同颜色：{k} 种颜色' + ('够了' if c else '不够'))
        if c:
            show(lambda x, y: 'ABCD'[c[rid[(x, y)]]])
            break
    K4 = ['1', '2', '3', '4']
    print(f'\n4 个点两两相连（K₄）有几棵生成树？挨个试：{spanning_trees(K4, list(itertools.combinations(K4, 2)))}，凯莱公式 4^(4−2) = {4 ** 2}')
    print(f'  岛上的路网有几棵生成树？{spanning_trees(PLACES, ROADS)}')
