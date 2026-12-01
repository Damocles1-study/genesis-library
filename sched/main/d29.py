# 第 29 步新写的代码
# ---------- 第 29 步 · 方格岛是一个进程 ----------
# 方格岛：从文件 /island.map 读地图；26 号系统调用把屏幕（物理地址 F000）映射到自己的地址 E000；
# 两个线程：主线程等你按键（键盘改成来一个字给一个字）、走路、挖；团团线程每睡 1500 拍朝你走一步；改地图和画屏幕之前加 7 号锁。
# 同时还有一个“时钟”进程（每 2000 拍报一次时）和一个一直在算的进程，大家一起被公平调度。
SCREEN = 0xF000


@syscall(26, 'mapscreen')
def sys_mapscreen(t):
    p = pte_new(SCREEN >> 8)
    p['shared'] = 1
    t['mm']['pt'][CPU['r'][1] >> 8] = p


def show_screen():
    rows = []
    for y in range(10):
        rows.append(''.join(chr(MEM[SCREEN + y * 16 + x]) if MEM[SCREEN + y * 16 + x] else ' ' for x in range(16)))
    return '\n'.join('  ' + r.replace('~', '～').replace('.', '．').replace(':', '：').replace('#', '＃').replace('T', 'Ｔ').replace('@', '你') for r in rows)


P_ISLAND = '''
; 方格岛 · 进程版
start:  SET r1, mpath
        LLI r2, 1
        SYS 16                ; open("/island.map")
        MOV r4, r1
        MOV r1, r4
        SET r2, map
        LLI r3, 160
        SYS 17                ; 读 160 个字的地图
        MOV r1, r4
        SYS 19
        SET r1, 0xE000
        SYS 26                ; 把屏幕映射到 E000
        LLI r1, 1
        SYS 34                ; 键盘：来一个字给一个字
        SET r1, mobth
        LLI r2, 0
        SYS 8                 ; 建团团线程
        SET r2, tid
        SW r1, 0(r2)
        LLI r1, 7
        SYS 11
        CALL draw
        LLI r1, 7
        SYS 12
loop:   LLI r1, 0
        SET r2, key
        LLI r3, 1
        SYS 17                ; read(0, key, 1)：没按键就睡
        SET r2, over
        LW r3, 0(r2)
        CMP r3, r0
        BNE quit
        SET r2, key
        LW r1, 0(r2)
        LLI r3, 'q'
        CMP r1, r3
        BEQ quit
        LLI r1, 7
        SYS 11                ; 加锁
        CALL walk
        CALL catch
        CALL draw
        LLI r1, 7
        SYS 12                ; 解锁
        B loop
quit:   LLI r1, 1
        SET r2, over
        SW r1, 0(r2)          ; 告诉团团线程：结束了
        SET r2, tid
        LW r1, 0(r2)
        SYS 9                 ; 等团团线程结束
        LLI r1, 0
        SYS 34
        SET r2, bag
        LW r1, 0(r2)
        SYS 2                 ; 打印：挖到几样
        SET r2, caught
        LW r1, 0(r2)
        SYS 2                 ; 打印：被追上了没有
        LLI r1, 0
        SYS 0
; 团团线程
mobth:
m0:     SET r1, 1500
        SYS 7                 ; 睡 1500 拍
        SET r2, over
        LW r1, 0(r2)
        CMP r1, r0
        BNE mquit
        LLI r1, 7
        SYS 11
        CALL chase
        CALL catch
        CALL draw
        LLI r1, 7
        SYS 12
        B m0
mquit:  LLI r1, 0
        SYS 0
; walk：按 key 走一步；水走不过去，石头和树挖掉
walk:   SET r5, px
        LW r3, 0(r5)
        LW r4, 1(r5)
        SET r2, key
        LW r1, 0(r2)
        LLI r2, 'w'
        CMP r1, r2
        BNE w1
        ADDI r4, r4, -1
w1:     LLI r2, 's'
        CMP r1, r2
        BNE w2
        ADDI r4, r4, 1
w2:     LLI r2, 'a'
        CMP r1, r2
        BNE w3
        ADDI r3, r3, -1
w3:     LLI r2, 'd'
        CMP r1, r2
        BNE w4
        ADDI r3, r3, 1
w4:     LLI r2, 4
        SHL r2, r4, r2
        ADD r2, r2, r3
        SET r5, map
        ADD r5, r5, r2
        LW r1, 0(r5)
        LLI r2, '~'
        CMP r1, r2
        BEQ wend
        LLI r2, '#'
        CMP r1, r2
        BEQ dig
        LLI r2, 'T'
        CMP r1, r2
        BEQ dig
        SET r5, px
        SW r3, 0(r5)
        SW r4, 1(r5)
        B wend
dig:    LLI r1, '.'
        SW r1, 0(r5)
        SET r5, bag
        LW r1, 0(r5)
        ADDI r1, r1, 1
        SW r1, 0(r5)
wend:   RET
; catch：团团和你在同一格吗
catch:  SET r5, px
        LW r1, 0(r5)
        LW r2, 2(r5)
        CMP r1, r2
        BNE cend
        LW r1, 1(r5)
        LW r2, 3(r5)
        CMP r1, r2
        BNE cend
        LLI r1, 1
        SET r5, over
        SW r1, 0(r5)
        SET r5, caught
        SW r1, 0(r5)
cend:   RET
; chase：团团先试着在横的方向靠近你，走不通再试竖的
chase:  SET r5, px
        LW r1, 0(r5)
        LW r3, 2(r5)
        LW r4, 3(r5)
        CMP r3, r1
        BEQ cy
        BLT cx1
        ADDI r3, r3, -1
        B ctry
cx1:    ADDI r3, r3, 1
ctry:   PUSH r7
        CALL open1
        POP r7
        CMP r1, r0
        BNE cgo
        SET r5, px
        LW r3, 2(r5)
cy:     SET r5, px
        LW r1, 1(r5)
        CMP r4, r1
        BEQ cend2
        BLT cy1
        ADDI r4, r4, -1
        B cty
cy1:    ADDI r4, r4, 1
cty:    PUSH r7
        CALL open1
        POP r7
        CMP r1, r0
        BEQ cend2
cgo:    SET r5, px
        SW r3, 2(r5)
        SW r4, 3(r5)
cend2:  RET
; open1：(r3, r4) 那一格是草或沙吗 → r1 = 1 或 0
open1:  LLI r2, 4
        SHL r2, r4, r2
        ADD r2, r2, r3
        SET r5, map
        ADD r5, r5, r2
        LW r2, 0(r5)
        LLI r1, 0
        LLI r5, '.'
        CMP r2, r5
        BNE o1
        LLI r1, 1
o1:     LLI r5, ':'
        CMP r2, r5
        BNE o2
        LLI r1, 1
o2:     RET
; draw：把地图抄到屏幕上，再画上你和团团
draw:   SET r1, map
        SET r2, 0xE000
        LLI r3, 160
d1:     LW r4, 0(r1)
        SW r4, 0(r2)
        ADDI r1, r1, 1
        ADDI r2, r2, 1
        ADDI r3, r3, -1
        BNE d1
        SET r5, px
        LW r1, 0(r5)
        LW r2, 1(r5)
        LLI r3, 4
        SHL r2, r2, r3
        ADD r2, r2, r1
        SET r3, 0xE000
        ADD r2, r2, r3
        LLI r1, '@'
        SW r1, 0(r2)
        SET r5, px
        LW r1, 2(r5)
        LW r2, 3(r5)
        LLI r3, 4
        SHL r2, r2, r3
        ADD r2, r2, r1
        SET r3, 0xE000
        ADD r2, r2, r3
        SET r1, 0x56E2
        SW r1, 0(r2)          ; “团”
        RET
px:     .word 7, 3, 12, 6     ; 你在 (7, 3)，团团在 (12, 6)
over:   .word 0
caught: .word 0
bag:    .word 0
tid:    .word 0
key:    .space 1
mpath:  .str "/island.map"
map:    .space 160
'''

