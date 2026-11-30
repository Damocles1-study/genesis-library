# 第 15 步新写的代码
# ---------- 第 15 步 · 汇编器：小芯的指令系统 ----------
# 指令格式（16 位）：
#   R 型  操作码4 rd3 rs3 rt3 功能3   ：运算 0、乘除 1、浮点 11
#   I 型  操作码4 rd3 rs3 立即数6     ：ADDI 2、LW 3、SW 4
#   L 型  操作码4 rd3 0 立即数8       ：LLI 5、LHI 6
#   B 型  操作码4 条件3 偏移9         ：B 系列 7（目标 = 下一条的地址 + 偏移）
#   J 型  操作码4 偏移12              ：JAL 8（顺便把下一条的地址存进 r7）
#   JR 9：PC ← rs；系统 10：功能在 rd 那 3 位
ALUF = ['ADD', 'SUB', 'AND', 'OR', 'XOR', 'SHL', 'SHR', 'SAR']
MDF = ['MUL', 'MULH', 'DIV', 'REM']
CONDS = ['B', 'BEQ', 'BNE', 'BLT', 'BGE', 'BLO', 'BHS', 'BMI']
SYSF = ['HALT', 'EI', 'DI', 'IRET', 'MFE', 'MTE']
FPF = ['FADD', 'FSUB', 'FMUL']
TWO = ('SET', 'PUSH', 'POP')                 # 这几个“伪指令”占两个字


def sext(v, n):
    """把 n 位的数当补码读（符号扩展）"""
    v = v & ((1 << n) - 1)
    if v >> (n - 1):
        return v - (1 << n)
    return v


def reg(tok, ln):
    tok = tok.strip().lower()
    names = {'sp': 6, 'lr': 7}
    if tok in names:
        return names[tok]
    if len(tok) == 2 and tok[0] == 'r' and tok[1] in '01234567':
        return int(tok[1])
    raise SyntaxError(f'第 {ln} 行：“{tok}”不是寄存器')


def num(tok, labels, ln):
    """数：十进制、0x 十六进制、'字'，或者标号，可以加减一个数"""
    tok = tok.strip()
    for sign in ('+', '-'):
        k = tok.rfind(sign)
        if k > 0 and tok[k - 1] != "'":
            a, b = tok[:k], tok[k + 1:]
            return num(a, labels, ln) + (num(b, labels, ln) if sign == '+' else -num(b, labels, ln))
    if len(tok) == 3 and tok[0] == "'" and tok[2] == "'":
        return ord(tok[1])
    if tok in labels:
        return labels[tok]
    try:
        return int(tok, 0)
    except ValueError:
        raise SyntaxError(f'第 {ln} 行：不认识“{tok}”')


def check(v, lo, hi, what, ln):
    if not lo <= v <= hi:
        raise SyntaxError(f'第 {ln} 行：{what} {v} 超出了 {lo} 到 {hi}')
    return v


def clean_lines(text):
    out = []
    for ln, raw in enumerate(text.split('\n'), 1):
        line = raw.split(';')[0].strip()
        label = None
        if ':' in line and not line.startswith('.'):
            head, rest = line.split(':', 1)
            if head.strip().replace('_', 'a').isalnum():
                label, line = head.strip(), rest.strip()
        out.append((ln, label, line, raw.rstrip()))
    return out


def size_of(line):
    if line == '':
        return 0
    word = line.split()[0].upper()
    if word == '.WORD':
        return len(line[5:].split(','))
    if word == '.SPACE':
        return int(line.split()[1], 0)
    if word == '.STR':
        return len(line[line.index('"') + 1:line.rindex('"')]) + 1
    if word in TWO:
        return 2
    return 1


def encode(line, pc, labels, ln):
    parts = line.split(None, 1)
    m = parts[0].upper()
    args = [x.strip() for x in parts[1].split(',')] if len(parts) > 1 else []

    def mem_arg(a):           # 写法 imm(rs)
        k = a.index('(')
        return num(a[:k] or '0', labels, ln), reg(a[k + 1:a.index(')')], ln)

    if m in ALUF:
        return [(0 << 12) | reg(args[0], ln) << 9 | reg(args[1], ln) << 6 | reg(args[2], ln) << 3 | ALUF.index(m)]
    if m in MDF:
        return [(1 << 12) | reg(args[0], ln) << 9 | reg(args[1], ln) << 6 | reg(args[2], ln) << 3 | MDF.index(m)]
    if m in FPF:
        return [(11 << 12) | reg(args[0], ln) << 9 | reg(args[1], ln) << 6 | reg(args[2], ln) << 3 | FPF.index(m)]
    if m == 'ADDI':
        imm = check(num(args[2], labels, ln), -32, 31, '立即数', ln)
        return [(2 << 12) | reg(args[0], ln) << 9 | reg(args[1], ln) << 6 | (imm & 63)]
    if m in ('LW', 'SW'):
        imm, rs = mem_arg(args[1])
        check(imm, -32, 31, '偏移', ln)
        return [((3 if m == 'LW' else 4) << 12) | reg(args[0], ln) << 9 | rs << 6 | (imm & 63)]
    if m in ('LLI', 'LHI'):
        imm = check(num(args[1], labels, ln), 0, 255, '立即数', ln)
        return [((5 if m == 'LLI' else 6) << 12) | reg(args[0], ln) << 9 | imm]
    if m in CONDS:
        off = check(num(args[0], labels, ln) - (pc + 1), -256, 255, '分支偏移', ln)
        return [(7 << 12) | CONDS.index(m) << 9 | (off & 511)]
    if m in ('JAL', 'CALL'):
        off = check(num(args[0], labels, ln) - (pc + 1), -2048, 2047, '跳转偏移', ln)
        return [(8 << 12) | (off & 4095)]
    if m == 'JR':
        return [(9 << 12) | reg(args[0], ln) << 6]
    if m == 'RET':
        return [(9 << 12) | 7 << 6]
    if m in SYSF:
        r = reg(args[0], ln) if args else 0
        return [(10 << 12) | SYSF.index(m) << 9 | r << 6]
    if m == 'NOP':
        return [0]
    if m == 'MOV':
        return encode(f'ADD {args[0]}, {args[1]}, r0', pc, labels, ln)
    if m == 'CMP':
        return encode(f'SUB r0, {args[0]}, {args[1]}', pc, labels, ln)
    if m == 'SET':
        v = num(args[1], labels, ln) & MASK
        return encode(f'LLI {args[0]}, {v & 255}', pc, labels, ln) + encode(f'LHI {args[0]}, {v >> 8}', pc, labels, ln)
    if m == 'PUSH':
        return encode(f'ADDI r6, r6, -1', pc, labels, ln) + encode(f'SW {args[0]}, 0(r6)', pc, labels, ln)
    if m == 'POP':
        return encode(f'LW {args[0]}, 0(r6)', pc, labels, ln) + encode(f'ADDI r6, r6, 1', pc, labels, ln)
    raise SyntaxError(f'第 {ln} 行：不认识的指令“{m}”')


