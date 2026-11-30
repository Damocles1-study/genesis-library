# 第 12 步新写的代码
# ---------- 第 12 步 · 换谁出去、写到哪儿：替换策略、写策略、两级 Cache ----------
MEMSTAT = {'read_words': 0, 'write_words': 0}


def cache_new(lines=8, block=4, ways=1, name='Cache', policy='LRU', write='back', alloc=True, lower=None):
    """policy：LRU（最久没用的出去）、FIFO（最早进来的出去）、RAND（随便挑）
    write：back（写回：先只写 Cache，被挤出去时整块写回）、through（全写：每次都写到下一层）
    alloc：写不命中时要不要把块搬进来；lower：下一层（另一块 Cache，没有就是内存）"""
    sets = lines // ways
    c = {'name': name, 'lines': lines, 'block': block, 'ways': ways, 'sets': sets,
         'off': lg(block), 'idx': lg(sets), 'tag': 16 - lg(block) - lg(sets),
         'policy': policy, 'write': write, 'alloc': alloc, 'lower': lower,
         'v': [], 't': [], 'use': [], 'born': [], 'dirty': [],
         'hits': 0, 'miss': 0, 'clock': 0, 'wb': 0, 'rnd': random.Random(12)}
    for s in range(sets):
        for k in ('v', 't', 'use', 'born', 'dirty'):
            c[k].append([0] * ways)
    return c


def lower_read_block(c, base):
    if c['lower'] is None:
        MEMSTAT['read_words'] = MEMSTAT['read_words'] + c['block']
    else:
        cache_access(c['lower'], base)


def lower_write(c, addr, n):
    if c['lower'] is None:
        MEMSTAT['write_words'] = MEMSTAT['write_words'] + n
    else:
        cache_access(c['lower'], addr, write=True)


def pick_victim(c, idx):
    for w in range(c['ways']):
        if not c['v'][idx][w]:
            return w
    if c['policy'] == 'RAND':
        return c['rnd'].randrange(c['ways'])
    key = c['use'] if c['policy'] == 'LRU' else c['born']
    best = 0
    for w in range(c['ways']):
        if key[idx][w] < key[idx][best]:
            best = w
    return best


def cache_access(c, addr, write=False):
    tag, idx, off = split(c, addr)
    c['clock'] = c['clock'] + 1
    for w in range(c['ways']):
        if c['v'][idx][w] and c['t'][idx][w] == tag:
            c['hits'] = c['hits'] + 1
            c['use'][idx][w] = c['clock']
            if write:
                if c['write'] == 'back':
                    c['dirty'][idx][w] = 1          # 只记一笔“脏了”
                else:
                    lower_write(c, addr, 1)         # 全写：马上写到下一层
            return True
    c['miss'] = c['miss'] + 1
    if write and not c['alloc']:
        lower_write(c, addr, 1)                     # 写不命中、不搬进来：直接写下一层
        return False
    w = pick_victim(c, idx)
    if c['v'][idx][w] and c['dirty'][idx][w]:
        old = (c['t'][idx][w] * c['sets'] + idx) * c['block']
        lower_write(c, old, c['block'])             # 被挤出去的块是脏的：整块写回
        c['wb'] = c['wb'] + 1
    lower_read_block(c, addr - off)
    c['v'][idx][w], c['t'][idx][w] = 1, tag
    c['use'][idx][w] = c['born'][idx][w] = c['clock']
    c['dirty'][idx][w] = 0
    if write:
        if c['write'] == 'back':
            c['dirty'][idx][w] = 1
        else:
            lower_write(c, addr, 1)
    return False


def trace_matmul(n=8, order='ijk'):
    """C = A × B 的访存顺序。A、B、C 各 n×n 个字，放在 2000、2100、2200"""
    A, B, C = 0x2000, 0x2100, 0x2200
    tr = []
    for i in range(n):
        if order == 'ijk':
            for j in range(n):
                tr.append((C + i * n + j, False))
                for k in range(n):
                    tr += [(A + i * n + k, False), (B + k * n + j, False)]
                tr.append((C + i * n + j, True))
        else:
            for k in range(n):
                tr.append((A + i * n + k, False))
                for j in range(n):
                    tr += [(C + i * n + j, False), (B + k * n + j, False), (C + i * n + j, True)]
    return tr


def run_rw(c, tr):
    for a, w in tr:
        cache_access(c, a, w)
    return hit_rate(c)


def demo():
    tr = trace_matmul()
    print('矩阵乘法（8×8，ijk 顺序）一共访存', len(tr), '次；Cache 16 行、每块 4 字、2 路组相联：')
    for pol in ('LRU', 'FIFO', 'RAND'):
        print(f'  {pol:4} 命中率 {run_rw(cache_new(16, 4, 2, policy=pol), tr):.1%}')
    print('写策略：往内存里写了多少个字')
    for wr, al, name in [('back', True, '写回 + 写分配'), ('through', True, '全写 + 写分配'), ('through', False, '全写 + 不写分配')]:
        MEMSTAT['read_words'] = MEMSTAT['write_words'] = 0
        c = cache_new(16, 4, 2, write=wr, alloc=al)
        run_rw(c, tr)
        if wr == 'back':           # 最后还脏着的块，算它们最后都要写回
            MEMSTAT['write_words'] += sum(sum(row) for row in c['dirty']) * c['block']
        print(f'  {name:9} 读 {MEMSTAT["read_words"]:5} 字，写 {MEMSTAT["write_words"]:5} 字')
    print('换个循环顺序（ikj）：命中率', f'{run_rw(cache_new(16, 4, 2), trace_matmul(order="ikj")):.1%}')
    MEMSTAT['read_words'] = MEMSTAT['write_words'] = 0
    L2 = cache_new(64, 8, 4, 'L2')
    L1 = cache_new(8, 4, 1, 'L1', lower=L2)
    run_rw(L1, tr)
    m1 = 1 - hit_rate(L1)
    m2 = 1 - hit_rate(L2)
    print(f'两级：L1 命中率 {hit_rate(L1):.1%}，L2 局部命中率 {hit_rate(L2):.1%}')
    print(f'平均访存时间 = 1 + {m1:.3f} × (6 + {m2:.3f} × 40) = {1 + m1 * (6 + m2 * 40):.2f} 拍（只有 L1 是 {1 + m1 * 40:.2f} 拍）')
