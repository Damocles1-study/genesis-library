# 第 23 步新写的代码
# ---------- 第 23 步 · 搬上磁盘 ----------
# 把文件系统真的放进磁盘（每块 64 个字）：
#   第 2 块 超级块；第 3—4 块 位示图（每一位表示一块用没用）；第 5—20 块 索引节点表（每个 16 字，一块放 4 个，共 64 个）；
#   第 21—29 块 留给日志（第 24 步）；第 30 块起是数据块。
# 索引节点：类型、链接数、大小、设备号、10 个直接块号、1 个一次间接块号（间接块里放 64 个块号）。最大文件 74 块。
# 目录项：8 个字：名字 7 个字 + 索引节点号；一块放 8 项。
SB, BMAP, ITAB, LOG, DATA = 2, 3, 5, 21, 30
NINODE, IPB, NDIRECT, NIND = 64, 4, 10, BLOCK
MAGIC_FS = 0x5846                               # 'X' 'F'
K.update(dreads=0, dwrites=0)


def disk_rd(b):
    K['dreads'] += 1
    return DISK[b][:]


def disk_wr(b, data):
    K['dwrites'] += 1
    DISK[b] = list(data) + [0] * (BLOCK - len(data))


def bread(b):
    return disk_rd(b)


def bwrite(b, data):
    disk_wr(b, data)