def asm(text):
    """两遍汇编：第一遍只数地址、记下标号；第二遍才翻译"""
    lines = clean_lines(text)
    labels, pc = {}, 0
    for ln, label, line, raw in lines:
        if label:
            labels[label] = pc
        if line.upper().startswith('.ORG'):
            pc = num(line.split()[1], labels, ln)
        else:
            pc = pc + size_of(line)
    mem, listing, pc = {}, [], 0
    for ln, label, line, raw in lines:
        words = []
        if line == '':
            pass
        elif line.upper().startswith('.ORG'):
            pc = num(line.split()[1], labels, ln)
        elif line.upper().startswith('.WORD'):
            words = [num(x, labels, ln) & MASK for x in line[5:].split(',')]
        elif line.upper().startswith('.SPACE'):
            words = [0] * int(line.split()[1], 0)
        elif line.upper().startswith('.STR'):
            words = [ord(ch) for ch in line[line.index('"') + 1:line.rindex('"')]] + [0]
        else:
            words = encode(line, pc, labels, ln)
        if words or label:
            listing.append((pc, words, raw.strip()))
        for w in words:
            mem[pc] = w
            pc = pc + 1
    return {'mem': mem, 'labels': labels, 'list': listing, 'start': labels.get('start', 0)}


def dis(w, pc=0):
    """反汇编：把一个字翻回汇编"""
    op, rd, rs, rt, fn = w >> 12, (w >> 9) & 7, (w >> 6) & 7, (w >> 3) & 7, w & 7
    if w == 0:
        return 'NOP'
    if op == 0:
        return f'{ALUF[fn]} r{rd}, r{rs}, r{rt}'
    if op == 1:
        return f'{MDF[fn & 3]} r{rd}, r{rs}, r{rt}'
    if op == 2:
        return f'ADDI r{rd}, r{rs}, {sext(w, 6)}'
    if op in (3, 4):
        return f'{"LW" if op == 3 else "SW"} r{rd}, {sext(w, 6)}(r{rs})'
    if op in (5, 6):
        return f'{"LLI" if op == 5 else "LHI"} r{rd}, {w & 255}'
    if op == 7:
        return f'{CONDS[rd]} {hx(pc + 1 + sext(w, 9))}'
    if op == 8:
        return f'JAL {hx(pc + 1 + sext(w, 12))}'
    if op == 9:
        return f'JR r{rs}'
    if op == 10:
        return SYSF[rd] + (f' r{rs}' if rd in (4, 5) else '') if rd < len(SYSF) else '?'
    if op == 11:
        return f'{FPF[fn % 3]} r{rd}, r{rs}, r{rt}'
    return '（不认识）'


def show_list(prog, limit=99):
    for pc, words, raw in prog['list'][:limit]:
        code = ' '.join(hx(w) for w in words)
        print(f'{hx(pc)}  {code:10}  {raw}')


P_SUM = '''
; 把 data 开始的 10 个数加起来，打印出来
        SET r1, data       ; r1 指着第一个数
        LLI r2, 10         ; 还剩几个
        LLI r3, 0          ; 和
loop:   LW r4, 0(r1)
        ADD r3, r3, r4
        ADDI r1, r1, 1
        ADDI r2, r2, -1    ; 减到 0 时 Z = 1
        BNE loop
        SET r5, 0xFFF0     ; 往 FFF0 写一个数，就是打印它
        SW r3, 0(r5)
        HALT
data:   .word 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
'''


def demo():
    prog = asm(P_SUM)
    print('地址  机器码      汇编')
    show_list(prog)
    print('反汇编几条：', '；'.join(dis(prog['mem'][a], a) for a in (2, 3, 7)))
    kinds = len(ALUF) + len(MDF) + 3 + 2 + len(CONDS) + 2 + len(SYSF) + len(FPF)
    print('一共', kinds, '条指令，用掉 12 个操作码（还空着 4 个：12—15）')
