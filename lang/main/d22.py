# 第 22 步新写的代码
# ---------- 第 22 步 · 静态单赋值 ----------
# 把程序改写成“每个变量只被赋值一次”：x 第二次被赋值就叫 x2。
# 几条路汇到一起、各条路上 x 不一样时，放一个 φ 函数：x3 = φ(x1, x2)，意思是“从哪条路来就取哪个”。
def idoms(bs):
    """直接支配者（库珀-哈维-肯尼迪的迭代算法）：按逆后序反复求，直到不变"""
    order, seen = [], set()

    def dfs(b):
        seen.add(b.k)
        for s in b.succ:
            if s.k not in seen:
                dfs(s)
        order.append(b)
    dfs(bs[0])
    rpo = list(reversed(order))
    num = {b.k: i for i, b in enumerate(rpo)}
    idom = {bs[0].k: bs[0].k}

    def meet(a, b):
        while a != b:
            while num[a] > num[b]:
                a = idom[a]
            while num[b] > num[a]:
                b = idom[b]
        return a
    changed = True
    while changed:
        changed = False
        for b in rpo[1:]:
            ps = [p.k for p in b.pred if p.k in idom]
            if not ps:
                continue
            new = ps[0]
            for p in ps[1:]:
                new = meet(p, new)
            if idom.get(b.k) != new:
                idom[b.k], changed = new, True
    return idom, rpo


def frontiers(bs, idom):
    """支配边界：B 支配 X 的某个前驱、却不严格支配 X，X 就在 B 的支配边界上。φ 就放在这里"""
    df = {b.k: set() for b in bs}
    for b in bs:
        if len(b.pred) >= 2:
            for p in b.pred:
                if p.k not in idom:
                    continue
                r = p.k
                while r != idom[b.k]:
                    df[r].add(b.k)
                    r = idom[r]
    return df


def to_ssa(f, tp):
    """构造 SSA（赛特朗等人 1991）：先在支配边界上放 φ，再沿着支配树改名"""
    bs = blocks(f)
    for b in bs:                                   # 每块都要有标号（φ 要说“从哪一块来”）
        if not b.label:
            f.nlabel += 1
            b.label = 'B%d_' % b.k
            b.code.insert(0, I('label', extra=b.label))
    f.code = [x for b in bs for x in b.code]
    LIN, _, _, bs = liveness(f, tp)
    livein = {b.k: LIN[b] for b in bs}
    idom, rpo = idoms(bs)
    reach = set(idom)
    bs = [b for b in bs if b.k in reach]
    df = frontiers(bs, idom)
    byk = {b.k: b for b in bs}
    vs = scalar_vars(f, tp)
    defsites = defaultdict(set)
    for b in bs:
        for ins in b.code:
            if ins.d in vs:
                defsites[ins.d].add(b.k)
    for p in f.params:
        defsites[p].add(bs[0].k)
    nphi = 0
    for v in sorted(defsites):
        work, has = list(defsites[v]), set()
        while work:
            x = work.pop()
            for y in df[x]:
                if y not in has and v in livein[y]:          # 只给“进来时还活着”的变量放 φ（剪枝的 SSA）
                    has.add(y)
                    phi = I('phi', v, [], [])
                    phi.base = v
                    k = 1 if byk[y].code and byk[y].code[0].op == 'label' else 0
                    byk[y].code.insert(k, phi)
                    nphi += 1
                    if y not in defsites[v]:
                        work.append(y)
    # 改名
    counter, stack = Counter(), defaultdict(list)
    for p in f.params:
        stack[p].append(p)
    kids = defaultdict(list)
    for b in bs:
        if b.k != bs[0].k:
            kids[idom[b.k]].append(b)

    def newname(v):
        counter[v] += 1
        n = '%s_%d' % (v, counter[v])
        f.locals.append(n)
        stack[v].append(n)
        return n

    def top(v):
        return stack[v][-1] if stack[v] else v

    def rename(b):
        pushed = []
        for ins in b.code:
            if ins.op != 'phi':
                ins.args = [top(x) if isinstance(x, str) and x in vs else x for x in ins.args]
            if ins.d in vs:
                v = ins.d
                ins.d = newname(v)
                ins.base = v
                pushed.append(v)
        for s in b.succ:
            if s.k not in byk:
                continue
            for ins in s.code:
                if ins.op == 'phi':
                    ins.args.append(top(ins.base))
                    ins.extra.append(b.label)
        for c in kids[b.k]:
            rename(c)
        for v in pushed:
            stack[v].pop()
    rename(bs[0])
    f.code = [x for b in bs for x in b.code]
    return nphi


