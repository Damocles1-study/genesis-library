# 第 9 步新写的代码
# 第 9 步：缓冲池。内存里留几格“页框”，读过的页先放着；下次再要，就不用去磁盘了。
class BufferPool:
    """frames 个页框。policy：LRU（最久没用的出去）、FIFO、CLOCK（转圈给第二次机会）、MRU、LRU2（看倒数第二次访问）"""
    def __init__(self, pager, frames, policy='LRU'):
        self.pager, self.cap, self.policy = pager, frames, policy
        self.pages = {}          # 页号 → Page（模拟时是 None）
        self.dirty, self.pins = set(), {}
        self.t = 0
        self.last = {}           # 页号 → 最近一次访问的时刻
        self.hist = {}           # 页号 → 最近两次访问的时刻（LRU2 用）
        self.loaded = {}         # 页号 → 调进来的时刻（FIFO 用）
        self.ring, self.ref, self.hand = [], {}, 0   # CLOCK：一圈页框、引用位、指针
        self.hits = self.misses = self.flushes = 0

    def victim(self):
        cand = [n for n in self.pages if not self.pins.get(n)]
        if not cand:
            raise RuntimeError('所有页框都被钉住了，没法腾地方')
        if self.policy == 'LRU':
            return min(cand, key=lambda n: self.last[n])
        if self.policy == 'MRU':
            return max(cand, key=lambda n: self.last[n])
        if self.policy == 'FIFO':
            return min(cand, key=lambda n: self.loaded[n])
        if self.policy == 'LRU2':      # 只来过一次的先走；都来过两次，倒数第二次最早的走
            return min(cand, key=lambda n: (self.hist[n][0] if len(self.hist[n]) > 1 else -1, self.last[n]))
        if self.policy == 'CLOCK':
            while True:
                n = self.ring[self.hand]
                if self.pins.get(n):
                    pass
                elif self.ref[n]:
                    self.ref[n] = 0
                else:
                    return n
                self.hand = (self.hand + 1) % len(self.ring)
        raise ValueError(self.policy)

    def evict(self, n):
        if n in self.dirty:
            self.pager.write(n, bytes(self.pages[n].b))
            self.dirty.discard(n)
            self.flushes += 1
        del self.pages[n]
        if self.policy == 'CLOCK':
            i = self.ring.index(n)
            self.ring.pop(i)
            if self.hand > i:
                self.hand -= 1
            if self.ring:
                self.hand %= len(self.ring)

    def get(self, n, pin=False):
        self.t += 1
        if n in self.pages:
            self.hits += 1
        else:
            self.misses += 1
            if len(self.pages) >= self.cap:
                self.evict(self.victim())
            self.pages[n] = Page(self.pager.read(n)) if self.pager else None
            self.loaded[n] = self.t
            if self.policy == 'CLOCK':
                self.ring.insert(self.hand, n)
                self.hand = (self.hand + 1) % len(self.ring)
        self.last[n] = self.t
        self.hist[n] = (self.hist.get(n, ()) + (self.t,))[-2:]
        self.ref[n] = 1
        if pin:
            self.pins[n] = self.pins.get(n, 0) + 1
        return self.pages[n]

    def unpin(self, n, dirty=False):
        self.pins[n] -= 1
        if dirty:
            self.dirty.add(n)

    def mark_dirty(self, n):
        self.dirty.add(n)

    def flush_all(self):
        for n in sorted(self.dirty):
            self.pager.write(n, bytes(self.pages[n].b))
            self.flushes += 1
        self.dirty.clear()

    def rate(self):
        return self.hits / max(1, self.hits + self.misses)


def opt_hits(trace, frames):
    """最理想的替换（OPT）：赶走“以后最晚才会再用到”的那一页。要知道未来，只能拿来当标尺"""
    nxt, pos = [0] * len(trace), {}
    for i in range(len(trace) - 1, -1, -1):
        nxt[i] = pos.get(trace[i], 10 ** 9)
        pos[trace[i]] = i
    have, hits = {}, 0
    for i, n in enumerate(trace):
        if n in have:
            hits += 1
        elif len(have) >= frames:
            out = max(have, key=lambda k: have[k])
            del have[out]
        have[n] = nxt[i]
    return hits / len(trace)


def traces():
    rnd = random.Random(9)
    hot = [rnd.choice(range(10)) if rnd.random() < 0.8 else rnd.choice(range(10, 200)) for _ in range(6000)]
    scan = list(range(200, 300)) * 6
    mix = []
    for k in range(6):                    # 点查询里时不时夹一次全表扫描
        mix += [rnd.choice(range(10)) if rnd.random() < 0.8 else rnd.choice(range(10, 200)) for _ in range(800)]
        mix += list(range(200, 300))
    return {'八成访问落在 10 页上': hot, '反复扫描 100 页': scan, '点查询中间夹着扫描': mix}


def demo9():
    print('三种访问模式，20 个页框，各种替换策略的命中率：')
    pols = ['FIFO', 'LRU', 'CLOCK', 'LRU2', 'MRU']
    print('  %-20s' % '' + ''.join('%8s' % p for p in pols) + '     OPT')
    for name, tr in traces().items():
        rates = []
        for pol in pols:
            bp = BufferPool(None, 20, pol)
            for n in tr:
                bp.get(n)
            rates.append(bp.rate())
        print('  %-20s' % name + ''.join('%7.1f%%' % (100 * r) for r in rates) + '  %6.1f%%' % (100 * opt_hits(tr, 20)))
    print('  ← 扫描 100 页、页框只有 20 个时，LRU 每次都刚好把下一页赶走（顺序洪泛），命中率是 0；')
    print('    LRU2 不让“只来过一次”的扫描页挤走热页；MRU 专治反复扫描，但平时很差。')

    path = os.path.join(DATA, 'island.db')
    pg = Pager(path)
    bp = BufferPool(pg, 4, 'LRU')
    p = bp.get(0, pin=True)
    rows = p.rows()
    i = next(s for s, r in rows if r[0] == 2)
    p.delete(i)
    p.insert(encode_row((2, '豆豆', 18, '2026-01-05')))
    bp.unpin(0, dirty=True)
    print('\n改了第 0 页（豆子改名），只改了内存里的那一份，磁盘还没变：写了 %d 页' % pg.writes)
    for n in range(1, 6):
        bp.get(n)
    print('又读了 5 页，第 0 页被挤出去，这时才写回磁盘：写了 %d 页；读了 %d 页' % (pg.writes, pg.reads))
    for n in range(4):
        bp.get(10 + n, pin=True)
    try:
        bp.get(20)
    except RuntimeError as e:
        print('四个页框都被钉住（正在用）时再要一页：', e)
    pg.close()
    pg = Pager(path)
    print('重新打开，第 0 页里的名字：', [r[1] for _, r in Page(pg.read(0)).rows()])
    pg.close()


def demo():
    demo9()
