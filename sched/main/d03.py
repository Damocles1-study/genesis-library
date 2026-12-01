# 第 3 步新写的代码
# ---------- 第 3 步 · 进程 ----------
# 每个运行中的程序是一个“进程”。内核给它一张卡片（进程控制块 PCB），记下它的一切；
# 再给它一块自己的内存（分区）。程序里的地址都从 0 算起，硬件用“基址 + 地址”找到物理位置，超出“界限”就报错。
PART = 0x1000                                   # 一个分区 4096 个字
FREE_PARTS = [USER_LO + k * PART for k in range((USER_HI - USER_LO) // PART)]
PROCS = {}                                      # 进程表：pid → PCB
K.update(cur=None, next_pid=1, log=[], trace=False)


def xlate(va, kind):
    if CPU['mode'] == 'kernel':
        return va
    mm = K['cur']['mm']
    if va >= mm['limit']:
        raise Fault('越界', va)
    return mm['base'] + va


def uread(va):
    """内核替用户读它的内存：按“用户的地址”翻译（坏地址照样报错）"""
    mode = CPU['mode']
    CPU['mode'] = 'user'
    try:
        return pread(xlate(wrap(va), 'r'))
    finally:
        CPU['mode'] = mode


def uwrite(va, v):
    mode = CPU['mode']
    CPU['mode'] = 'user'
    try:
        pwrite(xlate(wrap(va), 'w'), v)
    finally:
        CPU['mode'] = mode


def read_str(addr, limit=200):
    s = ''
    while len(s) < limit:
        ch = uread(addr + len(s))
        if ch == 0:
            break
        s += chr(ch)
    return s


def set_state(t, s):
    if K['trace']:
        K['log'].append(f'{CLK["now"]:6d}  {t["name"]}：{t["state"]} → {s}')
    t['state'] = s


def new_task(name, src):
    """建一个新进程：分一块内存、把程序搬进去、填好 PCB"""
    if not FREE_PARTS:
        return None
    base = FREE_PARTS.pop(0)
    prog = asm(src)
    load_prog(prog, base)
    pid = K['next_pid']
    K['next_pid'] += 1
    t = {'pid': pid, 'name': name, 'state': 'new', 'ppid': 0, 'code': None, 'why': None,
         'regs': {'pc': prog['start'], 'r': [0, 0, 0, 0, 0, 0, PART, 0], 'f': (0, 0, 0, 0)},
         'mm': {'base': base, 'limit': PART, 'users': 1},
         'cpu': 0, 'sys': 0, 'arrive': CLK['now'], 'start': None, 'end': None}
    PROCS[pid] = t
    set_state(t, 'ready')
    return t


def free_mm(mm):
    mm['users'] -= 1
    if mm['users'] == 0:
        FREE_PARTS.append(mm['base'])
        FREE_PARTS.sort()


def finish(t, code, why=None):
    """进程结束：记下退出码，收回内存"""
    t['code'], t['why'], t['end'] = code, why, CLK['now']
    set_state(t, 'done')
    free_mm(t['mm'])
    if K['cur'] is t:
        K['cur'] = None


def kill(t, why):
    finish(t, -1, why)


@syscall(0, 'exit')
def sys_exit(t):
    finish(t, signed(CPU['r'][1]))


@syscall(5, 'getpid')
def sys_getpid(t):
    CPU['r'][1] = t['pid']


def load(t):
    """把 PCB 里存着的寄存器放回 CPU"""
    CPU.update(pc=t['regs']['pc'], r=t['regs']['r'][:], f=t['regs']['f'], mode='user')
    K['cur'] = t


def run_to_end(t, limit=100000):
    """批处理：一个进程从头跑到尾，才轮到下一个"""
    load(t)
    set_state(t, 'running')
    t['start'] = CLK['now']
    for k in range(limit):
        ev = step()
        CLK['now'] += 1
        t['cpu'] += 1
        if ev:
            trap(t, ev)
        if t['state'] == 'done':
            return


def ps():
    print('  pid  名字      状态     基址  界限  退出码  说明')
    for t in PROCS.values():
        code = '' if t['code'] is None else t['code']
        print(f'  {t["pid"]:>3}  {t["name"]:<8}  {t["state"]:<7}  {hx(t["mm"]["base"])}  {hx(t["mm"]["limit"])}  {code!s:>5}   {t["why"] or ""}')


def p_count(ch, n):
    """一个小程序：打印 n 次字 ch，再 exit(n)"""
    return f'''
start:  LLI r2, {n}
loop:   LLI r1, '{ch}'
        SYS 1
        ADDI r2, r2, -1
        BNE loop
        LLI r1, {n}
        SYS 0
'''


P_PEEK = '''
; 想看看别人的内存：地址 1000 已经超出了自己的界限
start:  SYS 5             ; getpid
        SYS 2
        SET r2, 0x1000
        LW r3, 0(r2)
        SYS 0
'''


def demo():
    K['trace'] = True
    a = new_task('A', p_count('a', 5))
    b = new_task('B', p_count('b', 3))
    c = new_task('偷看', P_PEEK)
    print('三个进程都在内存里了：')
    ps()
    print('同一个地址 0000，在 A 里是物理地址', hx(a['mm']['base']), '，在 B 里是', hx(b['mm']['base']))
    for t in (a, b, c):
        run_to_end(t)
    print('一个接一个跑完（批处理）：屏幕上是', repr(console()))
    ps()
    print('状态变化：')
    for line in K['log']:
        print(line)
