# 第 15 步新写的代码
# ---------- 第 15 步 · 控制流和回填 ----------
# if 和 while 变成标号和跳转；and、or 变成“短路”的跳转。翻译完整个程序，再用一个三地址码的解释器检查对不对。
class TacGen2(TacGen):
    def label(self):
        self.f.nlabel += 1
        return 'L%d' % self.f.nlabel

    def program(self):
        funs = []
        init = TFun('__init', [])
        self.f = init
        for d in self.prog.decls:
            if d.kind == 'Var':
                if d.init:
                    self.emit('copy', d.name, [self.expr(d.init)], line=d.line)
        self.emit('ret')
        funs.append(init)
        for d in self.prog.decls:
            if d.kind == 'Fn':
                funs.append(self.function(d))
        return TProg(funs, self.globals, self.strings)

    def function(self, fn):
        self.names = {}
        self.f = TFun(fn.name, [])
        for s in fn.syms[:len(fn.params)]:
            self.f.params.append(self.name_of(s))
        self.loops = []
        self.block(fn.body)
        if not self.f.code or self.f.code[-1].op != 'ret':
            self.emit('ret')
        return self.f

    def block(self, b):
        for s in b.stmts:
            self.stmt(s)

    def stmt(self, s):
        k = s.kind
        if k == 'Var':
            n = self.name_of(s.sym)
            t = s.sym.ty
            if isinstance(t, tuple) and t[0] == 'arr':
                self.f.arrays[n] = t[1]
                self.emit('clear', n, extra=t[1], line=s.line)
            else:
                self.emit('copy', n, [self.expr(s.init) if s.init else 0], line=s.line)
        elif k == 'Fn':
            raise CompileError('第 %d 行：小芯版的岛语还不会编译函数里的函数（闭包）' % s.line)
        elif k == 'Block':
            self.block(s)
        elif k == 'Assign':
            self.assign(s)
        elif k == 'ExprStmt':
            if s.expr.kind == 'Call':
                self.call(s.expr, want=False)
            else:
                self.expr(s.expr)
        elif k == 'If':
            lelse, lend = self.label(), self.label()
            self.cond(s.cond, None, lelse)                    # 条件为真就“掉下去”，为假跳到 else
            self.block(s.then)
            if s.els:
                self.emit('goto', extra=lend)
                self.emit('label', extra=lelse)
                self.stmt(s.els) if s.els.kind != 'Block' else self.block(s.els)
                self.emit('label', extra=lend)
            else:
                self.emit('label', extra=lelse)
        elif k == 'While':
            ltop, lend = self.label(), self.label()
            self.emit('label', extra=ltop)
            self.cond(s.cond, None, lend)
            self.loops.append((ltop, lend))
            self.block(s.body)
            self.loops.pop()
            self.emit('goto', extra=ltop)
            self.emit('label', extra=lend)
        elif k == 'Break':
            self.emit('goto', extra=self.loops[-1][1])
        elif k == 'Continue':
            self.emit('goto', extra=self.loops[-1][0])
        elif k == 'Return':
            self.emit('ret', None, [self.expr(s.value)] if s.value else [], line=s.line)

    NEG = {'<': '>=', '>=': '<', '>': '<=', '<=': '>', '==': '!=', '!=': '=='}

    def cond(self, e, lt, lf):
        """把条件翻译成跳转：为真跳到 lt，为假跳到 lf；None 表示“掉下去”，接着执行下一条"""
        if e.kind == 'Bin' and e.op in CMP:
            a, b = self.expr(e.l), self.expr(e.r)
            if lt and lf:
                self.emit('if', None, [a, b], (e.op, lt))
                self.emit('goto', extra=lf)
            elif lt:
                self.emit('if', None, [a, b], (e.op, lt))
            elif lf:
                self.emit('if', None, [a, b], (self.NEG[e.op], lf))
        elif e.kind == 'Bin' and e.op == 'and':
            if lf:
                self.cond(e.l, None, lf)              # 左边假：整个就假，右边不用算了（短路）
                self.cond(e.r, lt, lf)
            else:
                skip = self.label()
                self.cond(e.l, None, skip)
                self.cond(e.r, lt, None)
                self.emit('label', extra=skip)
        elif e.kind == 'Bin' and e.op == 'or':
            if lt:
                self.cond(e.l, lt, None)              # 左边真：整个就真
                self.cond(e.r, lt, lf)
            else:
                skip = self.label()
                self.cond(e.l, skip, None)
                self.cond(e.r, None, lf)
                self.emit('label', extra=skip)
        elif e.kind == 'Un' and e.op == 'not':
            self.cond(e.e, lf, lt)
        elif e.kind == 'Bool':
            if e.value and lt:
                self.emit('goto', extra=lt)
            if not e.value and lf:
                self.emit('goto', extra=lf)
        else:
            v = self.expr(e)
            self.cond_value(v, lt, lf)

    def cond_value(self, v, lt, lf):
        if lt and lf:
            self.emit('if', None, [v, 0], ('!=', lt))
            self.emit('goto', extra=lf)
        elif lt:
            self.emit('if', None, [v, 0], ('!=', lt))
        elif lf:
            self.emit('if', None, [v, 0], ('==', lf))

    def expr(self, e):
        if e.kind == 'Bin' and e.op in ('and', 'or') or (e.kind == 'Un' and e.op == 'not'):
            t = self.temp()                           # 要的是一个值：用跳转算出 1 或 0
            lf, lend = self.label(), self.label()
            self.cond(e, None, lf)
            self.emit('copy', t, [1])
            self.emit('goto', extra=lend)
            self.emit('label', extra=lf)
            self.emit('copy', t, [0])
            self.emit('label', extra=lend)
            return t
        return TacGen.expr(self, e)


