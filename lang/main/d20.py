# 第 20 步新写的代码
# ---------- 第 20 步 · 数据流分析 ----------
# 在整个流图上问问题：“这一点上，变量 x 以后还会被用到吗？”（活跃变量）
# “这一点上，x 的值可能是哪几条赋值给的？”（到达定值）“这个算式肯定已经算过了吗？”（可用表达式）
# 三个问题，一个解法：每块一个方程，反复迭代，直到不再变化（不动点）。
def scalar_vars(f, tp):
    """只分析这个函数自己的标量变量（参数、局部变量、临时变量）；数组和全局变量算作“内存”"""
    return set(n for n in f.locals if n not in f.arrays)


def defs_uses(ins, vs):
    d = {ins.d} & vs if ins.d else set()
    u = set(operands(ins)) & vs
    return d, u


def solve(bs, forward, init, entry, transfer, meet):
    """通用的迭代求解：IN 和 OUT，正向或反向，交或并"""
    IN = {b: set(init) for b in bs}
    OUT = {b: set(init) for b in bs}
    rounds, changed = 0, True
    while changed:
        changed = False
        rounds += 1
        for b in (bs if forward else reversed(bs)):
            if forward:
                ins = meet([OUT[p] for p in b.pred]) if b.pred else set(entry)
                out = transfer(b, ins)
                if ins != IN[b] or out != OUT[b]:
                    IN[b], OUT[b], changed = ins, out, True
            else:
                out = meet([IN[s] for s in b.succ]) if b.succ else set(entry)
                ins = transfer(b, out)
                if ins != IN[b] or out != OUT[b]:
                    IN[b], OUT[b], changed = ins, out, True
    return IN, OUT, rounds


union = lambda xs: set().union(*xs) if xs else set()
inter = lambda xs: set.intersection(*[set(x) for x in xs]) if xs else set()


def liveness(f, tp, bs=None):
    """活跃变量（反向、并）：IN[B] = use[B] ∪ (OUT[B] − def[B])"""
    bs = bs or blocks(f)
    vs = scalar_vars(f, tp)

    def transfer(b, out):
        live = set(out)
        for ins in reversed(b.code):
            d, u = defs_uses(ins, vs)
            live = (live - d) | u
        return live
    return solve(bs, False, set(), set(), transfer, union) + (bs,)


def reaching(f, tp, bs=None):
    """到达定值（正向、并）：OUT[B] = gen[B] ∪ (IN[B] − kill[B])。一个“定值”记成 (变量, 块号, 第几条)"""
    bs = bs or blocks(f)
    vs = scalar_vars(f, tp)
    params = {(p, 'entry', 0) for p in f.params}

    def transfer(b, ins):
        cur = set(ins)
        for k, x in enumerate(b.code):
            d, u = defs_uses(x, vs)
            for v in d:
                cur = {t for t in cur if t[0] != v} | {(v, b.k, k)}
        return cur
    return solve(bs, True, set(), params, transfer, union) + (bs,)


def available(f, tp, bs=None):
    """可用表达式（正向、交）：从入口到这一点的每条路上都算过、之后操作数没被改过的算式"""
    bs = bs or blocks(f)
    allx = set()
    for b in bs:
        for x in b.code:
            if x.op == 'bin':
                allx.add((x.extra,) + tuple(x.args))

    glob = lambda x: isinstance(x, str) and x not in f.locals

    def transfer(b, ins):
        cur = set(ins)
        for x in b.code:
            if x.op == 'bin':
                e = (x.extra,) + tuple(x.args)
                if x.d not in x.args:
                    cur.add(e)
            if x.d:
                cur = {e for e in cur if x.d not in e[1:]}
            if x.op == 'call':                   # 调用可能改了全局变量
                cur = {e for e in cur if not any(glob(a) for a in e[1:])}
        return cur
    return solve(bs, True, allx, set(), transfer, inter) + (bs,)


def warnings(f, tp):
    """用活跃变量找“赋了值却再也没人用”的语句"""
    IN, OUT, rounds, bs = liveness(f, tp)
    vs = scalar_vars(f, tp)
    out = []
    for b in bs:
        live = set(OUT[b])
        for ins in reversed(b.code):
            d, u = defs_uses(ins, vs)
            if ins.op in ('copy', 'bin', 'un', 'load') and d and not (d & live) and not re.match(r'^t\d+$', ins.d):
                out.append('第 %d 行：给 %s 赋的值以后再也没有用到' % (ins.line, ins.d))
            live = (live - d) | u
    return sorted(set(out))


FLOW20 = '''fn f(n: int) -> int {
    var a = 0;
    var b = 1;
    var i = 0;
    var unused = n * 2;
    while i < n {
        var t = a + b;
        a = b;
        b = t;
        i = i + 1;
    }
    var k = n + 1;
    k = a * 2;
    return a + n * 2;
}
fn main() { print(f(10)); }
'''


def fmt(s):
    return '{' + ', '.join(sorted(map(str, s))) + '}'


def demo():
    tp = tac(FLOW20)
    f = tp.funs['f']
    bs = blocks(f)
    print('函数 f 的流图：')
    print(show_cfg(bs))
    IN, OUT, rounds, _ = liveness(f, tp, bs)
    print('活跃变量（反向，迭代了 %d 轮）：' % rounds)
    for b in bs:
        print('    %s  IN = %s\n        OUT = %s' % (b, fmt(IN[b]), fmt(OUT[b])))
    IN, OUT, rounds, _ = reaching(f, tp, bs)
    print('到达定值（正向，迭代了 %d 轮）：进入循环头 %s 时，a 可能来自：%s' % (rounds, bs[1], fmt(t for t in IN[bs[1]] if t[0] == 'a')))
    IN, OUT, rounds, _ = available(f, tp, bs)
    print('可用表达式（正向，交，迭代了 %d 轮）：' % rounds)
    for b in bs:
        print('    %s  IN = %s' % (b, fmt(' '.join(map(str, (e[1], e[0], e[2]))) for e in IN[b])))
    print('警告：')
    for w_ in warnings(f, tp):
        print('    ' + w_)
