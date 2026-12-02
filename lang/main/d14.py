# 第 14 步新写的代码
# ---------- 第 14 步 · 三地址码 ----------
# 从这一步起，编译器要往“机器”那一头走了。先翻译成一种中间代码：三地址码。
# 每一条最多三个“地址”（两个运算对象、一个结果），长算式拆成一步一步，中间结果起名 t1、t2……
class I:
    """一条三地址码。op 是种类，d 是结果，args 是运算对象（名字是字符串，常量是整数），extra 放运算符、标号、被调用的函数"""
    def __init__(self, op, d=None, args=(), extra=None, line=0):
        self.op, self.d, self.args, self.extra, self.line = op, d, list(args), extra, line

    def __repr__(self):
        a, op = self.args, self.op
        if op == 'bin':
            return '%s = %s %s %s' % (self.d, a[0], self.extra, a[1])
        if op == 'un':
            return '%s = %s%s' % (self.d, '-' if self.extra == 'neg' else 'not ', a[0])
        if op == 'copy':
            return '%s = %s' % (self.d, a[0])
        if op == 'load':
            return '%s = %s[%s]' % (self.d, a[0], a[1])
        if op == 'store':
            return '%s[%s] = %s' % (a[0], a[1], a[2])
        if op == 'addr':
            return '%s = &%s' % (self.d, self.extra)
        if op == 'clear':
            return 'clear %s, %d' % (self.d, self.extra)
        if op == 'label':
            return '%s:' % self.extra
        if op == 'goto':
            return 'goto %s' % self.extra
        if op == 'if':
            return 'if %s %s %s goto %s' % (a[0], self.extra[0], a[1], self.extra[1])
        if op == 'param':
            return 'param %s' % a[0]
        if op == 'call':
            return ('%s = ' % self.d if self.d else '') + 'call %s, %d' % self.extra
        if op == 'ret':
            return 'return' + (' %s' % a[0] if a else '')
        return '%s %s %s %s' % (op, self.d, a, self.extra)


class TFun:
    """一个函数的三地址码：名字、参数、代码、局部变量（含数组）"""
    def __init__(self, name, params):
        self.name, self.params = name, params
        self.code = []
        self.locals = list(params)       # 这个函数自己的变量名（参数、局部变量、临时变量）
        self.arrays = {}                 # 局部数组 → 长度
        self.ntemp = 0
        self.nlabel = 0


class TacGen:
    """把带类型的语法树翻译成三地址码（这一步只管表达式、赋值和数组）"""
    def __init__(self, prog):
        self.prog = prog
        self.globals = {}               # 全局变量名 → 类型
        self.strings = []               # 字符串常量
        for d in prog.decls:
            if d.kind == 'Var':
                self.globals[d.name] = d.sym.ty
        self.names = {}                 # Sym → 在三地址码里用的名字

    def temp(self):
        self.f.ntemp += 1
        t = 't%d' % self.f.ntemp
        self.f.locals.append(t)
        return t

    def emit(self, *a, **kw):
        ins = I(*a, **kw)
        self.f.code.append(ins)
        return ins

    def name_of(self, s):
        if s.kind in ('global', 'fn', 'builtin'):
            return s.name
        if s not in self.names:                       # 局部变量：和别的名字重了就加个点和数字
            n, k = s.name, 1
            while n in self.f.locals or n in self.globals:
                k += 1
                n = '%s.%d' % (s.name, k)
            self.names[s] = n
            if n not in self.f.locals:
                self.f.locals.append(n)
        return self.names[s]

    def is_array(self, name):
        return name in self.f.arrays or (name in self.globals and isinstance(self.globals[name], tuple) and self.globals[name][0] == 'arr')

    def expr(self, e):
        """翻译一个表达式，交回放着结果的“地址”：常量、变量名或临时变量"""
        k = e.kind
        if k == 'Num':
            return e.value
        if k == 'Bool':
            return int(e.value)
        if k == 'Str':
            self.strings.append(e.value)
            t = self.temp()
            self.emit('addr', t, extra='s%d' % len(self.strings))
            return t
        if k == 'Name':
            if e.sym.kind == 'fn':
                t = self.temp()
                self.emit('addr', t, extra=e.id)
                return t
            return self.name_of(e.sym)
        if k == 'Un':
            a = self.expr(e.e)
            t = self.temp()
            self.emit('un', t, [a], 'neg' if e.op == '-' else 'not', line=e.line)
            return t
        if k == 'Bin':
            a = self.expr(e.l)
            b = self.expr(e.r)
            t = self.temp()
            self.emit('bin', t, [a, b], e.op, line=e.line)
            return t
        if k == 'Index':
            a = self.expr(e.arr)
            i = self.expr(e.idx)
            t = self.temp()
            self.emit('load', t, [a, i], line=e.line)
            return t
        if k == 'Call':
            return self.call(e)
        raise CompileError('不认识的表达式 ' + k)

    def call(self, e, want=True):
        args = [self.expr(a) for a in e.args]          # 先把参数都算好，再一个一个 param
        if e.fn.kind == 'Name' and e.fn.sym.kind in ('fn', 'builtin'):
            callee = e.fn.id
        else:
            callee = '*' + str(self.expr(e.fn))        # 函数放在变量里：间接调用
        for a in args:
            self.emit('param', None, [a])
        ret = prune(e.ty) if hasattr(e, 'ty') else 'void'
        t = self.temp() if want and ret != 'void' else None
        self.emit('call', t, extra=(callee, len(args)), line=e.line)
        return t

    def assign(self, s):
        t = s.target
        if t.kind == 'Name':
            v = self.expr(s.value)
            self.emit('copy', self.name_of(t.sym), [v], line=s.line)
        else:
            a = self.expr(t.arr)
            i = self.expr(t.idx)
            v = self.expr(s.value)
            self.emit('store', None, [a, i, v], line=s.line)


