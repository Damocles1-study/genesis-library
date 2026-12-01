# 第 10 步新写的代码
# ---------- 第 10 步 · 锁 ----------
# 硬件给了一条“读出旧值、写进新值，中间谁也插不进来”的指令 XCHG。用它做自旋锁；
# 再让内核做一种“拿不到就睡觉”的锁：SYS 11 加锁、SYS 12 解锁（r1 = 锁的编号）。
K.update(mx={})


def p_spin(n):
    """自旋锁放在 D004：XCHG 换出 1，换回来的是 0 才算拿到"""
    return f'''
start:  SET r5, 0xD000
        SET r3, 0xD004
        SET r4, {n}
loop:
acq:    LLI r1, 1
        XCHG r1, (r3)     ; 原子地：把 1 放进锁，把锁原来的值拿出来
        CMP r1, r0
        BNE acq           ; 原来就是 1：别人拿着，接着转
        LW r1, 0(r5)      ; ---- 临界区 ----
        ADDI r1, r1, 1
        SET r2, 40
work:   ADDI r2, r2, -1   ; 在临界区里多干一会儿
        BNE work
        SW r1, 0(r5)      ; ---- 临界区完 ----
        SW r0, 0(r3)      ; 放开锁
        ADDI r4, r4, -1
        BNE loop
        SYS 0
'''


def p_mutex(n):
    """同样的事，用内核的睡眠锁（0 号锁）"""
    return f'''
start:  SET r5, 0xD000
        SET r4, {n}
loop:   LLI r1, 0
        SYS 11            ; 加锁：拿不到就睡
        LW r1, 0(r5)
        ADDI r1, r1, 1
        SET r2, 40
work:   ADDI r2, r2, -1
        BNE work
        SW r1, 0(r5)
        LLI r1, 0
        SYS 12            ; 解锁：有人在等就交给他
        ADDI r4, r4, -1
        BNE loop
        SYS 0
'''


def block(t, why, retry=False):
    """让 t 睡下：记下在等什么；retry 表示醒来以后把这次系统调用重做一遍"""
    end_burst(t)
    deschedule(t, 'blocked')
    t['blk'] = why
    if retry:
        t['regs']['pc'] = wrap(t['regs']['pc'] - 1)


def wake(t):
    if t['state'] == 'blocked':
        t['blk'] = None
        sched_add(t)


def mutex(i):
    return K['mx'].setdefault(i, {'owner': None, 'q': deque()})


@syscall(11, 'lock')
def sys_lock(t):
    m = mutex(CPU['r'][1])
    if m['owner'] is None:
        m['owner'] = t['pid']
    elif m['owner'] == t['pid']:
        CPU['r'][1] = MASK                        # 自己锁自己：报错，不睡
    else:
        m['q'].append(t)
        block(t, ('lock', CPU['r'][1]))


@syscall(12, 'unlock')
def sys_unlock(t):
    m = mutex(CPU['r'][1])
    if m['owner'] != t['pid']:
        CPU['r'][1] = MASK
        return
    give(m)


def give(m):
    """把锁交给排在最前面、还活着的人；没人等就空着"""
    m['owner'] = None
    while m['q']:
        w = m['q'].popleft()
        if w['state'] == 'blocked':
            m['owner'] = w['pid']
            wake(w)
            return


_finish7 = finish


def finish(t, code, why=None):
    for m in K['mx'].values():                     # 死的时候还拿着锁：内核替它放开
        if m['owner'] == t['pid']:
            give(m)
    _finish7(t, code, why)


_reset9 = reset


def reset():
    _reset9()
    K.update(mx={})


def spin_count(ts, prog):
    """数一数在 acq 那三条指令上转了多少拍"""
    return sum(t.get('spins', 0) for t in ts)


def demo():
    print('两个进程各加 100 次，每次在临界区里多干 80 拍：')
    for name, make in (('自旋锁', p_spin), ('睡眠锁', p_mutex)):
        reset()
        K['policy'] = 'RR'
        a, b = spawn('A', make(100)), spawn('B', make(100))
        run()
        busy = a['cpu'] + b['cpu']
        print(f'  {name}：结果 {shm(0)}；一共 {CLK["now"]} 拍，用户态 {busy} 拍，系统调用 {K["calls"].get("lock", 0) + K["calls"].get("unlock", 0)} 次，切换 {K["switches"]} 次')
    print('自旋锁多出来的用户态拍数，就是拿不到锁时在原地打转（单核上，转到时间片用完才会换人）。')
