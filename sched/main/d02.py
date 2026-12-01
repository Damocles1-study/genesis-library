# 第 2 步新写的代码
# ---------- 第 2 步 · 系统调用 ----------
# 用户程序在“用户态”跑：碰不到内核的地盘和设备，不能用 HALT 这类特权指令。
# 它要办事，就执行 SYS n：硬件切到内核态，跳进内核；内核查“系统调用表”，办完再回来。
USER_LO, USER_HI = 0x1000, 0xF000
SYS_COST = 5                                   # 内核办一次系统调用花几拍
K = {'cur': None, 'ktime': 0, 'calls': {}}      # 内核自己的账本
SYSCALLS = {}                                  # 号码 → (名字, 函数)


def xlate(va, kind):
    if CPU['mode'] == 'user' and not (USER_LO <= va < USER_HI):
        raise Fault('越界', va)
    return va


def syscall(n, name):
    """装饰器：把一个函数登记进系统调用表"""
    def reg_it(fn):
        SYSCALLS[n] = (name, fn)
        return fn
    return reg_it


def charge(n):
    """内核干活花的时间"""
    CLK['now'] += n
    K['ktime'] += n


def read_str(addr, limit=200):
    """从用户的内存里读一个以 0 结尾的字串（经过地址转换：用户给的地址不能信）"""
    s = ''
    while len(s) < limit:
        ch = pread(xlate(wrap(addr + len(s)), 'r'))
        if ch == 0:
            break
        s += chr(ch)
    return s


@syscall(0, 'exit')
def sys_exit(t):
    t['code'] = signed(CPU['r'][1])
    t['state'] = 'done'


@syscall(1, 'putc')
def sys_putc(t):
    OUT.append(chr(CPU['r'][1]))


@syscall(2, 'putn')
def sys_putn(t):
    OUT.append(str(signed(CPU['r'][1])) + ' ')


@syscall(3, 'puts')
def sys_puts(t):
    OUT.append(read_str(CPU['r'][1]))


@syscall(4, 'time')
def sys_time(t):
    CPU['r'][1] = wrap(CLK['now'])


def do_syscall(t, n):
    entry = SYSCALLS.get(n)
    charge(SYS_COST)
    if entry is None:
        kill(t, f'没有 {n} 号系统调用')
        return
    K['calls'][entry[0]] = K['calls'].get(entry[0], 0) + 1
    t['sys'] = t.get('sys', 0) + 1
    CPU['mode'] = 'kernel'
    try:
        entry[1](t)
    except Fault as e:                          # 用户给了一个坏地址：只怪它自己
        CPU['mode'] = 'user'
        kill(t, f'系统调用给了坏地址 {hx(e.addr)}')
        return
    CPU['mode'] = 'user'


WHY = {'priv': '用户态不许用特权指令', 'bad': '不认识的指令', 'fault': '段错误：访问了不属于它的地址'}


def kill(t, why):
    t['state'] = 'done'
    t['code'] = -1
    t['why'] = why


def trap(t, ev):
    """硬件举手，内核接住：按事件的种类分头处理"""
    if ev[0] == 'sys':
        do_syscall(t, ev[1])
    elif ev[0] == 'fault':
        kill(t, f'{WHY["fault"]} {hx(ev[2])}')
    elif ev[0] in WHY:
        kill(t, f'{WHY[ev[0]]}（{dis(ev[1])}）')


def run_one(src, limit=100000):
    """第 2 步只能跑一个用户程序：装进 1000 开始的地方，切到用户态，跑到它 exit 或被杀"""
    prog = asm(src)
    load_prog(prog)
    t = {'name': 'p', 'state': 'running', 'user': 0, 'sys': 0}
    K['ktime'] = 0
    CPU.update(pc=prog['start'], r=[0] * 8, f=(0, 0, 0, 0), mode='user')
    for k in range(limit):
        ev = step()
        CLK['now'] += 1
        t['user'] += 1
        if ev:
            trap(t, ev)
        if t['state'] == 'done':
            break
    return t


P_HELLO = '''
; 用户程序：要打印，就请内核帮忙（SYS 3 = puts，r1 放字串的地址）
        .org 0x1000
start:  SET r1, msg
        SYS 3
        LLI r1, 1
loop:   SYS 2             ; putn：打印 r1
        ADDI r1, r1, 1
        LLI r2, 6
        CMP r1, r2
        BNE loop
        LLI r1, 0
        SYS 0             ; exit(0)
msg:    .str "你好！我在用户态。数一数："
'''

P_BAD_HALT = '''
        .org 0x1000
start:  HALT              ; 想把整台机器停掉
'''

P_BAD_DEV = '''
        .org 0x1000
start:  SET r1, 0xFFF1    ; 想绕过内核，直接往设备上写
        LLI r2, '!'
        SW r2, 0(r1)
        SYS 0
'''

P_BAD_KERN = '''
        .org 0x1000
start:  SET r1, 0x0500    ; 想偷看内核的地盘
        LW r2, 0(r1)
        SYS 0
'''


def demo():
    names = ', '.join(f'{n} {v[0]}' for n, v in sorted(SYSCALLS.items()))
    print('系统调用表：', names)
    for name, src in (('问好', P_HELLO), ('想停机', P_BAD_HALT), ('想碰设备', P_BAD_DEV), ('想偷看内核', P_BAD_KERN)):
        t = run_one(src)
        out = console()
        how = f'被内核杀掉：{t["why"]}' if t.get('why') else f'正常退出，退出码 {t["code"]}'
        print(f'{name}：{how}')
        if out:
            print('   屏幕：', out)
        print(f'   用户态 {t["user"]} 拍，内核态 {K["ktime"]} 拍，系统调用 {t["sys"]} 次')
