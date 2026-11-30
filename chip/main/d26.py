# 第 26 步新写的代码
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
