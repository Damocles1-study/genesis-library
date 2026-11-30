# 第 28 步新写的代码
# ---------- 第 28 步 · 方格岛跑在小芯上 ----------
P_ISLAND = '''
; 方格岛 · 小芯版。磁盘第 0 块是地图；w a s d 走，碰到石头和树就挖；q 结束。团团每过一会儿朝你走一步。
        B start
        .org 8
        .word t_isr, k_isr, d_isr       ; 中断向量：0 定时器 1 键盘 2 DMA
start:  SET r6, 0xE000
        SET r1, 0xFF20                  ; 1. 让 DMA 把地图从磁盘搬到 MAP（2000）
        SW r0, 0(r1)
        SET r2, 0x2000
        SW r2, 1(r1)
        LLI r2, 160
        SW r2, 2(r1)
        LLI r2, 5                       ; 开始 + 传完举手（周期挪用）
        SW r2, 3(r1)
        SET r1, 0xFF01                  ; 2. 键盘有字就举手
        LLI r2, 2
        SW r2, 0(r1)
        SET r1, 0xFF10                  ; 3. 定时器：团团走一步的节奏
        SET r2, 3000
        SW r2, 0(r1)
        EI
wait_d: SET r1, v_done                  ; 等地图搬完
        LW r2, 0(r1)
        CMP r2, r0
        BEQ wait_d
loop:   CALL draw
idle:   SET r1, over
        LW r2, 0(r1)
        CMP r2, r0
        BNE quit
        SET r1, tick
        LW r2, 0(r1)
        CMP r2, r0
        BEQ k_chk
        SW r0, 0(r1)                    ; 定时器响过：团团走一步
        CALL chase
        B check
k_chk:  SET r1, key
        LW r2, 0(r1)
        CMP r2, r0
        BEQ idle
        SW r0, 0(r1)                    ; 有按键
        LLI r3, 'q'
        CMP r2, r3
        BEQ quit
        CALL walk
check:  SET r1, px                      ; 团团和你在同一格吗？
        LW r2, 0(r1)
        LW r3, 2(r1)
        CMP r2, r3
        BNE loop
        LW r2, 1(r1)
        LW r3, 3(r1)
        CMP r2, r3
        BNE loop
        LLI r2, 1
        SET r1, over
        SW r2, 0(r1)
        B loop
quit:   SET r1, bag
        LW r2, 0(r1)
        SET r3, 0xFFF0
        SW r2, 0(r3)                    ; 打印：挖到几样
        LW r2, 4(r1)                    ; bag 后面第 4 格是 over
        SW r2, 0(r3)                    ; 打印：被追上了没有
        HALT

; walk：r2 是按键。新位置 (r3, r4)；水走不过去，石头和树挖掉，草和沙走过去
walk:   SET r1, px
        LW r3, 0(r1)
        LW r4, 1(r1)
        LLI r5, 'w'
        CMP r2, r5
        BNE w1
        ADDI r4, r4, -1
w1:     LLI r5, 's'
        CMP r2, r5
        BNE w2
        ADDI r4, r4, 1
w2:     LLI r5, 'a'
        CMP r2, r5
        BNE w3
        ADDI r3, r3, -1
w3:     LLI r5, 'd'
        CMP r2, r5
        BNE w4
        ADDI r3, r3, 1
w4:     LLI r5, 4
        SHL r5, r4, r5                  ; y × 16
        ADD r5, r5, r3                  ; + x
        LHI r5, 0x20                    ; + 2000（它小于 256，高 8 位换成 20 就行）
        LW r2, 0(r5)                    ; 那一格是什么
        LLI r1, '~'
        CMP r2, r1
        BEQ w_end
        LLI r1, '#'
        CMP r2, r1
        BEQ dig
        LLI r1, 'T'
        CMP r2, r1
        BEQ dig
        SET r1, px
        SW r3, 0(r1)
        SW r4, 1(r1)
        B w_end
dig:    LLI r1, '.'
        SW r1, 0(r5)                    ; 挖掉，变成草
        SET r1, bag
        LW r2, 0(r1)
        ADDI r2, r2, 1
        SW r2, 0(r1)
w_end:  RET

; open：(r2, r5) 那一格能不能走（草或沙）→ r3 = 1 或 0
open:   LLI r4, 4
        SHL r4, r5, r4
        ADD r4, r4, r2
        LHI r4, 0x20
        LW r4, 0(r4)
        LLI r3, '.'
        CMP r4, r3
        BEQ op_y
        LLI r3, ':'
        CMP r4, r3
        BEQ op_y
        LLI r3, 0
        RET
op_y:   LLI r3, 1
        RET

; chase：团团先试着横着靠近你，走不通再试竖着
chase:  PUSH r7
        SET r1, px
        LW r3, 0(r1)
        LW r2, 2(r1)
        LW r5, 3(r1)
        CMP r2, r3
        BEQ c_y
        BLT c_r
        ADDI r2, r2, -1
        B c_tx
c_r:    ADDI r2, r2, 1
c_tx:   CALL open
        CMP r3, r0
        BEQ c_y
        SW r2, 2(r1)
        B c_end
c_y:    LW r2, 2(r1)
        LW r4, 1(r1)
        LW r5, 3(r1)
        CMP r5, r4
        BEQ c_end
        BLT c_d
        ADDI r5, r5, -1
        B c_ty
c_d:    ADDI r5, r5, 1
c_ty:   CALL open
        CMP r3, r0
        BEQ c_end
        SW r5, 3(r1)
c_end:  POP r7
        RET

; draw：把地图抄到屏幕上，再画上你（@）和团团（o）
draw:   SET r1, 0x2000
        SET r2, 0xF000
        LLI r3, 160
d_loop: LW r4, 0(r1)
        SW r4, 0(r2)
        ADDI r1, r1, 1
        ADDI r2, r2, 1
        ADDI r3, r3, -1
        BNE d_loop
        SET r1, px
        LW r2, 0(r1)
        LW r3, 1(r1)
        LLI r4, 4
        SHL r3, r3, r4
        ADD r3, r3, r2
        LHI r3, 0xF0
        LLI r4, '@'
        SW r4, 0(r3)
        LW r2, 2(r1)
        LW r3, 3(r1)
        LLI r4, 4
        SHL r3, r3, r4
        ADD r3, r3, r2
        LHI r3, 0xF0
        LLI r4, 'o'
        SW r4, 0(r3)
        RET

t_isr:  PUSH r1
        PUSH r2
        SET r1, tick
        LLI r2, 1
        SW r2, 0(r1)
        POP r2
        POP r1
        IRET
k_isr:  PUSH r1
        PUSH r2
        SET r1, 0xFF00
        LW r2, 0(r1)
        SET r1, key
        SW r2, 0(r1)
        POP r2
        POP r1
        IRET
d_isr:  PUSH r1
        PUSH r2
        SET r1, v_done
        LLI r2, 1
        SW r2, 0(r1)
        POP r2
        POP r1
        IRET
px:     .word 7, 3, 13, 6               ; 你的 x、y，团团的 x、y
bag:    .word 0
key:    .word 0
tick:   .word 0
v_done: .word 0
over:   .word 0
'''
SCRIPT = 'aaaaassaddddq'


