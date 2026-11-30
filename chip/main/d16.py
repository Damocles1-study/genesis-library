# 第 16 步新写的代码
# ---------- 第 16 步 · 指令集模拟器：一条一条地跑（以后当标准答案） ----------
CONSOLE = 0xFFF0              # 往这里写一个数就打印它；往 FFF1 写就打印一个字
CLASS = {0: '运算', 1: '乘除', 2: '运算', 3: '取数', 4: '存数', 5: '运算', 6: '运算',
         7: '分支', 8: '跳转', 9: '跳转', 10: '系统', 11: '浮点'}


def new_cpu(prog, mem=None):
    m = mem if mem is not None else [0] * 65536
    for a, w in prog['mem'].items():
        m[a] = w
    return {'pc': prog.get('start', 0), 'r': [0] * 8, 'f': (0, 0, 0, 0), 'mem': m, 'run': True,
            'ie': 0, 'epc': 0, 'count': 0, 'mix': {}, 'out': [], 'load': None, 'store': None, 'name': ''}


def mem_load(cpu, a):
    if cpu['load']:
        return cpu['load'](cpu, a)
    return cpu['mem'][a]


def mem_store(cpu, a, v):
    if cpu['store']:
        cpu['store'](cpu, a, v)
    elif a == CONSOLE:
        cpu['out'].append(str(signed(v)))
    elif a == CONSOLE + 1:
        cpu['out'].append(chr(v & 255))
    else:
        cpu['mem'][a] = wrap(v)


def out_text(cpu):
    s = ''
    for x in cpu['out']:
        s = s + (x if len(x) == 1 and not x.isdigit() else x + ' ')
    return s.strip()


def cond_ok(f, cc):
    N, Z, C, V = f
    return [True, Z == 1, Z == 0, N != V, N == V, C == 1, C == 0, N == 1][cc]


def nz(v):
    return ((v >> 15) & 1, int(v == 0), 0, 0)


def iss_step(cpu):
    pc = cpu['pc']
    w = cpu['mem'][pc]                    # 取指
    op, rd, rs, rt, fn = w >> 12, (w >> 9) & 7, (w >> 6) & 7, (w >> 3) & 7, w & 7
    r = cpu['r']
    nxt = wrap(pc + 1)
    k = CLASS.get(op, '非法')
    cpu['mix'][k] = cpu['mix'].get(k, 0) + 1
    cpu['count'] = cpu['count'] + 1
    res = None                            # 要写进 rd 的值
    if op == 0:
        res, cpu['f'] = ALU(fn, r[rs], r[rt])
    elif op == 1:
        res = md_unit(fn & 3, r[rs], r[rt])
        cpu['f'] = nz(res)
    elif op == 2:
        res, cpu['f'] = ALU(0, r[rs], wrap(sext(w, 6)))
    elif op == 3:
        res = mem_load(cpu, wrap(r[rs] + sext(w, 6)))
    elif op == 4:
        mem_store(cpu, wrap(r[rs] + sext(w, 6)), r[rd])
    elif op == 5:
        res = w & 255
    elif op == 6:
        res = (r[rd] & 255) | ((w & 255) << 8)
    elif op == 7:
        if cond_ok(cpu['f'], rd):
            nxt = wrap(pc + 1 + sext(w, 9))
    elif op == 8:
        r[7] = wrap(pc + 1)
        nxt = wrap(pc + 1 + sext(w, 12))
    elif op == 9:
        nxt = r[rs]
    elif op == 10:
        if rd == 0:
            cpu['run'] = False
        elif rd == 1:
            cpu['ie'] = 1
        elif rd == 2:
            cpu['ie'] = 0
        elif rd == 3:
            nxt, cpu['ie'] = cpu['epc'], 1
        elif rd == 4:
            if rs:
                r[rs] = cpu['epc']
        elif rd == 5:
            cpu['epc'] = r[rs]
    elif op == 11:
        res = fp_unit(fn % 3, r[rs], r[rt])
    else:
        cpu['run'] = False
        cpu['err'] = f'{hx(pc)} 不认识的指令 {hx(w)}'
    if res is not None and rd != 0:
        r[rd] = wrap(res)
    cpu['pc'] = nxt


def iss_run(cpu, limit=200000):
    while cpu['run'] and limit > 0:
        iss_step(cpu)
        limit = limit - 1
    return cpu


P_FACT = '''
; 用递归算 7 的阶乘
        SET r6, 0xE000     ; 栈从 E000 往下长
        LLI r1, 7
        CALL fact
        SET r2, 0xFFF0
        SW r1, 0(r2)       ; 打印结果
        HALT
; fact：参数和结果都放在 r1
fact:   CMP r1, r0
        BNE more
        LLI r1, 1          ; fact(0) = 1
        RET
more:   PUSH r7            ; 记住回哪儿
        PUSH r1            ; 记住 n
        ADDI r1, r1, -1
        CALL fact          ; r1 = fact(n - 1)
        POP r2
        MUL r1, r1, r2     ; r1 = fact(n - 1) × n
        POP r7
        RET
'''

P_SORT = '''
; 冒泡排序 8 个数，再一个一个打印
        SET r1, arr
        LLI r2, 7          ; 还要比几趟
outer:  MOV r3, r1         ; r3 指着这一次比的两个数
        MOV r4, r2         ; 这一趟比几次
inner:  LW r5, 0(r3)
        LW r7, 1(r3)
        CMP r7, r5
        BGE keep           ; 后一个不比前一个小：不换
        SW r7, 0(r3)
        SW r5, 1(r3)
keep:   ADDI r3, r3, 1
        ADDI r4, r4, -1
        BNE inner
        ADDI r2, r2, -1
        BNE outer
        LLI r2, 8
        SET r4, 0xFFF0
show:   LW r5, 0(r1)
        SW r5, 0(r4)
        ADDI r1, r1, 1
        ADDI r2, r2, -1
        BNE show
        HALT
arr:    .word 5, -3, 12, 0, 7, -8, 2, 9
'''
PROGS = [('求和', P_SUM), ('阶乘', P_FACT), ('排序', P_SORT)]


def demo():
    for name, src in PROGS:
        cpu = iss_run(new_cpu(asm(src)))
        mix = '，'.join(f'{k} {v}' for k, v in sorted(cpu['mix'].items(), key=lambda x: -x[1]))
        print(f'{name}：输出 {out_text(cpu)}；走了 {cpu["count"]} 条（{mix}）')
    cpi = {'运算': 4, '取数': 5, '存数': 4, '分支': 3, '跳转': 3, '乘除': 20, '系统': 3, '浮点': 4}
    cpu = iss_run(new_cpu(asm(P_SORT)))
    cyc = sum(cpi[k] * v for k, v in cpu['mix'].items())
    print(f'排序程序：如果每类指令要的拍数是 {cpi}')
    print(f'  平均 CPI = {cyc} ÷ {cpu["count"]} = {cyc / cpu["count"]:.2f}；主频 100 MHz 时，MIPS = {100 / (cyc / cpu["count"]):.1f}')
