# 第 11 步新写的代码
# 第 11 步：B+ 树索引。一个结点就是一页：512 字节能放约 40 个键，三层就能管六万多行。
FANOUT = (PAGE - HDR - 4) // 12          # 一个键 8 字节 + 一个指针 4 字节：41 个孩子


class Node:
    __slots__ = ('leaf', 'keys', 'vals', 'kids', 'next')

    def __init__(self, leaf):
        self.leaf, self.keys, self.vals, self.kids, self.next = leaf, [], [], [], None


class BPTree:
    """m 是一个结点最多几个孩子（叶子最多 m − 1 个键）。visits 数一数碰了几个结点（几页）"""
    def __init__(self, m=FANOUT):
        self.m = m
        self.root = Node(True)
        self.visits = 0
        self.splits = 0

    def _leaf(self, key):
        n = self.root
        self.visits += 1
        while not n.leaf:
            i = bisect_right(n.keys, key)
            n = n.kids[i]
            self.visits += 1
        return n

    def search(self, key):
        n = self._leaf(key)
        i = bisect_left(n.keys, key)
        return n.vals[i] if i < len(n.keys) and n.keys[i] == key else None

    def range(self, lo, hi):
        n = self._leaf(lo)
        i = bisect_left(n.keys, lo)
        out = []
        while n:
            while i < len(n.keys):
                if n.keys[i] > hi:
                    return out
                out.append((n.keys[i], n.vals[i]))
                i += 1
            n, i = n.next, 0
            if n:
                self.visits += 1
        return out

    def insert(self, key, val):
        res = self._ins(self.root, key, val)
        if res:
            k, right = res
            r = Node(False)
            r.keys, r.kids = [k], [self.root, right]
            self.root = r

    def _ins(self, n, key, val):
        if n.leaf:
            i = bisect_left(n.keys, key)
            if i < len(n.keys) and n.keys[i] == key:
                n.vals[i] = val
                return None
            n.keys.insert(i, key)
            n.vals.insert(i, val)
            if len(n.keys) < self.m:
                return None
            self.splits += 1
            h = len(n.keys) // 2
            r = Node(True)
            r.keys, r.vals, n.keys, n.vals = n.keys[h:], n.vals[h:], n.keys[:h], n.vals[:h]
            r.next, n.next = n.next, r
            return r.keys[0], r                 # 叶子分裂：右边第一个键“复制”上去
        i = bisect_right(n.keys, key)
        res = self._ins(n.kids[i], key, val)
        if not res:
            return None
        k, right = res
        n.keys.insert(i, k)
        n.kids.insert(i + 1, right)
        if len(n.kids) <= self.m:
            return None
        self.splits += 1
        h = len(n.keys) // 2
        up = n.keys[h]
        r = Node(False)
        r.keys, r.kids = n.keys[h + 1:], n.kids[h + 1:]
        n.keys, n.kids = n.keys[:h], n.kids[:h + 1]
        return up, r                            # 内部结点分裂：中间的键“挪”上去

    def delete(self, key):
        found = self._del(self.root, key)
        if not self.root.leaf and len(self.root.kids) == 1:
            self.root = self.root.kids[0]       # 根只剩一个孩子：树矮一层
        return found

    def _min_keys(self, n):
        return (self.m + 1) // 2 - 1            # 除了根，每个结点至少 ⌈m/2⌉ 个孩子，即 ⌈m/2⌉ − 1 个键

    def _del(self, n, key):
        if n.leaf:
            i = bisect_left(n.keys, key)
            if i < len(n.keys) and n.keys[i] == key:
                n.keys.pop(i)
                n.vals.pop(i)
                return True
            return False
        i = bisect_right(n.keys, key)
        c = n.kids[i]
        found = self._del(c, key)
        if len(c.keys) >= self._min_keys(c):
            return found
        left = n.kids[i - 1] if i > 0 else None
        right = n.kids[i + 1] if i + 1 < len(n.kids) else None
        if left and len(left.keys) > self._min_keys(left):          # 向左兄弟借一个
            if c.leaf:
                c.keys.insert(0, left.keys.pop())
                c.vals.insert(0, left.vals.pop())
                n.keys[i - 1] = c.keys[0]
            else:
                c.keys.insert(0, n.keys[i - 1])
                n.keys[i - 1] = left.keys.pop()
                c.kids.insert(0, left.kids.pop())
        elif right and len(right.keys) > self._min_keys(right):     # 向右兄弟借一个
            if c.leaf:
                c.keys.append(right.keys.pop(0))
                c.vals.append(right.vals.pop(0))
                n.keys[i] = right.keys[0]
            else:
                c.keys.append(n.keys[i])
                n.keys[i] = right.keys.pop(0)
                c.kids.append(right.kids.pop(0))
        else:                                                         # 借不到：和兄弟合并
            if left:
                a, b, j = left, c, i - 1
            else:
                a, b, j = c, right, i
            if a.leaf:
                a.keys += b.keys
                a.vals += b.vals
                a.next = b.next
            else:
                a.keys += [n.keys[j]] + b.keys
                a.kids += b.kids
            n.keys.pop(j)
            n.kids.pop(j + 1)
        return found

    def height(self):
        h, n = 1, self.root
        while not n.leaf:
            n, h = n.kids[0], h + 1
        return h

    def nodes(self):
        out, todo = [], [self.root]
        while todo:
            n = todo.pop()
            out.append(n)
            if not n.leaf:
                todo += n.kids
        return out

    def check(self):
        """检查四条规矩：键有序、叶子一样深、结点不太满也不太空、叶子链表连着全部的键"""
        depth = set()

        def walk(n, lo, hi, d):
            assert n.keys == sorted(n.keys)
            assert all((lo is None or k >= lo) and (hi is None or k < hi) for k in n.keys)
            if n is not self.root:
                assert len(n.keys) >= self._min_keys(n), '结点太空'
            if n.leaf:
                assert len(n.keys) < self.m
                depth.add(d)
                return
            assert len(n.kids) == len(n.keys) + 1 <= self.m
            for i, c in enumerate(n.kids):
                walk(c, n.keys[i - 1] if i else lo, n.keys[i] if i < len(n.keys) else hi, d + 1)
        walk(self.root, None, None, 0)
        assert len(depth) <= 1
        n = self.root
        while not n.leaf:
            n = n.kids[0]
        ks = []
        while n:
            ks += n.keys
            n = n.next
        assert ks == sorted(ks)
        return len(ks)

    def fill(self):
        leaves = [n for n in self.nodes() if n.leaf]
        return sum(len(n.keys) for n in leaves) / (len(leaves) * (self.m - 1))


