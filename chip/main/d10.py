# 第 10 步新写的代码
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
