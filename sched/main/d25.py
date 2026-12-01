# 第 25 步新写的代码
# ---------- 第 25 步 · 驱动程序 ----------
# 设备也是文件：/dev/console、/dev/null 是“设备文件”，索引节点里记着设备号；打开它，读写就交给设备开关表 DEVSW 里那个驱动。
# 磁盘驱动有一个请求队列：系统调用要读的块不在缓存里，进程就睡下；驱动一次做一个请求，做完发中断，叫醒它，再做下一个。
CYL = 32                                        # 每个柱面（磁道）32 块：块号 ÷ 32 就是柱面号
SEEK, ROT, XFER = 2, 8, 1                       # 每移一道 2 拍；平均等它转过来 8 拍；读一块 1 拍
DEVSW = {}
K.update(dq=[], dbusy=None, arm=0, dst={'req': 0, 'seek': 0, 'irq': 0, 'wait': 0}, io=None)


def driver(major, name, rd, wr):
    DEVSW[major] = {'name': name, 'read': rd, 'write': wr}


def con_rd(t, buf, n):
    return 0


def con_wr(t, buf, n):
    OUT.append(''.join(chr(uread(buf + i)) for i in range(n)))
    return n


driver(1, 'console', con_rd, con_wr)
driver(2, 'null', lambda t, b, n: 0, lambda t, b, n: n)      # 写进去的都扔掉，读永远是“结束”


def mkdev():
    kop(create, '/dev', T_DIR)
    for m, name in ((1, 'console'), (2, 'null')):
        kop(create, '/dev/' + name, T_DEV, m)


_sys_open22 = SYSCALLS[16][1]


@syscall(16, 'open')
def sys_open(t):
    ino = namei(read_str(CPU['r'][1]))
    if ino is not None and fs_type(ino) == T_DEV:
        m = get_major(ino)
        if m not in DEVSW:
            CPU['r'][1] = MASK
            return
        dev_open(t, m)
        return
    _sys_open22(t)


def dev_open(t, m):
    f = fds(t)
    fd = next(i for i in range(3, 64) if i not in f)
    f[fd] = ('dev', m)
    CPU['r'][1] = fd


_sys_read22 = SYSCALLS[17][1]
_sys_write22 = SYSCALLS[18][1]


@syscall(17, 'read')
def sys_read(t):
    end = fds(t).get(CPU['r'][1])
    if end and end[0] == 'dev':
        setret(t, DEVSW[end[1]]['read'](t, CPU['r'][2], CPU['r'][3]))
    else:
        _sys_read22(t)


def setret(t, v):
    """把系统调用的结果放进 r1；要是进程已经睡下了，就放进它卡片里存着的 r1"""
    if t['state'] == 'running':
        CPU['r'][1] = wrap(v)
    elif not t.get('blk') or t['blk'][0] not in ('tty', 'lp-open'):
        t['regs']['r'][1] = wrap(v)


@syscall(18, 'write')
def sys_write(t):
    end = fds(t).get(CPU['r'][1])
    if end and end[0] == 'dev':
        setret(t, DEVSW[end[1]]['write'](t, CPU['r'][2], CPU['r'][3]))
    else:
        _sys_write22(t)


_close_fd22 = close_fd


def close_fd(t, fd):
    end = fds(t).get(fd)
    if end and end[0] == 'dev':
        fds(t).pop(fd)
        dev_close(t, end[1])
        return True
    return _close_fd22(t, fd)


def dev_close(t, m):
    pass


_install22 = install


def install(t, fd, end):
    if end[0] == 'dev':
        fds(t)[fd] = end
    else:
        _install22(t, fd, end)


_disk_rd24 = disk_rd
_disk_wr24 = disk_wr


def disk_rd(b):
    if K['io'] is not None:
        K['io'].append(b)                       # 这次系统调用真的碰了磁盘：记下来，等会儿让进程去等
    return _disk_rd24(b)


def disk_wr(b, data):
    if K['io'] is not None:
        K['io'].append(b)
    _disk_wr24(b, data)


def pick_req():
    """从请求队列里挑下一个（这一步先来先服务；第 27 步可以换）。返回 (请求, 磁头要移几道)"""
    r = K['dq'][0]
    return r, abs(r['cyl'] - K['arm'])