ISLAND = [
    '~~~~~~~~~~~~~~~~',
    '~~....TT..::~~~~',
    '~...T.....:::~~~',
    '~..##..@...::~~~',
    '~..###......~~~~',
    '~~..~~~.....T.~~',
    '~~..~~~..T....~~',
    '~~~.......##..~~',
    '~~~~~::....~~~~~',
    '~~~~~~~~~~~~~~~~',
]

P_CLOCK = '''
; 时钟：每睡 2000 拍报一次时，报 6 次
start:  LLI r4, 1
t1:     SET r1, 2000
        SYS 7
        SET r1, msg
        SYS 3
        MOV r1, r4
        SYS 2
        ADDI r4, r4, 1
        LLI r2, 7
        CMP r4, r2
        BNE t1
        SYS 0
msg:    .str "[钟]"
'''

KEYS = 'aaaaaasswq'


def island_setup():
    setup_fs()
    install_prog('island', P_ISLAND)
    install_prog('clock', P_CLOCK + LIB)
    kop(kwrite, '/island.map', ''.join(r.replace('@', '.') for r in ISLAND))
    MEM[SCREEN:SCREEN + 160] = [0] * 160
    K['policy'] = 'CFS'
    isl = spawn('island', p_run('/bin/island'))
    clk = spawn('clock', p_run('/bin/clock'))
    calc = spawn('calc', p_burn(5000))
    return isl, clk, calc


def report(isl, clk, calc):
    out = console().split()
    T = CLK['now']
    print(f'控制台：{" ".join(out)}')
    print(f'一共 {T} 拍。各进程（线程）用了多少 CPU：')
    for p in PROCS.values():
        if p['cpu']:
            print(f'  {p["pid"]:>2} {p["name"]:<8} {p["cpu"]:>6} 拍  {p["cpu"] / T:>5.1%}   等 CPU {p.get("wait", 0):>5} 拍')
    print(f'键盘中断 {len(KEYS)} 次；缺页 {K["faults"]} 次；磁盘请求 {K["dst"]["req"]} 个；上下文切换 {K["switches"]} 次')


def play():
    isl, clk, calc = island_setup()
    run(3000)
    while isl['state'] != 'done':
        print(show_screen())
        try:
            cmd = input('w a s d 走，q 结束 > ').strip()
        except EOFError:
            cmd = 'q'
        for i, ch in enumerate((cmd or ' ')[:4]):
            at(CLK['now'] + 1 + i * 50, 'key', ch)
        run(2500)
        if not K['events'] and not K['ready'] and K['cur'] is None:
            break
    print(show_screen())
    report(isl, clk, calc)


def demo():
    if input('自己玩吗？(y/n) ').strip() == 'y':
        play()
        return
    isl, clk, calc = island_setup()
    for i, ch in enumerate(KEYS):
        at(3000 + i * 1500, 'key', ch)
    run(400000)
    print('按键：', ' '.join(KEYS))
    print(show_screen())
    report(isl, clk, calc)
