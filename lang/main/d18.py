# 第 18 步新写的代码
# ---------- 第 18 步 · 堆和垃圾回收 ----------
# 第 17 步的 new 只切不还：堆迟早用完。这一步先在小芯上把这件事演示出来，
# 再写一个“堆的模拟器”，比较四种回收办法：引用计数、标记—清除、复制、分代。
HEAP_TEST = '''fn main() {
    var round = 0;
    while round < 400 {
        var a = new(100);       // 每一圈要 100 格，上一圈的那块已经没人用了
        a[0] = round;
        round = round + 1;
    }
    puts("ok");
}
'''

RT_CHECKED = RT.replace('''__new:  SET  r4, __heap         ; 堆：从 __heap 指着的地方切 r1 格出去（只切不还，第 18 步讲回收）
        LW   r2, 0(r4)
        ADD  r3, r2, r1
        SW   r3, 0(r4)
        MOV  r1, r2
        RET''', '''__new:  SET  r4, __heap         ; 堆：从 __heap 指着的地方切 r1 格出去（只切不还）
        LW   r2, 0(r4)
        ADD  r3, r2, r1
        SET  r4, 0xE000         ; 堆最多到 E000，再往上就撞上栈了
        CMP  r3, r4
        BHS  __new.full
        SET  r4, __heap
        SW   r3, 0(r4)
        MOV  r1, r2
        RET
__new.full:
        SET  r4, 0xFFF1         ; 打出 ! 并停机
        LLI  r2, 33
        SW   r2, 0(r4)
        HALT''')


class Obj:
    """堆上的一个对象：size 个字，fields 里放整数或者别的对象（指针）"""
    n = 0

    def __init__(self, size):
        Obj.n += 1
        self.id, self.size = Obj.n, size
        self.fields = [0] * (size - 1)     # 第一个字是头部（大小、标记位）
        self.addr, self.mark, self.rc, self.old = None, False, 0, False


def ptrs(o):
    return [x for x in o.fields if isinstance(x, Obj)]


class RefCount:
    """引用计数：每个对象记着有几个指针指着它，变成 0 就马上回收"""
    name = '引用计数'

    def __init__(self, cap):
        self.cap, self.used, self.work, self.freed, self.pauses = cap, 0, 0, 0, [0]
        self.live = set()

    def alloc(self, size, roots):
        if self.used + size > self.cap:
            return None
        o = Obj(size)
        self.used += size
        self.live.add(o)
        return o

    def inc(self, o):
        if isinstance(o, Obj):
            o.rc += 1
            self.work += 1

    def dec(self, o, top=True):
        if isinstance(o, Obj):
            o.rc -= 1
            self.work += 1
            if o.rc == 0:                 # 没人指着了：回收它，再给它指着的对象减一（可能一连串）
                self.used -= o.size
                self.freed += 1
                self.live.discard(o)
                n = 1
                for p in ptrs(o):
                    n += self.dec(p, False) or 0
                if top:
                    self.pauses.append(n)
                return n
        return 0

    def write(self, o, k, v, roots):
        self.inc(v)
        self.dec(o.fields[k])
        o.fields[k] = v

    def set_root(self, roots, i, v):
        self.inc(v)
        self.dec(roots[i])
        roots[i] = v


