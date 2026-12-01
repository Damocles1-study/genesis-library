# 第 18 步新写的代码
# ---------- 第 18 步 · 写时复制 ----------
# fork（22 号）复制出一个一模一样的子进程。可是不真的复制内存：父子的页表指向同样的页框，都标成“只读 + 写时复制”。
# 谁先写某一页，硬件报“写保护”；内核这才复制那一页给它，再让它把那条指令重做一遍。wait（24 号）等一个孩子结束。
K.update(cow_copies=0)


def handle_fault(t, kind, va):
    """能补救的访问错误：补好返回 True（那条指令会重做）；补不了返回 False"""
    pte = t['mm']['pt'].get(va >> 8)
    if kind == '写保护' and pte and pte['cow']:
        f = pte['f']
        if K['fref'][f] > 1:                     # 还有别人在用这一页框：给自己复制一份
            nf = alloc_frame()
            if nf is None:
                return False
            MEM[nf << 8:(nf + 1) << 8] = MEM[f << 8:(f + 1) << 8]
            release_frame(f)
            pte['f'] = nf
            fo = K.get('fowner')
            if fo is not None:                  # 第 19 步以后：记下新页框归谁
                if f in fo and fo[f][0] is t['mm']:
                    del fo[f]
                fo[nf] = (t['mm'], va >> 8)
                K['fifo'].append(nf)
            K['cow_copies'] += 1
        pte['w'], pte['cow'] = 1, 0             # 只剩自己了：直接改成可写
        tlb_drop(t['mm'], va >> 8)
        return True
    return False


def trap(t, ev):
    if ev[0] == 'sys':
        do_syscall(t, ev[1])
    elif ev[0] == 'fault':
        if not handle_fault(t, ev[1], ev[2]):
            kill(t, f'{WHY["fault"]} {hx(ev[2])}（{ev[1]}）')
    elif ev[0] in WHY:
        kill(t, f'{WHY[ev[0]]}（{dis(ev[1])}）')


def uread(va):
    mode = CPU['mode']
    CPU['mode'] = 'user'
    try:
        try:
            return pread(xlate(wrap(va), 'r'))
        except Fault as e:
            if handle_fault(K['cur'], e.kind, e.addr):
                return pread(xlate(wrap(va), 'r'))
            raise
    finally:
        CPU['mode'] = mode


def uwrite(va, v):
    mode = CPU['mode']
    CPU['mode'] = 'user'
    try:
        try:
            pwrite(xlate(wrap(va), 'w'), v)
        except Fault as e:
            if handle_fault(K['cur'], e.kind, e.addr):
                pwrite(xlate(wrap(va), 'w'), v)
            else:
                raise
    finally:
        CPU['mode'] = mode


def copy_pte(p):
    q = dict(p)
    return q


@syscall(22, 'fork')
def sys_fork(t):
    child = new_mm()
    for vpn, p in t['mm']['pt'].items():
        if p['shared']:
            continue
        if p['v']:
            p['w'], p['cow'] = 0, 1             # 父亲这一页也变成只读
            K['fref'][p['f']] += 1
            tlb_drop(t['mm'], vpn)
        child['pt'][vpn] = copy_pte(p)
    c = make_pcb(t['name'] + '子', child, CPU['pc'])
    c['regs'] = {'pc': CPU['pc'], 'r': CPU['r'][:], 'f': CPU['f']}
    c['regs']['r'][1] = 0                      # 孩子看到 fork 返回 0
    c['ppid'] = t['pid']
    c.update(tau=t.get('tau', 50), prio=t.get('prio', 0), level=0, burst=0, wait=0, slept=0)
    for fd, end in fds(t).items():             # 打开的东西也继承下来
        if end != CONSOLE:
            install(c, fd, end)
    sched_add(c)
    CPU['r'][1] = c['pid']                     # 父亲看到孩子的编号


@syscall(24, 'wait')
def sys_wait(t):
    want = CPU['r'][1]
    kids = [c for c in PROCS.values() if c['ppid'] == t['pid'] and not c.get('reaped')]
    if want != 0:
        kids = [c for c in kids if c['pid'] == want]
    if not kids:
        CPU['r'][1] = MASK
        return
    done = [c for c in kids if c['state'] == 'done']
    if done:
        c = done[0]
        c['reaped'] = True                     # 收走孩子的“尸体”（第二十八章：僵尸进程）
        CPU['r'][1] = c['pid']
        CPU['r'][2] = wrap(c['code'])
        return
    t['waitfor'] = want
    block(t, ('wait', want), retry=True)


_finish13 = finish


def finish(t, code, why=None):
    _finish13(t, code, why)
    p = PROCS.get(t['ppid'])
    if p and p['state'] == 'blocked' and p.get('blk') and p['blk'][0] == 'wait' and p['waitfor'] in (0, t['pid']):
        wake(p)


_reset17 = reset


def reset():
    _reset17()
    K.update(cow_copies=0)


P_FORK = '''
; 数据区有 4 页。fork 以后，孩子只改数据页的一个字；父亲等孩子结束，再看自己那一页变了没有
start:  SYS 22                ; fork
        CMP r1, r0
        BEQ child
        SYS 24                ; 父亲：wait(任意一个孩子)，r1 = 孩子编号，r2 = 退出码
        MOV r1, r2
        SYS 2                 ; 打印孩子的退出码
        SET r5, data
        LW r1, 0(r5)          ; 父亲看自己的数据页
        SYS 2
        LLI r1, 0
        SYS 0
child:  SET r5, data
        LLI r1, 99
        SW r1, 0(r5)          ; 孩子写数据页：触发写时复制
        LW r1, 0(r5)
        SYS 2                 ; 孩子看到 99
        LLI r1, 7
        SYS 0                 ; exit(7)
        .org 0x100
data:   .word 1
'''


def shared_frames():
    return sum(1 for f, n in K['fref'].items() if n > 1)


def demo():
    reset()
    K['policy'] = 'RR'
    p = spawn('父', P_FORK, size=4 * PAGE)
    used0 = (USER_HI - USER_LO) // PAGE - len(K['frames'])
    while not K['calls'].get('fork'):
        run(1)
    print(f'fork 刚做完：父子共用 {shared_frames()} 个页框，一共占 {(USER_HI - USER_LO) // PAGE - len(K["frames"])} 个（fork 之前 {used0} 个）')
    run()
    print('屏幕（孩子打印 99；父亲打印孩子的退出码 7，和自己那一页上原来的 1）：', console())
    print(f'写时复制真的复制了 {K["cow_copies"]} 页；孩子', PROCS[2]['state'], '，被父亲收走了：', PROCS[2].get('reaped'))
