# 第 19 步新写的代码
# 第 19 步：代价估计和连接顺序。优化器不能先把每种做法都跑一遍，只能“猜”每一步出来几行：
# 靠统计信息（行数、不同值个数、最小最大值、直方图）。再用动态规划挑一个连接顺序。


class Stats:
    def __init__(self, cols, rows, buckets=10):
        self.n, self.cols, self.col = len(rows), cols, {}
        for i, c in enumerate(cols):
            v = sorted(r[i] for r in rows if r[i] is not None)
            if not v or not isinstance(v[0], (int, float)):
                self.col[c] = {'V': len(set(v)), 'lo': None, 'hi': None}
                continue
            lo, hi = v[0], v[-1]
            w = (hi - lo + 1) / buckets
            width = [0] * buckets                      # 等宽直方图：每个桶的范围一样宽，数一数有几个
            for x in v:
                width[min(buckets - 1, int((x - lo) / w))] += 1
            depth = [v[min(len(v) - 1, (len(v) * j) // buckets)] for j in range(buckets)] + [hi]   # 等深：每个桶一样多行，记分界
            self.col[c] = {'V': len(set(v)), 'lo': lo, 'hi': hi, 'w': w, 'width': width, 'depth': depth}

    def eq(self, c):
        return 1 / self.col[c]['V']

    def rng(self, c, a, b, how='uniform'):
        """估计 a ≤ c ≤ b 的比例。uniform：只看最小最大值；width：用等宽直方图；depth：用等深直方图"""
        s = self.col[c]
        a, b = max(a, s['lo']), min(b, s['hi'])
        if a > b:
            return 0.0
        if how == 'uniform':
            return (b - a + 1) / (s['hi'] - s['lo'] + 1)
        if how == 'width':
            tot = 0
            for j, cnt in enumerate(s['width']):
                x0, x1 = s['lo'] + j * s['w'], s['lo'] + (j + 1) * s['w']
                ov = max(0, min(b + 1, x1) - max(a, x0))
                tot += cnt * ov / s['w']
            return tot / self.n
        d = s['depth']
        tot = 0
        for j in range(len(d) - 1):
            x0, x1 = d[j], d[j + 1] + (1 if j == len(d) - 2 else 0)
            if x1 <= x0:
                x1 = x0 + 1
            ov = max(0, min(b + 1, x1) - max(a, x0))
            tot += ov / (x1 - x0) / (len(d) - 1)
        return tot


def join_size(nr, ns, vr, vs):
    """连接 R.a = S.b 的估计：|R| × |S| / max(V(R,a), V(S,b))"""
    return nr * ns / max(vr, vs)


def demo19_stats(games):
    st = Stats(['id', 'player', 'day', 'score', 'steps'], games)
    print('games 的统计信息：%d 行；不同值个数' % st.n, ' '.join('%s %d' % (c, st.col[c]['V']) for c in st.cols))
    print('  得分的等宽直方图（0—100 分成 10 段，每段几局）：', st.col['score']['width'])
    print('  得分的等深直方图（每段 300 局，分界是）：', st.col['score']['depth'])
    cases = [('day BETWEEN 20 AND 22', lambda g: 20 <= g[2] <= 22, lambda h: st.rng('day', 20, 22, h)),
             ('score >= 95', lambda g: g[3] >= 95, lambda h: st.rng('score', 95, 100, h)),
             ('steps BETWEEN 20 AND 40', lambda g: 20 <= g[4] <= 40, lambda h: st.rng('steps', 20, 40, h)),
             ('player = 1', lambda g: g[1] == 1, lambda h: st.eq('player') if h == 'uniform' else st.rng('player', 1, 1, h)),
             ('day <= 10 AND id <= 500', lambda g: g[2] <= 10 and g[0] <= 500,
              lambda h: st.rng('day', 1, 10, h) * st.rng('id', 1, 500, h))]
    print('\n  %-26s %6s %8s %8s %8s' % ('条件', '实际', '只看最值', '等宽', '等深'))
    for text, f, est in cases:
        real = sum(1 for g in games if f(g))
        print('  %-26s %6d %8.0f %8.0f %8.0f' % (text, real, est('uniform') * st.n, est('width') * st.n, est('depth') * st.n))
    print('  ← player 不均匀（1、2、3 号各占四分之一），1/V 估成五分之一；最后一行 day 和 id 是一起变大的，')
    print('     把两个比例直接相乘（假设互不相干）估成 83，实际 500。等深直方图碰上只有五种值的列也会估偏')
    return st


def demo19_order(T):
    """四张表的连接顺序：只考虑左深树、不做积。代价 = 所有中间结果的行数加起来"""
    p = [r for r in T['players'].rows if r[1] == '小格']
    i = [r for r in T['items'].rows if r[1] == '煤']
    g, d = T['games'].rows, T['digs'].rows
    rel = {'p': p, 'g': g, 'd': d, 'i': i}
    stats = {a: Stats(T[n].cols, T[n].rows) for a, n in [('p', 'players'), ('g', 'games'), ('d', 'digs'), ('i', 'items')]}
    est_n = {'p': len(T['players'].rows) * stats['p'].eq('name'), 'i': len(T['items'].rows) * stats['i'].eq('name'),
             'g': len(g), 'd': len(d)}
    edges = {frozenset('pg'): ('p', 0, 'g', 1), frozenset('gd'): ('g', 0, 'd', 1), frozenset('di'): ('d', 4, 'i', 0)}
    V = {('p', 0): stats['p'].col['id']['V'], ('g', 1): stats['g'].col['player']['V'], ('g', 0): stats['g'].col['id']['V'],
         ('d', 1): stats['d'].col['game']['V'], ('d', 4): stats['d'].col['item']['V'], ('i', 0): stats['i'].col['id']['V']}

    def est(S):           # 一个集合连起来估计几行：基表行数相乘，每条连接边除以 max(V, V)
        n = 1.0
        for a in S:
            n *= est_n[a]
        for e, (a, ca, b, cb) in edges.items():
            if e <= S:
                n /= max(V[(a, ca)], V[(b, cb)])
        return n

    def connected(S, x):
        return any(frozenset((a, x)) in edges for a in S)

    best = {frozenset(a): (0.0, a) for a in rel}         # 动态规划：每个子集最便宜的左深顺序
    for size in range(2, 5):
        for S in itertools.combinations('pgdi', size):
            S = frozenset(S)
            for x in S:
                L = S - {x}
                if L in best and connected(L, x):
                    c = best[L][0] + est(S)
                    if S not in best or c < best[S][0]:
                        best[S] = (c, best[L][1] + x)

    def actual(order):     # 真的按这个顺序做散列连接，数中间结果
        cur, have, tot, sizes = [dict(zip(['%s%d' % (order[0], k) for k in range(len(rel[order[0]][0]))], r)) for r in rel[order[0]]], {order[0]}, 0, []
        for x in order[1:]:
            e = next(edges[frozenset((a, x))] for a in have if frozenset((a, x)) in edges)
            a, ca, b, cb = e
            mine, other = (cb, (a, ca)) if b == x else (ca, (b, cb))
            idx = {}
            for r in rel[x]:
                idx.setdefault(r[mine], []).append(r)
            cur = [dict(c, **{'%s%d' % (x, k): v for k, v in enumerate(r)}) for c in cur for r in idx.get(c['%s%d' % other], ())]
            have.add(x)
            tot += len(cur)
            sizes.append(len(cur))
        return tot, sizes

    orders = [o for o in itertools.permutations('pgdi') if all(connected(set(o[:k]), o[k]) for k in range(1, 4))]
    rows = []
    for o in orders:
        c = sum(est(frozenset(o[:k])) for k in range(2, 5))
        a, sizes = actual(o)
        rows.append((c, ''.join(o), a, sizes))
    rows.sort()
    names = {'p': 'players(小格)', 'g': 'games', 'd': 'digs', 'i': 'items(煤)'}
    print('\n四张表：players 只要小格（估 %.0f 行），items 只要煤（估 %.0f 行），games %d 行，digs %d 行' %
          (est_n['p'], est_n['i'], len(g), len(d)))
    print('不做积的左深顺序一共 %d 种（4! = 24 种里排掉了中途要做积的）：' % len(orders))
    print('  %-34s %10s %10s   各步实际行数' % ('顺序', '估的代价', '实际代价'))
    for c, o, a, sizes in rows:
        print('  %-34s %10.0f %10d   %s' % (' ⋈ '.join(names[x] for x in o), c, a, sizes))
    print('动态规划挑出来的：%s（估的代价 %.0f）' % (' ⋈ '.join(names[x] for x in best[frozenset('pgdi')][1]), best[frozenset('pgdi')][0]))


def demo19():
    T = tables18()
    demo19_stats(T['games'].rows)
    demo19_order(T)


def demo():
    demo19()
