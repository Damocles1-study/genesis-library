# 第 3 步新写的代码
# ---------- 第 3 步 · ALU：会加会减，还会举手报告 ----------
ALU_NAMES = ['ADD', 'SUB', 'AND', 'OR', 'XOR', 'SHL', 'SHR', 'SAR']


def MUX2(s, a, b):
    """二选一：s 是 0 选 a，s 是 1 选 b"""
    return NAND(NAND(a, NOT(s)), NAND(b, s))


def MUX(sel, ins):
    """多选一：sel 是几根选择线（第 0 根是最低位），ins 有 2、4、8……根"""
    k = 0
    while len(ins) > 1:
        nxt = []
        for i in range(0, len(ins), 2):
            nxt.append(MUX2(sel[k], ins[i], ins[i + 1]))
        ins = nxt
        k = k + 1
    return ins[0]


def OR_ALL(ws):
    while len(ws) > 1:
        nxt = []
        for i in range(0, len(ws) - 1, 2):
            nxt.append(OR(ws[i], ws[i + 1]))
        if len(ws) % 2:
            nxt.append(ws[-1])
        ws = nxt
    return ws[0]


def shift_unit(op, a, b):
    """移位器第 4 步才装上，先输出 0"""
    return [ZERO] * 16


def alu_gates(op, a, b):
    """门搭的 16 位 ALU：op 是 0—7，a、b 是 16 根线；返回 (结果 16 根线, [N, Z, C, V])"""
    sel = wires(op, 3)
    sub = NOT(NAND(sel[0], NOT(sel[1]), NOT(sel[2])))      # 只有 op = 1（SUB）时是 1
    bx = []
    for i in range(16):
        bx.append(XOR(b[i], sub))                          # 减法：b 的每一位取反……
    s, cout = add16(a, bx, sub)                            # ……再从最低位加进一个 1
    ands, ors, xors = [], [], []
    for i in range(16):
        ands.append(AND(a[i], b[i]))
        ors.append(OR(a[i], b[i]))
        xors.append(XOR(a[i], b[i]))
    sh = shift_unit(op, a, b)
    out = []
    for i in range(16):
        out.append(MUX(sel, [s[i], s[i], ands[i], ors[i], xors[i], sh[i], sh[i], sh[i]]))
    arith = NOT(NAND(NOT(sel[1]), NOT(sel[2])))            # op 是 0 或 1：加减法
    N = out[15]
    Z = NOT(OR_ALL(out))
    C = AND(arith, XOR(cout, sub))                         # 加法：进位；减法：借位
    same = NOT(XOR(a[15], bx[15]))                         # 两个加数符号相同……
    V = AND(arith, AND(same, XOR(s[15], a[15])))           # ……结果符号却变了：溢出
    return out, [N, Z, C, V]


def alu(op, x, y):
    """用门算一次：返回 (结果, (N, Z, C, V), 要等几个门)"""
    out, f = alu_gates(op, wires(x), wires(y))
    v = value(out)[0]
    t = value(out + f)[1]
    return v, (f[0][0], f[1][0], f[2][0], f[3][0]), t


def alu_quick(op, x, y):
    """同一个 ALU 的“快版本”：不搭门，直接按规矩算。用来检查门版本，以后 CPU 也用它跑得快些"""
    x, y = wrap(x), wrap(y)
    c = v = 0
    if op == 0:
        r = x + y
        c = r >> 16
        r = wrap(r)
        v = int((x >> 15) == (y >> 15) and (r >> 15) != (x >> 15))
    elif op == 1:
        r = wrap(x - y)
        c = int(x < y)
        v = int((x >> 15) != (y >> 15) and (r >> 15) != (x >> 15))
    elif op == 2:
        r = x & y
    elif op == 3:
        r = x | y
    elif op == 4:
        r = x ^ y
    elif op == 5:
        r = wrap(x << (y & 15))
    elif op == 6:
        r = x >> (y & 15)
    else:
        r = wrap(signed(x) >> (y & 15))
    return r, ((r >> 15) & 1, int(r == 0), c, v)


def show_flags(f):
    return 'N%d Z%d C%d V%d' % f


def demo():
    tests = [(0, 30000, 30000), (1, 5, 7), (1, 7, 7), (0, 0xFFFF, 1), (1, 0x8000, 1), (2, 0x0F0F, 0x00FF), (4, 0xAAAA, 0xFFFF)]
    for op, x, y in tests:
        r, f, t = alu(op, x, y)
        print(f'{ALU_NAMES[op]:3} {signed(x):6} {signed(y):6} → {signed(r):6} ({hx(r)})  {show_flags(f)}')
    print('ALU 最慢要等', alu(0, 0, 0)[2], '个门')
    random.seed(3)
    wrong = 0
    for k in range(1000):
        op = random.randrange(5)
        x = random.randrange(65536)
        y = random.randrange(65536)
        r, f, t = alu(op, x, y)
        if (r, f) != alu_quick(op, x, y):
            wrong = wrong + 1
    print('门版本和快版本对了 1000 次，不一样的有', wrong, '次')
