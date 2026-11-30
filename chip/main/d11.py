# 第 11 步新写的代码
# ---------- 第 11 步 · Cache：地址切三段 ----------
def lg(n):
    return n.bit_length() - 1


def cache_new(lines=8, block=4, ways=1, name='Cache'):
    sets = lines // ways
    c = {'name': name, 'lines': lines, 'block': block, 'ways': ways, 'sets': sets,
         'off': lg(block), 'idx': lg(sets), 'tag': 16 - lg(block) - lg(sets),
         'v': [], 't': [], 'use': [], 'hits': 0, 'miss': 0, 'clock': 0}
    for s in range(sets):
        c['v'].append([0] * ways)
        c['t'].append([0] * ways)
        c['use'].append([0] * ways)
    return c


def split(c, addr):
    """地址切三段：标记（tag）、组号（index）、块内地址（offset）"""
    off = addr % c['block']
    idx = (addr // c['block']) % c['sets']
    tag = addr // (c['block'] * c['sets'])
    return tag, idx, off


def cache_access(c, addr, write=False):
    """访问一次：命中返回 True。没命中就把整块搬进来，挤掉最久没用的那一行（LRU）"""
    tag, idx, off = split(c, addr)
    c['clock'] = c['clock'] + 1
    for w in range(c['ways']):
        if c['v'][idx][w] and c['t'][idx][w] == tag:
            c['hits'] = c['hits'] + 1
            c['use'][idx][w] = c['clock']
            return True
    c['miss'] = c['miss'] + 1
    victim = 0
    for w in range(c['ways']):
        if not c['v'][idx][w]:
            victim = w
            break
        if c['use'][idx][w] < c['use'][idx][victim]:
            victim = w
    c['v'][idx][victim] = 1
    c['t'][idx][victim] = tag
    c['use'][idx][victim] = c['clock']
    return False


def hit_rate(c):
    n = c['hits'] + c['miss']
    return c['hits'] / n if n else 0


def cache_bits(c):
    """一共要多少位：每行 = 1 位有效 + 标记 + 数据"""
    per = 1 + c['tag'] + c['block'] * 16
    return per, per * c['lines']


def run_trace(c, trace):
    for a in trace:
        cache_access(c, a)
    return hit_rate(c)


def by_rows(base, n):
    return [base + i * n + j for i in range(n) for j in range(n)]


def by_cols(base, n):
    return [base + i * n + j for j in range(n) for i in range(n)]


def demo():
    c = cache_new(8, 4, 1)
    print(f'8 行、每块 4 个字、直接映射：标记 {c["tag"]} 位 | 组号 {c["idx"]} 位 | 块内 {c["off"]} 位')
    per, tot = cache_bits(c)
    print(f'每行 {per} 位，一共 {tot} 位，其中数据 {8 * 4 * 16} 位')
    a = 0x2345
    print(f'地址 {hx(a)} = {bits(a)} → 标记 {split(c, a)[0]}，第 {split(c, a)[1]} 行，块内第 {split(c, a)[2]} 个')
    print('16×16 的数组（一行 16 个字），按行读和按列读：')
    for lines, block, ways in [(8, 4, 1), (8, 4, 2), (8, 4, 8), (16, 16, 1)]:
        r1 = run_trace(cache_new(lines, block, ways), by_rows(0x2000, 16))
        r2 = run_trace(cache_new(lines, block, ways), by_cols(0x2000, 16))
        print(f'  {lines:2} 行 × 每块 {block:2} 字，{ways} 路：按行 {r1:6.1%}  按列 {r2:6.1%}')
    tr = []
    for i in range(64):
        tr += [0x2000 + i, 0x2100 + i]       # A[i] 和 B[i] 刚好差 256 个字
    for ways in (1, 2):
        print(f'交替读 A[i]、B[i]，{ways} 路组相联：命中率 {run_trace(cache_new(8, 4, ways), tr):.1%}')
