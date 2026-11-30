# 第 20 步新写的代码
# ---------- 第 20 步 · 五段流水线：取指 译码 执行 访存 写回 ----------
def decode(w, pc):
    """译码：拆字段；还要说清楚这条指令读哪两个寄存器（ra、rb）、写哪一个（dst）、读不读写标志"""
    op, rd, rs, rt, fn = w >> 12, (w >> 9) & 7, (w >> 6) & 7, (w >> 3) & 7, w & 7
    d = {'w': w, 'pc': pc, 'op': op, 'rd': rd, 'rs': rs, 'rt': rt, 'fn': fn,
         'ra': 0, 'rb': 0, 'dst': 0, 'rf': False, 'wf': False}
    if op in (0, 1, 11):
        d['ra'], d['rb'], d['dst'], d['wf'] = rs, rt, rd, op != 11
    elif op == 2:
        d['ra'], d['dst'], d['wf'] = rs, rd, True
    elif op == 3:
        d['ra'], d['dst'] = rs, rd
    elif op == 4:
        d['ra'], d['rb'] = rs, rd
    elif op == 5:
        d['dst'] = rd
    elif op == 6:
        d['rb'], d['dst'] = rd, rd
    elif op == 7:
        d['rf'] = rd != 0                 # 无条件的 B 不看标志
    elif op == 8:
        d['dst'] = 7
    elif op == 9:
        d['ra'] = rs
    elif op == 10:
        if rd == 3:
            d['wf'] = True                # IRET 要把标志还回去（第 25 步）
        if rd == 4:
            d['dst'] = rs
        if rd == 5:
            d['ra'] = rs
    d['src'] = [x for x in (d['ra'], d['rb']) if x]
    return d


TICKERS = []          # 每一拍都要动一下的设备（第 24 步以后才有）


def pipe_new(prog, mem=None):
    p = new_cpu(prog, mem)
    p.update({'IFID': None, 'IDEX': None, 'EXMEM': None, 'MEMWB': None, 'cycle': 0, 'retired': 0,
              'stall_data': 0, 'flushed': 0, 'freeze': 0, 'stall_mem': 0, 'stop_fetch': False,
              'halted': False, 'seq': 0, 'log': {}, 'names': {}, 'keep': 0,
              'branches': 0, 'mispredict': 0, 'efl': (0, 0, 0, 0)})
    return p


def note(p, lat, ch):
    """记下这一拍某条指令在哪一段（画时空图用）"""
    if lat is not None and lat['id'] <= p['keep']:
        p['log'].setdefault(lat['id'], {})[p['cycle']] = ch


def stage_wb(p):
    e = p['MEMWB']
    if e is None:
        return
    d = e['d']
    note(p, d, 'W')
    if d['dst'] and e['res'] is not None:
        p['r'][d['dst']] = wrap(e['res'])
    if e['flags'] is not None:
        p['f'] = e['flags']
    p['retired'] = p['retired'] + 1
    if d['op'] == 10 and d['rd'] == 0:
        p['halted'] = True


def dmem_read(p, a):
    return mem_load(p, a)


def dmem_write(p, a, v):
    mem_store(p, a, v)


def stage_mem(p):
    e = p['EXMEM']
    if e is None:
        return None
    note(p, e['d'], 'M')
    if e['d']['op'] == 3:
        e['res'] = dmem_read(p, e['addr'])
    elif e['d']['op'] == 4:
        dmem_write(p, e['addr'], e['sd'])
    return e


def operands(p, d):
    """没有旁路：用译码时从寄存器堆读出来的值"""
    return d['va'], d['vb']


def ex_flags(p, d):
    return p['f']


def bp_update(p, d, taken, target):
    pass                                  # 第 22 步才有分支预测


def stage_ex(p):
    d = p['IDEX']
    if d is None:
        return None, None
    note(p, d, 'X')
    a, b = operands(p, d)
    op, w, pc = d['op'], d['w'], d['pc']
    e = {'d': d, 'res': None, 'flags': None, 'addr': 0, 'sd': b}
    nxt = wrap(pc + 1)
    force = False
    if op == 0:
        e['res'], e['flags'] = ALU(d['fn'], a, b)
    elif op == 1:
        e['res'] = md_unit(d['fn'] & 3, a, b)
        e['flags'] = nz(e['res'])
    elif op == 2:
        e['res'], e['flags'] = ALU(0, a, wrap(sext(w, 6)))
    elif op in (3, 4):
        e['addr'] = wrap(a + sext(w, 6))
    elif op == 5:
        e['res'] = w & 255
    elif op == 6:
        e['res'] = (b & 255) | ((w & 255) << 8)
    elif op == 7:
        if cond_ok(ex_flags(p, d), d['rd']):
            nxt = wrap(pc + 1 + sext(w, 9))
    elif op == 8:
        e['res'] = wrap(pc + 1)
        nxt = wrap(pc + 1 + sext(w, 12))
    elif op == 9:
        nxt = a
    elif op == 10:
        k = d['rd']
        force = k in (1, 2, 5)            # 改了状态的指令：后面已经取进来的都作废，重新取
        if k == 1:
            p['ie'] = 1
        elif k == 2:
            p['ie'] = 0
        elif k == 3:
            nxt, p['ie'] = p['epc'], 1
            e['flags'] = p['efl']
        elif k == 4:
            e['res'] = p['epc']
        elif k == 5:
            p['epc'] = a
    elif op == 11:
        e['res'] = fp_unit(d['fn'] % 3, a, b)
    if op in (7, 8, 9):
        p['branches'] = p['branches'] + 1
        bp_update(p, d, nxt != wrap(pc + 1), nxt)
    if (op == 10 and d['rd'] == 0) or op > 11:
        return e, 'halt'
    if nxt != d['pred'] or force:
        if op in (7, 8, 9):
            p['mispredict'] = p['mispredict'] + 1
        return e, nxt
    return e, None


