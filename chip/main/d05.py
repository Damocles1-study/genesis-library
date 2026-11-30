# 第 5 步新写的代码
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
