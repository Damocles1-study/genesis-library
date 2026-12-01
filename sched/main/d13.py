# 第 13 步新写的代码
# ---------- 第 13 步 · 管道 ----------
# 每个进程有一张“文件描述符表”：0 和 1 是控制台，3 往后是打开的东西。
# 管道是内核里的一个有界缓冲区：SYS 17 read(fd, buf, n)、SYS 18 write(fd, buf, n)、SYS 19 close(fd)、SYS 20 pipe(两个格子的地址)。
# 缓冲区空了，读的人睡；满了，写的人睡。睡醒以后，这次系统调用重做一遍。
PIPE_CAP = 8
CONSOLE = ('con',)


def fds(t):
    return t.setdefault('fds', {0: CONSOLE, 1: CONSOLE})


def new_pipe():
    return {'buf': deque(), 'readers': 0, 'writers': 0, 'rq': deque(), 'wq': deque(), 'blocks': 0}


def wake_all(q):
    while q:
        wake(q.popleft())


def install(t, fd, end):
    kind, p = end
    fds(t)[fd] = end
    p['readers' if kind == 'pr' else 'writers'] += 1


def connect_pipe(writer, wfd, reader, rfd):
    """内核替两个进程接好一根管道（第二十八章的外壳会用 fork 做这件事）"""
    p = new_pipe()
    install(writer, wfd, ('pw', p))
    install(reader, rfd, ('pr', p))
    return p


def close_fd(t, fd):
    end = fds(t).pop(fd, None)
    if end is None or end == CONSOLE:
        return end is not None
    kind, p = end[0], end[1]
    if kind == 'pr':
        p['readers'] -= 1
        wake_all(p['wq'])                          # 读的人没了：写的人醒来会发现
    elif kind == 'pw':
        p['writers'] -= 1
        wake_all(p['rq'])                          # 写的人没了：读的人醒来读到“结束”
    return True


@syscall(17, 'read')
def sys_read(t):
    fd, buf, n = CPU['r'][1], CPU['r'][2], CPU['r'][3]
    end = fds(t).get(fd)
    if end is None or end[0] == 'pw':
        CPU['r'][1] = MASK
        return
    if end == CONSOLE:
        CPU['r'][1] = 0                            # 键盘还没接上（第二十六章）
        return
    p = end[1]
    if not p['buf']:
        if p['writers'] == 0:
            CPU['r'][1] = 0                        # 读到“结束”
            return
        p['rq'].append(t)
        p['blocks'] += 1
        block(t, ('pipe-read', fd), retry=True)
        return
    k = 0
    while k < n and p['buf']:
        uwrite(buf + k, p['buf'].popleft())
        k += 1
    wake_all(p['wq'])
    CPU['r'][1] = k


@syscall(18, 'write')
def sys_write(t):
    fd, buf, n = CPU['r'][1], CPU['r'][2], CPU['r'][3]
    end = fds(t).get(fd)
    if end is None or end[0] == 'pr':
        CPU['r'][1] = MASK
        return
    if end == CONSOLE:
        OUT.append(''.join(chr(uread(buf + i)) for i in range(n)))
        CPU['r'][1] = n
        return
    p = end[1]
    if p['readers'] == 0:
        CPU['r'][1] = MASK                         # 没人读了：写失败（Unix 上还会收到 SIGPIPE）
        return
    space = PIPE_CAP - len(p['buf'])
    if space == 0:
        p['wq'].append(t)
        p['blocks'] += 1
        block(t, ('pipe-write', fd), retry=True)
        return
    k = min(n, space)
    for i in range(k):
        p['buf'].append(uread(buf + i))
    wake_all(p['rq'])
    CPU['r'][1] = k


@syscall(19, 'close')
def sys_close(t):
    CPU['r'][1] = 0 if close_fd(t, CPU['r'][1]) else MASK


@syscall(20, 'pipe')
def sys_pipe(t):
    p = new_pipe()
    f = fds(t)
    r = next(i for i in range(3, 64) if i not in f)
    install(t, r, ('pr', p))
    w = next(i for i in range(3, 64) if i not in f)
    install(t, w, ('pw', p))
    uwrite(CPU['r'][1], r)
    uwrite(CPU['r'][1] + 1, w)


_finish10 = finish


def finish(t, code, why=None):
    for fd in list(fds(t)):                        # 进程结束：内核替它关掉所有打开的东西
        close_fd(t, fd)
    _finish10(t, code, why)


P_WRITER = '''
; 把一句话分几次写进 3 号（管道的写端），每次最多 5 个字
start:  SET r5, msg
        SET r4, 16            ; 一共 16 个字
wl:     LLI r1, 3
        MOV r2, r5
        LLI r3, 5
        CMP r4, r3
        BGE full
        MOV r3, r4            ; 不到 5 个就写剩下的
full:   SYS 18                ; write(3, r5, r3) → r1 = 写进去几个
        ADD r5, r5, r1
        SUB r4, r4, r1
        BNE wl
        LLI r1, 3
        SYS 19                ; close(3)：我写完了
        LLI r1, 0
        SYS 0
msg:    .str "你好，我从管道那头来，一路很挤。"
'''

P_READER = '''
; 从 3 号（管道的读端）一次读最多 4 个字，原样写到 1 号（屏幕），读到 0 个就结束
start:
rl:     LLI r1, 3
        SET r2, buf
        LLI r3, 4
        SYS 17                ; read(3, buf, 4) → r1 = 读到几个
        CMP r1, r0
        BEQ done
        MOV r3, r1
        LLI r1, 1
        SET r2, buf
        SYS 18                ; write(1, buf, 读到的个数)
        LLI r1, '|'
        SYS 1                 ; 每读一次画一道竖线
        B rl
done:   LLI r1, 0
        SYS 0
buf:    .space 4
'''


def demo():
    reset()
    K['policy'] = 'RR'
    w = spawn('写', P_WRITER)
    r = spawn('读', P_READER)
    p = connect_pipe(w, 3, r, 3)
    run()
    print('读的那头收到（竖线是每次 read 的分界）：')
    print(' ', console())
    print(f'  管道只有 {PIPE_CAP} 格；有人因为管道空或满睡了 {p["blocks"]} 次；read 调用 {K["calls"].get("read", 0)} 次')
    print(f'  写的人退出码 {w["code"]}，读的人退出码 {r["code"]}；管道两头都关了：读者 {p["readers"]}，写者 {p["writers"]}')
