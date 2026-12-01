# 第 0 步（共 14 步）的完整代码：包含第 0—0 步
# ---------- 第 0 步 · 搬来小芯 ----------
# 这是《芯》里小芯的精简版：同一套指令，同一个汇编器，只是不再用门搭，直接用 Python 算（快得多）。
# 小芯为这本书多了两条指令：SYS n（陷入内核，第 2 步才用）和 XCHG（原子交换，第 10 步才用）。
from collections import deque
import heapq

WIDTH = 16
MASK = 0xFFFF


def wrap(v):
    return v & MASK


def signed(v):
    v = v & MASK
    return v - 0x10000 if v & 0x8000 else v


def hx(v):
    return '%04X' % (v & MASK)


def sext(v, n):
    """把 n 位的数当补码读"""
    v = v & ((1 << n) - 1)
    return v - (1 << n) if v >> (n - 1) else v


# ---- 汇编器（和《芯》第 15 步一样，去掉了浮点，加上 SYS 和 XCHG）----
ALUF = ['ADD', 'SUB', 'AND', 'OR', 'XOR', 'SHL', 'SHR', 'SAR']
MDF = ['MUL', 'MULH', 'DIV', 'REM']
CONDS = ['B', 'BEQ', 'BNE', 'BLT', 'BGE', 'BLO', 'BHS', 'BMI']
SYSF = ['HALT', 'EI', 'DI', 'IRET', 'MFE', 'MTE']
TWO = ('SET', 'PUSH', 'POP')


def reg(tok, ln):
    tok = tok.strip().lower()
    if tok in ('sp', 'lr'):
        return {'sp': 6, 'lr': 7}[tok]
    if len(tok) == 2 and tok[0] == 'r' and tok[1] in '01234567':
        return int(tok[1])
    raise SyntaxError(f'第 {ln} 行：“{tok}”不是寄存器')


def num(tok, labels, ln):
    tok = tok.strip()
    for sign in ('+', '-'):
        k = tok.rfind(sign)
        if k > 0 and tok[k - 1] != "'":
            a, b = num(tok[:k], labels, ln), num(tok[k + 1:], labels, ln)
            return a + b if sign == '+' else a - b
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
    return 2 if word in TWO else 1


def encode(line, pc, labels, ln):
    parts = line.split(None, 1)
    m = parts[0].upper()
    args = [x.strip() for x in parts[1].split(',')] if len(parts) > 1 else []

    def mem_arg(a):
        k = a.index('(')
        return num(a[:k] or '0', labels, ln), reg(a[k + 1:a.index(')')], ln)

    if m in ALUF:
        return [reg(args[0], ln) << 9 | reg(args[1], ln) << 6 | reg(args[2], ln) << 3 | ALUF.index(m)]
    if m in MDF:
        return [(1 << 12) | reg(args[0], ln) << 9 | reg(args[1], ln) << 6 | reg(args[2], ln) << 3 | MDF.index(m)]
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
    if m == 'SYS':
        return [(12 << 12) | check(num(args[0], labels, ln), 0, 255, '系统调用号', ln)]
    if m == 'XCHG':
        return [(13 << 12) | reg(args[0], ln) << 9 | mem_arg(args[1])[1] << 6]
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
        return encode('ADDI r6, r6, -1', pc, labels, ln) + encode(f'SW {args[0]}, 0(r6)', pc, labels, ln)
    if m == 'POP':
        return encode(f'LW {args[0]}, 0(r6)', pc, labels, ln) + encode('ADDI r6, r6, 1', pc, labels, ln)
    raise SyntaxError(f'第 {ln} 行：不认识的指令“{m}”')


