# 第 9 步新写的代码
# ---------- 第 9 步 · 共享内存和竞态 ----------
# 内核留出一页（物理地址 0E00—0EFF）给大家共用：每个进程的地址 D000—D0FF 都翻译到这一页。
# 两个进程同时给 D000 那个数加一，加着加着就丢了。
SHM_VA, SHM_PA, SHM_SIZE = 0xD000, 0x0E00, 0x100


def xlate(va, kind):
    if CPU['mode'] == 'kernel':
        return va
    if SHM_VA <= va < SHM_VA + SHM_SIZE:          # 共享的那一页：谁来都翻译到同一个地方
        return SHM_PA + va - SHM_VA
    mm = K['cur']['mm']
    if va >= mm['limit']:
        raise Fault('越界', va)
    return mm['base'] + va


def shm(i):
    return signed(MEM[SHM_PA + i])


_reset6 = reset


def reset():
    _reset6()
    for i in range(SHM_SIZE):
        MEM[SHM_PA + i] = 0


def p_add(n):
    """给 D000 加 n 次 1：读出来、加一、写回去，三条指令"""
    return f'''
start:  SET r5, 0xD000
        SET r4, {n}
loop:   LW r1, 0(r5)      ; 读
        ADDI r1, r1, 1    ; 加一
        SW r1, 0(r5)      ; 写回去
        ADDI r4, r4, -1
        BNE loop
        SYS 0
'''


def p_peterson(me, n):
    """彼得森算法：D001、D002 是两人的“我想进”，D003 是“让谁先”"""
    other = 1 - me
    return f'''
start:  SET r5, 0xD000
        SET r4, {n}
loop:   LLI r1, 1
        SW r1, {1 + me}(r5)    ; flag[我] = 1：我想进
        LLI r1, {other}
        SW r1, 3(r5)           ; turn = 对方：你先请
wait:   LW r1, {1 + other}(r5) ; 对方想进吗？
        CMP r1, r0
        BEQ cs                 ; 不想：我进
        LW r1, 3(r5)
        LLI r2, {other}
        CMP r1, r2
        BEQ wait               ; 对方想进、又轮到对方：等
cs:     LW r1, 0(r5)           ; ---- 临界区 ----
        ADDI r1, r1, 1
        SW r1, 0(r5)           ; ---- 临界区完 ----
        SW r0, {1 + me}(r5)    ; flag[我] = 0：我出来了
        ADDI r4, r4, -1
        BNE loop
        SYS 0
'''


def race(make, q, n=200):
    global QUANTUM
    QUANTUM = q
    reset()
    K['policy'] = 'RR'
    a, b = spawn('A', make(0, n)), spawn('B', make(1, n))
    run()
    QUANTUM = 50
    return shm(0), a, b


def demo():
    print('两个进程各给共享的 D000 加 200 次，应该是 400：')
    for q in (23, 37, 50, 61, 97):
        v, a, b = race(lambda me, n: p_add(n), q)
        print(f'  时间片 {q:>3}：结果 {v}，丢了 {400 - v} 次')
    print('换成彼得森算法：')
    for q in (23, 50, 97):
        v, a, b = race(p_peterson, q)
        print(f'  时间片 {q:>3}：结果 {v}；两人一共用了 {a["cpu"] + b["cpu"]} 拍（只加不等只要 {2 * (200 * 5 + 3)} 拍）')
