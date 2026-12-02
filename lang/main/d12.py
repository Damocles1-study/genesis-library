# 第 12 步新写的代码
# ---------- 第 12 步 · 函数也是值：闭包 ----------
# 岛语的函数可以写在函数里面，可以当参数传、当返回值交回。
# 里面的函数记住了它“出生”时外面的环境，这样的函数叫闭包。
COUNTER = '''fn make_counter() -> fn() -> int {
    var n = 0;
    fn inc() -> int {
        n = n + 1;
        return n;
    }
    return inc;
}
fn make_adder(k: int) -> fn(int) -> int {
    fn add(x: int) -> int { return x + k; }
    return add;
}
fn main() {
    var c1 = make_counter();
    var c2 = make_counter();
    print(c1()); print(c1()); print(c1());
    print(c2());
    var add10 = make_adder(10);
    print(add10(5));
    print(make_adder(100)(1));
}
'''

SCOPE_TEST = '''var x = 1;
fn show() { print(x); }
fn test() {
    var x = 2;
    show();
}
fn main() { test(); show(); }
'''


def env_chain(env):
    """从里往外列出一条环境链上的名字"""
    out = []
    while env is not None:
        out.append(sorted(k for k in env.vars if not isinstance(env.vars[k], Closure) or env.parent is not None))
        env = env.parent
    return out


def demo():
    prog = front(COUNTER)
    for d in prog.decls:
        print('    %-12s : %s' % (d.name, type_str(d.sym.ty)))
    inc = prog.decls[0].body.stmts[1]
    print('inc 用到了外面的变量：', [s.name for s in inc.free], '；n 被闭包抓住了吗？', prog.decls[0].syms[0].captured)
    it = Interp(prog)
    print('运行：', it.run())
    c = it.call(it.glob.vars['make_counter'], [], it.glob)
    print('make_counter() 交回的闭包：', c, '它记住的环境链：', env_chain(c.env))
    print('同一个程序，两种作用域：')
    print('    静态作用域（看函数写在哪儿）：', run(SCOPE_TEST)[0])
    print('    动态作用域（看函数从哪儿被调用）：', run(SCOPE_TEST, dynamic=True)[0])
