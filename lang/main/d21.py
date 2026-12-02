# 第 21 步新写的代码
# ---------- 第 21 步 · 全局优化 ----------
# 拿着第 20 步的分析结果，在整个函数上动手：
#   常量传播（到达定值）、复制传播、公共子表达式（可用表达式）、删除死代码（活跃变量）、
#   折掉判断得出的跳转、删掉走不到的块、把循环里不变的计算挪到循环前面（循环不变式外提）。
def at_points(f, tp, analysis):
    """在每一条指令“执行之前”的集合：给到达定值和可用表达式用"""
    IN, OUT, rounds, bs = analysis(f, tp)
    vs = scalar_vars(f, tp)
    pts = {}
    for b in bs:
        cur = set(IN[b])
        for i, ins in enumerate(b.code):
            pts[id(ins)] = set(cur)
            if analysis is reaching:
                d, u = defs_uses(ins, vs)
                for v in d:
                    cur = {t for t in cur if t[0] != v} | {(v, b.k, i)}
            else:
                if ins.op == 'bin' and ins.d not in ins.args:
                    cur.add((ins.extra,) + tuple(ins.args))
                if ins.d:
                    cur = {e for e in cur if ins.d not in e[1:]}
                if ins.op == 'call':
                    cur = {e for e in cur if not any(isinstance(a, str) and a not in f.locals for a in e[1:])}
    return pts, bs


def const_prop(f, tp):
    """常量传播：用到 x 的地方，如果所有能到达它的 x 的定值都是“x = 同一个常量”，就直接换成那个常量"""
    pts, bs = at_points(f, tp, reaching)
    vs = scalar_vars(f, tp)
    where = {(b.k, i): ins for b in bs for i, ins in enumerate(b.code)}
    n = 0
    for b in bs:
        for ins in b.code:
            here = pts[id(ins)]
            new = []
            for x in ins.args:
                if isinstance(x, str) and x in vs:
                    ds = [t for t in here if t[0] == x]
                    vals = set()
                    for v, bk, k in ds:
                        d = where.get((bk, k))
                        if d is None or d.op != 'copy' or not isinstance(d.args[0], int):
                            vals = None
                            break
                        vals.add(d.args[0])
                    if ds and vals and len(vals) == 1:
                        x = vals.pop()
                        n += 1
                new.append(x)
            ins.args = new
    return n


def copy_prop(f, tp):
    """复制传播：x = y 以后用 x 的地方换成 y，前提是这里只有这一个 x 的定值到达，而且 y 在这之间没被改过"""
    pts, bs = at_points(f, tp, reaching)
    vs = scalar_vars(f, tp)
    where = {(b.k, i): ins for b in bs for i, ins in enumerate(b.code)}
    n = 0
    for b in bs:
        for ins in b.code:
            here = pts[id(ins)]
            new = []
            for x in ins.args:
                if isinstance(x, str) and x in vs:
                    ds = [t for t in here if t[0] == x]
                    if len(ds) == 1 and ds[0][1] != 'entry':
                        d = where[(ds[0][1], ds[0][2])]
                        y = d.args[0] if d.op == 'copy' else None
                        if isinstance(y, str) and y in vs and y != x:
                            if {t for t in here if t[0] == y} == {t for t in pts[id(d)] if t[0] == y}:
                                x = y
                                n += 1
                new.append(x)
            ins.args = new
    return n


