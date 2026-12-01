# 第 21 步新写的代码
# ---------- 第 21 步 · 工作集和抖动 ----------
# 进程越多，每个分到的页框越少；少到装不下各自最近常用的那几页（工作集），大家就不停地缺页、等磁盘，CPU 反而闲下来：这叫抖动。
# 办法是中级调度：内核估计每个进程的工作集，总和超过页框数，就先把一些进程挂起，等别人做完再放它进来。
K.update(ws=False, susp=deque(), ws_est={})


def ws_size(t, delta):
    """最近 delta 拍里碰过的页有几个（工作集的大小）"""
    return sum(1 for p in t['mm']['pt'].values() if p['v'] and not p['shared'] and p['t'] >= CLK['now'] - delta)


def admit(t):
    """工作集模式下：放进来以后大家的工作集加起来会不会超过页框数？"""
    if not K['ws']:
        return True
    active = [x for x in PROCS.values() if x['state'] in ('ready', 'running', 'blocked') and x is not t]
    need = sum(K['ws_est'].get(x['pid'], 0) for x in active) + K['ws_est'].get(t['pid'], 0)
    return need <= K['nframes']


def spawn(name, src, est=100, prio=0, size=None, ws=None):
    t = new_task(name, src, size)
    if not t:
        return None
    t.update(tau=est, prio=prio, level=0, burst=0, wait=0, slept=0)
    K['ws_est'][t['pid']] = ws or ((size or 0) // PAGE + 2)
    if admit(t):
        sched_add(t)
    else:
        set_state(t, 'suspended')               # 先挂起：在外面等
        K['susp'].append(t)
    return t


_finish18 = finish


def finish(t, code, why=None):
    _finish18(t, code, why)
    while K['susp'] and admit(K['susp'][0]):    # 有人做完了，看看能不能放一个进来
        sched_add(K['susp'].popleft())


def set_frames(n):
    K['frames'] = deque(range(USER_LO >> 8, (USER_LO >> 8) + n))
    K['nframes'] = n


_reset20 = reset


def reset():
    _reset20()
    K.update(susp=deque(), ws_est={}, hand=0)


def thrash(n, ws_mode, frames=24, pages=6):
    reset()
    K['policy'] = 'RR'
    K['repl'] = 'LRU'
    K['ws'] = ws_mode
    set_frames(frames)
    for i in range(n):
        spawn('进' + str(i), p_touch(pages, 6, work=20), size=pages * PAGE, ws=pages + 1)
    run(2000000)
    busy = CLK['now'] - K['idle']
    return busy / CLK['now'], K['faults'], CLK['now']


def demo():
    print('24 个页框；每个进程常用 6 页数据 + 1 页程序，转 6 圈。进程越来越多：')
    print('  进程数   CPU 利用率   缺页次数    一共多少拍')
    for n in (1, 2, 3, 4, 5, 6, 8):
        u, f, T = thrash(n, False)
        print(f'  {n:>5}    {u:>8.1%}   {f:>7}   {T:>9}')
    print('打开工作集控制（工作集加起来超过 24 页，后来的先挂起）：')
    for n in (4, 6, 8):
        u, f, T = thrash(n, True)
        print(f'  {n:>5}    {u:>8.1%}   {f:>7}   {T:>9}')
    reset()
    K['policy'] = 'RR'
    K['repl'] = 'LRU'
    set_frames(24)
    t = spawn('甲', p_touch(6, 6, work=20), size=6 * PAGE)
    run(4000)
    print(f'跑到第 4000 拍时，甲最近 1000 拍的工作集是 {ws_size(t, 1000)} 页，最近 100 拍是 {ws_size(t, 100)} 页')
