# 第 17 步新写的代码
# 第 17 步：执行模型。一个查询拆成一串“算子”，每个算子都只会三件事：open、next、close。
# 上面的算子要一行，就向下面的算子要一行（火山模型）；再试试一次要一批、以及把查询直接写成 Python 代码。
NEXT = [0]          # 一共调了几次 next


class Op:
    kids = ()

    def open(self):
        for k in self.kids:
            k.open()

    def close(self):
        for k in self.kids:
            k.close()

    def tree(self, d=0):
        return '  ' * d + self.label + '\n' + ''.join(k.tree(d + 1) for k in self.kids)

    def __iter__(self):
        self.open()
        while True:
            r = self.next()
            if r is None:
                break
            yield r
        self.close()


class Scan(Op):
    def __init__(self, name, rows):
        self.rows, self.label = rows, '扫描 ' + name

    def open(self):
        self.i = 0

    def next(self):
        NEXT[0] += 1
        if self.i >= len(self.rows):
            return None
        self.i += 1
        return self.rows[self.i - 1]


class Filter(Op):
    def __init__(self, child, pred, text):
        self.kids, self.pred, self.label = (child,), pred, '筛选 ' + text

    def next(self):
        NEXT[0] += 1
        while True:
            r = self.kids[0].next()
            if r is None or self.pred(r):
                return r


class Project(Op):
    def __init__(self, child, fn, text):
        self.kids, self.fn, self.label = (child,), fn, '投影 ' + text

    def next(self):
        NEXT[0] += 1
        r = self.kids[0].next()
        return None if r is None else self.fn(r)


class HashJoin(Op):
    """open 时把左边（建表的一边）全部读进一个散列表；next 时从右边一行一行来探"""
    def __init__(self, build, probe, bk, pk, text):
        self.kids, self.bk, self.pk, self.label = (build, probe), bk, pk, '散列连接 ' + text

    def open(self):
        Op.open(self)
        self.table = {}
        while True:
            r = self.kids[0].next()
            if r is None:
                break
            self.table.setdefault(self.bk(r), []).append(r)
        self.pending = []

    def next(self):
        NEXT[0] += 1
        while not self.pending:
            s = self.kids[1].next()
            if s is None:
                return None
            self.pending = [r + s for r in self.table.get(self.pk(s), ())]
        return self.pending.pop(0)


class Sort(Op):
    """要排序就得先把下面的全部要来（物化），这里流水线断了"""
    def __init__(self, child, key, text, desc=False):
        self.kids, self.key, self.desc, self.label = (child,), key, desc, '排序 ' + text

    def open(self):
        Op.open(self)
        rows = []
        while True:
            r = self.kids[0].next()
            if r is None:
                break
            rows.append(r)
        self.rows, self.i = sorted(rows, key=self.key, reverse=self.desc), 0

    def next(self):
        NEXT[0] += 1
        if self.i >= len(self.rows):
            return None
        self.i += 1
        return self.rows[self.i - 1]


class HashAgg(Op):
    """分组聚合：也要先全部要来。aggs = [('COUNT', None) 或 ('AVG', 取值函数) …]"""
    def __init__(self, child, group, aggs, text):
        self.kids, self.group, self.aggs, self.label = (child,), group, aggs, '分组 ' + text

    def open(self):
        Op.open(self)
        g = {}
        while True:
            r = self.kids[0].next()
            if r is None:
                break
            g.setdefault(self.group(r), []).append(r)
        out = []
        for k, rs in g.items():
            vals = []
            for f, fn in self.aggs:
                xs = [fn(r) for r in rs] if fn else rs
                vals.append(len(xs) if f == 'COUNT' else sum(xs) if f == 'SUM' else sum(xs) / len(xs))
            out.append(k + tuple(vals))
        self.rows, self.i = out, 0

    def next(self):
        NEXT[0] += 1
        if self.i >= len(self.rows):
            return None
        self.i += 1
        return self.rows[self.i - 1]


class Limit(Op):
    def __init__(self, child, n):
        self.kids, self.n, self.label = (child,), n, '只要 %d 行' % n

    def open(self):
        Op.open(self)
        self.k = 0

    def next(self):
        NEXT[0] += 1
        if self.k >= self.n:
            return None
        self.k += 1
        return self.kids[0].next()


def run_ops(plan):
    NEXT[0] = 0
    return list(plan), NEXT[0]