def report(p):
    out = out_text(p).split()
    if len(out) == 2:
        print('挖到', out[0], '样；', '被团团追上了！' if out[1] == '1' else '团团没追上你。')
    print(f'{pipe_stats(p)}；冻住 {p["stall_mem"]} 拍')
    print(f'数据 Cache 命中率 {hit_rate(DC):.1%}；分支预测准确率 {1 - p["mispredict"] / max(1, p["branches"]):.1%}')
    names = {0: '定时器', 1: '键盘', 2: 'DMA'}
    print('中断：' + '，'.join(f'{names[n]} {k} 次' for n, k in sorted(INT['by'].items())) +
          f'；DMA 搬了 {DMA["words"]} 个字，耽误 CPU {DMA["stolen"]} 拍；总线传输 {BUS["tx"]} 次')


def play():
    p = sys_new(asm(P_ISLAND))
    for k in range(3000):
        pipe_cycle(p)
    while not p['halted']:
        show_screen()
        try:
            cmd = input('w a s d 走，q 结束 > ').strip()
        except EOFError:
            cmd = 'q'
        for ch in (cmd or ' ')[:4]:
            KB['script'].append((p['cycle'] + 1, ch))
            for k in range(2500):
                if p['halted']:
                    break
                pipe_cycle(p)
    show_screen()
    report(p)


def demo():
    if input('自己玩吗？(y/n) ').strip() == 'y':
        play()
        return
    p = sys_new(asm(P_ISLAND))
    type_keys(SCRIPT, 3000, 4000)
    while not p['halted'] and p['cycle'] < 200000:
        pipe_cycle(p)
    print('按键：', ' '.join(SCRIPT))
    show_screen()
    report(p)
