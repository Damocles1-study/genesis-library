# 第 14 步新写的代码
# ---------- 第 14 步 · 外存：一块磁盘，一块固态硬盘 ----------
CYLS, SECTORS, RPM = 200, 16, 6000
DISKM = {'cyl': 0, 'clock': 0.0}


def disk_read(block):
    """读一块（一个扇区）：寻道 + 等它转过来 + 传输，单位毫秒"""
    cyl, sec = block // SECTORS, block % SECTORS
    seek = 0.0
    if cyl != DISKM['cyl']:
        seek = 1.0 + 0.05 * abs(cyl - DISKM['cyl'])      # 磁头挪过去
    rev = 60000 / RPM                                    # 转一圈 10 毫秒
    t = DISKM['clock'] + seek
    here = (t % rev) / rev * SECTORS                     # 此刻磁头底下是第几个扇区
    wait = ((sec - here) % SECTORS) * rev / SECTORS      # 等要读的扇区转过来
    xfer = rev / SECTORS                                 # 一个扇区从磁头底下滑过去
    DISKM['clock'] = t + wait + xfer
    DISKM['cyl'] = cyl
    return seek + wait + xfer


def ssd_new(blocks=16, pages=8, logical=96):
    s = {'B': blocks, 'P': pages, 'state': [], 'owner': [], 'map': {}, 'free': list(range(1, blocks)),
         'cur': 0, 'next': 0, 'erase': [0] * blocks, 'host': 0, 'flash': 0, 'logical': logical}
    for b in range(blocks):
        s['state'].append(['空'] * pages)
        s['owner'].append([None] * pages)
    return s


def ssd_put(s, lpn):
    """把逻辑页写进当前块的下一个空页"""
    if s['next'] == s['P']:
        if len(s['free']) <= 1:
            ssd_gc(s)
        if s['next'] == s['P']:
            s['cur'] = s['free'].pop(0)
            s['next'] = 0
    b, p = s['cur'], s['next']
    s['state'][b][p] = '有效'
    s['owner'][b][p] = lpn
    s['map'][lpn] = (b, p)
    s['next'] = p + 1
    s['flash'] = s['flash'] + 1


def ssd_write(s, lpn):
    """闪存不能原地改：旧的那一页标成“作废”，新内容写到别处"""
    s['host'] = s['host'] + 1
    if lpn in s['map']:
        b, p = s['map'][lpn]
        s['state'][b][p] = '作废'
    ssd_put(s, lpn)


def ssd_gc(s):
    """垃圾回收：挑作废页最多的块，把里面还有效的页搬走，再整块擦掉"""
    best, most = None, -1
    for b in range(s['B']):
        if b == s['cur'] or b in s['free']:
            continue
        k = s['state'][b].count('作废')
        if k > most:
            best, most = b, k
    s['cur'] = s['free'].pop(0)              # 留着的那一块空块接住搬过来的页
    s['next'] = 0
    for p in range(s['P']):
        if s['state'][best][p] == '有效':
            ssd_put(s, s['owner'][best][p])
    s['state'][best] = ['空'] * s['P']
    s['owner'][best] = [None] * s['P']
    s['erase'][best] = s['erase'][best] + 1
    s['free'].append(best)


ISLAND = [
    '~~~~~~~~~~~~~~~~',
    '~~....TT..::~~~~',
    '~...T.....:::~~~',
    '~..##......::~~~',
    '~..###......~~~~',
    '~~..~~~.....T.~~',
    '~~..~~~..T....~~',
    '~~~.......##..~~',
    '~~~~~::....~~~~~',
    '~~~~~~~~~~~~~~~~',
]
DISK_IMG = {0: [ord(ch) for row in ISLAND for ch in row]}    # 第 0 块：方格岛的地图，160 个字


def demo():
    DISKM['cyl'], DISKM['clock'] = 0, 0.0
    seq = sum(disk_read(b) for b in range(32))
    random.seed(14)
    DISKM['cyl'], DISKM['clock'] = 0, 0.0
    rnd = sum(disk_read(random.randrange(CYLS * SECTORS)) for k in range(32))
    print(f'磁盘读 32 块：挨着读 {seq:.1f} 毫秒，随便读 {rnd:.1f} 毫秒（{rnd / seq:.0f} 倍）')
    print(f'公式估一块随机读：平均寻道 {1 + 0.05 * CYLS / 3:.1f} + 半圈 {60000 / RPM / 2:.1f} + 传输 {60000 / RPM / SECTORS:.3f} 毫秒')
    s = ssd_new()
    for lpn in range(96):
        ssd_write(s, lpn)
    for k in range(2000):
        ssd_write(s, random.randrange(96))
    print(f'固态硬盘：电脑写了 {s["host"]} 页，闪存实际写了 {s["flash"]} 页，写放大 {s["flash"] / s["host"]:.2f}')
    print('每块被擦了几次：', s['erase'])
    print('磁盘第 0 块存着方格岛的地图：', ''.join(chr(w) for w in DISK_IMG[0][:16]), '……共', len(DISK_IMG[0]), '个字')
