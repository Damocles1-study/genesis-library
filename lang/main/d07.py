# 第 7 步新写的代码
# ---------- 第 7 步 · 符号表：每个名字是谁 ----------
# 语法树里的 fib、n、i 还只是几个字母。这一步给每个名字找到它的“户口”：在哪儿声明的、是什么东西。
class CompileError(Exception):
    pass


# 从这一步起，语法树的结点上会挂“查出来的东西”（户口 sym、类型 ty……）。比较和画树时不算它们
SEMANTIC = {'sym', 'ty', 'syms', 'free', 'nslots'}
Node.fields = lambda self: {k: v for k, v in self.__dict__.items() if k not in ('kind', 'line') and k not in SEMANTIC and not k.startswith('_')}


class Sym:
    """一个名字的户口：名字、种类（global 全局变量 / local 局部变量 / param 参数 / fn 函数 / builtin 自带函数）、声明的行号"""
    def __init__(self, name, kind, line, owner=None):
        self.name, self.kind, self.line, self.owner = name, kind, line, owner
        self.ty = None          # 类型（第 8、9 步填）
        self.slot = None        # 局部变量在函数里的第几格（第 13、16 步用）
        self.captured = False   # 被里面的函数用到了（闭包，第 12 步）

    def __repr__(self):
        return '%s(%s)' % (self.name, self.kind)


BUILTIN_TYPES = {
    'print': ('fn', ('int',), 'void'),       # 打印一个数和一个空格
    'putc': ('fn', ('int',), 'void'),        # 打印一个字
    'puts': ('fn', ('str',), 'void'),        # 打印一串字和换行
    'peek': ('fn', ('int',), 'int'),         # 读内存（第 27 步读键盘用）
    'poke': ('fn', ('int', 'int'), 'void'),  # 写内存（第 27 步写屏幕用）
    'new': ('fn', ('int',), ('ref',)),       # 在堆上要一个数组（第 18 步）
}