def bit_get(b):
    blk = bread(BMAP + b // (BLOCK * 16))
    w = (b % (BLOCK * 16)) // 16
    return (blk[w] >> (b % 16)) & 1


def bit_set(b, v):
    nb = BMAP + b // (BLOCK * 16)
    blk = bread(nb)
    w = (b % (BLOCK * 16)) // 16
    blk[w] = (blk[w] | (1 << (b % 16))) if v else (blk[w] & ~(1 << (b % 16)))
    bwrite(nb, blk)


def balloc():
    """在位示图里找一个 0：把它改成 1，把那一块清零"""
    for nb in range(2):
        blk = bread(BMAP + nb)
        for w in range(BLOCK):
            if blk[w] != 0xFFFF:
                for k in range(16):
                    b = nb * BLOCK * 16 + w * 16 + k
                    if b >= DATA and b < NBLK and not (blk[w] >> k) & 1:
                        blk[w] |= 1 << k
                        bwrite(BMAP + nb, blk)
                        bwrite(b, [0] * BLOCK)
                        return b
    return None


def bfree(b):
    bit_set(b, 0)


def iread(ino):
    blk = bread(ITAB + ino // IPB)
    k = (ino % IPB) * 16
    return blk[k:k + 16]


def iwrite(ino, words):
    nb = ITAB + ino // IPB
    blk = bread(nb)
    k = (ino % IPB) * 16
    blk[k:k + 16] = words
    bwrite(nb, blk)


def fs_alloc(kind):
    for ino in range(1, NINODE):
        if iread(ino)[0] == 0:
            iwrite(ino, [kind] + [0] * 15)
            return ino
    return None


def bmap(ino, n, alloc=False):
    """文件的第 n 块在磁盘的哪一块（alloc：没有就分一块）"""
    ip = iread(ino)
    if n < NDIRECT:
        if ip[4 + n] == 0 and alloc:
            ip[4 + n] = balloc()
            iwrite(ino, ip)
        return ip[4 + n]
    n -= NDIRECT
    if n >= NIND:
        return 0
    if ip[14] == 0:
        if not alloc:
            return 0
        ip[14] = balloc()
        iwrite(ino, ip)
    ind = bread(ip[14])
    if ind[n] == 0 and alloc:
        ind[n] = balloc()
        bwrite(ip[14], ind)
    return ind[n]


def fs_free(ino):
    ip = iread(ino)
    for b in ip[4:14]:
        if b:
            bfree(b)
    if ip[14]:
        for b in bread(ip[14]):
            if b:
                bfree(b)
        bfree(ip[14])
    iwrite(ino, [0] * 16)


def fs_type(ino):
    return iread(ino)[0]


def fs_nlink(ino, d=0):
    ip = iread(ino)
    if d:
        ip[1] += d
        iwrite(ino, ip)
    return ip[1]


def fs_size(ino):
    return iread(ino)[2]


def set_major(ino, m):
    ip = iread(ino)
    ip[3] = m
    iwrite(ino, ip)


def get_major(ino):
    return iread(ino)[3]


def fs_read(ino, off, n):
    size = fs_size(ino)
    n = max(0, min(n, size - off))
    out = []
    while len(out) < n:
        p = off + len(out)
        b = bmap(ino, p // BLOCK)
        blk = bread(b) if b else [0] * BLOCK
        take = min(BLOCK - p % BLOCK, n - len(out))
        out += blk[p % BLOCK:p % BLOCK + take]
    return out


def fs_write(ino, off, words):
    done = 0
    while done < len(words):
        p = off + done
        b = bmap(ino, p // BLOCK, alloc=True)
        if not b:
            break                               # 文件太大了（超过 74 块）或者磁盘满了
        blk = bread(b)
        take = min(BLOCK - p % BLOCK, len(words) - done)
        blk[p % BLOCK:p % BLOCK + take] = words[done:done + take]
        bwrite(b, blk)
        done += take
    ip = iread(ino)
    if off + done > ip[2]:
        ip[2] = off + done
        iwrite(ino, ip)
    return done


def fs_trunc(ino):
    kind, nlink, major = iread(ino)[0], iread(ino)[1], iread(ino)[3]
    fs_free(ino)
    iwrite(ino, [kind, nlink, 0, major] + [0] * 12)


def ents(d):
    """目录的每一项：(在目录里的位置, 名字, 索引节点号)"""
    words = fs_read(d, 0, fs_size(d))
    out = []
    for k in range(0, len(words), 8):
        e = words[k:k + 8]
        if e[7]:
            out.append((k, ''.join(chr(c) for c in e[:7] if c), e[7]))
    return out


def fs_lookup(d, name):
    for k, n, ino in ents(d):
        if n == name[:7]:
            return ino
    return None


def fs_dirlink(d, name, ino):
    words = fs_read(d, 0, fs_size(d))
    slot = next((k for k in range(0, len(words), 8) if words[k + 7] == 0), len(words))
    e = [ord(c) for c in name[:7]]
    fs_write(d, slot, e + [0] * (7 - len(e)) + [ino])


def fs_dirunlink(d, name):
    for k, n, ino in ents(d):
        if n == name[:7]:
            fs_write(d, k, [0] * 8)


def fs_names(d):
    return [n for k, n, ino in ents(d)]


def mkfs():
    """格式化：清空第 2 块以后，写超级块，位示图里标出前 30 块已用，建根目录（索引节点 1）"""
    for b in range(SB, NBLK):
        DISK[b] = [0] * BLOCK
    DISK[SB][:7] = [MAGIC_FS, NBLK, NINODE, BMAP, ITAB, LOG, DATA]
    for b in range(DATA):
        bit_set(b, 1)
    iwrite(0, [0xFFFF] + [0] * 15)               # 0 号索引节点不用（0 表示“没有”）
    root = fs_alloc(T_DIR)
    fs_nlink(root, 1)
    return root


def used_blocks():
    return sum(bit_get(b) for b in range(DATA, NBLK))


def demo():
    reset()
    mkfs()
    print('超级块：', ' '.join(hx(w) for w in DISK[SB][:7]), '（魔数 XF、2048 块、64 个索引节点、位示图在 3、索引节点表在 5、日志在 21、数据从 30 开始）')
    create('/home', T_DIR)
    kwrite('/home/作业', '一加一等于二')
    K['policy'] = 'RR'
    spawn('写日记', P_DIARY)
    run()
    print('程序写进去又读出来：', console())
    ino = namei('/home/日记')
    print(f'/home/日记 是 {ino} 号索引节点：', iread(ino)[:6], '…  第 0 块数据在磁盘第', iread(ino)[4], '块')
    big = kwrite('/home/长文', '方格岛' * 1500)
    ip = iread(big)
    print(f'一个 4500 字的长文：{(4500 + 63) // 64} 块数据；直接块 {ip[4:14]}，间接块在第 {ip[14]} 块，里面放着 {sum(1 for b in bread(ip[14]) if b)} 个块号')
    print(f'数据区用了 {used_blocks()} 块；读回来对不对：{kread("/home/长文") == "方格岛" * 1500}')
    unlink('/home/长文')
    print(f'删掉长文以后用了 {used_blocks()} 块；最大的文件 = (10 + 64) × 64 = {(NDIRECT + NIND) * BLOCK} 个字')
    print('\n'.join(tree()))
