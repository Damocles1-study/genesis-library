# 第 19 步新写的代码
# ---------- 第 19 步 · 请求调页 ----------
# 建进程时一页也不放进内存：页表项先标成“不在”，记下这一页的内容从哪儿来（程序映像、全零、交换区）。
# 程序第一次碰到它，硬件报“缺页”；内核找一个空页框（没有就赶走一页），从磁盘读进来——这要等，进程先睡；
# 读好了叫醒它，把那条指令重做一遍。
DISK_LAT = 120                              # 从磁盘读或写一页要多少拍
K.update(swap={}, swap_next=0, faults=0, pageins=0, writebacks=0, fowner={}, fifo=deque(), flog=[], disk_free=0, repl='FIFO')


def set_frames(n):
    """只给用户程序 n 个页框（演示用：页框少了，才会有置换）"""
    K['frames'] = deque(range(USER_LO >> 8, (USER_LO >> 8) + n))


def new_task(name, src, size=None):
    prog = asm(src)
    mm = new_mm()
    pages = image_pages(prog)
    hi = max(pages) + 1
    for vpn, words in pages.items():
        p = pte_new(0)
        p['v'], p['home'] = 0, ('img', words)
        mm['pt'][vpn] = p
    extra = (size + PAGE - 1) // PAGE if size else 0
    for vpn in list(range(hi, hi + extra)) + list(range((STACK_TOP >> 8) - STACK_PAGES, STACK_TOP >> 8)):
        if vpn not in mm['pt']:
            p = pte_new(0)
            p['v'], p['home'] = 0, ('zero',)
            mm['pt'][vpn] = p
    return make_pcb(name, mm, prog['start'])


def victim():
    """挑一个页框赶走：这一步先用先进先出（第 20 步可以换）"""
    while K['fifo']:
        f = K['fifo'].popleft()
        if f in K['fowner'] and K['fref'].get(f) == 1:
            return f
    return None


def evict(f):
    mm, vpn = K['fowner'].pop(f)
    p = mm['pt'][vpn]
    if p['d'] or p['home'][0] != 'img':         # 改过的（或者本来就没有别处存着的）：写到交换区
        key = K['swap_next']
        K['swap_next'] += 1
        K['swap'][key] = MEM[f << 8:(f + 1) << 8]
        p['home'] = ('swap', key)
        K['writebacks'] += 1
        cost = DISK_LAT
    else:
        cost = 0                                # 没改过的程序页：直接扔掉，要用时再从程序映像读
    p['v'], p['a'], p['d'] = 0, 0, 0
    tlb_drop(mm, vpn)
    release_frame(f)
    return cost


def get_frame():
    f = alloc_frame()
    cost = 0
    if f is None:
        v = victim()
        if v is None:
            return None, 0
        cost = evict(v)
        f = alloc_frame()
    return f, cost


def page_in(t, vpn):
    """把 t 的第 vpn 页调进内存，返回要等多少拍（0 表示不用等磁盘）"""
    mm = t['mm']
    p = mm['pt'][vpn]
    f, cost = get_frame()
    if f is None:
        return None
    kind = p['home'][0]
    if kind == 'img':
        MEM[f << 8:(f + 1) << 8] = p['home'][1]
        cost += DISK_LAT
    elif kind == 'swap':
        MEM[f << 8:(f + 1) << 8] = K['swap'].pop(p['home'][1])
        cost += DISK_LAT
    p.update(v=1, f=f, a=1, d=0, t=CLK['now'], w=0 if p['cow'] else 1)   # 刚调进来：算它刚被用过
    if kind == 'swap':
        p['d'] = 1                              # 交换区里那份已经收走了，这一页只有内存里有
    K['fowner'][f] = (mm, vpn)
    if f in K['fifo']:
        K['fifo'].remove(f)
    K['fifo'].append(f)
    K['pageins'] += 1
    return cost


def disk_wait(cost):
    """磁盘一次只做一件事：排在前面的做完才轮到你"""
    start = max(CLK['now'], K['disk_free'])
    K['disk_free'] = start + cost
    return K['disk_free']


_handle_fault18 = handle_fault


def handle_fault(t, kind, va, sync=False):
    vpn = va >> 8
    p = t['mm']['pt'].get(vpn)
    if kind == '缺页' and p is not None:
        K['faults'] += 1
        src = {'img': '程序映像', 'zero': '全零页（清零就行）', 'swap': '交换区'}[p['home'][0]]
        cost = page_in(t, vpn)
        if cost is None:
            return False
        if len(K['flog']) < 6:
            K['flog'].append(f'{CLK["now"]:6d}  {t["name"]} 访问 {hx(va)}：缺页 → 第 {vpn:02X} 页从{src}调进页框 {p["f"]:02X}，{"要等磁盘 " + str(cost) + " 拍" if cost else "不用等磁盘"}')
        if cost and not sync:
            t['pagein_at'] = CLK['now']
            block(t, ('page', vpn))
            at(disk_wait(cost), 'wake', t)
            t['sleep_at'] = CLK['now']
        elif cost:
            charge(cost)
        return True
    return _handle_fault18(t, kind, va)


