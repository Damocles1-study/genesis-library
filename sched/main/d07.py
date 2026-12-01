# 第 7 步新写的代码
# ---------- 第 7 步 · 线程 ----------
# 一个进程里可以有好几个线程：它们共用同一块内存（同一个 mm），各有各的寄存器和栈。
# SYS 8 建线程（r1 = 从哪儿开始，r2 = 给它的参数），SYS 9 等一个线程结束（r1 = 线程号）。
STACK = 256                                     # 每个线程的栈有多大


@syscall(8, 'thread')
def sys_thread(t):
    mm = t['mm']
    mm['stacks'] = mm.get('stacks', 1) + 1
    top = mm['limit'] - (mm['stacks'] - 1) * STACK
    pid = K['next_pid']
    K['next_pid'] += 1
    r = [0] * 8
    r[1], r[6] = CPU['r'][2], top
    th = {'pid': pid, 'name': t['name'] + "'" * (mm['stacks'] - 1), 'state': 'new', 'ppid': t['pid'],
          'tgid': t.get('tgid', t['pid']), 'code': None, 'why': None,
          'regs': {'pc': CPU['r'][1], 'r': r, 'f': (0, 0, 0, 0)}, 'mm': mm, 'cpu': 0, 'sys': 0,
          'arrive': CLK['now'], 'start': None, 'end': None, 'tau': 50, 'prio': t.get('prio', 0),
          'level': 0, 'burst': 0, 'wait': 0, 'slept': 0}
    mm['users'] += 1
    PROCS[pid] = th
    sched_add(th)
    CPU['r'][1] = pid


@syscall(9, 'join')
def sys_join(t):
    target = PROCS.get(CPU['r'][1])
    if target is None:
        CPU['r'][1] = MASK
    elif target['state'] == 'done':
        CPU['r'][1] = wrap(target['code'])
    else:
        t['joining'] = target['pid']
        end_burst(t)
        deschedule(t, 'blocked')


def finish(t, code, why=None):
    seg_close()
    t['code'], t['why'], t['end'] = code, why, CLK['now']
    set_state(t, 'done')
    free_mm(t['mm'])
    if K['cur'] is t:
        K['cur'] = None
    for w in PROCS.values():                    # 有人在等它？叫醒，并把退出码交给它
        if w['state'] == 'blocked' and w.get('joining') == t['pid']:
            w['joining'] = None
            w['regs']['r'][1] = wrap(code)
            sched_add(w)


P_THREADS = '''
; 三个线程各加 40 个数，结果写进 part[0..2]；主线程等它们都结束，再把三份加起来
start:  LLI r4, 0
mk:     SET r1, worker
        MOV r2, r4        ; 参数：我是第几个
        SYS 8             ; 建线程
        SET r5, tids
        ADD r5, r5, r4
        SW r1, 0(r5)      ; 记下线程号
        ADDI r4, r4, 1
        LLI r5, 3
        CMP r4, r5
        BNE mk
        LLI r4, 0
        LLI r3, 0
jn:     SET r5, tids
        ADD r5, r5, r4
        LW r1, 0(r5)
        SYS 9             ; join：等它结束
        SET r5, part
        ADD r5, r5, r4
        LW r2, 0(r5)
        ADD r3, r3, r2
        ADDI r4, r4, 1
        LLI r5, 3
        CMP r4, r5
        BNE jn
        MOV r1, r3
        SYS 2             ; 打印总和
        LLI r1, 0
        SYS 0
; worker(r1 = 第几个)：把 data[40k .. 40k+39] 加起来
worker: MOV r4, r1
        LLI r2, 40
        MUL r3, r1, r2
        SET r5, data
        ADD r5, r5, r3    ; 从这里开始
        LLI r3, 0
wl:     LW r1, 0(r5)
        ADD r3, r3, r1
        ADDI r5, r5, 1
        ADDI r2, r2, -1
        BNE wl
        SET r5, part
        ADD r5, r5, r4
        SW r3, 0(r5)      ; 写进共用的内存
        MOV r1, r4
        SYS 0             ; 线程结束（退出码 = 第几个）
tids:   .space 3
part:   .space 3
data:   .space 120
'''


def demo():
    reset()
    K['policy'] = 'RR'
    t = spawn('T', P_THREADS)
    base = t['mm']['base']
    data = asm(P_THREADS)['labels']['data']
    for k in range(120):
        MEM[base + data + k] = k + 1                # 1 + 2 + … + 120
    run()
    print('三个线程算出的总和：', console().strip(), '（1 加到 120 应该是 7260）')
    print('  编号  名字  基址   用了 CPU')
    for th in PROCS.values():
        print(f'  {th["pid"]:>3}   {th["name"]:<4}  {hx(th["mm"]["base"])}  {th["cpu"]:>5} 拍')
    print('四个线程的基址都一样：它们住在同一块内存里。')
    print(f'建一个进程要搬整个程序进内存；建一个线程只要准备一组寄存器和一块 {STACK} 字的栈。')