def global_cse(f, tp):
    """全局公共子表达式：a op b 在每条路上都已经算过（可用），就让以前算过的地方顺手存进一个新名字，这里直接用"""
    pts, bs = at_points(f, tp, available)
    n = 0
    for b in bs:
        for k, ins in enumerate(b.code):
            if ins.op != 'bin':
                continue
            e = (ins.extra,) + tuple(ins.args)
            if e not in pts[id(ins)]:
                continue
            f.ntemp += 1
            u = 'c%d' % f.ntemp
            f.locals.append(u)
            for b2 in bs:                              # 所有算 e 的地方：先算进 u，再复制给原来的名字
                code2 = []
                for x in b2.code:
                    if x is not ins and x.op == 'bin' and (x.extra,) + tuple(x.args) == e and not getattr(x, '_cse', False):
                        y = I('bin', u, list(x.args), x.extra, line=x.line)
                        y._cse = True
                        code2 += [y, I('copy', x.d, [u], line=x.line)]
                    else:
                        code2.append(x)
                b2.code = code2
            b.code[b.code.index(ins)] = I('copy', ins.d, [u], line=ins.line)
            n += 1
            f.code = [x for bb in bs for x in bb.code]
            return n + global_cse(f, tp)            # 改动以后重新分析
    return n


def dce(f, tp):
    """删除死代码：给一个以后不会再用到的变量赋值（又没有别的作用），这一句就删掉"""
    total = 0
    while True:
        IN, OUT, rounds, bs = liveness(f, tp)
        vs = scalar_vars(f, tp)
        n = 0
        for b in bs:
            live = set(OUT[b])
            keep = []
            for ins in reversed(b.code):
                d, u = defs_uses(ins, vs)
                if ins.op in ('copy', 'bin', 'un', 'load') and d and not (d & live):
                    n += 1
                    continue
                live = (live - d) | u
                keep.append(ins)
            b.code = list(reversed(keep))
        f.code = [x for b in bs for x in b.code]
        total += n
        if not n:
            return total


def fold_branches(f):
    """常量的判断：if 3 < 5 goto L 变成 goto L，if 5 < 3 goto L 直接删掉；再删掉走不到的块"""
    n = 0
    code = []
    for ins in f.code:
        if ins.op == 'if' and all(isinstance(x, int) for x in ins.args):
            n += 1
            if eval_bin(ins.extra[0], ins.args[0], ins.args[1]):
                code.append(I('goto', extra=ins.extra[1]))
            continue
        code.append(ins)
    f.code = code
    bs = blocks(f)
    seen, st = set(), [bs[0]] if bs else []
    while st:
        b = st.pop()
        if b.k in seen:
            continue
        seen.add(b.k)
        st += b.succ
    dead = [b for b in bs if b.k not in seen]
    f.code = [x for b in bs if b.k in seen for x in b.code]
    code = []                                           # goto 紧挨着自己的标号：删掉
    for k, ins in enumerate(f.code):
        if ins.op == 'goto' and k + 1 < len(f.code) and f.code[k + 1].op == 'label' and f.code[k + 1].extra == ins.extra:
            n += 1
            continue
        code.append(ins)
    f.code = code
    return n + len(dead)


def dominators(bs):
    """支配：从入口到 B 的每条路都经过 A，就说 A 支配 B。简单的迭代：dom(B) = {B} ∪ 所有前驱的 dom 的交集"""
    allb = set(b.k for b in bs)
    dom = {b.k: set(allb) for b in bs}
    dom[bs[0].k] = {bs[0].k}
    changed = True
    while changed:
        changed = False
        for b in bs[1:]:
            new = {b.k} | (set.intersection(*[dom[p.k] for p in b.pred]) if b.pred else set())
            if new != dom[b.k]:
                dom[b.k], changed = new, True
    return dom


def natural_loops(bs):
    """回边 n → h（h 支配 n）；它的自然循环 = h 加上不经过 h 就能走到 n 的所有块"""
    dom = dominators(bs)
    byk = {b.k: b for b in bs}
    loops = []
    for b in bs:
        for s in b.succ:
            if s.k in dom[b.k]:
                body, st = {s.k, b.k}, [b]
                while st:
                    x = st.pop()
                    for p in x.pred:
                        if p.k not in body:
                            body.add(p.k)
                            st.append(p)
                loops.append((s.k, body))
    return loops, byk


