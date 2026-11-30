# 第 4 步新写的代码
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
