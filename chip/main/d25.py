# 第 25 步新写的代码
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