class Resolver:
    def __init__(self):
        self.scopes = []        # 一摞作用域，每层是 {名字: Sym}
        self.fns = []           # 正在处理的函数（一摞，因为函数里可以再定义函数）
        self.loops = 0
        self.errors = []
        self.table = []         # (深度, Sym) 按声明的先后，打印用

    def err(self, line, msg):
        self.errors.append('第 %d 行：%s' % (line, msg))

    def declare(self, name, kind, line, node=None):
        top = self.scopes[-1]
        if name in top:
            self.err(line, '“%s”在这一层已经声明过了（第 %d 行）' % (name, top[name].line))
        owner = self.fns[-1] if self.fns else None
        s = Sym(name, kind, line, owner)
        s.node = node
        if owner is not None and kind in ('local', 'param'):
            s.slot = owner.nslots
            owner.nslots += 1
            owner.syms.append(s)
        top[name] = s
        self.table.append((len(self.scopes) - 1, s))
        return s

    def lookup(self, name, line):
        for sc in reversed(self.scopes):
            if name in sc:
                s = sc[name]
                cur = self.fns[-1] if self.fns else None
                if s.kind in ('local', 'param') and s.owner is not cur:
                    s.captured = True                       # 用到了外面那个函数的变量
                    for f in self.fns[self.fns.index(s.owner) + 1:]:
                        if s not in f.free:
                            f.free.append(s)
                return s
        self.err(line, '“%s”没有声明过' % name)
        return None

    def resolve(self, prog):
        self.scopes.append({})
        for name, ty in BUILTIN_TYPES.items():
            s = self.declare(name, 'builtin', 0)
            s.ty = ty
        self.scopes.append({})
        for d in prog.decls:                    # 先登记所有全局的名字：函数可以先用后写
            d.sym = self.declare(d.name, 'fn' if d.kind == 'Fn' else 'global', d.line, d)
        for d in prog.decls:
            if d.kind == 'Fn':
                self.fn(d, predeclared=True)
            elif d.init:
                self.expr(d.init)
        return prog

    def fn(self, f, predeclared=False):
        if not predeclared:
            f.sym = self.declare(f.name, 'fn', f.line, f)
        f.nslots, f.syms, f.free = 0, [], []
        self.fns.append(f)
        self.scopes.append({})
        saved, self.loops = self.loops, 0
        for p, t in f.params:
            self.declare(p, 'param', f.line)
        self.block(f.body, new_scope=False)
        self.loops = saved
        self.scopes.pop()
        self.fns.pop()

    def block(self, b, new_scope=True):
        if new_scope:
            self.scopes.append({})
        for s in b.stmts:
            self.stmt(s)
        if new_scope:
            self.scopes.pop()

    def stmt(self, s):
        k = s.kind
        if k == 'Var':
            if s.init:
                self.expr(s.init)                 # 先看初值，再登记：var x = x; 右边是外面那个 x
            s.sym = self.declare(s.name, 'local', s.line, s)
        elif k == 'Fn':
            self.fn(s)
        elif k == 'Block':
            self.block(s)
        elif k == 'If':
            self.expr(s.cond)
            self.block(s.then)
            if s.els:
                self.stmt(s.els)
        elif k == 'While':
            self.expr(s.cond)
            self.loops += 1
            self.block(s.body)
            self.loops -= 1
        elif k == 'Return':
            if s.value:
                self.expr(s.value)
        elif k in ('Break', 'Continue'):
            if not self.loops:
                self.err(s.line, '%s 只能写在 while 里面' % k.lower())
        elif k == 'Assign':
            self.expr(s.target)
            if s.target.kind == 'Name' and s.target.sym and s.target.sym.kind in ('fn', 'builtin'):
                self.err(s.line, '“%s”是函数，不能给它赋值' % s.target.id)
            self.expr(s.value)
        elif k == 'ExprStmt':
            self.expr(s.expr)

    def expr(self, e):
        k = e.kind
        if k == 'Name':
            e.sym = self.lookup(e.id, e.line)
        elif k == 'Bin':
            self.expr(e.l)
            self.expr(e.r)
        elif k == 'Un':
            self.expr(e.e)
        elif k == 'Call':
            self.expr(e.fn)
            for a in e.args:
                self.expr(a)
        elif k == 'Index':
            self.expr(e.arr)
            self.expr(e.idx)


def resolve(prog):
    r = Resolver()
    r.resolve(prog)
    return r


SCOPES = '''var count = 0;
fn add(n: int) {
    var old = count;
    count = old + n;
}
fn main() {
    var i = 1;
    while i <= 3 {
        var i2 = i * i;
        add(i2);
        i = i + 1;
    }
    {
        var i = 100;      // 里面这个 i 挡住了外面的 i
        print(i);
    }
    print(count);
}
'''

BAD_NAMES = '''fn main() {
    var a = 1;
    var a = 2;
    print(b);
    print = 3;
    break;
}
'''


def show_table(r):
    for depth, s in r.table:
        if s.kind == 'builtin':
            continue
        where = '全局' if s.owner is None else '函数 %s 的第 %d 格' % (s.owner.name, s.slot) if s.slot is not None else '函数 %s 里' % s.owner.name
        print('    %s%-6s %-7s 第 %d 行声明  %s' % ('  ' * (depth - 1), s.name, s.kind, s.line, where))


def demo():
    r = resolve(parse(SCOPES))
    print('一个有好几层作用域的程序，符号表（缩进 = 第几层作用域）：')
    show_table(r)
    print('错误：', r.errors or '没有')
    prog = parse(SCOPES)
    r = resolve(prog)
    names = []

    def walk(n):
        if isinstance(n, Node):
            if n.kind == 'Name':
                names.append('%s@%d→%s' % (n.id, n.line, n.sym.kind if n.sym.owner is None else n.sym.owner.name + '#' + str(n.sym.slot)))
            for v in n.fields().values():
                walk(v)
        elif isinstance(n, list):
            for x in n:
                walk(x)
    walk(prog)
    print('每个名字用的是哪个户口：', ' '.join(names))
    r = resolve(parse(BAD_NAMES))
    print('一个名字用错的程序：')
    for e in r.errors:
        print('   ', e)
