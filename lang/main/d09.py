# 第 9 步新写的代码
# ---------- 第 9 步 · 类型推断 ----------
# 不写类型行不行？让编译器自己“猜”：先给不知道的类型一个代号（a、b、c……），
# 一边看程序一边记下“这两个类型得一样”，再像解方程一样把代号解出来（合一）。
class TVar:
    n = 0

    def __init__(self):
        TVar.n += 1
        self.id = TVar.n
        self.ref = None          # 解出来以后指向真正的类型


def prune(t):
    while isinstance(t, TVar) and t.ref is not None:
        t = t.ref
    return t


def occurs(v, t):
    t = prune(t)
    if t is v:
        return True
    if isinstance(t, tuple) and t[0] == 'fn':
        return any(occurs(v, x) for x in t[1]) or occurs(v, t[2])
    return False


class TypeErr(Exception):
    pass


def unify(a, b):
    """让 a 和 b 成为同一个类型；做不到就报错"""
    a, b = prune(a), prune(b)
    if a is b:
        return
    if isinstance(a, TVar):
        if occurs(a, b):
            raise TypeErr('无限的类型：%s 里面又套着它自己' % tstr(b))
        a.ref = b
        return
    if isinstance(b, TVar):
        unify(b, a)
        return
    if isinstance(a, tuple) and isinstance(b, tuple):
        if a[0] in ('arr', 'ref') and b[0] in ('arr', 'ref'):
            return
        if a[0] == b[0] == 'fn' and len(a[1]) == len(b[1]):
            for x, y in zip(a[1], b[1]):
                unify(x, y)
            unify(a[2], b[2])
            return
    if a != b:
        raise TypeErr('%s 和 %s 对不上' % (tstr(a), tstr(b)))


def tstr(t, names=None):
    names = {} if names is None else names
    t = prune(t)
    if isinstance(t, TVar):
        if t.id not in names:
            names[t.id] = 'abcdefghijk'[len(names) % 11]
        return names[t.id]
    if isinstance(t, tuple) and t[0] == 'fn':
        return 'fn(%s) -> %s' % (', '.join(tstr(x, names) for x in t[1]), tstr(t[2], names))
    return type_str(t)


def zonk(t):
    """把解出来的代号全部换成真正的类型"""
    t = prune(t)
    if isinstance(t, tuple) and t[0] == 'fn':
        return ('fn', tuple(zonk(x) for x in t[1]), zonk(t[2]))
    return t


def free_vars(t, out):
    t = prune(t)
    if isinstance(t, TVar):
        if t not in out:
            out.append(t)
    elif isinstance(t, tuple) and t[0] == 'fn':
        for x in t[1]:
            free_vars(x, out)
        free_vars(t[2], out)
    return out


def instantiate(scheme):
    """“对任何 a 都行”的类型，每用一次就换一组新代号"""
    vs, t = scheme
    m = {v: TVar() for v in vs}

    def go(x):
        x = prune(x)
        if isinstance(x, TVar):
            return m.get(x, x)
        if isinstance(x, tuple) and x[0] == 'fn':
            return ('fn', tuple(go(y) for y in x[1]), go(x[2]))
        return x
    return go(t)


