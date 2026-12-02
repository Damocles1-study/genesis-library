# 第 24 步新写的代码
# ---------- 第 24 步 · 指令调度 ----------
# 小芯的流水线（《芯》第二十章）：有旁路，可是“刚读的数马上就用”还要等一拍；跳转默认“先当不跳”，真跳了要白扔两拍。
# 给小芯加一个计时器，再在每个基本块里重新排一排指令的先后，让等待的拍数少一点。
class TimedXiaoxin(Xiaoxin):
    """多数一条指令一拍；读内存的下一条马上用它：多等一拍；真的跳了（分支跳了、JAL、JR）：多等两拍"""
    def __init__(self, prog, start=0):
        Xiaoxin.__init__(self, prog, start)
        self.cycles = self.stalls = self.flush = 0
        self.last_load = None

    def reads(self, w):
        op, rd, rs, rt = w >> 12, (w >> 9) & 7, (w >> 6) & 7, (w >> 3) & 7
        if op in (0, 1):
            return {rs, rt}
        if op in (2, 3, 9):
            return {rs}
        if op == 4:
            return {rd, rs}
        if op == 6:
            return {rd}
        return set()

    def step(self):
        w = self.mem[self.pc]
        pc = self.pc
        if self.last_load and self.last_load in self.reads(w):
            self.stalls += 1
        Xiaoxin.step(self)
        op, rd = w >> 12, (w >> 9) & 7
        self.last_load = rd if op == 3 and rd else None
        if self.pc != wrap(pc + 1) and not self.halted:
            self.flush += 2
        self.cycles = self.steps + self.stalls + self.flush


def run_timed(text, limit=20_000_000):
    prog = assemble(text)
    m = TimedXiaoxin(prog, prog['labels']['start'])
    out = m.run(limit)
    return out, m


ALU_W = {'ADD', 'SUB', 'AND', 'OR', 'XOR', 'SHL', 'SHR', 'SAR', 'MUL', 'MULH', 'DIV', 'REM', 'ADDI', 'CMP', 'MOV'}


def deps_of(line):
    """一行汇编：读哪些、写哪些（寄存器、标志位 f、内存 m、栈指针）"""
    p = line.split(None, 1)
    m = p[0].upper()
    a = [x.strip() for x in p[1].split(',')] if len(p) > 1 else []
    rd, wr = set(), set()
    regs = lambda s: set(re.findall(r'\br[1-7]\b', s))
    if m in ('LW',):
        wr |= regs(a[0])
        rd |= regs(a[1]) | {'m'}
    elif m == 'SW':
        rd |= regs(a[0]) | regs(a[1])
        wr |= {'m'}
        rd |= {'m'}
    elif m in ('LLI', 'SET'):
        wr |= regs(a[0])
    elif m == 'LHI':
        wr |= regs(a[0])
        rd |= regs(a[0])
    elif m == 'CMP':
        rd |= regs(a[0]) | regs(a[1])
    elif m in ('PUSH', 'POP'):
        rd |= {'r6', 'm'} | (regs(a[0]) if m == 'PUSH' else set())
        wr |= {'r6', 'm'} | (regs(a[0]) if m == 'POP' else set())
    elif m in ALU_W:
        wr |= regs(a[0])
        for x in a[1:]:
            rd |= regs(x)
    if m in ALU_W:
        wr.add('f')
    return rd, wr, m


def schedule_block(lines):
    """表调度：画出依赖图（谁必须在谁前面），按“到结尾最长的那条路”排优先级，读内存后面尽量插一条不相关的指令"""
    n = len(lines)
    info = [deps_of(l.split(';')[0].strip()) for l in lines]
    succ = [set() for _ in range(n)]
    lat = [2 if info[i][2] == 'LW' else 1 for i in range(n)]
    for j in range(n):
        rj, wj, mj = info[j]
        for i in range(j):
            ri, wi, mi = info[i]
            if (wi & rj) or (wi & wj) or (ri & wj):
                succ[i].add(j)
    prio = [0] * n
    for i in reversed(range(n)):
        prio[i] = lat[i] + max((prio[j] for j in succ[i]), default=0)
    npred = [0] * n
    for i in range(n):
        for j in succ[i]:
            npred[j] += 1
    ready_at = [0] * n
    order, t, done = [], 0, set()
    avail = [i for i in range(n) if npred[i] == 0]
    while avail:
        ok = [i for i in avail if ready_at[i] <= t]
        pick = max(ok or avail, key=lambda i: (prio[i], -i))
        avail.remove(pick)
        order.append(pick)
        t = max(t, ready_at[pick]) + 1
        for j in succ[pick]:
            npred[j] -= 1
            ready_at[j] = max(ready_at[j], t - 1 + lat[pick])
            if npred[j] == 0:
                avail.append(j)
    return [lines[i] for i in order]


def schedule(text):
    """按基本块切开（标号、跳转、调用、返回都是边界），每块里重新排"""
    out, block = [], []
    moved = 0
    barrier = ('B', 'BEQ', 'BNE', 'BLT', 'BGE', 'BLO', 'BHS', 'BMI', 'JAL', 'CALL', 'JR', 'RET', 'HALT')

    def flush():
        nonlocal moved
        if block:
            new = schedule_block(block)
            moved += sum(1 for x, y in zip(block, new) if x != y)
            out.extend(new)
            block.clear()
    for line in strip_comments(text):
        s = line.split(';')[0].strip()
        word = s.split()[0].upper() if s else ''
        if re.match(r'^[\w.$]+:', s) or word.startswith('.') or not s:
            flush()
            out.append(line)
        elif word in barrier:
            flush()
            out.append(line)
        else:
            block.append(line)
    flush()
    return '\n'.join(out), moved


def demo():
    print('同样的机器码，按流水线算要多少拍（第 23 步的编译结果）：')
    for name, _ in BENCH:
        src = bench_src(name)
        t23, st, tp = compile_opt23(src)
        o1, m1 = run_timed(t23)
        t24, moved = schedule(t23)
        o2, m2 = run_timed(t24)
        print('    %-8s 指令 %6d 条：读后马上用 %5d 拍、跳转扔掉 %5d 拍，一共 %6d 拍 → 重排 %3d 行以后 %5d + %5d，一共 %6d 拍，输出一样：%s' % (
            name, m1.steps, m1.stalls, m1.flush, m1.cycles, moved, m2.stalls, m2.flush, m2.cycles, o1 == o2))
    t23, st, tp = compile_opt23(LOOP21)
    lines = strip_comments(t23)
    a = lines.index('f_fill:')
    seg = lines[a:a + 40]
    t24, moved = schedule('\n'.join(seg))
    print('fill 开头一段，重排前后（左：原来，右：重排以后）：')
    for x, y in zip(seg, t24.split('\n')):
        print('    %-32s %s%s' % (x.strip(), y.strip(), '   ←' if x != y else ''))
    for name in ('SAMPLE', 'PRIMES', 'LOOP21'):
        m0 = run_timed(compile_dao(bench_src(name))[0])[1]
        m4 = run_timed(schedule(compile_opt23(bench_src(name))[0])[0])[1]
        print('%-7s 第 17 步 %6d 拍 → 第 24 步 %6d 拍，快了 %.1f 倍' % (name, m0.cycles, m4.cycles, m0.cycles / m4.cycles))
