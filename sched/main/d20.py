# 第 20 步新写的代码
# ---------- 第 20 步 · 页面置换 ----------
# 没有空页框时赶走谁？K['repl']：FIFO 先进先出、LRU 最近最久没用、CLOCK 时钟（看访问位）、ECLOCK 改进型时钟（看访问位和修改位）。
# 另写一个 refsim：给一串页号，算出五种算法（再加上 OPT 最佳）各缺页几次，和 408 的题一样。
K.update(hand=0)


def resident():
    return sorted(K['fowner'])


def victim():
    alg = K['repl']
    fr = [f for f in resident() if K['fref'].get(f) == 1]
    if not fr:
        return None
    pte = lambda f: K['fowner'][f][0]['pt'][K['fowner'][f][1]]
    if alg == 'LRU':
        return min(fr, key=lambda f: pte(f)['t'])
    if alg in ('CLOCK', 'ECLOCK'):
        n = len(fr)
        if alg == 'CLOCK':
            for k in range(2 * n + 1):
                f = fr[K['hand'] % n]
                K['hand'] += 1
                if pte(f)['a']:
                    pte(f)['a'] = 0             # 给它第二次机会
                else:
                    return f
        else:
            for rnd in range(4):
                for k in range(n):
                    f = fr[(K['hand'] + k) % n]
                    p = pte(f)
                    if rnd % 2 == 0 and p['a'] == 0 and p['d'] == 0:
                        K['hand'] += k + 1
                        return f
                    if rnd % 2 == 1:
                        if p['a'] == 0 and p['d'] == 1:
                            K['hand'] += k + 1
                            return f
                        p['a'] = 0
        return fr[0]
    while K['fifo']:                            # FIFO
        f = K['fifo'].popleft()
        if f in K['fowner'] and K['fref'].get(f) == 1:
            return f
    return fr[0]


def refsim(refs, n, alg):
    """纯粹按一串页号算：返回 (缺页次数, 每一步页框里的样子, 每一步缺没缺)"""
    frames, order, use, abit, hand, faults, rows, miss = [], [], {}, {}, 0, 0, [], []
    for i, r in enumerate(refs):
        hit = r in frames
        if hit:
            use[r] = i
            abit[r] = 1
        else:
            faults += 1
            if len(frames) < n:
                frames.append(r)
            else:
                if alg == 'FIFO':
                    out = order.pop(0)
                elif alg == 'LRU':
                    out = min(frames, key=lambda p: use[p])
                elif alg == 'OPT':
                    fut = refs[i + 1:]
                    out = max(frames, key=lambda p: fut.index(p) if p in fut else 10 ** 9)
                else:                           # CLOCK：指针转到第一个访问位为 0 的
                    while abit[frames[hand]]:
                        abit[frames[hand]] = 0
                        hand = (hand + 1) % n
                    out = frames[hand]
                k = frames.index(out)
                frames[k] = r
                if out in order:
                    order.remove(out)
                if alg == 'CLOCK':
                    hand = (k + 1) % n
            order.append(r)
            use[r] = i
            abit[r] = 1
        rows.append(list(frames))
        miss.append(not hit)
    return faults, rows, miss


def demo():
    refs = [3, 1, 4, 1, 5, 2, 6, 5, 3, 5, 8, 9, 7, 9, 3, 2, 3, 8, 4, 6]   # 圆周率的头二十位
    print('页号串', ' '.join(map(str, refs)), '（圆周率的头二十位），3 个页框：')
    for alg in ('OPT', 'FIFO', 'LRU', 'CLOCK'):
        f, rows, miss = refsim(refs, 3, alg)
        print(f'  {alg:<5} 缺页 {f:>2} 次，缺页率 {f / len(refs):.0%}')
    belady = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
    print('FIFO 的怪事（贝拉迪异常）：', ' '.join(map(str, belady)))
    for n in (3, 4):
        print(f'  {n} 个页框：缺页 {refsim(belady, n, "FIFO")[0]} 次')
    print('真的跑起来：三个进程各有 5 页数据（第一页最常用），转 4 圈，一共只有 12 个页框：')
    for alg in ('FIFO', 'LRU', 'CLOCK', 'ECLOCK'):
        reset()
        K['policy'] = 'RR'
        K['repl'] = alg
        set_frames(12)
        for n in '甲乙丙':
            spawn(n, p_hot(5, 4), size=5 * PAGE)
        run()
        print(f'  {alg:<6} 缺页 {K["faults"]:>3} 次，写回 {K["writebacks"]:>3} 次，一共 {CLK["now"]:>6} 拍')
