# 第 25 步新写的代码
# ---------- 第 25 步 · 即时编译 ----------
# 第 13 步的虚拟机每条字节码都要“取出来、看是什么、再去做”。即时编译器（JIT）的想法：
# 一个函数被调用得多了（热了），就在运行的时候把它的字节码翻译成宿主机器的代码，以后直接跑翻译好的。
# 我们的“宿主机器”是 Python：把字节码翻译成一段 Python 源代码，用 exec 变成真正的 Python 函数。
def stack_depths(code):
    """算出每条字节码执行前，操作数栈有多深（编译时就能算出来，第十三章的最大栈深）"""
    eff = {'CONST': 1, 'LOAD': 1, 'GLOAD': 1, 'STORE': -1, 'GSTORE': -1, 'NEG': 0, 'NOT': 0, 'JMP': 0, 'JF': -1, 'JT': -1,
           'DUP': 1, 'POP': -1, 'INDEX': -1, 'SETINDEX': -3, 'NEWARR': 0, 'RET': -1, 'RET0': 0}
    depth = {0: 0}
    work = [0]
    while work:
        pc = work.pop()
        op, arg = code[pc]
        d = depth[pc]
        if op in eff:
            nd = d + eff[op]
        elif op in ('CALL', 'BUILTIN'):
            nd = d - arg[1] + 1
        elif op == 'CALLV':
            nd = d - arg
        else:
            nd = d - 1                                   # 二元运算：弹两个压一个
        nxt = []
        if op == 'JMP':
            nxt = [arg]
        elif op in ('JF', 'JT'):
            nxt = [arg, pc + 1]
        elif op not in ('RET', 'RET0'):
            nxt = [pc + 1]
        for q in nxt:
            if q < len(code) and q not in depth:
                depth[q] = nd
                work.append(q)
    return depth


PYOP = {'ADD': '+', 'SUB': '-', 'MUL': '*', 'LT': '<', 'LE': '<=', 'GT': '>', 'GE': '>=', 'EQ': '==', 'NE': '!='}


def jit_source(f):
    """把一个字节码函数翻译成 Python 源代码：栈上的每一格变成一个局部变量 s0、s1……，每个基本块一个分支"""
    code = f.code
    depth = stack_depths(code)
    leaders = {0}
    for pc, (op, arg) in enumerate(code):
        if op in ('JMP', 'JF', 'JT'):
            leaders.add(arg)
            leaders.add(pc + 1)
        if op in ('RET', 'RET0'):
            leaders.add(pc + 1)
    leaders = sorted(l for l in leaders if l < len(code) and l in depth)
    W = '((%s) + 32768 & 65535) - 32768'               # 16 位绕圈
    lines = ['def jit_%s(%s):' % (f.name, ', '.join('l%d' % i for i in range(f.nparams)) or ''),
             '    ' + ('; '.join('l%d = 0' % i for i in range(f.nparams, f.nslots)) or 'pass'),
             '    b = 0', '    while True:']
    for bi, start in enumerate(leaders):
        end = leaders[bi + 1] if bi + 1 < len(leaders) else len(code)
        lines.append('        %s b == %d:' % ('if' if bi == 0 else 'elif', start))
        body = []
        for pc in range(start, end):
            if pc not in depth:                          # 永远走不到的字节码：不翻译
                continue
            op, arg = code[pc]
            d = depth[pc]
            s = lambda k: 's%d' % k
            if op == 'CONST':
                body.append('%s = %r' % (s(d), arg if not isinstance(arg, Fun) else None))
                if isinstance(arg, Fun):
                    body[-1] = '%s = FUNS[%r]' % (s(d), arg.name)
            elif op == 'LOAD':
                body.append('%s = l%d' % (s(d), arg))
            elif op == 'STORE':
                body.append('l%d = %s' % (arg, s(d - 1)))
            elif op == 'GLOAD':
                body.append('%s = G[%d]' % (s(d), arg))
            elif op == 'GSTORE':
                body.append('G[%d] = %s' % (arg, s(d - 1)))
            elif op in ('ADD', 'SUB', 'MUL'):
                body.append('%s = %s' % (s(d - 2), W % ('%s %s %s' % (s(d - 2), PYOP[op], s(d - 1)))))
            elif op in ('DIV', 'MOD'):
                body.append('%s = eval_bin(%r, %s, %s)' % (s(d - 2), '/' if op == 'DIV' else '%', s(d - 2), s(d - 1)))
            elif op in PYOP:
                body.append('%s = %s %s %s' % (s(d - 2), s(d - 2), PYOP[op], s(d - 1)))
            elif op == 'NEG':
                body.append('%s = %s' % (s(d - 1), W % ('-' + s(d - 1))))
            elif op == 'NOT':
                body.append('%s = not %s' % (s(d - 1), s(d - 1)))
            elif op == 'DUP':
                body.append('%s = %s' % (s(d), s(d - 1)))
            elif op == 'POP':
                pass
            elif op == 'INDEX':
                body.append('%s = %s[%s]' % (s(d - 2), s(d - 2), s(d - 1)))
            elif op == 'SETINDEX':
                body.append('%s[%s] = %s' % (s(d - 3), s(d - 2), s(d - 1)))
            elif op == 'NEWARR':
                body.append('%s = [0] * %s' % (s(d - 1), s(d - 1)))
            elif op == 'CALL':
                fn, n = arg
                body.append('%s = CALL(%r)(%s)' % (s(d - n), fn.name, ', '.join(s(d - n + k) for k in range(n))))
            elif op == 'BUILTIN':
                name, n = arg
                body.append('%s = BUILTIN(%r, [%s])' % (s(d - n), name, ', '.join(s(d - n + k) for k in range(n))))
            elif op == 'CALLV':
                body.append('%s = CALLV(%s, [%s])' % (s(d - arg - 1), s(d - arg - 1), ', '.join(s(d - arg + k) for k in range(arg))))
            elif op == 'JMP':
                body.append('b = %d; continue' % arg)
            elif op == 'JF':
                body.append('if not %s: b = %d; continue' % (s(d - 1), arg))
            elif op == 'JT':
                body.append('if %s: b = %d; continue' % (s(d - 1), arg))
            elif op == 'RET':
                body.append('return %s' % s(d - 1))
            elif op == 'RET0':
                body.append('return None')
        last = code[end - 1][0]
        if last not in ('JMP', 'RET', 'RET0') and end < len(code):
            body.append('b = %d; continue' % end)
        lines += ['            ' + x for x in body] or ['            pass']
    return '\n'.join(lines)


