# 第 1 步（共 27 步）的完整代码：包含第 0—1 步
# ---------- 第 0 步 · 翻译官的工作台 ----------
# 编译器是个翻译官：把人写的程序，翻译成机器认得的指令。
# 这一步先把“机器”搬上桌：《芯》里的小芯（16 位，8 个寄存器，r0 永远是 0，r6 是栈指针，r7 存返回地址）。
# 这里是它的精简版：同一套指令、同一个汇编器，只是直接用 Python 算。
import re
import sys
import time
import random
from collections import deque, Counter, defaultdict

MASK = 0xFFFF


def wrap(v):
    return v & MASK


def signed(v):
    v &= MASK
    return v - 0x10000 if v & 0x8000 else v


def sext(v, n):
    """把 n 位的数当补码读"""
    v &= (1 << n) - 1
    return v - (1 << n) if v >> (n - 1) else v


ALUF = ['ADD', 'SUB', 'AND', 'OR', 'XOR', 'SHL', 'SHR', 'SAR']
MDF = ['MUL', 'MULH', 'DIV', 'REM']
CONDS = ['B', 'BEQ', 'BNE', 'BLT', 'BGE', 'BLO', 'BHS', 'BMI']
TWO = ('SET', 'PUSH', 'POP')


class AsmError(Exception):
    pass


def reg(tok, ln):
    tok = tok.strip().lower()
    if tok in ('sp', 'lr', 'fp'):
        return {'sp': 6, 'lr': 7, 'fp': 5}[tok]
    if len(tok) == 2 and tok[0] == 'r' and tok[1] in '01234567':
        return int(tok[1])
    raise AsmError('第 %d 行：“%s”不是寄存器' % (ln, tok))


def num(tok, labels, ln):
    tok = tok.strip()
    for sign in '+-':
        k = tok.rfind(sign)
        if k > 0 and tok[k - 1] != "'":
            a, b = num(tok[:k], labels, ln), num(tok[k + 1:], labels, ln)
            return a + b if sign == '+' else a - b
    if len(tok) == 3 and tok[0] == "'" == tok[2]:
        return ord(tok[1])
    if tok in labels:
        return labels[tok]
    try:
        return int(tok, 0)
    except ValueError:
        raise AsmError('第 %d 行：不认识“%s”' % (ln, tok))


def need(v, lo, hi, what, ln):
    if not lo <= v <= hi:
        raise AsmError('第 %d 行：%s %d 超出了 %d 到 %d' % (ln, what, v, lo, hi))
    return v


def asm_lines(text):
    out = []
    for ln, raw in enumerate(text.split('\n'), 1):
        line = raw.split(';')[0].strip()
        label = None
        m = re.match(r'^([A-Za-z_.$][\w.$]*):(.*)$', line)
        if m:
            label, line = m.group(1), m.group(2).strip()
        out.append((ln, label, line))
    return out


def size_of(line):
    if not line:
        return 0
    w = line.split()[0].upper()
    if w == '.WORD':
        return len(line[5:].split(','))
    if w == '.SPACE':
        return int(line.split()[1], 0)
    return 2 if w in TWO else 1