def bulk_load(items, m=FANOUT, fill=1.0):
    """已经排好序的一大批键：从下往上一层一层直接搭，叶子按 fill 装满，不用一个一个插"""
    t = BPTree(m)
    per = max((m + 1) // 2 - 1, int((m - 1) * fill))
    level = []
    for i in range(0, len(items), per):
        n = Node(True)
        n.keys = [k for k, v in items[i:i + per]]
        n.vals = [v for k, v in items[i:i + per]]
        if level:
            level[-1].next = n
        level.append(n)
    if len(level) > 1 and len(level[-1].keys) < (m + 1) // 2 - 1:      # 最后一个太空，和前一个匀一匀
        a, b = level[-2], level[-1]
        ks, vs = a.keys + b.keys, a.vals + b.vals
        if len(ks) <= m - 1:                      # 合成一个装得下，就合成一个
            a.keys, a.vals, a.next = ks, vs, None
            level.pop()
        else:
            h = len(ks) // 2
            a.keys, a.vals, b.keys, b.vals = ks[:h], vs[:h], ks[h:], vs[h:]
    firsts = [n.keys[0] for n in level]
    while len(level) > 1:
        up, fk = [], []
        per2 = max((m + 1) // 2, int(m * fill))
        groups = [list(range(i, min(i + per2, len(level)))) for i in range(0, len(level), per2)]
        if len(groups) > 1 and len(groups[-1]) < (m + 1) // 2:
            allg = groups[-2] + groups[-1]
            h = len(allg) // 2
            groups[-2:] = [allg] if len(allg) <= m else [allg[:h], allg[h:]]
        for g in groups:
            n = Node(False)
            n.kids = [level[j] for j in g]
            n.keys = [firsts[j] for j in g[1:]]
            up.append(n)
            fk.append(firsts[g[0]])
        level, firsts = up, fk
    t.root = level[0] if level else Node(True)
    return t


def demo11():
    print('一页 %d 字节，一个键 8 字节 + 一个指针 4 字节，一个结点最多 %d 个孩子' % (PAGE, FANOUT))
    for h in (1, 2, 3, 4):
        print('  %d 层的 B+ 树最多管 %s 个键' % (h, format((FANOUT - 1) * FANOUT ** (h - 1), ',')))
    rnd = random.Random(11)
    t, ref = BPTree(5), {}
    for step in range(4000):
        k = rnd.randint(1, 600)
        if rnd.random() < 0.6:
            t.insert(k, 'v%d' % k)
            ref[k] = 'v%d' % k
        else:
            assert t.delete(k) == (k in ref)
            ref.pop(k, None)
        if step % 97 == 0:
            assert t.check() == len(ref)
    assert t.check() == len(ref) and all(t.search(k) == v for k, v in ref.items())
    print('\n5 阶的小树随机插入、删除 4000 次，每隔一会儿检查四条规矩，最后和字典逐个对答案：都对')
    small = BPTree(4)
    for k in [5, 15, 25, 35, 45, 55, 65, 75]:
        small.insert(k, k)

    def show(n, d=0):
        print('    ' + '  ' * d + ('叶 ' if n.leaf else '内 ') + str(n.keys))
        if not n.leaf:
            for c in n.kids:
                show(c, d + 1)
    print('4 阶的树依次插入 5 15 25 35 45 55 65 75：')
    show(small.root)

    h = HeapFile(os.path.join(DATA, 'games.tbl'), fresh=True)
    big = more_games(3000)
    rids = {r[0]: h.insert(r) for r in big}
    h.close()
    idx = BPTree()
    for r in big:
        idx.insert((r[3], r[0]), rids[r[0]])       # 键是（得分, 局号），这样同分的也不重复
    idx.check()
    print('\n给 3000 局按得分建索引：%d 层，%d 个结点，叶子平均装满 %.0f%%' % (idx.height(), len(idx.nodes()), 100 * idx.fill()))
    h = HeapFile(os.path.join(DATA, 'games.tbl'))
    idx.visits = 0
    h.pager.reads = 0
    hits = idx.range((95, 0), (100, 10 ** 9))
    rows = [h.get(rid) for _, rid in hits]
    print('得分 ≥ 95：索引碰了 %d 个结点，找到 %d 个 RID，再回堆文件取行读了 %d 页；不用索引要读 %d 页' %
          (idx.visits, len(hits), h.pager.reads, h.pager.npages()))
    assert all(r[3] >= 95 for r in rows) and len(rows) == sum(1 for r in big if r[3] >= 95)
    idx.visits = 0
    print('得分恰好是 37 的第一局：', idx.range((37, 0), (37, 10 ** 9))[0][0], '碰了 %d 个结点' % idx.visits)
    h.close()
    keys = list(range(20000))
    for name, order in [('按顺序插', keys), ('乱序插', random.Random(3).sample(keys, len(keys)))]:
        t = BPTree()
        for k in order:
            t.insert(k, k)
        print('%s 2 万个键：%d 层，叶子平均装满 %.0f%%，分裂了 %d 次' % (name, t.height(), 100 * t.fill(), t.splits))
    for f in (1.0, 0.7):
        t = bulk_load([(k, k) for k in keys], fill=f)
        assert t.check() == len(keys)
        print('排好序一次搭起来（装满 %d%%）：%d 层，%d 个结点' % (100 * f, t.height(), len(t.nodes())))


def demo():
    demo11()