class JitVM(VM):
    """会即时编译的虚拟机：每个函数被调用到第 HOT 次，就翻译成 Python 函数，以后直接调用它"""
    HOT = 2

    def __init__(self, init, funs, limit=50_000_000):
        self.calls = Counter()
        self.compiled = {}
        self.sources = {}
        VM.__init__(self, init, funs, limit)

    def run_fun(self, f, args):
        if f.name in self.compiled:
            return self.compiled[f.name](*args)
        self.calls[f.name] += 1
        if self.calls[f.name] >= self.HOT and f.name != '<全局初值>':
            self.jit(f)
            return self.compiled[f.name](*args)
        return VM.run_fun(self, f, args)

    def jit(self, f):
        src = jit_source(f)
        self.sources[f.name] = src
        env = {'G': self.glob, 'FUNS': self.funs, 'eval_bin': eval_bin,
               'CALL': lambda name: self.compiled.get(name) or (lambda *a: self.run_fun(self.funs[name], list(a))),
               'BUILTIN': self.builtin,
               'CALLV': lambda fn, a: self.builtin(fn, a) if isinstance(fn, str) else self.run_fun(fn, a)}
        exec(compile(src, '<jit %s>' % f.name, 'exec'), env)
        self.compiled[f.name] = env['jit_' + f.name]


def jit_run(src, entry='main'):
    init, funs = bc_compile(src)
    vm = JitVM(init, funs)
    vm.run_fun(funs[entry], [])
    return ''.join(vm.out), vm


FIB22 = FIB_BENCH.replace('fib(20)', 'fib(22)')


def demo():
    init, funs = bc_compile(SAMPLE)
    print('fib 的字节码翻译成的 Python 源代码：')
    print(jit_source(funs['fib']))
    out, vm = jit_run(SAMPLE)
    print('SAMPLE：%s（即时编译了 %s）' % (out.replace('\n', '\\n'), '、'.join(vm.compiled)))
    print('和树遍历解释器一样吗？', out == run(SAMPLE)[0], '；筛法一样吗？', jit_run(PRIMES)[0] == run(PRIMES)[0], '；LOOP21 一样吗？', jit_run(LOOP21)[0] == run(LOOP21)[0])
    t0 = time.perf_counter()
    o1, it = run(FIB22)
    t1 = time.perf_counter()
    o2, vm = vm_run(FIB22)
    t2 = time.perf_counter()
    o3, jv = jit_run(FIB22)
    t3 = time.perf_counter()

    def pyfib(n):
        return n if n < 2 else pyfib(n - 1) + pyfib(n - 2)
    pyfib(22)
    t4 = time.perf_counter()
    print('算 fib(22) = %s：' % o1.strip())
    print('    树遍历解释器  %.3f 秒' % (t1 - t0))
    print('    字节码虚拟机  %.3f 秒' % (t2 - t1))
    print('    即时编译      %.3f 秒（比虚拟机快约 %.0f 倍）' % (t3 - t2, (t2 - t1) / (t3 - t2)))
    print('    直接写 Python %.3f 秒（参照：CPython 自己的字节码虚拟机）' % (t4 - t3))
