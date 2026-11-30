# 第 9 步新写的代码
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
