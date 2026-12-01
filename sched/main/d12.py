# 第 12 步新写的代码
# ---------- 第 12 步 · 生产者和消费者 ----------
# 一个有 4 格的缓冲区放在共享页里（D010—D013，D008 是放的位置 in，D009 是取的位置 out）。
# 三个信号量：0 号 mutex = 1，1 号 empty = 4（空格子），2 号 full = 0（有货的格子）。
def p_producer(n, wrong=False):
    first, second = ((0, 1) if wrong else (1, 0))
    return f'''
start:  SET r5, 0xD000
        LLI r4, 1             ; 第几件货
ploop:  LLI r1, {first}
        SYS 14                ; P({'mutex' if wrong else 'empty'})
        LLI r1, {second}
        SYS 14                ; P({'empty' if wrong else 'mutex'})
        LW r2, 8(r5)          ; in
        ADD r3, r5, r2
        SW r4, 16(r3)         ; buf[in] = 货
        ADDI r2, r2, 1
        LLI r3, 3
        AND r2, r2, r3        ; in = (in + 1) % 4
        SW r2, 8(r5)
        LLI r1, 0
        SYS 15                ; V(mutex)
        LLI r1, 2
        SYS 15                ; V(full)
        ADDI r4, r4, 1
        LLI r1, {n + 1}
        CMP r4, r1
        BNE ploop
        SYS 0
'''


def p_consumer(n, nap):
    return f'''
start:  SET r5, 0xD000
        LLI r4, {n}
cloop:  LLI r1, 2
        SYS 14                ; P(full)
        LLI r1, 0
        SYS 14                ; P(mutex)
        LW r2, 9(r5)          ; out
        ADD r3, r5, r2
        LW r1, 16(r3)         ; 货 = buf[out]
        SYS 2                 ; 打印
        ADDI r2, r2, 1
        LLI r3, 3
        AND r2, r2, r3
        SW r2, 9(r5)
        LLI r1, 0
        SYS 15                ; V(mutex)
        LLI r1, 1
        SYS 15                ; V(empty)
        LLI r1, {nap}
        SYS 7                 ; 歇一会儿（吃得慢）
        ADDI r4, r4, -1
        BNE cloop
        SYS 0
'''


def pc_run(wrong=False):
    reset()
    K['policy'] = 'RR'
    new_sem(0, 1)
    new_sem(1, 4)
    new_sem(2, 0)
    pr = spawn('产', p_producer(12, wrong))
    co = spawn('消', p_consumer(12, 40))
    run(20000)
    return pr, co


def demo():
    pr, co = pc_run()
    print('生产者放 12 件，消费者一件一件取：', console())
    print(f'  生产者被“empty”挡住睡了 {pr["runs"] - 1} 次；用了 {CLK["now"]} 拍')
    print('把生产者的两个 P 换个顺序（先 P(mutex) 再 P(empty)）：')
    pr, co = pc_run(wrong=True)
    print('  消费者取到：', console())
    for t in (pr, co):
        print(f'  {t["name"]}：{t["state"]}，在等 {t.get("blk")}')
    print(f'  信号量：mutex = {K["sem"][0]["v"]}，empty = {K["sem"][1]["v"]}，full = {K["sem"][2]["v"]}。两个人都在睡，谁也叫不醒谁：死锁。')