class MarkSweep:
    """标记—清除：内存不够时，从根出发把能走到的对象都打上记号，再把没记号的清掉"""
    name = '标记—清除'

    def __init__(self, cap):
        self.cap, self.work, self.freed, self.gcs, self.pauses = cap, 0, 0, 0, []
        self.free = [(0, cap)]           # 空闲块：(起始地址, 大小)
        self.live = []

    def fit(self, size):
        for k, (a, n) in enumerate(self.free):        # 首次适应
            if n >= size:
                self.free[k] = (a + size, n - size)
                if n == size:
                    del self.free[k]
                return a
        return None

    def alloc(self, size, roots):
        a = self.fit(size)
        if a is None:
            self.collect(roots)
            a = self.fit(size)
            if a is None:
                return None
        o = Obj(size)
        o.addr = a
        self.live.append(o)
        return o

    def collect(self, roots):
        self.gcs += 1
        w0 = self.work
        st = [r for r in roots if isinstance(r, Obj)]
        while st:                          # 标记：用一个栈做深度优先
            o = st.pop()
            if o.mark:
                continue
            o.mark = True
            self.work += 1
            st.extend(ptrs(o))
        keep = []
        for o in self.live:                # 清除：扫一遍所有对象
            self.work += 1
            if o.mark:
                o.mark = False
                keep.append(o)
            else:
                self.freed += 1
                self.free.append((o.addr, o.size))
        self.live = keep
        self.free.sort()
        merged = []
        for a, n in self.free:              # 相邻的空闲块合并
            if merged and merged[-1][0] + merged[-1][1] == a:
                merged[-1] = (merged[-1][0], merged[-1][1] + n)
            else:
                merged.append((a, n))
        self.free = merged
        self.pauses.append(self.work - w0)

    def write(self, o, k, v, roots):
        o.fields[k] = v

    def set_root(self, roots, i, v):
        roots[i] = v


class Copying:
    """复制：内存分成两半，只用一半；回收时把活着的对象复制到另一半（切尼算法，用一个队列），整块旧的一半直接作废"""
    name = '复制'

    def __init__(self, cap):
        self.half, self.top, self.work, self.freed, self.gcs, self.pauses = cap // 2, 0, 0, 0, 0, []
        self.live = []

    def alloc(self, size, roots):
        if self.top + size > self.half:
            self.collect(roots)
            if self.top + size > self.half:
                return None
        o = Obj(size)
        o.addr = self.top
        self.top += size
        self.live.append(o)
        return o

    def collect(self, roots):
        self.gcs += 1
        w0 = self.work
        seen, q, self.top = set(), deque(), 0
        for r in roots:
            if isinstance(r, Obj) and r.id not in seen:
                seen.add(r.id)
                q.append(r)
        while q:                            # 切尼算法：复制过去的区域本身就是队列
            o = q.popleft()
            o.addr = self.top
            self.top += o.size
            self.work += o.size
            for p in ptrs(o):
                if p.id not in seen:
                    seen.add(p.id)
                    q.append(p)
        self.freed += len(self.live) - len(seen)
        self.live = [o for o in self.live if o.id in seen]
        self.pauses.append(self.work - w0)

    def write(self, o, k, v, roots):
        o.fields[k] = v

    def set_root(self, roots, i, v):
        roots[i] = v


class Generational(Copying):
    """分代：新对象放进小小的“新生代”，满了只回收新生代（大多数对象年纪轻轻就死了）；活过一次的搬进“老年代”"""
    name = '分代'

    def __init__(self, cap):
        Copying.__init__(self, cap)
        self.nursery, self.ntop = cap // 4, 0
        self.old_used, self.old_cap = 0, cap - cap // 4
        self.young, self.old = [], []
        self.remembered = set()            # 老对象里指向新对象的那些（写屏障记下来）
        self.minor = self.major = 0

    def alloc(self, size, roots):
        if self.ntop + size > self.nursery:
            self.minor_gc(roots)
        o = Obj(size)
        self.ntop += size
        self.young.append(o)
        return o

    def minor_gc(self, roots):
        self.minor += 1
        w0 = self.work
        seen, q = set(), deque()
        srcs = [r for r in roots if isinstance(r, Obj)]
        for o in self.remembered:
            srcs += ptrs(o)
        for r in srcs:
            if not r.old and r.id not in seen:
                seen.add(r.id)
                q.append(r)
        while q:
            o = q.popleft()
            self.work += o.size
            for p in ptrs(o):
                if not p.old and p.id not in seen:
                    seen.add(p.id)
                    q.append(p)
        survivors = [o for o in self.young if o.id in seen]
        self.freed += len(self.young) - len(survivors)
        for o in survivors:                     # 活下来的升进老年代
            o.old = True
            self.old.append(o)
            self.old_used += o.size
        self.young, self.ntop, self.remembered = [], 0, set()
        if self.old_used > self.old_cap:
            self.major_gc(roots)
        self.pauses.append(self.work - w0)

    def major_gc(self, roots):
        self.major += 1
        seen, st = set(), [r for r in roots if isinstance(r, Obj)]
        while st:
            o = st.pop()
            if o.id in seen:
                continue
            seen.add(o.id)
            self.work += 1
            st.extend(ptrs(o))
        for o in self.old:
            self.work += 1
        keep = [o for o in self.old if o.id in seen]
        self.freed += len(self.old) - len(keep)
        self.old = keep
        self.old_used = sum(o.size for o in keep)

    def write(self, o, k, v, roots):
        if o.old and isinstance(v, Obj) and not v.old:
            self.remembered.add(o)              # 写屏障：老对象指向了新对象，记下来
        o.fields[k] = v