def licm(f, tp):
    """循环不变式外提：循环里的 t = a op b，如果 a、b 在循环里都没被改过，就把它挪到循环前面，只算一次"""
    bs = blocks(f)
    loops, byk = natural_loops(bs)
    n = 0
    defcount = Counter(ins.d for ins in f.code if ins.d)
    for h, body in sorted(loops, key=lambda x: len(x[1])):          # 先处理里面的小循环
        bs = blocks(f)
        loops2, byk = natural_loops(bs)
        body = next((bd for hh, bd in loops2 if hh == h and len(bd) == len(body)), None)
        if body is None or not byk[h].label:
            continue
        inside = [x for k in sorted(body) for x in byk[k].code]
        defined = set(x.d for x in inside if x.d)
        moved = []
        changed = True
        while changed:
            changed = False
            for x in inside:
                if x in moved or x.op not in ('bin', 'un') or x.extra in ('/', '%') or not re.match(r'^t\d+$', x.d) or defcount[x.d] != 1:
                    continue
                if all(isinstance(a, int) or (a in f.locals and a not in defined) or a in [m.d for m in moved] for a in x.args):
                    moved.append(x)
                    changed = True
        if not moved:
            continue
        code = [x for x in f.code if x not in moved]
        k = next(i for i, x in enumerate(code) if x.op == 'label' and x.extra == byk[h].label)
        f.code = code[:k] + moved + code[k:]
        n += len(moved)
    return n


def optimize(tp, verbose=False):
    """全局优化的流水线：反复做几遍，直到没有新的改动"""
    stat = Counter()
    for f in tp.funs.values():
        local_opt(f, tp)
        for _ in range(6):
            r = Counter()
            r['常量传播'] += const_prop(f, tp)
            local_opt(f, tp)
            r['折掉的判断和走不到的块'] += fold_branches(f)
            r['复制传播'] += copy_prop(f, tp)
            r['公共子表达式'] += global_cse(f, tp)
            r['循环不变式外提'] += licm(f, tp)
            r['删除死代码'] += dce(f, tp)
            local_opt(f, tp)
            stat += r
            if not sum(r.values()):
                break
    return stat


def compile_opt21(src):
    tp = tac(src)
    stat = optimize(tp)
    text = CodeGen(tp).program()
    try:
        assemble(text)
    except AsmError:
        text = CodeGen(tp, far=True).program()
    text, n = peephole(text)
    return text, stat, tp


LOOP21 = '''var grid: [int; 160];
fn fill(w: int, h: int) {
    var y = 0;
    while y < h {
        var x = 0;
        while x < w {
            grid[y * w + x] = (w * h - (y * w + x)) % 7;
            x = x + 1;
        }
        y = y + 1;
    }
}
fn main() {
    var debug = false;
    fill(16, 10);
    var s = 0;
    var i = 0;
    while i < 160 {
        if debug { print(i); }
        s = s + grid[i] * 2;
        i = i + 1;
    }
    print(s);
}
'''

BENCH = [('SAMPLE', None), ('PRIMES', None), ('IFWHILE', None), ('LOOP21', None), ('FLOW20', None)]


def bench_src(name):
    return globals()[name]


def demo():
    tp = tac(LOOP21)
    print('LOOP21 的 fill，优化以前（%d 条）：' % len(tp.funs['fill'].code))
    print(show_tac(tp.funs['fill']))
    stat = optimize(tp)
    print('优化以后（%d 条）：' % len(tp.funs['fill'].code))
    print(show_tac(tp.funs['fill']))
    print('各种优化做了几处：', dict(stat))
    print('三地址码解释器检查：', run_tac(tp)[0], '=', run(LOOP21)[0])
    print('在小芯上执行的指令条数：')
    for name, _ in BENCH:
        src = bench_src(name)
        o1, s1, z1 = run_dao(src)
        t19, st19, n19 = compile_opt19(src)
        o2, s2, z2 = run_text(t19)
        t21, stat, tp2 = compile_opt21(src)
        o3, s3, z3 = run_text(t21)
        print('    %-8s 第 17 步 %6d → 第 19 步 %6d → 第 21 步 %6d（少了 %4.1f%%），输出一样：%s' % (name, s1, s2, s3, 100 * (s1 - s3) / s1, o1 == o2 == o3))
