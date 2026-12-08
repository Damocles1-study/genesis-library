# 第 13 步新写的代码
# 第 13 步：LSM 树。写的时候不去改磁盘上的页，先记在内存里，攒满了一次性顺序写成一个排好序的文件；
# 文件多了在后台合并。写得快，读的时候要多看几个文件，靠布隆过滤器少看几个。
import hashlib
TOMB = '__删掉了__'


class Bloom:
    """布隆过滤器：m 位、k 个散列。说“没有”就一定没有，说“可能有”有时是假的"""
    def __init__(self, n, bits_per_key=10):
        self.m = max(8, n * bits_per_key)
        self.k = max(1, round(bits_per_key * math.log(2)))
        self.bits = bytearray((self.m + 7) // 8)

    def _hs(self, key):
        d = hashlib.blake2b(repr(key).encode('utf-8'), digest_size=16).digest()
        a, b = int.from_bytes(d[:8], 'little'), int.from_bytes(d[8:], 'little') | 1
        return [(a + i * b) % self.m for i in range(self.k)]

    def add(self, key):
        for h in self._hs(key):
            self.bits[h >> 3] |= 1 << (h & 7)

    def may(self, key):
        return all(self.bits[h >> 3] >> (h & 7) & 1 for h in self._hs(key))


class SSTable:
    """排好序、写好就不再改的一个文件：每 BLOCK 个键一块，另有每块第一个键的“稀疏索引”和布隆过滤器"""
    BLOCK = 32

    def __init__(self, items, bits=10):
        self.items = items
        self.fence = [items[i][0] for i in range(0, len(items), self.BLOCK)]
        self.bloom = Bloom(len(items), bits) if bits else None
        if self.bloom:
            for k, _ in items:
                self.bloom.add(k)

    def get(self, key, stats):
        if self.bloom and not self.bloom.may(key):
            stats['跳过'] += 1
            return None
        b = bisect_right(self.fence, key) - 1
        if b < 0:
            return None
        stats['读块'] += 1
        blk = self.items[b * self.BLOCK:(b + 1) * self.BLOCK]
        i = bisect_left(blk, (key,))
        if i < len(blk) and blk[i][0] == key:
            return blk[i][1]
        return None


def merge(runs):
    """几个排好序的文件合成一个：同一个键，新的盖旧的（runs 从新到旧）"""
    out = {}
    for run in reversed(runs):
        for k, v in run.items:
            out[k] = v
    return sorted(out.items())


class LSM:
    """分层合并：内存表满了写成第 0 层的一个文件；第 0 层超过 4 个文件就整层合进第 1 层；
    第 i 层（i ≥ 1）只有一个排好序的大文件，容量是上一层的 T 倍，满了就合进下一层"""
    def __init__(self, mem=256, T=4, bits=10):
        self.mem_cap, self.T, self.bits = mem, T, bits
        self.mem = {}
        self.l0 = []                 # 新的在前
        self.levels = []             # levels[0] 是第 1 层
        self.user = self.written = 0

    def put(self, k, v):
        self.user += 1
        self.mem[k] = v
        if len(self.mem) >= self.mem_cap:
            self.flush()

    def delete(self, k):
        self.put(k, TOMB)

    def flush(self):
        if not self.mem:
            return
        t = SSTable(sorted(self.mem.items()), self.bits)
        self.written += len(t.items)
        self.l0.insert(0, t)
        self.mem = {}
        if len(self.l0) > 4:
            self.compact(0)

    def compact(self, i):
        if i == 0:
            src = self.l0
            self.l0 = []
        else:
            src = [self.levels[i - 1]]
            self.levels[i - 1] = None
        if len(self.levels) <= i:
            self.levels.append(None)
        dst = self.levels[i]
        items = merge(src + ([dst] if dst else []))
        if i + 1 == len(self.levels) and all(x is None for x in self.levels[i + 1:]):
            items = [(k, v) for k, v in items if v != TOMB]    # 最底层：墓碑可以扔掉了
        t = SSTable(items, self.bits)
        self.written += len(items)
        self.levels[i] = t
        if len(items) > self.mem_cap * 4 * self.T ** (i + 1):
            self.compact(i + 1)

    def get(self, k, stats=None):
        stats = stats if stats is not None else {'跳过': 0, '读块': 0}
        if k in self.mem:
            v = self.mem[k]
            return None if v == TOMB else v
        for t in self.l0 + [x for x in self.levels if x]:
            v = t.get(k, stats)
            if v is not None:
                return None if v == TOMB else v
        return None

    def files(self):
        return len(self.l0) + sum(1 for x in self.levels if x)


def demo13():
    n, bpk = 20000, 10
    bl = Bloom(n, bpk)
    for i in range(n):
        bl.add(('有', i))
    fp = sum(bl.may(('没有', i)) for i in range(20000)) / 20000
    print('布隆过滤器：%d 个键，每个键 %d 位，%d 个散列函数' % (n, bpk, bl.k))
    print('  实测误报率 %.2f%%，公式 (1 − e^(−kn/m))^k 算出来 %.2f%%' % (100 * fp, 100 * (1 - math.exp(-bl.k * n / bl.m)) ** bl.k))
    rnd = random.Random(13)
    db, ref = LSM(), {}
    for i in range(30000):
        k = rnd.randint(1, 8000)
        if rnd.random() < 0.05:
            db.delete(k)
            ref.pop(k, None)
        else:
            db.put(k, i)
            ref[k] = i
    assert all(db.get(k) == ref.get(k) for k in range(1, 8001))
    print('\n随机写 3 万次（8000 个不同的键，5% 是删除）：和字典逐个对答案，都对')
    print('  现在：内存表 %d 个键，第 0 层 %d 个文件，下面各层：%s' %
          (len(db.mem), len(db.l0), [len(x.items) if x else 0 for x in db.levels]))
    print('  用户写了 %d 个键值，实际写进文件 %d 个：写放大 %.1f 倍（但全是顺序写、整块写）' % (db.user, db.written, db.written / db.user))
    for bits in (10, 0):
        d2 = LSM(bits=bits)
        r2 = random.Random(13)
        for i in range(30000):
            d2.put(r2.randint(1, 8000), i)
        st = {'跳过': 0, '读块': 0}
        for k in range(8001, 10001):
            d2.get(k, st)
        print('  找 2000 个不存在的键，%s：读了 %d 块，%d 次被过滤器挡掉' % ('有布隆过滤器' if bits else '没有过滤器', st['读块'], st['跳过']))
    t = BPTree()
    bp = BufferPool(None, 16, 'LRU')
    leaf_of = {}
    r3 = random.Random(13)
    writes = 0
    for i in range(30000):
        k = r3.randint(1, 8000)
        t.insert(k, i)
        n = t._leaf(k)
        pid = id(n)
        if pid not in leaf_of:
            leaf_of[pid] = len(leaf_of)
        before = bp.misses
        bp.get(leaf_of[pid])
        if bp.misses > before:
            writes += 1
    print('同样的写入换成 B+ 树、只有 16 个页框：大约要写 %d 页、每页 %d 字节，平均写一个键值写了 %.0f 字节（都是随机写）' %
          (writes, PAGE, writes * PAGE / 30000))
    print('LSM 写一个键值平均写 %.0f 字节（一个键值约 20 字节 × 写放大）' % (20 * db.written / db.user))


def demo():
    demo13()
