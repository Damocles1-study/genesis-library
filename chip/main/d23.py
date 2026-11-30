# 第 23 步新写的代码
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
