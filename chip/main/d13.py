# 第 13 步新写的代码
# ---------- 第 13 步 · 虚拟存储：快表、页表、Cache 连起来 ----------
# 虚拟地址 16 位 = 页号 6 位 + 页内地址 10 位（一页 1024 个字）
# 页表放在内存 E000 开始；每个页表项：第 15 位有效、14 位脏、13 位访问过、低 6 位页框号
PAGE_BITS = 10
PT_BASE = 0xE000
PHYS = [0] * 65536
MMU = {'tlb': [], 'tlb_size': 4, 'clock': 0, 'free': [8, 9, 10, 11], 'fifo': [],
       'tlb_hit': 0, 'tlb_miss': 0, 'faults': 0, 'disk_writes': 0}
DCACHE = cache_new(16, 4, 2, 'D')


def tlb_find(vpn):
    for e in MMU['tlb']:
        if e['vpn'] == vpn:
            return e
    return None


def tlb_drop(vpn):
    MMU['tlb'] = [e for e in MMU['tlb'] if e['vpn'] != vpn]


def page_fault(vpn):
    """缺页：找一个空页框；没有空的就按先进先出赶走一页（脏的要先写回硬盘）"""
    MMU['faults'] = MMU['faults'] + 1
    if MMU['free']:
        frame = MMU['free'].pop(0)
    else:
        old = MMU['fifo'].pop(0)
        pte = PHYS[PT_BASE + old]
        frame = pte & 63
        if pte & 0x4000:
            MMU['disk_writes'] = MMU['disk_writes'] + 1
        PHYS[PT_BASE + old] = 0                # 那一页不在内存里了
        tlb_drop(old)                          # 快表里的那一条也要作废
    PHYS[PT_BASE + vpn] = 0x8000 | frame
    MMU['fifo'].append(vpn)
    return frame


def translate(va, write=False):
    """一次访存：快表 → 页表 → 物理地址 → Cache。返回 (物理地址, 这一次的记录)"""
    vpn, off = va >> PAGE_BITS, va & ((1 << PAGE_BITS) - 1)
    MMU['clock'] = MMU['clock'] + 1
    log = {'va': va, 'vpn': vpn}
    e = tlb_find(vpn)
    if e:
        MMU['tlb_hit'] = MMU['tlb_hit'] + 1
        log['tlb'] = '命中'
        log['pt'] = '—'
    else:
        MMU['tlb_miss'] = MMU['tlb_miss'] + 1
        log['tlb'] = '缺失'
        pte_addr = PT_BASE + vpn
        cache_access(DCACHE, pte_addr)         # 页表也在内存里：读它也要过 Cache
        if PHYS[pte_addr] & 0x8000:
            log['pt'] = '在内存'
        else:
            page_fault(vpn)
            log['pt'] = '缺页'
        if len(MMU['tlb']) >= MMU['tlb_size']:
            oldest = min(MMU['tlb'], key=lambda x: x['use'])
            MMU['tlb'].remove(oldest)
        e = {'vpn': vpn, 'frame': PHYS[pte_addr] & 63, 'use': 0}
        MMU['tlb'].append(e)
    e['use'] = MMU['clock']
    pte_addr = PT_BASE + vpn
    PHYS[pte_addr] = PHYS[pte_addr] | 0x2000 | (0x4000 if write else 0)
    pa = (e['frame'] << PAGE_BITS) | off
    log['pa'] = pa
    log['cache'] = '命中' if cache_access(DCACHE, pa, write) else '缺失'
    return pa, log


def demo():
    trace = [(0x0010, 0), (0x0011, 0), (0x0402, 1), (0x0010, 0), (0x0805, 0), (0x0C00, 1),
             (0x1000, 0), (0x0012, 0), (0x1401, 0), (0x0403, 0), (0x0013, 0), (0x1002, 1)]
    print('虚拟地址  页号  快表  页表    物理地址  Cache')
    for va, w in trace:
        pa, g = translate(va, w)
        print(f'{hx(va)}{"(写)" if w else "    "} {g["vpn"]:3}   {g["tlb"]}  {g["pt"]:4}  {hx(pa)}     {g["cache"]}')
    n = MMU['tlb_hit'] + MMU['tlb_miss']
    print(f'快表命中 {MMU["tlb_hit"]}/{n}，缺页 {MMU["faults"]} 次，写回硬盘 {MMU["disk_writes"]} 页；Cache 命中率 {hit_rate(DCACHE):.0%}')
    print('页表里还在内存的页：', [v for v in range(64) if PHYS[PT_BASE + v] & 0x8000])
