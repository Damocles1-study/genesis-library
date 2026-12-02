# 第 13 步新写的代码
# ---------- 第 13 步 · 字节码和栈式虚拟机 ----------
# 树遍历解释器每次都要在树上爬来爬去。先把树“压平”成一串简单的指令（字节码），
# 再写一个小机器（虚拟机）一条一条执行，就快多了。CPython、Java、Lua 都是这样做的。
class Fun:
    """编译好的一个函数：名字、参数个数、局部变量的格数、字节码"""
    def __init__(self, name, nparams, nslots):
        self.name, self.nparams, self.nslots = name, nparams, nslots
        self.code = []
        self.lines = []

    def __repr__(self):
        return '<字节码函数 %s>' % self.name


class BCompiler:
    def __init__(self, prog):
        self.prog = prog
        self.globals = [d.name for d in prog.decls]
        self.funs = {}

    def compile(self):
        for d in self.prog.decls:
            if d.kind == 'Fn':
                self.funs[d.name] = Fun(d.name, len(d.params), d.nslots)
        init = Fun('<全局初值>', 0, 0)
        self.cur = init
        for d in self.prog.decls:
            if d.kind == 'Var':
                self.var_init(d, glob=True)
        self.emit('RET0')
        for d in self.prog.decls:
            if d.kind == 'Fn':
                self.cur = self.funs[d.name]
                self.loops = []
                self.block(d.body)
                self.emit('RET0')
        return init, self.funs

    def emit(self, op, arg=None, line=0):
        self.cur.code.append((op, arg))
        return len(self.cur.code) - 1

    def patch(self, at, target):
        op, _ = self.cur.code[at]
        self.cur.code[at] = (op, target)

    def here(self):
        return len(self.cur.code)

    def var_init(self, v, glob=False):
        t = v.sym.ty
        if isinstance(t, tuple) and t[0] == 'arr':
            self.emit('CONST', t[1])
            self.emit('NEWARR')
        elif v.init:
            self.expr(v.init)
        else:
            self.emit('CONST', False if t == 'bool' else 0)
        self.store(v.sym)

    def store(self, s):
        if s.kind == 'global':
            self.emit('GSTORE', self.globals.index(s.name))
        else:
            self.emit('STORE', s.slot)

    def block(self, b):
        for s in b.stmts:
            self.stmt(s)

    def stmt(self, s):
        k = s.kind
        if k == 'Var':
            self.var_init(s)
        elif k == 'Fn':
            raise CompileError('第 %d 行：字节码版的岛语还不会编译函数里的函数（闭包要用“上值”，是第二层的任务）' % s.line)
        elif k == 'Block':
            self.block(s)
        elif k == 'If':
            self.expr(s.cond)
            j1 = self.emit('JF')
            self.block(s.then)
            if s.els:
                j2 = self.emit('JMP')
                self.patch(j1, self.here())
                self.stmt(s.els) if s.els.kind != 'Block' else self.block(s.els)
                self.patch(j2, self.here())
            else:
                self.patch(j1, self.here())
        elif k == 'While':
            top = self.here()
            self.expr(s.cond)
            j = self.emit('JF')
            self.loops.append((top, []))
            self.block(s.body)
            self.emit('JMP', top)
            self.patch(j, self.here())
            for b in self.loops.pop()[1]:
                self.patch(b, self.here())
        elif k == 'Break':
            self.loops[-1][1].append(self.emit('JMP'))
        elif k == 'Continue':
            self.emit('JMP', self.loops[-1][0])
        elif k == 'Return':
            if s.value:
                self.expr(s.value)
                self.emit('RET')
            else:
                self.emit('RET0')
        elif k == 'Assign':
            t = s.target
            if t.kind == 'Name':
                self.expr(s.value)
                self.store(t.sym)
            else:
                self.expr(t.arr)
                self.expr(t.idx)
                self.expr(s.value)
                self.emit('SETINDEX')
        elif k == 'ExprStmt':
            self.expr(s.expr)
            self.emit('POP')

    OPS = {'+': 'ADD', '-': 'SUB', '*': 'MUL', '/': 'DIV', '%': 'MOD', '<': 'LT', '<=': 'LE', '>': 'GT', '>=': 'GE', '==': 'EQ', '!=': 'NE'}

    def expr(self, e):
        k = e.kind
        if k in ('Num', 'Bool', 'Str'):
            self.emit('CONST', e.value)
        elif k == 'Name':
            s = e.sym
            if s.kind == 'global':
                self.emit('GLOAD', self.globals.index(s.name))
            elif s.kind == 'fn':
                self.emit('CONST', self.funs[s.name])
            elif s.kind == 'builtin':
                self.emit('CONST', s.name)
            else:
                self.emit('LOAD', s.slot)
        elif k == 'Un':
            self.expr(e.e)
            self.emit('NEG' if e.op == '-' else 'NOT')
        elif k == 'Bin':
            if e.op in ('and', 'or'):                 # 短路：左边已经能决定结果，右边就不算了
                self.expr(e.l)
                self.emit('DUP')
                j = self.emit('JF' if e.op == 'and' else 'JT')
                self.emit('POP')
                self.expr(e.r)
                self.patch(j, self.here())
            else:
                self.expr(e.l)
                self.expr(e.r)
                self.emit(self.OPS[e.op])
        elif k == 'Index':
            self.expr(e.arr)
            self.expr(e.idx)
            self.emit('INDEX')
        elif k == 'Call':
            if e.fn.kind == 'Name' and e.fn.sym.kind == 'fn':
                for a in e.args:
                    self.expr(a)
                self.emit('CALL', (self.funs[e.fn.id], len(e.args)))
            elif e.fn.kind == 'Name' and e.fn.sym.kind == 'builtin':
                for a in e.args:
                    self.expr(a)
                self.emit('BUILTIN', (e.fn.id, len(e.args)))
            else:
                self.expr(e.fn)
                for a in e.args:
                    self.expr(a)
                self.emit('CALLV', len(e.args))


