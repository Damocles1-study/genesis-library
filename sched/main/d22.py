# 第 22 步新写的代码
# ---------- 第 22 步 · 文件和目录 ----------
# 先在内存里做一个文件系统：每个文件、目录是一个“索引节点”（inode），目录是一张“名字 → 索引节点号”的表。
# 打开一个文件，系统打开文件表里多一项（记着读到哪儿了），进程的文件描述符表里多一个号码指向它。
# 16 open(路径, 方式)、17 read、18 write、19 close、27 mkdir、28 unlink、29 link、30 readdir。
O_READ, O_WRITE, O_CREATE, O_TRUNC, O_APPEND = 1, 2, 4, 8, 16
T_FILE, T_DIR, T_DEV = 1, 2, 3
FS = {'ino': {}, 'next': 1}
K.update(oft=[])


def fs_alloc(kind):
    ino = FS['next']
    FS['next'] += 1
    FS['ino'][ino] = {'type': kind, 'nlink': 0, 'data': {} if kind == T_DIR else [], 'major': 0}
    return ino


def fs_free(ino):
    FS['ino'].pop(ino, None)


def fs_type(ino):
    return FS['ino'][ino]['type']


def fs_nlink(ino, d=0):
    FS['ino'][ino]['nlink'] += d
    return FS['ino'][ino]['nlink']


def fs_size(ino):
    return len(FS['ino'][ino]['data'])


def fs_read(ino, off, n):
    return FS['ino'][ino]['data'][off:off + n]


def fs_write(ino, off, words):
    d = FS['ino'][ino]['data']
    while len(d) < off:
        d.append(0)
    d[off:off + len(words)] = words
    return len(words)


def fs_trunc(ino):
    FS['ino'][ino]['data'] = []


def fs_lookup(d, name):
    return FS['ino'][d]['data'].get(name)


def fs_dirlink(d, name, ino):
    FS['ino'][d]['data'][name] = ino


def fs_dirunlink(d, name):
    FS['ino'][d]['data'].pop(name, None)


def fs_names(d):
    return list(FS['ino'][d]['data'])


def mkfs():
    FS['ino'].clear()
    FS['next'] = 1
    root = fs_alloc(T_DIR)
    fs_nlink(root, 1)
    return root


ROOT = 1


def namei(path, parent=False):
    """沿着路径一级一级找：返回索引节点号（parent=True 时返回 (上一级目录, 最后的名字)）"""
    parts = [p for p in path.split('/') if p]
    cur = ROOT
    for i, p in enumerate(parts):
        if parent and i == len(parts) - 1:
            return cur, p
        if fs_type(cur) != T_DIR:
            return None
        cur = fs_lookup(cur, p)
        if cur is None:
            return None
    return (cur, '') if parent else cur


def create(path, kind, major=0):
    pr = namei(path, parent=True)
    if pr is None or not pr[1]:
        return None
    d, name = pr
    old = fs_lookup(d, name)
    if old is not None:
        return old if kind == T_FILE and fs_type(old) == T_FILE else None
    ino = fs_alloc(kind)
    if kind == T_DEV:
        set_major(ino, major)
    fs_nlink(ino, 1)
    fs_dirlink(d, name, ino)
    return ino


def set_major(ino, m):
    FS['ino'][ino]['major'] = m


def get_major(ino):
    return FS['ino'][ino]['major']


def open_count(ino):
    return sum(e['ref'] for e in K['oft'] if e['ino'] == ino and e['ref'] > 0)


def unlink(path):
    pr = namei(path, parent=True)
    if pr is None:
        return False
    d, name = pr
    ino = fs_lookup(d, name)
    if ino is None or (fs_type(ino) == T_DIR and fs_names(ino)):
        return False                            # 没有这个名字，或者是个不空的目录
    fs_dirunlink(d, name)
    if fs_nlink(ino, -1) == 0 and open_count(ino) == 0:
        fs_free(ino)                            # 最后一个名字没了、也没人开着：真的删掉
    return True


def link(old, new):
    ino = namei(old)
    pr = namei(new, parent=True)
    if ino is None or pr is None or fs_type(ino) == T_DIR or fs_lookup(*pr) is not None:
        return False
    fs_dirlink(pr[0], pr[1], ino)
    fs_nlink(ino, 1)
    return True


def kwrite(path, text):
    """内核替你写一个文件（相当于提前装好）"""
    ino = create(path, T_FILE)
    fs_trunc(ino)
    fs_write(ino, 0, [ord(c) for c in text])
    return ino


def kread(path):
    ino = namei(path)
    return ''.join(chr(w) for w in fs_read(ino, 0, fs_size(ino))) if ino else None


@syscall(16, 'open')
def sys_open(t):
    path, mode = read_str(CPU['r'][1]), CPU['r'][2]
    ino = create(path, T_FILE) if mode & O_CREATE else namei(path)
    if ino is None or (fs_type(ino) == T_DIR and mode & O_WRITE):
        CPU['r'][1] = MASK
        return
    if mode & O_TRUNC and fs_type(ino) == T_FILE:
        fs_trunc(ino)
    e = {'ino': ino, 'off': fs_size(ino) if mode & O_APPEND else 0, 'mode': mode, 'ref': 1}
    K['oft'].append(e)
    f = fds(t)
    fd = next(i for i in range(3, 64) if i not in f)
    f[fd] = ('file', e)
    CPU['r'][1] = fd


