# 第 8 步新写的代码
# ---------- 第 8 步 · 类型检查 ----------
# 每个值都有类型：int 是整数，bool 是真假，str 是字符串，[int; 10] 是十个整数的数组，fn(int) -> int 是函数。
# 类型检查器给每个表达式算出类型，看有没有“把真假当整数加”这样的错。
def compat(want, got):
    """want 那儿能不能放一个 got：一样就行；要数组引用 [int] 时，[int; N] 也行"""
    if want == got:
        return True
    if isinstance(want, tuple) and isinstance(got, tuple) and want[0] in ('ref', 'arr') and got[0] in ('ref', 'arr'):
        return want[0] == 'ref' or got[0] == 'arr'
    return False


def always_returns(s):
    """这段语句是不是不管走哪条路都会 return（保守的判断：while 算不会）"""
    if s is None:
        return False
    if s.kind == 'Return':
        return True
    if s.kind == 'Block':
        return any(always_returns(x) for x in s.stmts)
    if s.kind == 'If':
        return always_returns(s.then) and always_returns(s.els)
    return False


class Checker:
    def __init__(self):
        self.errors = []
        self.ret = []

    def err(self, line, msg):
        self.errors.append('第 %d 行：%s' % (line, msg))

    def check(self, prog):
        for d in prog.decls:
            if d.kind == 'Fn':
                self.sig(d)
        for d in prog.decls:
            if d.kind == 'Fn':
                self.fn(d)
            else:
                self.var(d)
        return self

    def sig(self, f):
        ps = []
        for p, t in f.params:
            if t is None:
                self.err(f.line, '参数 %s 没写类型（第 9 步的类型推断会帮你补上）' % p)
                t = 'int'
            ps.append(t)
        f.sym.ty = ('fn', tuple(ps), f.ret or 'void')

    def fn(self, f):
        if f.sym.ty is None:
            self.sig(f)
        for i, s in enumerate(f.syms[:len(f.params)]):
            s.ty = f.sym.ty[1][i]
        self.ret.append(f.sym.ty[2])
        self.block(f.body)
        if f.sym.ty[2] != 'void' and not always_returns(f.body):
            self.err(f.line, '函数 %s 要交回 %s，可是有的路走到末尾也没有 return' % (f.name, type_str(f.sym.ty[2])))
        self.ret.pop()

    def var(self, v):
        t = None
        if v.init:
            t = self.expr(v.init)
        if v.type:
            if t and not compat(v.type, t):
                self.err(v.line, '变量 %s 是 %s，不能用 %s 当初值' % (v.name, type_str(v.type), type_str(t)))
            t = v.type
        if t is None:
            self.err(v.line, '变量 %s 要么写类型，要么给初值' % v.name)
            t = 'int'
        if t == 'void':
            self.err(v.line, '变量 %s 的初值没有值（那个函数什么也不交回）' % v.name)
        v.sym.ty = t

    def block(self, b):
        for s in b.stmts:
            self.stmt(s)

    def stmt(self, s):
        k = s.kind
        if k == 'Var':
            self.var(s)
        elif k == 'Fn':
            self.sig(s)
            self.fn(s)
        elif k == 'Block':
            self.block(s)
        elif k in ('If', 'While'):
            t = self.expr(s.cond)
            if t != 'bool':
                self.err(s.line, '%s 后面的条件要是 bool，这里是 %s' % (k.lower(), type_str(t)))
            self.block(s.then if k == 'If' else s.body)
            if k == 'If' and s.els:
                self.stmt(s.els)
        elif k == 'Return':
            want = self.ret[-1]
            got = self.expr(s.value) if s.value else 'void'
            if not compat(want, got):
                self.err(s.line, '这个函数要交回 %s，这里交回的是 %s' % (type_str(want), type_str(got)))
        elif k == 'Assign':
            want, got = self.expr(s.target), self.expr(s.value)
            if isinstance(want, tuple) and want[0] == 'arr':
                self.err(s.line, '整个数组不能直接赋值，要一格一格地写')
            elif not compat(want, got):
                self.err(s.line, '%s 是 %s，不能把 %s 赋给它' % (ex(s.target), type_str(want), type_str(got)))
        elif k == 'ExprStmt':
            self.expr(s.expr)

    def expr(self, e):
        e.ty = self.expr_(e)
        return e.ty

    def expr_(self, e):
        k = e.kind
        if k == 'Num':
            return 'int'
        if k == 'Bool':
            return 'bool'
        if k == 'Str':
            return 'str'
        if k == 'Name':
            return e.sym.ty if e.sym and e.sym.ty else 'int'
        if k == 'Un':
            t = self.expr(e.e)
            want = 'bool' if e.op == 'not' else 'int'
            if t != want:
                self.err(e.line, '“%s”要的是 %s，这里是 %s' % (e.op, want, type_str(t)))
            return want
        if k == 'Bin':
            a, b = self.expr(e.l), self.expr(e.r)
            if e.op in ('and', 'or'):
                if a != 'bool' or b != 'bool':
                    self.err(e.line, '“%s”两边都要是 bool，这里是 %s 和 %s' % (e.op, type_str(a), type_str(b)))
                return 'bool'
            if e.op in ('==', '!='):
                if a != b or a not in ('int', 'bool'):
                    self.err(e.line, '“%s”两边要是同样的 int 或 bool，这里是 %s 和 %s' % (e.op, type_str(a), type_str(b)))
                return 'bool'
            if a != 'int' or b != 'int':
                self.err(e.line, '“%s”两边都要是 int，这里是 %s 和 %s' % (e.op, type_str(a), type_str(b)))
            return 'bool' if e.op in CMP else 'int'
        if k == 'Index':
            a, i = self.expr(e.arr), self.expr(e.idx)
            if not (isinstance(a, tuple) and a[0] in ('arr', 'ref')):
                self.err(e.line, '%s 不是数组，不能用 [ ]' % ex(e.arr))
            if i != 'int':
                self.err(e.line, '数组的下标要是 int')
            return 'int'
        if k == 'Call':
            f = self.expr(e.fn)
            args = [self.expr(a) for a in e.args]
            if not (isinstance(f, tuple) and f[0] == 'fn'):
                self.err(e.line, '%s 不是函数，不能调用' % ex(e.fn))
                return 'int'
            if len(args) != len(f[1]):
                self.err(e.line, '%s 要 %d 个参数，这里给了 %d 个' % (ex(e.fn), len(f[1]), len(args)))
            for i, (w, g) in enumerate(zip(f[1], args)):
                if not compat(w, g):
                    self.err(e.line, '%s 的第 %d 个参数要 %s，这里是 %s' % (ex(e.fn), i + 1, type_str(w), type_str(g)))
            return f[2]
        return 'int'


BAD_TYPES = '''fn half(n: int) -> int {
    if n > 0 { return n / 2; }
}
fn main() {
    var ok: bool = 3;
    var x = 1 + true;
    if x { print(x); }
    print(half(1, 2));
    var s = "hi" * 2;
    var a: [int; 4];
    a[1] = 5;
    a = 7;
}
'''


def demo():
    prog = parse(SAMPLE)
    resolve(prog)
    c = Checker().check(prog)
    print('SAMPLE 通过类型检查了吗？', '是' if not c.errors else c.errors)
    for d in prog.decls:
        print('    %s : %s' % (d.name, type_str(d.sym.ty)))
    ret = prog.decls[0].body.stmts[1].value
    print('fib 里 return 后面那个算式的类型：%s；它左边那个调用的类型：%s' % (ret.ty, ret.l.ty))
    prog = parse(BAD_TYPES)
    r = resolve(prog)
    c = Checker().check(prog)
    print('一个类型写错了好多处的程序，报出 %d 处：' % len(c.errors))
    for e in c.errors:
        print('   ', e)