def vector_sum(rows, lo, hi, batch=1024):
    """向量化：一次处理一批（这里一批 1024 行），每个算子一次干完一整批"""
    total = 0
    for i in range(0, len(rows), batch):
        b = rows[i:i + batch]                              # 扫描：一批
        b = [r for r in b if lo <= r[2] <= hi]             # 筛选：一整批一起筛
        total += sum(r[3] for r in b)                      # 聚合：一整批一起加
    return total


def compile_sum(lo, hi):
    """编译：把这个查询直接写成一段 Python 代码，再让 Python 把它变成可以运行的函数"""
    src = ('def q(rows):\n'
           '    total = 0\n'
           '    for r in rows:\n'
           '        if %d <= r[2] <= %d:\n'
           '            total += r[3]\n'
           '    return total\n') % (lo, hi)
    env = {}
    exec(src, env)
    return env['q'], src


def demo17():
    games = more_games(3000)
    plan = Sort(HashAgg(HashJoin(Scan('players', PLAYERS),
                                 Filter(Scan('games', games), lambda g: 10 <= g[2] <= 30, 'day BETWEEN 10 AND 30'),
                                 lambda p: p[0], lambda g: g[1], 'p.id = g.player'),
                        lambda r: (r[1],), [('COUNT', None), ('AVG', lambda r: r[7])], 'p.name，COUNT(*)，AVG(g.score)'),
                lambda r: r[0], 'p.name')
    print('SELECT p.name, COUNT(*), AVG(g.score) FROM players p JOIN games g ON p.id = g.player')
    print('  WHERE g.day BETWEEN 10 AND 30 GROUP BY p.name ORDER BY p.name\n')
    print('执行计划（下面的先干活，每个算子只会 open、next、close）：')
    print(plan.tree(1), end='')
    rows, calls = run_ops(plan)
    import sqlite3
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE p (id INT, name TEXT, hp INT, joined TEXT)')
    con.execute('CREATE TABLE g (id INT, player INT, day INT, score INT, steps INT)')
    con.executemany('INSERT INTO p VALUES (?,?,?,?)', PLAYERS)
    con.executemany('INSERT INTO g VALUES (?,?,?,?,?)', games)
    ref = con.execute('SELECT p.name, COUNT(*), AVG(g.score) FROM p JOIN g ON p.id = g.player '
                      'WHERE g.day BETWEEN 10 AND 30 GROUP BY p.name ORDER BY p.name').fetchall()
    for r in rows:
        print('  %s  %d 局  平均 %.2f' % r)
    print('一共调了 %d 次 next；和 SQLite 对答案：%s' % (calls, '一样' if [(a, b, round(c, 6)) for a, b, c in rows] ==
                                                [(a, b, round(c, 6)) for a, b, c in ref] else '不一样'))
    hi = Filter(Scan('games', games), lambda g: g[3] >= 95, 'score >= 95')
    r1, c1 = run_ops(Limit(hi, 5))
    r2, c2 = run_ops(Limit(Sort(Filter(Scan('games', games), lambda g: g[3] >= 95, 'score >= 95'), lambda g: -g[3], 'score DESC'), 5))
    print('\nLIMIT 5，前面没有排序：调了 %d 次 next 就停了（找到 5 局就够，后面的根本没读）' % c1)
    print('LIMIT 5，前面要按得分排序：调了 %d 次 next（排序得先把三千局全要来）' % c2)
    big = more_games(300000)
    lo, hi_ = 10, 30
    t = time.perf_counter()
    plan = HashAgg(Filter(Scan('games', big), lambda g: lo <= g[2] <= hi_, ''), lambda r: (), [('SUM', lambda r: r[3])], '')
    v1 = list(plan)[0][0]
    t1 = time.perf_counter() - t
    t = time.perf_counter()
    v2 = vector_sum(big, lo, hi_)
    t2 = time.perf_counter() - t
    q, src = compile_sum(lo, hi_)
    t = time.perf_counter()
    v3 = q(big)
    t3 = time.perf_counter() - t
    assert v1 == v2 == v3
    print('\n三十万局算 SUM(score) WHERE day BETWEEN 10 AND 30 = %d，三种做法：' % v1)
    print('  一次一行（火山）：%5.0f 毫秒' % (t1 * 1000))
    print('  一次一批（向量化）：%5.0f 毫秒' % (t2 * 1000))
    print('  编译成代码：%5.0f 毫秒（时间每次运行都会略有不同）' % (t3 * 1000))
    print('编译出来的代码是：')
    print(''.join('    ' + l + '\n' for l in src.strip().split('\n')), end='')


def demo():
    demo17()
