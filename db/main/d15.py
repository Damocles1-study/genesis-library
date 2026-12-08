# 第 15 步新写的代码
# 第 15 步：外部排序。内存只有 B 页，表有几百页：先一段一段排好写回磁盘（顺串），再几路归并。
import heapq


class Disk:
    """一块假的磁盘：几个“文件”，每个文件是一串 512 字节的页。读一页、写一页都记账。
    （和第 8 步的 Pager 一样按页计数，只是放在内存里，跑得快、不留下文件）"""
    def __init__(self):
        self.files, self.reads, self.writes, self.n = {}, 0, 0, 0
        self._cache = {}

    def new(self, tag='run'):
        self.n += 1
        return '%s%d' % (tag, self.n)

    def read_page(self, name, i):
        self.reads += 1
        key = (name, i, id(self.files[name][i]))
        if key not in self._cache:                  # 解码过的页记下来，只为了让 Python 跑得快；读的次数照记
            self._cache[key] = [r for s, r in Page(self.files[name][i]).rows()]
        return self._cache[key]

    def rows(self, name):
        """一页一页地读（同一时刻只占一页内存）"""
        for i in range(len(self.files[name])):
            yield from self.read_page(name, i)

    def npages(self, name):
        return len(self.files[name])

    def drop(self, name):
        del self.files[name]


class Writer:
    """输出缓冲：攒满一页才写一次盘"""
    def __init__(self, disk, name):
        self.disk, self.name, self.p = disk, name, Page()
        disk.files[name] = []

    def add(self, row):
        rec = encode_row(row)
        if self.p.insert(rec) is None:
            self.flush()
            self.p.insert(rec)

    def flush(self):
        if self.p.nslots:
            self.disk.files[self.name].append(bytes(self.p.b))
            self.disk.writes += 1
            self.p = Page()

    def close(self):
        self.flush()
        return self.name


def write_table(disk, rows, tag='t'):
    w = Writer(disk, disk.new(tag))
    for r in rows:
        w.add(r)
    return w.close()


def ext_sort(disk, src, B, key):
    """B 页内存的外部排序。第 0 趟：每次读 B 页、排好、写成一个顺串；
    以后每趟：B − 1 页当输入缓冲、1 页当输出缓冲，B − 1 路归并。返回 (结果文件, 趟数, 第 0 趟的顺串数)"""
    runs, N = [], disk.npages(src)
    for i in range(0, N, B):
        chunk = [r for j in range(i, min(i + B, N)) for r in disk.read_page(src, j)]
        chunk.sort(key=key)
        runs.append(write_table(disk, chunk, 'run'))
    first, passes = len(runs), 1
    while len(runs) > 1:
        nxt = []
        for i in range(0, len(runs), B - 1):
            group = runs[i:i + B - 1]
            w = Writer(disk, disk.new('run'))
            for r in heapq.merge(*(disk.rows(g) for g in group), key=key):
                w.add(r)
            nxt.append(w.close())
            for g in group:
                disk.drop(g)
        runs, passes = nxt, passes + 1
    return runs[0], passes, first


def sort_cost(N, B):
    """书上的公式：2N × (1 + ⌈log_{B−1} ⌈N/B⌉⌉)"""
    runs = math.ceil(N / B)
    p = 0
    while runs > 1:
        runs = math.ceil(runs / (B - 1)); p += 1
    return 2 * N * (1 + p), 1 + p


def replacement_runs(rows, M, key):
    """置换选择：内存里放 M 行的一个小顶堆；吐出最小的，读进下一行，
    新来的比刚吐出的还小，就留到下一个顺串。返回每个顺串的长度"""
    it = iter(rows)
    heap = [(key(r), i, r) for i, r in zip(range(M), it)]
    heapq.heapify(heap)
    lens, cur, later, cnt = [], 0, [], M
    last = None
    while heap or later:
        if not heap:
            lens.append(cur); cur = 0
            heap, later = later, []
            heapq.heapify(heap)
            last = None
        k, _, r = heapq.heappop(heap)
        last, cur = k, cur + 1
        nx = next(it, None)
        if nx is not None:
            cnt += 1
            item = (key(nx), cnt, nx)
            (heapq.heappush(heap, item) if item[0] >= last else later.append(item))
    lens.append(cur)
    return lens


def demo15():
    big = more_games(3000)
    disk = Disk()
    src = write_table(disk, big, 'games')
    N = disk.npages(src)
    print('三千局按得分排序（得分一样按局号）。表有 %d 页，每页约 %d 行' % (N, round(len(big) / N)))
    key = lambda r: (r[3], r[0])
    want = sorted(big, key=key)
    print('  %-8s %8s %6s %10s %12s' % ('内存几页', '第0趟顺串', '趟数', '实际读写页', '公式'))
    for B in (3, 5, 12, 50, 335):
        disk.reads = disk.writes = 0
        out, passes, first = ext_sort(disk, src, B, key)
        got = list(disk.rows(out))
        assert got == want
        disk.reads -= disk.npages(out)          # 刚才检查结果时读的不算
        cost, p2 = sort_cost(N, B)
        print('  B = %-5d %8d %6d %10d %12s' % (B, first, passes, disk.reads + disk.writes, '%d（%d 趟）' % (cost, p2)))
        disk.drop(out)
    print('  ← 每一趟都把整张表读一遍、写一遍；内存越大，趟数越少。B = 335 时一趟就排完（内存装得下整张表）')
    M = 5 * round(len(big) / N)
    for name, rows, k in [('按得分（乱的）', big, key), ('按局号（本来就排好了）', big, lambda r: r[0]),
                          ('按局号倒过来', big[::-1], lambda r: r[0])]:
        lens = replacement_runs(rows, M, k)
        print('置换选择，内存放 %d 行，%s：%d 个顺串，平均每个 %.0f 行（普通办法每个 %d 行，%d 个）' %
              (M, name, len(lens), sum(lens) / len(lens), M, math.ceil(len(rows) / M)))
    import sqlite3
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE g (id INT, player INT, day INT, score INT, steps INT)')
    con.executemany('INSERT INTO g VALUES (?,?,?,?,?)', big)
    ref = con.execute('SELECT * FROM g ORDER BY score, id').fetchall()
    print('和 SQLite 的 ORDER BY score, id 对答案：%s' % ('一样' if ref == want else '不一样'))


def demo():
    demo15()
