# 第 11 步新写的代码
# ---------- 第 11 步 · 树遍历解释器 ----------
# 先不翻译成机器码：直接“走”语法树，走到哪儿算到哪儿。这就是一个解释器。
# 有了它，岛语第一次能跑起来了；后面编译出来的程序，都要和它打出一样的东西。
sys.setrecursionlimit(8000)        # 岛语调用一层，Python 要走好几层：放宽一点


class ReturnSig(Exception):
    def __init__(self, v):
        self.v = v


class BreakSig(Exception):
    pass


class ContinueSig(Exception):
    pass


class DaoError(Exception):
    pass


class Env:
    """一层环境：名字 → 值，外面还有一层（parent）"""
    def __init__(self, parent=None):
        self.vars, self.parent = {}, parent

    def find(self, name):
        e = self
        while e is not None:
            if name in e.vars:
                return e
            e = e.parent
        raise DaoError('找不到 %s' % name)


class Closure:
    def __init__(self, fn, env):
        self.fn, self.env = fn, env

    def __repr__(self):
        return '<函数 %s>' % self.fn.name


class Interp:
    def __init__(self, prog, dynamic=False, limit=5_000_000):
        self.prog, self.dynamic, self.limit = prog, dynamic, limit
        self.out = []
        self.steps = 0          # 走过多少个结点
        self.calls = 0
        self.depth = 0
        self.glob = Env()
        for d in prog.decls:
            if d.kind == 'Fn':
                self.glob.vars[d.name] = Closure(d, self.glob)
        for d in prog.decls:
            if d.kind == 'Var':
                self.glob.vars[d.name] = self.init_value(d, self.glob)

    def run(self, entry='main'):
        self.call(self.glob.vars[entry], [], self.glob)
        return ''.join(self.out)

    def init_value(self, v, env):
        t = v.sym.ty if v.sym else v.type
        if isinstance(t, tuple) and t[0] == 'arr':
            return [0] * t[1]
        return self.eval(v.init, env) if v.init else (False if t == 'bool' else 0)

    def call(self, f, args, caller_env):
        if isinstance(f, str):
            return self.builtin(f, args)
        self.calls += 1
        self.depth += 1
        if self.depth > 400:
            raise DaoError('调用太深了（超过 400 层），是不是递归停不下来？')
        env = Env(caller_env if self.dynamic else f.env)     # 静态作用域：接在函数“出生”的地方
        for (p, t), a in zip(f.fn.params, args):
            env.vars[p] = a
        try:
            self.block(f.fn.body, env, new=False)
            r = None
        except ReturnSig as r_:
            r = r_.v
        self.depth -= 1
        return r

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
        elif name == 'poke':
            pass
        return None

    def block(self, b, env, new=True):
        if new:
            env = Env(env)
        for s in b.stmts:
            self.stmt(s, env)

    def stmt(self, s, env):
        self.steps += 1
        if self.steps > self.limit:
            raise DaoError('走了 %d 步还没停，可能是死循环' % self.limit)
        k = s.kind
        if k == 'Var':
            env.vars[s.name] = self.init_value(s, env)
        elif k == 'Fn':
            env.vars[s.name] = Closure(s, env)
        elif k == 'Block':
            self.block(s, env)
        elif k == 'If':
            if self.eval(s.cond, env):
                self.block(s.then, env)
            elif s.els:
                self.stmt(s.els, env) if s.els.kind != 'Block' else self.block(s.els, env)
        elif k == 'While':
            while self.eval(s.cond, env):
                try:
                    self.block(s.body, env)
                except BreakSig:
                    break
                except ContinueSig:
                    continue
        elif k == 'Return':
            raise ReturnSig(self.eval(s.value, env) if s.value else None)
        elif k == 'Break':
            raise BreakSig()
        elif k == 'Continue':
            raise ContinueSig()
        elif k == 'Assign':
            v = self.eval(s.value, env)
            t = s.target
            if t.kind == 'Name':
                env.find(t.id).vars[t.id] = v
            else:
                arr, i = self.eval(t.arr, env), self.eval(t.idx, env)
                if not 0 <= i < len(arr):
                    raise DaoError('第 %d 行：下标 %d 超出了数组（长 %d）' % (s.line, i, len(arr)))
                arr[i] = v
        elif k == 'ExprStmt':
            self.eval(s.expr, env)

    def eval(self, e, env):
        self.steps += 1
        k = e.kind
        if k in ('Num', 'Bool', 'Str'):
            return e.value
        if k == 'Name':
            if e.id in BUILTIN_TYPES and e.sym is not None and e.sym.kind == 'builtin':
                return e.id
            return env.find(e.id).vars[e.id]
        if k == 'Un':
            v = self.eval(e.e, env)
            return signed(-v) if e.op == '-' else not v
        if k == 'Bin':
            if e.op == 'and':
                return bool(self.eval(e.l, env)) and bool(self.eval(e.r, env))
            if e.op == 'or':
                return bool(self.eval(e.l, env)) or bool(self.eval(e.r, env))
            a, b = self.eval(e.l, env), self.eval(e.r, env)
            if e.op in ('/', '%') and b == 0:
                raise DaoError('第 %d 行：除以 0' % e.line)
            return eval_bin(e.op, a, b)
        if k == 'Index':
            arr, i = self.eval(e.arr, env), self.eval(e.idx, env)
            if not 0 <= i < len(arr):
                raise DaoError('第 %d 行：下标 %d 超出了数组（长 %d）' % (e.line, i, len(arr)))
            return arr[i]
        if k == 'Call':
            f = self.eval(e.fn, env)
            return self.call(f, [self.eval(a, env) for a in e.args], env)
        raise DaoError('不认识的结点 ' + k)


def run(src, **kw):
    """读、查、推，再用树遍历解释器运行。返回 (打印出来的字, 解释器)"""
    it = Interp(front(src), **kw)
    return it.run(), it


PRIMES = '''// 用筛法找出 100 以内的质数
var mark: [int; 100];
fn main() {
    var n = 2;
    var count = 0;
    while n < 100 {
        if mark[n] == 0 {
            print(n);
            count = count + 1;
            var k = n * n;
            while k < 100 { mark[k] = 1; k = k + n; }
        }
        n = n + 1;
    }
    puts("");
    print(count);
}
'''


def demo():
    out, it = run(SAMPLE)
    print('SAMPLE 第一次跑起来了：')
    print('   ', out.replace('\n', '\\n'))
    print('    走了 %d 个结点，调用了 %d 次函数' % (it.steps, it.calls))
    out, it = run(PRIMES)
    print('100 以内的质数：')
    print('   ', out.replace('\n', '\n    '))
    print('16 位的整数会绕圈：', run('fn main() { var x = 32767; print(x + 1); print(-7 / 2); print(-7 % 2); }')[0])
    for bad in ['fn main() { var a: [int; 3]; a[5] = 1; }', 'fn main() { print(1 / (2 - 2)); }', 'fn f(n: int) -> int { return f(n + 1); }\nfn main() { f(0); }']:
        try:
            run(bad)
        except DaoError as e:
            print('运行时错误：', e)
