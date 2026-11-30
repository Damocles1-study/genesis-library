# 第 18 步新写的代码
# ---------- 第 18 步 · 多周期 + 硬布线控制器：一条指令分几拍 ----------
def setr(cpu, i, v):
    if i:
        cpu['r'][i] = wrap(v)


def do_micro(cpu, m):
    """做一个微操作。一拍里的几个微操作同时发生，这里按顺序写，但先后不影响结果"""
    w = cpu['IR']
    op, rd, rs, rt, fn = w >> 12, (w >> 9) & 7, (w >> 6) & 7, (w >> 3) & 7, w & 7
    if m == 'M[PC]→IR':
        cpu['IR'] = cpu['mem'][cpu['pc']]
    elif m == 'PC+1→PC':
        cpu['pc'] = wrap(cpu['pc'] + 1)
    elif m == 'R[rs]→A':
        cpu['A'] = cpu['r'][rs]
    elif m == 'R[rt]→B':
        cpu['B'] = cpu['r'][rt]
    elif m == 'R[rd]→B':
        cpu['B'] = cpu['r'][rd]
    elif m == 'A op B→Y':
        cpu['Y'], cpu['f'] = ALU(fn, cpu['A'], cpu['B'])
    elif m == 'A+imm6→Y':
        cpu['Y'], cpu['f'] = ALU(0, cpu['A'], wrap(sext(w, 6)))
    elif m == 'A+imm6→地址':
        cpu['Y'] = wrap(cpu['A'] + sext(w, 6))
    elif m == 'M[Y]→MDR':
        cpu['MDR'] = mem_load(cpu, cpu['Y'])
    elif m == 'B→M[Y]':
        mem_store(cpu, cpu['Y'], cpu['B'])
    elif m == 'Y→R[rd]':
        setr(cpu, rd, cpu['Y'])
    elif m == 'MDR→R[rd]':
        setr(cpu, rd, cpu['MDR'])
    elif m == 'imm8→R[rd]':
        setr(cpu, rd, w & 255)
    elif m == 'B拼imm8→R[rd]':
        setr(cpu, rd, (cpu['B'] & 255) | ((w & 255) << 8))
    elif m == '条件成立则PC+off9→PC':
        if cond_ok(cpu['f'], rd):
            cpu['pc'] = wrap(cpu['pc'] + sext(w, 9))
    elif m == 'PC→R7':
        setr(cpu, 7, cpu['pc'])
    elif m == 'PC+off12→PC':
        cpu['pc'] = wrap(cpu['pc'] + sext(w, 12))
    elif m == 'A→PC':
        cpu['pc'] = cpu['A']
    elif m == '16→CNT':
        cpu['CNT'] = 16
    elif m == 'A乘除B一拍':
        cpu['CNT'] = cpu['CNT'] - 1                   # 乘法器、除法器一拍走一步（第 5、6 步）
        if cpu['CNT'] == 0:
            cpu['Y'] = md_unit(fn & 3, cpu['A'], cpu['B'])
            cpu['f'] = nz(cpu['Y'])
    elif m == 'A浮点B→Y':
        cpu['Y'] = fp_unit(fn % 3, cpu['A'], cpu['B'])
    elif m == '系统':
        if rd == 0:
            cpu['run'] = False
        elif rd == 1:
            cpu['ie'] = 1
        elif rd == 2:
            cpu['ie'] = 0
        elif rd == 3:
            cpu['pc'], cpu['ie'] = cpu['epc'], 1


