# 第 8 步新写的代码
# ---------- 第 8 步 · 公平调度 ----------
# 像 Linux 的 CFS 那样：每个进程有一个“虚拟运行时间” vruntime，谁的最少就让谁跑。
# nice 值越大越“客气”，权重越小，vruntime 涨得越快，分到的 CPU 就越少。
LATENCY = 200                                   # 调度周期：每个就绪的进程在这么长时间里至少跑一次
MIN_GRAN = 20                                   # 时间片最短不少于这么多


def weight(nice):
    """Linux 用一张表：nice 每加 1，权重约除以 1.25；nice 0 是 1024"""
    return round(1024 / 1.25 ** nice)


def min_vruntime():
    vs = [t['vr'] for t in K['ready']] + ([K['cur']['vr']] if K['cur'] else [])
    return min(vs) if vs else K.get('minvr', 0)


def sched_add(t):
    set_state(t, 'ready')
    t['rq_at'] = CLK['now']
    if K['policy'] == 'CFS':
        t.setdefault('vr', 0.0)
        floor = K.get('minvr', 0.0) - LATENCY / 2   # 睡久了回来，也不许拿一大笔“欠账”插队
        t['vr'] = max(t['vr'], floor)
    K['ready'].append(t)


def key(t):
    p = K['policy']
    if p == 'CFS':
        return (t['vr'], t['rq_at'])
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
    return (t['rq_at'], t['pid'])


def quantum(t):
    p = K['policy']
    if p == 'CFS':
        total = sum(weight(x.get('nice', 0)) for x in K['ready']) + weight(t.get('nice', 0))
        return max(MIN_GRAN, LATENCY * weight(t.get('nice', 0)) // total)
    if p == 'RR':
        return QUANTUM
    if p == 'MLFQ':
        return MLFQ_Q[t['level']]
    return None


def preempt_on_arrival(new, cur):
    p = K['policy']
    if p == 'CFS':
        return new['vr'] + MIN_GRAN < cur['vr']
    if p == 'SRTN':
        return remaining(new) < remaining(cur)
    if p == 'PRIO':
        return new['prio'] < cur['prio']
    if p == 'MLFQ':
        return new['level'] < cur['level']
    return False


def tick(t):
    CLK['now'] += 1
    t['cpu'] += 1
    t['burst'] += 1
    K['slice'] += 1
    if K['policy'] == 'CFS':
        t['vr'] = t.get('vr', 0.0) + 1024 / weight(t.get('nice', 0))
        K['minvr'] = min_vruntime()


@syscall(10, 'nice')
def sys_nice(t):
    t['nice'] = max(-20, min(19, signed(CPU['r'][1])))


def share(ts, upto):
    """每个进程在 upto 拍以前用了多少 CPU"""
    used = {t['name']: 0 for t in ts}
    for name, a, b in K['tl']:
        if name in used:
            used[name] += max(0, min(b or upto, upto) - min(a, upto))
    return used


def demo():
    print('三个一直算的进程，nice 分别是 0、0、5：')
    reset()
    K['policy'] = 'CFS'
    ts = [submit(n, p_burn(9000), 0, 100) for n in 'ABC']
    ts[2]['nice'] = 5
    run(6000)
    used = share(ts, 6000)
    tot = sum(used.values())
    for t in ts:
        print(f'  {t["name"]}  nice {t.get("nice", 0):>2}  权重 {weight(t.get("nice", 0)):>4}  前 6000 拍用了 {used[t["name"]] / tot:.0%}')
    print('  按权重算应该是', '、'.join(f'{w / (1024 * 2 + weight(5)):.0%}' for w in (1024, 1024, weight(5))))
    print('再加一个常常睡觉的“打字”进程 E（算 20 拍、睡 120 拍，十轮）：')
    for p in ('RR', 'CFS'):
        reset()
        K['policy'] = p
        jobs = [submit(n, p_burn(1500), 0, 100) for n in 'ABC']
        e = submit('E', p_io(10, 10, 120), 0, 20)
        run()
        print(f'  {p:<4} E 平均每次醒来等 {e["wait"] / e["runs"]:>5.1f} 拍才上 CPU，E 在 {e["end"]} 拍结束；时间线 {gantt(60)[:60]}')
