# 第 26 步新写的代码
# ---------- 第 26 步 · 缓冲和假脱机 ----------
# 键盘：每按一个键来一次中断，字放进一个环形缓冲区（32 格）；按回车，凑满一行，才叫醒在读键盘的进程。退格可以改。
# 打印机：很慢，一次只能给一个人用。不假脱机，第二个人要等第一个人打完；假脱机时，大家“打印”其实是写进 /spool 下的一个文件，
# 关掉文件就算交差，打印守护者再一个一个慢慢打。34 号系统调用：键盘改成“来一个字给一个字”（raw）。
TTY_CAP = 32
LP_CHAR = 15                                    # 打印机打一个字要 15 拍
K.update(tty={'buf': deque(), 'lines': 0, 'raw': False, 'rq': deque(), 'lost': 0},
         lp_owner=None, lp_q=deque(), paper=[], spool=False, spoolq=deque(), lp_busy=False, jobs=0)


def type_keys(text, start, gap=40):
    """模拟有人在键盘上打字：从 start 拍开始，每 gap 拍按一个键"""
    for i, ch in enumerate(text):
        at(start + i * gap, 'key', ch)


def key_in(ch):
    """键盘中断处理程序"""
    tty = K['tty']
    if tty['raw']:
        if len(tty['buf']) < TTY_CAP:
            tty['buf'].append(ch)
        else:
            tty['lost'] += 1
        wake_all(tty['rq'])
        return
    if ch == '\b':
        if tty['buf'] and tty['buf'][-1] not in '\n\x04':
            tty['buf'].pop()
            OUT.append('\b')
        return
    if len(tty['buf']) >= TTY_CAP:
        tty['lost'] += 1                        # 缓冲区满了：这个键丢了
        return
    tty['buf'].append(ch)
    if ch != '\x04':
        OUT.append(ch)                          # 回显
    if ch in '\n\x04':
        tty['lines'] += 1
        wake_all(tty['rq'])


def tty_read(t, buf, n):
    tty = K['tty']
    if tty['raw']:
        if not tty['buf']:
            tty['rq'].append(t)
            block(t, ('tty',), retry=True)
            return 0
        k = 0
        while k < n and tty['buf']:
            uwrite(buf + k, ord(tty['buf'].popleft()))
            k += 1
        return k
    if tty['lines'] == 0:
        tty['rq'].append(t)
        block(t, ('tty',), retry=True)          # 一整行还没打完：睡
        return 0
    k = 0
    while k < n and tty['buf']:
        ch = tty['buf'].popleft()
        if ch == '\x04':
            tty['lines'] -= 1
            break
        uwrite(buf + k, ord(ch))
        k += 1
        if ch == '\n':
            tty['lines'] -= 1
            break
    return k


def con_rd(t, buf, n):
    return tty_read(t, buf, n)


driver(1, 'console', con_rd, con_wr)
_sys_read25 = SYSCALLS[17][1]


@syscall(17, 'read')
def sys_read(t):
    end = fds(t).get(CPU['r'][1])
    if end == CONSOLE:
        r = tty_read(t, CPU['r'][2], CPU['r'][3])
        if t['state'] == 'running':
            CPU['r'][1] = r
    else:
        _sys_read25(t)


@syscall(34, 'ttyraw')
def sys_ttyraw(t):
    K['tty']['raw'] = bool(CPU['r'][1])


def lp_rd(t, buf, n):
    return 0


def lp_wr(t, buf, n):
    """不假脱机：打印机直接打，进程等它打完"""
    K['paper'].append(''.join(chr(uread(buf + i)) for i in range(n)))
    t['sleep_at'] = CLK['now']
    block(t, ('printer',))
    at(CLK['now'] + n * LP_CHAR, 'wake', t)
    return n


driver(3, 'lp', lp_rd, lp_wr)