# 状态 → (这一拍的微操作, 下一个状态)。硬布线控制器就是把这张表直接做成门电路
STATES = {
    'IF': (['M[PC]→IR', 'PC+1→PC'], 'ID'),
    'ID': (['R[rs]→A', 'R[rt]→B'], '按操作码'),
    'EX运算': (['A op B→Y'], 'WB运算'),
    'WB运算': (['Y→R[rd]'], 'IF'),
    'EX加立即数': (['A+imm6→Y'], 'WB运算'),
    'EX取数地址': (['A+imm6→地址'], 'MEM读'),
    'MEM读': (['M[Y]→MDR'], 'WB取数'),
    'WB取数': (['MDR→R[rd]'], 'IF'),
    'EX存数地址': (['R[rd]→B', 'A+imm6→地址'], 'MEM写'),
    'MEM写': (['B→M[Y]'], 'IF'),
    'EX低位': (['imm8→R[rd]'], 'IF'),
    'EX高位': (['R[rd]→B'], 'WB高位'),
    'WB高位': (['B拼imm8→R[rd]'], 'IF'),
    'EX分支': (['条件成立则PC+off9→PC'], 'IF'),
    'EX调用': (['PC→R7', 'PC+off12→PC'], 'IF'),
    'EX返回': (['A→PC'], 'IF'),
    'EX系统': (['系统'], 'IF'),
    'EX乘除准备': (['16→CNT'], 'EX乘除'),
    'EX乘除': (['A乘除B一拍'], 'CNT不为0就再来'),
    'EX浮点': (['A浮点B→Y'], 'WB运算'),
}
DISPATCH = {0: 'EX运算', 1: 'EX乘除准备', 2: 'EX加立即数', 3: 'EX取数地址', 4: 'EX存数地址', 5: 'EX低位',
            6: 'EX高位', 7: 'EX分支', 8: 'EX调用', 9: 'EX返回', 10: 'EX系统', 11: 'EX浮点'}


def hardwired_next(state, cpu):
    nxt = STATES[state][1]
    if nxt == '按操作码':
        return DISPATCH.get(cpu['IR'] >> 12, '非法')
    if nxt == 'CNT不为0就再来':
        return state if cpu['CNT'] else 'WB运算'
    return nxt


def mc_new(prog):
    cpu = new_cpu(prog)
    cpu.update({'IR': 0, 'A': 0, 'B': 0, 'Y': 0, 'MDR': 0, 'CNT': 0, 'cycles': 0, 'by': {}})
    return cpu


def mc_run(prog, limit=500000):
    """多周期 CPU，硬布线控制：每一拍做当前状态的微操作，再算出下一个状态"""
    cpu = mc_new(prog)
    state, start, kind = 'IF', 0, ''
    while cpu['run'] and cpu['cycles'] < limit:
        if state == '非法':
            cpu['run'] = False
            break
        if state == 'IF':
            start = cpu['cycles']
            kind = CLASS.get(cpu['mem'][cpu['pc']] >> 12, '非法')
            cpu['count'] = cpu['count'] + 1
        for m in STATES[state][0]:
            do_micro(cpu, m)
        cpu['cycles'] = cpu['cycles'] + 1
        state = hardwired_next(state, cpu)
        if state == 'IF' or not cpu['run']:
            n, c = cpu['by'].get(kind, (0, 0))
            cpu['by'][kind] = (n + 1, c + cpu['cycles'] - start)
    return cpu


def demo():
    d, p = path_delays()
    T1 = max(p.values())                 # 单周期：一拍要等最慢的那条路
    T2 = max(d[k] for k in ('取指', '读寄存器', 'ALU', '访存', '写回')) + 2   # 多周期：一拍只等最慢的那个部件；乘法一拍走一步
    for name, src in PROGS:
        prog = asm(src)
        cpu = mc_run(prog)
        ref = iss_run(new_cpu(prog))
        by = '，'.join(f'{k} {c / n:.3g} 拍' for k, (n, c) in cpu['by'].items())
        print(f'{name}：输出 {out_text(cpu)}，{cpu["count"]} 条 {cpu["cycles"]} 拍，CPI {cpu["cycles"] / cpu["count"]:.2f}（{by}）' + ('' if compare(cpu, ref) else ' 和标准答案不一样！'))
        print(f'   单周期 {cpu["count"]} × {T1} = {cpu["count"] * T1} 个门延迟；多周期 {cpu["cycles"]} × {T2} = {cpu["cycles"] * T2}')
