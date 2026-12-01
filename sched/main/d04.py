# 第 4 步新写的代码
# ---------- 第 4 步 · 上下文切换 ----------
# 好几个进程轮着用一个 CPU。换人的时候，把旧进程的寄存器存进它的 PCB，把新进程的寄存器搬出来：这叫上下文切换。
# 这一步还是“自觉让出”：进程执行 SYS 6（yield）才换人。
SWITCH_COST = 10                                # 换一次人，内核要花几拍
K.update(ready=deque(), switches=0, last=None, slice=0, tl=[])


def save(t):
    t['regs'] = {'pc': CPU['pc'], 'r': CPU['r'][:], 'f': CPU['f']}


def sched_add(t):
    """把一个进程放进就绪队列"""
    set_state(t, 'ready')
    t['rq_at'] = CLK['now']
    K['ready'].append(t)


def sched_pick():
    """从就绪队列里挑下一个：先来先服务"""
    return K['ready'].popleft() if K['ready'] else None


def spawn(name, src):
    t = new_task(name, src)
    if t:
        t['wait'] = 0
        sched_add(t)
    return t


def seg_close():
    """时间线：上一个进程在 CPU 上的这一段结束了"""
    if K['tl'] and K['tl'][-1][2] is None:
        K['tl'][-1][2] = CLK['now']


def dispatch(t):
    """让 t 上 CPU"""
    if K['last'] is not t:
        K['switches'] += 1
        if K['last'] is not None:
            charge(SWITCH_COST)
    t['wait'] = t.get('wait', 0) + CLK['now'] - t.get('rq_at', CLK['now'])
    load(t)
    set_state(t, 'running')
    t['runs'] = t.get('runs', 0) + 1
    if t['start'] is None:
        t['start'] = CLK['now']
    K['last'], K['slice'] = t, 0
    K['tl'].append([t['name'], CLK['now'], None])


def deschedule(t, state):
    """t 下 CPU：存好寄存器，换成新状态（ready 就排回队尾）"""
    save(t)
    seg_close()
    K['cur'] = None
    if state == 'ready':
        sched_add(t)
    else:
        set_state(t, state)


def finish(t, code, why=None):
    seg_close()
    t['code'], t['why'], t['end'] = code, why, CLK['now']
    set_state(t, 'done')
    free_mm(t['mm'])
    if K['cur'] is t:
        K['cur'] = None


@syscall(6, 'yield')
def sys_yield(t):
    deschedule(t, 'ready')


def tick(t):
    CLK['now'] += 1
    t['cpu'] += 1
    K['slice'] += 1


def before_tick():                              # 第 6 步再用
    pass


def after_tick():                               # 第 5 步再用
    pass


def idle():                                     # 第 6 步再用：没人可跑时怎么办
    return False


def run(limit=200000):
    """内核的主循环：挑一个进程，跑一条指令，看看要不要处理事件"""
    end = CLK['now'] + limit
    while CLK['now'] < end:
        before_tick()
        t = K['cur']
        if t is None:
            t = sched_pick()
            if t is None:
                if idle():
                    continue
                break
            dispatch(t)
        ev = step()
        tick(t)
        if ev:
            trap(t, ev)
        after_tick()
    seg_close()


def reset():
    """把内核的账本清空，重新开始（演示用）"""
    PROCS.clear()
    OUT.clear()
    FREE_PARTS[:] = [USER_LO + k * PART for k in range((USER_HI - USER_LO) // PART)]
    CLK['now'] = 0
    K.update(cur=None, next_pid=1, log=[], ready=deque(), switches=0, last=None, slice=0, tl=[], ktime=0, calls={},
             tnext=0, irqs=0)


def gantt(scale=10, width=72):
    """把时间线画成一行字：每个字代表 scale 拍，写那时在 CPU 上的进程名的第一个字；. 是没人"""
    if not K['tl']:
        return ''
    end = max(s[2] or CLK['now'] for s in K['tl'])
    line = ''
    for x in range(0, min(end, scale * width), scale):
        who = None
        for name, a, b in K['tl']:
            if a <= x < (b or end):
                who = name[0]
        if who is None:                         # 内核正在换人：算在下一个上 CPU 的进程头上
            later = [s for s in K['tl'] if s[1] > x]
            who = min(later, key=lambda s: s[1])[0][0] if later else '.'
        line += who
    return line


def p_polite(ch, n):
    """有礼貌的程序：打一个字，就让一次"""
    return f'''
start:  LLI r2, {n}
loop:   LLI r1, '{ch}'
        SYS 1
        SYS 6             ; yield：我先歇一下，让别人跑
        ADDI r2, r2, -1
        BNE loop
        LLI r1, 0
        SYS 0
'''


def p_greedy(ch, n):
    """不让人的程序：先闷头算 n 圈（每圈 2 条指令），最后才打一个字"""
    return f'''
start:  SET r2, {n}
loop:   ADDI r2, r2, -1
        BNE loop
        LLI r1, '{ch}'
        SYS 1
        LLI r1, 0
        SYS 0
'''


def demo():
    reset()
    spawn('A', p_polite('A', 5))
    spawn('B', p_polite('B', 5))
    run()
    print('两个有礼貌的进程：', console(), f'  上下文切换 {K["switches"]} 次')
    reset()
    spawn('G', p_greedy('G', 3000))
    a = spawn('A', p_polite('A', 3))
    run()
    print('一个不让人的进程排在前面：', console())
    print(f'  A 在就绪队列里等了 {a["wait"]} 拍才第一次上 CPU；时间线（每格 100 拍）：{gantt(100)}')
