# 第 7 步新写的代码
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
