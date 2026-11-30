# 第 2 步新写的代码
# ---------- 第 2 步 · 先行进位：不排队传话 ----------
def AND_OR(terms):
    """与或式：好几项“与”再“或”起来，用两层与非门就能做"""
    firsts = []
    for term in terms:
        firsts.append(NAND(*term))
    return NAND(*firsts)


def carries4(g, p, c0):
    """4 位先行进位：c1 c2 c3 c4 同时算出来，都只要两层门"""
    c1 = AND_OR([[g[0]], [p[0], c0]])
    c2 = AND_OR([[g[1]], [p[1], g[0]], [p[1], p[0], c0]])
    c3 = AND_OR([[g[2]], [p[2], g[1]], [p[2], p[1], g[0]], [p[2], p[1], p[0], c0]])
    c4 = AND_OR([[g[3]], [p[3], g[2]], [p[3], p[2], g[1]], [p[3], p[2], p[1], g[0]],
                 [p[3], p[2], p[1], p[0], c0]])
    return [c1, c2, c3, c4]


def group_gp(g, p):
    """整个 4 位小组的“自己产生进位” G 和“让进位穿过去” P"""
    G = AND_OR([[g[3]], [p[3], g[2]], [p[3], p[2], g[1]], [p[3], p[2], p[1], g[0]]])
    P = NOT(NAND(p[0], p[1], p[2], p[3]))
    return G, P


def gen_prop(a, b):
    g = []
    p = []
    for i in range(len(a)):
        g.append(AND(a[i], b[i]))     # 这一位自己就会产生进位
        p.append(XOR(a[i], b[i]))     # 这一位会把进来的进位传下去
    return g, p


def cla_ripple(a, b, c=ZERO):
    """组内先行、组间串行：每 4 位一组同时算，组和组之间还是排队"""
    g, p = gen_prop(a, b)
    cs = [c]
    for k in range(0, len(a), 4):
        cs = cs + carries4(g[k:k + 4], p[k:k + 4], cs[-1])
    out = []
    for i in range(len(a)):
        out.append(XOR(p[i], cs[i]))
    return out, cs[-1]


def cla_two(a, b, c=ZERO):
    """两级先行：每 16 位一块，先算 4 个小组的 G 和 P，再用一个 carries4 同时算出组间进位"""
    g, p = gen_prop(a, b)
    cs = [None] * (len(a) + 1)
    cs[0] = c
    for blk in range(0, len(a), 16):
        Gs, Ps = [], []
        for k in range(blk, blk + 16, 4):
            G, P = group_gp(g[k:k + 4], p[k:k + 4])
            Gs.append(G)
            Ps.append(P)
        outer = carries4(Gs, Ps, cs[blk])            # c4 c8 c12 c16 同时出来
        ins = [cs[blk]] + outer[:3]
        for j in range(4):
            k = blk + 4 * j
            inner = carries4(g[k:k + 4], p[k:k + 4], ins[j])
            for i in range(3):
                cs[k + 1 + i] = inner[i]
            cs[k + 4] = outer[j]
    out = []
    for i in range(len(a)):
        out.append(XOR(p[i], cs[i]))
    return out, cs[-1]


add16 = cla_two          # 以后的 ALU 用这一个


def demo():
    print('位数 | 行波进位 门延迟/与非门 | 组内先行组间串行 | 两级先行')
    for n in (16, 32, 64):
        r = measure(ripple_add, n)
        q = measure(cla_ripple, n)
        w = measure(cla_two, n)
        print(f'{n:4} | {r[0]:4} / {r[1]:5} | {q[0]:4} / {q[1]:5} | {w[0]:4} / {w[1]:5}')
    random.seed(2)
    wrong = 0
    for k in range(1000):
        x = random.randrange(65536)
        y = random.randrange(65536)
        s, c = cla_two(wires(x), wires(y))
        if value(s)[0] != wrap(x + y) or c[0] != (x + y) >> 16:
            wrong = wrong + 1
    print('两级先行加法器，随机 1000 道题错了', wrong, '道')