_sys_read13 = SYSCALLS[17][1]
_sys_write13 = SYSCALLS[18][1]


def file_read(t, e, buf, n):
    words = fs_read(e['ino'], e['off'], n)
    for i, w in enumerate(words):
        uwrite(buf + i, w)
    e['off'] += len(words)
    return len(words)


def file_write(t, e, buf, n):
    words = [uread(buf + i) for i in range(n)]
    k = fs_write(e['ino'], e['off'], words)
    e['off'] += k
    return k


@syscall(17, 'read')
def sys_read(t):
    end = fds(t).get(CPU['r'][1])
    if end and end[0] == 'file':
        e = end[1]
        CPU['r'][1] = file_read(t, e, CPU['r'][2], CPU['r'][3]) if e['mode'] & O_READ else MASK
    else:
        _sys_read13(t)


@syscall(18, 'write')
def sys_write(t):
    end = fds(t).get(CPU['r'][1])
    if end and end[0] == 'file':
        e = end[1]
        CPU['r'][1] = file_write(t, e, CPU['r'][2], CPU['r'][3]) if e['mode'] & O_WRITE else MASK
    else:
        _sys_write13(t)


_close_fd13 = close_fd


def close_fd(t, fd):
    end = fds(t).get(fd)
    if end and end[0] == 'file':
        fds(t).pop(fd)
        e = end[1]
        e['ref'] -= 1
        if e['ref'] == 0:
            K['oft'].remove(e)
            ino = e['ino']
            if ino in FS['ino'] and fs_nlink(ino) == 0 and open_count(ino) == 0:
                fs_free(ino)                    # 早就没名字了，最后一个人关掉才真的删
        return True
    return _close_fd13(t, fd)


_install13 = install


def install(t, fd, end):
    if end[0] == 'file':
        fds(t)[fd] = end
        end[1]['ref'] += 1
    else:
        _install13(t, fd, end)


@syscall(27, 'mkdir')
def sys_mkdir(t):
    CPU['r'][1] = 0 if create(read_str(CPU['r'][1]), T_DIR) else MASK


@syscall(28, 'unlink')
def sys_unlink(t):
    CPU['r'][1] = 0 if unlink(read_str(CPU['r'][1])) else MASK


@syscall(29, 'link')
def sys_link(t):
    CPU['r'][1] = 0 if link(read_str(CPU['r'][1]), read_str(CPU['r'][2])) else MASK


@syscall(30, 'readdir')
def sys_readdir(t):
    """把一个目录里的名字用空格连起来，写进 buf（最多 n 个字），返回写了几个字"""
    ino = namei(read_str(CPU['r'][1]) or '/')
    if ino is None or fs_type(ino) != T_DIR:
        CPU['r'][1] = MASK
        return
    names = sorted(fs_names(ino))
    s = ' '.join(n + ('/' if fs_type(fs_lookup(ino, n)) == T_DIR else '') for n in names) + '\n'
    s = s[:CPU['r'][3]]
    for i, ch in enumerate(s):
        uwrite(CPU['r'][2] + i, ord(ch))
    CPU['r'][1] = len(s)


_reset21 = reset


def reset():
    _reset21()
    K.update(oft=[])


def tree(d=None, pre=''):
    d = d or ROOT
    out = []
    for n in sorted(fs_names(d)):
        c = fs_lookup(d, n)
        if fs_type(c) == T_DIR:
            out.append(f'{pre}{n}/')
            out += tree(c, pre + '  ')
        else:
            out.append(f'{pre}{n}  （索引节点 {c}，{fs_size(c)} 个字，{fs_nlink(c)} 个名字）')
    return out


P_DIARY = '''
; 打开（没有就建）/home/日记，写一句话；关掉；再打开读出来，原样写到屏幕上
start:  SET r1, path
        LLI r2, 14            ; 写 + 建 + 清空（2 + 4 + 8）
        SYS 16                ; open → r1 = 文件描述符
        MOV r4, r1
        MOV r1, r4
        SET r2, msg
        LLI r3, 9
        SYS 18                ; write(fd, msg, 9)
        MOV r1, r4
        SYS 19                ; close
        SET r1, path
        LLI r2, 1             ; 只读
        SYS 16
        MOV r4, r1
        MOV r1, r4
        SET r2, buf
        LLI r3, 32
        SYS 17                ; read(fd, buf, 32) → r1 = 读到几个
        MOV r3, r1
        LLI r1, 1
        SET r2, buf
        SYS 18                ; 写到屏幕（1 号）
        MOV r1, r4
        SYS 19
        LLI r1, 0
        SYS 0
path:   .str "/home/日记"
msg:    .str "今天写了一个内核。"
buf:    .space 32
'''


def demo():
    reset()
    mkfs()
    create('/home', T_DIR)
    create('/bin', T_DIR)
    kwrite('/home/作业', '一加一等于二')
    K['policy'] = 'RR'
    spawn('写日记', P_DIARY)
    run()
    print('程序写进去又读出来：', console())
    link('/home/日记', '/home/备份')
    print('给日记再起一个名字“备份”以后：')
    print('\n'.join(tree()))
    unlink('/home/日记')
    print('删掉“日记”这个名字：', '还能用“备份”读到：', kread('/home/备份'))
    print('打开文件表现在有', len(K['oft']), '项（程序都关掉了）')