def encode(line, pc, labels, ln):
    parts = line.split(None, 1)
    m = parts[0].upper()
    a = [x.strip() for x in parts[1].split(',')] if len(parts) > 1 else []

    def mem_arg(s):
        k = s.index('(')
        return num(s[:k] or '0', labels, ln), reg(s[k + 1:s.index(')')], ln)

    if m in ALUF:
        return [reg(a[0], ln) << 9 | reg(a[1], ln) << 6 | reg(a[2], ln) << 3 | ALUF.index(m)]
    if m in MDF:
        return [1 << 12 | reg(a[0], ln) << 9 | reg(a[1], ln) << 6 | reg(a[2], ln) << 3 | MDF.index(m)]
    if m == 'ADDI':
        imm = need(num(a[2], labels, ln), -32, 31, '立即数', ln)
        return [2 << 12 | reg(a[0], ln) << 9 | reg(a[1], ln) << 6 | imm & 63]
    if m in ('LW', 'SW'):
        imm, rs = mem_arg(a[1])
        need(imm, -32, 31, '偏移', ln)
        return [(3 if m == 'LW' else 4) << 12 | reg(a[0], ln) << 9 | rs << 6 | imm & 63]
    if m in ('LLI', 'LHI'):
        imm = need(num(a[1], labels, ln), 0, 255, '立即数', ln)
        return [(5 if m == 'LLI' else 6) << 12 | reg(a[0], ln) << 9 | imm]
    if m in CONDS:
        off = need(num(a[0], labels, ln) - (pc + 1), -256, 255, '分支偏移', ln)
        return [7 << 12 | CONDS.index(m) << 9 | off & 511]
    if m in ('JAL', 'CALL'):
        off = need(num(a[0], labels, ln) - (pc + 1), -2048, 2047, '跳转偏移', ln)
        return [8 << 12 | off & 4095]
    if m == 'JR':
        return [9 << 12 | reg(a[0], ln) << 6]
    if m == 'RET':
        return [9 << 12 | 7 << 6]
    if m == 'HALT':
        return [10 << 12]
    if m == 'NOP':
        return [0]
    if m == 'MOV':
        return encode('ADD %s, %s, r0' % (a[0], a[1]), pc, labels, ln)
    if m == 'CMP':
        return encode('SUB r0, %s, %s' % (a[0], a[1]), pc, labels, ln)
    if m == 'SET':
        v = num(a[1], labels, ln) & MASK
        return encode('LLI %s, %d' % (a[0], v & 255), pc, labels, ln) + encode('LHI %s, %d' % (a[0], v >> 8), pc, labels, ln)
    if m == 'PUSH':
        return encode('ADDI r6, r6, -1', pc, labels, ln) + encode('SW %s, 0(r6)' % a[0], pc, labels, ln)
    if m == 'POP':
        return encode('LW %s, 0(r6)' % a[0], pc, labels, ln) + encode('ADDI r6, r6, 1', pc, labels, ln)
    raise AsmError('第 %d 行：不认识的指令“%s”' % (ln, m))


def assemble(text):
    """两遍汇编：第一遍数地址、记标号，第二遍翻译成 16 位的字"""
    lines = asm_lines(text)
    labels, pc = {}, 0
    for ln, label, line in lines:
        if label:
            labels[label] = pc
        if line.upper().startswith('.ORG'):
            pc = num(line.split()[1], labels, ln)
        else:
            pc += size_of(line)
    mem, pc = {}, 0
    for ln, label, line in lines:
        words = []
        if not line:
            pass
        elif line.upper().startswith('.ORG'):
            pc = num(line.split()[1], labels, ln)
        elif line.upper().startswith('.WORD'):
            words = [num(x, labels, ln) & MASK for x in line[5:].split(',')]
        elif line.upper().startswith('.SPACE'):
            words = [0] * int(line.split()[1], 0)
        else:
            words = encode(line, pc, labels, ln)
        for w in words:
            mem[pc] = w
            pc += 1
    return {'mem': mem, 'labels': labels}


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


class Xiaoxin:
    """一台小芯。往 FFF0 写一个数：打印这个数和一个空格；往 FFF1 写一个字：打印这个字"""

    def __init__(self, prog, start=0):
        self.mem = [0] * 65536
        for a, w in prog['mem'].items():
            self.mem[a] = w
        self.r = [0] * 8
        self.r[6] = 0xF000          # 栈从 F000 往下长
        self.pc = start
        self.f = (0, 0, 0, 0)
        self.out = []
        self.steps = 0
        self.halted = False

    def load(self, a):
        return self.mem[a]

    def store(self, a, v):
        if a == 0xFFF0:
            self.out.append('%d ' % signed(v))
        elif a == 0xFFF1:
            self.out.append(chr(v & 0x7F))
        else:
            self.mem[a] = v & MASK

    def step(self):
        r, pc = self.r, self.pc
        w = self.mem[pc]
        op, rd, rs, rt, fn = w >> 12, (w >> 9) & 7, (w >> 6) & 7, (w >> 3) & 7, w & 7
        nxt, res = wrap(pc + 1), None
        if op == 0:
            res, self.f = alu(fn, r[rs], r[rt])
        elif op == 1:
            res = muldiv(fn & 3, r[rs], r[rt])
            self.f = ((res >> 15) & 1, int(res == 0), 0, 0)
        elif op == 2:
            res, self.f = alu(0, r[rs], wrap(sext(w, 6)))
        elif op == 3:
            res = self.load(wrap(r[rs] + sext(w, 6)))
        elif op == 4:
            self.store(wrap(r[rs] + sext(w, 6)), r[rd])
        elif op == 5:
            res = w & 255
        elif op == 6:
            res = (r[rd] & 255) | ((w & 255) << 8)
        elif op == 7:
            if cond_ok(self.f, rd):
                nxt = wrap(pc + 1 + sext(w, 9))
        elif op == 8:
            r[7] = nxt
            nxt = wrap(pc + 1 + sext(w, 12))
        elif op == 9:
            nxt = r[rs]
        elif op == 10:
            self.halted = True
            nxt = pc
        else:
            raise RuntimeError('地址 %04X：不认识的指令 %04X' % (pc, w))
        if res is not None and rd != 0:
            r[rd] = wrap(res)
        self.pc = nxt
        self.steps += 1

    def run(self, limit=2_000_000):
        while not self.halted:
            if self.steps >= limit:
                raise RuntimeError('跑了 %d 条指令还没停，可能是死循环' % limit)
            self.step()
        return ''.join(self.out)