I_repr = I.__repr__


def _repr(self):
    if self.op == 'phi':
        return '%s = φ(%s)' % (self.d, ', '.join('%s:%s' % (b, a) for a, b in zip(self.args, self.extra)))
    return I_repr(self)


I.__repr__ = _repr


def ssa_dce(f):
    """在 SSA 上删死代码特别简单：每个名字只有一个定值，没有任何地方用到它，就删掉；删完再看"""
    n = 0
    while True:
        used = Counter()
        for ins in f.code:
            for x in operands(ins):
                used[x] += 1
        dead = [ins for ins in f.code if ins.op in ('phi', 'copy', 'bin', 'un', 'load') and ins.d and not used[ins.d] and ins.d not in f.params]
        if not dead:
            return n
        n += len(dead)
        f.code = [x for x in f.code if x not in dead]


def from_ssa(f):
    """离开 SSA：每个 φ 变成各个前驱末尾的复制。如果前驱有两个出口（关键边），先在边上插一个新块"""
    bs = blocks(f)
    byl = {b.label: b for b in bs if b.label}
    extra_code = []
    nsplit = 0
    for b in bs:
        phis = [x for x in b.code if x.op == 'phi']
        if not phis:
            continue
        for p_label in list(phis[0].extra):
            p = byl[p_label]
            copies = [I('copy', x.d, [x.args[x.extra.index(p_label)]]) for x in phis]
            last = p.code[-1]
            if last.op in ('goto',):
                p.code[-1:-1] = copies
            elif last.op == 'if' or len(p.succ) > 1:      # 关键边：拆开
                nsplit += 1
                f.nlabel += 1
                L = 'S%d_' % f.nlabel
                if last.op == 'if' and last.extra[1] == b.label:
                    last.extra = (last.extra[0], L)
                    extra_code += [I('label', extra=L)] + copies + [I('goto', extra=b.label)]
                else:                                       # 掉下去的那条边：拆块放在 if 后面
                    p.code += copies + [I('goto', extra=b.label)]
            else:
                p.code += copies
        b.code = [x for x in b.code if x.op != 'phi']
    f.code = [x for b in bs for x in b.code] + extra_code
    return nsplit


def demo():
    tp = tac(FLOW20)
    f = tp.funs['f']
    bs = blocks(f)
    idom, rpo = idoms(bs)
    print('FLOW20 的函数 f：每块的直接支配者', {('B%d' % k): ('B%d' % v) for k, v in sorted(idom.items())})
    print('支配边界', {('B%d' % k): sorted('B%d' % x for x in v) for k, v in sorted(frontiers(bs, idom).items())})
    n = to_ssa(f, tp)
    print('插了 %d 个 φ。SSA 形式：' % n)
    print(show_tac(f))
    print('在 SSA 上删死代码：删了 %d 条' % ssa_dce(f))
    k = from_ssa(f)
    print('离开 SSA（拆了 %d 条关键边）以后，三地址码解释器跑出：%s，原来是：%s' % (k, run_tac(tp)[0], run(FLOW20)[0]))
    for name in ('SAMPLE', 'PRIMES', 'IFWHILE', 'LOOP21'):
        tp = tac(bench_src(name))
        phis = 0
        for g in tp.funs.values():
            phis += to_ssa(g, tp)
            ssa_dce(g)
            from_ssa(g)
        print('    %-8s 插了 %2d 个 φ，进出 SSA 以后输出一样：%s' % (name, phis, run_tac(tp)[0] == run(bench_src(name))[0]))
