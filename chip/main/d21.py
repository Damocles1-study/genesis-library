# 第 21 步新写的代码
# ---------- 第 21 步 · 旁路：算出来就递过去，不等写回 ----------
FORWARD = True
hazard_plain = hazard                     # 留着第 20 步的版本，好比较
operands_plain = operands
ex_flags_plain = ex_flags


def hazard(p, d):
    """有了旁路，只剩“取数—使用”要等：上一条是 LW，这一条马上就要用它取出来的数"""
    if not FORWARD:
        return hazard_plain(p, d)
    o = p['IDEX']
    return bool(o and o['op'] == 3 and o['dst'] and o['dst'] in d['src'])


def forward(p, reg, v):
    e = p['EXMEM']                        # 前一条：刚算完，还在访存段
    if e and e['d']['dst'] == reg and e['d']['op'] != 3:
        p['fwd'] = p.get('fwd', 0) + 1
        return e['res']
    e = p['MEMWB']                        # 前两条：在写回段
    if e and e['d']['dst'] == reg:
        p['fwd'] = p.get('fwd', 0) + 1
        return e['res']
    return v


def operands(p, d):
    if not FORWARD:
        return operands_plain(p, d)
    a, b = d['va'], d['vb']
    if d['ra']:
        a = forward(p, d['ra'], a)
    if d['rb']:
        b = forward(p, d['rb'], b)
    return a, b


def ex_flags(p, d):
    if not FORWARD:
        return ex_flags_plain(p, d)
    for e in (p['EXMEM'], p['MEMWB']):
        if e and e['flags'] is not None:
            return e['flags']
    return p['f']


def demo():
    global FORWARD
    p = pipe_run(asm(P_SUM), keep=14)
    show_pipe(p, 14, 34)
    print('程序  没有旁路              有旁路')
    for name, src in PROGS:
        prog = asm(src)
        FORWARD = False
        a = pipe_run(prog)
        FORWARD = True
        b = pipe_run(prog)
        ok = compare(b, iss_run(new_cpu(prog)))
        print(f'{name}  {a["cycle"]:5} 拍 CPI {a["cycle"] / a["retired"]:.2f}  →  {b["cycle"]:5} 拍 CPI {b["cycle"] / b["retired"]:.2f}'
              f'（递了 {b.get("fwd", 0)} 次，取数—使用等了 {b["stall_data"]} 拍）' + ('' if ok else ' 不对！'))