def run_asm(text, limit=2_000_000):
    """汇编、装进小芯、从标号 start（没有就从 0）开始跑。返回 (打印出来的字, 跑了几条指令)"""
    prog = assemble(text)
    m = Xiaoxin(prog, prog['labels'].get('start', 0))
    out = m.run(limit)
    return out, m.steps


# 我们要发明的语言叫“岛语”（文件名后缀 .dao）。这是它的第一个程序：
SAMPLE = '''// 岛语的第一个程序：数一数斐波那契数
fn fib(n: int) -> int {
    if n < 2 { return n; }
    return fib(n - 1) + fib(n - 2);
}

fn main() {
    var i = 0;
    while i < 10 {
        print(fib(i));
        i = i + 1;
    }
    puts("done");
}
'''

# 先当一回人肉编译器：把一句 x = (2 + 3) * 4; print(x); 亲手翻译成小芯汇编
BY_HAND = '''
start:  LLI r1, 2          ; r1 = 2
        LLI r2, 3          ; r2 = 3
        ADD r1, r1, r2     ; r1 = 2 + 3
        LLI r2, 4
        MUL r1, r1, r2     ; r1 = (2 + 3) * 4
        SET r3, x
        SW  r1, 0(r3)      ; x = r1
        LW  r1, 0(r3)      ; 读回 x
        SET r3, 0xFFF0
        SW  r1, 0(r3)      ; print(x)
        HALT
x:      .word 0
'''


def demo():
    print('== 岛语的第一个程序（还没有编译器，先看看它长什么样）==')
    print(SAMPLE)
    print('== 人肉编译：x = (2 + 3) * 4; print(x); ==')
    prog = assemble(BY_HAND)
    for a in sorted(prog['mem']):
        print('  %04X  %04X' % (a, prog['mem'][a]))
    out, n = run_asm(BY_HAND)
    print('小芯打印：', out.strip(), '  （跑了 %d 条指令）' % n)
    print('一行岛语变成了 %d 个字的机器码。编译器要做的，就是把这件事自动做好。' % len(prog['mem']))


# ---------- 第 1 步 · 手写词法分析器 ----------
# 编译器读程序的第一件事：把一长串字母切成一个个“记号”（token），就像读句子先分出词来。
# 例子：while i < 10 { 切成  while  i  <  10  {  五个记号；空格和注释扔掉。
KEYWORDS = {'fn', 'var', 'if', 'else', 'while', 'return', 'break', 'continue',
            'true', 'false', 'and', 'or', 'not', 'int', 'bool'}
TWO_CHAR = {'==', '!=', '<=', '>=', '->'}
ONE_CHAR = set('+-*/%<>=(){}[],;:')


class Token:
    def __init__(self, kind, text, value, line, col):
        self.kind, self.text, self.value, self.line, self.col = kind, text, value, line, col

    def __repr__(self):
        return '%s(%s)' % (self.kind, self.text) if self.kind in ('NUM', 'NAME', 'STR') else self.kind

    def same(self, o):
        return (self.kind, self.text, self.value, self.line, self.col) == (o.kind, o.text, o.value, o.line, o.col)


class LexError(Exception):
    pass


ESC = {'n': 10, 't': 9, '\\': 92, "'": 39, '"': 34, '0': 0}


