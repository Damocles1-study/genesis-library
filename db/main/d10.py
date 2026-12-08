# 第 10 步新写的代码
# 第 10 步：堆文件。一张表 = 一串页，行没有顺序，哪里有空放哪里；每一行有一个地址 RID =（页号, 槽号）。
class HeapFile:
    """每张表一个文件。打开时扫一遍每页的页头，记下还剩多少空（真实的数据库把它存成“空闲空间表”）"""
    def __init__(self, path, frames=8, policy='LRU', fresh=False):
        self.pager = Pager(path, fresh=fresh)
        self.bp = BufferPool(self.pager, frames, policy)
        self.free = {}
        for n in range(self.pager.npages()):
            self.free[n] = Page(self.pager.read(n)).free()

    def insert(self, row):
        rec = encode_row(row)
        need = len(rec) + 4
        n = next((k for k, f in self.free.items() if f >= need), None)
        if n is None:
            n = self.pager.allocate()
        p = self.bp.get(n, pin=True)
        s = p.insert(rec)
        if s is None:                     # 记的空闲数是估计（槽可能复用），真放不下就开新页
            self.bp.unpin(n)
            n = self.pager.allocate()
            p = self.bp.get(n, pin=True)
            s = p.insert(rec)
        self.free[n] = p.free()
        self.bp.unpin(n, dirty=True)
        return (n, s)

    def get(self, rid):
        n, s = rid
        r = self.bp.get(n).get(s)
        return None if r is None else decode_row(r)

    def delete(self, rid):
        n, s = rid
        p = self.bp.get(n, pin=True)
        p.delete(s)
        self.free[n] = p.free() + p.holes()
        self.bp.unpin(n, dirty=True)

    def update(self, rid, row):
        """放得下就原地改（槽号不变）；放不下就搬走，返回新的 RID（索引要跟着改）"""
        n, s = rid
        p = self.bp.get(n, pin=True)
        p.delete(s)
        rec = encode_row(row)
        if p.free() + p.holes() >= len(rec):
            s2 = p.insert(rec)
            self.free[n] = p.free()
            self.bp.unpin(n, dirty=True)
            return (n, s2)
        self.free[n] = p.free() + p.holes()
        self.bp.unpin(n, dirty=True)
        return self.insert(row)

    def scan(self):
        for n in range(self.pager.npages()):
            for s, r in self.bp.get(n).rows():
                yield (n, s), r

    def close(self):
        self.bp.flush_all()
        self.pager.close()


def demo10():
    path = os.path.join(DATA, 'games.tbl')
    big = more_games(3000)
    h = HeapFile(path, fresh=True)
    rids = [h.insert(r) for r in big]
    h.close()
    print('3000 局放进 games.tbl：%d 页；前三行的 RID：' % (os.path.getsize(path) // PAGE), rids[:3], '…… 最后一行：', rids[-1])
    h = HeapFile(path, frames=8)
    h.pager.reads = 0
    print('按 RID', rids[1233], '取第 1234 局：', h.get(rids[1233]), '读了 %d 页' % h.pager.reads)
    h.pager.reads = 0
    cnt, tot = 0, 0
    for rid, r in h.scan():
        if r[3] >= 95:
            cnt += 1
            tot += r[3]
    print('找出得分 ≥ 95 的局：%d 局；可是行没有顺序，只能整张表扫一遍，读了 %d 页' % (cnt, h.pager.reads))
    import sqlite3
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE g (id INT, player INT, day INT, score INT, steps INT)')
    con.executemany('INSERT INTO g VALUES (?,?,?,?,?)', big)
    print('  和 SQLite 对答案：', (cnt, tot) == con.execute('SELECT COUNT(*), SUM(score) FROM g WHERE score >= 95').fetchone())
    gone = rids[::3]
    for rid in gone:
        h.delete(rid)
    before = h.pager.npages()
    for i in range(500):
        h.insert((3001 + i, 1, 61, 50, 99))
    print('删掉三分之一（1000 局），再放进 500 局：文件还是 %d 页（原来 %d 页），新行填进了删出来的空' % (h.pager.npages(), before))
    r0 = rids[1]
    r1 = h.update(r0, (2, 1, 1, 77, 88))
    r2 = h.update(r1, (2, 1, 1, 77, 88, '这一局有一段很长很长的备注' * 3))
    print('改一行：放得下原地改', r0, '→', r1, '；变长了放不下就搬家', r1, '→', r2, '（指向它的索引都要改）')
    h.close()
    h = HeapFile(path)
    n = sum(1 for _ in h.scan())
    print('关掉再打开，扫一遍：%d 行（3000 − 1000 + 500）' % n)
    h.close()


def demo():
    demo10()