def tac_of_stmts(src):
    """第 14 步的小演示：把 main 里的一串赋值翻译成三地址码"""
    prog = front(src)
    g = TacGen(prog)
    f = [d for d in prog.decls if d.kind == 'Fn' and d.name == 'main'][0]
    g.f = TFun('main', [])
    for s in f.body.stmts:
        if s.kind == 'Var':
            if isinstance(s.sym.ty, tuple) and s.sym.ty[0] == 'arr':
                n = g.name_of(s.sym)
                g.f.arrays[n] = s.sym.ty[1]
            elif s.init:
                v = g.expr(s.init)
                g.emit('copy', g.name_of(s.sym), [v])
        elif s.kind == 'Assign':
            g.assign(s)
        elif s.kind == 'ExprStmt':
            g.expr(s.expr) if s.expr.kind != 'Call' else g.call(s.expr, want=False)
    return g.f


def quads(code):
    """四元式：(运算符, 运算对象 1, 运算对象 2, 结果)"""
    out = []
    for ins in code:
        a = ins.args + [None, None]
        if ins.op == 'bin':
            out.append((ins.extra, a[0], a[1], ins.d))
        elif ins.op == 'un':
            out.append(('minus' if ins.extra == 'neg' else 'not', a[0], None, ins.d))
        elif ins.op == 'copy':
            out.append(('=', a[0], None, ins.d))
        elif ins.op == 'load':
            out.append(('=[]', a[0], a[1], ins.d))
        elif ins.op == 'store':
            out.append(('[]=', a[1], a[2], a[0]))
    return out


def triples(code):
    """三元式：不写结果的名字，用“第几条”来指代它的结果"""
    where, out = {}, []
    ref = lambda x: '(%d)' % where[x] if x in where else x
    for ins in code:
        a = [ref(x) for x in ins.args]
        if ins.op == 'bin':
            out.append((ins.extra, a[0], a[1]))
        elif ins.op == 'un':
            out.append(('minus' if ins.extra == 'neg' else 'not', a[0], None))
        elif ins.op == 'load':
            out.append(('=[]', a[0], a[1]))
        elif ins.op == 'copy':
            out.append(('=', ins.d, a[0]))
        elif ins.op == 'store':
            out.append(('[]=', a[0], a[1]))
            out.append(('=', '(%d)' % (len(out) - 1), a[2]))
        if ins.d and ins.d.startswith('t'):
            where[ins.d] = len(out) - 1
    return out


EXPR14 = '''fn main() {
    var a: [int; 10];
    var b = 3;
    var c = 2;
    var i = 4;
    a[i] = b * -c + b * -c;
    var x = (a[i] + 1) * (a[i] - 1);
}
'''


def demo():
    f = tac_of_stmts(EXPR14)
    print('三地址码：')
    for k, ins in enumerate(f.code):
        print('    %2d  %s' % (k, ins))
    print('a[i] = b * -c + b * -c 的四元式：')
    for k, q in enumerate(quads(f.code[3:9])):
        print('    (%d) %s' % (k, ', '.join('_' if x is None else str(x) for x in q)))
    print('同一句的三元式：')
    for k, q in enumerate(triples(f.code[3:9])):
        print('    (%d) %s' % (k, ', '.join('_' if x is None else str(x) for x in q)))
    print('临时变量一共 %d 个：%s' % (f.ntemp, ' '.join(n for n in f.locals if n.startswith('t'))))