def lex(src):
    """手写的词法分析器：一个字一个字往前看。返回记号的列表，最后一个是 EOF"""
    toks, i, line, col = [], 0, 1, 1
    n = len(src)
    while i < n:
        c = src[i]
        start, scol = i, col
        if c == '\n':
            i, line, col = i + 1, line + 1, 1
            continue
        if c in ' \t\r':
            i, col = i + 1, col + 1
            continue
        if src.startswith('//', i):                     # 注释：一直到这一行的末尾
            while i < n and src[i] != '\n':
                i += 1
            col += i - start
            continue
        if c.isdigit():                                 # 数：十进制或者 0x 开头的十六进制
            if src.startswith(('0x', '0X'), i):
                i += 2
                while i < n and src[i] in '0123456789abcdefABCDEF':
                    i += 1
                if i == start + 2:
                    raise LexError('第 %d 行第 %d 列：0x 后面要有十六进制数字' % (line, scol))
                value = int(src[start:i], 16)
            else:
                while i < n and src[i].isdigit():
                    i += 1
                value = int(src[start:i])
            if i < n and (src[i].isalpha() or src[i] == '_'):
                raise LexError('第 %d 行第 %d 列：数后面紧跟着字母“%s”' % (line, col + i - start, src[i]))
            toks.append(Token('NUM', src[start:i], value, line, scol))
        elif c.isalpha() or c == '_':                   # 名字或者关键字：最长匹配，while1 是名字不是 while
            while i < n and (src[i].isalnum() or src[i] == '_') and ord(src[i]) < 128:
                i += 1
            word = src[start:i]
            toks.append(Token(word if word in KEYWORDS else 'NAME', word, None, line, scol))
        elif c == "'":                                  # 字符：'a' 就是数 97
            j = i + 1
            if j < n and src[j] == '\\' and j + 1 < n and src[j + 1] in ESC:
                value, j = ESC[src[j + 1]], j + 2
            elif j < n and src[j] not in "'\n\\":
                value, j = ord(src[j]), j + 1
            else:
                raise LexError('第 %d 行第 %d 列：字符常量写错了' % (line, scol))
            if j >= n or src[j] != "'":
                raise LexError('第 %d 行第 %d 列：字符常量少了右边的单引号' % (line, scol))
            i = j + 1
            toks.append(Token('NUM', src[start:i], value, line, scol))
        elif c == '"':                                  # 字符串：只能写在一行里
            j = i + 1
            while j < n and src[j] not in '"\n':
                j += 1
            if j >= n or src[j] != '"':
                raise LexError('第 %d 行第 %d 列：字符串没有结束' % (line, scol))
            i = j + 1
            toks.append(Token('STR', src[start:i], src[start + 1:j], line, scol))
        elif src[i:i + 2] in TWO_CHAR:                  # 先试两个字的符号，再试一个字的
            i += 2
            toks.append(Token(src[start:i], src[start:i], None, line, scol))
        elif c in ONE_CHAR:
            i += 1
            toks.append(Token(c, c, None, line, scol))
        else:
            raise LexError('第 %d 行第 %d 列：不认识的字符“%s”' % (line, scol, c))
        col += i - start
    toks.append(Token('EOF', '', None, line, col))
    return toks


def demo():
    toks = lex(SAMPLE)
    print('SAMPLE 一共切出 %d 个记号（含最后的 EOF）。前 24 个：' % len(toks))
    print('  ' + ' '.join(map(repr, toks[:24])))
    kinds = Counter('关键字' if t.kind in KEYWORDS else '名字' if t.kind == 'NAME' else '数' if t.kind == 'NUM'
                    else '字符串' if t.kind == 'STR' else '结束' if t.kind == 'EOF' else '符号' for t in toks)
    print('  分类：', dict(kinds))
    print('第 4 行的记号和位置：', ['%s@%d:%d' % (t.text, t.line, t.col) for t in toks if t.line == 4])
    for bad in ['var x = 3 @ 4;', 'var s = "没有结束', 'var n = 12abc;', "var c = 'ab';"]:
        try:
            lex(bad)
        except LexError as e:
            print('  %-22s → %s' % (bad, e))
    print('最长匹配：', lex('while1 <= while -> 0x1F'))


if __name__ == '__main__':
    demo()