def disk_submit(t, blocks):
    K['dq'].append({'t': t, 'blk': blocks[0], 'cyl': blocks[0] // CYL, 'n': len(blocks), 'at': CLK['now']})
    disk_kick()


def disk_kick():
    if K['dbusy'] is not None or not K['dq']:
        return
    r, dist = pick_req()
    K['dq'].remove(r)
    cost = SEEK * dist + ROT + XFER * r['n']
    K['arm'] = r['cyl']
    K['dbusy'] = r
    K['dst']['req'] += 1
    K['dst']['seek'] += dist
    at(CLK['now'] + cost, 'disk', r)


def disk_done(r):
    """磁盘中断：这个请求做完了"""
    K['dbusy'] = None
    K['dst']['irq'] += 1
    K['dst']['wait'] += CLK['now'] - r['at']
    t = r['t']
    if t and t['state'] == 'blocked':
        t['slept'] += CLK['now'] - t.get('sleep_at', CLK['now'])
        wake(t)
    disk_kick()


def on_event(kind, x):
    """不是进程的事件：交给对应的处理程序（第 26 步再加键盘和打印机）"""
    if kind == 'disk':
        disk_done(x)
        return True
    return False


def before_tick():
    while K['events'] and K['events'][0][0] <= CLK['now']:
        time, s, kind, t = heapq.heappop(K['events'])
        if on_event(kind, t):
            continue
        if t['state'] == 'done':
            continue
        if kind == 'wake':
            t['slept'] += CLK['now'] - t['sleep_at']
        sched_add(t)
        cur = K['cur']
        if cur is not None and cur['state'] == 'running' and preempt_on_arrival(t, cur):
            deschedule(cur, 'ready')


_do_syscall2 = do_syscall


def do_syscall(t, n):
    K['io'] = []
    _do_syscall2(t, n)
    blocks = K['io']
    K['io'] = None
    if blocks and t['state'] == 'running':      # 碰了磁盘：去睡觉，等驱动做完叫醒
        t['sleep_at'] = CLK['now']
        block(t, ('disk', blocks[0]))
        disk_submit(t, blocks)


_reset24 = reset


def reset():
    _reset24()
    K.update(dq=[], dbusy=None, arm=0, dst={'req': 0, 'seek': 0, 'irq': 0, 'wait': 0}, io=None)


def p_readfile(path, chunk=64):
    """把一个文件一块一块读完（读到的不打印），最后打印一共读了几个字"""
    return f'''
start:  SET r1, path
        LLI r2, 1
        SYS 16
        MOV r4, r1            ; 文件描述符
        LLI r5, 0             ; 一共读了几个字
rl:     MOV r1, r4
        SET r2, buf
        LLI r3, {chunk}
        SYS 17
        CMP r1, r0
        BEQ done
        ADD r5, r5, r1
        B rl
done:   MOV r1, r5
        SYS 2
        SYS 0
path:   .str "{path}"
buf:    .space {chunk}
'''


P_DEVS = '''
; 往 /dev/null 写一句话（被扔掉），再往 /dev/console 写一句
start:  SET r1, nul
        LLI r2, 2
        SYS 16
        SET r2, msg1
        LLI r3, 5
        SYS 18
        SET r1, con
        LLI r2, 2
        SYS 16
        SET r2, msg2
        LLI r3, 6
        SYS 18
        SYS 0
nul:    .str "/dev/null"
con:    .str "/dev/console"
msg1:   .str "没人看得见"
msg2:   .str "设备也是文件"
'''


def setup_fs():
    reset()
    mkfs()
    mkdev()
    kop(create, '/home', T_DIR)


def demo():
    setup_fs()
    K['policy'] = 'RR'
    spawn('设备', P_DEVS)
    run()
    print('屏幕上：', console(), ' （写到 /dev/null 的那句被扔掉了）')
    print('设备开关表：', '，'.join(f'{m} {d["name"]}' for m, d in sorted(DEVSW.items())))
    kop(kwrite, '/home/长文', '岛' * 40 * BLOCK)
    sync()
    K['bc'].clear()
    for b in (False, True):
        reset()
        K['bc'].clear()
        K['policy'] = 'RR'
        a = spawn('读', p_readfile('/home/长文'))
        c = spawn('算', p_burn(3000)) if b else None
        run()
        print(f'{"再加一个只算的进程：" if b else "只有一个读文件的进程："}屏幕 {console().strip()}；一共 {CLK["now"]} 拍，CPU 闲着 {K["idle"]} 拍；'
              f'磁盘请求 {K["dst"]["req"]} 个、中断 {K["dst"]["irq"]} 次；读进程睡了 {a["slept"]} 拍')