def asm(text):
    """两遍汇编：第一遍数地址、记标号，第二遍翻译"""
    lines = clean_lines(text)
    labels, pc = {}, 0
    for ln, label, line, raw in lines:
        if label:
            labels[label] = pc
        if line.upper().startswith('.ORG'):
            pc = num(line.split()[1], labels, ln)
        else:
            pc = pc + size_of(line)
    mem, pc = {}, 0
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
        for w in words:
            mem[pc] = w
            pc = pc + 1
    return {'mem': mem, 'labels': labels, 'start': labels.get('start', min(mem) if mem else 0)}


def dis(w, pc=0):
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
        return SYSF[rd] if rd < len(SYSF) else '?'
    if op == 12:
        return f'SYS {w & 255}'
    if op == 13:
        return f'XCHG r{rd}, (r{rs})'
    return '（不认识）'


# ---- 小芯这台机器 ----
MEM = [0] * 65536                                   # 物理内存：65536 个字
CPU = {'pc': 0, 'r': [0] * 8, 'f': (0, 0, 0, 0), 'mode': 'kernel', 'ie': 0}
CLK = {'now': 0}                                    # 时钟：走了多少拍（一条指令算一拍）
OUT = []                                            # 控制台上打出来的字
DEVICES = {}                                        # 设备的地址 → (读, 写)


class Fault(Exception):
    """访问内存出了问题：硬件“举手”，交给内核处理"""
    def __init__(self, kind, addr):
        Exception.__init__(self, kind)
        self.kind, self.addr = kind, addr


def xlate(va, kind):
    """地址转换：程序给的地址 → 物理地址。现在还没有操作系统，原样返回。kind 是 r 读、w 写、x 取指令"""
    return va


def con_write(off, v):
    OUT.append(str(signed(v)) + ' ' if off == 0 else chr(v))


DEVICES[0xFFF0] = (None, lambda v: con_write(0, v))      # 往 FFF0 写一个数：打印这个数
DEVICES[0xFFF1] = (None, lambda v: con_write(1, v))      # 往 FFF1 写一个字：打印这个字


def pread(a):
    if a >= 0xFF00:
        d = DEVICES.get(a)
        return d[0]() if d and d[0] else 0
    return MEM[a]


def pwrite(a, v):
    if a >= 0xFF00:
        d = DEVICES.get(a)
        if d and d[1]:
            d[1](v & MASK)
        return
    MEM[a] = v & MASK


def alu(op, x, y):
    x, y = wrap(x), wrap(y)
    c = v = 0
    if op == 0:
        r = x + y
        c, r = r >> 16, wrap(r)
        v = int((x >> 15) == (y >> 15) and (r >> 15) != (x >> 15))
    elif op == 1:
        r, c = wrap(x - y), int(x < y)
        v = int((x >> 15) != (y >> 15) and (r >> 15) != (x >> 15))
    elif op == 2:
        r = x & y
    elif op == 3:
        r = x | y
    elif op == 4:
        r = x ^ y
    elif op == 5:
        r = wrap(x << (y & 15))
    elif op == 6:
        r = x >> (y & 15)
    else:
        r = wrap(signed(x) >> (y & 15))
    return r, ((r >> 15) & 1, int(r == 0), c, v)


def muldiv(fn, x, y):
    a, b = signed(x), signed(y)
    if fn == 0:
        return wrap(a * b)
    if fn == 1:
        return wrap((a * b) >> 16)
    if b == 0:
        return MASK if fn == 2 else wrap(a)
    q = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
    return wrap(q) if fn == 2 else wrap(a - q * b)


def cond_ok(f, cc):
    N, Z, C, V = f
    return [True, Z == 1, Z == 0, N != V, N == V, C == 1, C == 0, N == 1][cc]