def call_graph_sccs(prog):
    """顶层函数按“谁调用谁”分组（强连通分量，塔扬算法），被调用的组排在前面"""
    fns = [d for d in prog.decls if d.kind == 'Fn']
    calls = {f.sym: [] for f in fns}

    def walk(n, f):
        if isinstance(n, Node):
            if n.kind == 'Name' and n.sym in calls and n.sym not in calls[f.sym]:
                calls[f.sym].append(n.sym)
            for v in n.fields().values():
                walk(v, f)
        elif isinstance(n, list):
            for x in n:
                walk(x, f)
    for f in fns:
        walk(f.body, f)
    index, low, st, on, out, c = {}, {}, [], set(), [], [0]

    def strong(v):
        index[v] = low[v] = c[0]
        c[0] += 1
        st.append(v)
        on.add(v)
        for w in calls[v]:
            if w not in index:
                strong(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = st.pop()
                on.discard(w)
                comp.append(w)
                if w is v:
                    break
            out.append(comp)
    for f in fns:
        if f.sym not in index:
            strong(f.sym)
    return out


class Infer(Checker):
    """在第 8 步的检查器上改：不知道的类型先用代号，规则从“必须相等”变成“合一”"""

    def check(self, prog):
        self.schemes = {}
        for d in prog.decls:
            if d.kind == 'Var':
                self.var(d)
        for comp in call_graph_sccs(prog):
            fs = [s.node for s in comp]
            for f in fs:
                self.sig(f)
            for f in fs:
                self.fn(f)
            for f in fs:                         # 这一组推完了：剩下没解出来的代号，都可以“任意”
                vs = free_vars(f.sym.ty, [])
                self.schemes[f.sym] = (vs, f.sym.ty)
        self.finish(prog)
        return self

    def sig(self, f):
        ps = tuple(t if t else TVar() for p, t in f.params)
        f.sym.ty = ('fn', ps, f.ret or TVar())

    def fn(self, f):
        for s, t in zip(f.syms, f.sym.ty[1]):
            s.ty = t
        self.ret.append(f.sym.ty[2])
        f._has_value = False
        self.block(f.body)
        r = prune(f.sym.ty[2])
        if isinstance(r, TVar) and not self.returned_value(f.body):
            unify(r, 'void')                     # 一个 return 值都没有：什么也不交回
        r = prune(f.sym.ty[2])
        if r != 'void' and not always_returns(f.body):
            self.err(f.line, '函数 %s 要交回 %s，可是有的路走到末尾也没有 return' % (f.name, tstr(r)))
        self.ret.pop()

    def returned_value(self, n):
        if isinstance(n, Node):
            if n.kind == 'Return' and n.value is not None:
                return True
            if n.kind == 'Fn':
                return False
            return any(self.returned_value(v) for v in n.fields().values())
        if isinstance(n, list):
            return any(self.returned_value(x) for x in n)
        return False

    def same(self, a, b, line, what):
        try:
            unify(a, b)
        except TypeErr as e:
            self.err(line, '%s：%s' % (what, e))

    def var(self, v):
        t = self.expr(v.init) if v.init else None
        if v.type:
            if t is not None:
                self.same(v.type, t, v.line, '变量 %s 的初值' % v.name)
            t = v.type
        if t is None:
            t = TVar()
        v.sym.ty = t

    def stmt(self, s):
        k = s.kind
        if k in ('If', 'While'):
            self.same('bool', self.expr(s.cond), s.line, '%s 的条件' % k.lower())
            self.block(s.then if k == 'If' else s.body)
            if k == 'If' and s.els:
                self.stmt(s.els)
        elif k == 'Return':
            self.same(self.ret[-1], self.expr(s.value) if s.value else 'void', s.line, 'return 交回的值')
        elif k == 'Assign':
            want, got = self.expr(s.target), self.expr(s.value)
            if isinstance(prune(want), tuple) and prune(want)[0] == 'arr':
                self.err(s.line, '整个数组不能直接赋值，要一格一格地写')
            else:
                self.same(want, got, s.line, '给 %s 赋值' % ex(s.target))
        elif k == 'Fn':
            self.sig(s)
            self.fn(s)
        else:
            Checker.stmt(self, s)

    def expr_(self, e):
        k = e.kind
        if k == 'Name':
            if e.sym is None:
                return TVar()
            if e.sym in getattr(self, 'schemes', {}):
                return instantiate(self.schemes[e.sym])
            if e.sym.ty is None:
                e.sym.ty = TVar()
            return e.sym.ty
        if k == 'Un':
            want = 'bool' if e.op == 'not' else 'int'
            self.same(want, self.expr(e.e), e.line, '“%s”' % e.op)
            return want
        if k == 'Bin':
            a, b = self.expr(e.l), self.expr(e.r)
            if e.op in ('and', 'or'):
                self.same('bool', a, e.line, '“%s”的左边' % e.op)
                self.same('bool', b, e.line, '“%s”的右边' % e.op)
                return 'bool'
            if e.op in ('==', '!='):
                self.same(a, b, e.line, '“%s”两边' % e.op)
                return 'bool'
            self.same('int', a, e.line, '“%s”的左边' % e.op)
            self.same('int', b, e.line, '“%s”的右边' % e.op)
            return 'bool' if e.op in CMP else 'int'
        if k == 'Index':
            a = prune(self.expr(e.arr))
            if isinstance(a, TVar):
                unify(a, ('ref',))
            elif not (isinstance(a, tuple) and a[0] in ('arr', 'ref')):
                self.err(e.line, '%s 不是数组，不能用 [ ]' % ex(e.arr))
            self.same('int', self.expr(e.idx), e.line, '数组的下标')
            return 'int'
        if k == 'Call':
            f = self.expr(e.fn)
            args = [self.expr(a) for a in e.args]
            r = TVar()
            self.same(f, ('fn', tuple(args), r), e.line, '调用 %s' % ex(e.fn))
            return r
        return Checker.expr_(self, e)

    def finish(self, prog):
        """把树上所有的类型代号换成解出来的类型"""
        def walk(n):
            if isinstance(n, Node):
                if hasattr(n, 'ty'):
                    n.ty = zonk(n.ty)
                if hasattr(n, 'sym') and n.sym is not None and n.sym.ty is not None:
                    n.sym.ty = zonk(n.sym.ty)
                for v in n.fields().values():
                    walk(v)
            elif isinstance(n, list):
                for x in n:
                    walk(x)
        walk(prog)
        for d in prog.decls:
            if d.kind == 'Fn':
                for s in d.syms:
                    s.ty = zonk(s.ty)


def front(src):
    """编译器的前端：读 → 查名字 → 推类型。有错就一起报"""
    prog = parse(src)
    r = resolve(prog)
    if r.errors:
        raise CompileError('\n'.join(r.errors))
    c = Infer().check(prog)
    if c.errors:
        raise CompileError('\n'.join(c.errors))
    return prog


NO_TYPES = '''fn sq(x) { return x * x; }
fn id(x) { return x; }
fn twice(f, x) { return f(f(x)); }
fn is_even(n) { if n == 0 { return true; } return is_odd(n - 1); }
fn is_odd(n) { if n == 0 { return false; } return is_even(n - 1); }
fn main() {
    var a = twice(sq, 3);
    var b = id(true);
    var c = id(7);
    if is_even(a) and b { print(a + c); }
}
'''


def demo():
    prog = parse(NO_TYPES)
    resolve(prog)
    c = Infer().check(prog)
    print('一个参数和返回值都没写类型的程序，推出来的类型：')
    for d in prog.decls:
        vs, t = c.schemes[d.sym]
        names = {}
        s = tstr(t, names)
        print('    %-8s : %s%s' % (d.name, ('对任何 ' + '、'.join(names.values()) + '：') if names else '', s))
    print('错误：', c.errors or '没有')
    print('调用的分组（被调用的在前）：', [[s.name for s in comp] for comp in call_graph_sccs(prog)])
    for bad in ['fn f(x) { return x(x); }\nfn main() { }',
                'fn g(n) { if n { return n + 1; } return 0; }\nfn main() { }',
                'fn h(a: [int; 3]) -> int { return a[0]; }\nfn main() { print(h(5)); }']:
        prog = parse(bad)
        resolve(prog)
        print('  %s\n    → %s' % (bad.split('\n')[0], '；'.join(Infer().check(prog).errors) or '没有错'))
    front(SAMPLE)
    print('SAMPLE 用 front() 走完前端：没有错误。')
