# 小芯 · 一层一层《芯》的主线项目
# 这个文件是“总稿”：每一段代码前面的  #>> 数字  表示它属于第几步。
# _build/chip/main/make.py 会把它切成 chip/main/s00.py … ：
# 第 N 步的文件，包含第 0 步到第 N 步的全部代码，可以直接运行。
#>> 0
# 小芯 · 一层一层《芯》主线
# 运行：在终端里  python3 这个文件的名字.py
# 上一本《地基》搭了一台 8 位的“小机”：一个 ACC、16 格内存、十条指令。
# 这一本把它长大成“小芯”：16 位、8 个寄存器、65536 格内存，从门开始一块一块地搭。
import random

WIDTH = 16
MASK = 0xFFFF


def wrap(v):
    """只留最右边 16 位：和小芯的寄存器一样，满了就绕回来"""
    return v & MASK


def signed(v):
    """把 16 位当补码读：最高位是 1 就是负数"""
    v = wrap(v)
    if v >= 0x8000:
        return v - 0x10000
    return v


def bits(v, w=16):
    return format(v & ((1 << w) - 1), '0%db' % w)


def hx(v):
    return format(v & MASK, '04X')


PLAN = [
    ('一个字', '16 位（小机是 8 位）'),
    ('寄存器', 'r0 到 r7 一共 8 个；r0 永远是 0，r6 当栈指针，r7 记“回来的地方”'),
    ('标志位', 'N 负数、Z 是零、C 进位或借位、V 溢出'),
    ('内存', '65536 格，每格一个字；0000—EFFF 是内存条，F000—FFFF 留给屏幕、键盘这些设备'),
    ('指令', '每条 16 位；最左边 4 位说做什么，一共 12 种'),
    ('屏幕', '16 × 10 格，就是方格岛那么大，住在 F000 开始的 160 格里'),
]


def demo():
    print('小芯，开工！')
    for k, v in PLAN:
        print(f'{k:　<4} {v}')
    print('试一试：48879 写成十六进制是', hx(48879), '；5 写成 16 位二进制是', bits(5), '；FFFF 当补码是', signed(0xFFFF))

#>> 1
# ---------- 第 1 步 · 门有快慢：会数时间的与非门 ----------
# 一根线上的信号写成 (值, 时间)：值是 0 或 1；时间是“它要等几个门才稳定”。
# 刚从开关接出来的线，时间是 0。每过一个门，时间加 1。
COUNT = {'gates': 0}
ZERO = (0, 0)
ONE = (1, 0)


def NAND(*ins):
    """与非门：输入全是 1 才输出 0。可以有 2 个、3 个、4 个……输入"""
    COUNT['gates'] = COUNT['gates'] + 1
    allone = True
    t = 0
    for x in ins:
        if x[0] == 0:
            allone = False
        if x[1] > t:
            t = x[1]
    if allone:
        return (0, t + 1)
    return (1, t + 1)


def NOT(a):
    return NAND(a)


def AND(a, b):
    return NOT(NAND(a, b))


def OR(a, b):
    return NAND(NOT(a), NOT(b))


def XOR(a, b):
    n = NAND(a, b)
    return NAND(NAND(a, n), NAND(b, n))


def wires(v, n=16):
    """把一个数变成 n 根线：第 i 根是第 i 位（最右边一位是第 0 根）"""
    ws = []
    for i in range(n):
        ws.append(((v >> i) & 1, 0))
    return ws


def value(ws):
    """把一排线读回一个数，顺便看最慢的那根线要等几个门"""
    v = 0
    t = 0
    for i in range(len(ws)):
        v = v + (ws[i][0] << i)
        if ws[i][1] > t:
            t = ws[i][1]
    return v, t


def full_add(a, b, c):
    s1 = XOR(a, b)
    s = XOR(s1, c)
    carry = NAND(NAND(a, b), NAND(s1, c))
    return s, carry


def ripple_add(a, b, c=ZERO):
    """行波进位：进位从最右边一位一位往左传，像排队传话"""
    out = []
    for i in range(len(a)):
        s, c = full_add(a[i], b[i], c)
        out.append(s)
    return out, c


def measure(adder, n):
    """量一量 n 位加法器：最慢的那根线要等几个门，一共用了几个与非门"""
    COUNT['gates'] = 0
    s, c = adder(wires(0, n), wires(0, n))
    v, t = value(s + [c])
    return t, COUNT['gates']


def demo():
    s, c = ripple_add(wires(12345), wires(54321))
    v, t = value(s)
    print('12345 + 54321 =', v, '（只留 16 位）  最慢的一位要等', t, '个门')
    print('位数  门延迟  与非门个数')
    for n in (4, 8, 16, 32, 64):
        t, g = measure(ripple_add, n)
        print(f'{n:4} {t:7} {g:10}')
    random.seed(1)
    wrong = 0
    for k in range(1000):
        x = random.randrange(65536)
        y = random.randrange(65536)
        s, c = ripple_add(wires(x), wires(y))
        if value(s)[0] != wrap(x + y):
            wrong = wrong + 1
    print('随机 1000 道加法，错了', wrong, '道')

#>> 2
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

#>> 3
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

#>> 4
# ---------- 第 4 步 · 桶形移位器：一拍移几位都行 ----------
def shift_unit(op, a, b):
    """op 5 左移、6 逻辑右移（补 0）、7 算术右移（补符号位）；移几位看 b 的最低 4 位"""
    sel = wires(op, 3)
    left = AND(sel[0], NOT(sel[1]))            # op = 5
    arith = AND(sel[0], sel[1])                # op = 7
    fill = AND(arith, a[15])                   # 右边空出来的位置填什么
    x = []
    for i in range(16):                        # 左移：先把线倒过来接，变成右移
        x.append(MUX2(left, a[i], a[15 - i]))
    for k in range(4):                         # 四层：移 1、2、4、8 位，要不要看 b 的第 k 位
        d = 2 ** k
        y = []
        for i in range(16):
            if i + d < 16:
                far = x[i + d]
            else:
                far = fill
            y.append(MUX2(b[k], x[i], far))
        x = y
    out = []
    for i in range(16):                        # 再倒回来
        out.append(MUX2(left, x[i], x[15 - i]))
    return out


USE_GATES = False


def ALU(op, x, y):
    """CPU 都调这一个。USE_GATES = True 就真的用门算（慢）"""
    if USE_GATES:
        r, f, t = alu(op, x, y)
        return r, f
    return alu_quick(op, x, y)


def demo():
    for op, x, y in [(5, 1, 3), (5, 0x00FF, 8), (6, 0x8000, 4), (7, 0x8000, 4), (7, 0x7000, 4), (6, 0xFFFF, 15)]:
        r, f, t = alu(op, x, y)
        print(f'{ALU_NAMES[op]} {bits(x)} 移 {y:2} 位 → {bits(r)}')
    COUNT['gates'] = 0
    out = shift_unit(5, wires(1), wires(3))
    print('移位器：', value(out)[1], '层门延迟，', COUNT['gates'], '个与非门')
    random.seed(4)
    wrong = 0
    for k in range(1000):
        op = random.randrange(8)
        x = random.randrange(65536)
        y = random.randrange(65536)
        r, f, t = alu(op, x, y)
        if (r, f) != alu_quick(op, x, y):
            wrong = wrong + 1
    print('八种运算，门版本和快版本对了 1000 次，不一样的有', wrong, '次')

#>> 5
# ---------- 第 5 步 · 乘法器：移位加，和布斯算法 ----------
def mul_unsigned(x, y, n=16, show=False):
    """原码一位乘法（移位加）：每一拍看乘数最右边一位，是 1 就把被乘数加进部分积，再一起右移一位"""
    P = 0                 # 部分积（积的高半）
    Y = y                 # 乘数；乘完以后变成积的低半
    adds = 0
    if show:
        print(f'  拍  部分积{"":{n - 3}}乘数{"":{n - 2}}这一拍')
        print(f'   0  {bits(P, n + 1)}  {bits(Y, n)}  开始')
    for k in range(n):
        note = '最右是 0：只移位'
        if Y & 1:
            P = P + x     # 用加法器加（这里直接用 Python 的 +，第 2 步已经检查过加法器）
            adds = adds + 1
            note = '最右是 1：加被乘数，再移位'
        Y = (Y >> 1) | ((P & 1) << (n - 1))     # 部分积的最右一位挪进乘数的最左边
        P = P >> 1
        if show:
            print(f'  {k + 1:2}  {bits(P, n + 1)}  {bits(Y, n)}  {note}')
    return (P << n) | Y, adds


def mul_booth(x, y, n=16, show=False):
    """补码一位乘法（布斯算法）：看乘数最右边两位 (y0, y-1)：10 减被乘数，01 加被乘数，00 和 11 只移位"""
    M = x - (1 << n) if x >> (n - 1) else x       # 被乘数当补码读
    A = 0                                         # 部分积（Python 的整数不会溢出，相当于多留了符号位）
    Q = y                                         # 乘数
    q1 = 0                                        # 乘数右边补的一位 y-1，开始是 0
    ops = 0
    if show:
        print(f'  拍  部分积{"":{n - 3}}乘数{"":{n - 2}}y-1  这一拍')
        print(f'   0  {bits(A, n + 1)}  {bits(Q, n)}  {q1}    开始')
    for k in range(n):
        pair = (Q & 1, q1)
        note = f'{pair[0]}{pair[1]}：只移位'
        if pair == (1, 0):
            A = A - M
            ops = ops + 1
            note = '10：减被乘数，再移位'
        elif pair == (0, 1):
            A = A + M
            ops = ops + 1
            note = '01：加被乘数，再移位'
        q1 = Q & 1                                 # 算术右移：A、Q、y-1 连在一起往右挪一位
        Q = (Q >> 1) | ((A & 1) << (n - 1))
        A = A >> 1
        if show:
            print(f'  {k + 1:2}  {bits(A, n + 1)}  {bits(Q, n)}  {q1}    {note}')
    return A * (1 << n) + Q, ops


def mul16(x, y):
    """小芯的 MUL 和 MULH：返回 (积的低 16 位, 积的高 16 位)"""
    p, ops = mul_booth(wrap(x), wrap(y))
    p = p & 0xFFFFFFFF
    return p & MASK, p >> 16


def demo():
    print('原码一位乘法：13 × 11（4 位）')
    p, adds = mul_unsigned(13, 11, 4, show=True)
    print('  积 =', p, '，加了', adds, '次')
    print('布斯算法：5 × (-3)（4 位补码，-3 是 1101）')
    p, ops = mul_booth(5, 0b1101, 4, show=True)
    print('  积 =', p, '，加减了', ops, '次')
    random.seed(5)
    wrong = 0
    for k in range(2000):
        x = random.randrange(65536)
        y = random.randrange(65536)
        lo, hi = mul16(x, y)
        want = (signed(x) * signed(y)) & 0xFFFFFFFF
        if lo != want & MASK or hi != want >> 16:
            wrong = wrong + 1
        if mul_unsigned(x, y)[0] != x * y:
            wrong = wrong + 1
    print('随机 2000 道乘法（无符号和补码各一遍），错了', wrong, '道')

#>> 6
# ---------- 第 6 步 · 除法器：恢复余数和加减交替 ----------
def div_restore(x, y, n=16, show=False):
    """恢复余数法（无符号）：余数左移一位、减去除数；减成负数就再加回去，这一位商 0"""
    R, Q, ops = 0, x, 0
    if show:
        print(f'  拍  余数{"":{n - 1}}商')
    for k in range(n):
        R = (R << 1) | ((Q >> (n - 1)) & 1)      # 余数和商一起左移，商的最高位挪进余数
        Q = (Q << 1) & ((1 << n) - 1)
        R = R - y
        ops = ops + 1
        if R < 0:
            R = R + y                            # 减多了：恢复
            ops = ops + 1
            note = '不够减，商 0，加回去'
        else:
            Q = Q | 1
            note = '够减，商 1'
        if show:
            print(f'  {k + 1:2}  {bits(R, n + 1)}  {bits(Q, n)}  {note}')
    return Q, R, ops


def div_nonrestore(x, y, n=16, show=False):
    """加减交替法（不恢复余数）：减成负数先不加回去，下一拍改成“左移以后加除数”"""
    R, Q, ops = 0, x, 0
    if show:
        print(f'  拍  余数{"":{n - 1}}商')
    for k in range(n):
        neg = R < 0
        R = R * 2 + ((Q >> (n - 1)) & 1)
        Q = (Q << 1) & ((1 << n) - 1)
        if neg:
            R = R + y
            note = '上一拍是负的：这一拍加除数'
        else:
            R = R - y
            note = '上一拍不是负的：这一拍减除数'
        ops = ops + 1
        if R >= 0:
            Q = Q | 1
        if show:
            shown = R if R >= 0 else R + (1 << (n + 1))
            print(f'  {k + 1:2}  {bits(shown, n + 1)}  {bits(Q, n)}  {note}，商 {Q & 1}')
    if R < 0:
        R = R + y                                # 最后余数是负的，要恢复一次
        ops = ops + 1
    return Q, R, ops


def div16(x, y):
    """小芯的 DIV 和 REM：补码，商向 0 截断，余数和被除数同号（和 C 语言一样）"""
    x, y = signed(x), signed(y)
    if y == 0:
        return MASK, wrap(x)                     # 除以 0：商全是 1，余数是被除数（和 RISC-V 一样）
    q, r, ops = div_nonrestore(abs(x), abs(y))
    if (x < 0) != (y < 0):
        q = -q
    if x < 0:
        r = -r
    return wrap(q), wrap(r)


def md_unit(fn, x, y):
    """乘除部件：fn 0 MUL、1 MULH、2 DIV、3 REM"""
    if fn == 0:
        return mul16(x, y)[0]
    if fn == 1:
        return mul16(x, y)[1]
    if fn == 2:
        return div16(x, y)[0]
    return div16(x, y)[1]


