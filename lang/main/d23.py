# 第 23 步新写的代码
# ---------- 第 23 步 · 寄存器分配 ----------
# 小芯只有 8 个寄存器：r0 是 0，r5、r6 是帧指针和栈指针，r4 和 r7 留着临时帮忙（r7 已经存在帧里，可以随便用）。
# 剩下 r1、r2、r3 三个，分给最常用的变量。两个变量“同时活着”就不能放进同一个寄存器：
# 把“同时活着”画成一张冲突图，用三种颜色给它涂色（图着色），涂不下的就“溢出”回内存。
REGS = ['r1', 'r2', 'r3']


def live_after(f, tp):
    """每条指令执行完以后还活着的变量"""
    IN, OUT, rounds, bs = liveness(f, tp)
    vs = scalar_vars(f, tp)
    after = {}
    for b in bs:
        live = set(OUT[b])
        for ins in reversed(b.code):
            after[id(ins)] = set(live)
            d, u = defs_uses(ins, vs)
            live = (live - d) | u
    return after, IN[bs[0]] if bs else set(), bs


def interference(f, tp):
    """冲突图：定值的那一刻，被定值的变量和所有还活着的变量冲突（复制 x = y 时 x 和 y 不算冲突）"""
    after, entry_live, bs = live_after(f, tp)
    vs = scalar_vars(f, tp)
    g = {v: set() for v in vs}
    for b in bs:
        for ins in b.code:
            d, u = defs_uses(ins, vs)
            for x in d:
                for y in after[id(ins)]:
                    if y != x and not (ins.op == 'copy' and ins.args[0] == y):
                        g[x].add(y)
                        g[y].add(x)
    live0 = set(entry_live) | (set(f.params) & vs)
    for x in live0:
        for y in live0:
            if x != y:
                g[x].add(y)
    return g, after, bs


def spill_cost(f, bs):
    """溢出的代价：用到和定值的次数，在循环里的乘 10，循环套循环再乘 10"""
    loops, byk = natural_loops(bs)
    depth = Counter()
    for h, body in loops:
        for k in body:
            depth[k] += 1
    cost = Counter()
    for b in bs:
        for ins in b.code:
            for x in operands(ins) + ([ins.d] if ins.d else []):
                cost[x] += 10 ** depth[b.k]
    return cost


def call_crossings(f, tp, after, bs):
    """每个变量“跨过”几次调用（调用以后还活着）；在循环里的乘 10。放在寄存器里，每跨一次就要 PUSH、POP 一回"""
    loops, byk = natural_loops(bs)
    depth = Counter()
    for h, body in loops:
        for k in body:
            depth[k] += 1
    cross = Counter()
    for b in bs:
        for ins in b.code:
            if ins.op == 'call' and ins.extra[0] not in ('print', 'putc', 'peek', 'poke'):
                for v in after[id(ins)]:
                    if v != ins.d:
                        cross[v] += 10 ** depth[b.k]
    return cross


def color(g, cost, k=3):
    """图着色（蔡廷—布里格斯）：反复拿掉邻居少于 k 个的结点压栈；都拿不掉时，挑一个代价小的“可能溢出”也压栈；
    再倒着弹出来，每个都挑一种邻居没用过的颜色。真没有颜色了，才溢出"""
    g = {v: set(n) for v, n in g.items()}
    deg = {v: len(n) for v, n in g.items()}
    left, st = set(g), []
    while left:
        easy = sorted((v for v in left if deg[v] < k), key=str)
        v = easy[0] if easy else min(left, key=lambda x: (cost[x] / (deg[x] + 1), str(x)))
        st.append(v)
        left.discard(v)
        for w in g[v]:
            if w in left:
                deg[w] -= 1
    col, spilled = {}, []
    for v in reversed(st):
        used = {col[w] for w in g[v] if w in col}
        free = [c for c in range(k) if c not in used]
        if free:
            col[v] = free[0]
        else:
            spilled.append(v)
    return col, spilled


def linear_scan(f, tp, k=3):
    """线性扫描（波莱托和萨卡尔 1999）：把每个变量活着的那一段看成一个区间，按开始的先后扫一遍，寄存器不够就把结束得最晚的溢出"""
    after, entry_live, bs = live_after(f, tp)
    vs = scalar_vars(f, tp)
    start, end = {}, {}
    pos = 0
    for b in bs:
        for ins in b.code:
            pos += 1
            for x in (set(operands(ins)) | ({ins.d} if ins.d else set()) | after[id(ins)]) & vs:
                start.setdefault(x, pos)
                end[x] = pos
    for p in f.params:
        if p in vs:
            start[p] = 0
    active, spilled = [], []
    for v in sorted(start, key=lambda x: (start[x], x)):
        active = [a for a in active if end[a] >= start[v]]
        active.append(v)
        if len(active) > k:
            far = max(active, key=lambda x: (end[x], x))
            active.remove(far)
            spilled.append(far)
    return spilled