def dev_open(t, m):
    if m == 3 and K['spool']:                   # 假脱机：给它一个 /spool 下的文件
        K['jobs'] += 1
        path = f'/spool/j{K["jobs"]}'
        kop(create, path, T_FILE)
        e = {'ino': namei(path), 'off': 0, 'mode': O_WRITE, 'ref': 1, 'spool': path}
        K['oft'].append(e)
        f = fds(t)
        fd = next(i for i in range(3, 64) if i not in f)
        f[fd] = ('file', e)
        CPU['r'][1] = fd
        return
    if m == 3:
        if K['lp_owner'] not in (None, t['pid']):      # 打印机是独占设备：有人在用，就排队
            K['lp_q'].append(t)
            block(t, ('lp-open',), retry=True)
            return
        K['lp_owner'] = t['pid']
    f = fds(t)
    fd = next(i for i in range(3, 64) if i not in f)
    f[fd] = ('dev', m)
    CPU['r'][1] = fd


def dev_close(t, m):
    if m == 3 and K['lp_owner'] == t['pid']:
        K['lp_owner'] = None
        wake_all(K['lp_q'])


_close_fd25 = close_fd


def close_fd(t, fd):
    end = fds(t).get(fd)
    if end and end[0] == 'file' and end[1].get('spool') and end[1]['ref'] == 1:
        K['spoolq'].append(end[1]['spool'])     # 关掉假脱机文件：交给打印守护者
        lp_daemon()
    return _close_fd25(t, fd)


def lp_daemon():
    """打印守护者：打印机空着、又有排队的作业，就开始打下一个"""
    if K['lp_busy'] or not K['spoolq']:
        return
    path = K['spoolq'].popleft()
    text = kread(path)
    K['lp_busy'] = True
    K['paper'].append('')
    for i, ch in enumerate(text):
        at(CLK['now'] + (i + 1) * LP_CHAR, 'print', (ch, path, i == len(text) - 1))


_on_event25 = on_event


def on_event(kind, x):
    if kind == 'key':
        key_in(x)
        return True
    if kind == 'print':
        ch, path, last = x
        K['paper'][-1] += ch
        if last:
            kop(unlink, path)
            K['lp_busy'] = False
            K['lp_done'] = CLK['now']
            lp_daemon()
        return True
    return _on_event25(kind, x)


_reset25 = reset


def reset():
    _reset25()
    K.update(tty={'buf': deque(), 'lines': 0, 'raw': False, 'rq': deque(), 'lost': 0},
             lp_owner=None, lp_q=deque(), paper=[], spoolq=deque(), lp_busy=False, jobs=0, lp_done=0)


def setup_fs():
    reset()
    mkfs()
    mkdev()
    kop(create, '/home', T_DIR)
    kop(create, '/spool', T_DIR)
    kop(create, '/dev/lp', T_DEV, 3)


P_LINE = '''
; 读一行键盘，再说一遍
start:  LLI r1, 0
        SET r2, buf
        LLI r3, 30
        SYS 17                ; read(0, buf, 30)：一行没打完就睡
        MOV r4, r1
        SET r1, msg
        SYS 3
        LLI r1, 1
        SET r2, buf
        MOV r3, r4
        SYS 18
        SYS 0
msg:    .str "你打的是："
buf:    .space 30
'''


def p_print(text):
    return f'''
; 打开打印机，打一段字，关掉，再在屏幕上说一声
start:  SET r1, lp
        LLI r2, 2
        SYS 16
        MOV r4, r1
        SET r2, doc
        LLI r3, {len(text)}
        SYS 18
        MOV r1, r4
        SYS 19
        SET r1, ok
        SYS 3
        SYS 0
lp:     .str "/dev/lp"
doc:    .str "{text}"
ok:     .str "[我打完了]"
'''


def demo():
    setup_fs()
    K['policy'] = 'RR'
    spawn('读行', P_LINE)
    type_keys('helo\blo wro\b\borld\n', 100)
    run()
    print('屏幕（回显、\\b 是退格，最后是程序说的话）：', repr(console()))
    for sp in (False, True):
        setup_fs()
        K['policy'] = 'RR'
        K['spool'] = sp
        a = spawn('甲', p_print('甲的作文：今天天气很好。'))
        b = spawn('乙', p_print('乙的作文：我喜欢方格岛。'))
        run()
        print(f'{"假脱机" if sp else "不假脱机"}：甲在 {a["end"]} 拍、乙在 {b["end"]} 拍做完；打印机在 {CLK["now"]} 拍打完；纸上：{" / ".join(K["paper"])}')