def mutator(gc, steps=4000, nroots=8, seed=1):
    """一个“爱分配”的程序：大部分对象是用一下就扔的临时对象，少数连成长长的链表留下来，偶尔连成环"""
    rnd = random.Random(seed)
    roots = [0] * nroots                     # roots[0] 放临时对象，其余放链表的头
    made = 0
    for k in range(steps):
        o = gc.alloc(rnd.randint(3, 5), roots)
        if o is None:
            return made, '内存不够了'
        made += 1
        if rnd.random() < 0.02:
            gc.set_root(roots, rnd.randrange(1, nroots), 0)   # 偶尔丢掉一整条链
        if rnd.random() < 0.9:
            gc.set_root(roots, 0, o)                       # 临时对象：下一个来了它就没人要了
            continue
        r = rnd.randrange(1, nroots)
        if isinstance(roots[r], Obj):
            gc.write(o, 0, roots[r], roots)                # 接到链表的头上
            if rnd.random() < 0.08:
                gc.write(roots[r], 1, o, roots)            # 旧的头指回新的头：两个对象成了环
        gc.set_root(roots, r, o)
    for i in range(nroots):                                # 程序结束：根全部清空
        gc.set_root(roots, i, 0)
    return made, '完成'


def demo():
    tp = tac(HEAP_TEST)
    text = CodeGen(tp).program().replace(RT, RT_CHECKED)
    prog = assemble(text)
    m = Xiaoxin(prog, prog['labels']['start'])
    out = m.run()
    print('在小芯上不停地 new(100)，从不回收：打出 %r，堆指针停在 %04X' % (out, m.mem[prog['labels']['__heap']]))
    print('    算一算：从 8000 到 E000 只有 %d 格，只够 new(100) %d 次，可程序要 400 次。' % (0xE000 - 0x8000, (0xE000 - 0x8000) // 100))
    print('一个“爱分配”的程序在模拟的堆上（容量 2000 个字），四种回收办法：')
    for G in (RefCount, MarkSweep, Copying, Generational):
        gc = G(2000)
        made, state = mutator(gc)
        extra = ''
        if G is RefCount:
            extra = '，程序结束后还有 %d 个对象收不回来（它们连成了环）' % len(gc.live)
        elif G is Generational:
            extra = '，小回收 %d 次、大回收 %d 次' % (gc.minor, gc.major)
        else:
            extra = '，回收 %d 次' % gc.gcs
        pauses = [p for p in gc.pauses if p] or [0]
        print('    %-6s 造了 %d 个对象（%s），回收的工作量 %d，最长的一次停顿 %d%s' % (G.name, made, state, gc.work, max(pauses), extra))
        if G is RefCount:
            rc_left = len(gc.live)
    ms = MarkSweep(2000)
    mutator(ms, steps=1500)
    print('标记—清除跑了 1500 步以后的空闲块：%d 块，最大的一块 %d 个字（碎片）' % (len(ms.free), max(n for a, n in ms.free)))