def step():
    """跑一条指令。平常返回 None；遇到要内核管的事，返回一个“事件”：
       ('sys', n) 系统调用   ('fault', 种类, 地址) 访问出错   ('priv', 指令) 用户态用了特权指令
       ('bad', 指令) 不认识的指令   ('halt',) 停机（只有内核态能停）
       出错时 PC 不动、寄存器不改：内核处理完，可以让这条指令重新做一遍。"""
    c, r = CPU, CPU['r']
    pc = c['pc']
    try:
        w = pread(xlate(pc, 'x'))
        op, rd, rs, rt, fn = w >> 12, (w >> 9) & 7, (w >> 6) & 7, (w >> 3) & 7, w & 7
        nxt, res = wrap(pc + 1), None
        if op == 0:
            res, c['f'] = alu(fn, r[rs], r[rt])
        elif op == 1:
            res = muldiv(fn & 3, r[rs], r[rt])
            c['f'] = ((res >> 15) & 1, int(res == 0), 0, 0)
        elif op == 2:
            res, c['f'] = alu(0, r[rs], wrap(sext(w, 6)))
        elif op == 3:
            res = pread(xlate(wrap(r[rs] + sext(w, 6)), 'r'))
        elif op == 4:
            pwrite(xlate(wrap(r[rs] + sext(w, 6)), 'w'), r[rd])
        elif op == 5:
            res = w & 255
        elif op == 6:
            res = (r[rd] & 255) | ((w & 255) << 8)
        elif op == 7:
            if cond_ok(c['f'], rd):
                nxt = wrap(pc + 1 + sext(w, 9))
        elif op == 8:
            r[7] = wrap(pc + 1)
            nxt = wrap(pc + 1 + sext(w, 12))
        elif op == 9:
            nxt = r[rs]
        elif op == 10:
            if c['mode'] == 'user':
                return ('priv', w)
            if rd == 0:
                return ('halt',)
            if rd in (1, 2):
                c['ie'] = int(rd == 1)
        elif op == 12:
            c['pc'] = nxt
            return ('sys', w & 255)
        elif op == 13:                                # XCHG：读出旧值、写进新值，中间谁也插不进来
            a = xlate(r[rs], 'w')
            res = pread(a)
            pwrite(a, r[rd])
        else:
            return ('bad', w)
    except Fault as e:
        return ('fault', e.kind, e.addr)
    if res is not None and rd != 0:
        r[rd] = wrap(res)
    c['pc'] = nxt
    return None


def load_prog(prog, base=0):
    for a, w in prog['mem'].items():
        MEM[base + a] = w


def console():
    """取走控制台上的字"""
    s = ''.join(OUT)
    OUT.clear()
    return s


def run_bare(src, limit=100000):
    """没有操作系统：把一个程序放进内存，从头跑到 HALT"""
    prog = asm(src)
    load_prog(prog)
    CPU.update(pc=prog['start'], r=[0] * 8, f=(0, 0, 0, 0), mode='kernel')
    for k in range(limit):
        ev = step()
        CLK['now'] += 1
        if ev:
            return ev, k + 1
    return ('limit',), limit


P_SUM = '''
; 把 1 到 10 加起来，打印出来（这是裸机程序：自己往设备地址 FFF0 写）
start:  LLI r1, 10
        LLI r2, 0
loop:   ADD r2, r2, r1
        ADDI r1, r1, -1
        BNE loop
        SET r3, 0xFFF0
        SW r2, 0(r3)
        HALT
'''

P_HELLO_BARE = '''
; 一个字一个字地往 FFF1 写，屏幕上就出现一行字
start:  SET r1, msg
        SET r3, 0xFFF1
next:   LW r2, 0(r1)
        CMP r2, r0
        BEQ done
        SW r2, 0(r3)
        ADDI r1, r1, 1
        B next
done:   HALT
msg:    .str "你好，小芯！"
'''


def demo():
    for name, src in (('求和', P_SUM), ('问好', P_HELLO_BARE)):
        ev, n = run_bare(src)
        print(f'{name}：屏幕上是“{console().strip()}”，跑了 {n} 条指令，最后一个事件 {ev}')
    print('没有操作系统的小芯：一次只能跑一个程序，程序可以碰任何地址，跑完就停。')

if __name__ == '__main__':
    demo()
