# 第 27 步新写的代码
# ---------- 第 27 步 · 两个核：Cache 一致性（MESI） ----------
BUSM = {}


def mesi_new(n=2, lines=8, block=4):
    BUSM.clear()
    BUSM.update({'BusRd': 0, 'BusRdX': 0, 'BusUpgr': 0, '写回': 0, '作废': 0})
    return [{'st': ['I'] * lines, 'tag': [0] * lines, 'lines': lines, 'block': block, 'hit': 0, 'miss': 0}
            for k in range(n)]


def where(c, addr):
    blk = addr // c['block']
    return blk % c['lines'], blk // c['lines']


def mesi_access(cs, me, addr, write):
    """一个核访问一次。M 改过（独占），E 独占没改，S 大家都有，I 没有/作废"""
    c = cs[me]
    idx, tag = where(c, addr)
    if c['tag'][idx] != tag and c['st'][idx] != 'I':          # 这一行住着别的块：先请出去
        if c['st'][idx] == 'M':
            BUSM['写回'] = BUSM['写回'] + 1
        c['st'][idx] = 'I'
    st = c['st'][idx]
    others = [o for k, o in enumerate(cs) if k != me and o['tag'][idx] == tag and o['st'][idx] != 'I']
    if not write:
        if st != 'I':
            c['hit'] = c['hit'] + 1
            return
        c['miss'] = c['miss'] + 1
        BUSM['BusRd'] = BUSM['BusRd'] + 1                   # 总线上喊：“我要读这一块”
        for o in others:
            if o['st'][idx] == 'M':
                BUSM['写回'] = BUSM['写回'] + 1              # 改过的那家先把它写回去
            o['st'][idx] = 'S'
        c['tag'][idx], c['st'][idx] = tag, 'S' if others else 'E'
        return
    if st in ('M', 'E'):
        c['hit'] = c['hit'] + 1
        c['st'][idx] = 'M'                                   # E 变 M：不用告诉别人
        return
    if st == 'S':
        c['hit'] = c['hit'] + 1
        BUSM['BusUpgr'] = BUSM['BusUpgr'] + 1               # “我要改了，你们手里的作废”
    else:
        c['miss'] = c['miss'] + 1
        BUSM['BusRdX'] = BUSM['BusRdX'] + 1                 # “我要读来改”
    for o in others:
        if o['st'][idx] == 'M':
            BUSM['写回'] = BUSM['写回'] + 1
        o['st'][idx] = 'I'
        BUSM['作废'] = BUSM['作废'] + 1
    c['tag'][idx], c['st'][idx] = tag, 'M'


def two_cores(src0, src1, steps=20000):
    mem = [0] * 65536
    cs = mesi_new()
    cores = []
    for k, src in enumerate((src0, src1)):
        cpu = new_cpu(asm(src), mem)
        cpu['name'] = '核%d' % k

        def ld(cpu, a, k=k):
            if a < 0xF000:
                mesi_access(cs, k, a, False)
            return cpu['mem'][a]

        def st(cpu, a, v, k=k):
            if a >= 0xF000:
                cpu['out'].append(str(signed(v)))
                return
            mesi_access(cs, k, a, True)
            cpu['mem'][a] = wrap(v)
        cpu['load'], cpu['store'] = ld, st
        cores.append(cpu)
    while any(c['run'] for c in cores) and steps > 0:
        for c in cores:                   # 两个核轮流各走一条
            if c['run']:
                iss_step(c)
        steps = steps - 1
    return cores, cs


P_PROD = '''
; 核 0：先把 8 个数写进 3000，再把 3100 的“好了”标志改成 1
        SET r1, 0x3000
        LLI r2, 8
        LLI r3, 1
fill:   SW r3, 0(r1)
        ADDI r1, r1, 1
        ADDI r3, r3, 1
        ADDI r2, r2, -1
        BNE fill
        SET r1, 0x3100
        LLI r2, 1
        SW r2, 0(r1)
        HALT
'''
P_CONS = '''
        .org 0x1000
; 核 1：一直看着标志，变成 1 了才去把那 8 个数加起来
start:  SET r1, 0x3100
spin:   LW r2, 0(r1)
        CMP r2, r0
        BEQ spin
        SET r1, 0x3000
        LLI r2, 8
        LLI r3, 0
sum:    LW r4, 0(r1)
        ADD r3, r3, r4
        ADDI r1, r1, 1
        ADDI r2, r2, -1
        BNE sum
        SET r1, 0xFFF0
        SW r3, 0(r1)
        HALT
'''


def counter(org, addr):
    return f'''
        .org {org}
start:  SET r1, {addr}
        LLI r2, 30
again:  LW r3, 0(r1)
        ADDI r3, r3, 1
        SW r3, 0(r1)
        ADDI r2, r2, -1
        BNE again
        HALT
'''


def demo():
    cores, cs = two_cores(P_PROD, P_CONS)
    print('生产者和消费者：核 1 输出', out_text(cores[1]))
    print(f'  核 0 命中 {cs[0]["hit"]} 缺失 {cs[0]["miss"]}；核 1 命中 {cs[1]["hit"]} 缺失 {cs[1]["miss"]}')
    print('  总线上的消息：', BUSM)
    for a, b, name in [(0x3200, 0x3201, '两个计数器挨着（同一块）'), (0x3200, 0x3210, '两个计数器隔开（不同块）')]:
        cores, cs = two_cores(counter(0, a), counter(0x1000, b))
        mem = cores[0]['mem']
        print(f'{name}：结果 {mem[a]} 和 {mem[b]}；作废 {BUSM["作废"]} 次，总线消息 {BUSM["BusRd"] + BUSM["BusRdX"] + BUSM["BusUpgr"]} 条')