def bc_compile(src):
    prog = front(src)
    return BCompiler(prog).compile()


def dis(f):
    """把一个字节码函数打印出来（像 Python 的 dis）"""
    lines = []
    for i, (op, arg) in enumerate(f.code):
        a = '' if arg is None else (arg[0].name + ', %d' % arg[1] if op == 'CALL' else '%s, %d' % arg if op == 'BUILTIN' else repr(arg) if op == 'CONST' else str(arg))
        lines.append('    %3d  %-9s %s' % (i, op, a))
    return '\n'.join(lines)


class VM:
    def __init__(self, init, funs, limit=50_000_000):
        self.funs = funs
        self.glob = [0] * 64
        self.out = []
        self.count = 0
        self.limit = limit
        self.run_fun(init, [])

    def builtin(self, name, a):
        if name == 'print':
            self.out.append('%d ' % a[0])
        elif name == 'putc':
            self.out.append(chr(a[0] & 0x7F))
        elif name == 'puts':
            self.out.append(a[0] + '\n')
        elif name == 'new':
            return [0] * a[0]
        elif name == 'peek':
            return 0
        return None

    def run_fun(self, f, args):
        """分派循环：取一条字节码，看它是什么，做它要做的事。整个虚拟机就是这一个大循环"""
        st = []
        loc = list(args) + [0] * (f.nslots - len(args))
        code, pc, g = f.code, 0, self.glob
        while True:
            op, arg = code[pc]
            pc += 1
            self.count += 1
            if op == 'CONST':
                st.append(arg)
            elif op == 'LOAD':
                st.append(loc[arg])
            elif op == 'STORE':
                loc[arg] = st.pop()
            elif op == 'GLOAD':
                st.append(g[arg])
            elif op == 'GSTORE':
                g[arg] = st.pop()
            elif op == 'ADD':
                b = st.pop()
                st[-1] = signed(st[-1] + b)
            elif op == 'SUB':
                b = st.pop()
                st[-1] = signed(st[-1] - b)
            elif op == 'MUL':
                b = st.pop()
                st[-1] = signed(st[-1] * b)
            elif op in ('DIV', 'MOD'):
                b = st.pop()
                if b == 0:
                    raise DaoError('除以 0')
                st[-1] = eval_bin('/' if op == 'DIV' else '%', st[-1], b)
            elif op == 'LT':
                b = st.pop()
                st[-1] = st[-1] < b
            elif op == 'LE':
                b = st.pop()
                st[-1] = st[-1] <= b
            elif op == 'GT':
                b = st.pop()
                st[-1] = st[-1] > b
            elif op == 'GE':
                b = st.pop()
                st[-1] = st[-1] >= b
            elif op == 'EQ':
                b = st.pop()
                st[-1] = st[-1] == b
            elif op == 'NE':
                b = st.pop()
                st[-1] = st[-1] != b
            elif op == 'NEG':
                st[-1] = signed(-st[-1])
            elif op == 'NOT':
                st[-1] = not st[-1]
            elif op == 'JMP':
                pc = arg
            elif op == 'JF':
                if not st.pop():
                    pc = arg
            elif op == 'JT':
                if st.pop():
                    pc = arg
            elif op == 'DUP':
                st.append(st[-1])
            elif op == 'POP':
                st.pop()
            elif op == 'INDEX':
                i = st.pop()
                st[-1] = st[-1][i]
            elif op == 'SETINDEX':
                v, i = st.pop(), st.pop()
                st.pop()[i] = v
            elif op == 'NEWARR':
                st[-1] = [0] * st[-1]
            elif op == 'CALL':
                fn, n = arg
                args = st[len(st) - n:]
                del st[len(st) - n:]
                st.append(self.run_fun(fn, args))
            elif op == 'CALLV':
                args = st[len(st) - arg:]
                del st[len(st) - arg:]
                fn = st.pop()
                st.append(self.builtin(fn, args) if isinstance(fn, str) else self.run_fun(fn, args))
            elif op == 'BUILTIN':
                name, n = arg
                args = st[len(st) - n:]
                del st[len(st) - n:]
                st.append(self.builtin(name, args))
            elif op == 'RET':
                return st.pop()
            elif op == 'RET0':
                return None
            if self.count > self.limit:
                raise DaoError('跑了 %d 条字节码还没停' % self.limit)


