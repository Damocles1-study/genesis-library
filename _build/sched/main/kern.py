# 《调度》主线总稿：在小芯上写一个内核。
# “#>> N” 下面的段落属于第 N 步；make.py 把它切成 sched/main/s00.py … s29.py。
# 每一步的完整文件 = 第 0—N 步的段落按顺序拼起来；后面的步骤可以重新定义前面的函数（后写的算数）。

#>> 0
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

#>> 1
# ---------- 第 1 步 · 开机 ----------
# 磁盘：一块一块的，每块 64 个字。ROM 里的引导程序从磁盘第 0 块读“引导块”，照着它把 init 程序搬进内存，最后交给内核。
BLOCK = 64
NBLK = 2048
DISK = [[0] * BLOCK for _ in range(NBLK)]
MAGIC_BOOT = 0x584B                                 # 'X' 'K'：小芯内核（Xin Kernel）
DISKPORT = {'blk': 0, 'i': 0, 'reads': 0}


def port_blk(v):                                    # 往 FF40 写一个块号：磁盘把这一块准备好
    DISKPORT['blk'], DISKPORT['i'] = v, 0
    DISKPORT['reads'] += 1


def port_word():                                    # 从 FF41 读：一次读出这一块的下一个字
    w = DISK[DISKPORT['blk']][DISKPORT['i'] % BLOCK]
    DISKPORT['i'] += 1
    return w


DEVICES[0xFF40] = (None, port_blk)
DEVICES[0xFF41] = (port_word, None)

ROM = '''
; 小芯 ROM 里的引导程序：放在地址 0，一上电就从这里开始
start:  SET r1, 0xFF40
        SW r0, 0(r1)          ; 1. 读磁盘第 0 块：引导块
        LW r2, 1(r1)
        SET r3, 0x584B
        CMP r2, r3            ; 2. 第一个字是不是魔数 XK？
        BNE bad
        LW r2, 1(r1)          ;    版本号（不用）
        LW r2, 1(r1)          ; 3. init 从第几块开始
        LW r3, 1(r1)          ;    一共几个字
        LW r4, 1(r1)          ;    放到内存哪儿
        SW r2, 0(r1)          ; 4. 一块一块搬
        LLI r5, 0
copy:   CMP r3, r0
        BEQ done
        LW r7, 1(r1)
        SW r7, 0(r4)
        ADDI r4, r4, 1
        ADDI r3, r3, -1
        ADDI r5, r5, 1
        LLI r7, 64
        CMP r5, r7
        BNE copy
        ADDI r2, r2, 1        ;    这一块读完了，换下一块
        SW r2, 0(r1)
        LLI r5, 0
        B copy
done:   SYS 255               ; 5. 交给内核（在小芯上，SYS 255 就是“跳进内核”）
bad:    SET r1, 0xFFF1
        LLI r2, '?'
        SW r2, 0(r1)
        HALT
'''

KLOG = []


def klog(msg):
    line = f'[{CLK["now"]:6d}] {msg}'
    KLOG.append(line)
    print(line)


def image(prog):
    """汇编结果 → (起始地址, 一串字)"""
    lo, hi = min(prog['mem']), max(prog['mem'])
    return lo, [prog['mem'].get(a, 0) for a in range(lo, hi + 1)]


def disk_put(blk, words):
    """把一串字从第 blk 块开始写进磁盘，返回用了几块"""
    n = (len(words) + BLOCK - 1) // BLOCK
    for k in range(n):
        part = words[k * BLOCK:(k + 1) * BLOCK]
        DISK[blk + k] = part + [0] * (BLOCK - len(part))
    return n


def make_boot_disk(init_src):
    lo, words = image(asm(init_src))
    disk_put(1, words)
    DISK[0][:5] = [MAGIC_BOOT, 1, 1, len(words), lo]


MEMMAP = [(0x0000, 0x00FF, 'ROM：引导程序'), (0x0100, 0x0FFF, '内核的地盘'),
          (0x1000, 0xEFFF, '给用户程序'), (0xF000, 0xF09F, '屏幕'), (0xFF00, 0xFFFF, '设备')]


def kmain():
    klog('内核：kmain() 接手了')
    for lo, hi, what in MEMMAP:
        klog(f'内核：内存 {hx(lo)}—{hx(hi)} {what}')
    klog(f'内核：引导块说 init 有 {DISK[0][3]} 个字，放在 {hx(DISK[0][4])}')


def boot(init_src, limit=100000):
    make_boot_disk(init_src)
    load_prog(asm(ROM))
    CPU.update(pc=0, r=[0] * 8, f=(0, 0, 0, 0), mode='kernel')
    klog('上电：CPU 从地址 0000 开始取指令（ROM）')
    for k in range(limit):
        ev = step()
        CLK['now'] += 1
        if ev == ('sys', 255):
            klog(f'ROM：引导程序跑了 {k + 1} 条指令，读了 {DISKPORT["reads"]} 次磁盘')
            kmain()
            return True
        if ev:
            klog(f'ROM：出错了 {ev}，屏幕上是“{console()}”')
            return False
    return False


P_INIT1 = '''
; 第一个程序 init。现在还没有保护，它和内核一样，什么地址都能碰
        .org 0x1000
start:  SET r1, msg
        SET r3, 0xFFF1
next:   LW r2, 0(r1)
        CMP r2, r0
        BEQ done
        SW r2, 0(r3)
        ADDI r1, r1, 1
        B next
done:   HALT
msg:    .str "init：我是第一个程序"
'''


def demo():
    if boot(P_INIT1):
        CPU['pc'] = DISK[0][4]
        klog(f'内核：跳到 init（{hx(CPU["pc"])}）')
        while True:
            ev = step()
            CLK['now'] += 1
            if ev:
                break
        klog(f'init 说：“{console()}”；它执行了 HALT，整台机器停了')
    DISK[0][0] = 0                              # 把魔数擦掉再开一次机
    CLK['now'] = 0
    KLOG.clear()
    print('—— 引导块坏了的话 ——')
    load_prog(asm(ROM))
    CPU.update(pc=0, mode='kernel')
    for k in range(1000):
        ev = step()
        if ev:
            break
    print('屏幕上：', console(), ' 事件：', ev)

#>> 2
# ---------- 第 2 步 · 系统调用 ----------
# 用户程序在“用户态”跑：碰不到内核的地盘和设备，不能用 HALT 这类特权指令。
# 它要办事，就执行 SYS n：硬件切到内核态，跳进内核；内核查“系统调用表”，办完再回来。
USER_LO, USER_HI = 0x1000, 0xF000
SYS_COST = 5                                   # 内核办一次系统调用花几拍
K = {'cur': None, 'ktime': 0, 'calls': {}}      # 内核自己的账本
SYSCALLS = {}                                  # 号码 → (名字, 函数)


def xlate(va, kind):
    if CPU['mode'] == 'user' and not (USER_LO <= va < USER_HI):
        raise Fault('越界', va)
    return va


def syscall(n, name):
    """装饰器：把一个函数登记进系统调用表"""
    def reg_it(fn):
        SYSCALLS[n] = (name, fn)
        return fn
    return reg_it


def charge(n):
    """内核干活花的时间"""
    CLK['now'] += n
    K['ktime'] += n


def read_str(addr, limit=200):
    """从用户的内存里读一个以 0 结尾的字串（经过地址转换：用户给的地址不能信）"""
    s = ''
    while len(s) < limit:
        ch = pread(xlate(wrap(addr + len(s)), 'r'))
        if ch == 0:
            break
        s += chr(ch)
    return s


@syscall(0, 'exit')
def sys_exit(t):
    t['code'] = signed(CPU['r'][1])
    t['state'] = 'done'


@syscall(1, 'putc')
def sys_putc(t):
    OUT.append(chr(CPU['r'][1]))


@syscall(2, 'putn')
def sys_putn(t):
    OUT.append(str(signed(CPU['r'][1])) + ' ')


@syscall(3, 'puts')
def sys_puts(t):
    OUT.append(read_str(CPU['r'][1]))


@syscall(4, 'time')
def sys_time(t):
    CPU['r'][1] = wrap(CLK['now'])


def do_syscall(t, n):
    entry = SYSCALLS.get(n)
    charge(SYS_COST)
    if entry is None:
        kill(t, f'没有 {n} 号系统调用')
        return
    K['calls'][entry[0]] = K['calls'].get(entry[0], 0) + 1
    t['sys'] = t.get('sys', 0) + 1
    CPU['mode'] = 'kernel'
    try:
        entry[1](t)
    except Fault as e:                          # 用户给了一个坏地址：只怪它自己
        CPU['mode'] = 'user'
        kill(t, f'系统调用给了坏地址 {hx(e.addr)}')
        return
    CPU['mode'] = 'user'


WHY = {'priv': '用户态不许用特权指令', 'bad': '不认识的指令', 'fault': '段错误：访问了不属于它的地址'}


def kill(t, why):
    t['state'] = 'done'
    t['code'] = -1
    t['why'] = why


def trap(t, ev):
    """硬件举手，内核接住：按事件的种类分头处理"""
    if ev[0] == 'sys':
        do_syscall(t, ev[1])
    elif ev[0] == 'fault':
        kill(t, f'{WHY["fault"]} {hx(ev[2])}')
    elif ev[0] in WHY:
        kill(t, f'{WHY[ev[0]]}（{dis(ev[1])}）')


def run_one(src, limit=100000):
    """第 2 步只能跑一个用户程序：装进 1000 开始的地方，切到用户态，跑到它 exit 或被杀"""
    prog = asm(src)
    load_prog(prog)
    t = {'name': 'p', 'state': 'running', 'user': 0, 'sys': 0}
    K['ktime'] = 0
    CPU.update(pc=prog['start'], r=[0] * 8, f=(0, 0, 0, 0), mode='user')
    for k in range(limit):
        ev = step()
        CLK['now'] += 1
        t['user'] += 1
        if ev:
            trap(t, ev)
        if t['state'] == 'done':
            break
    return t


P_HELLO = '''
; 用户程序：要打印，就请内核帮忙（SYS 3 = puts，r1 放字串的地址）
        .org 0x1000
start:  SET r1, msg
        SYS 3
        LLI r1, 1
loop:   SYS 2             ; putn：打印 r1
        ADDI r1, r1, 1
        LLI r2, 6
        CMP r1, r2
        BNE loop
        LLI r1, 0
        SYS 0             ; exit(0)
msg:    .str "你好！我在用户态。数一数："
'''

P_BAD_HALT = '''
        .org 0x1000
start:  HALT              ; 想把整台机器停掉
'''

P_BAD_DEV = '''
        .org 0x1000
start:  SET r1, 0xFFF1    ; 想绕过内核，直接往设备上写
        LLI r2, '!'
        SW r2, 0(r1)
        SYS 0
'''

P_BAD_KERN = '''
        .org 0x1000
start:  SET r1, 0x0500    ; 想偷看内核的地盘
        LW r2, 0(r1)
        SYS 0
'''


def demo():
    names = ', '.join(f'{n} {v[0]}' for n, v in sorted(SYSCALLS.items()))
    print('系统调用表：', names)
    for name, src in (('问好', P_HELLO), ('想停机', P_BAD_HALT), ('想碰设备', P_BAD_DEV), ('想偷看内核', P_BAD_KERN)):
        t = run_one(src)
        out = console()
        how = f'被内核杀掉：{t["why"]}' if t.get('why') else f'正常退出，退出码 {t["code"]}'
        print(f'{name}：{how}')
        if out:
            print('   屏幕：', out)
        print(f'   用户态 {t["user"]} 拍，内核态 {K["ktime"]} 拍，系统调用 {t["sys"]} 次')

