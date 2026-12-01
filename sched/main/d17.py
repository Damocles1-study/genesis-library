# 第 17 步新写的代码
# ---------- 第 17 步 · 快表 ----------
# 每次访存都要先读页表，等于多访问一次内存。快表（TLB）记住最近用过的几项“页号 → 页框”。
# 快表里的每一项带一个地址空间号（ASID = mm 的编号）；不带的话，每次换进程都得把快表清空。
TLB_SIZE = 8
K.update(tlb=[], tlb_hit=0, tlb_miss=0, asid=True, last_mm=None)


def walk(mm, vpn):
    asid = mm['id']
    for e in K['tlb']:
        if e[1] == vpn and (e[0] == asid or not K['asid']):
            K['tlb_hit'] += 1
            K['tlb'].remove(e)
            K['tlb'].append(e)                  # 最近用过的放到最后（替换时赶走最前面的）
            return e[2]
    K['tlb_miss'] += 1
    pte = mm['pt'].get(vpn)
    if pte is not None and pte['v']:
        if len(K['tlb']) >= TLB_SIZE:
            K['tlb'].pop(0)
        K['tlb'].append((asid, vpn, pte))
    return pte


def tlb_drop(mm, vpn):
    K['tlb'][:] = [e for e in K['tlb'] if not (e[0] == mm['id'] and e[1] == vpn)]


_load4 = load


def load(t):
    if not K['asid'] and K['last_mm'] is not t['mm']:
        K['tlb'].clear()                        # 没有地址空间号：换了地址空间，快表全作废
    K['last_mm'] = t['mm']
    _load4(t)


_reset16 = reset


def reset():
    _reset16()
    K.update(tlb=[], tlb_hit=0, tlb_miss=0, last_mm=None)


def p_sum_pages(pages, rounds):
    """把数据区每一页的第一个字加起来，转好几圈"""
    return f'''
start:  SET r4, {rounds}
round:  SET r5, data
        LLI r3, {pages}
pg:     LW r1, 0(r5)
        ADD r2, r2, r1
        SET r1, 256
        ADD r5, r5, r1
        ADDI r3, r3, -1
        BNE pg
        ADDI r4, r4, -1
        BNE round
        SYS 0
        .org 0x100
data:   .word 1
'''


def demo():
    global QUANTUM
    print('两个进程各在 6 页数据上转 20 圈（快表 8 项）：')
    for asid, q in ((True, 50), (False, 50), (True, 10), (False, 10)):
        QUANTUM = q
        print(f'  时间片 {q}：', end='')
        reset()
        K['policy'] = 'RR'
        K['asid'] = asid
        spawn('A', p_sum_pages(6, 20), size=6 * PAGE)
        spawn('B', p_sum_pages(6, 20), size=6 * PAGE)
        run()
        h = K['tlb_hit'] / (K['tlb_hit'] + K['tlb_miss'])
        print(f'{"带地址空间号" if asid else "换进程就清空"}：命中 {K["tlb_hit"]}、没命中 {K["tlb_miss"]}，命中率 {h:.1%}；切换 {K["switches"]} 次；有效访问时间 {100 * h + 200 * (1 - h):.1f} 纳秒')
    QUANTUM = 50
    print('（有效访问时间假设访存 100 纳秒、查快表不花时间：命中率 × 100 + (1 − 命中率) × 200）')
