# 第 1 步（共 28 步）的完整代码：包含第 0—1 步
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

if __name__ == '__main__':
    demo()