def hazard(p, d):
    """没有旁路：要读的寄存器，前面那两条（正在执行、正在访存）还没写回，就得等"""
    for o in (p['IDEX'], p['EXMEM'] and p['EXMEM']['d']):
        if o and o['dst'] and o['dst'] in d['src']:
            return True
    if d['rf'] and p['IDEX'] and p['IDEX']['wf']:
        return True                       # 要看标志，前一条刚好在改标志
    return False


def stage_id(p):
    f = p['IFID']
    if f is None:
        return None, False
    d = decode(f['w'], f['pc'])
    d['pred'], d['id'] = f['pred'], f['id']
    if hazard(p, d):
        note(p, d, 'd')                   # 小写：在这一段等着
        p['stall_data'] = p['stall_data'] + 1
        return None, True
    note(p, d, 'D')
    d['va'] = p['r'][d['ra']] if d['ra'] else 0
    d['vb'] = p['r'][d['rb']] if d['rb'] else 0
    return d, False


def predict(p, pc):
    return wrap(pc + 1)                   # 先不猜：总以为下一条就是挨着的那条


def stage_if(p, stall):
    if stall:
        return p['IFID']                  # 译码段在等：取指段也停住
    if p['stop_fetch']:
        return None
    pc = p['pc']
    p['seq'] = p['seq'] + 1
    f = {'w': p['mem'][pc], 'pc': pc, 'pred': predict(p, pc), 'id': p['seq']}
    if p['seq'] <= p['keep']:
        p['names'][p['seq']] = (pc, dis(f['w'], pc))
    note(p, f, 'F')
    p['pc'] = f['pred']
    return f


def pipe_cycle(p):
    p['cycle'] = p['cycle'] + 1
    for t in TICKERS:
        t(p)
    if p['freeze'] > 0:                   # 访存还没完：整条流水线冻住这一拍
        p['freeze'] = p['freeze'] - 1
        p['stall_mem'] = p['stall_mem'] + 1
        for lat in (p['IFID'], p['IDEX'], p['EXMEM'] and p['EXMEM']['d'], p['MEMWB'] and p['MEMWB']['d']):
            note(p, lat, '=')
        return
    stage_wb(p)                           # 先写回（前半拍写，后半拍读）
    memwb = stage_mem(p)
    exmem, redirect = stage_ex(p)
    idex, stall = stage_id(p)
    ifid = stage_if(p, stall)
    if redirect is not None:              # 猜错了，或者要停：后面取进来的两条作废
        for lat in (ifid, idex):
            if lat:
                p['flushed'] = p['flushed'] + 1
                note(p, lat, '×')
        ifid = idex = None
        if redirect == 'halt':
            p['stop_fetch'] = True
        else:
            p['pc'] = redirect
    p['MEMWB'], p['EXMEM'], p['IDEX'], p['IFID'] = memwb, exmem, idex, ifid


def pipe_run(prog, limit=300000, keep=0, maker=None):
    p = (maker or pipe_new)(prog)
    p['keep'] = keep
    while not p['halted'] and p['cycle'] < limit:
        pipe_cycle(p)
    return p


def show_pipe(p, n=12, cycles=30):
    """画时空图：一行一条指令，一列一拍。F 取指 D 译码 X 执行 M 访存 W 写回；d 在等，× 作废，= 冻住"""
    print('    指令' + ' ' * 14 + ''.join(str(c % 10) for c in range(1, cycles + 1)))
    for i in range(1, n + 1):
        if i not in p['names']:
            break
        pc, text = p['names'][i]
        row = ''.join(p['log'].get(i, {}).get(c, '.') for c in range(1, cycles + 1))
        print(f'{hx(pc)} {text:18} {row}')


def pipe_stats(p):
    return (f'{p["retired"]} 条 {p["cycle"]} 拍，CPI {p["cycle"] / max(1, p["retired"]):.2f}；'
            f'等数据 {p["stall_data"]} 拍，作废 {p["flushed"]} 条')


def demo():
    p = pipe_run(asm(P_SUM), keep=14)
    show_pipe(p, 14, 34)
    for name, src in PROGS:
        prog = asm(src)
        p = pipe_run(prog)
        ref = iss_run(new_cpu(prog))
        print(f'{name}：输出 {out_text(p)}；{pipe_stats(p)}' + ('' if compare(p, ref) else '  和标准答案不一样！'))
