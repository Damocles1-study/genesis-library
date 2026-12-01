# 第 14 步新写的代码
# ---------- 第 14 步 · 死锁检测 ----------
# 没人能跑、也没有要等的事件、可还有进程在睡：内核画一张“谁在等谁”的图，找环。
# 找到了，就挑环上一个进程杀掉，它拿着的锁交给下一个人。另外写一个银行家算法和一个检测算法。
K.update(deadlocks=[])


def waits_for(t):
    """t 在等哪个进程？（只看锁：锁有主人）"""
    b = t.get('blk')
    if t['state'] == 'blocked' and b and b[0] == 'lock':
        return mutex(b[1])['owner']
    return None


def find_cycle():
    for t in PROCS.values():
        seen, cur = [], t['pid']
        while cur is not None and cur not in seen:
            seen.append(cur)
            cur = waits_for(PROCS[cur])
        if cur is not None:
            return seen[seen.index(cur):]
    return None


def idle():
    if K['events']:
        nxt = K['events'][0][0]
        if nxt > CLK['now']:
            K['idle'] += nxt - CLK['now']
            K['tl'].append(['.', CLK['now'], nxt])
            CLK['now'] = nxt
        return True
    cyc = find_cycle()
    if cyc:
        names = ' → '.join(f'{PROCS[p]["name"]}（等锁 {PROCS[p]["blk"][1]}）' for p in cyc)
        victim = PROCS[max(cyc)]
        K['deadlocks'].append(f'{CLK["now"]:6d}  发现死锁：{names} → 回到 {PROCS[cyc[0]]["name"]}；终止 {victim["name"]}')
        kill(victim, '为解除死锁被内核终止')
        return True
    return False


_reset11 = reset


def reset():
    _reset11()
    K.update(deadlocks=[])


def p_phil(i, n=5, rounds=2, left_first=True):
    left, right = i, (i + 1) % n
    a, b = (left, right) if left_first else (right, left)
    return f'''
; 哲学家 {i}：先拿 {a} 号叉子，想一会儿，再拿 {b} 号，吃（打印自己的号），放下两把
start:  LLI r4, {rounds}
again:  LLI r1, {a}
        SYS 11
        SET r2, 30
think:  ADDI r2, r2, -1
        BNE think
        LLI r1, {b}
        SYS 11
        LLI r1, '{i}'
        SYS 1
        LLI r1, {a}
        SYS 12
        LLI r1, {b}
        SYS 12
        ADDI r4, r4, -1
        BNE again
        LLI r1, 0
        SYS 0
'''


def safe(avail, maxm, alloc):
    """银行家算法的安全性检查：返回一个安全序列，没有就返回 None"""
    n, m = len(alloc), len(avail)
    work, done, seq = avail[:], [False] * n, []
    need = [[maxm[i][j] - alloc[i][j] for j in range(m)] for i in range(n)]
    while len(seq) < n:
        for i in range(n):
            if not done[i] and all(need[i][j] <= work[j] for j in range(m)):
                work = [work[j] + alloc[i][j] for j in range(m)]
                done[i] = True
                seq.append(i)
                break
        else:
            return None
    return seq


def request(i, req, avail, maxm, alloc):
    """进程 i 请求 req：先试着分给它，看还安全不安全"""
    m = len(avail)
    if any(req[j] > maxm[i][j] - alloc[i][j] for j in range(m)):
        return '出错：超过了它自己声明的最大需求'
    if any(req[j] > avail[j] for j in range(m)):
        return '现在资源不够：等'
    a2 = [avail[j] - req[j] for j in range(m)]
    al2 = [row[:] for row in alloc]
    al2[i] = [alloc[i][j] + req[j] for j in range(m)]
    s = safe(a2, maxm, al2)
    return f'分配以后仍然安全，安全序列 {" ".join("P%d" % k for k in s)}：同意' if s else '分配以后不安全：不同意，让它等'


def detect(avail, alloc, req):
    """死锁检测（资源分配图的化简）：能做完的都做完，剩下的就是死锁的进程"""
    n, m = len(alloc), len(avail)
    work, done = avail[:], [all(x == 0 for x in alloc[i]) for i in range(n)]
    changed = True
    while changed:
        changed = False
        for i in range(n):
            if not done[i] and all(req[i][j] <= work[j] for j in range(m)):
                work = [work[j] + alloc[i][j] for j in range(m)]
                done[i] = changed = True
    return [i for i in range(n) if not done[i]]


def demo():
    reset()
    K['policy'] = 'RR'
    for i in range(5):
        spawn(f'哲{i}', p_phil(i))
    run()
    print('五个哲学家都先拿左手的叉子：')
    for line in K['deadlocks']:
        print(line)
    print('  吃饭的顺序：', console(), ' 退出码：', ' '.join(str(t['code']) for t in PROCS.values()))
    reset()
    K['policy'] = 'RR'
    for i in range(5):
        spawn(f'哲{i}', p_phil(i, left_first=(i != 4)))
    run()
    print('让哲学家 4 先拿右手的（按叉子编号从小到大拿）：死锁', '有' if K['deadlocks'] else '没有', '；吃饭的顺序：', console())
    avail = [3, 2, 2]
    maxm = [[3, 2, 3], [4, 1, 2], [2, 4, 2], [2, 2, 3], [5, 1, 1]]
    alloc = [[1, 1, 0], [2, 0, 1], [1, 2, 1], [0, 1, 1], [2, 0, 0]]
    s = safe(avail, maxm, alloc)
    print('银行家：可用', avail, '安全序列', ' '.join('P%d' % i for i in s))
    for i, req in ((1, [1, 0, 1]), (0, [2, 1, 0]), (4, [1, 0, 0])):
        print(f'  P{i} 请求 {req}：{request(i, req, avail, maxm, alloc)}')
    print('检测：可用 [0, 0, 1]，三个进程各拿着一些、还要一些 → 死锁的进程',
          ['P%d' % i for i in detect([0, 0, 1], [[1, 0, 0], [0, 1, 0], [0, 0, 1]], [[0, 1, 0], [1, 0, 0], [0, 0, 1]])])
