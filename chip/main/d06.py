# 第 6 步新写的代码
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