def demo():
    print('恢复余数法：13 ÷ 3（4 位）')
    q, r, ops = div_restore(13, 3, 4, show=True)
    print('  商', q, '余', r, '，加减了', ops, '次')
    print('加减交替法：13 ÷ 3（4 位）')
    q, r, ops = div_nonrestore(13, 3, 4, show=True)
    print('  商', q, '余', r, '，加减了', ops, '次')
    random.seed(6)
    wrong = 0
    tot_r = tot_n = 0
    for k in range(2000):
        x = random.randrange(65536)
        y = random.randrange(1, 65536)
        q1, r1, o1 = div_restore(x, y)
        q2, r2, o2 = div_nonrestore(x, y)
        tot_r, tot_n = tot_r + o1, tot_n + o2
        if (q1, r1) != (x // y, x % y) or (q2, r2) != (x // y, x % y):
            wrong = wrong + 1
        sx, sy = signed(x), signed(y)
        q, r = div16(x, y)
        tq = abs(sx) // abs(sy) * (1 if (sx < 0) == (sy < 0) else -1)
        if q != wrap(tq) or r != wrap(sx - tq * sy):
            wrong = wrong + 1
    print('随机 2000 道除法，错了', wrong, '道；平均加减次数：恢复余数', tot_r / 2000, '，加减交替', tot_n / 2000)

#>> 7
# ---------- 第 7 步 · 浮点加法器：对阶、相加、规格化、舍入 ----------
# 小芯的浮点数用 16 位“半精度”：1 位符号、5 位阶码（偏移 15）、10 位尾数。
import struct


def f_unpack(h):
    return h >> 15, (h >> 10) & 31, h & 1023


def f_make(s, e, m, fb, show=False):
    """把“m × 2^(-fb) × 2^(e-15)”变成最近的半精度数（就近舍入，一样近就取偶数）"""
    if m == 0:
        return s << 15
    lead = m.bit_length() - 1                 # 最高的 1 在第几位
    eb = e + lead - fb                        # 规格化以后的阶码
    if eb < 1:
        eb = 1                                # 太小了：变成非规格化数
    drop = fb - 10 + (eb - e)                 # 尾数只能留 10 位小数，要扔掉几位
    if show:
        moved = eb - e
        print('   规格化：尾数' + ('右移 %d 位' % moved if moved > 0 else '左移 %d 位' % -moved if moved < 0 else '不用挪') + '，阶码变成', eb)
    if drop > 0:
        q = m >> drop
        rest = m & ((1 << drop) - 1)
        half = 1 << (drop - 1)
        up = rest > half or (rest == half and q & 1)
        if show:
            print('   舍入：扔掉的', drop, '位是', bits(rest, drop), '→', '进 1' if up else '舍掉')
        if up:
            q = q + 1
    else:
        q = m << -drop
    if q >= 2048:                             # 舍入进位进到了前面：再右移一位
        q = q >> 1
        eb = eb + 1
    if eb >= 31:
        if show:
            print('   阶码超过 30：上溢，变成无穷大')
        return (s << 15) | 0x7C00
    if q < 1024:
        eb = 0                                # 前面那个隐藏的 1 不在了：非规格化数
    return (s << 15) | (eb << 10) | (q & 1023)


def f_special(a, b):
    sa, ea, ma = f_unpack(a)
    sb, eb, mb = f_unpack(b)
    if (ea == 31 and ma) or (eb == 31 and mb):
        return 0x7E00                          # 有一个不是数（NaN）
    return None


def fadd(a, b, show=False):
    sp = f_special(a, b)
    if sp is not None:
        return sp
    sa, ea, ma = f_unpack(a)
    sb, eb, mb = f_unpack(b)
    if ea == 31 or eb == 31:                  # 无穷大
        if ea == 31 and eb == 31 and sa != sb:
            return 0x7E00
        return a if ea == 31 else b
    ma = ma | 1024 if ea else ma              # 补上隐藏的 1；非规格化数没有它，阶码按 1 算
    mb = mb | 1024 if eb else mb
    ea, eb = max(ea, 1), max(eb, 1)
    ma, mb = ma << 3, mb << 3                 # 多留 3 位：保护位、舍入位、粘住位
    if (ea, ma) < (eb, mb):
        sa, ea, ma, sb, eb, mb = sb, eb, mb, sa, ea, ma
    d = ea - eb
    if show:
        print(f'   对阶：小阶向大阶看齐，小的那个尾数右移 {d} 位')
    if d > 0:
        lost = mb & ((1 << min(d, 20)) - 1)
        mb = (mb >> min(d, 20)) | (1 if lost else 0)     # 移出去的只要有 1，就粘在最低位
    if sa == sb:
        m = ma + mb
    else:
        m = ma - mb
    if show:
        print('   尾数' + ('相加' if sa == sb else '相减') + '：', bits(m, 15))
    if m == 0:
        return (sa & sb) << 15
    return f_make(sa, ea, m, 13, show)


def fneg(b):
    return b ^ 0x8000


def fmul(a, b):
    sp = f_special(a, b)
    if sp is not None:
        return sp
    sa, ea, ma = f_unpack(a)
    sb, eb, mb = f_unpack(b)
    s = sa ^ sb
    if ea == 31 or eb == 31:
        if (ea == 0 and ma == 0) or (eb == 0 and mb == 0):
            return 0x7E00                      # 无穷大乘 0
        return (s << 15) | 0x7C00
    ma = ma | 1024 if ea else ma
    mb = mb | 1024 if eb else mb
    ea, eb = max(ea, 1), max(eb, 1)
    return f_make(s, ea + eb - 15, ma * mb, 20)       # 阶码相加（减去一个偏移），尾数相乘


def h2f(h):
    return struct.unpack('<e', struct.pack('<H', h))[0]


def f2h(x):
    try:
        return struct.unpack('<H', struct.pack('<e', x))[0]
    except OverflowError:
        return 0xFC00 if x < 0 else 0x7C00


def fp_unit(fn, x, y):
    """浮点部件：fn 0 FADD、1 FSUB、2 FMUL"""
    if fn == 0:
        return fadd(x, y)
    if fn == 1:
        return fadd(x, fneg(y))
    return fmul(x, y)


def demo():
    for x, y in [(0.1, 0.2), (1000.0, 0.3), (65504.0, 32.0), (1.5, -1.5)]:
        a, b = f2h(x), f2h(y)
        print(f'{h2f(a)} + {h2f(b)}：')
        r = fadd(a, b, show=True)
        print(f'   结果 {hx(r)} = {h2f(r)}')
    random.seed(7)
    wrong = 0
    for k in range(20000):
        a = random.randrange(65536)
        b = random.randrange(65536)
        for got, want in [(fadd(a, b), f2h(h2f(a) + h2f(b))), (fmul(a, b), f2h(h2f(a) * h2f(b)))]:
            if want & 0x7C00 == 0x7C00 and want & 1023:
                ok = got & 0x7C00 == 0x7C00 and got & 1023
            else:
                ok = got == want
            if not ok:
                wrong = wrong + 1
    print('随机 2 万对半精度数，加法和乘法各算一遍，和 Python 不一样的有', wrong, '个')

#>> 8
# ---------- 第 8 步 · 寄存器堆：两个读口，一个写口 ----------
RF = {'r': [0] * 8, 'wa': 0, 'wd': 0, 'we': 0, 'reads': 0, 'writes': 0}


def rf_read(i):
    """读口：组合逻辑，选好号码马上就有。r0 永远读出 0"""
    RF['reads'] = RF['reads'] + 1
    if i == 0:
        return 0
    return RF['r'][i]


def rf_write(i, v):
    """写口：先把号码和数放在门口，等时钟沿"""
    RF['wa'], RF['wd'], RF['we'] = i, wrap(v), 1


def rf_tick():
    """时钟沿：门口的数这时才真的写进去；写 r0 的被丢掉"""
    if RF['we'] and RF['wa'] != 0:
        RF['r'][RF['wa']] = RF['wd']
        RF['writes'] = RF['writes'] + 1
    RF['we'] = 0


def decoder(sel):
    """译码器：n 根选择线变成 2^n 根，只有一根是 1"""
    outs = []
    for k in range(2 ** len(sel)):
        term = []
        for i in range(len(sel)):
            if (k >> i) & 1:
                term.append(sel[i])
            else:
                term.append(NOT(sel[i]))
        outs.append(NOT(NAND(*term)))
    return outs


def rf_read_gates(i):
    """用门搭的读口：16 个八选一，选择线就是寄存器号"""
    sel = wires(i, 3)
    regs = [wires(0)] + [wires(RF['r'][k]) for k in range(1, 8)]
    out = []
    for b in range(16):
        out.append(MUX(sel, [regs[k][b] for k in range(8)]))
    return out


def demo():
    en = decoder(wires(5, 3))
    print('写 r5：写使能 =', ''.join(str(x[0]) for x in reversed(en)), '（从 r7 到 r0）')
    print('拍  做什么                        读 r3')
    rf_write(3, 42)
    print(' 1  门口放好“r3 ← 42”，还没到时钟沿  ', rf_read(3))
    rf_tick()
    print(' 1  时钟沿过去了                      ', rf_read(3))
    rf_write(0, 99)
    rf_tick()
    print(' 2  往 r0 写 99，读 r0 还是          ', rf_read(0))
    COUNT['gates'] = 0
    v, t = value(rf_read_gates(3))
    print('门搭的读口读 r3 =', v, '，要等', t, '个门，一个读口用了', COUNT['gates'], '个与非门')
    print('一共存了 7 × 16 =', 7 * 16, '位（r0 不用存）')

#>> 9
# ---------- 第 9 步 · 主存：用一片片芯片拼出 60K 字 ----------
# 0000—DFFF：7 行，每行两片 8K×8 的芯片（一片管低 8 位、一片管高 8 位）
# E000—EFFF：两片 4K×8 的芯片
# F000—FFFF：不是内存，留给设备
CHIPS = []
for _row in range(7):
    CHIPS.append([[0] * 8192, [0] * 8192])
SMALL = [[0] * 4096, [0] * 4096]
USE = {'chip': {}}


def chip_of(addr):
    """片选：3-8 译码器看 A15 A14 A13；第 7 行再看 A12。返回 (芯片名, 片内地址)"""
    row = addr >> 13
    if row < 7:
        return 'R%d' % row, addr & 0x1FFF
    if (addr >> 12) & 1 == 0:
        return 'E', addr & 0x0FFF
    return 'IO', addr & 0x0FFF


def ram_read(addr):
    name, a = chip_of(addr)
    USE['chip'][name] = USE['chip'].get(name, 0) + 1
    if name == 'IO':
        return None
    pair = SMALL if name == 'E' else CHIPS[int(name[1])]
    return pair[0][a] | (pair[1][a] << 8)


def ram_write(addr, v):
    name, a = chip_of(addr)
    USE['chip'][name] = USE['chip'].get(name, 0) + 1
    if name == 'IO':
        return
    pair = SMALL if name == 'E' else CHIPS[int(name[1])]
    pair[0][a] = v & 255          # 低 8 位那一片
    pair[1][a] = (v >> 8) & 255   # 高 8 位那一片


def refresh_plan(rows=128, period_us=2000, cycle_us=0.5):
    """动态内存的三种刷新：集中、分散、异步"""
    print(f'  集中刷新：每 {period_us} 微秒里，连着刷 {rows} 行，有 {rows * cycle_us:g} 微秒不能读写（死时间）')
    print(f'  分散刷新：每次读写后跟着刷一行，存取周期从 {cycle_us} 变成 {cycle_us * 2} 微秒')
    print(f'  异步刷新：每隔 {period_us / rows:.1f} 微秒刷一行，每次只停 {cycle_us} 微秒')


def demo():
    print('芯片   地址范围')
    for row in range(7):
        print(f'R{row}     {hx(row << 13)}—{hx((row << 13) | 0x1FFF)}   （两片 8K×8）')
    print('E      E000—EFFF   （两片 4K×8）')
    print('IO     F000—FFFF   （不是内存：屏幕、键盘……）')
    for a in (0x0000, 0x1FFF, 0x2000, 0xABCD, 0xE123, 0xF005):
        print(f'地址 {hx(a)} → 芯片 {chip_of(a)[0]}，片内地址 {format(chip_of(a)[1], "04X")}')
    random.seed(9)
    data = {}
    for k in range(3000):
        a = random.randrange(0xF000)
        data[a] = random.randrange(65536)
        ram_write(a, data[a])
    bad = 0
    for a in data:
        if ram_read(a) != data[a]:
            bad = bad + 1
    print('随机写 3000 格再读回来，错了', bad, '格')
    print('一片 8K×8 的动态内存（128 行），2 毫秒内每行都要刷一遍：')
    refresh_plan()

#>> 10
# ---------- 第 10 步 · 多体交叉：四个人轮流搬 ----------
def interleave(addrs, m=4, T=8, r=2, low=True, size=0x10000):
    """m 个体轮流工作：每个体读一次要忙 T 拍，总线每 r 拍能接走一个数。返回读完要几拍"""
    free = [0] * m              # 每个体几时空下来
    bus = 0                     # 总线几时能接下一个
    last = 0
    for a in addrs:
        if low:
            bank = a % m        # 低位交叉：地址最低几位选体，挨着的地址在不同的体
        else:
            bank = a // (size // m)   # 高位交叉：地址最高几位选体，挨着的地址在同一个体
        start = max(bus, free[bank])
        free[bank] = start + T
        bus = start + r
        last = start + T
    return last


def demo():
    seq = list(range(0x100, 0x110))
    stride = list(range(0x100, 0x140, 4))
    print('读 16 个挨着的字：')
    print('  只有一个体（不交叉）', interleave(seq, m=1), '拍')
    print('  四体高位交叉       ', interleave(seq, low=False), '拍')
    print('  四体低位交叉       ', interleave(seq), '拍   （公式 T + (n-1)r =', 8 + 15 * 2, '）')
    print('读 16 个隔 4 个的字（全落在同一个体）：')
    print('  四体低位交叉       ', interleave(stride), '拍')
    print('  八体低位交叉       ', interleave(stride, m=8), '拍')
    print('带宽（低位交叉、连续读）：每拍', round(16 / interleave(seq), 2), '个字；不交叉每拍', round(16 / interleave(seq, m=1), 2), '个字')

#>> 11
# ---------- 第 11 步 · Cache：地址切三段 ----------
def lg(n):
    return n.bit_length() - 1


def cache_new(lines=8, block=4, ways=1, name='Cache'):
    sets = lines // ways
    c = {'name': name, 'lines': lines, 'block': block, 'ways': ways, 'sets': sets,
         'off': lg(block), 'idx': lg(sets), 'tag': 16 - lg(block) - lg(sets),
         'v': [], 't': [], 'use': [], 'hits': 0, 'miss': 0, 'clock': 0}
    for s in range(sets):
        c['v'].append([0] * ways)
        c['t'].append([0] * ways)
        c['use'].append([0] * ways)
    return c


def split(c, addr):
    """地址切三段：标记（tag）、组号（index）、块内地址（offset）"""
    off = addr % c['block']
    idx = (addr // c['block']) % c['sets']
    tag = addr // (c['block'] * c['sets'])
    return tag, idx, off


def cache_access(c, addr, write=False):
    """访问一次：命中返回 True。没命中就把整块搬进来，挤掉最久没用的那一行（LRU）"""
    tag, idx, off = split(c, addr)
    c['clock'] = c['clock'] + 1
    for w in range(c['ways']):
        if c['v'][idx][w] and c['t'][idx][w] == tag:
            c['hits'] = c['hits'] + 1
            c['use'][idx][w] = c['clock']
            return True
    c['miss'] = c['miss'] + 1
    victim = 0
    for w in range(c['ways']):
        if not c['v'][idx][w]:
            victim = w
            break
        if c['use'][idx][w] < c['use'][idx][victim]:
            victim = w
    c['v'][idx][victim] = 1
    c['t'][idx][victim] = tag
    c['use'][idx][victim] = c['clock']
    return False


def hit_rate(c):
    n = c['hits'] + c['miss']
    return c['hits'] / n if n else 0


def cache_bits(c):
    """一共要多少位：每行 = 1 位有效 + 标记 + 数据"""
    per = 1 + c['tag'] + c['block'] * 16
    return per, per * c['lines']


def run_trace(c, trace):
    for a in trace:
        cache_access(c, a)
    return hit_rate(c)


def by_rows(base, n):
    return [base + i * n + j for i in range(n) for j in range(n)]


def by_cols(base, n):
    return [base + i * n + j for j in range(n) for i in range(n)]


def demo():
    c = cache_new(8, 4, 1)
    print(f'8 行、每块 4 个字、直接映射：标记 {c["tag"]} 位 | 组号 {c["idx"]} 位 | 块内 {c["off"]} 位')
    per, tot = cache_bits(c)
    print(f'每行 {per} 位，一共 {tot} 位，其中数据 {8 * 4 * 16} 位')
    a = 0x2345
    print(f'地址 {hx(a)} = {bits(a)} → 标记 {split(c, a)[0]}，第 {split(c, a)[1]} 行，块内第 {split(c, a)[2]} 个')
    print('16×16 的数组（一行 16 个字），按行读和按列读：')
    for lines, block, ways in [(8, 4, 1), (8, 4, 2), (8, 4, 8), (16, 16, 1)]:
        r1 = run_trace(cache_new(lines, block, ways), by_rows(0x2000, 16))
        r2 = run_trace(cache_new(lines, block, ways), by_cols(0x2000, 16))
        print(f'  {lines:2} 行 × 每块 {block:2} 字，{ways} 路：按行 {r1:6.1%}  按列 {r2:6.1%}')
    tr = []
    for i in range(64):
        tr += [0x2000 + i, 0x2100 + i]       # A[i] 和 B[i] 刚好差 256 个字
    for ways in (1, 2):
        print(f'交替读 A[i]、B[i]，{ways} 路组相联：命中率 {run_trace(cache_new(8, 4, ways), tr):.1%}')

#>> 12
# ---------- 第 12 步 · 换谁出去、写到哪儿：替换策略、写策略、两级 Cache ----------
MEMSTAT = {'read_words': 0, 'write_words': 0}


def cache_new(lines=8, block=4, ways=1, name='Cache', policy='LRU', write='back', alloc=True, lower=None):
    """policy：LRU（最久没用的出去）、FIFO（最早进来的出去）、RAND（随便挑）
    write：back（写回：先只写 Cache，被挤出去时整块写回）、through（全写：每次都写到下一层）
    alloc：写不命中时要不要把块搬进来；lower：下一层（另一块 Cache，没有就是内存）"""
    sets = lines // ways
    c = {'name': name, 'lines': lines, 'block': block, 'ways': ways, 'sets': sets,
         'off': lg(block), 'idx': lg(sets), 'tag': 16 - lg(block) - lg(sets),
         'policy': policy, 'write': write, 'alloc': alloc, 'lower': lower,
         'v': [], 't': [], 'use': [], 'born': [], 'dirty': [],
         'hits': 0, 'miss': 0, 'clock': 0, 'wb': 0, 'rnd': random.Random(12)}
    for s in range(sets):
        for k in ('v', 't', 'use', 'born', 'dirty'):
            c[k].append([0] * ways)
    return c


def lower_read_block(c, base):
    if c['lower'] is None:
        MEMSTAT['read_words'] = MEMSTAT['read_words'] + c['block']
    else:
        cache_access(c['lower'], base)


def lower_write(c, addr, n):
    if c['lower'] is None:
        MEMSTAT['write_words'] = MEMSTAT['write_words'] + n
    else:
        cache_access(c['lower'], addr, write=True)


def pick_victim(c, idx):
    for w in range(c['ways']):
        if not c['v'][idx][w]:
            return w
    if c['policy'] == 'RAND':
        return c['rnd'].randrange(c['ways'])
    key = c['use'] if c['policy'] == 'LRU' else c['born']
    best = 0
    for w in range(c['ways']):
        if key[idx][w] < key[idx][best]:
            best = w
    return best


def cache_access(c, addr, write=False):
    tag, idx, off = split(c, addr)
    c['clock'] = c['clock'] + 1
    for w in range(c['ways']):
        if c['v'][idx][w] and c['t'][idx][w] == tag:
            c['hits'] = c['hits'] + 1
            c['use'][idx][w] = c['clock']
            if write:
                if c['write'] == 'back':
                    c['dirty'][idx][w] = 1          # 只记一笔“脏了”
                else:
                    lower_write(c, addr, 1)         # 全写：马上写到下一层
            return True
    c['miss'] = c['miss'] + 1
    if write and not c['alloc']:
        lower_write(c, addr, 1)                     # 写不命中、不搬进来：直接写下一层
        return False
    w = pick_victim(c, idx)
    if c['v'][idx][w] and c['dirty'][idx][w]:
        old = (c['t'][idx][w] * c['sets'] + idx) * c['block']
        lower_write(c, old, c['block'])             # 被挤出去的块是脏的：整块写回
        c['wb'] = c['wb'] + 1
    lower_read_block(c, addr - off)
    c['v'][idx][w], c['t'][idx][w] = 1, tag
    c['use'][idx][w] = c['born'][idx][w] = c['clock']
    c['dirty'][idx][w] = 0
    if write:
        if c['write'] == 'back':
            c['dirty'][idx][w] = 1
        else:
            lower_write(c, addr, 1)
    return False


def trace_matmul(n=8, order='ijk'):
    """C = A × B 的访存顺序。A、B、C 各 n×n 个字，放在 2000、2100、2200"""
    A, B, C = 0x2000, 0x2100, 0x2200
    tr = []
    for i in range(n):
        if order == 'ijk':
            for j in range(n):
                tr.append((C + i * n + j, False))
                for k in range(n):
                    tr += [(A + i * n + k, False), (B + k * n + j, False)]
                tr.append((C + i * n + j, True))
        else:
            for k in range(n):
                tr.append((A + i * n + k, False))
                for j in range(n):
                    tr += [(C + i * n + j, False), (B + k * n + j, False), (C + i * n + j, True)]
    return tr


def run_rw(c, tr):
    for a, w in tr:
        cache_access(c, a, w)
    return hit_rate(c)


def demo():
    tr = trace_matmul()
    print('矩阵乘法（8×8，ijk 顺序）一共访存', len(tr), '次；Cache 16 行、每块 4 字、2 路组相联：')
    for pol in ('LRU', 'FIFO', 'RAND'):
        print(f'  {pol:4} 命中率 {run_rw(cache_new(16, 4, 2, policy=pol), tr):.1%}')
    print('写策略：往内存里写了多少个字')
    for wr, al, name in [('back', True, '写回 + 写分配'), ('through', True, '全写 + 写分配'), ('through', False, '全写 + 不写分配')]:
        MEMSTAT['read_words'] = MEMSTAT['write_words'] = 0
        c = cache_new(16, 4, 2, write=wr, alloc=al)
        run_rw(c, tr)
        if wr == 'back':           # 最后还脏着的块，算它们最后都要写回
            MEMSTAT['write_words'] += sum(sum(row) for row in c['dirty']) * c['block']
        print(f'  {name:9} 读 {MEMSTAT["read_words"]:5} 字，写 {MEMSTAT["write_words"]:5} 字')
    print('换个循环顺序（ikj）：命中率', f'{run_rw(cache_new(16, 4, 2), trace_matmul(order="ikj")):.1%}')
    MEMSTAT['read_words'] = MEMSTAT['write_words'] = 0
    L2 = cache_new(64, 8, 4, 'L2')
    L1 = cache_new(8, 4, 1, 'L1', lower=L2)
    run_rw(L1, tr)
    m1 = 1 - hit_rate(L1)
    m2 = 1 - hit_rate(L2)
    print(f'两级：L1 命中率 {hit_rate(L1):.1%}，L2 局部命中率 {hit_rate(L2):.1%}')
    print(f'平均访存时间 = 1 + {m1:.3f} × (6 + {m2:.3f} × 40) = {1 + m1 * (6 + m2 * 40):.2f} 拍（只有 L1 是 {1 + m1 * 40:.2f} 拍）')

#>> 13
# ---------- 第 13 步 · 虚拟存储：快表、页表、Cache 连起来 ----------
# 虚拟地址 16 位 = 页号 6 位 + 页内地址 10 位（一页 1024 个字）
# 页表放在内存 E000 开始；每个页表项：第 15 位有效、14 位脏、13 位访问过、低 6 位页框号
PAGE_BITS = 10
PT_BASE = 0xE000
PHYS = [0] * 65536
MMU = {'tlb': [], 'tlb_size': 4, 'clock': 0, 'free': [8, 9, 10, 11], 'fifo': [],
       'tlb_hit': 0, 'tlb_miss': 0, 'faults': 0, 'disk_writes': 0}
DCACHE = cache_new(16, 4, 2, 'D')


def tlb_find(vpn):
    for e in MMU['tlb']:
        if e['vpn'] == vpn:
            return e
    return None


def tlb_drop(vpn):
    MMU['tlb'] = [e for e in MMU['tlb'] if e['vpn'] != vpn]


def page_fault(vpn):
    """缺页：找一个空页框；没有空的就按先进先出赶走一页（脏的要先写回硬盘）"""
    MMU['faults'] = MMU['faults'] + 1
    if MMU['free']:
        frame = MMU['free'].pop(0)
    else:
        old = MMU['fifo'].pop(0)
        pte = PHYS[PT_BASE + old]
        frame = pte & 63
        if pte & 0x4000:
            MMU['disk_writes'] = MMU['disk_writes'] + 1
        PHYS[PT_BASE + old] = 0                # 那一页不在内存里了
        tlb_drop(old)                          # 快表里的那一条也要作废
    PHYS[PT_BASE + vpn] = 0x8000 | frame
    MMU['fifo'].append(vpn)
    return frame


def translate(va, write=False):
    """一次访存：快表 → 页表 → 物理地址 → Cache。返回 (物理地址, 这一次的记录)"""
    vpn, off = va >> PAGE_BITS, va & ((1 << PAGE_BITS) - 1)
    MMU['clock'] = MMU['clock'] + 1
    log = {'va': va, 'vpn': vpn}
    e = tlb_find(vpn)
    if e:
        MMU['tlb_hit'] = MMU['tlb_hit'] + 1
        log['tlb'] = '命中'
        log['pt'] = '—'
    else:
        MMU['tlb_miss'] = MMU['tlb_miss'] + 1
        log['tlb'] = '缺失'
        pte_addr = PT_BASE + vpn
        cache_access(DCACHE, pte_addr)         # 页表也在内存里：读它也要过 Cache
        if PHYS[pte_addr] & 0x8000:
            log['pt'] = '在内存'
        else:
            page_fault(vpn)
            log['pt'] = '缺页'
        if len(MMU['tlb']) >= MMU['tlb_size']:
            oldest = min(MMU['tlb'], key=lambda x: x['use'])
            MMU['tlb'].remove(oldest)
        e = {'vpn': vpn, 'frame': PHYS[pte_addr] & 63, 'use': 0}
        MMU['tlb'].append(e)
    e['use'] = MMU['clock']
    pte_addr = PT_BASE + vpn
    PHYS[pte_addr] = PHYS[pte_addr] | 0x2000 | (0x4000 if write else 0)
    pa = (e['frame'] << PAGE_BITS) | off
    log['pa'] = pa
    log['cache'] = '命中' if cache_access(DCACHE, pa, write) else '缺失'
    return pa, log


def demo():
    trace = [(0x0010, 0), (0x0011, 0), (0x0402, 1), (0x0010, 0), (0x0805, 0), (0x0C00, 1),
             (0x1000, 0), (0x0012, 0), (0x1401, 0), (0x0403, 0), (0x0013, 0), (0x1002, 1)]
    print('虚拟地址  页号  快表  页表    物理地址  Cache')
    for va, w in trace:
        pa, g = translate(va, w)
        print(f'{hx(va)}{"(写)" if w else "    "} {g["vpn"]:3}   {g["tlb"]}  {g["pt"]:4}  {hx(pa)}     {g["cache"]}')
    n = MMU['tlb_hit'] + MMU['tlb_miss']
    print(f'快表命中 {MMU["tlb_hit"]}/{n}，缺页 {MMU["faults"]} 次，写回硬盘 {MMU["disk_writes"]} 页；Cache 命中率 {hit_rate(DCACHE):.0%}')
    print('页表里还在内存的页：', [v for v in range(64) if PHYS[PT_BASE + v] & 0x8000])

#>> 14
# ---------- 第 14 步 · 外存：一块磁盘，一块固态硬盘 ----------
CYLS, SECTORS, RPM = 200, 16, 6000
DISKM = {'cyl': 0, 'clock': 0.0}


def disk_read(block):
    """读一块（一个扇区）：寻道 + 等它转过来 + 传输，单位毫秒"""
    cyl, sec = block // SECTORS, block % SECTORS
    seek = 0.0
    if cyl != DISKM['cyl']:
        seek = 1.0 + 0.05 * abs(cyl - DISKM['cyl'])      # 磁头挪过去
    rev = 60000 / RPM                                    # 转一圈 10 毫秒
    t = DISKM['clock'] + seek
    here = (t % rev) / rev * SECTORS                     # 此刻磁头底下是第几个扇区
    wait = ((sec - here) % SECTORS) * rev / SECTORS      # 等要读的扇区转过来
    xfer = rev / SECTORS                                 # 一个扇区从磁头底下滑过去
    DISKM['clock'] = t + wait + xfer
    DISKM['cyl'] = cyl
    return seek + wait + xfer


def ssd_new(blocks=16, pages=8, logical=96):
    s = {'B': blocks, 'P': pages, 'state': [], 'owner': [], 'map': {}, 'free': list(range(1, blocks)),
         'cur': 0, 'next': 0, 'erase': [0] * blocks, 'host': 0, 'flash': 0, 'logical': logical}
    for b in range(blocks):
        s['state'].append(['空'] * pages)
        s['owner'].append([None] * pages)
    return s


def ssd_put(s, lpn):
    """把逻辑页写进当前块的下一个空页"""
    if s['next'] == s['P']:
        if len(s['free']) <= 1:
            ssd_gc(s)
        if s['next'] == s['P']:
            s['cur'] = s['free'].pop(0)
            s['next'] = 0
    b, p = s['cur'], s['next']
    s['state'][b][p] = '有效'
    s['owner'][b][p] = lpn
    s['map'][lpn] = (b, p)
    s['next'] = p + 1
    s['flash'] = s['flash'] + 1


def ssd_write(s, lpn):
    """闪存不能原地改：旧的那一页标成“作废”，新内容写到别处"""
    s['host'] = s['host'] + 1
    if lpn in s['map']:
        b, p = s['map'][lpn]
        s['state'][b][p] = '作废'
    ssd_put(s, lpn)


def ssd_gc(s):
    """垃圾回收：挑作废页最多的块，把里面还有效的页搬走，再整块擦掉"""
    best, most = None, -1
    for b in range(s['B']):
        if b == s['cur'] or b in s['free']:
            continue
        k = s['state'][b].count('作废')
        if k > most:
            best, most = b, k
    s['cur'] = s['free'].pop(0)              # 留着的那一块空块接住搬过来的页
    s['next'] = 0
    for p in range(s['P']):
        if s['state'][best][p] == '有效':
            ssd_put(s, s['owner'][best][p])
    s['state'][best] = ['空'] * s['P']
    s['owner'][best] = [None] * s['P']
    s['erase'][best] = s['erase'][best] + 1
    s['free'].append(best)


ISLAND = [
    '~~~~~~~~~~~~~~~~',
    '~~....TT..::~~~~',
    '~...T.....:::~~~',
    '~..##......::~~~',
    '~..###......~~~~',
    '~~..~~~.....T.~~',
    '~~..~~~..T....~~',
    '~~~.......##..~~',
    '~~~~~::....~~~~~',
    '~~~~~~~~~~~~~~~~',
]
DISK_IMG = {0: [ord(ch) for row in ISLAND for ch in row]}    # 第 0 块：方格岛的地图，160 个字


def demo():
    DISKM['cyl'], DISKM['clock'] = 0, 0.0
    seq = sum(disk_read(b) for b in range(32))
    random.seed(14)
    DISKM['cyl'], DISKM['clock'] = 0, 0.0
    rnd = sum(disk_read(random.randrange(CYLS * SECTORS)) for k in range(32))
    print(f'磁盘读 32 块：挨着读 {seq:.1f} 毫秒，随便读 {rnd:.1f} 毫秒（{rnd / seq:.0f} 倍）')
    print(f'公式估一块随机读：平均寻道 {1 + 0.05 * CYLS / 3:.1f} + 半圈 {60000 / RPM / 2:.1f} + 传输 {60000 / RPM / SECTORS:.3f} 毫秒')
    s = ssd_new()
    for lpn in range(96):
        ssd_write(s, lpn)
    for k in range(2000):
        ssd_write(s, random.randrange(96))
    print(f'固态硬盘：电脑写了 {s["host"]} 页，闪存实际写了 {s["flash"]} 页，写放大 {s["flash"] / s["host"]:.2f}')
    print('每块被擦了几次：', s['erase'])
    print('磁盘第 0 块存着方格岛的地图：', ''.join(chr(w) for w in DISK_IMG[0][:16]), '……共', len(DISK_IMG[0]), '个字')

#>> 15
# ---------- 第 15 步 · 汇编器：小芯的指令系统 ----------
# 指令格式（16 位）：
#   R 型  操作码4 rd3 rs3 rt3 功能3   ：运算 0、乘除 1、浮点 11
#   I 型  操作码4 rd3 rs3 立即数6     ：ADDI 2、LW 3、SW 4
#   L 型  操作码4 rd3 0 立即数8       ：LLI 5、LHI 6
#   B 型  操作码4 条件3 偏移9         ：B 系列 7（目标 = 下一条的地址 + 偏移）
#   J 型  操作码4 偏移12              ：JAL 8（顺便把下一条的地址存进 r7）
#   JR 9：PC ← rs；系统 10：功能在 rd 那 3 位
ALUF = ['ADD', 'SUB', 'AND', 'OR', 'XOR', 'SHL', 'SHR', 'SAR']
MDF = ['MUL', 'MULH', 'DIV', 'REM']
CONDS = ['B', 'BEQ', 'BNE', 'BLT', 'BGE', 'BLO', 'BHS', 'BMI']
SYSF = ['HALT', 'EI', 'DI', 'IRET', 'MFE', 'MTE']
FPF = ['FADD', 'FSUB', 'FMUL']
TWO = ('SET', 'PUSH', 'POP')                 # 这几个“伪指令”占两个字


def sext(v, n):
    """把 n 位的数当补码读（符号扩展）"""
    v = v & ((1 << n) - 1)
    if v >> (n - 1):
        return v - (1 << n)
    return v


def reg(tok, ln):
    tok = tok.strip().lower()
    names = {'sp': 6, 'lr': 7}
    if tok in names:
        return names[tok]
    if len(tok) == 2 and tok[0] == 'r' and tok[1] in '01234567':
        return int(tok[1])
    raise SyntaxError(f'第 {ln} 行：“{tok}”不是寄存器')


def num(tok, labels, ln):
    """数：十进制、0x 十六进制、'字'，或者标号，可以加减一个数"""
    tok = tok.strip()
    for sign in ('+', '-'):
        k = tok.rfind(sign)
        if k > 0 and tok[k - 1] != "'":
            a, b = tok[:k], tok[k + 1:]
            return num(a, labels, ln) + (num(b, labels, ln) if sign == '+' else -num(b, labels, ln))
    if len(tok) == 3 and tok[0] == "'" and tok[2] == "'":
        return ord(tok[1])
    if tok in labels:
        return labels[tok]
    try:
        return int(tok, 0)
    except ValueError:
        raise SyntaxError(f'第 {ln} 行：不认识“{tok}”')


def check(v, lo, hi, what, ln):
    if not lo <= v <= hi:
        raise SyntaxError(f'第 {ln} 行：{what} {v} 超出了 {lo} 到 {hi}')
    return v


def clean_lines(text):
    out = []
    for ln, raw in enumerate(text.split('\n'), 1):
        line = raw.split(';')[0].strip()
        label = None
        if ':' in line and not line.startswith('.'):
            head, rest = line.split(':', 1)
            if head.strip().replace('_', 'a').isalnum():
                label, line = head.strip(), rest.strip()
        out.append((ln, label, line, raw.rstrip()))
    return out


def size_of(line):
    if line == '':
        return 0
    word = line.split()[0].upper()
    if word == '.WORD':
        return len(line[5:].split(','))
    if word == '.SPACE':
        return int(line.split()[1], 0)
    if word == '.STR':
        return len(line[line.index('"') + 1:line.rindex('"')]) + 1
    if word in TWO:
        return 2
    return 1


def encode(line, pc, labels, ln):
    parts = line.split(None, 1)
    m = parts[0].upper()
    args = [x.strip() for x in parts[1].split(',')] if len(parts) > 1 else []

    def mem_arg(a):           # 写法 imm(rs)
        k = a.index('(')
        return num(a[:k] or '0', labels, ln), reg(a[k + 1:a.index(')')], ln)

    if m in ALUF:
        return [(0 << 12) | reg(args[0], ln) << 9 | reg(args[1], ln) << 6 | reg(args[2], ln) << 3 | ALUF.index(m)]
    if m in MDF:
        return [(1 << 12) | reg(args[0], ln) << 9 | reg(args[1], ln) << 6 | reg(args[2], ln) << 3 | MDF.index(m)]
    if m in FPF:
        return [(11 << 12) | reg(args[0], ln) << 9 | reg(args[1], ln) << 6 | reg(args[2], ln) << 3 | FPF.index(m)]
    if m == 'ADDI':
        imm = check(num(args[2], labels, ln), -32, 31, '立即数', ln)
        return [(2 << 12) | reg(args[0], ln) << 9 | reg(args[1], ln) << 6 | (imm & 63)]
    if m in ('LW', 'SW'):
        imm, rs = mem_arg(args[1])
        check(imm, -32, 31, '偏移', ln)
        return [((3 if m == 'LW' else 4) << 12) | reg(args[0], ln) << 9 | rs << 6 | (imm & 63)]
    if m in ('LLI', 'LHI'):
        imm = check(num(args[1], labels, ln), 0, 255, '立即数', ln)
        return [((5 if m == 'LLI' else 6) << 12) | reg(args[0], ln) << 9 | imm]
    if m in CONDS:
        off = check(num(args[0], labels, ln) - (pc + 1), -256, 255, '分支偏移', ln)
        return [(7 << 12) | CONDS.index(m) << 9 | (off & 511)]
    if m in ('JAL', 'CALL'):
        off = check(num(args[0], labels, ln) - (pc + 1), -2048, 2047, '跳转偏移', ln)
        return [(8 << 12) | (off & 4095)]
    if m == 'JR':
        return [(9 << 12) | reg(args[0], ln) << 6]
    if m == 'RET':
        return [(9 << 12) | 7 << 6]
    if m in SYSF:
        r = reg(args[0], ln) if args else 0
        return [(10 << 12) | SYSF.index(m) << 9 | r << 6]
    if m == 'NOP':
        return [0]
    if m == 'MOV':
        return encode(f'ADD {args[0]}, {args[1]}, r0', pc, labels, ln)
    if m == 'CMP':
        return encode(f'SUB r0, {args[0]}, {args[1]}', pc, labels, ln)
    if m == 'SET':
        v = num(args[1], labels, ln) & MASK
        return encode(f'LLI {args[0]}, {v & 255}', pc, labels, ln) + encode(f'LHI {args[0]}, {v >> 8}', pc, labels, ln)
    if m == 'PUSH':
        return encode(f'ADDI r6, r6, -1', pc, labels, ln) + encode(f'SW {args[0]}, 0(r6)', pc, labels, ln)
    if m == 'POP':
        return encode(f'LW {args[0]}, 0(r6)', pc, labels, ln) + encode(f'ADDI r6, r6, 1', pc, labels, ln)
    raise SyntaxError(f'第 {ln} 行：不认识的指令“{m}”')


def asm(text):
    """两遍汇编：第一遍只数地址、记下标号；第二遍才翻译"""
    lines = clean_lines(text)
    labels, pc = {}, 0
    for ln, label, line, raw in lines:
        if label:
            labels[label] = pc
        if line.upper().startswith('.ORG'):
            pc = num(line.split()[1], labels, ln)
        else:
            pc = pc + size_of(line)
    mem, listing, pc = {}, [], 0
    for ln, label, line, raw in lines:
        words = []
        if line == '':
            pass
        elif line.upper().startswith('.ORG'):
            pc = num(line.split()[1], labels, ln)
        elif line.upper().startswith('.WORD'):
            words = [num(x, labels, ln) & MASK for x in line[5:].split(',')]
        elif line.upper().startswith('.SPACE'):
            words = [0] * int(line.split()[1], 0)
        elif line.upper().startswith('.STR'):
            words = [ord(ch) for ch in line[line.index('"') + 1:line.rindex('"')]] + [0]
        else:
            words = encode(line, pc, labels, ln)
        if words or label:
            listing.append((pc, words, raw.strip()))
        for w in words:
            mem[pc] = w
            pc = pc + 1
    return {'mem': mem, 'labels': labels, 'list': listing, 'start': labels.get('start', 0)}


def dis(w, pc=0):
    """反汇编：把一个字翻回汇编"""
    op, rd, rs, rt, fn = w >> 12, (w >> 9) & 7, (w >> 6) & 7, (w >> 3) & 7, w & 7
    if w == 0:
        return 'NOP'
    if op == 0:
        return f'{ALUF[fn]} r{rd}, r{rs}, r{rt}'
    if op == 1:
        return f'{MDF[fn & 3]} r{rd}, r{rs}, r{rt}'
    if op == 2:
        return f'ADDI r{rd}, r{rs}, {sext(w, 6)}'
    if op in (3, 4):
        return f'{"LW" if op == 3 else "SW"} r{rd}, {sext(w, 6)}(r{rs})'
    if op in (5, 6):
        return f'{"LLI" if op == 5 else "LHI"} r{rd}, {w & 255}'
    if op == 7:
        return f'{CONDS[rd]} {hx(pc + 1 + sext(w, 9))}'
    if op == 8:
        return f'JAL {hx(pc + 1 + sext(w, 12))}'
    if op == 9:
        return f'JR r{rs}'
    if op == 10:
        return SYSF[rd] + (f' r{rs}' if rd in (4, 5) else '') if rd < len(SYSF) else '?'
    if op == 11:
        return f'{FPF[fn % 3]} r{rd}, r{rs}, r{rt}'
    return '（不认识）'


def show_list(prog, limit=99):
    for pc, words, raw in prog['list'][:limit]:
        code = ' '.join(hx(w) for w in words)
        print(f'{hx(pc)}  {code:10}  {raw}')


P_SUM = '''
; 把 data 开始的 10 个数加起来，打印出来
        SET r1, data       ; r1 指着第一个数
        LLI r2, 10         ; 还剩几个
        LLI r3, 0          ; 和
loop:   LW r4, 0(r1)
        ADD r3, r3, r4
        ADDI r1, r1, 1
        ADDI r2, r2, -1    ; 减到 0 时 Z = 1
        BNE loop
        SET r5, 0xFFF0     ; 往 FFF0 写一个数，就是打印它
        SW r3, 0(r5)
        HALT
data:   .word 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
'''


def demo():
    prog = asm(P_SUM)
    print('地址  机器码      汇编')
    show_list(prog)
    print('反汇编几条：', '；'.join(dis(prog['mem'][a], a) for a in (2, 3, 7)))
    kinds = len(ALUF) + len(MDF) + 3 + 2 + len(CONDS) + 2 + len(SYSF) + len(FPF)
    print('一共', kinds, '条指令，用掉 12 个操作码（还空着 4 个：12—15）')

#>> 16
# ---------- 第 16 步 · 指令集模拟器：一条一条地跑（以后当标准答案） ----------
CONSOLE = 0xFFF0              # 往这里写一个数就打印它；往 FFF1 写就打印一个字
CLASS = {0: '运算', 1: '乘除', 2: '运算', 3: '取数', 4: '存数', 5: '运算', 6: '运算',
         7: '分支', 8: '跳转', 9: '跳转', 10: '系统', 11: '浮点'}


def new_cpu(prog, mem=None):
    m = mem if mem is not None else [0] * 65536
    for a, w in prog['mem'].items():
        m[a] = w
    return {'pc': prog.get('start', 0), 'r': [0] * 8, 'f': (0, 0, 0, 0), 'mem': m, 'run': True,
            'ie': 0, 'epc': 0, 'count': 0, 'mix': {}, 'out': [], 'load': None, 'store': None, 'name': ''}


def mem_load(cpu, a):
    if cpu['load']:
        return cpu['load'](cpu, a)
    return cpu['mem'][a]


def mem_store(cpu, a, v):
    if cpu['store']:
        cpu['store'](cpu, a, v)
    elif a == CONSOLE:
        cpu['out'].append(str(signed(v)))
    elif a == CONSOLE + 1:
        cpu['out'].append(chr(v & 255))
    else:
        cpu['mem'][a] = wrap(v)


def out_text(cpu):
    s = ''
    for x in cpu['out']:
        s = s + (x if len(x) == 1 and not x.isdigit() else x + ' ')
    return s.strip()


def cond_ok(f, cc):
    N, Z, C, V = f
    return [True, Z == 1, Z == 0, N != V, N == V, C == 1, C == 0, N == 1][cc]


def nz(v):
    return ((v >> 15) & 1, int(v == 0), 0, 0)


def iss_step(cpu):
    pc = cpu['pc']
    w = cpu['mem'][pc]                    # 取指
    op, rd, rs, rt, fn = w >> 12, (w >> 9) & 7, (w >> 6) & 7, (w >> 3) & 7, w & 7
    r = cpu['r']
    nxt = wrap(pc + 1)
    k = CLASS.get(op, '非法')
    cpu['mix'][k] = cpu['mix'].get(k, 0) + 1
    cpu['count'] = cpu['count'] + 1
    res = None                            # 要写进 rd 的值
    if op == 0:
        res, cpu['f'] = ALU(fn, r[rs], r[rt])
    elif op == 1:
        res = md_unit(fn & 3, r[rs], r[rt])
        cpu['f'] = nz(res)
    elif op == 2:
        res, cpu['f'] = ALU(0, r[rs], wrap(sext(w, 6)))
    elif op == 3:
        res = mem_load(cpu, wrap(r[rs] + sext(w, 6)))
    elif op == 4:
        mem_store(cpu, wrap(r[rs] + sext(w, 6)), r[rd])
    elif op == 5:
        res = w & 255
    elif op == 6:
        res = (r[rd] & 255) | ((w & 255) << 8)
    elif op == 7:
        if cond_ok(cpu['f'], rd):
            nxt = wrap(pc + 1 + sext(w, 9))
    elif op == 8:
        r[7] = wrap(pc + 1)
        nxt = wrap(pc + 1 + sext(w, 12))
    elif op == 9:
        nxt = r[rs]
    elif op == 10:
        if rd == 0:
            cpu['run'] = False
        elif rd == 1:
            cpu['ie'] = 1
        elif rd == 2:
            cpu['ie'] = 0
        elif rd == 3:
            nxt, cpu['ie'] = cpu['epc'], 1
        elif rd == 4:
            if rs:
                r[rs] = cpu['epc']
        elif rd == 5:
            cpu['epc'] = r[rs]
    elif op == 11:
        res = fp_unit(fn % 3, r[rs], r[rt])
    else:
        cpu['run'] = False
        cpu['err'] = f'{hx(pc)} 不认识的指令 {hx(w)}'
    if res is not None and rd != 0:
        r[rd] = wrap(res)
    cpu['pc'] = nxt


def iss_run(cpu, limit=200000):
    while cpu['run'] and limit > 0:
        iss_step(cpu)
        limit = limit - 1
    return cpu


P_FACT = '''
; 用递归算 7 的阶乘
        SET r6, 0xE000     ; 栈从 E000 往下长
        LLI r1, 7
        CALL fact
        SET r2, 0xFFF0
        SW r1, 0(r2)       ; 打印结果
        HALT
; fact：参数和结果都放在 r1
fact:   CMP r1, r0
        BNE more
        LLI r1, 1          ; fact(0) = 1
        RET
more:   PUSH r7            ; 记住回哪儿
        PUSH r1            ; 记住 n
        ADDI r1, r1, -1
        CALL fact          ; r1 = fact(n - 1)
        POP r2
        MUL r1, r1, r2     ; r1 = fact(n - 1) × n
        POP r7
        RET
'''

P_SORT = '''
; 冒泡排序 8 个数，再一个一个打印
        SET r1, arr
        LLI r2, 7          ; 还要比几趟
outer:  MOV r3, r1         ; r3 指着这一次比的两个数
        MOV r4, r2         ; 这一趟比几次
inner:  LW r5, 0(r3)
        LW r7, 1(r3)
        CMP r7, r5
        BGE keep           ; 后一个不比前一个小：不换
        SW r7, 0(r3)
        SW r5, 1(r3)
keep:   ADDI r3, r3, 1
        ADDI r4, r4, -1
        BNE inner
        ADDI r2, r2, -1
        BNE outer
        LLI r2, 8
        SET r4, 0xFFF0
show:   LW r5, 0(r1)
        SW r5, 0(r4)
        ADDI r1, r1, 1
        ADDI r2, r2, -1
        BNE show
        HALT
arr:    .word 5, -3, 12, 0, 7, -8, 2, 9
'''
PROGS = [('求和', P_SUM), ('阶乘', P_FACT), ('排序', P_SORT)]


def demo():
    for name, src in PROGS:
        cpu = iss_run(new_cpu(asm(src)))
        mix = '，'.join(f'{k} {v}' for k, v in sorted(cpu['mix'].items(), key=lambda x: -x[1]))
        print(f'{name}：输出 {out_text(cpu)}；走了 {cpu["count"]} 条（{mix}）')
    cpi = {'运算': 4, '取数': 5, '存数': 4, '分支': 3, '跳转': 3, '乘除': 20, '系统': 3, '浮点': 4}
    cpu = iss_run(new_cpu(asm(P_SORT)))
    cyc = sum(cpi[k] * v for k, v in cpu['mix'].items())
    print(f'排序程序：如果每类指令要的拍数是 {cpi}')
    print(f'  平均 CPI = {cyc} ÷ {cpu["count"]} = {cyc / cpu["count"]:.2f}；主频 100 MHz 时，MIPS = {100 / (cyc / cpu["count"]):.1f}')

#>> 17
# ---------- 第 17 步 · 单周期数据通路：一拍做完一条 ----------
# 每一种指令要的控制信号（主控制器的真值表）
CTRL_COLS = ['写寄存器', '第二个数用立即数', '读内存', '写内存', '写回选谁', '条件分支', '跳转', '改标志']
CONTROL = {
    0: ('运算', 1, 0, 0, 0, 'ALU', 0, 0, 1),
    1: ('乘除', 1, 0, 0, 0, '乘除', 0, 0, 1),
    2: ('ADDI', 1, 1, 0, 0, 'ALU', 0, 0, 1),
    3: ('LW', 1, 1, 1, 0, '内存', 0, 0, 0),
    4: ('SW', 0, 1, 0, 1, '—', 0, 0, 0),
    5: ('LLI', 1, 0, 0, 0, '立即数', 0, 0, 0),
    6: ('LHI', 1, 0, 0, 0, '拼高位', 0, 0, 0),
    7: ('B 系列', 0, 0, 0, 0, '—', 1, 0, 0),
    8: ('JAL', 1, 0, 0, 0, 'PC+1', 0, 1, 0),
    9: ('JR', 0, 0, 0, 0, '—', 0, 2, 0),
    10: ('系统', 0, 0, 0, 0, '—', 0, 0, 0),
    11: ('浮点', 1, 0, 0, 0, '浮点', 0, 0, 0),
}


def sc_new(prog):
    cpu = new_cpu(prog)
    RF['r'] = cpu['r']                     # 寄存器堆用第 8 步那个
    return cpu


def sc_step(cpu):
    pc = cpu['pc']
    w = cpu['mem'][pc]                                         # ① 取指
    op, rd, rs, rt, fn = w >> 12, (w >> 9) & 7, (w >> 6) & 7, (w >> 3) & 7, w & 7
    if op not in CONTROL:
        cpu['run'] = False
        return
    name, regw, alusrc, memr, memw, wbsel, br, jmp, flagw = CONTROL[op]    # ② 译码：查真值表
    ra = rf_read(rs)                                           # ③ 读寄存器堆（两个读口）
    rb = rf_read(rd if op in (4, 6) else rt)
    b_in = wrap(sext(w, 6)) if alusrc else rb                  # 多路选择器：第二个数
    res, flags = ALU(fn if op == 0 else 0, ra, b_in)           # ④ ALU
    md = md_unit(fn & 3, ra, rb) if op == 1 else 0
    if flagw:
        cpu['f'] = nz(md) if op == 1 else flags
    data = mem_load(cpu, res) if memr else 0                   # ⑤ 访存
    if memw:
        mem_store(cpu, res, rb)
    pick = {'ALU': res, '内存': data, '立即数': w & 255, '拼高位': (rb & 255) | ((w & 255) << 8),
            'PC+1': wrap(pc + 1), '乘除': md, '浮点': fp_unit(fn % 3, ra, rb) if op == 11 else 0, '—': 0}
    if regw:
        rf_write(7 if op == 8 else rd, pick[wbsel])            # ⑥ 写回（门口放好）
    nxt = wrap(pc + 1)                                         # ⑦ 下一条在哪
    if br and cond_ok(cpu['f'], rd):
        nxt = wrap(pc + 1 + sext(w, 9))
    if jmp == 1:
        nxt = wrap(pc + 1 + sext(w, 12))
    if jmp == 2:
        nxt = ra
    if op == 10:
        if rd == 0:
            cpu['run'] = False
        elif rd == 1:
            cpu['ie'] = 1
        elif rd == 2:
            cpu['ie'] = 0
        elif rd == 3:
            nxt, cpu['ie'] = cpu['epc'], 1
    rf_tick()                                                  # 时钟沿：寄存器和 PC 一起变
    cpu['pc'] = nxt
    cpu['count'] = cpu['count'] + 1


def path_delays():
    """每类指令一拍里要走过哪些部件。部件的延迟（门的个数）：ALU 和读口是前面量出来的"""
    alu_t = alu(0, 0, 0)[2]
    rf_t = value(rf_read_gates(0))[1]
    d = {'取指': 40, '读寄存器': rf_t, 'ALU': alu_t, '访存': 40, '写回': 3, '乘法器': 16 * alu_t}
    paths = {'运算': ['取指', '读寄存器', 'ALU', '写回'],
             '乘除': ['取指', '读寄存器', '乘法器', '写回'],   # 一拍做完乘法：16 行加法器叠起来
             'LW': ['取指', '读寄存器', 'ALU', '访存', '写回'],
             'SW': ['取指', '读寄存器', 'ALU', '访存'],
             '分支': ['取指', 'ALU'],
             'JAL': ['取指', 'ALU', '写回']}
    return d, {k: sum(d[x] for x in v) for k, v in paths.items()}


def compare(cpu, ref):
    return cpu['r'] == ref['r'] and cpu['out'] == ref['out']


def demo():
    global USE_GATES
    print(f'{"指令":6}' + ' '.join(f'{c}' for c in CTRL_COLS))
    for op in range(12):
        row = CONTROL[op]
        print(f'{row[0]:6}' + ' '.join(f'{str(x):^{len(CTRL_COLS[i]) * 2 - 1}}' for i, x in enumerate(row[1:])))
    USE_GATES = True                     # 这一步用门搭的 ALU 跑
    for name, src in PROGS:
        prog = asm(src)
        cpu = sc_new(prog)
        while cpu['run'] and cpu['count'] < 100000:
            sc_step(cpu)
        ref = iss_run(new_cpu(prog))
        print(f'{name}：输出 {out_text(cpu)}，{cpu["count"]} 拍；和标准答案' + ('一样' if compare(cpu, ref) else '不一样！'))
    USE_GATES = False
    d, p = path_delays()
    print('部件延迟：', d)
    print('每类指令的路径：', p)
    print('时钟周期要按最慢的那一类定：', max(p.values()), '个门延迟；要是没有乘除指令，就是', max(v for k, v in p.items() if k != '乘除'))

#>> 18
# ---------- 第 18 步 · 多周期 + 硬布线控制器：一条指令分几拍 ----------
def setr(cpu, i, v):
    if i:
        cpu['r'][i] = wrap(v)


def do_micro(cpu, m):
    """做一个微操作。一拍里的几个微操作同时发生，这里按顺序写，但先后不影响结果"""
    w = cpu['IR']
    op, rd, rs, rt, fn = w >> 12, (w >> 9) & 7, (w >> 6) & 7, (w >> 3) & 7, w & 7
    if m == 'M[PC]→IR':
        cpu['IR'] = cpu['mem'][cpu['pc']]
    elif m == 'PC+1→PC':
        cpu['pc'] = wrap(cpu['pc'] + 1)
    elif m == 'R[rs]→A':
        cpu['A'] = cpu['r'][rs]
    elif m == 'R[rt]→B':
        cpu['B'] = cpu['r'][rt]
    elif m == 'R[rd]→B':
        cpu['B'] = cpu['r'][rd]
    elif m == 'A op B→Y':
        cpu['Y'], cpu['f'] = ALU(fn, cpu['A'], cpu['B'])
    elif m == 'A+imm6→Y':
        cpu['Y'], cpu['f'] = ALU(0, cpu['A'], wrap(sext(w, 6)))
    elif m == 'A+imm6→地址':
        cpu['Y'] = wrap(cpu['A'] + sext(w, 6))
    elif m == 'M[Y]→MDR':
        cpu['MDR'] = mem_load(cpu, cpu['Y'])
    elif m == 'B→M[Y]':
        mem_store(cpu, cpu['Y'], cpu['B'])
    elif m == 'Y→R[rd]':
        setr(cpu, rd, cpu['Y'])
    elif m == 'MDR→R[rd]':
        setr(cpu, rd, cpu['MDR'])
    elif m == 'imm8→R[rd]':
        setr(cpu, rd, w & 255)
    elif m == 'B拼imm8→R[rd]':
        setr(cpu, rd, (cpu['B'] & 255) | ((w & 255) << 8))
    elif m == '条件成立则PC+off9→PC':
        if cond_ok(cpu['f'], rd):
            cpu['pc'] = wrap(cpu['pc'] + sext(w, 9))
    elif m == 'PC→R7':
        setr(cpu, 7, cpu['pc'])
    elif m == 'PC+off12→PC':
        cpu['pc'] = wrap(cpu['pc'] + sext(w, 12))
    elif m == 'A→PC':
        cpu['pc'] = cpu['A']
    elif m == '16→CNT':
        cpu['CNT'] = 16
    elif m == 'A乘除B一拍':
        cpu['CNT'] = cpu['CNT'] - 1                   # 乘法器、除法器一拍走一步（第 5、6 步）
        if cpu['CNT'] == 0:
            cpu['Y'] = md_unit(fn & 3, cpu['A'], cpu['B'])
            cpu['f'] = nz(cpu['Y'])
    elif m == 'A浮点B→Y':
        cpu['Y'] = fp_unit(fn % 3, cpu['A'], cpu['B'])
    elif m == '系统':
        if rd == 0:
            cpu['run'] = False
        elif rd == 1:
            cpu['ie'] = 1
        elif rd == 2:
            cpu['ie'] = 0
        elif rd == 3:
            cpu['pc'], cpu['ie'] = cpu['epc'], 1


# 状态 → (这一拍的微操作, 下一个状态)。硬布线控制器就是把这张表直接做成门电路
STATES = {
    'IF': (['M[PC]→IR', 'PC+1→PC'], 'ID'),
    'ID': (['R[rs]→A', 'R[rt]→B'], '按操作码'),
    'EX运算': (['A op B→Y'], 'WB运算'),
    'WB运算': (['Y→R[rd]'], 'IF'),
    'EX加立即数': (['A+imm6→Y'], 'WB运算'),
    'EX取数地址': (['A+imm6→地址'], 'MEM读'),
    'MEM读': (['M[Y]→MDR'], 'WB取数'),
    'WB取数': (['MDR→R[rd]'], 'IF'),
    'EX存数地址': (['R[rd]→B', 'A+imm6→地址'], 'MEM写'),
    'MEM写': (['B→M[Y]'], 'IF'),
    'EX低位': (['imm8→R[rd]'], 'IF'),
    'EX高位': (['R[rd]→B'], 'WB高位'),
    'WB高位': (['B拼imm8→R[rd]'], 'IF'),
    'EX分支': (['条件成立则PC+off9→PC'], 'IF'),
    'EX调用': (['PC→R7', 'PC+off12→PC'], 'IF'),
    'EX返回': (['A→PC'], 'IF'),
    'EX系统': (['系统'], 'IF'),
    'EX乘除准备': (['16→CNT'], 'EX乘除'),
    'EX乘除': (['A乘除B一拍'], 'CNT不为0就再来'),
    'EX浮点': (['A浮点B→Y'], 'WB运算'),
}
DISPATCH = {0: 'EX运算', 1: 'EX乘除准备', 2: 'EX加立即数', 3: 'EX取数地址', 4: 'EX存数地址', 5: 'EX低位',
            6: 'EX高位', 7: 'EX分支', 8: 'EX调用', 9: 'EX返回', 10: 'EX系统', 11: 'EX浮点'}


def hardwired_next(state, cpu):
    nxt = STATES[state][1]
    if nxt == '按操作码':
        return DISPATCH.get(cpu['IR'] >> 12, '非法')
    if nxt == 'CNT不为0就再来':
        return state if cpu['CNT'] else 'WB运算'
    return nxt


def mc_new(prog):
    cpu = new_cpu(prog)
    cpu.update({'IR': 0, 'A': 0, 'B': 0, 'Y': 0, 'MDR': 0, 'CNT': 0, 'cycles': 0, 'by': {}})
    return cpu


def mc_run(prog, limit=500000):
    """多周期 CPU，硬布线控制：每一拍做当前状态的微操作，再算出下一个状态"""
    cpu = mc_new(prog)
    state, start, kind = 'IF', 0, ''
    while cpu['run'] and cpu['cycles'] < limit:
        if state == '非法':
            cpu['run'] = False
            break
        if state == 'IF':
            start = cpu['cycles']
            kind = CLASS.get(cpu['mem'][cpu['pc']] >> 12, '非法')
            cpu['count'] = cpu['count'] + 1
        for m in STATES[state][0]:
            do_micro(cpu, m)
        cpu['cycles'] = cpu['cycles'] + 1
        state = hardwired_next(state, cpu)
        if state == 'IF' or not cpu['run']:
            n, c = cpu['by'].get(kind, (0, 0))
            cpu['by'][kind] = (n + 1, c + cpu['cycles'] - start)
    return cpu


def demo():
    d, p = path_delays()
    T1 = max(p.values())                 # 单周期：一拍要等最慢的那条路
    T2 = max(d[k] for k in ('取指', '读寄存器', 'ALU', '访存', '写回')) + 2   # 多周期：一拍只等最慢的那个部件；乘法一拍走一步
    for name, src in PROGS:
        prog = asm(src)
        cpu = mc_run(prog)
        ref = iss_run(new_cpu(prog))
        by = '，'.join(f'{k} {c / n:.3g} 拍' for k, (n, c) in cpu['by'].items())
        print(f'{name}：输出 {out_text(cpu)}，{cpu["count"]} 条 {cpu["cycles"]} 拍，CPI {cpu["cycles"] / cpu["count"]:.2f}（{by}）' + ('' if compare(cpu, ref) else ' 和标准答案不一样！'))
        print(f'   单周期 {cpu["count"]} × {T1} = {cpu["count"] * T1} 个门延迟；多周期 {cpu["cycles"]} × {T2} = {cpu["cycles"] * T2}')

#>> 19
# ---------- 第 19 步 · 微程序控制器：把控制信号写进一块 ROM ----------
MICRO_CMDS = ['M[PC]→IR', 'PC+1→PC', 'R[rs]→A', 'R[rt]→B', 'R[rd]→B', 'A op B→Y', 'A+imm6→Y', 'A+imm6→地址',
              'M[Y]→MDR', 'B→M[Y]', 'Y→R[rd]', 'MDR→R[rd]', 'imm8→R[rd]', 'B拼imm8→R[rd]',
              '条件成立则PC+off9→PC', 'PC→R7', 'PC+off12→PC', 'A→PC', '16→CNT', 'A乘除B一拍', 'A浮点B→Y', '系统']
MODES = ['顺序', '转移', '按操作码', '回取指', 'CNT不为0停这里']
# 控制存储器：(标号, 这一条微指令发出的微命令, 下址方式, 转移到哪)
CM_SRC = [
    ('IF', ['M[PC]→IR', 'PC+1→PC'], '顺序', None),
    ('ID', ['R[rs]→A', 'R[rt]→B'], '按操作码', None),
    ('EX运算', ['A op B→Y'], '顺序', None),
    ('WB运算', ['Y→R[rd]'], '回取指', None),
    ('EX加立即数', ['A+imm6→Y'], '转移', 'WB运算'),
    ('EX取数地址', ['A+imm6→地址'], '顺序', None),
    ('MEM读', ['M[Y]→MDR'], '顺序', None),
    ('WB取数', ['MDR→R[rd]'], '回取指', None),
    ('EX存数地址', ['R[rd]→B', 'A+imm6→地址'], '顺序', None),
    ('MEM写', ['B→M[Y]'], '回取指', None),
    ('EX低位', ['imm8→R[rd]'], '回取指', None),
    ('EX高位', ['R[rd]→B'], '顺序', None),
    ('WB高位', ['B拼imm8→R[rd]'], '回取指', None),
    ('EX分支', ['条件成立则PC+off9→PC'], '回取指', None),
    ('EX调用', ['PC→R7', 'PC+off12→PC'], '回取指', None),
    ('EX返回', ['A→PC'], '回取指', None),
    ('EX系统', ['系统'], '回取指', None),
    ('EX乘除准备', ['16→CNT'], '顺序', None),
    ('EX乘除', ['A乘除B一拍'], 'CNT不为0停这里', 'WB运算'),
    ('EX浮点', ['A浮点B→Y'], '转移', 'WB运算'),
]
ADDR = {lab: i for i, (lab, c, m, t) in enumerate(CM_SRC)}
MAP_ROM = {op: ADDR[DISPATCH[op]] for op in DISPATCH}         # 操作码 → 这条指令的微程序从哪一格开始
NA_BITS = (len(CM_SRC) - 1).bit_length()                     # 下址字段几位


def micro_word(i):
    """把第 i 条微指令编成一串 0 和 1：每个微命令一位（水平型），再加 3 位方式、几位下址"""
    lab, cmds, mode, tgt = CM_SRC[i]
    ctl = ''.join('1' if c in cmds else '0' for c in MICRO_CMDS)
    return ctl + bits(MODES.index(mode), 3) + bits(ADDR[tgt] if tgt else 0, NA_BITS)


CM = [micro_word(i) for i in range(len(CM_SRC))]            # 这就是那块 ROM


def micro_decode(word):
    n = len(MICRO_CMDS)
    cmds = [MICRO_CMDS[k] for k in range(n) if word[k] == '1']
    return cmds, MODES[int(word[n:n + 3], 2)], int(word[n + 3:], 2)


def micro_run(prog, limit=500000):
    """微程序控制器：每一拍从 ROM 里读一条微指令，照着发微命令，再按下址字段找下一条"""
    cpu = mc_new(prog)
    upc = 0
    while cpu['run'] and cpu['cycles'] < limit:
        if upc == 0:
            cpu['count'] = cpu['count'] + 1
        cmds, mode, na = micro_decode(CM[upc])
        for m in cmds:
            do_micro(cpu, m)
        cpu['cycles'] = cpu['cycles'] + 1
        if mode == '顺序':
            upc = upc + 1
        elif mode == '转移':
            upc = na
        elif mode == '按操作码':
            op = cpu['IR'] >> 12
            if op not in MAP_ROM:
                cpu['run'] = False
                break
            upc = MAP_ROM[op]
        elif mode == '回取指':
            upc = 0
        elif mode == 'CNT不为0停这里':
            upc = upc if cpu['CNT'] else na
    return cpu


FIELDS = [['M[PC]→IR', 'M[Y]→MDR', 'B→M[Y]'], ['R[rs]→A'], ['R[rt]→B', 'R[rd]→B'],
          ['A op B→Y', 'A+imm6→Y', 'A+imm6→地址', '16→CNT', 'A乘除B一拍', 'A浮点B→Y'],
          ['Y→R[rd]', 'MDR→R[rd]', 'imm8→R[rd]', 'B拼imm8→R[rd]', 'PC→R7'],
          ['PC+1→PC', '条件成立则PC+off9→PC', 'PC+off12→PC', 'A→PC'], ['系统']]


def demo():
    print('地址  标号        微命令位（水平型）     方式 下址')
    for i, w in enumerate(CM[:6]):
        n = len(MICRO_CMDS)
        print(f'{i:3}   {CM_SRC[i][0]:10} {w[:n]} {w[n:n + 3]} {w[n + 3:]}')
    print(f'……一共 {len(CM)} 条微指令，每条 {len(CM[0])} 位，控制存储器 {len(CM) * len(CM[0])} 位')
    for lab, cmds, m, t in CM_SRC:             # 检查：同一字段里的微命令不会同时出现（它们互斥）
        for f in FIELDS:
            assert sum(c in f for c in cmds) <= 1, lab
    fb = [len(f).bit_length() for f in FIELDS]
    print(f'改成字段直接编码：{len(FIELDS)} 个字段各要 {fb} 位，控制部分从 {len(MICRO_CMDS)} 位变成 {sum(fb)} 位')
    for name, src in PROGS:
        prog = asm(src)
        a = micro_run(prog)
        b = mc_run(prog)
        same = a['cycles'] == b['cycles'] and compare(a, b)
        print(f'{name}：输出 {out_text(a)}，{a["cycles"]} 拍；和硬布线的那台' + ('一模一样' if same else '不一样！'))

#>> 20
# ---------- 第 20 步 · 五段流水线：取指 译码 执行 访存 写回 ----------
def decode(w, pc):
    """译码：拆字段；还要说清楚这条指令读哪两个寄存器（ra、rb）、写哪一个（dst）、读不读写标志"""
    op, rd, rs, rt, fn = w >> 12, (w >> 9) & 7, (w >> 6) & 7, (w >> 3) & 7, w & 7
    d = {'w': w, 'pc': pc, 'op': op, 'rd': rd, 'rs': rs, 'rt': rt, 'fn': fn,
         'ra': 0, 'rb': 0, 'dst': 0, 'rf': False, 'wf': False}
    if op in (0, 1, 11):
        d['ra'], d['rb'], d['dst'], d['wf'] = rs, rt, rd, op != 11
    elif op == 2:
        d['ra'], d['dst'], d['wf'] = rs, rd, True
    elif op == 3:
        d['ra'], d['dst'] = rs, rd
    elif op == 4:
        d['ra'], d['rb'] = rs, rd
    elif op == 5:
        d['dst'] = rd
    elif op == 6:
        d['rb'], d['dst'] = rd, rd
    elif op == 7:
        d['rf'] = rd != 0                 # 无条件的 B 不看标志
    elif op == 8:
        d['dst'] = 7
    elif op == 9:
        d['ra'] = rs
    elif op == 10:
        if rd == 3:
            d['wf'] = True                # IRET 要把标志还回去（第 25 步）
        if rd == 4:
            d['dst'] = rs
        if rd == 5:
            d['ra'] = rs
    d['src'] = [x for x in (d['ra'], d['rb']) if x]
    return d


TICKERS = []          # 每一拍都要动一下的设备（第 24 步以后才有）


def pipe_new(prog, mem=None):
    p = new_cpu(prog, mem)
    p.update({'IFID': None, 'IDEX': None, 'EXMEM': None, 'MEMWB': None, 'cycle': 0, 'retired': 0,
              'stall_data': 0, 'flushed': 0, 'freeze': 0, 'stall_mem': 0, 'stop_fetch': False,
              'halted': False, 'seq': 0, 'log': {}, 'names': {}, 'keep': 0,
              'branches': 0, 'mispredict': 0, 'efl': (0, 0, 0, 0)})
    return p


def note(p, lat, ch):
    """记下这一拍某条指令在哪一段（画时空图用）"""
    if lat is not None and lat['id'] <= p['keep']:
        p['log'].setdefault(lat['id'], {})[p['cycle']] = ch


def stage_wb(p):
    e = p['MEMWB']
    if e is None:
        return
    d = e['d']
    note(p, d, 'W')
    if d['dst'] and e['res'] is not None:
        p['r'][d['dst']] = wrap(e['res'])
    if e['flags'] is not None:
        p['f'] = e['flags']
    p['retired'] = p['retired'] + 1
    if d['op'] == 10 and d['rd'] == 0:
        p['halted'] = True


def dmem_read(p, a):
    return mem_load(p, a)


def dmem_write(p, a, v):
    mem_store(p, a, v)


def stage_mem(p):
    e = p['EXMEM']
    if e is None:
        return None
    note(p, e['d'], 'M')
    if e['d']['op'] == 3:
        e['res'] = dmem_read(p, e['addr'])
    elif e['d']['op'] == 4:
        dmem_write(p, e['addr'], e['sd'])
    return e


def operands(p, d):
    """没有旁路：用译码时从寄存器堆读出来的值"""
    return d['va'], d['vb']


def ex_flags(p, d):
    return p['f']


def bp_update(p, d, taken, target):
    pass                                  # 第 22 步才有分支预测


def stage_ex(p):
    d = p['IDEX']
    if d is None:
        return None, None
    note(p, d, 'X')
    a, b = operands(p, d)
    op, w, pc = d['op'], d['w'], d['pc']
    e = {'d': d, 'res': None, 'flags': None, 'addr': 0, 'sd': b}
    nxt = wrap(pc + 1)
    force = False
    if op == 0:
        e['res'], e['flags'] = ALU(d['fn'], a, b)
    elif op == 1:
        e['res'] = md_unit(d['fn'] & 3, a, b)
        e['flags'] = nz(e['res'])
    elif op == 2:
        e['res'], e['flags'] = ALU(0, a, wrap(sext(w, 6)))
    elif op in (3, 4):
        e['addr'] = wrap(a + sext(w, 6))
    elif op == 5:
        e['res'] = w & 255
    elif op == 6:
        e['res'] = (b & 255) | ((w & 255) << 8)
    elif op == 7:
        if cond_ok(ex_flags(p, d), d['rd']):
            nxt = wrap(pc + 1 + sext(w, 9))
    elif op == 8:
        e['res'] = wrap(pc + 1)
        nxt = wrap(pc + 1 + sext(w, 12))
    elif op == 9:
        nxt = a
    elif op == 10:
        k = d['rd']
        force = k in (1, 2, 5)            # 改了状态的指令：后面已经取进来的都作废，重新取
        if k == 1:
            p['ie'] = 1
        elif k == 2:
            p['ie'] = 0
        elif k == 3:
            nxt, p['ie'] = p['epc'], 1
            e['flags'] = p['efl']
        elif k == 4:
            e['res'] = p['epc']
        elif k == 5:
            p['epc'] = a
    elif op == 11:
        e['res'] = fp_unit(d['fn'] % 3, a, b)
    if op in (7, 8, 9):
        p['branches'] = p['branches'] + 1
        bp_update(p, d, nxt != wrap(pc + 1), nxt)
    if (op == 10 and d['rd'] == 0) or op > 11:
        return e, 'halt'
    if nxt != d['pred'] or force:
        if op in (7, 8, 9):
            p['mispredict'] = p['mispredict'] + 1
        return e, nxt
    return e, None


def hazard(p, d):
    """没有旁路：要读的寄存器，前面那两条（正在执行、正在访存）还没写回，就得等"""
    for o in (p['IDEX'], p['EXMEM'] and p['EXMEM']['d']):
        if o and o['dst'] and o['dst'] in d['src']:
            return True
    if d['rf'] and p['IDEX'] and p['IDEX']['wf']:
        return True                       # 要看标志，前一条刚好在改标志
    return False


def stage_id(p):
    f = p['IFID']
    if f is None:
        return None, False
    d = decode(f['w'], f['pc'])
    d['pred'], d['id'] = f['pred'], f['id']
    if hazard(p, d):
        note(p, d, 'd')                   # 小写：在这一段等着
        p['stall_data'] = p['stall_data'] + 1
        return None, True
    note(p, d, 'D')
    d['va'] = p['r'][d['ra']] if d['ra'] else 0
    d['vb'] = p['r'][d['rb']] if d['rb'] else 0
    return d, False


def predict(p, pc):
    return wrap(pc + 1)                   # 先不猜：总以为下一条就是挨着的那条


def stage_if(p, stall):
    if stall:
        return p['IFID']                  # 译码段在等：取指段也停住
    if p['stop_fetch']:
        return None
    pc = p['pc']
    p['seq'] = p['seq'] + 1
    f = {'w': p['mem'][pc], 'pc': pc, 'pred': predict(p, pc), 'id': p['seq']}
    if p['seq'] <= p['keep']:
        p['names'][p['seq']] = (pc, dis(f['w'], pc))
    note(p, f, 'F')
    p['pc'] = f['pred']
    return f


def pipe_cycle(p):
    p['cycle'] = p['cycle'] + 1
    for t in TICKERS:
        t(p)
    if p['freeze'] > 0:                   # 访存还没完：整条流水线冻住这一拍
        p['freeze'] = p['freeze'] - 1
        p['stall_mem'] = p['stall_mem'] + 1
        for lat in (p['IFID'], p['IDEX'], p['EXMEM'] and p['EXMEM']['d'], p['MEMWB'] and p['MEMWB']['d']):
            note(p, lat, '=')
        return
    stage_wb(p)                           # 先写回（前半拍写，后半拍读）
    memwb = stage_mem(p)
    exmem, redirect = stage_ex(p)
    idex, stall = stage_id(p)
    ifid = stage_if(p, stall)
    if redirect is not None:              # 猜错了，或者要停：后面取进来的两条作废
        for lat in (ifid, idex):
            if lat:
                p['flushed'] = p['flushed'] + 1
                note(p, lat, '×')
        ifid = idex = None
        if redirect == 'halt':
            p['stop_fetch'] = True
        else:
            p['pc'] = redirect
    p['MEMWB'], p['EXMEM'], p['IDEX'], p['IFID'] = memwb, exmem, idex, ifid


def pipe_run(prog, limit=300000, keep=0, maker=None):
    p = (maker or pipe_new)(prog)
    p['keep'] = keep
    while not p['halted'] and p['cycle'] < limit:
        pipe_cycle(p)
    return p


def show_pipe(p, n=12, cycles=30):
    """画时空图：一行一条指令，一列一拍。F 取指 D 译码 X 执行 M 访存 W 写回；d 在等，× 作废，= 冻住"""
    print('    指令' + ' ' * 14 + ''.join(str(c % 10) for c in range(1, cycles + 1)))
    for i in range(1, n + 1):
        if i not in p['names']:
            break
        pc, text = p['names'][i]
        row = ''.join(p['log'].get(i, {}).get(c, '.') for c in range(1, cycles + 1))
        print(f'{hx(pc)} {text:18} {row}')


def pipe_stats(p):
    return (f'{p["retired"]} 条 {p["cycle"]} 拍，CPI {p["cycle"] / max(1, p["retired"]):.2f}；'
            f'等数据 {p["stall_data"]} 拍，作废 {p["flushed"]} 条')


def demo():
    p = pipe_run(asm(P_SUM), keep=14)
    show_pipe(p, 14, 34)
    for name, src in PROGS:
        prog = asm(src)
        p = pipe_run(prog)
        ref = iss_run(new_cpu(prog))
        print(f'{name}：输出 {out_text(p)}；{pipe_stats(p)}' + ('' if compare(p, ref) else '  和标准答案不一样！'))

#>> 21
# ---------- 第 21 步 · 旁路：算出来就递过去，不等写回 ----------
FORWARD = True
hazard_plain = hazard                     # 留着第 20 步的版本，好比较
operands_plain = operands
ex_flags_plain = ex_flags


def hazard(p, d):
    """有了旁路，只剩“取数—使用”要等：上一条是 LW，这一条马上就要用它取出来的数"""
    if not FORWARD:
        return hazard_plain(p, d)
    o = p['IDEX']
    return bool(o and o['op'] == 3 and o['dst'] and o['dst'] in d['src'])


def forward(p, reg, v):
    e = p['EXMEM']                        # 前一条：刚算完，还在访存段
    if e and e['d']['dst'] == reg and e['d']['op'] != 3:
        p['fwd'] = p.get('fwd', 0) + 1
        return e['res']
    e = p['MEMWB']                        # 前两条：在写回段
    if e and e['d']['dst'] == reg:
        p['fwd'] = p.get('fwd', 0) + 1
        return e['res']
    return v


def operands(p, d):
    if not FORWARD:
        return operands_plain(p, d)
    a, b = d['va'], d['vb']
    if d['ra']:
        a = forward(p, d['ra'], a)
    if d['rb']:
        b = forward(p, d['rb'], b)
    return a, b


def ex_flags(p, d):
    if not FORWARD:
        return ex_flags_plain(p, d)
    for e in (p['EXMEM'], p['MEMWB']):
        if e and e['flags'] is not None:
            return e['flags']
    return p['f']


def demo():
    global FORWARD
    p = pipe_run(asm(P_SUM), keep=14)
    show_pipe(p, 14, 34)
    print('程序  没有旁路              有旁路')
    for name, src in PROGS:
        prog = asm(src)
        FORWARD = False
        a = pipe_run(prog)
        FORWARD = True
        b = pipe_run(prog)
        ok = compare(b, iss_run(new_cpu(prog)))
        print(f'{name}  {a["cycle"]:5} 拍 CPI {a["cycle"] / a["retired"]:.2f}  →  {b["cycle"]:5} 拍 CPI {b["cycle"] / b["retired"]:.2f}'
              f'（递了 {b.get("fwd", 0)} 次，取数—使用等了 {b["stall_data"]} 拍）' + ('' if ok else ' 不对！'))

#>> 22
# ---------- 第 22 步 · 分支预测：先猜，猜错了再说 ----------
BP = {'mode': '2bit', 'size': 16, 'btb': {}}


def predict(p, pc):
    """查分支目标缓冲（BTB）：这个地址以前跳过吗？计数器说“会跳”，就先去取目标那条"""
    if BP['mode'] == 'none':
        return wrap(pc + 1)
    e = BP['btb'].get(pc % BP['size'])
    if e and e['tag'] == pc and e['ctr'] >= 2:
        return e['target']
    return wrap(pc + 1)


def bp_update(p, d, taken, target):
    """执行段知道了真相：更新计数器。两位计数器 0 1 2 3，2 和 3 猜“跳”；一位的只有 0 和 3"""
    if BP['mode'] == 'none':
        return
    k = d['pc'] % BP['size']
    e = BP['btb'].get(k)
    if e is None or e['tag'] != d['pc']:
        e = {'tag': d['pc'], 'target': target, 'ctr': 2 if taken else 1}
        BP['btb'][k] = e
        return
    if BP['mode'] == '1bit':
        e['ctr'] = 3 if taken else 0
    elif taken:
        e['ctr'] = min(3, e['ctr'] + 1)
    else:
        e['ctr'] = max(0, e['ctr'] - 1)
    if taken:
        e['target'] = target


def demo():
    print('程序  预测方法    分支和跳转  猜错  准确率  拍数   CPI')
    for name, src in PROGS:
        prog = asm(src)
        for mode in ('none', '1bit', '2bit'):
            BP['mode'], BP['btb'] = mode, {}
            p = pipe_run(prog)
            ok = compare(p, iss_run(new_cpu(prog)))
            label = {'none': '总猜不跳', '1bit': '一位', '2bit': '两位计数器'}[mode]
            print(f'{name}  {label:6}  {p["branches"]:8}  {p["mispredict"]:5}  {1 - p["mispredict"] / max(1, p["branches"]):6.1%}  {p["cycle"]:5}  {p["cycle"] / p["retired"]:.2f}' + ('' if ok else ' 不对！'))
    BP['mode'], BP['btb'] = '2bit', {}

#>> 23
# ---------- 第 23 步 · 总线：内存、屏幕挂在同一组线上 ----------
DEVICES = []          # (起, 止, 名字, 读, 写)
BUS = {'tx': 0, 'busy': 0, 'taken': -1, 'hold': False}
SCREEN = [0] * 160
RESETS = []           # 每台设备“重新开机”的函数
MISS_CYCLES = 6       # 数据 Cache 没命中：在总线上读一整块（送地址 1 拍 + 4 个字 + 1 拍）
IO_CYCLES = 2         # 读写一次设备：一个总线周期


def attach(lo, hi, name, rd, wr):
    DEVICES.append((lo, hi, name, rd, wr))


def find_dev(a):
    for dev in DEVICES:
        if dev[0] <= a <= dev[1]:
            return dev
    return None


def bus_read(p, a):
    dev = find_dev(a)
    return dev[3](p, a - dev[0]) if dev else 0


def bus_write(p, a, v):
    dev = find_dev(a)
    if dev:
        dev[4](p, a - dev[0], wrap(v))
    elif a < 0xF000:
        p['mem'][a] = wrap(v)


def screen_rd(p, off):
    return SCREEN[off]


def screen_wr(p, off, v):
    SCREEN[off] = v & 255


def console_rd(p, off):
    return 0


def console_wr(p, off, v):
    p['out'].append(str(signed(v)) if off == 0 else chr(v & 255))


def no_rd(p, off):
    return 0


attach(0xF000, 0xF09F, '屏幕', screen_rd, screen_wr)
attach(0xFFF0, 0xFFF1, '控制台', console_rd, console_wr)


def bus_wait(p, n):
    """这一次访存要在总线上占 n 拍：流水线冻住 n 拍"""
    p['freeze'] = p['freeze'] + n
    BUS['busy'] = BUS['busy'] + n
    BUS['tx'] = BUS['tx'] + 1


def dmem_read(p, a):
    if a >= 0xF000:                       # 设备：不能进 Cache，每次都要上总线
        bus_wait(p, IO_CYCLES)
        return bus_read(p, a)
    wb = DC['wb']
    if not cache_access(DC, a):
        bus_wait(p, MISS_CYCLES + (DC['wb'] - wb) * DC['block'])
    return p['mem'][a]


def dmem_write(p, a, v):
    if a >= 0xF000:
        bus_wait(p, IO_CYCLES)
        bus_write(p, a, v)
        return
    wb = DC['wb']
    if not cache_access(DC, a, write=True):
        bus_wait(p, MISS_CYCLES + (DC['wb'] - wb) * DC['block'])
    p['mem'][a] = wrap(v)


def bus_reset():
    global DC
    DC = cache_new(32, 4, 2, 'D')         # 数据 Cache：32 行、每块 4 字、2 路、写回
    BUS.update({'tx': 0, 'busy': 0, 'taken': -1, 'hold': False})
    for i in range(160):
        SCREEN[i] = 0


RESETS.append(bus_reset)


def sys_new(prog):
    for f in RESETS:
        f()
    BP['btb'] = {}
    return pipe_new(prog)


def show_screen():
    print('+' + '-' * 16 + '+')
    for y in range(10):
        print('|' + ''.join(chr(c) if 32 <= c < 127 else ' ' for c in SCREEN[y * 16:y * 16 + 16]) + '|')
    print('+' + '-' * 16 + '+')


def daisy(reqs, chain):
    """链式查询：总线同意信号从离仲裁器最近的那个开始往下传，谁要用就截住"""
    for t, want in enumerate(reqs):
        got = next((m for m in chain if m in want), '—')
        print(f'  第 {t + 1} 拍  要用的：{"、".join(want) or "没有"}  →  给 {got}')


P_HELLO = '''
; 往屏幕上写一行字：屏幕从 F000 开始，一格一个字，一行 16 格
        SET r1, 0xF000+64+1     ; 第 4 行第 1 格
        SET r2, msg
loop:   LW r3, 0(r2)
        CMP r3, r0
        BEQ done                ; 读到 0：字写完了
        SW r3, 0(r1)
        ADDI r1, r1, 1
        ADDI r2, r2, 1
        B loop
done:   HALT
msg:    .str "HELLO, XIAOXIN"
'''


def demo():
    print('地址          设备')
    print('0000—EFFF     内存（数据走 Cache）')
    for lo, hi, name, rd, wr in DEVICES:
        print(f'{hx(lo)}—{hx(hi)}     {name}')
    p = pipe_run(asm(P_HELLO), maker=sys_new)
    show_screen()
    print(f'{pipe_stats(p)}；冻住 {p["stall_mem"]} 拍')
    print(f'总线：{BUS["tx"]} 次传输，占了 {BUS["busy"]} 拍；数据 Cache 命中率 {hit_rate(DC):.0%}')
    print('三个主设备都想用总线（链式查询，DMA 离仲裁器最近）：')
    daisy([['CPU'], ['CPU', 'DMA'], ['DMA', '显卡'], ['CPU', '显卡'], []], ['DMA', 'CPU', '显卡'])
    print('总线带宽：32 位宽、66 MHz、每 2 拍传一次 →', 32 // 8 * 66 // 2, 'MB/s')

#>> 24
# ---------- 第 24 步 · 键盘和程序查询：一遍一遍地问“好了没有” ----------
KB = {'queue': [], 'script': [], 'ie': 0}


def kb_rd(p, off):
    if off == 0:                          # 数据端口：取走一个字
        return KB['queue'].pop(0) if KB['queue'] else 0
    return (1 if KB['queue'] else 0) | (KB['ie'] << 1)    # 状态端口：第 0 位“有字了”


def kb_wr(p, off, v):
    if off == 1:
        KB['ie'] = (v >> 1) & 1            # 控制：第 1 位“有字就举手”


def on_key(p):
    pass                                  # 第 25 步：在这里举手（中断请求）


def kb_tick(p):
    while KB['script'] and KB['script'][0][0] <= p['cycle']:
        t, ch = KB['script'].pop(0)
        KB['queue'].append(ord(ch))
        on_key(p)


def kb_reset():
    KB.update({'queue': [], 'script': [], 'ie': 0})


def type_keys(text, start, gap):
    KB['script'] = [(start + i * gap, ch) for i, ch in enumerate(text)]


attach(0xFF00, 0xFF01, '键盘', kb_rd, kb_wr)
TICKERS.append(kb_tick)
RESETS.append(kb_reset)
stage_wb_plain = stage_wb


def stage_wb(p):
    e = p['MEMWB']
    if e is not None:                     # 顺便数一数：每个地址的指令做完了几次
        hits = p.setdefault('pc_hits', {})
        hits[e['d']['pc']] = hits.get(e['d']['pc'], 0) + 1
    stage_wb_plain(p)


P_ECHO = '''
; 程序查询：一直问键盘“好了没有”，好了就把字搬到屏幕上；收到 . 就停
        SET r1, 0xFF00          ; 键盘：FF00 数据，FF01 状态
        SET r2, 0xF000          ; 屏幕上的光标
        LLI r5, '.'
poll:   LW r3, 1(r1)            ; 读状态
        LLI r4, 1
        AND r3, r3, r4
        BEQ poll                ; 还没有字：再问一遍
        LW r3, 0(r1)            ; 取走这个字
        CMP r3, r5
        BEQ done
        SW r3, 0(r2)
        ADDI r2, r2, 1
        B poll
done:   HALT
'''


def demo():
    prog = asm(P_ECHO)
    p = sys_new(prog)
    type_keys('HI, XIAOXIN.', 100, 300)
    while not p['halted'] and p['cycle'] < 100000:
        pipe_cycle(p)
    show_screen()
    lo, hi = prog['labels']['poll'], prog['labels']['poll'] + 3
    spin = sum(v for a, v in p['pc_hits'].items() if lo <= a <= hi)
    print(f'{pipe_stats(p)}')
    print(f'做完的 {p["retired"]} 条指令里，有 {spin} 条是在问“好了没有”（{spin / p["retired"]:.0%}）')
    print('408 的算法：主频 50 MHz，查询一次 100 拍，每秒查 1000 次 → 占', f'{100 * 1000 / 50e6:.1%}', '的时间')

#>> 25
# ---------- 第 25 步 · 中断：设备举手，CPU 放下手里的活 ----------
INT = {'pending': 0, 'mask': 0, 'taken': 0, 'by': {}, 'lat': [], 'req': {}}
TM = {'period': 0, 'count': 0}
stage_if_plain = stage_if


def raise_irq(p, n):
    """第 n 号中断请求。号越小越优先：0 定时器、1 键盘、2 DMA"""
    if not (INT['pending'] >> n) & 1:
        INT['req'][n] = p['cycle']
    INT['pending'] = INT['pending'] | (1 << n)


def on_key(p):
    if KB['ie']:
        raise_irq(p, 1)


def tm_rd(p, off):
    return TM['count'] & MASK


def tm_wr(p, off, v):
    if off == 0:
        TM['period'] = v                  # 每隔几拍举一次手；0 是关掉


def tm_tick(p):
    if TM['period']:
        TM['count'] = TM['count'] + 1
        if TM['count'] % TM['period'] == 0:
            raise_irq(p, 0)


def mask_rd(p, off):
    return INT['mask']


def mask_wr(p, off, v):
    INT['mask'] = v                       # 屏蔽字：第 n 位是 1，第 n 号中断先不理


def int_reset():
    INT.update({'pending': 0, 'mask': 0, 'taken': 0, 'by': {}, 'lat': [], 'req': {}})
    TM.update({'period': 0, 'count': 0})


attach(0xFF10, 0xFF11, '定时器', tm_rd, tm_wr)
attach(0xFF30, 0xFF30, '屏蔽字', mask_rd, mask_wr)
TICKERS.append(tm_tick)
RESETS.append(int_reset)


def stage_if(p, stall):
    if stall:
        return p['IFID']
    want = INT['pending'] & ~INT['mask'] & 0xFF
    if p['ie'] and want and not p['stop_fetch']:
        if p['IFID'] or p['IDEX'] or p['EXMEM']:
            return None                   # 先不取新的，等流水线里的做完（排空），断点才准
        n = (want & -want).bit_length() - 1        # 最优先的那一个
        INT['pending'] = INT['pending'] & ~(1 << n)
        p['epc'], p['efl'], p['ie'] = p['pc'], p['f'], 0      # 中断隐指令：存断点、存标志、关中断
        p['pc'] = p['mem'][8 + n]                             # 查中断向量表：服务程序在哪儿
        INT['taken'] = INT['taken'] + 1
        INT['by'][n] = INT['by'].get(n, 0) + 1
        INT['lat'].append(p['cycle'] - INT['req'][n])
    return stage_if_plain(p, stall)


P_INT = '''
        B start
        .org 8
        .word t_isr, k_isr      ; 中断向量表：第 0 号定时器，第 1 号键盘
start:  SET r6, 0xE000
        SET r1, 0xFF10
        LLI r2, 200
        SW r2, 0(r1)            ; 定时器：每 200 拍举一次手
        SET r1, 0xFF01
        LLI r2, 2
        SW r2, 0(r1)            ; 键盘：有字就举手
        EI                      ; 开中断
        LLI r3, 0
main:   ADDI r3, r3, 1          ; 主程序：一直数数
        SET r1, ticks
        LW r2, 0(r1)
        LLI r4, 20
        CMP r2, r4
        BLT main                ; 定时器响满 20 次就停
        SET r1, 0xFFF0
        SW r3, 0(r1)            ; 打印主程序数到了几
        HALT
t_isr:  PUSH r1                 ; 保护现场
        PUSH r2
        SET r1, ticks
        LW r2, 0(r1)
        ADDI r2, r2, 1
        SW r2, 0(r1)
        POP r2                  ; 恢复现场
        POP r1
        IRET                    ; 回到断点，标志和中断开关一起还原
k_isr:  PUSH r1
        PUSH r2
        PUSH r3
        SET r1, 0xFF00
        LW r2, 0(r1)            ; 取走按键
        SET r1, cursor
        LW r3, 0(r1)
        SW r2, 0(r3)            ; 写到屏幕光标处
        ADDI r3, r3, 1
        SW r3, 0(r1)
        POP r3
        POP r2
        POP r1
        IRET
ticks:  .word 0
cursor: .word 0xF000
'''


def demo():
    p = sys_new(asm(P_INT))
    type_keys('XIAOXIN', 500, 450)
    while not p['halted'] and p['cycle'] < 100000:
        pipe_cycle(p)
    show_screen()
    print(f'输出 {out_text(p)}（主程序被打断了很多次，还是数对了自己的数）；{pipe_stats(p)}')
    names = {0: '定时器', 1: '键盘'}
    print('中断：' + '，'.join(f'{names[n]} {k} 次' for n, k in sorted(INT['by'].items())) +
          f'；从举手到进服务程序，平均 {sum(INT["lat"]) / len(INT["lat"]):.1f} 拍，最慢 {max(INT["lat"])} 拍')

#>> 26
# ---------- 第 26 步 · DMA：搬一大块，不劳 CPU 动手 ----------
DMA = {'src': 0, 'dst': 0, 'count': 0, 'busy': False, 'done': 0, 'burst': 0, 'irq': 0,
       'pos': 0, 'next': 0, 'stolen': 0, 'words': 0, 'start': 0, 'end': 0}
DISK_LAT = 40         # 磁盘先要寻道、等它转过来：40 拍以后才出第一个字
DISK_WORD = 3         # 以后每 3 拍出一个字


def dma_rd(p, off):
    if off == 3:
        return (8 if DMA['busy'] else 0) | (16 if DMA['done'] else 0)
    return [DMA['src'], DMA['dst'], DMA['count']][off]


def dma_wr(p, off, v):
    if off < 3:
        DMA[['src', 'dst', 'count'][off]] = v
    elif v & 1:                           # 控制：第 0 位开始、第 1 位成组、第 2 位传完举手
        DMA.update({'busy': True, 'done': 0, 'pos': 0, 'burst': (v >> 1) & 1, 'irq': (v >> 2) & 1,
                    'next': p['cycle'] + DISK_LAT, 'start': p['cycle']})


def dma_tick(p):
    if not DMA['busy'] or p['cycle'] < DMA['next']:
        return
    if DMA['burst']:
        BUS['hold'] = True                # 成组传送：总线一直占着，直到传完
    BUS['taken'] = p['cycle']             # 周期挪用：这一拍总线归 DMA
    a = wrap(DMA['dst'] + DMA['pos'])
    bus_write(p, a, DISK_IMG[DMA['src']][DMA['pos']])
    if a < 0xF000:
        cache_drop(DC, a)                 # 内存被改了：Cache 里的旧副本要作废
    DMA['pos'] = DMA['pos'] + 1
    DMA['words'] = DMA['words'] + 1
    DMA['next'] = p['cycle'] + DISK_WORD
    if DMA['pos'] >= DMA['count']:
        DMA.update({'busy': False, 'done': 1, 'end': p['cycle']})
        BUS['hold'] = False
        if DMA['irq']:
            raise_irq(p, 2)


def cache_drop(c, addr):
    tag, idx, off = split(c, addr)
    for w in range(c['ways']):
        if c['v'][idx][w] and c['t'][idx][w] == tag:
            c['v'][idx][w] = 0


def bus_wait(p, n):
    """CPU 要用总线 n 拍。DMA 成组传送时要等它传完；周期挪用时，撞上 DMA 的那几拍要让出来"""
    extra = 0
    if DMA['busy'] and BUS['hold']:
        extra = (DMA['count'] - DMA['pos']) * DISK_WORD
    elif DMA['busy']:
        t = DMA['next']
        while t < p['cycle'] + n + extra:
            if t >= p['cycle']:
                extra = extra + 1
            t = t + DISK_WORD
    DMA['stolen'] = DMA['stolen'] + extra
    p['freeze'] = p['freeze'] + n + extra
    BUS['busy'] = BUS['busy'] + n
    BUS['tx'] = BUS['tx'] + 1


def dma_reset():
    DMA.update({'busy': False, 'done': 0, 'pos': 0, 'stolen': 0, 'words': 0, 'count': 0})


attach(0xFF20, 0xFF23, 'DMA', dma_rd, dma_wr)
TICKERS.append(dma_tick)
RESETS.append(dma_reset)

P_DMA = '''
        B start
        .org 8
        .word 0, 0, d_isr       ; 第 2 号中断：DMA 传完了
start:  SET r6, 0xE000
        SET r1, 0xFF20
        SW r0, 0(r1)            ; 源：磁盘第 0 块
        SET r2, 0xF000
        SW r2, 1(r1)            ; 目的：屏幕
        LLI r2, 160
        SW r2, 2(r1)            ; 一共 160 个字
        LLI r2, MODE
        SW r2, 3(r1)            ; 开始！
        EI
        LLI r3, 0               ; 一边传，一边把 4000 开始的数一个个加起来
        SET r5, 0x4000
work:   LW r4, 0(r5)
        ADD r3, r3, r4
        ADDI r5, r5, 1
        SET r1, done
        LW r2, 0(r1)
        CMP r2, r0
        BEQ work
        SET r1, 0x4000
        SUB r5, r5, r1
        SET r1, 0xFFF0
        SW r5, 0(r1)            ; 传完的时候，主程序读了几个数
        HALT
d_isr:  PUSH r1
        PUSH r2
        SET r1, done
        LLI r2, 1
        SW r2, 0(r1)
        POP r2
        POP r1
        IRET
done:   .word 0
'''


def demo():
    print('方式          传完用了  主程序读了  CPU 被耽误  一共')
    for mode, name in [(5, '周期挪用'), (7, '成组传送')]:
        p = sys_new(asm(P_DMA.replace('MODE', str(mode))))
        while not p['halted'] and p['cycle'] < 100000:
            pipe_cycle(p)
        print(f'{name}      {DMA["end"] - DMA["start"]:5} 拍  {out_text(p):>6} 个   {DMA["stolen"]:5} 拍   {p["cycle"]} 拍')
    show_screen()
    print(f'DMA 一共搬了 {DMA["words"]} 个字，CPU 一条搬运指令也没执行；传完以后举手（第 2 号中断）{INT["by"].get(2, 0)} 次')

#>> 27
# ---------- 第 27 步 · 两个核：Cache 一致性（MESI） ----------
BUSM = {}


def mesi_new(n=2, lines=8, block=4):
    BUSM.clear()
    BUSM.update({'BusRd': 0, 'BusRdX': 0, 'BusUpgr': 0, '写回': 0, '作废': 0})
    return [{'st': ['I'] * lines, 'tag': [0] * lines, 'lines': lines, 'block': block, 'hit': 0, 'miss': 0}
            for k in range(n)]


def where(c, addr):
    blk = addr // c['block']
    return blk % c['lines'], blk // c['lines']


def mesi_access(cs, me, addr, write):
    """一个核访问一次。M 改过（独占），E 独占没改，S 大家都有，I 没有/作废"""
    c = cs[me]
    idx, tag = where(c, addr)
    if c['tag'][idx] != tag and c['st'][idx] != 'I':          # 这一行住着别的块：先请出去
        if c['st'][idx] == 'M':
            BUSM['写回'] = BUSM['写回'] + 1
        c['st'][idx] = 'I'
    st = c['st'][idx]
    others = [o for k, o in enumerate(cs) if k != me and o['tag'][idx] == tag and o['st'][idx] != 'I']
    if not write:
        if st != 'I':
            c['hit'] = c['hit'] + 1
            return
        c['miss'] = c['miss'] + 1
        BUSM['BusRd'] = BUSM['BusRd'] + 1                   # 总线上喊：“我要读这一块”
        for o in others:
            if o['st'][idx] == 'M':
                BUSM['写回'] = BUSM['写回'] + 1              # 改过的那家先把它写回去
            o['st'][idx] = 'S'
        c['tag'][idx], c['st'][idx] = tag, 'S' if others else 'E'
        return
    if st in ('M', 'E'):
        c['hit'] = c['hit'] + 1
        c['st'][idx] = 'M'                                   # E 变 M：不用告诉别人
        return
    if st == 'S':
        c['hit'] = c['hit'] + 1
        BUSM['BusUpgr'] = BUSM['BusUpgr'] + 1               # “我要改了，你们手里的作废”
    else:
        c['miss'] = c['miss'] + 1
        BUSM['BusRdX'] = BUSM['BusRdX'] + 1                 # “我要读来改”
    for o in others:
        if o['st'][idx] == 'M':
            BUSM['写回'] = BUSM['写回'] + 1
        o['st'][idx] = 'I'
        BUSM['作废'] = BUSM['作废'] + 1
    c['tag'][idx], c['st'][idx] = tag, 'M'


def two_cores(src0, src1, steps=20000):
    mem = [0] * 65536
    cs = mesi_new()
    cores = []
    for k, src in enumerate((src0, src1)):
        cpu = new_cpu(asm(src), mem)
        cpu['name'] = '核%d' % k

        def ld(cpu, a, k=k):
            if a < 0xF000:
                mesi_access(cs, k, a, False)
            return cpu['mem'][a]

        def st(cpu, a, v, k=k):
            if a >= 0xF000:
                cpu['out'].append(str(signed(v)))
                return
            mesi_access(cs, k, a, True)
            cpu['mem'][a] = wrap(v)
        cpu['load'], cpu['store'] = ld, st
        cores.append(cpu)
    while any(c['run'] for c in cores) and steps > 0:
        for c in cores:                   # 两个核轮流各走一条
            if c['run']:
                iss_step(c)
        steps = steps - 1
    return cores, cs


P_PROD = '''
; 核 0：先把 8 个数写进 3000，再把 3100 的“好了”标志改成 1
        SET r1, 0x3000
        LLI r2, 8
        LLI r3, 1
fill:   SW r3, 0(r1)
        ADDI r1, r1, 1
        ADDI r3, r3, 1
        ADDI r2, r2, -1
        BNE fill
        SET r1, 0x3100
        LLI r2, 1
        SW r2, 0(r1)
        HALT
'''
P_CONS = '''
        .org 0x1000
; 核 1：一直看着标志，变成 1 了才去把那 8 个数加起来
start:  SET r1, 0x3100
spin:   LW r2, 0(r1)
        CMP r2, r0
        BEQ spin
        SET r1, 0x3000
        LLI r2, 8
        LLI r3, 0
sum:    LW r4, 0(r1)
        ADD r3, r3, r4
        ADDI r1, r1, 1
        ADDI r2, r2, -1
        BNE sum
        SET r1, 0xFFF0
        SW r3, 0(r1)
        HALT
'''


def counter(org, addr):
    return f'''
        .org {org}
start:  SET r1, {addr}
        LLI r2, 30
again:  LW r3, 0(r1)
        ADDI r3, r3, 1
        SW r3, 0(r1)
        ADDI r2, r2, -1
        BNE again
        HALT
'''


def demo():
    cores, cs = two_cores(P_PROD, P_CONS)
    print('生产者和消费者：核 1 输出', out_text(cores[1]))
    print(f'  核 0 命中 {cs[0]["hit"]} 缺失 {cs[0]["miss"]}；核 1 命中 {cs[1]["hit"]} 缺失 {cs[1]["miss"]}')
    print('  总线上的消息：', BUSM)
    for a, b, name in [(0x3200, 0x3201, '两个计数器挨着（同一块）'), (0x3200, 0x3210, '两个计数器隔开（不同块）')]:
        cores, cs = two_cores(counter(0, a), counter(0x1000, b))
        mem = cores[0]['mem']
        print(f'{name}：结果 {mem[a]} 和 {mem[b]}；作废 {BUSM["作废"]} 次，总线消息 {BUSM["BusRd"] + BUSM["BusRdX"] + BUSM["BusUpgr"]} 条')

#>> 28
# ---------- 第 28 步 · 方格岛跑在小芯上 ----------
P_ISLAND = '''
; 方格岛 · 小芯版。磁盘第 0 块是地图；w a s d 走，碰到石头和树就挖；q 结束。团团每过一会儿朝你走一步。
        B start
        .org 8
        .word t_isr, k_isr, d_isr       ; 中断向量：0 定时器 1 键盘 2 DMA
start:  SET r6, 0xE000
        SET r1, 0xFF20                  ; 1. 让 DMA 把地图从磁盘搬到 MAP（2000）
        SW r0, 0(r1)
        SET r2, 0x2000
        SW r2, 1(r1)
        LLI r2, 160
        SW r2, 2(r1)
        LLI r2, 5                       ; 开始 + 传完举手（周期挪用）
        SW r2, 3(r1)
        SET r1, 0xFF01                  ; 2. 键盘有字就举手
        LLI r2, 2
        SW r2, 0(r1)
        SET r1, 0xFF10                  ; 3. 定时器：团团走一步的节奏
        SET r2, 3000
        SW r2, 0(r1)
        EI
wait_d: SET r1, v_done                  ; 等地图搬完
        LW r2, 0(r1)
        CMP r2, r0
        BEQ wait_d
loop:   CALL draw
idle:   SET r1, over
        LW r2, 0(r1)
        CMP r2, r0
        BNE quit
        SET r1, tick
        LW r2, 0(r1)
        CMP r2, r0
        BEQ k_chk
        SW r0, 0(r1)                    ; 定时器响过：团团走一步
        CALL chase
        B check
k_chk:  SET r1, key
        LW r2, 0(r1)
        CMP r2, r0
        BEQ idle
        SW r0, 0(r1)                    ; 有按键
        LLI r3, 'q'
        CMP r2, r3
        BEQ quit
        CALL walk
check:  SET r1, px                      ; 团团和你在同一格吗？
        LW r2, 0(r1)
        LW r3, 2(r1)
        CMP r2, r3
        BNE loop
        LW r2, 1(r1)
        LW r3, 3(r1)
        CMP r2, r3
        BNE loop
        LLI r2, 1
        SET r1, over
        SW r2, 0(r1)
        B loop
quit:   SET r1, bag
        LW r2, 0(r1)
        SET r3, 0xFFF0
        SW r2, 0(r3)                    ; 打印：挖到几样
        LW r2, 4(r1)                    ; bag 后面第 4 格是 over
        SW r2, 0(r3)                    ; 打印：被追上了没有
        HALT

; walk：r2 是按键。新位置 (r3, r4)；水走不过去，石头和树挖掉，草和沙走过去
walk:   SET r1, px
        LW r3, 0(r1)
        LW r4, 1(r1)
        LLI r5, 'w'
        CMP r2, r5
        BNE w1
        ADDI r4, r4, -1
w1:     LLI r5, 's'
        CMP r2, r5
        BNE w2
        ADDI r4, r4, 1
w2:     LLI r5, 'a'
        CMP r2, r5
        BNE w3
        ADDI r3, r3, -1
w3:     LLI r5, 'd'
        CMP r2, r5
        BNE w4
        ADDI r3, r3, 1
w4:     LLI r5, 4
        SHL r5, r4, r5                  ; y × 16
        ADD r5, r5, r3                  ; + x
        LHI r5, 0x20                    ; + 2000（它小于 256，高 8 位换成 20 就行）
        LW r2, 0(r5)                    ; 那一格是什么
        LLI r1, '~'
        CMP r2, r1
        BEQ w_end
        LLI r1, '#'
        CMP r2, r1
        BEQ dig
        LLI r1, 'T'
        CMP r2, r1
        BEQ dig
        SET r1, px
        SW r3, 0(r1)
        SW r4, 1(r1)
        B w_end
dig:    LLI r1, '.'
        SW r1, 0(r5)                    ; 挖掉，变成草
        SET r1, bag
        LW r2, 0(r1)
        ADDI r2, r2, 1
        SW r2, 0(r1)
w_end:  RET

; open：(r2, r5) 那一格能不能走（草或沙）→ r3 = 1 或 0
open:   LLI r4, 4
        SHL r4, r5, r4
        ADD r4, r4, r2
        LHI r4, 0x20
        LW r4, 0(r4)
        LLI r3, '.'
        CMP r4, r3
        BEQ op_y
        LLI r3, ':'
        CMP r4, r3
        BEQ op_y
        LLI r3, 0
        RET
op_y:   LLI r3, 1
        RET

; chase：团团先试着横着靠近你，走不通再试竖着
chase:  PUSH r7
        SET r1, px
        LW r3, 0(r1)
        LW r2, 2(r1)
        LW r5, 3(r1)
        CMP r2, r3
        BEQ c_y
        BLT c_r
        ADDI r2, r2, -1
        B c_tx
c_r:    ADDI r2, r2, 1
c_tx:   CALL open
        CMP r3, r0
        BEQ c_y
        SW r2, 2(r1)
        B c_end
c_y:    LW r2, 2(r1)
        LW r4, 1(r1)
        LW r5, 3(r1)
        CMP r5, r4
        BEQ c_end
        BLT c_d
        ADDI r5, r5, -1
        B c_ty
c_d:    ADDI r5, r5, 1
c_ty:   CALL open
        CMP r3, r0
        BEQ c_end
        SW r5, 3(r1)
c_end:  POP r7
        RET

; draw：把地图抄到屏幕上，再画上你（@）和团团（o）
draw:   SET r1, 0x2000
        SET r2, 0xF000
        LLI r3, 160
d_loop: LW r4, 0(r1)
        SW r4, 0(r2)
        ADDI r1, r1, 1
        ADDI r2, r2, 1
        ADDI r3, r3, -1
        BNE d_loop
        SET r1, px
        LW r2, 0(r1)
        LW r3, 1(r1)
        LLI r4, 4
        SHL r3, r3, r4
        ADD r3, r3, r2
        LHI r3, 0xF0
        LLI r4, '@'
        SW r4, 0(r3)
        LW r2, 2(r1)
        LW r3, 3(r1)
        LLI r4, 4
        SHL r3, r3, r4
        ADD r3, r3, r2
        LHI r3, 0xF0
        LLI r4, 'o'
        SW r4, 0(r3)
        RET

t_isr:  PUSH r1
        PUSH r2
        SET r1, tick
        LLI r2, 1
        SW r2, 0(r1)
        POP r2
        POP r1
        IRET
k_isr:  PUSH r1
        PUSH r2
        SET r1, 0xFF00
        LW r2, 0(r1)
        SET r1, key
        SW r2, 0(r1)
        POP r2
        POP r1
        IRET
d_isr:  PUSH r1
        PUSH r2
        SET r1, v_done
        LLI r2, 1
        SW r2, 0(r1)
        POP r2
        POP r1
        IRET
px:     .word 7, 3, 13, 6               ; 你的 x、y，团团的 x、y
bag:    .word 0
key:    .word 0
tick:   .word 0
v_done: .word 0
over:   .word 0
'''
SCRIPT = 'aaaaassaddddq'


def report(p):
    out = out_text(p).split()
    if len(out) == 2:
        print('挖到', out[0], '样；', '被团团追上了！' if out[1] == '1' else '团团没追上你。')
    print(f'{pipe_stats(p)}；冻住 {p["stall_mem"]} 拍')
    print(f'数据 Cache 命中率 {hit_rate(DC):.1%}；分支预测准确率 {1 - p["mispredict"] / max(1, p["branches"]):.1%}')
    names = {0: '定时器', 1: '键盘', 2: 'DMA'}
    print('中断：' + '，'.join(f'{names[n]} {k} 次' for n, k in sorted(INT['by'].items())) +
          f'；DMA 搬了 {DMA["words"]} 个字，耽误 CPU {DMA["stolen"]} 拍；总线传输 {BUS["tx"]} 次')


def play():
    p = sys_new(asm(P_ISLAND))
    for k in range(3000):
        pipe_cycle(p)
    while not p['halted']:
        show_screen()
        try:
            cmd = input('w a s d 走，q 结束 > ').strip()
        except EOFError:
            cmd = 'q'
        for ch in (cmd or ' ')[:4]:
            KB['script'].append((p['cycle'] + 1, ch))
            for k in range(2500):
                if p['halted']:
                    break
                pipe_cycle(p)
    show_screen()
    report(p)


def demo():
    if input('自己玩吗？(y/n) ').strip() == 'y':
        play()
        return
    p = sys_new(asm(P_ISLAND))
    type_keys(SCRIPT, 3000, 4000)
    while not p['halted'] and p['cycle'] < 200000:
        pipe_cycle(p)
    print('按键：', ' '.join(SCRIPT))
    show_screen()
    report(p)
#>> 0
if __name__ == '__main__':
    demo()