def allocate(f, tp):
    """给一个函数分配寄存器：先把“跨过调用又用得不多”的变量直接放内存，剩下的图着色"""
    g, after, bs = interference(f, tp)
    cost = spill_cost(f, bs)
    cross = call_crossings(f, tp, after, bs)
    pre = sorted(v for v in g if cross[v] * 4 >= cost[v])     # 放寄存器的话每跨一次调用要 PUSH、POP，不如放内存
    g2 = {v: n - set(pre) for v, n in g.items() if v not in pre}
    col, spilled = color(g2, cost)
    return {v: REGS[c] for v, c in col.items()}, spilled + pre, pre, g, after, bs


class RegGen(CodeGen):
    """带寄存器分配的代码生成：分到寄存器的变量不再搬来搬去"""
    def function(self, f):
        self.reg, spilled, pre, g, self.after, bs = allocate(f, self.tp)
        self.stats.append((f.name, len(g), len(spilled)))
        self.f, self.fr = f, Frame(f)
        self.n_skip = 0
        self.w('')
        self.w('; ---------- fn %s（寄存器：%s）----------' % (f.name, ' '.join('%s=%s' % kv for kv in sorted(self.reg.items(), key=lambda kv: kv[1])) or '无'))
        self.w('f_%s:' % f.name)
        self.w('        PUSH r7')
        self.w('        PUSH r5')
        self.w('        MOV  r5, r6')
        if self.fr.size:
            if self.fr.size <= 32:
                self.w('        ADDI r6, r6, %d' % -self.fr.size)
            else:
                self.w('        SET  r4, %d' % self.fr.size)
                self.w('        SUB  r6, r6, r4')
        for p in f.params:                                   # 分到寄存器的参数：一开头就读进来
            if p in self.reg:
                self.w('        LW   %s, %d(r5)        ; %s' % (self.reg[p], self.fr.off[p], p))
        self.params = []
        for ins in f.code:
            self.w('                                ; %s' % ins if ins.op != 'label' else '%s:' % self.lab(ins.extra))
            self.ins(ins)
        self.w('%s:' % self.lab('ret'))
        self.w('        MOV  r6, r5')
        self.w('        POP  r5')
        self.w('        POP  r7')
        self.w('        RET')

    def src(self, x, scratch):
        """交回一个放着 x 的寄存器：分到了寄存器就直接用，不然读进 scratch"""
        if isinstance(x, int):
            v = x & MASK
            if v == 0:
                return 'r0'
            self.w('        LLI  %s, %d' % (scratch, v) if v < 256 else '        SET  %s, %d' % (scratch, v))
            return scratch
        if x in self.reg:
            return self.reg[x]
        if self.is_arr(x):
            if self.is_local(x):
                self.addr_in(scratch, self.fr.off[x])
            else:
                self.w('        SET  %s, g_%s' % (scratch, x))
            return scratch
        if self.is_local(x):
            o = self.fr.off[x]
            if -32 <= o <= 31:
                self.w('        LW   %s, %d(r5)        ; %s' % (scratch, o, x))
            else:
                self.addr_in(scratch, o)
                self.w('        LW   %s, 0(%s)         ; %s' % (scratch, scratch, x))
            return scratch
        self.w('        SET  %s, g_%s' % (scratch, x))
        self.w('        LW   %s, 0(%s)         ; %s' % (scratch, scratch, x))
        return scratch

    def put(self, d, r):
        """结果在寄存器 r 里，交给 d：d 有寄存器就 MOV（同一个就省掉），不然写回内存"""
        if d in self.reg:
            if self.reg[d] != r:
                self.w('        MOV  %s, %s' % (self.reg[d], r))
        elif self.is_local(d):
            o = self.fr.off[d]
            if -32 <= o <= 31:
                self.w('        SW   %s, %d(r5)        ; %s' % (r, o, d))
            else:
                a = 'r7' if r != 'r7' else 'r4'
                self.addr_in(a, o)
                self.w('        SW   %s, 0(%s)         ; %s' % (r, a, d))
        else:
            a = 'r7' if r != 'r7' else 'r4'
            self.w('        SET  %s, g_%s' % (a, d))
            self.w('        SW   %s, 0(%s)         ; %s' % (r, a, d))

    def dreg(self, d):
        return self.reg.get(d, 'r4')

    def ins(self, i):
        op, a = i.op, i.args
        if op == 'bin':
            if i.extra in ('+', '-') and isinstance(a[1], int) and -32 <= (a[1] if i.extra == '+' else -a[1]) <= 31:
                ra = self.src(a[0], 'r4')
                rd = self.dreg(i.d)
                self.w('        ADDI %s, %s, %d' % (rd, ra, a[1] if i.extra == '+' else -a[1]))
                self.put(i.d, rd)
                return
            ra = self.src(a[0], 'r4')
            rb = self.src(a[1], 'r7')
            rd = self.dreg(i.d)
            if i.extra in self.OPS:
                self.w('        %s  %s, %s, %s' % (self.OPS[i.extra].ljust(3), rd, ra, rb))
            else:
                cc, x, y = i.extra, ra, rb
                if cc == '>':
                    cc, x, y = '<', rb, ra
                elif cc == '<=':
                    cc, x, y = '>=', rb, ra
                self.n_skip += 1
                done = self.lab('c%d' % self.n_skip)
                self.w('        CMP  %s, %s' % (x, y))
                self.w('        LLI  %s, 1' % rd)
                self.w('        %s  %s' % (BRANCH[cc], done))
                self.w('        LLI  %s, 0' % rd)
                self.w('%s:' % done)
            self.put(i.d, rd)
        elif op == 'un':
            ra = self.src(a[0], 'r4')
            rd = self.dreg(i.d)
            if i.extra == 'neg':
                self.w('        SUB  %s, r0, %s' % (rd, ra))
            else:
                self.n_skip += 1
                done = self.lab('c%d' % self.n_skip)
                self.w('        CMP  %s, r0' % ra)
                self.w('        LLI  %s, 1' % rd)
                self.w('        BEQ  %s' % done)
                self.w('        LLI  %s, 0' % rd)
                self.w('%s:' % done)
            self.put(i.d, rd)
        elif op == 'copy':
            r = self.src(a[0], self.dreg(i.d))
            self.put(i.d, r)
        elif op == 'load':
            base = self.src(a[0], 'r4')
            rd = self.dreg(i.d)
            if isinstance(a[1], int) and -32 <= a[1] <= 31:
                self.w('        LW   %s, %d(%s)' % (rd, a[1], base))
            else:
                ri = self.src(a[1], 'r7')
                self.w('        ADD  r4, %s, %s' % (base, ri))
                self.w('        LW   %s, 0(r4)' % rd)
            self.put(i.d, rd)
        elif op == 'store':
            base = self.src(a[0], 'r4')
            if isinstance(a[1], int) and -32 <= a[1] <= 31:
                addr, off = base, a[1]
                if base == 'r7':
                    self.w('        MOV  r4, r7')
                    addr = 'r4'
            else:
                ri = self.src(a[1], 'r7')
                self.w('        ADD  r4, %s, %s' % (base, ri))
                addr, off = 'r4', 0
            rv = self.src(a[2], 'r7')
            self.w('        SW   %s, %d(%s)' % (rv, off, addr))
        elif op == 'clear':
            base = self.src(i.d, 'r4')
            if base != 'r4':
                self.w('        MOV  r4, %s' % base)
            self.w('        LLI  r7, %d' % i.extra if i.extra < 256 else '        SET  r7, %d' % i.extra)
            self.n_skip += 1
            lp = self.lab('z%d' % self.n_skip)
            self.w('%s:' % lp)
            self.w('        SW   r0, 0(r4)')
            self.w('        ADDI r4, r4, 1')
            self.w('        ADDI r7, r7, -1')
            self.w('        BNE  %s' % lp)
        elif op == 'addr':
            rd = self.dreg(i.d)
            self.w('        SET  %s, %s' % (rd, 'f_' + i.extra if i.extra in self.tp.funs else i.extra))
            self.put(i.d, rd)
        elif op == 'label':
            pass
        elif op == 'goto':
            self.jump(self.lab(i.extra))
        elif op == 'if':
            ra = self.src(a[0], 'r4')
            rb = self.src(a[1], 'r7')
            if self.far:                                  # 远跳转要用 JAL，它会改 r7；比较完再跳就没关系
                pass
            self.branch(i.extra[0], ra, rb, self.lab(i.extra[1]))
        elif op == 'param':
            self.params.append(a[0])
        elif op == 'call':
            name, n = i.extra
            args, self.params = self.params[len(self.params) - n:], self.params[:len(self.params) - n]
            if name in ('print', 'putc'):
                r = self.src(args[0], 'r4')
                self.w('        SET  r7, %s' % ('0xFFF0' if name == 'print' else '0xFFF1'))
                self.w('        SW   %s, 0(r7)' % r)
                return
            if name == 'peek':
                r = self.src(args[0], 'r4')
                rd = self.dreg(i.d) if i.d else 'r4'
                self.w('        LW   %s, 0(%s)' % (rd, r))
                if i.d:
                    self.put(i.d, rd)
                return
            if name == 'poke':
                ra = self.src(args[0], 'r4')
                rv = self.src(args[1], 'r7')
                self.w('        SW   %s, 0(%s)' % (rv, ra))
                return
            keep = sorted({self.reg[v] for v in self.after[id(i)] if v in self.reg and v != i.d})
            for r in keep:                                  # 调用会弄乱 r1—r3：调用以后还要用的先存起来
                self.w('        PUSH %s' % r)
            if name in ('puts', 'new'):
                r = self.src(args[0], 'r4')
                if r != 'r1':
                    self.w('        MOV  r1, %s' % r)
                self.w('        CALL __%s' % name)
            else:
                for x in reversed(args):
                    r = self.src(x, 'r4')
                    self.w('        PUSH %s' % r)
                if name.startswith('*'):
                    r = self.src(name[1:], 'r4')
                    self.n_skip += 1
                    back = self.lab('back%d' % self.n_skip)
                    self.w('        SET  r7, %s' % back)
                    self.w('        JR   %s' % r)
                    self.w('%s:' % back)
                else:
                    self.w('        CALL f_%s' % name)
                if n:
                    self.w('        ADDI r6, r6, %d' % n)
            if i.d and keep:
                self.w('        MOV  r4, r1')
            for r in reversed(keep):
                self.w('        POP  %s' % r)
            if i.d:
                self.put(i.d, 'r4' if keep else 'r1')
        elif op == 'ret':
            if a:
                r = self.src(a[0], 'r4')
                if r != 'r1':
                    self.w('        MOV  r1, %s' % r)
            self.jump(self.lab('ret'))


