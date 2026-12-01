# 第 6 步新写的代码
# ---------- 第 6 步 · 调度算法 ----------
# 进程有到达时间，还会“睡觉”（等输入输出）。内核用一个按时间排序的事件堆，到点了就把进程放进就绪队列。
# 挑谁上 CPU 由 POLICY 决定：先来先服务、短作业优先、最短剩余时间、高响应比、优先级、时间片轮转、多级反馈队列。
K.update(events=[], seq=0, idle=0, policy='RR')
ALPHA = 0.5                                     # 预测下一段 CPU 时间：τ = α × 上一段实际 + (1 − α) × 上一次的预测
MLFQ_Q = [25, 50, 100]                          # 多级反馈队列：每一级的时间片


def at(time, kind, t):
    K['seq'] += 1
    heapq.heappush(K['events'], (time, K['seq'], kind, t))


def submit(name, src, arrive=0, est=100, prio=0):
    """交一个作业：arrive 拍时到达；est 是它自己报的“大概要跑多久”；prio 越小越优先"""
    t = new_task(name, src)
    t.update(arrive=arrive, tau=est, prio=prio, level=0, burst=0, wait=0, slept=0)
    set_state(t, 'new')
    at(arrive, 'arrive', t)
    return t


def before_tick():
    while K['events'] and K['events'][0][0] <= CLK['now']:
        time, s, kind, t = heapq.heappop(K['events'])
        if t['state'] == 'done':
            continue
        if kind == 'wake':
            t['slept'] += CLK['now'] - t['sleep_at']
        sched_add(t)
        cur = K['cur']
        if cur is not None and cur['state'] == 'running' and preempt_on_arrival(t, cur):
            deschedule(cur, 'ready')


def idle():
    """没人可跑：把时钟拨到下一个事件"""
    if not K['events']:
        return False
    nxt = K['events'][0][0]
    if nxt > CLK['now']:
        K['idle'] += nxt - CLK['now']
        K['tl'].append(['.', CLK['now'], nxt])
        CLK['now'] = nxt
    return True


def remaining(t):
    return t['tau'] - t['burst']


def key(t):
    """就绪队列里谁排第一：返回值越小越先"""
    p = K['policy']
    if p == 'SJF':
        return (t['tau'], t['rq_at'])
    if p == 'SRTN':
        return (remaining(t), t['rq_at'])
    if p == 'HRRN':
        return (-(CLK['now'] - t['rq_at'] + t['tau']) / t['tau'], t['rq_at'])
    if p == 'PRIO':
        return (t['prio'], t['rq_at'])
    if p == 'MLFQ':
        return (t['level'], t['rq_at'])
    return (t['rq_at'], t['pid'])                # FCFS 和 RR：谁先进队谁先走


def sched_pick():
    if not K['ready']:
        return None
    best = min(K['ready'], key=key)
    K['ready'].remove(best)
    return best


def quantum(t):
    p = K['policy']
    if p == 'RR':
        return QUANTUM
    if p == 'MLFQ':
        return MLFQ_Q[t['level']]
    return None                                 # 其余几种：不按时间片抢


def preempt_on_arrival(new, cur):
    """新来（或睡醒）一个，要不要把正在跑的赶下来？"""
    p = K['policy']
    if p == 'SRTN':
        return remaining(new) < remaining(cur)
    if p == 'PRIO':
        return new['prio'] < cur['prio']
    if p == 'MLFQ':
        return new['level'] < cur['level']
    return False


def need_resched(t):
    q = quantum(t)
    if q is None or K['slice'] < q:
        return False
    if K['policy'] == 'MLFQ':                    # 用满了时间片：降一级
        t['level'] = min(t['level'] + 1, len(MLFQ_Q) - 1)
        return True
    return len(K['ready']) > 0


def tick(t):
    CLK['now'] += 1
    t['cpu'] += 1
    t['burst'] += 1
    K['slice'] += 1


def end_burst(t):
    """一段 CPU 用完（去睡觉或结束）：用它更新下一次的预测"""
    t['tau'] = ALPHA * t['burst'] + (1 - ALPHA) * t['tau']
    t['burst'] = 0


