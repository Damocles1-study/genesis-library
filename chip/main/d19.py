# 第 19 步新写的代码
# ---------- 第 19 步 · 微程序控制器：把控制信号写进一块 ROM ----------
MICRO_CMDS = ['M[PC]→IR', 'PC+1→PC', 'R[rs]→A', 'R[rt]→B', 'R[rd]→B', 'A op B→Y', 'A+imm6→Y', 'A+imm6→地址',
              'M[Y]→MDR', 'B→M[Y]', 'Y→R[rd]', 'MDR→R[rd]', 'imm8→R[rd]', 'B拼imm8→R[rd]',
              '条件成立则PC+off9→PC', 'PC→R7', 'PC+off12→PC', 'A→PC', '16→CNT', 'A乘除B一拍', 'A浮点B→Y', '系统']
MODES = ['顺序', '转移', '按操作码', '回取指', 'CNT不为0停这里']
# 控制存储器：(标号, 这一条微指令发出的微命令, 下址方式, 转移到哪)
CM_SRC = [
    ('IF', ['M[PC]→IR', 'PC+1→PC'], '顺序', None),
    ('ID', ['R[rs]→A', 'R[rt]→B'], '按操作码', None),
    ('EX运算', ['A op B→Y'], '顺序', None),
    ('WB运算', ['Y→R[rd]'], '回取指', None),
    ('EX加立即数', ['A+imm6→Y'], '转移', 'WB运算'),
    ('EX取数地址', ['A+imm6→地址'], '顺序', None),
    ('MEM读', ['M[Y]→MDR'], '顺序', None),
    ('WB取数', ['MDR→R[rd]'], '回取指', None),
    ('EX存数地址', ['R[rd]→B', 'A+imm6→地址'], '顺序', None),
    ('MEM写', ['B→M[Y]'], '回取指', None),
    ('EX低位', ['imm8→R[rd]'], '回取指', None),
    ('EX高位', ['R[rd]→B'], '顺序', None),
    ('WB高位', ['B拼imm8→R[rd]'], '回取指', None),
    ('EX分支', ['条件成立则PC+off9→PC'], '回取指', None),
    ('EX调用', ['PC→R7', 'PC+off12→PC'], '回取指', None),
    ('EX返回', ['A→PC'], '回取指', None),
    ('EX系统', ['系统'], '回取指', None),
    ('EX乘除准备', ['16→CNT'], '顺序', None),
    ('EX乘除', ['A乘除B一拍'], 'CNT不为0停这里', 'WB运算'),
    ('EX浮点', ['A浮点B→Y'], '转移', 'WB运算'),
]
ADDR = {lab: i for i, (lab, c, m, t) in enumerate(CM_SRC)}
MAP_ROM = {op: ADDR[DISPATCH[op]] for op in DISPATCH}         # 操作码 → 这条指令的微程序从哪一格开始
NA_BITS = (len(CM_SRC) - 1).bit_length()                     # 下址字段几位


def micro_word(i):
    """把第 i 条微指令编成一串 0 和 1：每个微命令一位（水平型），再加 3 位方式、几位下址"""
    lab, cmds, mode, tgt = CM_SRC[i]
    ctl = ''.join('1' if c in cmds else '0' for c in MICRO_CMDS)
    return ctl + bits(MODES.index(mode), 3) + bits(ADDR[tgt] if tgt else 0, NA_BITS)


CM = [micro_word(i) for i in range(len(CM_SRC))]            # 这就是那块 ROM


def micro_decode(word):
    n = len(MICRO_CMDS)
    cmds = [MICRO_CMDS[k] for k in range(n) if word[k] == '1']
    return cmds, MODES[int(word[n:n + 3], 2)], int(word[n + 3:], 2)


def micro_run(prog, limit=500000):
    """微程序控制器：每一拍从 ROM 里读一条微指令，照着发微命令，再按下址字段找下一条"""
    cpu = mc_new(prog)
    upc = 0
    while cpu['run'] and cpu['cycles'] < limit:
        if upc == 0:
            cpu['count'] = cpu['count'] + 1
        cmds, mode, na = micro_decode(CM[upc])
        for m in cmds:
            do_micro(cpu, m)
        cpu['cycles'] = cpu['cycles'] + 1
        if mode == '顺序':
            upc = upc + 1
        elif mode == '转移':
            upc = na
        elif mode == '按操作码':
            op = cpu['IR'] >> 12
            if op not in MAP_ROM:
                cpu['run'] = False
                break
            upc = MAP_ROM[op]
        elif mode == '回取指':
            upc = 0
        elif mode == 'CNT不为0停这里':
            upc = upc if cpu['CNT'] else na
    return cpu


FIELDS = [['M[PC]→IR', 'M[Y]→MDR', 'B→M[Y]'], ['R[rs]→A'], ['R[rt]→B', 'R[rd]→B'],
          ['A op B→Y', 'A+imm6→Y', 'A+imm6→地址', '16→CNT', 'A乘除B一拍', 'A浮点B→Y'],
          ['Y→R[rd]', 'MDR→R[rd]', 'imm8→R[rd]', 'B拼imm8→R[rd]', 'PC→R7'],
          ['PC+1→PC', '条件成立则PC+off9→PC', 'PC+off12→PC', 'A→PC'], ['系统']]


def demo():
    print('地址  标号        微命令位（水平型）     方式 下址')
    for i, w in enumerate(CM[:6]):
        n = len(MICRO_CMDS)
        print(f'{i:3}   {CM_SRC[i][0]:10} {w[:n]} {w[n:n + 3]} {w[n + 3:]}')
    print(f'……一共 {len(CM)} 条微指令，每条 {len(CM[0])} 位，控制存储器 {len(CM) * len(CM[0])} 位')
    for lab, cmds, m, t in CM_SRC:             # 检查：同一字段里的微命令不会同时出现（它们互斥）
        for f in FIELDS:
            assert sum(c in f for c in cmds) <= 1, lab
    fb = [len(f).bit_length() for f in FIELDS]
    print(f'改成字段直接编码：{len(FIELDS)} 个字段各要 {fb} 位，控制部分从 {len(MICRO_CMDS)} 位变成 {sum(fb)} 位')
    for name, src in PROGS:
        prog = asm(src)
        a = micro_run(prog)
        b = mc_run(prog)
        same = a['cycles'] == b['cycles'] and compare(a, b)
        print(f'{name}：输出 {out_text(a)}，{a["cycles"]} 拍；和硬布线的那台' + ('一模一样' if same else '不一样！'))