def compile_opt23(src, regs=True):
    tp = tac(src)
    optimize(tp)
    for f in tp.funs.values():
        f.code = [x for x in f.code if not (x.op == 'copy' and x.args[0] == x.d)]
    G = RegGen if regs else CodeGen
    for far in (False, True):
        gen = G(tp, far=far)
        gen.stats = []
        text = gen.program()
        try:
            assemble(text)
            break
        except AsmError:
            if far:
                raise
    text, n = peephole(text)
    return text, gen.stats, tp


def demo():
    tp = tac(SAMPLE)
    optimize(tp)
    f = tp.funs['fib']
    g, after, bs = interference(f, tp)
    print('fib 的冲突图（谁和谁同时活着）：')
    for v in sorted(g):
        print('    %-4s 和 %s' % (v, ', '.join(sorted(g[v])) or '谁都不冲突'))
    col, spilled = color(g, spill_cost(f, bs))
    print('只看冲突图，三种颜色就够：', {v: REGS[c] for v, c in sorted(col.items())}, '溢出：', spilled or '没有')
    reg, spilled, pre, g, after, bs = allocate(f, tp)
    print('可是 n 和 t2 要跨过调用活着，放寄存器每次调用都得 PUSH、POP，不如放内存：', pre, '；最后的分配：', dict(sorted(reg.items())))
    text, stats, tp2 = compile_opt23(SAMPLE)
    lines = strip_comments(text)
    a, b = lines.index('f_fib:'), lines.index('f_fib.ret:')
    print('fib 用了寄存器以后的汇编：')
    print('\n'.join(lines[a:b + 5]))
    tpl = tac(LOOP21)
    optimize(tpl)
    for fn in ('fill', 'main'):
        f = tpl.funs[fn]
        g, after, bs = interference(f, tpl)
        reg, spilled, pre, g, after, bs = allocate(f, tpl)
        print('LOOP21 的 %s：%d 个变量，放进寄存器 %d 个 %s，留在内存 %d 个；只用线性扫描会溢出 %d 个' % (fn, len(g), len(reg), sorted(reg), len(spilled), len(linear_scan(f, tpl))))
    print('在小芯上执行的指令条数：')
    for name, _ in BENCH:
        src = bench_src(name)
        o1, s1, z1 = run_dao(src)
        t21, st, tp3 = compile_opt21(src)
        o2, s2, z2 = run_text(t21)
        t23, st, tp4 = compile_opt23(src)
        o3, s3, z3 = run_text(t23)
        print('    %-8s 第 17 步 %6d → 第 21 步 %6d → 第 23 步 %6d（只剩 %4.1f%%），机器码 %d → %d 个字，输出一样：%s' % (name, s1, s2, s3, 100 * s3 / s1, z1, z3, o1 == o2 == o3))