def spawn(name, src, est=100, prio=0):
    """现在就建好、马上排进就绪队列"""
    t = new_task(name, src)
    if t:
        t.update(tau=est, prio=prio, level=0, burst=0, wait=0, slept=0)
        sched_add(t)
    return t


@syscall(7, 'sleep')
def sys_sleep(t):
    """睡 r1 拍：好像在等磁盘、等键盘"""
    end_burst(t)
    t['sleep_at'] = CLK['now']
    deschedule(t, 'blocked')
    at(CLK['now'] + CPU['r'][1], 'wake', t)


def finish(t, code, why=None):
    seg_close()
    t['code'], t['why'], t['end'] = code, why, CLK['now']
    set_state(t, 'done')
    free_mm(t['mm'])
    if K['cur'] is t:
        K['cur'] = None


def reset():
    PROCS.clear()
    OUT.clear()
    FREE_PARTS[:] = [USER_LO + k * PART for k in range((USER_HI - USER_LO) // PART)]
    CLK['now'] = 0
    K.update(cur=None, next_pid=1, log=[], ready=deque(), switches=0, last=None, slice=0, tl=[],
             ktime=0, calls={}, irqs=0, events=[], seq=0, idle=0, tnext=0, minvr=0.0)


def stats(ts):
    """每个进程的周转时间、带权周转时间、等待时间、响应时间，和平均值"""
    rows = []
    for t in ts:
        turn = t['end'] - t['arrive']
        rows.append((t['name'], t['arrive'], t['cpu'], t['start'] - t['arrive'], t['wait'], turn, turn / t['cpu']))
    n = len(rows)
    avg = tuple(sum(r[i] for r in rows) / n for i in range(3, 7))
    return rows, avg


def p_burn(n):
    """纯计算：n 圈（每圈 2 条指令），算完就结束"""
    return f'''
start:  SET r2, {n}
loop:   ADDI r2, r2, -1
        BNE loop
        SYS 0
'''


def p_io(rounds, work, nap):
    """一会儿算、一会儿等：像一个常常读磁盘的程序"""
    return f'''
start:  LLI r3, {rounds}
again:  SET r2, {work}
loop:   ADDI r2, r2, -1
        BNE loop
        SET r1, {nap}
        SYS 7             ; sleep：等“磁盘”
        ADDI r3, r3, -1
        BNE again
        SYS 0
'''


JOBS = [('A', p_burn(300), 0, 600), ('B', p_burn(150), 20, 300), ('C', p_burn(50), 40, 100),
        ('D', p_burn(200), 60, 400), ('E', p_io(4, 20, 120), 0, 40)]
PRIOS = {'A': 3, 'B': 1, 'C': 2, 'D': 4, 'E': 0}


def run_jobs(policy, jobs=JOBS):
    reset()
    K['policy'] = policy
    ts = [submit(n, s, a, e, PRIOS.get(n, 0)) for n, s, a, e in jobs]
    run()
    return ts


def demo():
    print('五个作业：A B C D 是纯计算（各约 600、300、100、400 拍），E 算一会儿睡一会儿（4 轮）')
    print('算法   平均响应  平均等待  平均周转  平均带权周转  切换次数')
    for p in ('FCFS', 'SJF', 'SRTN', 'HRRN', 'PRIO', 'RR', 'MLFQ'):
        ts = run_jobs(p)
        rows, avg = stats(ts)
        print(f'{p:<5}  {avg[0]:>8.0f}  {avg[1]:>8.0f}  {avg[2]:>8.0f}  {avg[3]:>12.2f}  {K["switches"]:>8}')
    for p in ('FCFS', 'RR'):
        run_jobs(p)
        print(f'{p} 的时间线（每格 25 拍）：{gantt(25)}')
    ts = run_jobs('SJF')
    print('短作业优先猜的下一段长度 τ：', '，'.join(f'{t["name"]} {t["tau"]:.0f}' for t in ts))
