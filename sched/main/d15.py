# 第 15 步新写的代码
# ---------- 第 15 步 · 动态分区 ----------
# 不再切成一样大的 4096 字分区：进程要多大就给多大。用户区里的空闲块记在 HOLES 里（起点, 大小），
# 按 K['fit'] 选：first 首次适应、next 邻近适应、best 最佳适应、worst 最坏适应。实在放不下，就“紧凑”：把大家挪到一头。
HOLES = [[USER_LO, USER_HI - USER_LO]]
K.update(fit='first', rover=USER_LO, compactions=0, failed=0)


def mem_alloc(size):
    fit = K['fit']
    cands = [h for h in HOLES if h[1] >= size]
    if not cands:
        return None
    if fit == 'best':
        h = min(cands, key=lambda h: (h[1], h[0]))
    elif fit == 'worst':
        h = max(cands, key=lambda h: (h[1], -h[0]))
    elif fit == 'next':                         # 从上次放下的地方往后找，找到头再从头找
        later = [x for x in cands if x[0] >= K['rover']]
        h = later[0] if later else cands[0]
    else:
        h = cands[0]
    start = h[0]
    h[0] += size
    h[1] -= size
    if h[1] == 0:
        HOLES.remove(h)
    K['rover'] = start + size
    return start


def mem_free(start, size):
    """还回一块：插进空闲表，和前后相邻的空闲块合并"""
    HOLES.append([start, size])
    HOLES.sort()
    i = 0
    while i < len(HOLES) - 1:
        a, b = HOLES[i], HOLES[i + 1]
        if a[0] + a[1] == b[0]:
            a[1] += b[1]
            HOLES.pop(i + 1)
        else:
            i += 1


def compact():
    """紧凑：把还活着的进程一个挨一个挪到用户区的开头，空闲合成一大块"""
    mms = []
    for t in PROCS.values():
        if t['state'] != 'done' and t['mm'] not in mms:
            mms.append(t['mm'])
    mms.sort(key=lambda m: m['base'])
    at = USER_LO
    for mm in mms:
        if mm['base'] != at:
            MEM[at:at + mm['limit']] = MEM[mm['base']:mm['base'] + mm['limit']]
            mm['base'] = at                     # 程序里的地址不变，只改基址寄存器
        at += mm['limit']
    HOLES[:] = [[at, USER_HI - at]] if at < USER_HI else []
    K['compactions'] += 1


def new_task(name, src, size=None):
    prog = asm(src)
    need = max(prog['mem']) + 1 + 512            # 程序 + 至少 512 字的栈
    size = max(size or 0, need)
    size = (size + 15) // 16 * 16
    base = mem_alloc(size)
    if base is None and sum(h[1] for h in HOLES) >= size:
        compact()
        base = mem_alloc(size)
    if base is None:
        K['failed'] += 1
        return None
    MEM[base:base + size] = [0] * size
    load_prog(prog, base)
    pid = K['next_pid']
    K['next_pid'] += 1
    t = {'pid': pid, 'name': name, 'state': 'new', 'ppid': 0, 'code': None, 'why': None,
         'regs': {'pc': prog['start'], 'r': [0, 0, 0, 0, 0, 0, size, 0], 'f': (0, 0, 0, 0)},
         'mm': {'base': base, 'limit': size, 'users': 1},
         'cpu': 0, 'sys': 0, 'arrive': CLK['now'], 'start': None, 'end': None}
    PROCS[pid] = t
    set_state(t, 'ready')
    return t


def free_mm(mm):
    mm['users'] -= 1
    if mm['users'] == 0:
        mem_free(mm['base'], mm['limit'])


def spawn(name, src, est=100, prio=0, size=None):
    t = new_task(name, src, size)
    if t:
        t.update(tau=est, prio=prio, level=0, burst=0, wait=0, slept=0)
        sched_add(t)
    return t


_reset14 = reset


def reset():
    _reset14()
    HOLES[:] = [[USER_LO, USER_HI - USER_LO]]
    K.update(rover=USER_LO, compactions=0, failed=0)


def holes_str():
    return ' '.join(f'[{hx(s)} {sz}]' for s, sz in HOLES)


# 一串申请和释放（单位：字）。用户区一共 57344 字
REQS = [('A', 6000), ('B', 2000), ('C', 14000), ('D', 2000), ('E', 9000), ('F', 2000), ('G', 12000),
        ('-A', 0), ('-C', 0), ('-E', 0), ('H', 5000), ('I', 9000), ('J', 14000), ('K', 6000)]


def alloc_trace(fit, show=False):
    reset()
    K['fit'] = fit
    where, fails = {}, []
    for name, size in REQS:
        if name[0] == '-':
            s, sz = where.pop(name[1:])
            mem_free(s, sz)
        else:
            s = mem_alloc(size)
            if s is None:
                fails.append(name)
            else:
                where[name] = (s, size)
        if show:
            print(f'  {name:>3} {size or "":>6}  空闲块：{holes_str()}')
    return fails, len(HOLES), sum(h[1] for h in HOLES)


def demo():
    print('首次适应，一步一步：')
    alloc_trace('first', show=True)
    print('同一串申请，四种算法：')
    for fit, cn in (('first', '首次'), ('next', '邻近'), ('best', '最佳'), ('worst', '最坏')):
        fails, n, free = alloc_trace(fit)
        print(f'  {cn}适应：放不下的 {",".join(fails) or "无"}；最后剩 {n} 个空闲块，一共 {free} 字')
    reset()
    K['policy'] = 'RR'
    a = spawn('A', p_count('a', 3), size=20000)
    b = spawn('B', p_count('b', 3), size=20000)
    c = spawn('C', p_count('c', 3), size=15000)
    finish(a, 0)
    finish(c, 0)
    print(f'A、C 先走了，空闲块：{holes_str()}；B 在 {hx(b["mm"]["base"])}')
    d = spawn('D', p_count('d', 3), size=30000)
    print(f'来一个要 30000 字的 D：哪一块都不够大，可加起来够。紧凑以后 B 挪到了 {hx(b["mm"]["base"])}，D 放在 {hx(d["mm"]["base"])}')
    run()
    print('B 和 D 照样跑完：', console())