class TProg:
    def __init__(self, funs, globals_, strings):
        self.funs = {f.name: f for f in funs}
        self.order = [f.name for f in funs]
        self.globals = globals_
        self.strings = strings


def tac(src):
    return TacGen2(front(src)).program()


def show_tac(f):
    lines = []
    for ins in f.code:
        lines.append(('    %s' if ins.op == 'label' else '        %s') % ins)
    return '\n'.join(lines)


def run_tac(tp, limit=5_000_000):
    """一个三地址码的解释器：检查翻译出来的东西和原来的程序打出一样的结果"""
    out, count = [], [0]
    glob = {}
    for n, t in tp.globals.items():
        glob[n] = [0] * t[1] if isinstance(t, tuple) and t[0] == 'arr' else 0

    def call(fname, args):
        f = tp.funs[fname]
        env = dict(zip(f.params, args))
        labels = {ins.extra: k for k, ins in enumerate(f.code) if ins.op == 'label'}
        params, pc = [], 0

        def val(x):
            if isinstance(x, int):
                return x
            if x in env:
                return env[x]
            if x in glob:
                return glob[x]
            raise DaoError('三地址码里找不到 %s' % x)

        def put(x, v):
            if x in glob and x not in f.locals:
                glob[x] = v
            else:
                env[x] = v
        while True:
            ins = f.code[pc]
            pc += 1
            count[0] += 1
            if count[0] > limit:
                raise DaoError('三地址码跑了太久')
            op, a = ins.op, ins.args
            if op == 'bin':
                put(ins.d, int(eval_bin(ins.extra, val(a[0]), val(a[1]))))
            elif op == 'un':
                put(ins.d, signed(-val(a[0])) if ins.extra == 'neg' else int(not val(a[0])))
            elif op == 'copy':
                put(ins.d, val(a[0]))
            elif op == 'load':
                put(ins.d, val(a[0])[val(a[1])])
            elif op == 'store':
                val(a[0])[val(a[1])] = val(a[2])
            elif op == 'clear':
                env[ins.d] = [0] * ins.extra
            elif op == 'addr':
                put(ins.d, ins.extra if ins.extra in tp.funs else tp.strings[int(ins.extra[1:]) - 1])
            elif op == 'goto':
                pc = labels[ins.extra]
            elif op == 'if':
                if eval_bin(ins.extra[0], val(a[0]), val(a[1])):
                    pc = labels[ins.extra[1]]
            elif op == 'param':
                params.append(val(a[0]))
            elif op == 'call':
                name, n = ins.extra
                args, params = params[len(params) - n:], params[:len(params) - n]
                if name.startswith('*'):
                    name = val(name[1:])
                if name == 'print':
                    out.append('%d ' % args[0])
                    r = None
                elif name == 'putc':
                    out.append(chr(args[0] & 0x7F))
                    r = None
                elif name == 'puts':
                    out.append(args[0] + '\n')
                    r = None
                elif name == 'new':
                    r = [0] * args[0]
                elif name in ('peek', 'poke'):
                    r = 0
                else:
                    r = call(name, args)
                if ins.d:
                    put(ins.d, r)
            elif op == 'ret':
                return val(a[0]) if a else None
    call('__init', [])
    call('main', [])
    return ''.join(out), count[0]


def backpatch_demo(src):
    """龙书式的回填：布尔表达式翻译成编号从 100 开始的四元式，跳转目标先空着，知道了再填（回填）"""
    e = Parser(src).expr()
    code = []

    def emit(s):
        code.append([s, None])
        return len(code) - 1 + 100

    def backpatch(lst, target):
        for q in lst:
            code[q - 100][1] = target

    def B(e):
        """交回 (真出口的列表 truelist, 假出口的列表 falselist)"""
        if e.kind == 'Bin' and e.op == 'or':
            t1, f1 = B(e.l)
            m = len(code) + 100              # 标记 M：右边从这一条开始
            t2, f2 = B(e.r)
            backpatch(f1, m)
            return t1 + t2, f2
        if e.kind == 'Bin' and e.op == 'and':
            t1, f1 = B(e.l)
            m = len(code) + 100
            t2, f2 = B(e.r)
            backpatch(t1, m)
            return t2, f1 + f2
        if e.kind == 'Un' and e.op == 'not':
            t, f = B(e.e)
            return f, t
        t = emit('if %s %s %s goto' % (ex(e.l), e.op, ex(e.r)))
        f = emit('goto')
        return [t], [f]
    tl, fl = B(e)
    return code, tl, fl


IFWHILE = '''fn main() {
    var i = 0;
    var s = 0;
    while i < 10 {
        if i % 3 == 0 or i == 7 {
            s = s + i;
        } else {
            if i > 8 and not (s > 20) { break; }
        }
        i = i + 1;
    }
    print(s);
}
'''


def demo():
    tp = tac(IFWHILE)
    print('一个有 while、if、and、or、break 的程序，main 的三地址码：')
    print(show_tac(tp.funs['main']))
    print('三地址码解释器跑出来：', run_tac(tp)[0], '；树遍历解释器跑出来：', run(IFWHILE)[0])
    for name, src in [('SAMPLE', SAMPLE), ('PRIMES', PRIMES)]:
        o, n = run_tac(tac(src))
        print('%s：三地址码执行了 %d 条，输出和解释器一样吗？%s' % (name, n, o == run(src)[0]))
    code, tl, fl = backpatch_demo('a < b or c < d and e < f')
    print('回填：a < b or c < d and e < f')
    for k, (s, t) in enumerate(code):
        print('    %d: %s %s' % (100 + k, s, '_' if t is None else t))
    print('    真出口 truelist =', tl, '，假出口 falselist =', fl)
