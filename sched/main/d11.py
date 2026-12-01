# 第 11 步新写的代码
# ---------- 第 11 步 · 信号量 ----------
# 信号量 = 一个数 + 一个队列。P：数减一，减成负的就去排队睡觉；V：数加一，有人在睡就叫醒一个。
# SYS 13 设初值（r1 编号、r2 初值），SYS 14 是 P，SYS 15 是 V。
K.update(sem={}, semlog=[])


def sem(i):
    return K['sem'].setdefault(i, {'v': 0, 'q': deque()})


def semlog(t, op, i):
    s = sem(i)
    if K.get('semtrace'):
        K['semlog'].append(f'{CLK["now"]:6d}  {t["name"]} {op}({i})  → 值 {s["v"]:>2}  在等：{" ".join(w["name"] for w in s["q"]) or "—"}')


@syscall(13, 'sem_init')
def sys_sem_init(t):
    K['sem'][CPU['r'][1]] = {'v': signed(CPU['r'][2]), 'q': deque()}


@syscall(14, 'P')
def sys_P(t):
    i = CPU['r'][1]
    s = sem(i)
    s['v'] -= 1
    if s['v'] < 0:
        s['q'].append(t)
        semlog(t, 'P', i)
        block(t, ('sem', i))
    else:
        semlog(t, 'P', i)


@syscall(15, 'V')
def sys_V(t):
    i = CPU['r'][1]
    s = sem(i)
    s['v'] += 1
    if s['v'] <= 0:
        while s['q']:
            w = s['q'].popleft()
            if w['state'] == 'blocked':
                wake(w)
                break
    semlog(t, 'V', i)


def new_sem(i, v):
    K['sem'][i] = {'v': v, 'q': deque()}


_reset10 = reset


def reset():
    _reset10()
    K.update(sem={}, semlog=[], semtrace=False)


def p_sem_add(n):
    """把 1 号信号量（初值 1）当锁用"""
    return f'''
start:  SET r5, 0xD000
        SET r4, {n}
loop:   LLI r1, 1
        SYS 14            ; P(1)
        LW r1, 0(r5)
        ADDI r1, r1, 1
        SW r1, 0(r5)
        LLI r1, 1
        SYS 15            ; V(1)
        ADDI r4, r4, -1
        BNE loop
        SYS 0
'''


P_FIRST = '''
; 先干活，干完了 V(2)：告诉后面的人可以开始了
start:  SET r2, 300
work:   ADDI r2, r2, -1
        BNE work
        SET r1, msg
        SYS 3
        LLI r1, 2
        SYS 15            ; V(2)
        SYS 0
msg:    .str "甲：水烧开了。"
'''

P_SECOND = '''
; 一上来先 P(2)：甲没 V 之前，我只能等
start:  LLI r1, 2
        SYS 14            ; P(2)
        SET r1, msg
        SYS 3
        SYS 0
msg:    .str "乙：泡茶。"
'''


def demo():
    reset()
    K['policy'] = 'RR'
    new_sem(1, 1)
    spawn('A', p_sem_add(200))
    spawn('B', p_sem_add(200))
    run()
    print('用信号量（初值 1）做互斥：两个进程各加 200 次，结果', shm(0))
    reset()
    K['policy'] = 'RR'
    K['semtrace'] = True
    new_sem(2, 0)
    spawn('乙', P_SECOND)
    spawn('甲', P_FIRST)
    run()
    print('用信号量（初值 0）做同步：乙先跑，也得等甲 →', console())
    for line in K['semlog']:
        print(line)
