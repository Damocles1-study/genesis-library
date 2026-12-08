# 第 20 步新写的代码
# 第 20 步：执行计划。把前面的零件装起来：表放在磁盘上的堆文件里，得分上有一个 B+ 树索引，
# 每条查询先估一估“扫全表”和“走索引”各要读几页，挑便宜的，用 EXPLAIN 说出来，再真的去读页。


class Param:
    def __init__(self, i):
        self.i = i


def bind(e, args):
    if isinstance(e, tuple):
        if len(e) == 2 and e[0] == 'val' and isinstance(e[1], Param):
            return ('val', args[e[1].i])
        return tuple(bind(x, args) for x in e)
    if isinstance(e, list):
        return [bind(x, args) for x in e]
    if isinstance(e, dict):
        return {k: bind(v, args) for k, v in e.items()}
    return e


class Engine:
    COLS = ['id', 'player', 'day', 'score', 'steps']

    def __init__(self, rows, frames=4):
        self.heap = HeapFile(os.path.join(DATA, 'games20.tbl'), frames=frames, fresh=True)
        rids = [self.heap.insert(r) for r in rows]
        self.heap.bp.flush_all()
        self.npages = self.heap.pager.npages()
        self.idx = {'id': bulk_load(sorted((r[0], rid) for r, rid in zip(rows, rids))),
                    'score': bulk_load(sorted(((r[3], r[0]), rid) for r, rid in zip(rows, rids)))}
        self.stats = Stats(self.COLS, rows)
        self.cache = {}

    def ranges(self, preds):
        """从 WHERE 的条件里找出“列 比较 常数”，变成每一列的 [下界, 上界]"""
        out = {}
        for p in preds:
            if p[0] == 'bin' and p[2][0] == 'col' and p[3][0] == 'val':
                c, op, v = p[2][1].split('.')[-1], p[1], p[3][1]
                lo, hi = out.get(c, (-10 ** 9, 10 ** 9))
                if op == '=':
                    lo, hi = max(lo, v), min(hi, v)
                elif op in ('>=', '>'):
                    lo = max(lo, v + (op == '>'))
                elif op in ('<=', '<'):
                    hi = min(hi, v - (op == '<'))
                out[c] = (lo, hi)
        return out

    def plan(self, q):
        preds = conj(q['where'])
        rg = self.ranges(preds)
        best = ('SCAN games', self.npages, None)
        for c, (lo, hi) in rg.items():
            if c not in self.idx:
                continue
            t = self.idx[c]
            est = self.stats.n * (self.stats.eq(c) if lo == hi else self.stats.rng(c, lo, hi))
            if c == 'id':        # 堆文件是按局号顺序放的：局号挨着的行在同一页（聚簇）
                cost = t.height() + math.ceil(est / (self.stats.n / self.npages))
                txt = 'SEARCH games USING INTEGER PRIMARY KEY (%s)' % ('id=?' if lo == hi else 'id>? AND id<?')
            else:                # 得分挨着的行散在各页：最坏每找到一行读一页
                cost = t.height() + est
                txt = 'SEARCH games USING INDEX idx_score (%s)' % ('score=?' if lo == hi else 'score>? AND score<?')
            if cost < best[1]:
                best = (txt, cost, (c, lo, hi))
        return {'q': q, 'preds': preds, 'how': best}

    def execute(self, pl, force=None):
        how = force if force is not None else pl['how']
        self.heap.bp = BufferPool(self.heap.pager, self.heap.bp.cap)     # 每条查询都从冷的缓冲池开始
        self.heap.pager.reads = 0
        visits0 = 0
        if how[2] is None:
            rows = [r for rid, r in self.heap.scan()]
        else:
            c, lo, hi = how[2]
            t = self.idx[c]
            t.visits = 0
            hits = t.range(lo, hi) if c == 'id' else t.range((lo, -1), (hi, 10 ** 9))
            visits0 = t.visits
            rows = [self.heap.get(rid) for k, rid in hits]
        out = [r for r in rows if all(ev(p, Env(['games.' + c for c in self.COLS], r)) is True for p in pl['preds'])]
        return out, self.heap.pager.reads + visits0

    def run(self, sql, args=()):
        """预编译：同一句 SQL（用 ? 占位）只分析、只做计划一次，以后直接换上参数"""
        if sql not in self.cache:
            p = Parser(sql)
            p.params, p.np = [Param(i) for i in range(sql.count('?'))], 0
            self.cache[sql] = p.select()
        q = bind(self.cache[sql], list(args))
        return self.execute(self.plan(q))[0]


