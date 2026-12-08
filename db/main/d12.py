# 第 12 步新写的代码
# 第 12 步：散列索引。算一下键的散列值，直接跳到那一桶：等值查找一两页就到，可是不能按范围找。
import zlib


def hkey(k):
    """固定的散列函数（Python 自带的 hash 每次运行都不一样，存到磁盘上不能用）"""
    return zlib.crc32(repr(k).encode('utf-8'))


class Extendible:
    """可扩展散列：目录有 2^全局深度 格，指向桶；桶满了就分裂，必要时目录翻倍"""
    def __init__(self, cap):
        self.cap, self.gd = cap, 0
        self.dir = [{'ld': 0, 'items': {}}]
        self.splits = self.doubles = 0

    def _b(self, k):
        return self.dir[hkey(k) & ((1 << self.gd) - 1)]

    def get(self, k):
        return self._b(k)['items'].get(k)

    def put(self, k, v):
        b = self._b(k)
        if k in b['items'] or len(b['items']) < self.cap:
            b['items'][k] = v
            return
        if b['ld'] == self.gd:                    # 桶的深度追上目录了：目录翻倍
            self.dir = self.dir + self.dir
            self.gd += 1
            self.doubles += 1
        b0, b1 = {'ld': b['ld'] + 1, 'items': {}}, {'ld': b['ld'] + 1, 'items': {}}
        bit = 1 << b['ld']
        for kk, vv in b['items'].items():
            (b1 if hkey(kk) & bit else b0)['items'][kk] = vv
        for i in range(len(self.dir)):
            if self.dir[i] is b:
                self.dir[i] = b1 if i & bit else b0
        self.splits += 1
        self.put(k, v)

    def buckets(self):
        return len({id(b) for b in self.dir})


class Linear:
    """线性散列：桶按顺序一个一个分裂（分裂指针 p），不管满的是哪一桶；溢出的先挂在溢出页上"""
    def __init__(self, cap, n0=4):
        self.cap, self.n0, self.level, self.p = cap, n0, 0, 0
        self.b = [[] for _ in range(n0)]
        self.count = 0

    def _i(self, k):
        h = hkey(k)
        i = h % (self.n0 << self.level)
        if i < self.p:
            i = h % (self.n0 << (self.level + 1))
        return i

    def get(self, k):
        return next((v for kk, v in self.b[self._i(k)] if kk == k), None)

    def put(self, k, v):
        self.b[self._i(k)].append((k, v))
        self.count += 1
        if self.count > 0.8 * self.cap * len(self.b):          # 装填因子超过 0.8 就分裂一桶
            old = self.b[self.p]
            self.b.append([])
            self.b[self.p] = []
            self.p += 1
            if self.p == self.n0 << self.level:
                self.level += 1
                self.p = 0
            for kk, vv in old:
                self.b[self._i(kk)].append((kk, vv))

    def pages(self):
        return sum(max(1, -(-len(x) // self.cap)) for x in self.b)


def demo12():
    e = Extendible(2)
    print('桶里最多放 2 个键，依次放进 8 个名字：')
    for name in ['小格', '豆子', '舅舅', '阿木', '米粒', '小满', '大块头', '小雨']:
        e.put(name, 1)
        print('  放进 %-4s 全局深度 %d，目录 %d 格，%d 个桶' % (name, e.gd, len(e.dir), e.buckets()))
    print('  目录：', ' '.join('%s:%s' % (format(i, '0%db' % e.gd), '/'.join(e.dir[i]['items'])) for i in range(len(e.dir))))
    big = more_games(3000)
    e = Extendible(36)
    for r in big:
        e.put(r[0], r)
    assert all(e.get(r[0]) == r for r in big)
    print('\n3000 局按局号放进可扩展散列（一桶一页，36 个键）：全局深度 %d，目录 %d 格，%d 个桶，平均装满 %.0f%%' %
          (e.gd, len(e.dir), e.buckets(), 100 * 3000 / (36 * e.buckets())))
    print('  找第 1234 局：目录在内存里，只读 1 页：', e.get(1234))
    lin = Linear(36)
    for r in big:
        lin.put(r[0], r)
    assert all(lin.get(r[0]) == r for r in big)
    print('线性散列：%d 个桶，加上溢出页一共 %d 页；它不需要目录，一次只分裂一桶' % (len(lin.b), lin.pages()))
    print('  找“局号 1000 到 1010”：散列把相邻的键打散到各处，只能每一桶都看：', lin.pages(), '页（B+ 树只要 3 页左右）')
    bad = [k for k in range(100000) if hkey(k) & 1023 == hkey(0) & 1023][:3]
    worst = Extendible(2)
    for k in bad:
        worst.put(k, 1)
    print('  最坏的情况：三个键 %s 的散列值最低 10 位都一样，桶里只能放 2 个，' % bad)
    print('  于是分裂 %d 次、目录翻到 %d 格才分开（都是同一个键时永远分不开，只能挂溢出页）' % (worst.splits, len(worst.dir)))


def demo():
    demo12()
