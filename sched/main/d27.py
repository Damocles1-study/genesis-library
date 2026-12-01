# 第 27 步新写的代码
# ---------- 第 27 步 · 磁盘调度 ----------
# 好几个进程同时要读盘时，请求在队列里排着。先去哪个柱面？K['dalg']：FCFS 先来先服务、SSTF 最短寻道优先、
# SCAN 扫描（电梯，走到头才掉头）、CSCAN 循环扫描（只朝一个方向，到头跳回另一头）、LOOK 和 CLOOK（不用走到头）。
# 另写一个 dsched：给一串柱面号，算出走过的顺序和总距离，和 408 的题一样。35 号系统调用：直接读磁盘的第几块（演示用）。
MAXCYL = NBLK // CYL - 1
K.update(dalg='FCFS', ddir=1)


def dsched(reqs, start, alg, up=True, maxcyl=199):
    """按一种算法把一串柱面号排好，返回 (顺序, 总移动距离)"""
    pos, todo, order, dist, d = start, list(reqs), [], 0, 1 if up else -1
    while todo:
        if alg == 'FCFS':
            nxt = todo[0]
        elif alg == 'SSTF':
            nxt = min(todo, key=lambda c: (abs(c - pos), c))
        else:
            ahead = [c for c in todo if (c - pos) * d >= 0]
            if ahead:
                nxt = min(ahead, key=lambda c: abs(c - pos))
            elif alg in ('SCAN', 'LOOK'):
                if alg == 'SCAN':
                    edge = maxcyl if d > 0 else 0
                    dist += abs(edge - pos)
                    pos = edge
                d = -d
                continue
            else:                               # CSCAN / CLOOK：跳回另一头接着同一个方向
                if alg == 'CSCAN':
                    edge, back = (maxcyl, 0) if d > 0 else (0, maxcyl)
                    dist += abs(edge - pos) + abs(edge - back)
                    pos = back
                else:
                    far = min(todo) if d > 0 else max(todo)
                    dist += abs(pos - far)
                    pos = far
                continue
        dist += abs(nxt - pos)
        pos = nxt
        order.append(nxt)
        todo.remove(nxt)
    return order, dist


def pick_req():
    alg, arm, q = K['dalg'], K['arm'], K['dq']
    if alg == 'FCFS':
        r = q[0]
        return r, abs(r['cyl'] - arm)
    if alg == 'SSTF':
        r = min(q, key=lambda r: (abs(r['cyl'] - arm), r['at']))
        return r, abs(r['cyl'] - arm)
    d = K['ddir']
    ahead = [r for r in q if (r['cyl'] - arm) * d >= 0]
    if ahead:
        r = min(ahead, key=lambda r: (abs(r['cyl'] - arm), r['at']))
        return r, abs(r['cyl'] - arm)
    if alg in ('SCAN', 'LOOK'):                 # 这个方向没有了：掉头
        K['ddir'] = -d
        r = min(q, key=lambda r: (abs(r['cyl'] - arm), r['at']))
        extra = 0
        if alg == 'SCAN':
            edge = MAXCYL if d > 0 else 0
            extra = 2 * abs(edge - arm)         # 先走到头，再回来
        return r, abs(r['cyl'] - arm) + extra
    far = min(q, key=lambda r: r['cyl'] * d)    # CSCAN / CLOOK：跳到另一头最远的那个
    if alg == 'CSCAN':
        edge, back = (MAXCYL, 0) if d > 0 else (0, MAXCYL)
        return far, abs(edge - arm) + abs(edge - back) + abs(far['cyl'] - back)
    return far, abs(far['cyl'] - arm)


@syscall(35, 'rdblk')
def sys_rdblk(t):
    """直接读磁盘第 r1 块（绕过文件系统和缓存，演示磁盘调度用）"""
    if K['io'] is not None:
        K['io'].append(CPU['r'][1] % NBLK)
    CPU['r'][1] = DISK[CPU['r'][1] % NBLK][0]


def p_rdblks(blocks, work=30):
    return f'''
start:  SET r5, list
        LLI r4, {len(blocks)}
rl:     LW r1, 0(r5)
        SYS 35                ; 读这一块
        LLI r2, {work}
w:      ADDI r2, r2, -1       ; 读完算一会儿
        BNE w
        ADDI r5, r5, 1
        ADDI r4, r4, -1
        BNE rl
        SYS 0
list:   .word {", ".join(map(str, blocks))}
'''


def demo():
    reqs = [18, 135, 40, 92, 160, 25, 110, 66, 190]
    print('磁头在 70 号柱面，往大的方向走；请求：', ' '.join(map(str, reqs)), '（柱面 0—199）')
    for alg in ('FCFS', 'SSTF', 'SCAN', 'CSCAN', 'LOOK', 'CLOOK'):
        order, dist = dsched(reqs, 70, alg)
        print(f'  {alg:<5} 顺序 {" ".join(map(str, order))}，一共移动 {dist} 道，平均 {dist / len(reqs):.1f}')
    print('真的跑起来：八个进程各读 6 块，块号随便挑，分散在整个磁盘上（一共 64 个柱面）：')
    x, plan = 1, []
    for i in range(8):
        row = []
        for k in range(6):
            x = (x * 1103515245 + 12345) % 2 ** 31   # 自己写的伪随机数：每次运行都一样
            row.append(x % NBLK)
        plan.append(row)
    for alg in ('FCFS', 'SSTF', 'SCAN', 'CSCAN', 'LOOK', 'CLOOK'):
        reset()
        K['policy'] = 'RR'
        K['dalg'], K['ddir'] = alg, 1
        for i, bl in enumerate(plan):
            spawn('读' + str(i), p_rdblks(bl, work=2))
        run()
        d = K['dst']
        print(f'  {alg:<5} 磁头一共移动 {d["seek"]:>4} 道；每个请求平均等 {d["wait"] / d["req"]:>6.1f} 拍；一共 {CLK["now"]} 拍')