def demo20():
    games = more_games(3000)
    eng = Engine(games)
    print('games 放在磁盘上：%d 页；B+ 树索引：id（高 %d）、score（高 %d）；缓冲池 4 页，每条查询从空的开始' %
          (eng.npages, eng.idx['id'].height(), eng.idx['score'].height()))
    import sqlite3
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE games (id INTEGER PRIMARY KEY, player INT, day INT, score INT, steps INT)')
    con.executemany('INSERT INTO games VALUES (?,?,?,?,?)', games)
    con.execute('CREATE INDEX idx_score ON games(score)')
    con.execute('ANALYZE')
    sqls = ['SELECT * FROM games WHERE id = 1234',
            'SELECT * FROM games WHERE id BETWEEN 100 AND 400',
            'SELECT * FROM games WHERE score >= 99',
            'SELECT * FROM games WHERE score >= 80',
            'SELECT * FROM games WHERE day = 7 AND score = 100',
            'SELECT * FROM games WHERE steps < 25']
    for sql in sqls:
        pl = eng.plan(Parser(sql).select())
        out, reads = eng.execute(pl)
        _, scan_reads = eng.execute(pl, force=('SCAN games', 0, None))
        ref = con.execute(sql).fetchall()
        sq = ' / '.join(r[-1] for r in con.execute('EXPLAIN QUERY PLAN ' + sql).fetchall())
        print('\n' + sql)
        print('  岛库的计划：%s（估 %.0f 页）→ 实际读 %d 页；%d 行，和 SQLite %s' %
              (pl['how'][0], pl['how'][1], reads, len(out), '一样' if sorted(out) == sorted(ref) else '不一样'))
        if pl['how'][2] is not None:
            print('  要是硬扫全表：读 %d 页' % scan_reads)
        print('  SQLite 的计划：%s' % sq)
    print('\n得分下限越来越低，走索引什么时候不划算了？（每找到一行最坏读一页）')
    print('  %-14s %6s %10s %10s   %s' % ('条件', '行数', '走索引', '扫全表', '岛库挑'))
    for lo in (100, 98, 96, 94, 92, 90, 88, 85):
        pl = eng.plan(Parser('SELECT * FROM games WHERE score >= %d' % lo).select())
        idx_how = ('', 0, ('score', lo, 10 ** 9))
        out, r_idx = eng.execute(pl, force=idx_how)
        _, r_scan = eng.execute(pl, force=('SCAN games', 0, None))
        print('  score >= %-5d %6d %10d %10d   %s' % (lo, len(out), r_idx, r_scan, '索引' if pl['how'][2] else '全表'))
    t = time.perf_counter()
    for k in range(1, 2001):
        eng.cache.clear()
        eng.run('SELECT * FROM games WHERE id = ?', (k,))
    t1 = time.perf_counter() - t
    t = time.perf_counter()
    for k in range(1, 2001):
        eng.run('SELECT * FROM games WHERE id = ?', (k,))
    t2 = time.perf_counter() - t
    print('\n按局号查两千次：每次重新分析 SQL %.0f 毫秒；预编译（分析一次，以后只换参数）%.0f 毫秒' % (t1 * 1000, t2 * 1000))
    eng.heap.close()


def demo():
    demo20()
