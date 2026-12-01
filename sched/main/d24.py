# 第 24 步新写的代码
# ---------- 第 24 步 · 缓存和日志 ----------
# 块缓存：最近用过的 8 块留在内存里，读写先找它（写回式，sync 时才真写盘）。
# 日志：一次操作（比如“建一个文件并写进去”）要改好几块。先把这几块原样写进日志区，再写一个“提交”记录，
# 然后才写到它们真正的位置。断电以后开机，看日志：提交了的就重放一遍，没提交的就当没发生。
from collections import OrderedDict
CACHE_N = 8
K.update(bc=OrderedDict(), bhit=0, bmiss=0, txn=None, journal=False, crash_at=None)


class Crash(Exception):
    pass


def disk_wr(b, data):
    if K['crash_at'] is not None and K['dwrites'] >= K['crash_at']:
        raise Crash()                           # 断电了：这一次和以后的写都没写进去
    K['dwrites'] += 1
    DISK[b] = list(data) + [0] * (BLOCK - len(data))


def bget(b):
    bc = K['bc']
    if b in bc:
        K['bhit'] += 1
        bc.move_to_end(b)
        return bc[b]
    K['bmiss'] += 1
    if len(bc) >= CACHE_N:
        for ob, e in bc.items():                # 赶走最久没用、而且不在当前操作里的那一块
            if not (K['txn'] is not None and ob in K['txn']):
                if e['dirty']:
                    disk_wr(ob, e['data'])
                del bc[ob]
                break
    bc[b] = {'data': disk_rd(b), 'dirty': False}
    return bc[b]


def bread(b):
    return bget(b)['data'][:]


def bwrite(b, data):
    e = bget(b)
    e['data'] = list(data) + [0] * (BLOCK - len(data))
    e['dirty'] = True
    if K['txn'] is not None:
        K['txn'].add(b)                         # 记下：这次操作改了这一块


def sync():
    for b, e in K['bc'].items():
        if e['dirty']:
            disk_wr(b, e['data'])
            e['dirty'] = False


def begin_op():
    if K['journal']:
        K['txn'] = set()


def end_op():
    """提交：先写日志，再写一个提交记录（第 21 块：个数 + 块号），再写回原处，最后清掉提交记录"""
    if not K['journal']:
        return
    blocks = sorted(K['txn'])
    K['txn'] = None
    for i, b in enumerate(blocks):
        disk_wr(LOG + 1 + i, K['bc'][b]['data'])
    disk_wr(LOG, [len(blocks)] + blocks)        # ← 写完这一块，这次操作就算“提交”了
    for b in blocks:
        disk_wr(b, K['bc'][b]['data'])
        K['bc'][b]['dirty'] = False
    disk_wr(LOG, [0])


def recover():
    """开机时看日志：有提交记录就照着重放"""
    head = DISK[LOG]
    n = head[0]
    for i in range(n):
        DISK[head[1 + i]] = DISK[LOG + 1 + i][:]
    DISK[LOG] = [0] * BLOCK
    return n


def fsck():
    """检查文件系统：位示图和真正用到的块对不对得上，目录里的名字指向的索引节点在不在"""
    K['bc'].clear()
    used = set()
    probs = []
    for ino in range(1, NINODE):
        ip = iread(ino)
        if ip[0] == 0:
            continue
        for b in ip[4:14]:
            if b:
                used.add(b)
        if ip[14]:
            used.add(ip[14])
            used.update(b for b in bread(ip[14]) if b)
    for b in range(DATA, NBLK):
        if bit_get(b) and b not in used:
            probs.append(f'第 {b} 块：位示图说用了，可没有文件用它（丢了）')
        if b in used and not bit_get(b):
            probs.append(f'第 {b} 块：有文件在用，位示图却说空着（以后会被分给别人！）')

    def walk(d):
        for k, n, ino in ents(d):
            if iread(ino)[0] == 0:
                probs.append(f'目录里的“{n}”指向 {ino} 号索引节点，可它是空的')
            elif iread(ino)[0] == T_DIR:
                walk(ino)
    walk(ROOT)
    return probs


def mkfs():
    for b in range(SB, NBLK):
        DISK[b] = [0] * BLOCK
    K['bc'].clear()
    DISK[SB][:7] = [MAGIC_FS, NBLK, NINODE, BMAP, ITAB, LOG, DATA]
    for b in range(DATA):
        bit_set(b, 1)
    iwrite(0, [0xFFFF] + [0] * 15)
    root = fs_alloc(T_DIR)
    fs_nlink(root, 1)
    sync()
    return root


def kop(fn, *args):
    """内核的一次文件操作：包在 begin_op 和 end_op 里"""
    begin_op()
    r = fn(*args)
    end_op()
    if not K['journal']:
        sync()
    return r


_reset22 = reset


def reset():
    _reset22()
    K.update(bc=OrderedDict(), bhit=0, bmiss=0, txn=None, crash_at=None, dreads=0, dwrites=0)


def try_crash(journal, at):
    """建一个文件、写一句话，写到第 at 次磁盘写时断电；开机以后检查"""
    reset()
    K['journal'] = journal
    mkfs()
    kop(create, '/home', T_DIR)
    base = K['dwrites']
    K['crash_at'] = base + at
    try:
        kop(kwrite, '/home/日记', '今天写了一个内核。')
        crashed = False
    except Crash:
        crashed = True
    K['crash_at'] = None
    K['bc'].clear()                             # 断电：内存里的缓存全没了
    n = recover() if journal else 0
    return crashed, n, fsck(), kread('/home/日记')


def demo():
    reset()
    mkfs()
    K['journal'] = False
    for i in range(3):
        kop(kwrite, f'/f{i}', '小' * 100)
    for i in range(3):
        kread(f'/f{i}')
    print(f'块缓存 {CACHE_N} 块：命中 {K["bhit"]} 次，没命中 {K["bmiss"]} 次；真的读盘 {K["dreads"]} 次、写盘 {K["dwrites"]} 次')
    reset()
    K['journal'] = False
    mkfs()
    kop(create, '/home', T_DIR)
    b0 = K['dwrites']
    kop(kwrite, '/home/日记', '今天写了一个内核。')
    total = K['dwrites'] - b0
    print(f'不用日志时，“建文件并写一句话”一共要写 {total} 次盘。在每一次之后断电：')
    for at in range(total + 1):
        c, n, probs, text = try_crash(False, at)
        print(f'  第 {at} 次写之后断电：{"文件在，内容是“" + text + "”" if text else "文件不在"}；检查出 {len(probs)} 个问题' + (f'：{probs[0]}' if probs else ''))
    reset()
    K['journal'] = True
    mkfs()
    kop(create, '/home', T_DIR)
    b0 = K['dwrites']
    kop(kwrite, '/home/日记', '今天写了一个内核。')
    total = K['dwrites'] - b0
    print(f'用日志时一共要写 {total} 次盘（多写了一遍日志）。在每一次之后断电：')
    for at in range(total + 1):
        c, n, probs, text = try_crash(True, at)
        print(f'  第 {at:>2} 次写之后断电：开机重放了 {n} 块；{"文件在" if text else "文件不在"}；检查出 {len(probs)} 个问题')