def vm_run(src, entry='main'):
    init, funs = bc_compile(src)
    vm = VM(init, funs)
    vm.run_fun(funs[entry], [])
    return ''.join(vm.out), vm


FIB_BENCH = '''fn fib(n: int) -> int {
    if n < 2 { return n; }
    return fib(n - 1) + fib(n - 2);
}
fn main() { print(fib(20)); }
'''


def demo():
    init, funs = bc_compile(SAMPLE)
    print('fib 的字节码：')
    print(dis(funs['fib']))
    print('main 的字节码有 %d 条。' % len(funs['main'].code))
    out, vm = vm_run(SAMPLE)
    print('虚拟机运行 SAMPLE：', out.replace('\n', '\\n'), '（执行了 %d 条字节码）' % vm.count)
    print('和树遍历解释器打的一样吗？', out == run(SAMPLE)[0])
    print('和第 11 步一样跑筛法：', vm_run(PRIMES)[0].split('\n')[1])
    t0 = time.perf_counter()
    o1, it = run(FIB_BENCH)
    t1 = time.perf_counter()
    o2, vm = vm_run(FIB_BENCH)
    t2 = time.perf_counter()
    print('算 fib(20) = %s：树遍历 %.2f 秒（走了 %d 个结点），虚拟机 %.2f 秒（%d 条字节码），快了约 %.1f 倍' % (
        o1.strip(), t1 - t0, it.steps, t2 - t1, vm.count, (t1 - t0) / (t2 - t1)))
    try:
        bc_compile(COUNTER)
    except CompileError as e:
        print('闭包呢？', e)
