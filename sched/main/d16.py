# 第 16 步新写的代码
# ---------- 第 16 步 · 页表 ----------
# 内存切成一页一页（256 个字一页），物理内存的一格叫“页框”。每个进程一张页表：页号 → 页框号。
# 程序的每一页可以放在任何一个空页框里，不用连在一起。地址 = 页号（高 8 位）+ 页内偏移（低 8 位）。
PAGE = 256
STACK_TOP = 0xC000                          # 栈从这里往下长
STACK_PAGES = 4                             # 栈先给 4 页（4 个线程各 256 字）
SHM_FRAME = SHM_PA >> 8                     # 第 9 步那一页共享内存，现在是每张页表里都有的一项
K.update(frames=deque(range(USER_LO >> 8, USER_HI >> 8)), fref={}, next_mm=1)


def pte_new(f, w=1):
    return {'v': 1, 'f': f, 'w': w, 'a': 0, 'd': 0, 't': 0, 'cow': 0, 'home': None, 'shared': 0}


def alloc_frame():
    if not K['frames']:
        return None
    f = K['frames'].popleft()
    K['fref'][f] = 1
    MEM[f << 8:(f + 1) << 8] = [0] * PAGE
    return f


def release_frame(f):
    K['fref'][f] -= 1
    if K['fref'][f] == 0:
        del K['fref'][f]
        K['frames'].append(f)


def new_mm():
    mm = {'id': K['next_mm'], 'pt': {}, 'users': 1, 'limit': STACK_TOP}
    K['next_mm'] += 1
    sh = pte_new(SHM_FRAME)
    sh['shared'] = 1
    mm['pt'][SHM_VA >> 8] = sh
    return mm


def walk(mm, vpn):
    """查页表（第 17 步会先查快表）"""
    return mm['pt'].get(vpn)


def xlate(va, kind):
    if CPU['mode'] == 'kernel':
        return va
    mm = K['cur']['mm']
    pte = walk(mm, va >> 8)
    if pte is None:
        raise Fault('越界', va)                 # 页表里根本没有这一页
    if not pte['v']:
        raise Fault('缺页', va)                 # 有这一页，可它现在不在内存里（第 19 步）
    if kind == 'w' and not pte['w']:
        raise Fault('写保护', va)
    pte['a'] = 1
    pte['t'] = CLK['now']
    if kind == 'w':
        pte['d'] = 1
    return (pte['f'] << 8) | (va & 0xFF)


def make_pcb(name, mm, pc):
    pid = K['next_pid']
    K['next_pid'] += 1
    t = {'pid': pid, 'name': name, 'state': 'new', 'ppid': 0, 'code': None, 'why': None,
         'regs': {'pc': pc, 'r': [0, 0, 0, 0, 0, 0, STACK_TOP, 0], 'f': (0, 0, 0, 0)},
         'mm': mm, 'cpu': 0, 'sys': 0, 'arrive': CLK['now'], 'start': None, 'end': None}
    PROCS[pid] = t
    set_state(t, 'ready')
    return t


def image_pages(prog):
    pages = {}
    for a, w in prog['mem'].items():
        pages.setdefault(a >> 8, [0] * PAGE)[a & 0xFF] = w
    return pages


def new_task(name, src, size=None):
    """建进程：程序的每一页各找一个空页框；栈也是几页；数据区（size 个字）先清零分好"""
    prog = asm(src)
    mm = new_mm()
    pages = image_pages(prog)
    if size:
        for vpn in range(max(pages) + 1, max(pages) + 1 + (size + PAGE - 1) // PAGE):
            pages.setdefault(vpn, [0] * PAGE)
    for vpn in range((STACK_TOP >> 8) - STACK_PAGES, STACK_TOP >> 8):
        pages[vpn] = [0] * PAGE
    if len(pages) > len(K['frames']):
        K['failed'] += 1
        return None
    for vpn, words in sorted(pages.items()):
        f = alloc_frame()
        MEM[f << 8:(f + 1) << 8] = words
        mm['pt'][vpn] = pte_new(f)
    return make_pcb(name, mm, prog['start'])


def free_mm(mm):
    mm['users'] -= 1
    if mm['users'] == 0:
        for pte in mm['pt'].values():
            if pte['v'] and not pte['shared']:
                release_frame(pte['f'])


_reset15 = reset


def reset():
    _reset15()
    K.update(frames=deque(range(USER_LO >> 8, USER_HI >> 8)), fref={}, next_mm=1)


def show_pt(t, limit=8):
    rows = sorted(t['mm']['pt'].items())
    return '，'.join(f'{vpn:02X}→{p["f"]:02X}' for vpn, p in rows[:limit] if p['v']) + ('……' if len(rows) > limit else '')


def demo():
    reset()
    K['policy'] = 'RR'
    a = spawn('A', p_count('a', 3), size=600)
    b = spawn('B', p_count('b', 3))
    print('A 的页表（页号→页框号）：', show_pt(a))
    print('B 的页表：', show_pt(b))
    for t, va in ((a, 0x0003), (b, 0x0003), (a, 0x0105), (a, 0xBFFF), (a, 0xD000), (b, 0xD000)):
        K['cur'] = t
        CPU['mode'] = 'user'
        pa = xlate(va, 'r')
        print(f'  {t["name"]} 的地址 {hx(va)}：页号 {va >> 8:02X}、偏移 {va & 255:02X} → 页框 {pa >> 8:02X} → 物理地址 {hx(pa)}')
    try:
        K['cur'] = a
        xlate(0x5000, 'r')
    except Fault as e:
        print(f'  A 的地址 5000：页表里没有第 50 页 → {e.kind}')
    CPU['mode'] = 'kernel'
    K['cur'] = None
    run()
    print('两个进程跑完：', console(), f' 空页框 {len(K["frames"])} 个（一共 {(USER_HI - USER_LO) >> 8} 个）')