#>> 3
# ---------- 第 3 步 · 进程 ----------
# 每个运行中的程序是一个“进程”。内核给它一张卡片（进程控制块 PCB），记下它的一切；
# 再给它一块自己的内存（分区）。程序里的地址都从 0 算起，硬件用“基址 + 地址”找到物理位置，超出“界限”就报错。
PART = 0x1000                                   # 一个分区 4096 个字
FREE_PARTS = [USER_LO + k * PART for k in range((USER_HI - USER_LO) // PART)]
PROCS = {}                                      # 进程表：pid → PCB
K.update(cur=None, next_pid=1, log=[], trace=False)


def xlate(va, kind):
    if CPU['mode'] == 'kernel':
        return va
    mm = K['cur']['mm']
    if va >= mm['limit']:
        raise Fault('越界', va)
    return mm['base'] + va


def uread(va):
    """内核替用户读它的内存：按“用户的地址”翻译（坏地址照样报错）"""
    mode = CPU['mode']
    CPU['mode'] = 'user'
    try:
        return pread(xlate(wrap(va), 'r'))
    finally:
        CPU['mode'] = mode


def uwrite(va, v):
    mode = CPU['mode']
    CPU['mode'] = 'user'
    try:
        pwrite(xlate(wrap(va), 'w'), v)
    finally:
        CPU['mode'] = mode


def read_str(addr, limit=200):
    s = ''
    while len(s) < limit:
        ch = uread(addr + len(s))
        if ch == 0:
            break
        s += chr(ch)
    return s


def set_state(t, s):
    if K['trace']:
        K['log'].append(f'{CLK["now"]:6d}  {t["name"]}：{t["state"]} → {s}')
    t['state'] = s


def new_task(name, src):
    """建一个新进程：分一块内存、把程序搬进去、填好 PCB"""
    if not FREE_PARTS:
        return None
    base = FREE_PARTS.pop(0)
    prog = asm(src)
    load_prog(prog, base)
    pid = K['next_pid']
    K['next_pid'] += 1
    t = {'pid': pid, 'name': name, 'state': 'new', 'ppid': 0, 'code': None, 'why': None,
         'regs': {'pc': prog['start'], 'r': [0, 0, 0, 0, 0, 0, PART, 0], 'f': (0, 0, 0, 0)},
         'mm': {'base': base, 'limit': PART, 'users': 1},
         'cpu': 0, 'sys': 0, 'arrive': CLK['now'], 'start': None, 'end': None}
    PROCS[pid] = t
    set_state(t, 'ready')
    return t


def free_mm(mm):
    mm['users'] -= 1
    if mm['users'] == 0:
        FREE_PARTS.append(mm['base'])
        FREE_PARTS.sort()


def finish(t, code, why=None):
    """进程结束：记下退出码，收回内存"""
    t['code'], t['why'], t['end'] = code, why, CLK['now']
    set_state(t, 'done')
    free_mm(t['mm'])
    if K['cur'] is t:
        K['cur'] = None


def kill(t, why):
    finish(t, -1, why)


@syscall(0, 'exit')
def sys_exit(t):
    finish(t, signed(CPU['r'][1]))


@syscall(5, 'getpid')
def sys_getpid(t):
    CPU['r'][1] = t['pid']


def load(t):
    """把 PCB 里存着的寄存器放回 CPU"""
    CPU.update(pc=t['regs']['pc'], r=t['regs']['r'][:], f=t['regs']['f'], mode='user')
    K['cur'] = t


def run_to_end(t, limit=100000):
    """批处理：一个进程从头跑到尾，才轮到下一个"""
    load(t)
    set_state(t, 'running')
    t['start'] = CLK['now']
    for k in range(limit):
        ev = step()
        CLK['now'] += 1
        t['cpu'] += 1
        if ev:
            trap(t, ev)
        if t['state'] == 'done':
            return


def ps():
    print('  pid  名字      状态     基址  界限  退出码  说明')
    for t in PROCS.values():
        code = '' if t['code'] is None else t['code']
        print(f'  {t["pid"]:>3}  {t["name"]:<8}  {t["state"]:<7}  {hx(t["mm"]["base"])}  {hx(t["mm"]["limit"])}  {code!s:>5}   {t["why"] or ""}')


def p_count(ch, n):
    """一个小程序：打印 n 次字 ch，再 exit(n)"""
    return f'''
start:  LLI r2, {n}
loop:   LLI r1, '{ch}'
        SYS 1
        ADDI r2, r2, -1
        BNE loop
        LLI r1, {n}
        SYS 0
'''


P_PEEK = '''
; 想看看别人的内存：地址 1000 已经超出了自己的界限
start:  SYS 5             ; getpid
        SYS 2
        SET r2, 0x1000
        LW r3, 0(r2)
        SYS 0
'''


def demo():
    K['trace'] = True
    a = new_task('A', p_count('a', 5))
    b = new_task('B', p_count('b', 3))
    c = new_task('偷看', P_PEEK)
    print('三个进程都在内存里了：')
    ps()
    print('同一个地址 0000，在 A 里是物理地址', hx(a['mm']['base']), '，在 B 里是', hx(b['mm']['base']))
    for t in (a, b, c):
        run_to_end(t)
    print('一个接一个跑完（批处理）：屏幕上是', repr(console()))
    ps()
    print('状态变化：')
    for line in K['log']:
        print(line)

#>> 4
# ---------- 第 4 步 · 上下文切换 ----------
# 好几个进程轮着用一个 CPU。换人的时候，把旧进程的寄存器存进它的 PCB，把新进程的寄存器搬出来：这叫上下文切换。
# 这一步还是“自觉让出”：进程执行 SYS 6（yield）才换人。
SWITCH_COST = 10                                # 换一次人，内核要花几拍
K.update(ready=deque(), switches=0, last=None, slice=0, tl=[])


def save(t):
    t['regs'] = {'pc': CPU['pc'], 'r': CPU['r'][:], 'f': CPU['f']}


def sched_add(t):
    """把一个进程放进就绪队列"""
    set_state(t, 'ready')
    t['rq_at'] = CLK['now']
    K['ready'].append(t)


def sched_pick():
    """从就绪队列里挑下一个：先来先服务"""
    return K['ready'].popleft() if K['ready'] else None


def spawn(name, src):
    t = new_task(name, src)
    if t:
        t['wait'] = 0
        sched_add(t)
    return t


def seg_close():
    """时间线：上一个进程在 CPU 上的这一段结束了"""
    if K['tl'] and K['tl'][-1][2] is None:
        K['tl'][-1][2] = CLK['now']


def dispatch(t):
    """让 t 上 CPU"""
    if K['last'] is not t:
        K['switches'] += 1
        if K['last'] is not None:
            charge(SWITCH_COST)
    t['wait'] = t.get('wait', 0) + CLK['now'] - t.get('rq_at', CLK['now'])
    load(t)
    set_state(t, 'running')
    t['runs'] = t.get('runs', 0) + 1
    if t['start'] is None:
        t['start'] = CLK['now']
    K['last'], K['slice'] = t, 0
    K['tl'].append([t['name'], CLK['now'], None])


def deschedule(t, state):
    """t 下 CPU：存好寄存器，换成新状态（ready 就排回队尾）"""
    save(t)
    seg_close()
    K['cur'] = None
    if state == 'ready':
        sched_add(t)
    else:
        set_state(t, state)


def finish(t, code, why=None):
    seg_close()
    t['code'], t['why'], t['end'] = code, why, CLK['now']
    set_state(t, 'done')
    free_mm(t['mm'])
    if K['cur'] is t:
        K['cur'] = None


@syscall(6, 'yield')
def sys_yield(t):
    deschedule(t, 'ready')


def tick(t):
    CLK['now'] += 1
    t['cpu'] += 1
    K['slice'] += 1


def before_tick():                              # 第 6 步再用
    pass


def after_tick():                               # 第 5 步再用
    pass


def idle():                                     # 第 6 步再用：没人可跑时怎么办
    return False


def run(limit=200000):
    """内核的主循环：挑一个进程，跑一条指令，看看要不要处理事件"""
    end = CLK['now'] + limit
    while CLK['now'] < end:
        before_tick()
        t = K['cur']
        if t is None:
            t = sched_pick()
            if t is None:
                if idle():
                    continue
                break
            dispatch(t)
        ev = step()
        tick(t)
        if ev:
            trap(t, ev)
        after_tick()
    seg_close()


def reset():
    """把内核的账本清空，重新开始（演示用）"""
    PROCS.clear()
    OUT.clear()
    FREE_PARTS[:] = [USER_LO + k * PART for k in range((USER_HI - USER_LO) // PART)]
    CLK['now'] = 0
    K.update(cur=None, next_pid=1, log=[], ready=deque(), switches=0, last=None, slice=0, tl=[], ktime=0, calls={},
             tnext=0, irqs=0)


def gantt(scale=10, width=72):
    """把时间线画成一行字：每个字代表 scale 拍，写那时在 CPU 上的进程名的第一个字；. 是没人"""
    if not K['tl']:
        return ''
    end = max(s[2] or CLK['now'] for s in K['tl'])
    line = ''
    for x in range(0, min(end, scale * width), scale):
        who = None
        for name, a, b in K['tl']:
            if a <= x < (b or end):
                who = name[0]
        if who is None:                         # 内核正在换人：算在下一个上 CPU 的进程头上
            later = [s for s in K['tl'] if s[1] > x]
            who = min(later, key=lambda s: s[1])[0][0] if later else '.'
        line += who
    return line


def p_polite(ch, n):
    """有礼貌的程序：打一个字，就让一次"""
    return f'''
start:  LLI r2, {n}
loop:   LLI r1, '{ch}'
        SYS 1
        SYS 6             ; yield：我先歇一下，让别人跑
        ADDI r2, r2, -1
        BNE loop
        LLI r1, 0
        SYS 0
'''


def p_greedy(ch, n):
    """不让人的程序：先闷头算 n 圈（每圈 2 条指令），最后才打一个字"""
    return f'''
start:  SET r2, {n}
loop:   ADDI r2, r2, -1
        BNE loop
        LLI r1, '{ch}'
        SYS 1
        LLI r1, 0
        SYS 0
'''


def demo():
    reset()
    spawn('A', p_polite('A', 5))
    spawn('B', p_polite('B', 5))
    run()
    print('两个有礼貌的进程：', console(), f'  上下文切换 {K["switches"]} 次')
    reset()
    spawn('G', p_greedy('G', 3000))
    a = spawn('A', p_polite('A', 3))
    run()
    print('一个不让人的进程排在前面：', console())
    print(f'  A 在就绪队列里等了 {a["wait"]} 拍才第一次上 CPU；时间线（每格 100 拍）：{gantt(100)}')

#>> 5
# ---------- 第 5 步 · 时钟中断 ----------
# 定时器每隔 TIMER 拍举一次手。内核接住以后数一数：这个进程用满一个时间片了吗？用满了，就请它下去排队。
TIMER = 10                                      # 定时器多少拍响一次
QUANTUM = 50                                    # 时间片：最多连续跑多少拍
IRQ_COST = 2                                    # 内核处理一次时钟中断花几拍
K.update(irqs=0)


def need_resched(t):
    """用满时间片、而且有人在等：该换人了"""
    return K['slice'] >= QUANTUM and len(K['ready']) > 0


def after_tick():
    t = K['cur']
    if CLK['now'] >= K.get('tnext', 0):         # 定时器响了：硬件打断用户程序，跳进内核
        K['tnext'] = CLK['now'] - CLK['now'] % TIMER + TIMER
        K['irqs'] += 1
        charge(IRQ_COST)
        if t is not None and t['state'] == 'running' and need_resched(t):
            deschedule(t, 'ready')              # 抢占：不管它愿不愿意


def demo():
    reset()
    spawn('G', p_greedy('G', 3000))
    spawn('A', p_greedy('A', 400))
    spawn('B', p_greedy('B', 400))
    run()
    print('有了时钟中断，不让人的 G 也得让：', console())
    print('时间线（每格 50 拍）：', gantt(50))
    print(f'时钟中断 {K["irqs"]} 次，上下文切换 {K["switches"]} 次')
    print('时间片太小，切换就太多：（每次切换 10 拍）')
    print('  时间片   切换次数   切换占的时间   A 完成的时刻')
    global QUANTUM
    for q in (10, 50, 200, 2000):
        QUANTUM = q
        reset()
        spawn('G', p_greedy('G', 3000))
        a = spawn('A', p_greedy('A', 400))
        run()
        busy = CLK['now']
        print(f'  {q:>5}   {K["switches"]:>7}     {K["switches"] * SWITCH_COST / busy:>7.1%}       {a["end"]:>6}')
    QUANTUM = 50

#>> 6
# ---------- 第 6 步 · 调度算法 ----------
# 进程有到达时间，还会“睡觉”（等输入输出）。内核用一个按时间排序的事件堆，到点了就把进程放进就绪队列。
# 挑谁上 CPU 由 POLICY 决定：先来先服务、短作业优先、最短剩余时间、高响应比、优先级、时间片轮转、多级反馈队列。
K.update(events=[], seq=0, idle=0, policy='RR')
ALPHA = 0.5                                     # 预测下一段 CPU 时间：τ = α × 上一段实际 + (1 − α) × 上一次的预测
MLFQ_Q = [25, 50, 100]                          # 多级反馈队列：每一级的时间片


def at(time, kind, t):
    K['seq'] += 1
    heapq.heappush(K['events'], (time, K['seq'], kind, t))


def submit(name, src, arrive=0, est=100, prio=0):
    """交一个作业：arrive 拍时到达；est 是它自己报的“大概要跑多久”；prio 越小越优先"""
    t = new_task(name, src)
    t.update(arrive=arrive, tau=est, prio=prio, level=0, burst=0, wait=0, slept=0)
    set_state(t, 'new')
    at(arrive, 'arrive', t)
    return t


def before_tick():
    while K['events'] and K['events'][0][0] <= CLK['now']:
        time, s, kind, t = heapq.heappop(K['events'])
        if t['state'] == 'done':
            continue
        if kind == 'wake':
            t['slept'] += CLK['now'] - t['sleep_at']
        sched_add(t)
        cur = K['cur']
        if cur is not None and cur['state'] == 'running' and preempt_on_arrival(t, cur):
            deschedule(cur, 'ready')


def idle():
    """没人可跑：把时钟拨到下一个事件"""
    if not K['events']:
        return False
    nxt = K['events'][0][0]
    if nxt > CLK['now']:
        K['idle'] += nxt - CLK['now']
        K['tl'].append(['.', CLK['now'], nxt])
        CLK['now'] = nxt
    return True


def remaining(t):
    return t['tau'] - t['burst']


def key(t):
    """就绪队列里谁排第一：返回值越小越先"""
    p = K['policy']
    if p == 'SJF':
        return (t['tau'], t['rq_at'])
    if p == 'SRTN':
        return (remaining(t), t['rq_at'])
    if p == 'HRRN':
        return (-(CLK['now'] - t['rq_at'] + t['tau']) / t['tau'], t['rq_at'])
    if p == 'PRIO':
        return (t['prio'], t['rq_at'])
    if p == 'MLFQ':
        return (t['level'], t['rq_at'])
    return (t['rq_at'], t['pid'])                # FCFS 和 RR：谁先进队谁先走


def sched_pick():
    if not K['ready']:
        return None
    best = min(K['ready'], key=key)
    K['ready'].remove(best)
    return best


def quantum(t):
    p = K['policy']
    if p == 'RR':
        return QUANTUM
    if p == 'MLFQ':
        return MLFQ_Q[t['level']]
    return None                                 # 其余几种：不按时间片抢


def preempt_on_arrival(new, cur):
    """新来（或睡醒）一个，要不要把正在跑的赶下来？"""
    p = K['policy']
    if p == 'SRTN':
        return remaining(new) < remaining(cur)
    if p == 'PRIO':
        return new['prio'] < cur['prio']
    if p == 'MLFQ':
        return new['level'] < cur['level']
    return False


def need_resched(t):
    q = quantum(t)
    if q is None or K['slice'] < q:
        return False
    if K['policy'] == 'MLFQ':                    # 用满了时间片：降一级
        t['level'] = min(t['level'] + 1, len(MLFQ_Q) - 1)
        return True
    return len(K['ready']) > 0


def tick(t):
    CLK['now'] += 1
    t['cpu'] += 1
    t['burst'] += 1
    K['slice'] += 1


def end_burst(t):
    """一段 CPU 用完（去睡觉或结束）：用它更新下一次的预测"""
    t['tau'] = ALPHA * t['burst'] + (1 - ALPHA) * t['tau']
    t['burst'] = 0


def spawn(name, src, est=100, prio=0):
    """现在就建好、马上排进就绪队列"""
    t = new_task(name, src)
    if t:
        t.update(tau=est, prio=prio, level=0, burst=0, wait=0, slept=0)
        sched_add(t)
    return t


@syscall(7, 'sleep')
def sys_sleep(t):
    """睡 r1 拍：好像在等磁盘、等键盘"""
    end_burst(t)
    t['sleep_at'] = CLK['now']
    deschedule(t, 'blocked')
    at(CLK['now'] + CPU['r'][1], 'wake', t)


def finish(t, code, why=None):
    seg_close()
    t['code'], t['why'], t['end'] = code, why, CLK['now']
    set_state(t, 'done')
    free_mm(t['mm'])
    if K['cur'] is t:
        K['cur'] = None


def reset():
    PROCS.clear()
    OUT.clear()
    FREE_PARTS[:] = [USER_LO + k * PART for k in range((USER_HI - USER_LO) // PART)]
    CLK['now'] = 0
    K.update(cur=None, next_pid=1, log=[], ready=deque(), switches=0, last=None, slice=0, tl=[],
             ktime=0, calls={}, irqs=0, events=[], seq=0, idle=0, tnext=0, minvr=0.0)


def stats(ts):
    """每个进程的周转时间、带权周转时间、等待时间、响应时间，和平均值"""
    rows = []
    for t in ts:
        turn = t['end'] - t['arrive']
        rows.append((t['name'], t['arrive'], t['cpu'], t['start'] - t['arrive'], t['wait'], turn, turn / t['cpu']))
    n = len(rows)
    avg = tuple(sum(r[i] for r in rows) / n for i in range(3, 7))
    return rows, avg


def p_burn(n):
    """纯计算：n 圈（每圈 2 条指令），算完就结束"""
    return f'''
start:  SET r2, {n}
loop:   ADDI r2, r2, -1
        BNE loop
        SYS 0
'''


def p_io(rounds, work, nap):
    """一会儿算、一会儿等：像一个常常读磁盘的程序"""
    return f'''
start:  LLI r3, {rounds}
again:  SET r2, {work}
loop:   ADDI r2, r2, -1
        BNE loop
        SET r1, {nap}
        SYS 7             ; sleep：等“磁盘”
        ADDI r3, r3, -1
        BNE again
        SYS 0
'''


JOBS = [('A', p_burn(300), 0, 600), ('B', p_burn(150), 20, 300), ('C', p_burn(50), 40, 100),
        ('D', p_burn(200), 60, 400), ('E', p_io(4, 20, 120), 0, 40)]
PRIOS = {'A': 3, 'B': 1, 'C': 2, 'D': 4, 'E': 0}


def run_jobs(policy, jobs=JOBS):
    reset()
    K['policy'] = policy
    ts = [submit(n, s, a, e, PRIOS.get(n, 0)) for n, s, a, e in jobs]
    run()
    return ts


def demo():
    print('五个作业：A B C D 是纯计算（各约 600、300、100、400 拍），E 算一会儿睡一会儿（4 轮）')
    print('算法   平均响应  平均等待  平均周转  平均带权周转  切换次数')
    for p in ('FCFS', 'SJF', 'SRTN', 'HRRN', 'PRIO', 'RR', 'MLFQ'):
        ts = run_jobs(p)
        rows, avg = stats(ts)
        print(f'{p:<5}  {avg[0]:>8.0f}  {avg[1]:>8.0f}  {avg[2]:>8.0f}  {avg[3]:>12.2f}  {K["switches"]:>8}')
    for p in ('FCFS', 'RR'):
        run_jobs(p)
        print(f'{p} 的时间线（每格 25 拍）：{gantt(25)}')
    ts = run_jobs('SJF')
    print('短作业优先猜的下一段长度 τ：', '，'.join(f'{t["name"]} {t["tau"]:.0f}' for t in ts))

#>> 7
# ---------- 第 7 步 · 线程 ----------
# 一个进程里可以有好几个线程：它们共用同一块内存（同一个 mm），各有各的寄存器和栈。
# SYS 8 建线程（r1 = 从哪儿开始，r2 = 给它的参数），SYS 9 等一个线程结束（r1 = 线程号）。
STACK = 256                                     # 每个线程的栈有多大


@syscall(8, 'thread')
def sys_thread(t):
    mm = t['mm']
    mm['stacks'] = mm.get('stacks', 1) + 1
    top = mm['limit'] - (mm['stacks'] - 1) * STACK
    pid = K['next_pid']
    K['next_pid'] += 1
    r = [0] * 8
    r[1], r[6] = CPU['r'][2], top
    th = {'pid': pid, 'name': t['name'] + "'" * (mm['stacks'] - 1), 'state': 'new', 'ppid': t['pid'],
          'tgid': t.get('tgid', t['pid']), 'code': None, 'why': None,
          'regs': {'pc': CPU['r'][1], 'r': r, 'f': (0, 0, 0, 0)}, 'mm': mm, 'cpu': 0, 'sys': 0,
          'arrive': CLK['now'], 'start': None, 'end': None, 'tau': 50, 'prio': t.get('prio', 0),
          'level': 0, 'burst': 0, 'wait': 0, 'slept': 0}
    mm['users'] += 1
    PROCS[pid] = th
    sched_add(th)
    CPU['r'][1] = pid


@syscall(9, 'join')
def sys_join(t):
    target = PROCS.get(CPU['r'][1])
    if target is None:
        CPU['r'][1] = MASK
    elif target['state'] == 'done':
        CPU['r'][1] = wrap(target['code'])
    else:
        t['joining'] = target['pid']
        end_burst(t)
        deschedule(t, 'blocked')


def finish(t, code, why=None):
    seg_close()
    t['code'], t['why'], t['end'] = code, why, CLK['now']
    set_state(t, 'done')
    free_mm(t['mm'])
    if K['cur'] is t:
        K['cur'] = None
    for w in PROCS.values():                    # 有人在等它？叫醒，并把退出码交给它
        if w['state'] == 'blocked' and w.get('joining') == t['pid']:
            w['joining'] = None
            w['regs']['r'][1] = wrap(code)
            sched_add(w)


P_THREADS = '''
; 三个线程各加 40 个数，结果写进 part[0..2]；主线程等它们都结束，再把三份加起来
start:  LLI r4, 0
mk:     SET r1, worker
        MOV r2, r4        ; 参数：我是第几个
        SYS 8             ; 建线程
        SET r5, tids
        ADD r5, r5, r4
        SW r1, 0(r5)      ; 记下线程号
        ADDI r4, r4, 1
        LLI r5, 3
        CMP r4, r5
        BNE mk
        LLI r4, 0
        LLI r3, 0
jn:     SET r5, tids
        ADD r5, r5, r4
        LW r1, 0(r5)
        SYS 9             ; join：等它结束
        SET r5, part
        ADD r5, r5, r4
        LW r2, 0(r5)
        ADD r3, r3, r2
        ADDI r4, r4, 1
        LLI r5, 3
        CMP r4, r5
        BNE jn
        MOV r1, r3
        SYS 2             ; 打印总和
        LLI r1, 0
        SYS 0
; worker(r1 = 第几个)：把 data[40k .. 40k+39] 加起来
worker: MOV r4, r1
        LLI r2, 40
        MUL r3, r1, r2
        SET r5, data
        ADD r5, r5, r3    ; 从这里开始
        LLI r3, 0
wl:     LW r1, 0(r5)
        ADD r3, r3, r1
        ADDI r5, r5, 1
        ADDI r2, r2, -1
        BNE wl
        SET r5, part
        ADD r5, r5, r4
        SW r3, 0(r5)      ; 写进共用的内存
        MOV r1, r4
        SYS 0             ; 线程结束（退出码 = 第几个）
tids:   .space 3
part:   .space 3
data:   .space 120
'''


def demo():
    reset()
    K['policy'] = 'RR'
    t = spawn('T', P_THREADS)
    base = t['mm']['base']
    data = asm(P_THREADS)['labels']['data']
    for k in range(120):
        MEM[base + data + k] = k + 1                # 1 + 2 + … + 120
    run()
    print('三个线程算出的总和：', console().strip(), '（1 加到 120 应该是 7260）')
    print('  编号  名字  基址   用了 CPU')
    for th in PROCS.values():
        print(f'  {th["pid"]:>3}   {th["name"]:<4}  {hx(th["mm"]["base"])}  {th["cpu"]:>5} 拍')
    print('四个线程的基址都一样：它们住在同一块内存里。')
    print(f'建一个进程要搬整个程序进内存；建一个线程只要准备一组寄存器和一块 {STACK} 字的栈。')

#>> 8
# ---------- 第 8 步 · 公平调度 ----------
# 像 Linux 的 CFS 那样：每个进程有一个“虚拟运行时间” vruntime，谁的最少就让谁跑。
# nice 值越大越“客气”，权重越小，vruntime 涨得越快，分到的 CPU 就越少。
LATENCY = 200                                   # 调度周期：每个就绪的进程在这么长时间里至少跑一次
MIN_GRAN = 20                                   # 时间片最短不少于这么多


def weight(nice):
    """Linux 用一张表：nice 每加 1，权重约除以 1.25；nice 0 是 1024"""
    return round(1024 / 1.25 ** nice)


def min_vruntime():
    vs = [t['vr'] for t in K['ready']] + ([K['cur']['vr']] if K['cur'] else [])
    return min(vs) if vs else K.get('minvr', 0)


def sched_add(t):
    set_state(t, 'ready')
    t['rq_at'] = CLK['now']
    if K['policy'] == 'CFS':
        t.setdefault('vr', 0.0)
        floor = K.get('minvr', 0.0) - LATENCY / 2   # 睡久了回来，也不许拿一大笔“欠账”插队
        t['vr'] = max(t['vr'], floor)
    K['ready'].append(t)


def key(t):
    p = K['policy']
    if p == 'CFS':
        return (t['vr'], t['rq_at'])
    if p == 'SJF':
        return (t['tau'], t['rq_at'])
    if p == 'SRTN':
        return (remaining(t), t['rq_at'])
    if p == 'HRRN':
        return (-(CLK['now'] - t['rq_at'] + t['tau']) / t['tau'], t['rq_at'])
    if p == 'PRIO':
        return (t['prio'], t['rq_at'])
    if p == 'MLFQ':
        return (t['level'], t['rq_at'])
    return (t['rq_at'], t['pid'])


def quantum(t):
    p = K['policy']
    if p == 'CFS':
        total = sum(weight(x.get('nice', 0)) for x in K['ready']) + weight(t.get('nice', 0))
        return max(MIN_GRAN, LATENCY * weight(t.get('nice', 0)) // total)
    if p == 'RR':
        return QUANTUM
    if p == 'MLFQ':
        return MLFQ_Q[t['level']]
    return None


def preempt_on_arrival(new, cur):
    p = K['policy']
    if p == 'CFS':
        return new['vr'] + MIN_GRAN < cur['vr']
    if p == 'SRTN':
        return remaining(new) < remaining(cur)
    if p == 'PRIO':
        return new['prio'] < cur['prio']
    if p == 'MLFQ':
        return new['level'] < cur['level']
    return False


def tick(t):
    CLK['now'] += 1
    t['cpu'] += 1
    t['burst'] += 1
    K['slice'] += 1
    if K['policy'] == 'CFS':
        t['vr'] = t.get('vr', 0.0) + 1024 / weight(t.get('nice', 0))
        K['minvr'] = min_vruntime()


@syscall(10, 'nice')
def sys_nice(t):
    t['nice'] = max(-20, min(19, signed(CPU['r'][1])))


def share(ts, upto):
    """每个进程在 upto 拍以前用了多少 CPU"""
    used = {t['name']: 0 for t in ts}
    for name, a, b in K['tl']:
        if name in used:
            used[name] += max(0, min(b or upto, upto) - min(a, upto))
    return used


def demo():
    print('三个一直算的进程，nice 分别是 0、0、5：')
    reset()
    K['policy'] = 'CFS'
    ts = [submit(n, p_burn(9000), 0, 100) for n in 'ABC']
    ts[2]['nice'] = 5
    run(6000)
    used = share(ts, 6000)
    tot = sum(used.values())
    for t in ts:
        print(f'  {t["name"]}  nice {t.get("nice", 0):>2}  权重 {weight(t.get("nice", 0)):>4}  前 6000 拍用了 {used[t["name"]] / tot:.0%}')
    print('  按权重算应该是', '、'.join(f'{w / (1024 * 2 + weight(5)):.0%}' for w in (1024, 1024, weight(5))))
    print('再加一个常常睡觉的“打字”进程 E（算 20 拍、睡 120 拍，十轮）：')
    for p in ('RR', 'CFS'):
        reset()
        K['policy'] = p
        jobs = [submit(n, p_burn(1500), 0, 100) for n in 'ABC']
        e = submit('E', p_io(10, 10, 120), 0, 20)
        run()
        print(f'  {p:<4} E 平均每次醒来等 {e["wait"] / e["runs"]:>5.1f} 拍才上 CPU，E 在 {e["end"]} 拍结束；时间线 {gantt(60)[:60]}')

#>> 9
# ---------- 第 9 步 · 共享内存和竞态 ----------
# 内核留出一页（物理地址 0E00—0EFF）给大家共用：每个进程的地址 D000—D0FF 都翻译到这一页。
# 两个进程同时给 D000 那个数加一，加着加着就丢了。
SHM_VA, SHM_PA, SHM_SIZE = 0xD000, 0x0E00, 0x100


def xlate(va, kind):
    if CPU['mode'] == 'kernel':
        return va
    if SHM_VA <= va < SHM_VA + SHM_SIZE:          # 共享的那一页：谁来都翻译到同一个地方
        return SHM_PA + va - SHM_VA
    mm = K['cur']['mm']
    if va >= mm['limit']:
        raise Fault('越界', va)
    return mm['base'] + va


def shm(i):
    return signed(MEM[SHM_PA + i])


_reset6 = reset


def reset():
    _reset6()
    for i in range(SHM_SIZE):
        MEM[SHM_PA + i] = 0


def p_add(n):
    """给 D000 加 n 次 1：读出来、加一、写回去，三条指令"""
    return f'''
start:  SET r5, 0xD000
        SET r4, {n}
loop:   LW r1, 0(r5)      ; 读
        ADDI r1, r1, 1    ; 加一
        SW r1, 0(r5)      ; 写回去
        ADDI r4, r4, -1
        BNE loop
        SYS 0
'''


def p_peterson(me, n):
    """彼得森算法：D001、D002 是两人的“我想进”，D003 是“让谁先”"""
    other = 1 - me
    return f'''
start:  SET r5, 0xD000
        SET r4, {n}
loop:   LLI r1, 1
        SW r1, {1 + me}(r5)    ; flag[我] = 1：我想进
        LLI r1, {other}
        SW r1, 3(r5)           ; turn = 对方：你先请
wait:   LW r1, {1 + other}(r5) ; 对方想进吗？
        CMP r1, r0
        BEQ cs                 ; 不想：我进
        LW r1, 3(r5)
        LLI r2, {other}
        CMP r1, r2
        BEQ wait               ; 对方想进、又轮到对方：等
cs:     LW r1, 0(r5)           ; ---- 临界区 ----
        ADDI r1, r1, 1
        SW r1, 0(r5)           ; ---- 临界区完 ----
        SW r0, {1 + me}(r5)    ; flag[我] = 0：我出来了
        ADDI r4, r4, -1
        BNE loop
        SYS 0
'''


def race(make, q, n=200):
    global QUANTUM
    QUANTUM = q
    reset()
    K['policy'] = 'RR'
    a, b = spawn('A', make(0, n)), spawn('B', make(1, n))
    run()
    QUANTUM = 50
    return shm(0), a, b


def demo():
    print('两个进程各给共享的 D000 加 200 次，应该是 400：')
    for q in (23, 37, 50, 61, 97):
        v, a, b = race(lambda me, n: p_add(n), q)
        print(f'  时间片 {q:>3}：结果 {v}，丢了 {400 - v} 次')
    print('换成彼得森算法：')
    for q in (23, 50, 97):
        v, a, b = race(p_peterson, q)
        print(f'  时间片 {q:>3}：结果 {v}；两人一共用了 {a["cpu"] + b["cpu"]} 拍（只加不等只要 {2 * (200 * 5 + 3)} 拍）')

#>> 10
# ---------- 第 10 步 · 锁 ----------
# 硬件给了一条“读出旧值、写进新值，中间谁也插不进来”的指令 XCHG。用它做自旋锁；
# 再让内核做一种“拿不到就睡觉”的锁：SYS 11 加锁、SYS 12 解锁（r1 = 锁的编号）。
K.update(mx={})


def p_spin(n):
    """自旋锁放在 D004：XCHG 换出 1，换回来的是 0 才算拿到"""
    return f'''
start:  SET r5, 0xD000
        SET r3, 0xD004
        SET r4, {n}
loop:
acq:    LLI r1, 1
        XCHG r1, (r3)     ; 原子地：把 1 放进锁，把锁原来的值拿出来
        CMP r1, r0
        BNE acq           ; 原来就是 1：别人拿着，接着转
        LW r1, 0(r5)      ; ---- 临界区 ----
        ADDI r1, r1, 1
        SET r2, 40
work:   ADDI r2, r2, -1   ; 在临界区里多干一会儿
        BNE work
        SW r1, 0(r5)      ; ---- 临界区完 ----
        SW r0, 0(r3)      ; 放开锁
        ADDI r4, r4, -1
        BNE loop
        SYS 0
'''


def p_mutex(n):
    """同样的事，用内核的睡眠锁（0 号锁）"""
    return f'''
start:  SET r5, 0xD000
        SET r4, {n}
loop:   LLI r1, 0
        SYS 11            ; 加锁：拿不到就睡
        LW r1, 0(r5)
        ADDI r1, r1, 1
        SET r2, 40
work:   ADDI r2, r2, -1
        BNE work
        SW r1, 0(r5)
        LLI r1, 0
        SYS 12            ; 解锁：有人在等就交给他
        ADDI r4, r4, -1
        BNE loop
        SYS 0
'''


def block(t, why, retry=False):
    """让 t 睡下：记下在等什么；retry 表示醒来以后把这次系统调用重做一遍"""
    end_burst(t)
    deschedule(t, 'blocked')
    t['blk'] = why
    if retry:
        t['regs']['pc'] = wrap(t['regs']['pc'] - 1)


def wake(t):
    if t['state'] == 'blocked':
        t['blk'] = None
        sched_add(t)


def mutex(i):
    return K['mx'].setdefault(i, {'owner': None, 'q': deque()})


@syscall(11, 'lock')
def sys_lock(t):
    m = mutex(CPU['r'][1])
    if m['owner'] is None:
        m['owner'] = t['pid']
    elif m['owner'] == t['pid']:
        CPU['r'][1] = MASK                        # 自己锁自己：报错，不睡
    else:
        m['q'].append(t)
        block(t, ('lock', CPU['r'][1]))


@syscall(12, 'unlock')
def sys_unlock(t):
    m = mutex(CPU['r'][1])
    if m['owner'] != t['pid']:
        CPU['r'][1] = MASK
        return
    give(m)


def give(m):
    """把锁交给排在最前面、还活着的人；没人等就空着"""
    m['owner'] = None
    while m['q']:
        w = m['q'].popleft()
        if w['state'] == 'blocked':
            m['owner'] = w['pid']
            wake(w)
            return


_finish7 = finish


def finish(t, code, why=None):
    for m in K['mx'].values():                     # 死的时候还拿着锁：内核替它放开
        if m['owner'] == t['pid']:
            give(m)
    _finish7(t, code, why)


_reset9 = reset


def reset():
    _reset9()
    K.update(mx={})


def spin_count(ts, prog):
    """数一数在 acq 那三条指令上转了多少拍"""
    return sum(t.get('spins', 0) for t in ts)


def demo():
    print('两个进程各加 100 次，每次在临界区里多干 80 拍：')
    for name, make in (('自旋锁', p_spin), ('睡眠锁', p_mutex)):
        reset()
        K['policy'] = 'RR'
        a, b = spawn('A', make(100)), spawn('B', make(100))
        run()
        busy = a['cpu'] + b['cpu']
        print(f'  {name}：结果 {shm(0)}；一共 {CLK["now"]} 拍，用户态 {busy} 拍，系统调用 {K["calls"].get("lock", 0) + K["calls"].get("unlock", 0)} 次，切换 {K["switches"]} 次')
    print('自旋锁多出来的用户态拍数，就是拿不到锁时在原地打转（单核上，转到时间片用完才会换人）。')

#>> 11
# ---------- 第 11 步 · 信号量 ----------
# 信号量 = 一个数 + 一个队列。P：数减一，减成负的就去排队睡觉；V：数加一，有人在睡就叫醒一个。
# SYS 13 设初值（r1 编号、r2 初值），SYS 14 是 P，SYS 15 是 V。
K.update(sem={}, semlog=[])


def sem(i):
    return K['sem'].setdefault(i, {'v': 0, 'q': deque()})


def semlog(t, op, i):
    s = sem(i)
    if K.get('semtrace'):
        K['semlog'].append(f'{CLK["now"]:6d}  {t["name"]} {op}({i})  → 值 {s["v"]:>2}  在等：{" ".join(w["name"] for w in s["q"]) or "—"}')


@syscall(13, 'sem_init')
def sys_sem_init(t):
    K['sem'][CPU['r'][1]] = {'v': signed(CPU['r'][2]), 'q': deque()}


@syscall(14, 'P')
def sys_P(t):
    i = CPU['r'][1]
    s = sem(i)
    s['v'] -= 1
    if s['v'] < 0:
        s['q'].append(t)
        semlog(t, 'P', i)
        block(t, ('sem', i))
    else:
        semlog(t, 'P', i)


@syscall(15, 'V')
def sys_V(t):
    i = CPU['r'][1]
    s = sem(i)
    s['v'] += 1
    if s['v'] <= 0:
        while s['q']:
            w = s['q'].popleft()
            if w['state'] == 'blocked':
                wake(w)
                break
    semlog(t, 'V', i)


def new_sem(i, v):
    K['sem'][i] = {'v': v, 'q': deque()}


_reset10 = reset


def reset():
    _reset10()
    K.update(sem={}, semlog=[], semtrace=False)


def p_sem_add(n):
    """把 1 号信号量（初值 1）当锁用"""
    return f'''
start:  SET r5, 0xD000
        SET r4, {n}
loop:   LLI r1, 1
        SYS 14            ; P(1)
        LW r1, 0(r5)
        ADDI r1, r1, 1
        SW r1, 0(r5)
        LLI r1, 1
        SYS 15            ; V(1)
        ADDI r4, r4, -1
        BNE loop
        SYS 0
'''


P_FIRST = '''
; 先干活，干完了 V(2)：告诉后面的人可以开始了
start:  SET r2, 300
work:   ADDI r2, r2, -1
        BNE work
        SET r1, msg
        SYS 3
        LLI r1, 2
        SYS 15            ; V(2)
        SYS 0
msg:    .str "甲：水烧开了。"
'''

P_SECOND = '''
; 一上来先 P(2)：甲没 V 之前，我只能等
start:  LLI r1, 2
        SYS 14            ; P(2)
        SET r1, msg
        SYS 3
        SYS 0
msg:    .str "乙：泡茶。"
'''


def demo():
    reset()
    K['policy'] = 'RR'
    new_sem(1, 1)
    spawn('A', p_sem_add(200))
    spawn('B', p_sem_add(200))
    run()
    print('用信号量（初值 1）做互斥：两个进程各加 200 次，结果', shm(0))
    reset()
    K['policy'] = 'RR'
    K['semtrace'] = True
    new_sem(2, 0)
    spawn('乙', P_SECOND)
    spawn('甲', P_FIRST)
    run()
    print('用信号量（初值 0）做同步：乙先跑，也得等甲 →', console())
    for line in K['semlog']:
        print(line)

#>> 12
# ---------- 第 12 步 · 生产者和消费者 ----------
# 一个有 4 格的缓冲区放在共享页里（D010—D013，D008 是放的位置 in，D009 是取的位置 out）。
# 三个信号量：0 号 mutex = 1，1 号 empty = 4（空格子），2 号 full = 0（有货的格子）。
def p_producer(n, wrong=False):
    first, second = ((0, 1) if wrong else (1, 0))
    return f'''
start:  SET r5, 0xD000
        LLI r4, 1             ; 第几件货
ploop:  LLI r1, {first}
        SYS 14                ; P({'mutex' if wrong else 'empty'})
        LLI r1, {second}
        SYS 14                ; P({'empty' if wrong else 'mutex'})
        LW r2, 8(r5)          ; in
        ADD r3, r5, r2
        SW r4, 16(r3)         ; buf[in] = 货
        ADDI r2, r2, 1
        LLI r3, 3
        AND r2, r2, r3        ; in = (in + 1) % 4
        SW r2, 8(r5)
        LLI r1, 0
        SYS 15                ; V(mutex)
        LLI r1, 2
        SYS 15                ; V(full)
        ADDI r4, r4, 1
        LLI r1, {n + 1}
        CMP r4, r1
        BNE ploop
        SYS 0
'''


def p_consumer(n, nap):
    return f'''
start:  SET r5, 0xD000
        LLI r4, {n}
cloop:  LLI r1, 2
        SYS 14                ; P(full)
        LLI r1, 0
        SYS 14                ; P(mutex)
        LW r2, 9(r5)          ; out
        ADD r3, r5, r2
        LW r1, 16(r3)         ; 货 = buf[out]
        SYS 2                 ; 打印
        ADDI r2, r2, 1
        LLI r3, 3
        AND r2, r2, r3
        SW r2, 9(r5)
        LLI r1, 0
        SYS 15                ; V(mutex)
        LLI r1, 1
        SYS 15                ; V(empty)
        LLI r1, {nap}
        SYS 7                 ; 歇一会儿（吃得慢）
        ADDI r4, r4, -1
        BNE cloop
        SYS 0
'''


def pc_run(wrong=False):
    reset()
    K['policy'] = 'RR'
    new_sem(0, 1)
    new_sem(1, 4)
    new_sem(2, 0)
    pr = spawn('产', p_producer(12, wrong))
    co = spawn('消', p_consumer(12, 40))
    run(20000)
    return pr, co


def demo():
    pr, co = pc_run()
    print('生产者放 12 件，消费者一件一件取：', console())
    print(f'  生产者被“empty”挡住睡了 {pr["runs"] - 1} 次；用了 {CLK["now"]} 拍')
    print('把生产者的两个 P 换个顺序（先 P(mutex) 再 P(empty)）：')
    pr, co = pc_run(wrong=True)
    print('  消费者取到：', console())
    for t in (pr, co):
        print(f'  {t["name"]}：{t["state"]}，在等 {t.get("blk")}')
    print(f'  信号量：mutex = {K["sem"][0]["v"]}，empty = {K["sem"][1]["v"]}，full = {K["sem"][2]["v"]}。两个人都在睡，谁也叫不醒谁：死锁。')

#>> 13
# ---------- 第 13 步 · 管道 ----------
# 每个进程有一张“文件描述符表”：0 和 1 是控制台，3 往后是打开的东西。
# 管道是内核里的一个有界缓冲区：SYS 17 read(fd, buf, n)、SYS 18 write(fd, buf, n)、SYS 19 close(fd)、SYS 20 pipe(两个格子的地址)。
# 缓冲区空了，读的人睡；满了，写的人睡。睡醒以后，这次系统调用重做一遍。
PIPE_CAP = 8
CONSOLE = ('con',)


def fds(t):
    return t.setdefault('fds', {0: CONSOLE, 1: CONSOLE})


def new_pipe():
    return {'buf': deque(), 'readers': 0, 'writers': 0, 'rq': deque(), 'wq': deque(), 'blocks': 0}


def wake_all(q):
    while q:
        wake(q.popleft())


def install(t, fd, end):
    kind, p = end
    fds(t)[fd] = end
    p['readers' if kind == 'pr' else 'writers'] += 1


def connect_pipe(writer, wfd, reader, rfd):
    """内核替两个进程接好一根管道（第二十八章的外壳会用 fork 做这件事）"""
    p = new_pipe()
    install(writer, wfd, ('pw', p))
    install(reader, rfd, ('pr', p))
    return p


def close_fd(t, fd):
    end = fds(t).pop(fd, None)
    if end is None or end == CONSOLE:
        return end is not None
    kind, p = end[0], end[1]
    if kind == 'pr':
        p['readers'] -= 1
        wake_all(p['wq'])                          # 读的人没了：写的人醒来会发现
    elif kind == 'pw':
        p['writers'] -= 1
        wake_all(p['rq'])                          # 写的人没了：读的人醒来读到“结束”
    return True


@syscall(17, 'read')
def sys_read(t):
    fd, buf, n = CPU['r'][1], CPU['r'][2], CPU['r'][3]
    end = fds(t).get(fd)
    if end is None or end[0] == 'pw':
        CPU['r'][1] = MASK
        return
    if end == CONSOLE:
        CPU['r'][1] = 0                            # 键盘还没接上（第二十六章）
        return
    p = end[1]
    if not p['buf']:
        if p['writers'] == 0:
            CPU['r'][1] = 0                        # 读到“结束”
            return
        p['rq'].append(t)
        p['blocks'] += 1
        block(t, ('pipe-read', fd), retry=True)
        return
    k = 0
    while k < n and p['buf']:
        uwrite(buf + k, p['buf'].popleft())
        k += 1
    wake_all(p['wq'])
    CPU['r'][1] = k


@syscall(18, 'write')
def sys_write(t):
    fd, buf, n = CPU['r'][1], CPU['r'][2], CPU['r'][3]
    end = fds(t).get(fd)
    if end is None or end[0] == 'pr':
        CPU['r'][1] = MASK
        return
    if end == CONSOLE:
        OUT.append(''.join(chr(uread(buf + i)) for i in range(n)))
        CPU['r'][1] = n
        return
    p = end[1]
    if p['readers'] == 0:
        CPU['r'][1] = MASK                         # 没人读了：写失败（Unix 上还会收到 SIGPIPE）
        return
    space = PIPE_CAP - len(p['buf'])
    if space == 0:
        p['wq'].append(t)
        p['blocks'] += 1
        block(t, ('pipe-write', fd), retry=True)
        return
    k = min(n, space)
    for i in range(k):
        p['buf'].append(uread(buf + i))
    wake_all(p['rq'])
    CPU['r'][1] = k


@syscall(19, 'close')
def sys_close(t):
    CPU['r'][1] = 0 if close_fd(t, CPU['r'][1]) else MASK


@syscall(20, 'pipe')
def sys_pipe(t):
    p = new_pipe()
    f = fds(t)
    r = next(i for i in range(3, 64) if i not in f)
    install(t, r, ('pr', p))
    w = next(i for i in range(3, 64) if i not in f)
    install(t, w, ('pw', p))
    uwrite(CPU['r'][1], r)
    uwrite(CPU['r'][1] + 1, w)


_finish10 = finish


def finish(t, code, why=None):
    for fd in list(fds(t)):                        # 进程结束：内核替它关掉所有打开的东西
        close_fd(t, fd)
    _finish10(t, code, why)


P_WRITER = '''
; 把一句话分几次写进 3 号（管道的写端），每次最多 5 个字
start:  SET r5, msg
        SET r4, 16            ; 一共 16 个字
wl:     LLI r1, 3
        MOV r2, r5
        LLI r3, 5
        CMP r4, r3
        BGE full
        MOV r3, r4            ; 不到 5 个就写剩下的
full:   SYS 18                ; write(3, r5, r3) → r1 = 写进去几个
        ADD r5, r5, r1
        SUB r4, r4, r1
        BNE wl
        LLI r1, 3
        SYS 19                ; close(3)：我写完了
        LLI r1, 0
        SYS 0
msg:    .str "你好，我从管道那头来，一路很挤。"
'''

P_READER = '''
; 从 3 号（管道的读端）一次读最多 4 个字，原样写到 1 号（屏幕），读到 0 个就结束
start:
rl:     LLI r1, 3
        SET r2, buf
        LLI r3, 4
        SYS 17                ; read(3, buf, 4) → r1 = 读到几个
        CMP r1, r0
        BEQ done
        MOV r3, r1
        LLI r1, 1
        SET r2, buf
        SYS 18                ; write(1, buf, 读到的个数)
        LLI r1, '|'
        SYS 1                 ; 每读一次画一道竖线
        B rl
done:   LLI r1, 0
        SYS 0
buf:    .space 4
'''


def demo():
    reset()
    K['policy'] = 'RR'
    w = spawn('写', P_WRITER)
    r = spawn('读', P_READER)
    p = connect_pipe(w, 3, r, 3)
    run()
    print('读的那头收到（竖线是每次 read 的分界）：')
    print(' ', console())
    print(f'  管道只有 {PIPE_CAP} 格；有人因为管道空或满睡了 {p["blocks"]} 次；read 调用 {K["calls"].get("read", 0)} 次')
    print(f'  写的人退出码 {w["code"]}，读的人退出码 {r["code"]}；管道两头都关了：读者 {p["readers"]}，写者 {p["writers"]}')

#>> 14
# ---------- 第 14 步 · 死锁检测 ----------
# 没人能跑、也没有要等的事件、可还有进程在睡：内核画一张“谁在等谁”的图，找环。
# 找到了，就挑环上一个进程杀掉，它拿着的锁交给下一个人。另外写一个银行家算法和一个检测算法。
K.update(deadlocks=[])


def waits_for(t):
    """t 在等哪个进程？（只看锁：锁有主人）"""
    b = t.get('blk')
    if t['state'] == 'blocked' and b and b[0] == 'lock':
        return mutex(b[1])['owner']
    return None


def find_cycle():
    for t in PROCS.values():
        seen, cur = [], t['pid']
        while cur is not None and cur not in seen:
            seen.append(cur)
            cur = waits_for(PROCS[cur])
        if cur is not None:
            return seen[seen.index(cur):]
    return None


def idle():
    if K['events']:
        nxt = K['events'][0][0]
        if nxt > CLK['now']:
            K['idle'] += nxt - CLK['now']
            K['tl'].append(['.', CLK['now'], nxt])
            CLK['now'] = nxt
        return True
    cyc = find_cycle()
    if cyc:
        names = ' → '.join(f'{PROCS[p]["name"]}（等锁 {PROCS[p]["blk"][1]}）' for p in cyc)
        victim = PROCS[max(cyc)]
        K['deadlocks'].append(f'{CLK["now"]:6d}  发现死锁：{names} → 回到 {PROCS[cyc[0]]["name"]}；终止 {victim["name"]}')
        kill(victim, '为解除死锁被内核终止')
        return True
    return False


_reset11 = reset


def reset():
    _reset11()
    K.update(deadlocks=[])


def p_phil(i, n=5, rounds=2, left_first=True):
    left, right = i, (i + 1) % n
    a, b = (left, right) if left_first else (right, left)
    return f'''
; 哲学家 {i}：先拿 {a} 号叉子，想一会儿，再拿 {b} 号，吃（打印自己的号），放下两把
start:  LLI r4, {rounds}
again:  LLI r1, {a}
        SYS 11
        SET r2, 30
think:  ADDI r2, r2, -1
        BNE think
        LLI r1, {b}
        SYS 11
        LLI r1, '{i}'
        SYS 1
        LLI r1, {a}
        SYS 12
        LLI r1, {b}
        SYS 12
        ADDI r4, r4, -1
        BNE again
        LLI r1, 0
        SYS 0
'''


def safe(avail, maxm, alloc):
    """银行家算法的安全性检查：返回一个安全序列，没有就返回 None"""
    n, m = len(alloc), len(avail)
    work, done, seq = avail[:], [False] * n, []
    need = [[maxm[i][j] - alloc[i][j] for j in range(m)] for i in range(n)]
    while len(seq) < n:
        for i in range(n):
            if not done[i] and all(need[i][j] <= work[j] for j in range(m)):
                work = [work[j] + alloc[i][j] for j in range(m)]
                done[i] = True
                seq.append(i)
                break
        else:
            return None
    return seq


def request(i, req, avail, maxm, alloc):
    """进程 i 请求 req：先试着分给它，看还安全不安全"""
    m = len(avail)
    if any(req[j] > maxm[i][j] - alloc[i][j] for j in range(m)):
        return '出错：超过了它自己声明的最大需求'
    if any(req[j] > avail[j] for j in range(m)):
        return '现在资源不够：等'
    a2 = [avail[j] - req[j] for j in range(m)]
    al2 = [row[:] for row in alloc]
    al2[i] = [alloc[i][j] + req[j] for j in range(m)]
    s = safe(a2, maxm, al2)
    return f'分配以后仍然安全，安全序列 {" ".join("P%d" % k for k in s)}：同意' if s else '分配以后不安全：不同意，让它等'


def detect(avail, alloc, req):
    """死锁检测（资源分配图的化简）：能做完的都做完，剩下的就是死锁的进程"""
    n, m = len(alloc), len(avail)
    work, done = avail[:], [all(x == 0 for x in alloc[i]) for i in range(n)]
    changed = True
    while changed:
        changed = False
        for i in range(n):
            if not done[i] and all(req[i][j] <= work[j] for j in range(m)):
                work = [work[j] + alloc[i][j] for j in range(m)]
                done[i] = changed = True
    return [i for i in range(n) if not done[i]]


def demo():
    reset()
    K['policy'] = 'RR'
    for i in range(5):
        spawn(f'哲{i}', p_phil(i))
    run()
    print('五个哲学家都先拿左手的叉子：')
    for line in K['deadlocks']:
        print(line)
    print('  吃饭的顺序：', console(), ' 退出码：', ' '.join(str(t['code']) for t in PROCS.values()))
    reset()
    K['policy'] = 'RR'
    for i in range(5):
        spawn(f'哲{i}', p_phil(i, left_first=(i != 4)))
    run()
    print('让哲学家 4 先拿右手的（按叉子编号从小到大拿）：死锁', '有' if K['deadlocks'] else '没有', '；吃饭的顺序：', console())
    avail = [3, 2, 2]
    maxm = [[3, 2, 3], [4, 1, 2], [2, 4, 2], [2, 2, 3], [5, 1, 1]]
    alloc = [[1, 1, 0], [2, 0, 1], [1, 2, 1], [0, 1, 1], [2, 0, 0]]
    s = safe(avail, maxm, alloc)
    print('银行家：可用', avail, '安全序列', ' '.join('P%d' % i for i in s))
    for i, req in ((1, [1, 0, 1]), (0, [2, 1, 0]), (4, [1, 0, 0])):
        print(f'  P{i} 请求 {req}：{request(i, req, avail, maxm, alloc)}')
    print('检测：可用 [0, 0, 1]，三个进程各拿着一些、还要一些 → 死锁的进程',
          ['P%d' % i for i in detect([0, 0, 1], [[1, 0, 0], [0, 1, 0], [0, 0, 1]], [[0, 1, 0], [1, 0, 0], [0, 0, 1]])])

#>> 15
# ---------- 第 15 步 · 动态分区 ----------
# 不再切成一样大的 4096 字分区：进程要多大就给多大。用户区里的空闲块记在 HOLES 里（起点, 大小），
# 按 K['fit'] 选：first 首次适应、next 邻近适应、best 最佳适应、worst 最坏适应。实在放不下，就“紧凑”：把大家挪到一头。
HOLES = [[USER_LO, USER_HI - USER_LO]]
K.update(fit='first', rover=USER_LO, compactions=0, failed=0)


def mem_alloc(size):
    fit = K['fit']
    cands = [h for h in HOLES if h[1] >= size]
    if not cands:
        return None
    if fit == 'best':
        h = min(cands, key=lambda h: (h[1], h[0]))
    elif fit == 'worst':
        h = max(cands, key=lambda h: (h[1], -h[0]))
    elif fit == 'next':                         # 从上次放下的地方往后找，找到头再从头找
        later = [x for x in cands if x[0] >= K['rover']]
        h = later[0] if later else cands[0]
    else:
        h = cands[0]
    start = h[0]
    h[0] += size
    h[1] -= size
    if h[1] == 0:
        HOLES.remove(h)
    K['rover'] = start + size
    return start


def mem_free(start, size):
    """还回一块：插进空闲表，和前后相邻的空闲块合并"""
    HOLES.append([start, size])
    HOLES.sort()
    i = 0
    while i < len(HOLES) - 1:
        a, b = HOLES[i], HOLES[i + 1]
        if a[0] + a[1] == b[0]:
            a[1] += b[1]
            HOLES.pop(i + 1)
        else:
            i += 1


def compact():
    """紧凑：把还活着的进程一个挨一个挪到用户区的开头，空闲合成一大块"""
    mms = []
    for t in PROCS.values():
        if t['state'] != 'done' and t['mm'] not in mms:
            mms.append(t['mm'])
    mms.sort(key=lambda m: m['base'])
    at = USER_LO
    for mm in mms:
        if mm['base'] != at:
            MEM[at:at + mm['limit']] = MEM[mm['base']:mm['base'] + mm['limit']]
            mm['base'] = at                     # 程序里的地址不变，只改基址寄存器
        at += mm['limit']
    HOLES[:] = [[at, USER_HI - at]] if at < USER_HI else []
    K['compactions'] += 1


def new_task(name, src, size=None):
    prog = asm(src)
    need = max(prog['mem']) + 1 + 512            # 程序 + 至少 512 字的栈
    size = max(size or 0, need)
    size = (size + 15) // 16 * 16
    base = mem_alloc(size)
    if base is None and sum(h[1] for h in HOLES) >= size:
        compact()
        base = mem_alloc(size)
    if base is None:
        K['failed'] += 1
        return None
    MEM[base:base + size] = [0] * size
    load_prog(prog, base)
    pid = K['next_pid']
    K['next_pid'] += 1
    t = {'pid': pid, 'name': name, 'state': 'new', 'ppid': 0, 'code': None, 'why': None,
         'regs': {'pc': prog['start'], 'r': [0, 0, 0, 0, 0, 0, size, 0], 'f': (0, 0, 0, 0)},
         'mm': {'base': base, 'limit': size, 'users': 1},
         'cpu': 0, 'sys': 0, 'arrive': CLK['now'], 'start': None, 'end': None}
    PROCS[pid] = t
    set_state(t, 'ready')
    return t


def free_mm(mm):
    mm['users'] -= 1
    if mm['users'] == 0:
        mem_free(mm['base'], mm['limit'])


def spawn(name, src, est=100, prio=0, size=None):
    t = new_task(name, src, size)
    if t:
        t.update(tau=est, prio=prio, level=0, burst=0, wait=0, slept=0)
        sched_add(t)
    return t


_reset14 = reset


def reset():
    _reset14()
    HOLES[:] = [[USER_LO, USER_HI - USER_LO]]
    K.update(rover=USER_LO, compactions=0, failed=0)


def holes_str():
    return ' '.join(f'[{hx(s)} {sz}]' for s, sz in HOLES)


# 一串申请和释放（单位：字）。用户区一共 57344 字
REQS = [('A', 6000), ('B', 2000), ('C', 14000), ('D', 2000), ('E', 9000), ('F', 2000), ('G', 12000),
        ('-A', 0), ('-C', 0), ('-E', 0), ('H', 5000), ('I', 9000), ('J', 14000), ('K', 6000)]


def alloc_trace(fit, show=False):
    reset()
    K['fit'] = fit
    where, fails = {}, []
    for name, size in REQS:
        if name[0] == '-':
            s, sz = where.pop(name[1:])
            mem_free(s, sz)
        else:
            s = mem_alloc(size)
            if s is None:
                fails.append(name)
            else:
                where[name] = (s, size)
        if show:
            print(f'  {name:>3} {size or "":>6}  空闲块：{holes_str()}')
    return fails, len(HOLES), sum(h[1] for h in HOLES)


def demo():
    print('首次适应，一步一步：')
    alloc_trace('first', show=True)
    print('同一串申请，四种算法：')
    for fit, cn in (('first', '首次'), ('next', '邻近'), ('best', '最佳'), ('worst', '最坏')):
        fails, n, free = alloc_trace(fit)
        print(f'  {cn}适应：放不下的 {",".join(fails) or "无"}；最后剩 {n} 个空闲块，一共 {free} 字')
    reset()
    K['policy'] = 'RR'
    a = spawn('A', p_count('a', 3), size=20000)
    b = spawn('B', p_count('b', 3), size=20000)
    c = spawn('C', p_count('c', 3), size=15000)
    finish(a, 0)
    finish(c, 0)
    print(f'A、C 先走了，空闲块：{holes_str()}；B 在 {hx(b["mm"]["base"])}')
    d = spawn('D', p_count('d', 3), size=30000)
    print(f'来一个要 30000 字的 D：哪一块都不够大，可加起来够。紧凑以后 B 挪到了 {hx(b["mm"]["base"])}，D 放在 {hx(d["mm"]["base"])}')
    run()
    print('B 和 D 照样跑完：', console())

#>> 16
# ---------- 第 16 步 · 页表 ----------
# 内存切成一页一页（256 个字一页），物理内存的一格叫“页框”。每个进程一张页表：页号 → 页框号。
# 程序的每一页可以放在任何一个空页框里，不用连在一起。地址 = 页号（高 8 位）+ 页内偏移（低 8 位）。
PAGE = 256
STACK_TOP = 0xC000                          # 栈从这里往下长
STACK_PAGES = 4                             # 栈先给 4 页（4 个线程各 256 字）
SHM_FRAME = SHM_PA >> 8                     # 第 9 步那一页共享内存，现在是每张页表里都有的一项
K.update(frames=deque(range(USER_LO >> 8, USER_HI >> 8)), fref={}, next_mm=1)


def pte_new(f, w=1):
    return {'v': 1, 'f': f, 'w': w, 'a': 0, 'd': 0, 't': 0, 'cow': 0, 'home': None, 'shared': 0}


def alloc_frame():
    if not K['frames']:
        return None
    f = K['frames'].popleft()
    K['fref'][f] = 1
    MEM[f << 8:(f + 1) << 8] = [0] * PAGE
    return f


def release_frame(f):
    K['fref'][f] -= 1
    if K['fref'][f] == 0:
        del K['fref'][f]
        K['frames'].append(f)


def new_mm():
    mm = {'id': K['next_mm'], 'pt': {}, 'users': 1, 'limit': STACK_TOP}
    K['next_mm'] += 1
    sh = pte_new(SHM_FRAME)
    sh['shared'] = 1
    mm['pt'][SHM_VA >> 8] = sh
    return mm


def walk(mm, vpn):
    """查页表（第 17 步会先查快表）"""
    return mm['pt'].get(vpn)


def xlate(va, kind):
    if CPU['mode'] == 'kernel':
        return va
    mm = K['cur']['mm']
    pte = walk(mm, va >> 8)
    if pte is None:
        raise Fault('越界', va)                 # 页表里根本没有这一页
    if not pte['v']:
        raise Fault('缺页', va)                 # 有这一页，可它现在不在内存里（第 19 步）
    if kind == 'w' and not pte['w']:
        raise Fault('写保护', va)
    pte['a'] = 1
    pte['t'] = CLK['now']
    if kind == 'w':
        pte['d'] = 1
    return (pte['f'] << 8) | (va & 0xFF)


def make_pcb(name, mm, pc):
    pid = K['next_pid']
    K['next_pid'] += 1
    t = {'pid': pid, 'name': name, 'state': 'new', 'ppid': 0, 'code': None, 'why': None,
         'regs': {'pc': pc, 'r': [0, 0, 0, 0, 0, 0, STACK_TOP, 0], 'f': (0, 0, 0, 0)},
         'mm': mm, 'cpu': 0, 'sys': 0, 'arrive': CLK['now'], 'start': None, 'end': None}
    PROCS[pid] = t
    set_state(t, 'ready')
    return t


def image_pages(prog):
    pages = {}
    for a, w in prog['mem'].items():
        pages.setdefault(a >> 8, [0] * PAGE)[a & 0xFF] = w
    return pages


def new_task(name, src, size=None):
    """建进程：程序的每一页各找一个空页框；栈也是几页；数据区（size 个字）先清零分好"""
    prog = asm(src)
    mm = new_mm()
    pages = image_pages(prog)
    if size:
        for vpn in range(max(pages) + 1, max(pages) + 1 + (size + PAGE - 1) // PAGE):
            pages.setdefault(vpn, [0] * PAGE)
    for vpn in range((STACK_TOP >> 8) - STACK_PAGES, STACK_TOP >> 8):
        pages[vpn] = [0] * PAGE
    if len(pages) > len(K['frames']):
        K['failed'] += 1
        return None
    for vpn, words in sorted(pages.items()):
        f = alloc_frame()
        MEM[f << 8:(f + 1) << 8] = words
        mm['pt'][vpn] = pte_new(f)
    return make_pcb(name, mm, prog['start'])


def free_mm(mm):
    mm['users'] -= 1
    if mm['users'] == 0:
        for pte in mm['pt'].values():
            if pte['v'] and not pte['shared']:
                release_frame(pte['f'])


_reset15 = reset


def reset():
    _reset15()
    K.update(frames=deque(range(USER_LO >> 8, USER_HI >> 8)), fref={}, next_mm=1)


def show_pt(t, limit=8):
    rows = sorted(t['mm']['pt'].items())
    return '，'.join(f'{vpn:02X}→{p["f"]:02X}' for vpn, p in rows[:limit] if p['v']) + ('……' if len(rows) > limit else '')


def demo():
    reset()
    K['policy'] = 'RR'
    a = spawn('A', p_count('a', 3), size=600)
    b = spawn('B', p_count('b', 3))
    print('A 的页表（页号→页框号）：', show_pt(a))
    print('B 的页表：', show_pt(b))
    for t, va in ((a, 0x0003), (b, 0x0003), (a, 0x0105), (a, 0xBFFF), (a, 0xD000), (b, 0xD000)):
        K['cur'] = t
        CPU['mode'] = 'user'
        pa = xlate(va, 'r')
        print(f'  {t["name"]} 的地址 {hx(va)}：页号 {va >> 8:02X}、偏移 {va & 255:02X} → 页框 {pa >> 8:02X} → 物理地址 {hx(pa)}')
    try:
        K['cur'] = a
        xlate(0x5000, 'r')
    except Fault as e:
        print(f'  A 的地址 5000：页表里没有第 50 页 → {e.kind}')
    CPU['mode'] = 'kernel'
    K['cur'] = None
    run()
    print('两个进程跑完：', console(), f' 空页框 {len(K["frames"])} 个（一共 {(USER_HI - USER_LO) >> 8} 个）')

#>> 17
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

#>> 18
# ---------- 第 18 步 · 写时复制 ----------
# fork（22 号）复制出一个一模一样的子进程。可是不真的复制内存：父子的页表指向同样的页框，都标成“只读 + 写时复制”。
# 谁先写某一页，硬件报“写保护”；内核这才复制那一页给它，再让它把那条指令重做一遍。wait（24 号）等一个孩子结束。
K.update(cow_copies=0)


def handle_fault(t, kind, va):
    """能补救的访问错误：补好返回 True（那条指令会重做）；补不了返回 False"""
    pte = t['mm']['pt'].get(va >> 8)
    if kind == '写保护' and pte and pte['cow']:
        f = pte['f']
        if K['fref'][f] > 1:                     # 还有别人在用这一页框：给自己复制一份
            nf = alloc_frame()
            if nf is None:
                return False
            MEM[nf << 8:(nf + 1) << 8] = MEM[f << 8:(f + 1) << 8]
            release_frame(f)
            pte['f'] = nf
            fo = K.get('fowner')
            if fo is not None:                  # 第 19 步以后：记下新页框归谁
                if f in fo and fo[f][0] is t['mm']:
                    del fo[f]
                fo[nf] = (t['mm'], va >> 8)
                K['fifo'].append(nf)
            K['cow_copies'] += 1
        pte['w'], pte['cow'] = 1, 0             # 只剩自己了：直接改成可写
        tlb_drop(t['mm'], va >> 8)
        return True
    return False


def trap(t, ev):
    if ev[0] == 'sys':
        do_syscall(t, ev[1])
    elif ev[0] == 'fault':
        if not handle_fault(t, ev[1], ev[2]):
            kill(t, f'{WHY["fault"]} {hx(ev[2])}（{ev[1]}）')
    elif ev[0] in WHY:
        kill(t, f'{WHY[ev[0]]}（{dis(ev[1])}）')


def uread(va):
    mode = CPU['mode']
    CPU['mode'] = 'user'
    try:
        try:
            return pread(xlate(wrap(va), 'r'))
        except Fault as e:
            if handle_fault(K['cur'], e.kind, e.addr):
                return pread(xlate(wrap(va), 'r'))
            raise
    finally:
        CPU['mode'] = mode


def uwrite(va, v):
    mode = CPU['mode']
    CPU['mode'] = 'user'
    try:
        try:
            pwrite(xlate(wrap(va), 'w'), v)
        except Fault as e:
            if handle_fault(K['cur'], e.kind, e.addr):
                pwrite(xlate(wrap(va), 'w'), v)
            else:
                raise
    finally:
        CPU['mode'] = mode


def copy_pte(p):
    q = dict(p)
    return q


@syscall(22, 'fork')
def sys_fork(t):
    child = new_mm()
    for vpn, p in t['mm']['pt'].items():
        if p['shared']:
            continue
        if p['v']:
            p['w'], p['cow'] = 0, 1             # 父亲这一页也变成只读
            K['fref'][p['f']] += 1
            tlb_drop(t['mm'], vpn)
        child['pt'][vpn] = copy_pte(p)
    c = make_pcb(t['name'] + '子', child, CPU['pc'])
    c['regs'] = {'pc': CPU['pc'], 'r': CPU['r'][:], 'f': CPU['f']}
    c['regs']['r'][1] = 0                      # 孩子看到 fork 返回 0
    c['ppid'] = t['pid']
    c.update(tau=t.get('tau', 50), prio=t.get('prio', 0), level=0, burst=0, wait=0, slept=0)
    for fd, end in fds(t).items():             # 打开的东西也继承下来
        if end != CONSOLE:
            install(c, fd, end)
    sched_add(c)
    CPU['r'][1] = c['pid']                     # 父亲看到孩子的编号


@syscall(24, 'wait')
def sys_wait(t):
    want = CPU['r'][1]
    kids = [c for c in PROCS.values() if c['ppid'] == t['pid'] and not c.get('reaped')]
    if want != 0:
        kids = [c for c in kids if c['pid'] == want]
    if not kids:
        CPU['r'][1] = MASK
        return
    done = [c for c in kids if c['state'] == 'done']
    if done:
        c = done[0]
        c['reaped'] = True                     # 收走孩子的“尸体”（第二十八章：僵尸进程）
        CPU['r'][1] = c['pid']
        CPU['r'][2] = wrap(c['code'])
        return
    t['waitfor'] = want
    block(t, ('wait', want), retry=True)


_finish13 = finish


def finish(t, code, why=None):
    _finish13(t, code, why)
    p = PROCS.get(t['ppid'])
    if p and p['state'] == 'blocked' and p.get('blk') and p['blk'][0] == 'wait' and p['waitfor'] in (0, t['pid']):
        wake(p)


_reset17 = reset


def reset():
    _reset17()
    K.update(cow_copies=0)


P_FORK = '''
; 数据区有 4 页。fork 以后，孩子只改数据页的一个字；父亲等孩子结束，再看自己那一页变了没有
start:  SYS 22                ; fork
        CMP r1, r0
        BEQ child
        SYS 24                ; 父亲：wait(任意一个孩子)，r1 = 孩子编号，r2 = 退出码
        MOV r1, r2
        SYS 2                 ; 打印孩子的退出码
        SET r5, data
        LW r1, 0(r5)          ; 父亲看自己的数据页
        SYS 2
        LLI r1, 0
        SYS 0
child:  SET r5, data
        LLI r1, 99
        SW r1, 0(r5)          ; 孩子写数据页：触发写时复制
        LW r1, 0(r5)
        SYS 2                 ; 孩子看到 99
        LLI r1, 7
        SYS 0                 ; exit(7)
        .org 0x100
data:   .word 1
'''


def shared_frames():
    return sum(1 for f, n in K['fref'].items() if n > 1)


def demo():
    reset()
    K['policy'] = 'RR'
    p = spawn('父', P_FORK, size=4 * PAGE)
    used0 = (USER_HI - USER_LO) // PAGE - len(K['frames'])
    while not K['calls'].get('fork'):
        run(1)
    print(f'fork 刚做完：父子共用 {shared_frames()} 个页框，一共占 {(USER_HI - USER_LO) // PAGE - len(K["frames"])} 个（fork 之前 {used0} 个）')
    run()
    print('屏幕（孩子打印 99；父亲打印孩子的退出码 7，和自己那一页上原来的 1）：', console())
    print(f'写时复制真的复制了 {K["cow_copies"]} 页；孩子', PROCS[2]['state'], '，被父亲收走了：', PROCS[2].get('reaped'))

#>> 19
# ---------- 第 19 步 · 请求调页 ----------
# 建进程时一页也不放进内存：页表项先标成“不在”，记下这一页的内容从哪儿来（程序映像、全零、交换区）。
# 程序第一次碰到它，硬件报“缺页”；内核找一个空页框（没有就赶走一页），从磁盘读进来——这要等，进程先睡；
# 读好了叫醒它，把那条指令重做一遍。
DISK_LAT = 120                              # 从磁盘读或写一页要多少拍
K.update(swap={}, swap_next=0, faults=0, pageins=0, writebacks=0, fowner={}, fifo=deque(), flog=[], disk_free=0, repl='FIFO')


def set_frames(n):
    """只给用户程序 n 个页框（演示用：页框少了，才会有置换）"""
    K['frames'] = deque(range(USER_LO >> 8, (USER_LO >> 8) + n))


def new_task(name, src, size=None):
    prog = asm(src)
    mm = new_mm()
    pages = image_pages(prog)
    hi = max(pages) + 1
    for vpn, words in pages.items():
        p = pte_new(0)
        p['v'], p['home'] = 0, ('img', words)
        mm['pt'][vpn] = p
    extra = (size + PAGE - 1) // PAGE if size else 0
    for vpn in list(range(hi, hi + extra)) + list(range((STACK_TOP >> 8) - STACK_PAGES, STACK_TOP >> 8)):
        if vpn not in mm['pt']:
            p = pte_new(0)
            p['v'], p['home'] = 0, ('zero',)
            mm['pt'][vpn] = p
    return make_pcb(name, mm, prog['start'])


def victim():
    """挑一个页框赶走：这一步先用先进先出（第 20 步可以换）"""
    while K['fifo']:
        f = K['fifo'].popleft()
        if f in K['fowner'] and K['fref'].get(f) == 1:
            return f
    return None


def evict(f):
    mm, vpn = K['fowner'].pop(f)
    p = mm['pt'][vpn]
    if p['d'] or p['home'][0] != 'img':         # 改过的（或者本来就没有别处存着的）：写到交换区
        key = K['swap_next']
        K['swap_next'] += 1
        K['swap'][key] = MEM[f << 8:(f + 1) << 8]
        p['home'] = ('swap', key)
        K['writebacks'] += 1
        cost = DISK_LAT
    else:
        cost = 0                                # 没改过的程序页：直接扔掉，要用时再从程序映像读
    p['v'], p['a'], p['d'] = 0, 0, 0
    tlb_drop(mm, vpn)
    release_frame(f)
    return cost


def get_frame():
    f = alloc_frame()
    cost = 0
    if f is None:
        v = victim()
        if v is None:
            return None, 0
        cost = evict(v)
        f = alloc_frame()
    return f, cost


def page_in(t, vpn):
    """把 t 的第 vpn 页调进内存，返回要等多少拍（0 表示不用等磁盘）"""
    mm = t['mm']
    p = mm['pt'][vpn]
    f, cost = get_frame()
    if f is None:
        return None
    kind = p['home'][0]
    if kind == 'img':
        MEM[f << 8:(f + 1) << 8] = p['home'][1]
        cost += DISK_LAT
    elif kind == 'swap':
        MEM[f << 8:(f + 1) << 8] = K['swap'].pop(p['home'][1])
        cost += DISK_LAT
    p.update(v=1, f=f, a=1, d=0, t=CLK['now'], w=0 if p['cow'] else 1)   # 刚调进来：算它刚被用过
    if kind == 'swap':
        p['d'] = 1                              # 交换区里那份已经收走了，这一页只有内存里有
    K['fowner'][f] = (mm, vpn)
    if f in K['fifo']:
        K['fifo'].remove(f)
    K['fifo'].append(f)
    K['pageins'] += 1
    return cost


def disk_wait(cost):
    """磁盘一次只做一件事：排在前面的做完才轮到你"""
    start = max(CLK['now'], K['disk_free'])
    K['disk_free'] = start + cost
    return K['disk_free']


_handle_fault18 = handle_fault


def handle_fault(t, kind, va, sync=False):
    vpn = va >> 8
    p = t['mm']['pt'].get(vpn)
    if kind == '缺页' and p is not None:
        K['faults'] += 1
        src = {'img': '程序映像', 'zero': '全零页（清零就行）', 'swap': '交换区'}[p['home'][0]]
        cost = page_in(t, vpn)
        if cost is None:
            return False
        if len(K['flog']) < 6:
            K['flog'].append(f'{CLK["now"]:6d}  {t["name"]} 访问 {hx(va)}：缺页 → 第 {vpn:02X} 页从{src}调进页框 {p["f"]:02X}，{"要等磁盘 " + str(cost) + " 拍" if cost else "不用等磁盘"}')
        if cost and not sync:
            t['pagein_at'] = CLK['now']
            block(t, ('page', vpn))
            at(disk_wait(cost), 'wake', t)
            t['sleep_at'] = CLK['now']
        elif cost:
            charge(cost)
        return True
    return _handle_fault18(t, kind, va)


def uread(va):
    mode = CPU['mode']
    CPU['mode'] = 'user'
    try:
        for k in range(3):
            try:
                return pread(xlate(wrap(va), 'r'))
            except Fault as e:
                if not handle_fault(K['cur'], e.kind, e.addr, sync=True):
                    raise
        raise Fault('缺页', va)
    finally:
        CPU['mode'] = mode


def uwrite(va, v):
    mode = CPU['mode']
    CPU['mode'] = 'user'
    try:
        for k in range(3):
            try:
                pwrite(xlate(wrap(va), 'w'), v)
                return
            except Fault as e:
                if not handle_fault(K['cur'], e.kind, e.addr, sync=True):
                    raise
        raise Fault('缺页', va)
    finally:
        CPU['mode'] = mode


def free_mm(mm):
    mm['users'] -= 1
    if mm['users'] == 0:
        for p in mm['pt'].values():
            if p['shared']:
                continue
            if p['v']:
                if p['f'] in K['fowner'] and K['fowner'][p['f']][0] is mm:
                    del K['fowner'][p['f']]
                release_frame(p['f'])
            elif p['home'] and p['home'][0] == 'swap':
                K['swap'].pop(p['home'][1], None)


def copy_pte(p):
    q = dict(p)
    if not p['v'] and p['home'] and p['home'][0] == 'swap':     # 在交换区里的页：给孩子另存一份
        key = K['swap_next']
        K['swap_next'] += 1
        K['swap'][key] = list(K['swap'][p['home'][1]])
        q['home'] = ('swap', key)
    return q


_reset18 = reset


def reset():
    _reset18()
    K.update(swap={}, swap_next=0, faults=0, pageins=0, writebacks=0, fowner={}, fifo=deque(), flog=[], disk_free=0)


def p_touch(pages, rounds, work=10, write=True):
    """数据区有 pages 页，一页一页地碰（读、加一、写回去），转 rounds 圈"""
    return f'''
start:  SET r4, {rounds}
round:  SET r5, data
        LLI r3, {pages}
pg:     LW r1, 0(r5)
        ADDI r1, r1, 1
        {'SW r1, 0(r5)' if write else 'NOP'}
        LLI r2, {work}
w:      ADDI r2, r2, -1
        BNE w
        SET r2, 256
        ADD r5, r5, r2
        ADDI r3, r3, -1
        BNE pg
        ADDI r4, r4, -1
        BNE round
        SYS 0
        .org 0x100
data:   .word 0
'''


def p_hot(pages, rounds, work=10):
    """有“常用页”的程序：每碰一页别的，都先碰一下数据区的第一页"""
    return f'''
start:  SET r4, {rounds}
round:  SET r5, data
        LLI r3, {pages - 1}
pg:     SET r6, data
        LW r1, 0(r6)          ; 常用的那一页
        ADDI r1, r1, 1
        SW r1, 0(r6)
        SET r2, 256
        ADD r5, r5, r2
        LW r1, 0(r5)          ; 下一页
        ADDI r1, r1, 1
        SW r1, 0(r5)
        LLI r2, {work}
w:      ADDI r2, r2, -1
        BNE w
        ADDI r3, r3, -1
        BNE pg
        ADDI r4, r4, -1
        BNE round
        SYS 0
        .org 0x100
data:   .word 0
'''


def demo():
    reset()
    K['policy'] = 'RR'
    set_frames(8)
    t = spawn('甲', p_touch(10, 3), size=10 * PAGE)
    print(f'甲建好了：页表里有 {len(t["mm"]["pt"])} 项，在内存里的 {sum(1 for p in t["mm"]["pt"].values() if p["v"])} 项（只有共享页）')
    run()
    print('头几次缺页：')
    for line in K['flog']:
        print(line)
    print(f'只给 8 个页框，甲要碰 1 页程序 + 10 页数据，转 3 圈：缺页 {K["faults"]} 次，调入 {K["pageins"]} 次，写回交换区 {K["writebacks"]} 次')
    print(f'用了 {CLK["now"]} 拍，其中 CPU 闲着（大家都在等磁盘）{K["idle"]} 拍')
    reset()
    K['policy'] = 'RR'
    set_frames(8)
    a = spawn('甲', p_touch(10, 3), size=10 * PAGE)
    b = spawn('乙', p_burn(2000))
    run()
    print(f'再加一个只算不碰内存的乙：甲等磁盘的时候乙在跑，CPU 闲着的只剩 {K["idle"]} 拍（一共 {CLK["now"]} 拍）')

#>> 20
# ---------- 第 20 步 · 页面置换 ----------
# 没有空页框时赶走谁？K['repl']：FIFO 先进先出、LRU 最近最久没用、CLOCK 时钟（看访问位）、ECLOCK 改进型时钟（看访问位和修改位）。
# 另写一个 refsim：给一串页号，算出五种算法（再加上 OPT 最佳）各缺页几次，和 408 的题一样。
K.update(hand=0)


def resident():
    return sorted(K['fowner'])


def victim():
    alg = K['repl']
    fr = [f for f in resident() if K['fref'].get(f) == 1]
    if not fr:
        return None
    pte = lambda f: K['fowner'][f][0]['pt'][K['fowner'][f][1]]
    if alg == 'LRU':
        return min(fr, key=lambda f: pte(f)['t'])
    if alg in ('CLOCK', 'ECLOCK'):
        n = len(fr)
        if alg == 'CLOCK':
            for k in range(2 * n + 1):
                f = fr[K['hand'] % n]
                K['hand'] += 1
                if pte(f)['a']:
                    pte(f)['a'] = 0             # 给它第二次机会
                else:
                    return f
        else:
            for rnd in range(4):
                for k in range(n):
                    f = fr[(K['hand'] + k) % n]
                    p = pte(f)
                    if rnd % 2 == 0 and p['a'] == 0 and p['d'] == 0:
                        K['hand'] += k + 1
                        return f
                    if rnd % 2 == 1:
                        if p['a'] == 0 and p['d'] == 1:
                            K['hand'] += k + 1
                            return f
                        p['a'] = 0
        return fr[0]
    while K['fifo']:                            # FIFO
        f = K['fifo'].popleft()
        if f in K['fowner'] and K['fref'].get(f) == 1:
            return f
    return fr[0]


def refsim(refs, n, alg):
    """纯粹按一串页号算：返回 (缺页次数, 每一步页框里的样子, 每一步缺没缺)"""
    frames, order, use, abit, hand, faults, rows, miss = [], [], {}, {}, 0, 0, [], []
    for i, r in enumerate(refs):
        hit = r in frames
        if hit:
            use[r] = i
            abit[r] = 1
        else:
            faults += 1
            if len(frames) < n:
                frames.append(r)
            else:
                if alg == 'FIFO':
                    out = order.pop(0)
                elif alg == 'LRU':
                    out = min(frames, key=lambda p: use[p])
                elif alg == 'OPT':
                    fut = refs[i + 1:]
                    out = max(frames, key=lambda p: fut.index(p) if p in fut else 10 ** 9)
                else:                           # CLOCK：指针转到第一个访问位为 0 的
                    while abit[frames[hand]]:
                        abit[frames[hand]] = 0
                        hand = (hand + 1) % n
                    out = frames[hand]
                k = frames.index(out)
                frames[k] = r
                if out in order:
                    order.remove(out)
                if alg == 'CLOCK':
                    hand = (k + 1) % n
            order.append(r)
            use[r] = i
            abit[r] = 1
        rows.append(list(frames))
        miss.append(not hit)
    return faults, rows, miss


def demo():
    refs = [3, 1, 4, 1, 5, 2, 6, 5, 3, 5, 8, 9, 7, 9, 3, 2, 3, 8, 4, 6]   # 圆周率的头二十位
    print('页号串', ' '.join(map(str, refs)), '（圆周率的头二十位），3 个页框：')
    for alg in ('OPT', 'FIFO', 'LRU', 'CLOCK'):
        f, rows, miss = refsim(refs, 3, alg)
        print(f'  {alg:<5} 缺页 {f:>2} 次，缺页率 {f / len(refs):.0%}')
    belady = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
    print('FIFO 的怪事（贝拉迪异常）：', ' '.join(map(str, belady)))
    for n in (3, 4):
        print(f'  {n} 个页框：缺页 {refsim(belady, n, "FIFO")[0]} 次')
    print('真的跑起来：三个进程各有 5 页数据（第一页最常用），转 4 圈，一共只有 12 个页框：')
    for alg in ('FIFO', 'LRU', 'CLOCK', 'ECLOCK'):
        reset()
        K['policy'] = 'RR'
        K['repl'] = alg
        set_frames(12)
        for n in '甲乙丙':
            spawn(n, p_hot(5, 4), size=5 * PAGE)
        run()
        print(f'  {alg:<6} 缺页 {K["faults"]:>3} 次，写回 {K["writebacks"]:>3} 次，一共 {CLK["now"]:>6} 拍')

#>> 21
# ---------- 第 21 步 · 工作集和抖动 ----------
# 进程越多，每个分到的页框越少；少到装不下各自最近常用的那几页（工作集），大家就不停地缺页、等磁盘，CPU 反而闲下来：这叫抖动。
# 办法是中级调度：内核估计每个进程的工作集，总和超过页框数，就先把一些进程挂起，等别人做完再放它进来。
K.update(ws=False, susp=deque(), ws_est={})


def ws_size(t, delta):
    """最近 delta 拍里碰过的页有几个（工作集的大小）"""
    return sum(1 for p in t['mm']['pt'].values() if p['v'] and not p['shared'] and p['t'] >= CLK['now'] - delta)


def admit(t):
    """工作集模式下：放进来以后大家的工作集加起来会不会超过页框数？"""
    if not K['ws']:
        return True
    active = [x for x in PROCS.values() if x['state'] in ('ready', 'running', 'blocked') and x is not t]
    need = sum(K['ws_est'].get(x['pid'], 0) for x in active) + K['ws_est'].get(t['pid'], 0)
    return need <= K['nframes']


def spawn(name, src, est=100, prio=0, size=None, ws=None):
    t = new_task(name, src, size)
    if not t:
        return None
    t.update(tau=est, prio=prio, level=0, burst=0, wait=0, slept=0)
    K['ws_est'][t['pid']] = ws or ((size or 0) // PAGE + 2)
    if admit(t):
        sched_add(t)
    else:
        set_state(t, 'suspended')               # 先挂起：在外面等
        K['susp'].append(t)
    return t


_finish18 = finish


def finish(t, code, why=None):
    _finish18(t, code, why)
    while K['susp'] and admit(K['susp'][0]):    # 有人做完了，看看能不能放一个进来
        sched_add(K['susp'].popleft())


def set_frames(n):
    K['frames'] = deque(range(USER_LO >> 8, (USER_LO >> 8) + n))
    K['nframes'] = n


_reset20 = reset


def reset():
    _reset20()
    K.update(susp=deque(), ws_est={}, hand=0)


def thrash(n, ws_mode, frames=24, pages=6):
    reset()
    K['policy'] = 'RR'
    K['repl'] = 'LRU'
    K['ws'] = ws_mode
    set_frames(frames)
    for i in range(n):
        spawn('进' + str(i), p_touch(pages, 6, work=20), size=pages * PAGE, ws=pages + 1)
    run(2000000)
    busy = CLK['now'] - K['idle']
    return busy / CLK['now'], K['faults'], CLK['now']


def demo():
    print('24 个页框；每个进程常用 6 页数据 + 1 页程序，转 6 圈。进程越来越多：')
    print('  进程数   CPU 利用率   缺页次数    一共多少拍')
    for n in (1, 2, 3, 4, 5, 6, 8):
        u, f, T = thrash(n, False)
        print(f'  {n:>5}    {u:>8.1%}   {f:>7}   {T:>9}')
    print('打开工作集控制（工作集加起来超过 24 页，后来的先挂起）：')
    for n in (4, 6, 8):
        u, f, T = thrash(n, True)
        print(f'  {n:>5}    {u:>8.1%}   {f:>7}   {T:>9}')
    reset()
    K['policy'] = 'RR'
    K['repl'] = 'LRU'
    set_frames(24)
    t = spawn('甲', p_touch(6, 6, work=20), size=6 * PAGE)
    run(4000)
    print(f'跑到第 4000 拍时，甲最近 1000 拍的工作集是 {ws_size(t, 1000)} 页，最近 100 拍是 {ws_size(t, 100)} 页')

#>> 22
# ---------- 第 22 步 · 文件和目录 ----------
# 先在内存里做一个文件系统：每个文件、目录是一个“索引节点”（inode），目录是一张“名字 → 索引节点号”的表。
# 打开一个文件，系统打开文件表里多一项（记着读到哪儿了），进程的文件描述符表里多一个号码指向它。
# 16 open(路径, 方式)、17 read、18 write、19 close、27 mkdir、28 unlink、29 link、30 readdir。
O_READ, O_WRITE, O_CREATE, O_TRUNC, O_APPEND = 1, 2, 4, 8, 16
T_FILE, T_DIR, T_DEV = 1, 2, 3
FS = {'ino': {}, 'next': 1}
K.update(oft=[])


def fs_alloc(kind):
    ino = FS['next']
    FS['next'] += 1
    FS['ino'][ino] = {'type': kind, 'nlink': 0, 'data': {} if kind == T_DIR else [], 'major': 0}
    return ino


def fs_free(ino):
    FS['ino'].pop(ino, None)


def fs_type(ino):
    return FS['ino'][ino]['type']


def fs_nlink(ino, d=0):
    FS['ino'][ino]['nlink'] += d
    return FS['ino'][ino]['nlink']


def fs_size(ino):
    return len(FS['ino'][ino]['data'])


def fs_read(ino, off, n):
    return FS['ino'][ino]['data'][off:off + n]


def fs_write(ino, off, words):
    d = FS['ino'][ino]['data']
    while len(d) < off:
        d.append(0)
    d[off:off + len(words)] = words
    return len(words)


def fs_trunc(ino):
    FS['ino'][ino]['data'] = []


def fs_lookup(d, name):
    return FS['ino'][d]['data'].get(name)


def fs_dirlink(d, name, ino):
    FS['ino'][d]['data'][name] = ino


def fs_dirunlink(d, name):
    FS['ino'][d]['data'].pop(name, None)


def fs_names(d):
    return list(FS['ino'][d]['data'])


def mkfs():
    FS['ino'].clear()
    FS['next'] = 1
    root = fs_alloc(T_DIR)
    fs_nlink(root, 1)
    return root


ROOT = 1


def namei(path, parent=False):
    """沿着路径一级一级找：返回索引节点号（parent=True 时返回 (上一级目录, 最后的名字)）"""
    parts = [p for p in path.split('/') if p]
    cur = ROOT
    for i, p in enumerate(parts):
        if parent and i == len(parts) - 1:
            return cur, p
        if fs_type(cur) != T_DIR:
            return None
        cur = fs_lookup(cur, p)
        if cur is None:
            return None
    return (cur, '') if parent else cur


def create(path, kind, major=0):
    pr = namei(path, parent=True)
    if pr is None or not pr[1]:
        return None
    d, name = pr
    old = fs_lookup(d, name)
    if old is not None:
        return old if kind == T_FILE and fs_type(old) == T_FILE else None
    ino = fs_alloc(kind)
    if kind == T_DEV:
        set_major(ino, major)
    fs_nlink(ino, 1)
    fs_dirlink(d, name, ino)
    return ino


def set_major(ino, m):
    FS['ino'][ino]['major'] = m


def get_major(ino):
    return FS['ino'][ino]['major']


def open_count(ino):
    return sum(e['ref'] for e in K['oft'] if e['ino'] == ino and e['ref'] > 0)


def unlink(path):
    pr = namei(path, parent=True)
    if pr is None:
        return False
    d, name = pr
    ino = fs_lookup(d, name)
    if ino is None or (fs_type(ino) == T_DIR and fs_names(ino)):
        return False                            # 没有这个名字，或者是个不空的目录
    fs_dirunlink(d, name)
    if fs_nlink(ino, -1) == 0 and open_count(ino) == 0:
        fs_free(ino)                            # 最后一个名字没了、也没人开着：真的删掉
    return True


def link(old, new):
    ino = namei(old)
    pr = namei(new, parent=True)
    if ino is None or pr is None or fs_type(ino) == T_DIR or fs_lookup(*pr) is not None:
        return False
    fs_dirlink(pr[0], pr[1], ino)
    fs_nlink(ino, 1)
    return True


def kwrite(path, text):
    """内核替你写一个文件（相当于提前装好）"""
    ino = create(path, T_FILE)
    fs_trunc(ino)
    fs_write(ino, 0, [ord(c) for c in text])
    return ino


def kread(path):
    ino = namei(path)
    return ''.join(chr(w) for w in fs_read(ino, 0, fs_size(ino))) if ino else None


@syscall(16, 'open')
def sys_open(t):
    path, mode = read_str(CPU['r'][1]), CPU['r'][2]
    ino = create(path, T_FILE) if mode & O_CREATE else namei(path)
    if ino is None or (fs_type(ino) == T_DIR and mode & O_WRITE):
        CPU['r'][1] = MASK
        return
    if mode & O_TRUNC and fs_type(ino) == T_FILE:
        fs_trunc(ino)
    e = {'ino': ino, 'off': fs_size(ino) if mode & O_APPEND else 0, 'mode': mode, 'ref': 1}
    K['oft'].append(e)
    f = fds(t)
    fd = next(i for i in range(3, 64) if i not in f)
    f[fd] = ('file', e)
    CPU['r'][1] = fd


_sys_read13 = SYSCALLS[17][1]
_sys_write13 = SYSCALLS[18][1]


def file_read(t, e, buf, n):
    words = fs_read(e['ino'], e['off'], n)
    for i, w in enumerate(words):
        uwrite(buf + i, w)
    e['off'] += len(words)
    return len(words)


def file_write(t, e, buf, n):
    words = [uread(buf + i) for i in range(n)]
    k = fs_write(e['ino'], e['off'], words)
    e['off'] += k
    return k


@syscall(17, 'read')
def sys_read(t):
    end = fds(t).get(CPU['r'][1])
    if end and end[0] == 'file':
        e = end[1]
        CPU['r'][1] = file_read(t, e, CPU['r'][2], CPU['r'][3]) if e['mode'] & O_READ else MASK
    else:
        _sys_read13(t)


@syscall(18, 'write')
def sys_write(t):
    end = fds(t).get(CPU['r'][1])
    if end and end[0] == 'file':
        e = end[1]
        CPU['r'][1] = file_write(t, e, CPU['r'][2], CPU['r'][3]) if e['mode'] & O_WRITE else MASK
    else:
        _sys_write13(t)


_close_fd13 = close_fd


def close_fd(t, fd):
    end = fds(t).get(fd)
    if end and end[0] == 'file':
        fds(t).pop(fd)
        e = end[1]
        e['ref'] -= 1
        if e['ref'] == 0:
            K['oft'].remove(e)
            ino = e['ino']
            if ino in FS['ino'] and fs_nlink(ino) == 0 and open_count(ino) == 0:
                fs_free(ino)                    # 早就没名字了，最后一个人关掉才真的删
        return True
    return _close_fd13(t, fd)


_install13 = install


def install(t, fd, end):
    if end[0] == 'file':
        fds(t)[fd] = end
        end[1]['ref'] += 1
    else:
        _install13(t, fd, end)


@syscall(27, 'mkdir')
def sys_mkdir(t):
    CPU['r'][1] = 0 if create(read_str(CPU['r'][1]), T_DIR) else MASK


@syscall(28, 'unlink')
def sys_unlink(t):
    CPU['r'][1] = 0 if unlink(read_str(CPU['r'][1])) else MASK


@syscall(29, 'link')
def sys_link(t):
    CPU['r'][1] = 0 if link(read_str(CPU['r'][1]), read_str(CPU['r'][2])) else MASK


@syscall(30, 'readdir')
def sys_readdir(t):
    """把一个目录里的名字用空格连起来，写进 buf（最多 n 个字），返回写了几个字"""
    ino = namei(read_str(CPU['r'][1]) or '/')
    if ino is None or fs_type(ino) != T_DIR:
        CPU['r'][1] = MASK
        return
    names = sorted(fs_names(ino))
    s = ' '.join(n + ('/' if fs_type(fs_lookup(ino, n)) == T_DIR else '') for n in names) + '\n'
    s = s[:CPU['r'][3]]
    for i, ch in enumerate(s):
        uwrite(CPU['r'][2] + i, ord(ch))
    CPU['r'][1] = len(s)


_reset21 = reset


def reset():
    _reset21()
    K.update(oft=[])


def tree(d=None, pre=''):
    d = d or ROOT
    out = []
    for n in sorted(fs_names(d)):
        c = fs_lookup(d, n)
        if fs_type(c) == T_DIR:
            out.append(f'{pre}{n}/')
            out += tree(c, pre + '  ')
        else:
            out.append(f'{pre}{n}  （索引节点 {c}，{fs_size(c)} 个字，{fs_nlink(c)} 个名字）')
    return out


P_DIARY = '''
; 打开（没有就建）/home/日记，写一句话；关掉；再打开读出来，原样写到屏幕上
start:  SET r1, path
        LLI r2, 14            ; 写 + 建 + 清空（2 + 4 + 8）
        SYS 16                ; open → r1 = 文件描述符
        MOV r4, r1
        MOV r1, r4
        SET r2, msg
        LLI r3, 9
        SYS 18                ; write(fd, msg, 9)
        MOV r1, r4
        SYS 19                ; close
        SET r1, path
        LLI r2, 1             ; 只读
        SYS 16
        MOV r4, r1
        MOV r1, r4
        SET r2, buf
        LLI r3, 32
        SYS 17                ; read(fd, buf, 32) → r1 = 读到几个
        MOV r3, r1
        LLI r1, 1
        SET r2, buf
        SYS 18                ; 写到屏幕（1 号）
        MOV r1, r4
        SYS 19
        LLI r1, 0
        SYS 0
path:   .str "/home/日记"
msg:    .str "今天写了一个内核。"
buf:    .space 32
'''


def demo():
    reset()
    mkfs()
    create('/home', T_DIR)
    create('/bin', T_DIR)
    kwrite('/home/作业', '一加一等于二')
    K['policy'] = 'RR'
    spawn('写日记', P_DIARY)
    run()
    print('程序写进去又读出来：', console())
    link('/home/日记', '/home/备份')
    print('给日记再起一个名字“备份”以后：')
    print('\n'.join(tree()))
    unlink('/home/日记')
    print('删掉“日记”这个名字：', '还能用“备份”读到：', kread('/home/备份'))
    print('打开文件表现在有', len(K['oft']), '项（程序都关掉了）')

#>> 23
# ---------- 第 23 步 · 搬上磁盘 ----------
# 把文件系统真的放进磁盘（每块 64 个字）：
#   第 2 块 超级块；第 3—4 块 位示图（每一位表示一块用没用）；第 5—20 块 索引节点表（每个 16 字，一块放 4 个，共 64 个）；
#   第 21—29 块 留给日志（第 24 步）；第 30 块起是数据块。
# 索引节点：类型、链接数、大小、设备号、10 个直接块号、1 个一次间接块号（间接块里放 64 个块号）。最大文件 74 块。
# 目录项：8 个字：名字 7 个字 + 索引节点号；一块放 8 项。
SB, BMAP, ITAB, LOG, DATA = 2, 3, 5, 21, 30
NINODE, IPB, NDIRECT, NIND = 64, 4, 10, BLOCK
MAGIC_FS = 0x5846                               # 'X' 'F'
K.update(dreads=0, dwrites=0)


def disk_rd(b):
    K['dreads'] += 1
    return DISK[b][:]


def disk_wr(b, data):
    K['dwrites'] += 1
    DISK[b] = list(data) + [0] * (BLOCK - len(data))


def bread(b):
    return disk_rd(b)


def bwrite(b, data):
    disk_wr(b, data)


def bit_get(b):
    blk = bread(BMAP + b // (BLOCK * 16))
    w = (b % (BLOCK * 16)) // 16
    return (blk[w] >> (b % 16)) & 1


def bit_set(b, v):
    nb = BMAP + b // (BLOCK * 16)
    blk = bread(nb)
    w = (b % (BLOCK * 16)) // 16
    blk[w] = (blk[w] | (1 << (b % 16))) if v else (blk[w] & ~(1 << (b % 16)))
    bwrite(nb, blk)


def balloc():
    """在位示图里找一个 0：把它改成 1，把那一块清零"""
    for nb in range(2):
        blk = bread(BMAP + nb)
        for w in range(BLOCK):
            if blk[w] != 0xFFFF:
                for k in range(16):
                    b = nb * BLOCK * 16 + w * 16 + k
                    if b >= DATA and b < NBLK and not (blk[w] >> k) & 1:
                        blk[w] |= 1 << k
                        bwrite(BMAP + nb, blk)
                        bwrite(b, [0] * BLOCK)
                        return b
    return None


def bfree(b):
    bit_set(b, 0)


def iread(ino):
    blk = bread(ITAB + ino // IPB)
    k = (ino % IPB) * 16
    return blk[k:k + 16]


def iwrite(ino, words):
    nb = ITAB + ino // IPB
    blk = bread(nb)
    k = (ino % IPB) * 16
    blk[k:k + 16] = words
    bwrite(nb, blk)


def fs_alloc(kind):
    for ino in range(1, NINODE):
        if iread(ino)[0] == 0:
            iwrite(ino, [kind] + [0] * 15)
            return ino
    return None


def bmap(ino, n, alloc=False):
    """文件的第 n 块在磁盘的哪一块（alloc：没有就分一块）"""
    ip = iread(ino)
    if n < NDIRECT:
        if ip[4 + n] == 0 and alloc:
            ip[4 + n] = balloc()
            iwrite(ino, ip)
        return ip[4 + n]
    n -= NDIRECT
    if n >= NIND:
        return 0
    if ip[14] == 0:
        if not alloc:
            return 0
        ip[14] = balloc()
        iwrite(ino, ip)
    ind = bread(ip[14])
    if ind[n] == 0 and alloc:
        ind[n] = balloc()
        bwrite(ip[14], ind)
    return ind[n]


def fs_free(ino):
    ip = iread(ino)
    for b in ip[4:14]:
        if b:
            bfree(b)
    if ip[14]:
        for b in bread(ip[14]):
            if b:
                bfree(b)
        bfree(ip[14])
    iwrite(ino, [0] * 16)


def fs_type(ino):
    return iread(ino)[0]


def fs_nlink(ino, d=0):
    ip = iread(ino)
    if d:
        ip[1] += d
        iwrite(ino, ip)
    return ip[1]


def fs_size(ino):
    return iread(ino)[2]


def set_major(ino, m):
    ip = iread(ino)
    ip[3] = m
    iwrite(ino, ip)


def get_major(ino):
    return iread(ino)[3]


def fs_read(ino, off, n):
    size = fs_size(ino)
    n = max(0, min(n, size - off))
    out = []
    while len(out) < n:
        p = off + len(out)
        b = bmap(ino, p // BLOCK)
        blk = bread(b) if b else [0] * BLOCK
        take = min(BLOCK - p % BLOCK, n - len(out))
        out += blk[p % BLOCK:p % BLOCK + take]
    return out


def fs_write(ino, off, words):
    done = 0
    while done < len(words):
        p = off + done
        b = bmap(ino, p // BLOCK, alloc=True)
        if not b:
            break                               # 文件太大了（超过 74 块）或者磁盘满了
        blk = bread(b)
        take = min(BLOCK - p % BLOCK, len(words) - done)
        blk[p % BLOCK:p % BLOCK + take] = words[done:done + take]
        bwrite(b, blk)
        done += take
    ip = iread(ino)
    if off + done > ip[2]:
        ip[2] = off + done
        iwrite(ino, ip)
    return done


def fs_trunc(ino):
    kind, nlink, major = iread(ino)[0], iread(ino)[1], iread(ino)[3]
    fs_free(ino)
    iwrite(ino, [kind, nlink, 0, major] + [0] * 12)


def ents(d):
    """目录的每一项：(在目录里的位置, 名字, 索引节点号)"""
    words = fs_read(d, 0, fs_size(d))
    out = []
    for k in range(0, len(words), 8):
        e = words[k:k + 8]
        if e[7]:
            out.append((k, ''.join(chr(c) for c in e[:7] if c), e[7]))
    return out


def fs_lookup(d, name):
    for k, n, ino in ents(d):
        if n == name[:7]:
            return ino
    return None


def fs_dirlink(d, name, ino):
    words = fs_read(d, 0, fs_size(d))
    slot = next((k for k in range(0, len(words), 8) if words[k + 7] == 0), len(words))
    e = [ord(c) for c in name[:7]]
    fs_write(d, slot, e + [0] * (7 - len(e)) + [ino])


def fs_dirunlink(d, name):
    for k, n, ino in ents(d):
        if n == name[:7]:
            fs_write(d, k, [0] * 8)


def fs_names(d):
    return [n for k, n, ino in ents(d)]


def mkfs():
    """格式化：清空第 2 块以后，写超级块，位示图里标出前 30 块已用，建根目录（索引节点 1）"""
    for b in range(SB, NBLK):
        DISK[b] = [0] * BLOCK
    DISK[SB][:7] = [MAGIC_FS, NBLK, NINODE, BMAP, ITAB, LOG, DATA]
    for b in range(DATA):
        bit_set(b, 1)
    iwrite(0, [0xFFFF] + [0] * 15)               # 0 号索引节点不用（0 表示“没有”）
    root = fs_alloc(T_DIR)
    fs_nlink(root, 1)
    return root


def used_blocks():
    return sum(bit_get(b) for b in range(DATA, NBLK))


def demo():
    reset()
    mkfs()
    print('超级块：', ' '.join(hx(w) for w in DISK[SB][:7]), '（魔数 XF、2048 块、64 个索引节点、位示图在 3、索引节点表在 5、日志在 21、数据从 30 开始）')
    create('/home', T_DIR)
    kwrite('/home/作业', '一加一等于二')
    K['policy'] = 'RR'
    spawn('写日记', P_DIARY)
    run()
    print('程序写进去又读出来：', console())
    ino = namei('/home/日记')
    print(f'/home/日记 是 {ino} 号索引节点：', iread(ino)[:6], '…  第 0 块数据在磁盘第', iread(ino)[4], '块')
    big = kwrite('/home/长文', '方格岛' * 1500)
    ip = iread(big)
    print(f'一个 4500 字的长文：{(4500 + 63) // 64} 块数据；直接块 {ip[4:14]}，间接块在第 {ip[14]} 块，里面放着 {sum(1 for b in bread(ip[14]) if b)} 个块号')
    print(f'数据区用了 {used_blocks()} 块；读回来对不对：{kread("/home/长文") == "方格岛" * 1500}')
    unlink('/home/长文')
    print(f'删掉长文以后用了 {used_blocks()} 块；最大的文件 = (10 + 64) × 64 = {(NDIRECT + NIND) * BLOCK} 个字')
    print('\n'.join(tree()))

#>> 24
# ---------- 第 24 步 · 缓存和日志 ----------
# 块缓存：最近用过的 8 块留在内存里，读写先找它（写回式，sync 时才真写盘）。
# 日志：一次操作（比如“建一个文件并写进去”）要改好几块。先把这几块原样写进日志区，再写一个“提交”记录，
# 然后才写到它们真正的位置。断电以后开机，看日志：提交了的就重放一遍，没提交的就当没发生。
from collections import OrderedDict
CACHE_N = 8
K.update(bc=OrderedDict(), bhit=0, bmiss=0, txn=None, journal=False, crash_at=None)


class Crash(Exception):
    pass


def disk_wr(b, data):
    if K['crash_at'] is not None and K['dwrites'] >= K['crash_at']:
        raise Crash()                           # 断电了：这一次和以后的写都没写进去
    K['dwrites'] += 1
    DISK[b] = list(data) + [0] * (BLOCK - len(data))


def bget(b):
    bc = K['bc']
    if b in bc:
        K['bhit'] += 1
        bc.move_to_end(b)
        return bc[b]
    K['bmiss'] += 1
    if len(bc) >= CACHE_N:
        for ob, e in bc.items():                # 赶走最久没用、而且不在当前操作里的那一块
            if not (K['txn'] is not None and ob in K['txn']):
                if e['dirty']:
                    disk_wr(ob, e['data'])
                del bc[ob]
                break
    bc[b] = {'data': disk_rd(b), 'dirty': False}
    return bc[b]


def bread(b):
    return bget(b)['data'][:]


def bwrite(b, data):
    e = bget(b)
    e['data'] = list(data) + [0] * (BLOCK - len(data))
    e['dirty'] = True
    if K['txn'] is not None:
        K['txn'].add(b)                         # 记下：这次操作改了这一块


def sync():
    for b, e in K['bc'].items():
        if e['dirty']:
            disk_wr(b, e['data'])
            e['dirty'] = False


def begin_op():
    if K['journal']:
        K['txn'] = set()


def end_op():
    """提交：先写日志，再写一个提交记录（第 21 块：个数 + 块号），再写回原处，最后清掉提交记录"""
    if not K['journal']:
        return
    blocks = sorted(K['txn'])
    K['txn'] = None
    for i, b in enumerate(blocks):
        disk_wr(LOG + 1 + i, K['bc'][b]['data'])
    disk_wr(LOG, [len(blocks)] + blocks)        # ← 写完这一块，这次操作就算“提交”了
    for b in blocks:
        disk_wr(b, K['bc'][b]['data'])
        K['bc'][b]['dirty'] = False
    disk_wr(LOG, [0])


def recover():
    """开机时看日志：有提交记录就照着重放"""
    head = DISK[LOG]
    n = head[0]
    for i in range(n):
        DISK[head[1 + i]] = DISK[LOG + 1 + i][:]
    DISK[LOG] = [0] * BLOCK
    return n


def fsck():
    """检查文件系统：位示图和真正用到的块对不对得上，目录里的名字指向的索引节点在不在"""
    K['bc'].clear()
    used = set()
    probs = []
    for ino in range(1, NINODE):
        ip = iread(ino)
        if ip[0] == 0:
            continue
        for b in ip[4:14]:
            if b:
                used.add(b)
        if ip[14]:
            used.add(ip[14])
            used.update(b for b in bread(ip[14]) if b)
    for b in range(DATA, NBLK):
        if bit_get(b) and b not in used:
            probs.append(f'第 {b} 块：位示图说用了，可没有文件用它（丢了）')
        if b in used and not bit_get(b):
            probs.append(f'第 {b} 块：有文件在用，位示图却说空着（以后会被分给别人！）')

    def walk(d):
        for k, n, ino in ents(d):
            if iread(ino)[0] == 0:
                probs.append(f'目录里的“{n}”指向 {ino} 号索引节点，可它是空的')
            elif iread(ino)[0] == T_DIR:
                walk(ino)
    walk(ROOT)
    return probs


def mkfs():
    for b in range(SB, NBLK):
        DISK[b] = [0] * BLOCK
    K['bc'].clear()
    DISK[SB][:7] = [MAGIC_FS, NBLK, NINODE, BMAP, ITAB, LOG, DATA]
    for b in range(DATA):
        bit_set(b, 1)
    iwrite(0, [0xFFFF] + [0] * 15)
    root = fs_alloc(T_DIR)
    fs_nlink(root, 1)
    sync()
    return root


def kop(fn, *args):
    """内核的一次文件操作：包在 begin_op 和 end_op 里"""
    begin_op()
    r = fn(*args)
    end_op()
    if not K['journal']:
        sync()
    return r


_reset22 = reset


def reset():
    _reset22()
    K.update(bc=OrderedDict(), bhit=0, bmiss=0, txn=None, crash_at=None, dreads=0, dwrites=0)


def try_crash(journal, at):
    """建一个文件、写一句话，写到第 at 次磁盘写时断电；开机以后检查"""
    reset()
    K['journal'] = journal
    mkfs()
    kop(create, '/home', T_DIR)
    base = K['dwrites']
    K['crash_at'] = base + at
    try:
        kop(kwrite, '/home/日记', '今天写了一个内核。')
        crashed = False
    except Crash:
        crashed = True
    K['crash_at'] = None
    K['bc'].clear()                             # 断电：内存里的缓存全没了
    n = recover() if journal else 0
    return crashed, n, fsck(), kread('/home/日记')


def demo():
    reset()
    mkfs()
    K['journal'] = False
    for i in range(3):
        kop(kwrite, f'/f{i}', '小' * 100)
    for i in range(3):
        kread(f'/f{i}')
    print(f'块缓存 {CACHE_N} 块：命中 {K["bhit"]} 次，没命中 {K["bmiss"]} 次；真的读盘 {K["dreads"]} 次、写盘 {K["dwrites"]} 次')
    reset()
    K['journal'] = False
    mkfs()
    kop(create, '/home', T_DIR)
    b0 = K['dwrites']
    kop(kwrite, '/home/日记', '今天写了一个内核。')
    total = K['dwrites'] - b0
    print(f'不用日志时，“建文件并写一句话”一共要写 {total} 次盘。在每一次之后断电：')
    for at in range(total + 1):
        c, n, probs, text = try_crash(False, at)
        print(f'  第 {at} 次写之后断电：{"文件在，内容是“" + text + "”" if text else "文件不在"}；检查出 {len(probs)} 个问题' + (f'：{probs[0]}' if probs else ''))
    reset()
    K['journal'] = True
    mkfs()
    kop(create, '/home', T_DIR)
    b0 = K['dwrites']
    kop(kwrite, '/home/日记', '今天写了一个内核。')
    total = K['dwrites'] - b0
    print(f'用日志时一共要写 {total} 次盘（多写了一遍日志）。在每一次之后断电：')
    for at in range(total + 1):
        c, n, probs, text = try_crash(True, at)
        print(f'  第 {at:>2} 次写之后断电：开机重放了 {n} 块；{"文件在" if text else "文件不在"}；检查出 {len(probs)} 个问题')

#>> 25
# ---------- 第 25 步 · 驱动程序 ----------
# 设备也是文件：/dev/console、/dev/null 是“设备文件”，索引节点里记着设备号；打开它，读写就交给设备开关表 DEVSW 里那个驱动。
# 磁盘驱动有一个请求队列：系统调用要读的块不在缓存里，进程就睡下；驱动一次做一个请求，做完发中断，叫醒它，再做下一个。
CYL = 32                                        # 每个柱面（磁道）32 块：块号 ÷ 32 就是柱面号
SEEK, ROT, XFER = 2, 8, 1                       # 每移一道 2 拍；平均等它转过来 8 拍；读一块 1 拍
DEVSW = {}
K.update(dq=[], dbusy=None, arm=0, dst={'req': 0, 'seek': 0, 'irq': 0, 'wait': 0}, io=None)


def driver(major, name, rd, wr):
    DEVSW[major] = {'name': name, 'read': rd, 'write': wr}


def con_rd(t, buf, n):
    return 0


def con_wr(t, buf, n):
    OUT.append(''.join(chr(uread(buf + i)) for i in range(n)))
    return n


driver(1, 'console', con_rd, con_wr)
driver(2, 'null', lambda t, b, n: 0, lambda t, b, n: n)      # 写进去的都扔掉，读永远是“结束”


def mkdev():
    kop(create, '/dev', T_DIR)
    for m, name in ((1, 'console'), (2, 'null')):
        kop(create, '/dev/' + name, T_DEV, m)


_sys_open22 = SYSCALLS[16][1]


@syscall(16, 'open')
def sys_open(t):
    ino = namei(read_str(CPU['r'][1]))
    if ino is not None and fs_type(ino) == T_DEV:
        m = get_major(ino)
        if m not in DEVSW:
            CPU['r'][1] = MASK
            return
        dev_open(t, m)
        return
    _sys_open22(t)


def dev_open(t, m):
    f = fds(t)
    fd = next(i for i in range(3, 64) if i not in f)
    f[fd] = ('dev', m)
    CPU['r'][1] = fd


_sys_read22 = SYSCALLS[17][1]
_sys_write22 = SYSCALLS[18][1]


@syscall(17, 'read')
def sys_read(t):
    end = fds(t).get(CPU['r'][1])
    if end and end[0] == 'dev':
        setret(t, DEVSW[end[1]]['read'](t, CPU['r'][2], CPU['r'][3]))
    else:
        _sys_read22(t)


def setret(t, v):
    """把系统调用的结果放进 r1；要是进程已经睡下了，就放进它卡片里存着的 r1"""
    if t['state'] == 'running':
        CPU['r'][1] = wrap(v)
    elif not t.get('blk') or t['blk'][0] not in ('tty', 'lp-open'):
        t['regs']['r'][1] = wrap(v)


@syscall(18, 'write')
def sys_write(t):
    end = fds(t).get(CPU['r'][1])
    if end and end[0] == 'dev':
        setret(t, DEVSW[end[1]]['write'](t, CPU['r'][2], CPU['r'][3]))
    else:
        _sys_write22(t)


_close_fd22 = close_fd


def close_fd(t, fd):
    end = fds(t).get(fd)
    if end and end[0] == 'dev':
        fds(t).pop(fd)
        dev_close(t, end[1])
        return True
    return _close_fd22(t, fd)


def dev_close(t, m):
    pass


_install22 = install


def install(t, fd, end):
    if end[0] == 'dev':
        fds(t)[fd] = end
    else:
        _install22(t, fd, end)


_disk_rd24 = disk_rd
_disk_wr24 = disk_wr


def disk_rd(b):
    if K['io'] is not None:
        K['io'].append(b)                       # 这次系统调用真的碰了磁盘：记下来，等会儿让进程去等
    return _disk_rd24(b)


def disk_wr(b, data):
    if K['io'] is not None:
        K['io'].append(b)
    _disk_wr24(b, data)


def pick_req():
    """从请求队列里挑下一个（这一步先来先服务；第 27 步可以换）。返回 (请求, 磁头要移几道)"""
    r = K['dq'][0]
    return r, abs(r['cyl'] - K['arm'])


def disk_submit(t, blocks):
    K['dq'].append({'t': t, 'blk': blocks[0], 'cyl': blocks[0] // CYL, 'n': len(blocks), 'at': CLK['now']})
    disk_kick()


def disk_kick():
    if K['dbusy'] is not None or not K['dq']:
        return
    r, dist = pick_req()
    K['dq'].remove(r)
    cost = SEEK * dist + ROT + XFER * r['n']
    K['arm'] = r['cyl']
    K['dbusy'] = r
    K['dst']['req'] += 1
    K['dst']['seek'] += dist
    at(CLK['now'] + cost, 'disk', r)


def disk_done(r):
    """磁盘中断：这个请求做完了"""
    K['dbusy'] = None
    K['dst']['irq'] += 1
    K['dst']['wait'] += CLK['now'] - r['at']
    t = r['t']
    if t and t['state'] == 'blocked':
        t['slept'] += CLK['now'] - t.get('sleep_at', CLK['now'])
        wake(t)
    disk_kick()


def on_event(kind, x):
    """不是进程的事件：交给对应的处理程序（第 26 步再加键盘和打印机）"""
    if kind == 'disk':
        disk_done(x)
        return True
    return False


def before_tick():
    while K['events'] and K['events'][0][0] <= CLK['now']:
        time, s, kind, t = heapq.heappop(K['events'])
        if on_event(kind, t):
            continue
        if t['state'] == 'done':
            continue
        if kind == 'wake':
            t['slept'] += CLK['now'] - t['sleep_at']
        sched_add(t)
        cur = K['cur']
        if cur is not None and cur['state'] == 'running' and preempt_on_arrival(t, cur):
            deschedule(cur, 'ready')


_do_syscall2 = do_syscall


def do_syscall(t, n):
    K['io'] = []
    _do_syscall2(t, n)
    blocks = K['io']
    K['io'] = None
    if blocks and t['state'] == 'running':      # 碰了磁盘：去睡觉，等驱动做完叫醒
        t['sleep_at'] = CLK['now']
        block(t, ('disk', blocks[0]))
        disk_submit(t, blocks)


_reset24 = reset


def reset():
    _reset24()
    K.update(dq=[], dbusy=None, arm=0, dst={'req': 0, 'seek': 0, 'irq': 0, 'wait': 0}, io=None)


def p_readfile(path, chunk=64):
    """把一个文件一块一块读完（读到的不打印），最后打印一共读了几个字"""
    return f'''
start:  SET r1, path
        LLI r2, 1
        SYS 16
        MOV r4, r1            ; 文件描述符
        LLI r5, 0             ; 一共读了几个字
rl:     MOV r1, r4
        SET r2, buf
        LLI r3, {chunk}
        SYS 17
        CMP r1, r0
        BEQ done
        ADD r5, r5, r1
        B rl
done:   MOV r1, r5
        SYS 2
        SYS 0
path:   .str "{path}"
buf:    .space {chunk}
'''


P_DEVS = '''
; 往 /dev/null 写一句话（被扔掉），再往 /dev/console 写一句
start:  SET r1, nul
        LLI r2, 2
        SYS 16
        SET r2, msg1
        LLI r3, 5
        SYS 18
        SET r1, con
        LLI r2, 2
        SYS 16
        SET r2, msg2
        LLI r3, 6
        SYS 18
        SYS 0
nul:    .str "/dev/null"
con:    .str "/dev/console"
msg1:   .str "没人看得见"
msg2:   .str "设备也是文件"
'''


def setup_fs():
    reset()
    mkfs()
    mkdev()
    kop(create, '/home', T_DIR)


def demo():
    setup_fs()
    K['policy'] = 'RR'
    spawn('设备', P_DEVS)
    run()
    print('屏幕上：', console(), ' （写到 /dev/null 的那句被扔掉了）')
    print('设备开关表：', '，'.join(f'{m} {d["name"]}' for m, d in sorted(DEVSW.items())))
    kop(kwrite, '/home/长文', '岛' * 40 * BLOCK)
    sync()
    K['bc'].clear()
    for b in (False, True):
        reset()
        K['bc'].clear()
        K['policy'] = 'RR'
        a = spawn('读', p_readfile('/home/长文'))
        c = spawn('算', p_burn(3000)) if b else None
        run()
        print(f'{"再加一个只算的进程：" if b else "只有一个读文件的进程："}屏幕 {console().strip()}；一共 {CLK["now"]} 拍，CPU 闲着 {K["idle"]} 拍；'
              f'磁盘请求 {K["dst"]["req"]} 个、中断 {K["dst"]["irq"]} 次；读进程睡了 {a["slept"]} 拍')

#>> 26
# ---------- 第 26 步 · 缓冲和假脱机 ----------
# 键盘：每按一个键来一次中断，字放进一个环形缓冲区（32 格）；按回车，凑满一行，才叫醒在读键盘的进程。退格可以改。
# 打印机：很慢，一次只能给一个人用。不假脱机，第二个人要等第一个人打完；假脱机时，大家“打印”其实是写进 /spool 下的一个文件，
# 关掉文件就算交差，打印守护者再一个一个慢慢打。34 号系统调用：键盘改成“来一个字给一个字”（raw）。
TTY_CAP = 32
LP_CHAR = 15                                    # 打印机打一个字要 15 拍
K.update(tty={'buf': deque(), 'lines': 0, 'raw': False, 'rq': deque(), 'lost': 0},
         lp_owner=None, lp_q=deque(), paper=[], spool=False, spoolq=deque(), lp_busy=False, jobs=0)


def type_keys(text, start, gap=40):
    """模拟有人在键盘上打字：从 start 拍开始，每 gap 拍按一个键"""
    for i, ch in enumerate(text):
        at(start + i * gap, 'key', ch)


def key_in(ch):
    """键盘中断处理程序"""
    tty = K['tty']
    if tty['raw']:
        if len(tty['buf']) < TTY_CAP:
            tty['buf'].append(ch)
        else:
            tty['lost'] += 1
        wake_all(tty['rq'])
        return
    if ch == '\b':
        if tty['buf'] and tty['buf'][-1] not in '\n\x04':
            tty['buf'].pop()
            OUT.append('\b')
        return
    if len(tty['buf']) >= TTY_CAP:
        tty['lost'] += 1                        # 缓冲区满了：这个键丢了
        return
    tty['buf'].append(ch)
    if ch != '\x04':
        OUT.append(ch)                          # 回显
    if ch in '\n\x04':
        tty['lines'] += 1
        wake_all(tty['rq'])


def tty_read(t, buf, n):
    tty = K['tty']
    if tty['raw']:
        if not tty['buf']:
            tty['rq'].append(t)
            block(t, ('tty',), retry=True)
            return 0
        k = 0
        while k < n and tty['buf']:
            uwrite(buf + k, ord(tty['buf'].popleft()))
            k += 1
        return k
    if tty['lines'] == 0:
        tty['rq'].append(t)
        block(t, ('tty',), retry=True)          # 一整行还没打完：睡
        return 0
    k = 0
    while k < n and tty['buf']:
        ch = tty['buf'].popleft()
        if ch == '\x04':
            tty['lines'] -= 1
            break
        uwrite(buf + k, ord(ch))
        k += 1
        if ch == '\n':
            tty['lines'] -= 1
            break
    return k


def con_rd(t, buf, n):
    return tty_read(t, buf, n)


driver(1, 'console', con_rd, con_wr)
_sys_read25 = SYSCALLS[17][1]


@syscall(17, 'read')
def sys_read(t):
    end = fds(t).get(CPU['r'][1])
    if end == CONSOLE:
        r = tty_read(t, CPU['r'][2], CPU['r'][3])
        if t['state'] == 'running':
            CPU['r'][1] = r
    else:
        _sys_read25(t)


@syscall(34, 'ttyraw')
def sys_ttyraw(t):
    K['tty']['raw'] = bool(CPU['r'][1])


def lp_rd(t, buf, n):
    return 0


def lp_wr(t, buf, n):
    """不假脱机：打印机直接打，进程等它打完"""
    K['paper'].append(''.join(chr(uread(buf + i)) for i in range(n)))
    t['sleep_at'] = CLK['now']
    block(t, ('printer',))
    at(CLK['now'] + n * LP_CHAR, 'wake', t)
    return n


driver(3, 'lp', lp_rd, lp_wr)


def dev_open(t, m):
    if m == 3 and K['spool']:                   # 假脱机：给它一个 /spool 下的文件
        K['jobs'] += 1
        path = f'/spool/j{K["jobs"]}'
        kop(create, path, T_FILE)
        e = {'ino': namei(path), 'off': 0, 'mode': O_WRITE, 'ref': 1, 'spool': path}
        K['oft'].append(e)
        f = fds(t)
        fd = next(i for i in range(3, 64) if i not in f)
        f[fd] = ('file', e)
        CPU['r'][1] = fd
        return
    if m == 3:
        if K['lp_owner'] not in (None, t['pid']):      # 打印机是独占设备：有人在用，就排队
            K['lp_q'].append(t)
            block(t, ('lp-open',), retry=True)
            return
        K['lp_owner'] = t['pid']
    f = fds(t)
    fd = next(i for i in range(3, 64) if i not in f)
    f[fd] = ('dev', m)
    CPU['r'][1] = fd


def dev_close(t, m):
    if m == 3 and K['lp_owner'] == t['pid']:
        K['lp_owner'] = None
        wake_all(K['lp_q'])


_close_fd25 = close_fd


def close_fd(t, fd):
    end = fds(t).get(fd)
    if end and end[0] == 'file' and end[1].get('spool') and end[1]['ref'] == 1:
        K['spoolq'].append(end[1]['spool'])     # 关掉假脱机文件：交给打印守护者
        lp_daemon()
    return _close_fd25(t, fd)


def lp_daemon():
    """打印守护者：打印机空着、又有排队的作业，就开始打下一个"""
    if K['lp_busy'] or not K['spoolq']:
        return
    path = K['spoolq'].popleft()
    text = kread(path)
    K['lp_busy'] = True
    K['paper'].append('')
    for i, ch in enumerate(text):
        at(CLK['now'] + (i + 1) * LP_CHAR, 'print', (ch, path, i == len(text) - 1))


_on_event25 = on_event


def on_event(kind, x):
    if kind == 'key':
        key_in(x)
        return True
    if kind == 'print':
        ch, path, last = x
        K['paper'][-1] += ch
        if last:
            kop(unlink, path)
            K['lp_busy'] = False
            K['lp_done'] = CLK['now']
            lp_daemon()
        return True
    return _on_event25(kind, x)


_reset25 = reset


def reset():
    _reset25()
    K.update(tty={'buf': deque(), 'lines': 0, 'raw': False, 'rq': deque(), 'lost': 0},
             lp_owner=None, lp_q=deque(), paper=[], spoolq=deque(), lp_busy=False, jobs=0, lp_done=0)


def setup_fs():
    reset()
    mkfs()
    mkdev()
    kop(create, '/home', T_DIR)
    kop(create, '/spool', T_DIR)
    kop(create, '/dev/lp', T_DEV, 3)


P_LINE = '''
; 读一行键盘，再说一遍
start:  LLI r1, 0
        SET r2, buf
        LLI r3, 30
        SYS 17                ; read(0, buf, 30)：一行没打完就睡
        MOV r4, r1
        SET r1, msg
        SYS 3
        LLI r1, 1
        SET r2, buf
        MOV r3, r4
        SYS 18
        SYS 0
msg:    .str "你打的是："
buf:    .space 30
'''


def p_print(text):
    return f'''
; 打开打印机，打一段字，关掉，再在屏幕上说一声
start:  SET r1, lp
        LLI r2, 2
        SYS 16
        MOV r4, r1
        SET r2, doc
        LLI r3, {len(text)}
        SYS 18
        MOV r1, r4
        SYS 19
        SET r1, ok
        SYS 3
        SYS 0
lp:     .str "/dev/lp"
doc:    .str "{text}"
ok:     .str "[我打完了]"
'''


def demo():
    setup_fs()
    K['policy'] = 'RR'
    spawn('读行', P_LINE)
    type_keys('helo\blo wro\b\borld\n', 100)
    run()
    print('屏幕（回显、\\b 是退格，最后是程序说的话）：', repr(console()))
    for sp in (False, True):
        setup_fs()
        K['policy'] = 'RR'
        K['spool'] = sp
        a = spawn('甲', p_print('甲的作文：今天天气很好。'))
        b = spawn('乙', p_print('乙的作文：我喜欢方格岛。'))
        run()
        print(f'{"假脱机" if sp else "不假脱机"}：甲在 {a["end"]} 拍、乙在 {b["end"]} 拍做完；打印机在 {CLK["now"]} 拍打完；纸上：{" / ".join(K["paper"])}')

#>> 27
# ---------- 第 27 步 · 磁盘调度 ----------
# 好几个进程同时要读盘时，请求在队列里排着。先去哪个柱面？K['dalg']：FCFS 先来先服务、SSTF 最短寻道优先、
# SCAN 扫描（电梯，走到头才掉头）、CSCAN 循环扫描（只朝一个方向，到头跳回另一头）、LOOK 和 CLOOK（不用走到头）。
# 另写一个 dsched：给一串柱面号，算出走过的顺序和总距离，和 408 的题一样。35 号系统调用：直接读磁盘的第几块（演示用）。
MAXCYL = NBLK // CYL - 1
K.update(dalg='FCFS', ddir=1)


def dsched(reqs, start, alg, up=True, maxcyl=199):
    """按一种算法把一串柱面号排好，返回 (顺序, 总移动距离)"""
    pos, todo, order, dist, d = start, list(reqs), [], 0, 1 if up else -1
    while todo:
        if alg == 'FCFS':
            nxt = todo[0]
        elif alg == 'SSTF':
            nxt = min(todo, key=lambda c: (abs(c - pos), c))
        else:
            ahead = [c for c in todo if (c - pos) * d >= 0]
            if ahead:
                nxt = min(ahead, key=lambda c: abs(c - pos))
            elif alg in ('SCAN', 'LOOK'):
                if alg == 'SCAN':
                    edge = maxcyl if d > 0 else 0
                    dist += abs(edge - pos)
                    pos = edge
                d = -d
                continue
            else:                               # CSCAN / CLOOK：跳回另一头接着同一个方向
                if alg == 'CSCAN':
                    edge, back = (maxcyl, 0) if d > 0 else (0, maxcyl)
                    dist += abs(edge - pos) + abs(edge - back)
                    pos = back
                else:
                    far = min(todo) if d > 0 else max(todo)
                    dist += abs(pos - far)
                    pos = far
                continue
        dist += abs(nxt - pos)
        pos = nxt
        order.append(nxt)
        todo.remove(nxt)
    return order, dist


def pick_req():
    alg, arm, q = K['dalg'], K['arm'], K['dq']
    if alg == 'FCFS':
        r = q[0]
        return r, abs(r['cyl'] - arm)
    if alg == 'SSTF':
        r = min(q, key=lambda r: (abs(r['cyl'] - arm), r['at']))
        return r, abs(r['cyl'] - arm)
    d = K['ddir']
    ahead = [r for r in q if (r['cyl'] - arm) * d >= 0]
    if ahead:
        r = min(ahead, key=lambda r: (abs(r['cyl'] - arm), r['at']))
        return r, abs(r['cyl'] - arm)
    if alg in ('SCAN', 'LOOK'):                 # 这个方向没有了：掉头
        K['ddir'] = -d
        r = min(q, key=lambda r: (abs(r['cyl'] - arm), r['at']))
        extra = 0
        if alg == 'SCAN':
            edge = MAXCYL if d > 0 else 0
            extra = 2 * abs(edge - arm)         # 先走到头，再回来
        return r, abs(r['cyl'] - arm) + extra
    far = min(q, key=lambda r: r['cyl'] * d)    # CSCAN / CLOOK：跳到另一头最远的那个
    if alg == 'CSCAN':
        edge, back = (MAXCYL, 0) if d > 0 else (0, MAXCYL)
        return far, abs(edge - arm) + abs(edge - back) + abs(far['cyl'] - back)
    return far, abs(far['cyl'] - arm)


@syscall(35, 'rdblk')
def sys_rdblk(t):
    """直接读磁盘第 r1 块（绕过文件系统和缓存，演示磁盘调度用）"""
    if K['io'] is not None:
        K['io'].append(CPU['r'][1] % NBLK)
    CPU['r'][1] = DISK[CPU['r'][1] % NBLK][0]


def p_rdblks(blocks, work=30):
    return f'''
start:  SET r5, list
        LLI r4, {len(blocks)}
rl:     LW r1, 0(r5)
        SYS 35                ; 读这一块
        LLI r2, {work}
w:      ADDI r2, r2, -1       ; 读完算一会儿
        BNE w
        ADDI r5, r5, 1
        ADDI r4, r4, -1
        BNE rl
        SYS 0
list:   .word {", ".join(map(str, blocks))}
'''


def demo():
    reqs = [18, 135, 40, 92, 160, 25, 110, 66, 190]
    print('磁头在 70 号柱面，往大的方向走；请求：', ' '.join(map(str, reqs)), '（柱面 0—199）')
    for alg in ('FCFS', 'SSTF', 'SCAN', 'CSCAN', 'LOOK', 'CLOOK'):
        order, dist = dsched(reqs, 70, alg)
        print(f'  {alg:<5} 顺序 {" ".join(map(str, order))}，一共移动 {dist} 道，平均 {dist / len(reqs):.1f}')
    print('真的跑起来：八个进程各读 6 块，块号随便挑，分散在整个磁盘上（一共 64 个柱面）：')
    x, plan = 1, []
    for i in range(8):
        row = []
        for k in range(6):
            x = (x * 1103515245 + 12345) % 2 ** 31   # 自己写的伪随机数：每次运行都一样
            row.append(x % NBLK)
        plan.append(row)
    for alg in ('FCFS', 'SSTF', 'SCAN', 'CSCAN', 'LOOK', 'CLOOK'):
        reset()
        K['policy'] = 'RR'
        K['dalg'], K['ddir'] = alg, 1
        for i, bl in enumerate(plan):
            spawn('读' + str(i), p_rdblks(bl, work=2))
        run()
        d = K['dst']
        print(f'  {alg:<5} 磁头一共移动 {d["seek"]:>4} 道；每个请求平均等 {d["wait"] / d["req"]:>6.1f} 拍；一共 {CLK["now"]} 拍')

#>> 28
# ---------- 第 28 步 · 外壳 ----------
# 程序也是文件：/bin 下面放着汇编好的程序（开头一个魔数 XE）。exec（23 号）把一个进程的内存整个换成新程序；
# dup2（31 号）把一个文件描述符复制到指定的号码上；ps（33 号）让内核打印进程表。
# 外壳本身也是一个用小芯汇编写的用户程序：读一行、拆成几个词、fork 一个孩子去 exec；
# 遇到 | 就接一根管道、fork 两个孩子；最后一个词是 & 就不等孩子。
MAGIC_EXE = 0x5845                              # 'X' 'E'
ARG_AT = 0xBF80                                 # exec 把参数字串放在这里，栈从这里往下长


def kwritew(path, words):
    ino = create(path, T_FILE)
    fs_trunc(ino)
    fs_write(ino, 0, words)


def install_prog(name, src):
    prog = asm(src)
    lo, words = image(prog)
    kop(kwritew, '/bin/' + name, [MAGIC_EXE, prog['start'], lo, len(words)] + words)


def mm_from_image(start, lo, words):
    """照着程序映像建一张页表（请求分页：一页也不放进内存）"""
    mm = new_mm()
    pages = {}
    for i, w in enumerate(words):
        a = lo + i
        pages.setdefault(a >> 8, [0] * PAGE)[a & 0xFF] = w
    for vpn, ws in pages.items():
        p = pte_new(0)
        p['v'], p['home'] = 0, ('img', ws)
        mm['pt'][vpn] = p
    for vpn in list(range(max(pages) + 1, max(pages) + 9)) + list(range((STACK_TOP >> 8) - STACK_PAGES, STACK_TOP >> 8)):
        if vpn not in mm['pt']:
            p = pte_new(0)
            p['v'], p['home'] = 0, ('zero',)
            mm['pt'][vpn] = p
    return mm


@syscall(23, 'exec')
def sys_exec(t):
    path = read_str(CPU['r'][1])
    arg = read_str(CPU['r'][2]) if CPU['r'][2] else None
    if not path.startswith('/'):
        path = '/bin/' + path
    ino = namei(path)
    words = fs_read(ino, 0, fs_size(ino)) if ino and fs_type(ino) == T_FILE else []
    if len(words) < 4 or words[0] != MAGIC_EXE:
        CPU['r'][1] = MASK                      # 没有这个程序：exec 失败，回到原来的程序
        return
    start, lo, n = words[1], words[2], words[3]
    old = t['mm']
    t['mm'] = mm_from_image(start, lo, words[4:4 + n])
    free_mm(old)                                # 旧的内存全部扔掉
    t['name'] = path.split('/')[-1]
    CPU['pc'], CPU['r'], CPU['f'] = start, [0] * 8, (0, 0, 0, 0)
    CPU['r'][6] = ARG_AT
    if arg is not None:
        for i, ch in enumerate(arg + '\0'):
            uwrite(ARG_AT + i, ord(ch))
        CPU['r'][1] = ARG_AT


@syscall(31, 'dup2')
def sys_dup2(t):
    old, new = CPU['r'][1], CPU['r'][2]
    f = fds(t)
    if old not in f:
        CPU['r'][1] = MASK
        return
    if old != new:
        if new in f:
            close_fd(t, new)
        install(t, new, f[old])
    CPU['r'][1] = new


@syscall(33, 'ps')
def sys_ps(t):
    OUT.append('  进程 名字     状态\n')
    for p in PROCS.values():
        st = p['state']
        if st == 'done':
            if p.get('reaped'):
                continue
            st = '僵尸（等父进程收）'
        OUT.append(f'  {p["pid"]:>4} {p["name"]:<8} {st}\n')


LIB = '''
; ---- 小工具：wrstr 把 r1 指着的字串写到 1 号；wrnl 写一个换行 ----
wrstr:  MOV r2, r1
        LLI r3, 0
ws1:    ADD r4, r2, r3
        LW r5, 0(r4)
        CMP r5, r0
        BEQ ws2
        ADDI r3, r3, 1
        B ws1
ws2:    LLI r1, 1
        SYS 18
        RET
wrnl:   LLI r1, 1
        SET r2, nlch
        LLI r3, 1
        SYS 18
        RET
nlch:   .word 10
'''

PROGS = {
    'hello': '''
start:  SET r1, msg
        CALL wrstr
        CALL wrnl
        LLI r1, 0
        SYS 0
msg:    .str "你好！我是从磁盘上的 /bin/hello 来的。"
''',
    'echo': '''
; echo 参数：把参数写出来（只认一个参数）
start:  CMP r1, r0
        BEQ e2
        CALL wrstr
e2:     CALL wrnl
        LLI r1, 0
        SYS 0
''',
    'cat': '''
; cat 文件：把文件写到 1 号；没有参数就读 0 号（可以接在管道后面）
start:  LLI r4, 0
        CMP r1, r0
        BEQ c1
        LLI r2, 1
        SYS 16
        MOV r4, r1
        LLI r2, 1
        ADD r2, r4, r2
        CMP r2, r0
        BEQ bad               ; open 返回 FFFF（−1）：没有这个文件
c1:     MOV r1, r4
        SET r2, buf
        LLI r3, 32
        SYS 17
        CMP r1, r0
        BEQ done
        MOV r3, r1
        LLI r1, 1
        SET r2, buf
        SYS 18
        B c1
bad:    SET r1, nof
        CALL wrstr
        CALL wrnl
done:   LLI r1, 0
        SYS 0
nof:    .str "没有这个文件"
buf:    .space 32
''',
    'upper': '''
; upper：从 0 号读，把小写字母变大写，写到 1 号
start:
u1:     LLI r1, 0
        SET r2, buf
        LLI r3, 32
        SYS 17
        CMP r1, r0
        BEQ done
        MOV r4, r1
        SET r5, buf
        MOV r3, r4
u2:     LW r1, 0(r5)
        LLI r2, 'a'
        CMP r1, r2
        BLT u3
        LLI r2, 'z'
        CMP r2, r1
        BLT u3
        ADDI r1, r1, -32
        SW r1, 0(r5)
u3:     ADDI r5, r5, 1
        ADDI r3, r3, -1
        BNE u2
        LLI r1, 1
        SET r2, buf
        MOV r3, r4
        SYS 18
        B u1
done:   LLI r1, 0
        SYS 0
buf:    .space 32
''',
    'ls': '''
; ls 目录：列出目录里的名字（没有参数就是根目录 /）
start:  CMP r1, r0
        BNE l1
        SET r1, root
l1:     SET r2, buf
        LLI r3, 120
        SYS 30
        MOV r3, r1
        LLI r1, 1
        SET r2, buf
        SYS 18
        LLI r1, 0
        SYS 0
root:   .str "/"
buf:    .space 120
''',
    'count': '''
; count：数 1、2、3，每数一个睡 600 拍（适合放到后台）
start:  LLI r4, 1
k1:     MOV r1, r4
        SYS 2
        SET r1, 600
        SYS 7
        ADDI r4, r4, 1
        LLI r2, 4
        CMP r4, r2
        BNE k1
        LLI r1, 0
        SYS 0
''',
    'ps': '''
start:  SYS 33
        LLI r1, 0
        SYS 0
''',
    'sh': '''
; 小芯的外壳
prompt: SET r1, ps1
        CALL wrstr
        LLI r1, 0
        SET r2, line
        LLI r3, 60
        SYS 17                ; read(0, line, 60)：等你打完一行
        CMP r1, r0
        BEQ bye               ; 读到 0（Ctrl-D）：退出
        SET r2, line
        ADD r2, r2, r1
        SW r0, -1(r2)         ; 把行尾的换行改成 0
        CALL split
        SET r2, ntok
        LW r3, 0(r2)
        CMP r3, r0
        BEQ prompt            ; 空行
        SET r1, bg            ; 最后一个词是 & 吗
        SW r0, 0(r1)
        SET r2, tok
        ADD r2, r2, r3
        LW r1, -1(r2)
        LW r4, 0(r1)
        LLI r5, '&'
        CMP r4, r5
        BNE nobg
        LLI r4, 1
        SET r5, bg
        SW r4, 0(r5)
        ADDI r3, r3, -1       ; & 不算一个词
        SET r5, ntok
        SW r3, 0(r5)
nobg:   LLI r4, 1             ; 从第 1 个词往后找 |
fp:     CMP r4, r3
        BGE nopipe
        SET r2, tok
        ADD r2, r2, r4
        LW r1, 0(r2)
        LW r5, 0(r1)
        LLI r2, '|'
        CMP r5, r2
        BEQ gotp
        ADDI r4, r4, 1
        B fp
gotp:   SET r2, pipeat
        SW r4, 0(r2)
        B dopipe
nopipe: SYS 22                ; fork
        CMP r1, r0
        BNE parent
        LLI r4, 0             ; 孩子：exec 第 0 个词
        SET r2, ntok
        LW r5, 0(r2)
        CALL runcmd
parent: MOV r4, r1
        SET r2, cpid
        SW r4, 0(r2)          ; 记下孩子的编号（wrstr 会用掉 r4）
        SET r2, bg
        LW r3, 0(r2)
        CMP r3, r0
        BNE nowait
        MOV r1, r4
        SYS 24                ; wait(这个孩子)
        B prompt
nowait: SET r1, bgmsg
        CALL wrstr
        SET r2, cpid
        LW r1, 0(r2)
        SYS 2
        CALL wrnl
        B prompt
dopipe: SET r1, fdp
        SYS 20                ; pipe(fdp)：fdp[0] 读端，fdp[1] 写端
        SYS 22                ; 第一个孩子：左边的命令，1 号接到写端
        CMP r1, r0
        BNE p2
        SET r2, fdp
        LW r1, 1(r2)
        LLI r2, 1
        SYS 31                ; dup2(写端, 1)
        CALL closep
        LLI r4, 0
        SET r2, pipeat
        LW r5, 0(r2)
        CALL runcmd
p2:     SYS 22                ; 第二个孩子：右边的命令，0 号接到读端
        CMP r1, r0
        BNE p3
        SET r2, fdp
        LW r1, 0(r2)
        LLI r2, 0
        SYS 31                ; dup2(读端, 0)
        CALL closep
        SET r2, pipeat
        LW r4, 0(r2)
        ADDI r4, r4, 1
        SET r2, ntok
        LW r5, 0(r2)
        CALL runcmd
p3:     CALL closep           ; 外壳自己也要关掉两头，不然读的那个孩子永远等不到“结束”
        LLI r1, 0
        SYS 24
        LLI r1, 0
        SYS 24
        B prompt
bye:    LLI r1, 0
        SYS 0
; split：把 line 按空格拆成词，tok[] 记每个词从哪儿开始，ntok 记几个
split:  SET r1, line
        LLI r3, 0
        LLI r4, 0
sp1:    LW r5, 0(r1)
        CMP r5, r0
        BEQ sp9
        LLI r2, 32
        CMP r5, r2
        BNE sp2
        SW r0, 0(r1)
        LLI r4, 0
        B sp3
sp2:    CMP r4, r0
        BNE sp3
        SET r2, tok
        ADD r2, r2, r3
        SW r1, 0(r2)
        ADDI r3, r3, 1
        LLI r4, 1
sp3:    ADDI r1, r1, 1
        B sp1
sp9:    SET r2, ntok
        SW r3, 0(r2)
        RET
; runcmd：exec 第 r4 个词（r5 是这条命令的词数上限），最多带一个参数；exec 失败就说一声退出
runcmd: SET r2, tok
        ADD r2, r2, r4
        LW r1, 0(r2)
        ADDI r3, r4, 1
        CMP r3, r5
        BGE noarg
        LW r2, 1(r2)
        B doexec
noarg:  LLI r2, 0
doexec: SYS 23                ; exec(命令, 参数)：成功就不会回来
        SET r1, nocmd
        CALL wrstr
        CALL wrnl
        LLI r1, 127
        SYS 0
closep: SET r2, fdp
        LW r1, 0(r2)
        SYS 19
        SET r2, fdp
        LW r1, 1(r2)
        SYS 19
        RET
ps1:    .str "$ "
nocmd:  .str "找不到这个命令"
bgmsg:  .str "放到后台了，进程号 "
line:   .space 64
tok:    .space 8
ntok:   .word 0
bg:     .word 0
pipeat: .word 0
fdp:    .space 2
cpid:   .word 0
''',
}


def p_run(path):
    """一个只会 exec 的小程序：相当于 init 启动外壳"""
    return f'''
start:  SET r1, path
        LLI r2, 0
        SYS 23
        SYS 0
path:   .str "{path}"
'''


def setup_fs():
    reset()
    mkfs()
    mkdev()
    for d in ('/home', '/spool', '/bin'):
        kop(create, d, T_DIR)
    kop(create, '/dev/lp', T_DEV, 3)
    for name, src in PROGS.items():
        install_prog(name, src + LIB)
    kop(kwrite, '/home/日记', '今天写了一个内核。\n')


def type_lines(lines, start=500, gap=6000):
    for i, ln in enumerate(lines):
        type_keys(ln, start + i * gap, 30)


def demo():
    setup_fs()
    K['policy'] = 'CFS'
    spawn('init', p_run('/bin/sh'))
    type_lines(['ls\n', 'ls /bin\n', 'cat /home/日记\n', 'echo hello | upper\n', 'hello\n', 'count &\n', 'ps\n', 'nope\n', '\x04'])
    run(200000)
    print(console())
    print(f'（一共 {CLK["now"]} 拍；exec {K["calls"].get("exec", 0)} 次，fork {K["calls"].get("fork", 0)} 次，缺页 {K["faults"]} 次）')

#>> 29
# ---------- 第 29 步 · 方格岛是一个进程 ----------
# 方格岛：从文件 /island.map 读地图；26 号系统调用把屏幕（物理地址 F000）映射到自己的地址 E000；
# 两个线程：主线程等你按键（键盘改成来一个字给一个字）、走路、挖；团团线程每睡 1500 拍朝你走一步；改地图和画屏幕之前加 7 号锁。
# 同时还有一个“时钟”进程（每 2000 拍报一次时）和一个一直在算的进程，大家一起被公平调度。
SCREEN = 0xF000


@syscall(26, 'mapscreen')
def sys_mapscreen(t):
    p = pte_new(SCREEN >> 8)
    p['shared'] = 1
    t['mm']['pt'][CPU['r'][1] >> 8] = p


def show_screen():
    rows = []
    for y in range(10):
        rows.append(''.join(chr(MEM[SCREEN + y * 16 + x]) if MEM[SCREEN + y * 16 + x] else ' ' for x in range(16)))
    return '\n'.join('  ' + r.replace('~', '～').replace('.', '．').replace(':', '：').replace('#', '＃').replace('T', 'Ｔ').replace('@', '你') for r in rows)


P_ISLAND = '''
; 方格岛 · 进程版
start:  SET r1, mpath
        LLI r2, 1
        SYS 16                ; open("/island.map")
        MOV r4, r1
        MOV r1, r4
        SET r2, map
        LLI r3, 160
        SYS 17                ; 读 160 个字的地图
        MOV r1, r4
        SYS 19
        SET r1, 0xE000
        SYS 26                ; 把屏幕映射到 E000
        LLI r1, 1
        SYS 34                ; 键盘：来一个字给一个字
        SET r1, mobth
        LLI r2, 0
        SYS 8                 ; 建团团线程
        SET r2, tid
        SW r1, 0(r2)
        LLI r1, 7
        SYS 11
        CALL draw
        LLI r1, 7
        SYS 12
loop:   LLI r1, 0
        SET r2, key
        LLI r3, 1
        SYS 17                ; read(0, key, 1)：没按键就睡
        SET r2, over
        LW r3, 0(r2)
        CMP r3, r0
        BNE quit
        SET r2, key
        LW r1, 0(r2)
        LLI r3, 'q'
        CMP r1, r3
        BEQ quit
        LLI r1, 7
        SYS 11                ; 加锁
        CALL walk
        CALL catch
        CALL draw
        LLI r1, 7
        SYS 12                ; 解锁
        B loop
quit:   LLI r1, 1
        SET r2, over
        SW r1, 0(r2)          ; 告诉团团线程：结束了
        SET r2, tid
        LW r1, 0(r2)
        SYS 9                 ; 等团团线程结束
        LLI r1, 0
        SYS 34
        SET r2, bag
        LW r1, 0(r2)
        SYS 2                 ; 打印：挖到几样
        SET r2, caught
        LW r1, 0(r2)
        SYS 2                 ; 打印：被追上了没有
        LLI r1, 0
        SYS 0
; 团团线程
mobth:
m0:     SET r1, 1500
        SYS 7                 ; 睡 1500 拍
        SET r2, over
        LW r1, 0(r2)
        CMP r1, r0
        BNE mquit
        LLI r1, 7
        SYS 11
        CALL chase
        CALL catch
        CALL draw
        LLI r1, 7
        SYS 12
        B m0
mquit:  LLI r1, 0
        SYS 0
; walk：按 key 走一步；水走不过去，石头和树挖掉
walk:   SET r5, px
        LW r3, 0(r5)
        LW r4, 1(r5)
        SET r2, key
        LW r1, 0(r2)
        LLI r2, 'w'
        CMP r1, r2
        BNE w1
        ADDI r4, r4, -1
w1:     LLI r2, 's'
        CMP r1, r2
        BNE w2
        ADDI r4, r4, 1
w2:     LLI r2, 'a'
        CMP r1, r2
        BNE w3
        ADDI r3, r3, -1
w3:     LLI r2, 'd'
        CMP r1, r2
        BNE w4
        ADDI r3, r3, 1
w4:     LLI r2, 4
        SHL r2, r4, r2
        ADD r2, r2, r3
        SET r5, map
        ADD r5, r5, r2
        LW r1, 0(r5)
        LLI r2, '~'
        CMP r1, r2
        BEQ wend
        LLI r2, '#'
        CMP r1, r2
        BEQ dig
        LLI r2, 'T'
        CMP r1, r2
        BEQ dig
        SET r5, px
        SW r3, 0(r5)
        SW r4, 1(r5)
        B wend
dig:    LLI r1, '.'
        SW r1, 0(r5)
        SET r5, bag
        LW r1, 0(r5)
        ADDI r1, r1, 1
        SW r1, 0(r5)
wend:   RET
; catch：团团和你在同一格吗
catch:  SET r5, px
        LW r1, 0(r5)
        LW r2, 2(r5)
        CMP r1, r2
        BNE cend
        LW r1, 1(r5)
        LW r2, 3(r5)
        CMP r1, r2
        BNE cend
        LLI r1, 1
        SET r5, over
        SW r1, 0(r5)
        SET r5, caught
        SW r1, 0(r5)
cend:   RET
; chase：团团先试着在横的方向靠近你，走不通再试竖的
chase:  SET r5, px
        LW r1, 0(r5)
        LW r3, 2(r5)
        LW r4, 3(r5)
        CMP r3, r1
        BEQ cy
        BLT cx1
        ADDI r3, r3, -1
        B ctry
cx1:    ADDI r3, r3, 1
ctry:   PUSH r7
        CALL open1
        POP r7
        CMP r1, r0
        BNE cgo
        SET r5, px
        LW r3, 2(r5)
cy:     SET r5, px
        LW r1, 1(r5)
        CMP r4, r1
        BEQ cend2
        BLT cy1
        ADDI r4, r4, -1
        B cty
cy1:    ADDI r4, r4, 1
cty:    PUSH r7
        CALL open1
        POP r7
        CMP r1, r0
        BEQ cend2
cgo:    SET r5, px
        SW r3, 2(r5)
        SW r4, 3(r5)
cend2:  RET
; open1：(r3, r4) 那一格是草或沙吗 → r1 = 1 或 0
open1:  LLI r2, 4
        SHL r2, r4, r2
        ADD r2, r2, r3
        SET r5, map
        ADD r5, r5, r2
        LW r2, 0(r5)
        LLI r1, 0
        LLI r5, '.'
        CMP r2, r5
        BNE o1
        LLI r1, 1
o1:     LLI r5, ':'
        CMP r2, r5
        BNE o2
        LLI r1, 1
o2:     RET
; draw：把地图抄到屏幕上，再画上你和团团
draw:   SET r1, map
        SET r2, 0xE000
        LLI r3, 160
d1:     LW r4, 0(r1)
        SW r4, 0(r2)
        ADDI r1, r1, 1
        ADDI r2, r2, 1
        ADDI r3, r3, -1
        BNE d1
        SET r5, px
        LW r1, 0(r5)
        LW r2, 1(r5)
        LLI r3, 4
        SHL r2, r2, r3
        ADD r2, r2, r1
        SET r3, 0xE000
        ADD r2, r2, r3
        LLI r1, '@'
        SW r1, 0(r2)
        SET r5, px
        LW r1, 2(r5)
        LW r2, 3(r5)
        LLI r3, 4
        SHL r2, r2, r3
        ADD r2, r2, r1
        SET r3, 0xE000
        ADD r2, r2, r3
        SET r1, 0x56E2
        SW r1, 0(r2)          ; “团”
        RET
px:     .word 7, 3, 12, 6     ; 你在 (7, 3)，团团在 (12, 6)
over:   .word 0
caught: .word 0
bag:    .word 0
tid:    .word 0
key:    .space 1
mpath:  .str "/island.map"
map:    .space 160
'''

ISLAND = [
    '~~~~~~~~~~~~~~~~',
    '~~....TT..::~~~~',
    '~...T.....:::~~~',
    '~..##..@...::~~~',
    '~..###......~~~~',
    '~~..~~~.....T.~~',
    '~~..~~~..T....~~',
    '~~~.......##..~~',
    '~~~~~::....~~~~~',
    '~~~~~~~~~~~~~~~~',
]

P_CLOCK = '''
; 时钟：每睡 2000 拍报一次时，报 6 次
start:  LLI r4, 1
t1:     SET r1, 2000
        SYS 7
        SET r1, msg
        SYS 3
        MOV r1, r4
        SYS 2
        ADDI r4, r4, 1
        LLI r2, 7
        CMP r4, r2
        BNE t1
        SYS 0
msg:    .str "[钟]"
'''

KEYS = 'aaaaaasswq'


def island_setup():
    setup_fs()
    install_prog('island', P_ISLAND)
    install_prog('clock', P_CLOCK + LIB)
    kop(kwrite, '/island.map', ''.join(r.replace('@', '.') for r in ISLAND))
    MEM[SCREEN:SCREEN + 160] = [0] * 160
    K['policy'] = 'CFS'
    isl = spawn('island', p_run('/bin/island'))
    clk = spawn('clock', p_run('/bin/clock'))
    calc = spawn('calc', p_burn(5000))
    return isl, clk, calc


def report(isl, clk, calc):
    out = console().split()
    T = CLK['now']
    print(f'控制台：{" ".join(out)}')
    print(f'一共 {T} 拍。各进程（线程）用了多少 CPU：')
    for p in PROCS.values():
        if p['cpu']:
            print(f'  {p["pid"]:>2} {p["name"]:<8} {p["cpu"]:>6} 拍  {p["cpu"] / T:>5.1%}   等 CPU {p.get("wait", 0):>5} 拍')
    print(f'键盘中断 {len(KEYS)} 次；缺页 {K["faults"]} 次；磁盘请求 {K["dst"]["req"]} 个；上下文切换 {K["switches"]} 次')


def play():
    isl, clk, calc = island_setup()
    run(3000)
    while isl['state'] != 'done':
        print(show_screen())
        try:
            cmd = input('w a s d 走，q 结束 > ').strip()
        except EOFError:
            cmd = 'q'
        for i, ch in enumerate((cmd or ' ')[:4]):
            at(CLK['now'] + 1 + i * 50, 'key', ch)
        run(2500)
        if not K['events'] and not K['ready'] and K['cur'] is None:
            break
    print(show_screen())
    report(isl, clk, calc)


def demo():
    if input('自己玩吗？(y/n) ').strip() == 'y':
        play()
        return
    isl, clk, calc = island_setup()
    for i, ch in enumerate(KEYS):
        at(3000 + i * 1500, 'key', ch)
    run(400000)
    print('按键：', ' '.join(KEYS))
    print(show_screen())
    report(isl, clk, calc)

#>> 0
if __name__ == '__main__':
    demo()