def uread(va):
    mode = CPU['mode']
    CPU['mode'] = 'user'
    try:
        for k in range(3):
            try:
                return pread(xlate(wrap(va), 'r'))
            except Fault as e:
                if not handle_fault(K['cur'], e.kind, e.addr, sync=True):
                    raise
        raise Fault('缺页', va)
    finally:
        CPU['mode'] = mode


def uwrite(va, v):
    mode = CPU['mode']
    CPU['mode'] = 'user'
    try:
        for k in range(3):
            try:
                pwrite(xlate(wrap(va), 'w'), v)
                return
            except Fault as e:
                if not handle_fault(K['cur'], e.kind, e.addr, sync=True):
                    raise
        raise Fault('缺页', va)
    finally:
        CPU['mode'] = mode


def free_mm(mm):
    mm['users'] -= 1
    if mm['users'] == 0:
        for p in mm['pt'].values():
            if p['shared']:
                continue
            if p['v']:
                if p['f'] in K['fowner'] and K['fowner'][p['f']][0] is mm:
                    del K['fowner'][p['f']]
                release_frame(p['f'])
            elif p['home'] and p['home'][0] == 'swap':
                K['swap'].pop(p['home'][1], None)


def copy_pte(p):
    q = dict(p)
    if not p['v'] and p['home'] and p['home'][0] == 'swap':     # 在交换区里的页：给孩子另存一份
        key = K['swap_next']
        K['swap_next'] += 1
        K['swap'][key] = list(K['swap'][p['home'][1]])
        q['home'] = ('swap', key)
    return q


_reset18 = reset


def reset():
    _reset18()
    K.update(swap={}, swap_next=0, faults=0, pageins=0, writebacks=0, fowner={}, fifo=deque(), flog=[], disk_free=0)


def p_touch(pages, rounds, work=10, write=True):
    """数据区有 pages 页，一页一页地碰（读、加一、写回去），转 rounds 圈"""
    return f'''
start:  SET r4, {rounds}
round:  SET r5, data
        LLI r3, {pages}
pg:     LW r1, 0(r5)
        ADDI r1, r1, 1
        {'SW r1, 0(r5)' if write else 'NOP'}
        LLI r2, {work}
w:      ADDI r2, r2, -1
        BNE w
        SET r2, 256
        ADD r5, r5, r2
        ADDI r3, r3, -1
        BNE pg
        ADDI r4, r4, -1
        BNE round
        SYS 0
        .org 0x100
data:   .word 0
'''


def p_hot(pages, rounds, work=10):
    """有“常用页”的程序：每碰一页别的，都先碰一下数据区的第一页"""
    return f'''
start:  SET r4, {rounds}
round:  SET r5, data
        LLI r3, {pages - 1}
pg:     SET r6, data
        LW r1, 0(r6)          ; 常用的那一页
        ADDI r1, r1, 1
        SW r1, 0(r6)
        SET r2, 256
        ADD r5, r5, r2
        LW r1, 0(r5)          ; 下一页
        ADDI r1, r1, 1
        SW r1, 0(r5)
        LLI r2, {work}
w:      ADDI r2, r2, -1
        BNE w
        ADDI r3, r3, -1
        BNE pg
        ADDI r4, r4, -1
        BNE round
        SYS 0
        .org 0x100
data:   .word 0
'''


def demo():
    reset()
    K['policy'] = 'RR'
    set_frames(8)
    t = spawn('甲', p_touch(10, 3), size=10 * PAGE)
    print(f'甲建好了：页表里有 {len(t["mm"]["pt"])} 项，在内存里的 {sum(1 for p in t["mm"]["pt"].values() if p["v"])} 项（只有共享页）')
    run()
    print('头几次缺页：')
    for line in K['flog']:
        print(line)
    print(f'只给 8 个页框，甲要碰 1 页程序 + 10 页数据，转 3 圈：缺页 {K["faults"]} 次，调入 {K["pageins"]} 次，写回交换区 {K["writebacks"]} 次')
    print(f'用了 {CLK["now"]} 拍，其中 CPU 闲着（大家都在等磁盘）{K["idle"]} 拍')
    reset()
    K['policy'] = 'RR'
    set_frames(8)
    a = spawn('甲', p_touch(10, 3), size=10 * PAGE)
    b = spawn('乙', p_burn(2000))
    run()
    print(f'再加一个只算不碰内存的乙：甲等磁盘的时候乙在跑，CPU 闲着的只剩 {K["idle"]} 拍（一共 {CLK["now"]} 拍）')
