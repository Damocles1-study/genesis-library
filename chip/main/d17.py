# 第 17 步新写的代码
# ---------- 第 17 步 · 单周期数据通路：一拍做完一条 ----------
# 每一种指令要的控制信号（主控制器的真值表）
CTRL_COLS = ['写寄存器', '第二个数用立即数', '读内存', '写内存', '写回选谁', '条件分支', '跳转', '改标志']
CONTROL = {
    0: ('运算', 1, 0, 0, 0, 'ALU', 0, 0, 1),
    1: ('乘除', 1, 0, 0, 0, '乘除', 0, 0, 1),
    2: ('ADDI', 1, 1, 0, 0, 'ALU', 0, 0, 1),
    3: ('LW', 1, 1, 1, 0, '内存', 0, 0, 0),
    4: ('SW', 0, 1, 0, 1, '—', 0, 0, 0),
    5: ('LLI', 1, 0, 0, 0, '立即数', 0, 0, 0),
    6: ('LHI', 1, 0, 0, 0, '拼高位', 0, 0, 0),
    7: ('B 系列', 0, 0, 0, 0, '—', 1, 0, 0),
    8: ('JAL', 1, 0, 0, 0, 'PC+1', 0, 1, 0),
    9: ('JR', 0, 0, 0, 0, '—', 0, 2, 0),
    10: ('系统', 0, 0, 0, 0, '—', 0, 0, 0),
    11: ('浮点', 1, 0, 0, 0, '浮点', 0, 0, 0),
}


def sc_new(prog):
    cpu = new_cpu(prog)
    RF['r'] = cpu['r']                     # 寄存器堆用第 8 步那个
    return cpu


def sc_step(cpu):
    pc = cpu['pc']
    w = cpu['mem'][pc]                                         # ① 取指
    op, rd, rs, rt, fn = w >> 12, (w >> 9) & 7, (w >> 6) & 7, (w >> 3) & 7, w & 7
    if op not in CONTROL:
        cpu['run'] = False
        return
    name, regw, alusrc, memr, memw, wbsel, br, jmp, flagw = CONTROL[op]    # ② 译码：查真值表
    ra = rf_read(rs)                                           # ③ 读寄存器堆（两个读口）
    rb = rf_read(rd if op in (4, 6) else rt)
    b_in = wrap(sext(w, 6)) if alusrc else rb                  # 多路选择器：第二个数
    res, flags = ALU(fn if op == 0 else 0, ra, b_in)           # ④ ALU
    md = md_unit(fn & 3, ra, rb) if op == 1 else 0
    if flagw:
        cpu['f'] = nz(md) if op == 1 else flags
    data = mem_load(cpu, res) if memr else 0                   # ⑤ 访存
    if memw:
        mem_store(cpu, res, rb)
    pick = {'ALU': res, '内存': data, '立即数': w & 255, '拼高位': (rb & 255) | ((w & 255) << 8),
            'PC+1': wrap(pc + 1), '乘除': md, '浮点': fp_unit(fn % 3, ra, rb) if op == 11 else 0, '—': 0}
    if regw:
        rf_write(7 if op == 8 else rd, pick[wbsel])            # ⑥ 写回（门口放好）
    nxt = wrap(pc + 1)                                         # ⑦ 下一条在哪
    if br and cond_ok(cpu['f'], rd):
        nxt = wrap(pc + 1 + sext(w, 9))
    if jmp == 1:
        nxt = wrap(pc + 1 + sext(w, 12))
    if jmp == 2:
        nxt = ra
    if op == 10:
        if rd == 0:
            cpu['run'] = False
        elif rd == 1:
            cpu['ie'] = 1
        elif rd == 2:
            cpu['ie'] = 0
        elif rd == 3:
            nxt, cpu['ie'] = cpu['epc'], 1
    rf_tick()                                                  # 时钟沿：寄存器和 PC 一起变
    cpu['pc'] = nxt
    cpu['count'] = cpu['count'] + 1


def path_delays():
    """每类指令一拍里要走过哪些部件。部件的延迟（门的个数）：ALU 和读口是前面量出来的"""
    alu_t = alu(0, 0, 0)[2]
    rf_t = value(rf_read_gates(0))[1]
    d = {'取指': 40, '读寄存器': rf_t, 'ALU': alu_t, '访存': 40, '写回': 3, '乘法器': 16 * alu_t}
    paths = {'运算': ['取指', '读寄存器', 'ALU', '写回'],
             '乘除': ['取指', '读寄存器', '乘法器', '写回'],   # 一拍做完乘法：16 行加法器叠起来
             'LW': ['取指', '读寄存器', 'ALU', '访存', '写回'],
             'SW': ['取指', '读寄存器', 'ALU', '访存'],
             '分支': ['取指', 'ALU'],
             'JAL': ['取指', 'ALU', '写回']}
    return d, {k: sum(d[x] for x in v) for k, v in paths.items()}


def compare(cpu, ref):
    return cpu['r'] == ref['r'] and cpu['out'] == ref['out']


def demo():
    global USE_GATES
    print(f'{"指令":6}' + ' '.join(f'{c}' for c in CTRL_COLS))
    for op in range(12):
        row = CONTROL[op]
        print(f'{row[0]:6}' + ' '.join(f'{str(x):^{len(CTRL_COLS[i]) * 2 - 1}}' for i, x in enumerate(row[1:])))
    USE_GATES = True                     # 这一步用门搭的 ALU 跑
    for name, src in PROGS:
        prog = asm(src)
        cpu = sc_new(prog)
        while cpu['run'] and cpu['count'] < 100000:
            sc_step(cpu)
        ref = iss_run(new_cpu(prog))
        print(f'{name}：输出 {out_text(cpu)}，{cpu["count"]} 拍；和标准答案' + ('一样' if compare(cpu, ref) else '不一样！'))
    USE_GATES = False
    d, p = path_delays()
    print('部件延迟：', d)
    print('每类指令的路径：', p)
    print('时钟周期要按最慢的那一类定：', max(p.values()), '个门延迟；要是没有乘除指令，就是', max(v for k, v in p.items() if k != '乘除'))
