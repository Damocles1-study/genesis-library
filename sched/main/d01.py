# 第 1 步新写的代码
# ---------- 第 1 步 · 开机 ----------
# 磁盘：一块一块的，每块 64 个字。ROM 里的引导程序从磁盘第 0 块读“引导块”，照着它把 init 程序搬进内存，最后交给内核。
BLOCK = 64
NBLK = 2048
DISK = [[0] * BLOCK for _ in range(NBLK)]
MAGIC_BOOT = 0x584B                                 # 'X' 'K'：小芯内核（Xin Kernel）
DISKPORT = {'blk': 0, 'i': 0, 'reads': 0}


def port_blk(v):                                    # 往 FF40 写一个块号：磁盘把这一块准备好
    DISKPORT['blk'], DISKPORT['i'] = v, 0
    DISKPORT['reads'] += 1


def port_word():                                    # 从 FF41 读：一次读出这一块的下一个字
    w = DISK[DISKPORT['blk']][DISKPORT['i'] % BLOCK]
    DISKPORT['i'] += 1
    return w


DEVICES[0xFF40] = (None, port_blk)
DEVICES[0xFF41] = (port_word, None)

ROM = '''
; 小芯 ROM 里的引导程序：放在地址 0，一上电就从这里开始
start:  SET r1, 0xFF40
        SW r0, 0(r1)          ; 1. 读磁盘第 0 块：引导块
        LW r2, 1(r1)
        SET r3, 0x584B
        CMP r2, r3            ; 2. 第一个字是不是魔数 XK？
        BNE bad
        LW r2, 1(r1)          ;    版本号（不用）
        LW r2, 1(r1)          ; 3. init 从第几块开始
        LW r3, 1(r1)          ;    一共几个字
        LW r4, 1(r1)          ;    放到内存哪儿
        SW r2, 0(r1)          ; 4. 一块一块搬
        LLI r5, 0
copy:   CMP r3, r0
        BEQ done
        LW r7, 1(r1)
        SW r7, 0(r4)
        ADDI r4, r4, 1
        ADDI r3, r3, -1
        ADDI r5, r5, 1
        LLI r7, 64
        CMP r5, r7
        BNE copy
        ADDI r2, r2, 1        ;    这一块读完了，换下一块
        SW r2, 0(r1)
        LLI r5, 0
        B copy
done:   SYS 255               ; 5. 交给内核（在小芯上，SYS 255 就是“跳进内核”）
bad:    SET r1, 0xFFF1
        LLI r2, '?'
        SW r2, 0(r1)
        HALT
'''

KLOG = []


def klog(msg):
    line = f'[{CLK["now"]:6d}] {msg}'
    KLOG.append(line)
    print(line)


def image(prog):
    """汇编结果 → (起始地址, 一串字)"""
    lo, hi = min(prog['mem']), max(prog['mem'])
    return lo, [prog['mem'].get(a, 0) for a in range(lo, hi + 1)]


def disk_put(blk, words):
    """把一串字从第 blk 块开始写进磁盘，返回用了几块"""
    n = (len(words) + BLOCK - 1) // BLOCK
    for k in range(n):
        part = words[k * BLOCK:(k + 1) * BLOCK]
        DISK[blk + k] = part + [0] * (BLOCK - len(part))
    return n


def make_boot_disk(init_src):
    lo, words = image(asm(init_src))
    disk_put(1, words)
    DISK[0][:5] = [MAGIC_BOOT, 1, 1, len(words), lo]


MEMMAP = [(0x0000, 0x00FF, 'ROM：引导程序'), (0x0100, 0x0FFF, '内核的地盘'),
          (0x1000, 0xEFFF, '给用户程序'), (0xF000, 0xF09F, '屏幕'), (0xFF00, 0xFFFF, '设备')]


def kmain():
    klog('内核：kmain() 接手了')
    for lo, hi, what in MEMMAP:
        klog(f'内核：内存 {hx(lo)}—{hx(hi)} {what}')
    klog(f'内核：引导块说 init 有 {DISK[0][3]} 个字，放在 {hx(DISK[0][4])}')


def boot(init_src, limit=100000):
    make_boot_disk(init_src)
    load_prog(asm(ROM))
    CPU.update(pc=0, r=[0] * 8, f=(0, 0, 0, 0), mode='kernel')
    klog('上电：CPU 从地址 0000 开始取指令（ROM）')
    for k in range(limit):
        ev = step()
        CLK['now'] += 1
        if ev == ('sys', 255):
            klog(f'ROM：引导程序跑了 {k + 1} 条指令，读了 {DISKPORT["reads"]} 次磁盘')
            kmain()
            return True
        if ev:
            klog(f'ROM：出错了 {ev}，屏幕上是“{console()}”')
            return False
    return False


P_INIT1 = '''
; 第一个程序 init。现在还没有保护，它和内核一样，什么地址都能碰
        .org 0x1000
start:  SET r1, msg
        SET r3, 0xFFF1
next:   LW r2, 0(r1)
        CMP r2, r0
        BEQ done
        SW r2, 0(r3)
        ADDI r1, r1, 1
        B next
done:   HALT
msg:    .str "init：我是第一个程序"
'''


def demo():
    if boot(P_INIT1):
        CPU['pc'] = DISK[0][4]
        klog(f'内核：跳到 init（{hx(CPU["pc"])}）')
        while True:
            ev = step()
            CLK['now'] += 1
            if ev:
                break
        klog(f'init 说：“{console()}”；它执行了 HALT，整台机器停了')
    DISK[0][0] = 0                              # 把魔数擦掉再开一次机
    CLK['now'] = 0
    KLOG.clear()
    print('—— 引导块坏了的话 ——')
    load_prog(asm(ROM))
    CPU.update(pc=0, mode='kernel')
    for k in range(1000):
        ev = step()
        if ev:
            break
    print('屏幕上：', console(), ' 事件：', ev)
