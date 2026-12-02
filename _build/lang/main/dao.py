# 《翻译》主线总稿：给小芯设计一门小语言“岛语”，自己写它的编译器。
# “#>> N” 下面的段落属于第 N 步；make.py 把它切成 lang/main/s00.py … 。
# 每一步的完整文件 = 第 0—N 步的段落按顺序拼起来；后面的步骤可以重新定义前面的函数（后写的算数）。
# 每一步最后都重新写一个 demo()，文件最末尾喊一次 demo()。
# 只用 Python 自带的东西；在 Python 3.9 上也能跑。

#>> 0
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


#>> 1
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


#>> 2
# ---------- 第 2 步 · 用正则表达式自动生成词法分析器 ----------
# 手写词法分析器容易写错。换个办法：每种记号写一个正则表达式，
# 让程序把它们变成 NFA（汤普森构造）→ DFA（子集构造）→ 最少状态的 DFA，自动得到词法分析器。
ALPHA = [chr(c) for c in range(32, 127)] + ['\n', '\t', '\x80']   # \x80 代表所有非 ASCII 的字（比如汉字）


def acls(c):
    return '\x80' if ord(c) > 126 else c


class RegexError(Exception):
    pass


def parse_regex(rx):
    """把正则表达式读成一棵树：('chr', 字集) ('cat', a, b) ('alt', a, b) ('star', a) ('eps',)"""
    pos = [0]

    def peek():
        return rx[pos[0]] if pos[0] < len(rx) else None

    def eat():
        c = rx[pos[0]]
        pos[0] += 1
        return c

    def alt():
        t = cat()
        while peek() == '|':
            eat()
            t = ('alt', t, cat())
        return t

    def cat():
        t = None
        while peek() is not None and peek() not in '|)':
            a = post()
            t = a if t is None else ('cat', t, a)
        return t or ('eps',)

    def post():
        t = atom()
        while peek() in ('*', '+', '?'):
            c = eat()
            t = ('star', t) if c == '*' else ('cat', t, ('star', t)) if c == '+' else ('alt', t, ('eps',))
        return t

    def one_char():
        c = eat()
        if c == '\\':
            c = eat()
            return {'n': '\n', 't': '\t'}.get(c, c)
        return c

    def atom():
        c = peek()
        if c == '(':
            eat()
            t = alt()
            if peek() != ')':
                raise RegexError('少了右括号：' + rx)
            eat()
            return t
        if c == '[':
            eat()
            neg = peek() == '^'
            if neg:
                eat()
            s = set()
            while peek() != ']':
                if peek() is None:
                    raise RegexError('少了 ]：' + rx)
                a = one_char()
                if peek() == '-' and rx[pos[0] + 1] != ']':
                    eat()
                    b = one_char()
                    s |= {chr(k) for k in range(ord(a), ord(b) + 1)}
                else:
                    s.add(a)
            eat()
            if neg:
                s = set(ALPHA) - s
            return ('chr', frozenset(s))
        if c == '.':
            eat()
            return ('chr', frozenset(set(ALPHA) - {'\n'}))
        return ('chr', frozenset([one_char()]))

    t = alt()
    if pos[0] != len(rx):
        raise RegexError('多出来的“%s”：%s' % (rx[pos[0]], rx))
    return t


class NFA:
    def __init__(self):
        self.edges = []          # edges[s] = [(字集 或 None 表示 ε, 目标)]
        self.accept = {}         # 接受状态 → 记号种类的编号（越小越优先）

    def new(self):
        self.edges.append([])
        return len(self.edges) - 1

    def build(self, t):
        """汤普森构造：每个小块有一个入口、一个出口"""
        k = t[0]
        if k == 'chr' or k == 'eps':
            a, b = self.new(), self.new()
            self.edges[a].append((t[1] if k == 'chr' else None, b))
            return a, b
        if k == 'cat':
            a1, b1 = self.build(t[1])
            a2, b2 = self.build(t[2])
            self.edges[b1].append((None, a2))
            return a1, b2
        if k == 'alt':
            a, b = self.new(), self.new()
            for sub in t[1:]:
                x, y = self.build(sub)
                self.edges[a].append((None, x))
                self.edges[y].append((None, b))
            return a, b
        a, b = self.new(), self.new()              # star
        x, y = self.build(t[1])
        self.edges[a] += [(None, x), (None, b)]
        self.edges[y] += [(None, x), (None, b)]
        return a, b


def eps_closure(nfa, states):
    st, seen = list(states), set(states)
    while st:
        s = st.pop()
        for cs, t in nfa.edges[s]:
            if cs is None and t not in seen:
                seen.add(t)
                st.append(t)
    return frozenset(seen)


def to_dfa(nfa, start):
    """子集构造：DFA 的一个状态 = NFA 的一个状态集合"""
    s0 = eps_closure(nfa, [start])
    ids, trans, todo = {s0: 0}, [{}], [s0]
    acc = {}
    while todo:
        S = todo.pop()
        i = ids[S]
        labs = [nfa.accept[s] for s in S if s in nfa.accept]
        if labs:
            acc[i] = min(labs)
        for c in ALPHA:
            T = set()
            for s in S:
                for cs, t in nfa.edges[s]:
                    if cs is not None and c in cs:
                        T.add(t)
            if not T:
                continue
            T = eps_closure(nfa, T)
            if T not in ids:
                ids[T] = len(trans)
                trans.append({})
                todo.append(T)
            trans[i][c] = ids[T]
    return trans, acc


def minimize(trans, acc):
    """摩尔算法：先按“接受哪种记号”分组，再把对某个字反应不同的拆开，直到拆不动"""
    n = len(trans)
    group = [acc.get(i, -1) for i in range(n)]
    while True:
        sig = [(group[i],) + tuple(group[trans[i][c]] if c in trans[i] else None for c in ALPHA) for i in range(n)]
        names = {}
        new = [names.setdefault(s, len(names)) for s in sig]
        if len(names) == len(set(group)):
            break
        group = new
    order = {}
    for i in range(n):                                  # 让状态 0 还是开始状态
        order.setdefault(group[i], len(order))
    g = [order[group[i]] for i in range(n)]
    mt = [dict() for _ in range(len(order))]
    macc = {}
    for i in range(n):
        for c, j in trans[i].items():
            mt[g[i]][c] = g[j]
        if i in acc:
            macc[g[i]] = acc[i]
    return mt, macc


SPEC = [
    ('skip', r'[ \t\n]+'),
    ('skip', r'//[^\n]*'),
    ('NUM', r'0x[0-9a-fA-F]+|[0-9]+'),
    ('CHAR', r"'(\\[nt0\\'" + '"' + r"]|[^'\\\n])'"),
    ('STR', r'"[^"\n]*"'),
    ('NAME', r'[A-Za-z_][A-Za-z0-9_]*'),
    ('OP', r'==|!=|<=|>=|->|[-+*/%<>=(){}\[\],;:]'),
]


def build_lexer(spec):
    nfa = NFA()
    start = nfa.new()
    for k, (kind, rx) in enumerate(spec):
        a, b = nfa.build(parse_regex(rx))
        nfa.edges[start].append((None, a))
        nfa.accept[b] = k
    trans, acc = to_dfa(nfa, start)
    mt, macc = minimize(trans, acc)
    return {'spec': spec, 'nfa': len(nfa.edges), 'dfa': len(trans), 'min': len(mt), 'trans': mt, 'acc': macc}


def dfa_lex(L, src):
    """用 DFA 切记号：一直往前走，记住最后一次到达接受状态的位置（最长匹配）"""
    toks, i, line, col = [], 0, 1, 1
    while i < len(src):
        s, j, last = 0, i, None
        while j < len(src) and acls(src[j]) in L['trans'][s]:
            s = L['trans'][s][acls(src[j])]
            j += 1
            if s in L['acc']:
                last = (j, L['acc'][s])
        if last is None:
            raise LexError('第 %d 行第 %d 列：不认识的字符“%s”' % (line, col, src[i]))
        j, k = last
        kind, text = L['spec'][k][0], src[i:j]
        if kind != 'skip':
            if kind == 'NUM':
                toks.append(Token('NUM', text, int(text, 0), line, col))
            elif kind == 'CHAR':
                body = text[1:-1]
                toks.append(Token('NUM', text, ESC[body[1]] if body[0] == '\\' else ord(body), line, col))
            elif kind == 'STR':
                toks.append(Token('STR', text, text[1:-1], line, col))
            elif kind == 'NAME':
                toks.append(Token(text if text in KEYWORDS else 'NAME', text, None, line, col))
            else:
                toks.append(Token(text, text, None, line, col))
        for ch in text:
            line, col = (line + 1, 1) if ch == '\n' else (line, col + 1)
        i = j
    toks.append(Token('EOF', '', None, line, col))
    return toks


def demo():
    one = build_lexer([('A', '(a|b)*abb')])
    print('正则 (a|b)*abb：NFA %d 个状态 → DFA %d 个 → 最少 %d 个' % (one['nfa'], one['dfa'], one['min']))
    for s in range(one['min']):
        print('   状态 %d%s：a→%s  b→%s' % (s, '（接受）' if s in one['acc'] else '', one['trans'][s].get('a'), one['trans'][s].get('b')))
    L = build_lexer(SPEC)
    print('岛语的 %d 条记号规则：NFA %d 个状态 → DFA %d 个 → 最少 %d 个' % (len(SPEC), L['nfa'], L['dfa'], L['min']))
    a, b = lex(SAMPLE), dfa_lex(L, SAMPLE)
    print('手写的和自动生成的切出来一样吗？', len(a) == len(b) and all(x.same(y) for x, y in zip(a, b)), '（%d 个记号）' % len(a))
    t0 = time.perf_counter()
    for _ in range(20):
        lex(SAMPLE * 5)
    t1 = time.perf_counter()
    for _ in range(20):
        dfa_lex(L, SAMPLE * 5)
    t2 = time.perf_counter()
    print('速度（同一段程序切 20 遍）：手写 %.0f 毫秒，DFA %.0f 毫秒' % ((t1 - t0) * 1000, (t2 - t1) * 1000))


#>> 3
# ---------- 第 3 步 · 文法和推导 ----------
# 记号切好了，下一步是看出“句子”的结构。规矩写成文法：E -> E + T 读作“一个 E 可以是 E 加 T”。
def grammar(text):
    """把多行的文法读成字典：左边 → [右边的符号元组, …]。第一行的左边是开始符号；ε 写成空"""
    g, start = {}, None
    for line in text.strip().split('\n'):
        if not line.strip():
            continue
        left, right = line.split('->')
        left = left.strip()
        start = start or left
        for alt_ in right.split('|'):
            g.setdefault(left, []).append(tuple(x for x in alt_.split() if x != 'ε'))
    return {'start': start, 'rules': g}


def nonterms(G):
    return set(G['rules'])


def terms(G):
    return {s for alts in G['rules'].values() for r in alts for s in r if s not in G['rules']}


EXPR_AMBIG = grammar('''
E -> E + E | E * E | ( E ) | n
''')
EXPR = grammar('''
E -> E + T | T
T -> T * F | F
F -> ( E ) | n
''')


def count_trees(G, toks):
    """数一数：这串记号按文法有几棵不同的语法树（文法里不能有 ε，也不能有 A -> B -> A 这样的圈）"""
    toks = tuple(toks)
    memo = {}

    def cnt(sym, i, j):
        if sym not in G['rules']:
            return 1 if j == i + 1 and toks[i] == sym else 0
        key = (sym, i, j)
        if key not in memo:
            memo[key] = 0
            memo[key] = sum(seq(r, i, j) for r in G['rules'][sym])
        return memo[key]

    def seq(r, i, j):
        if not r:
            return int(i == j)
        if len(r) == 1:
            return cnt(r[0], i, j)
        if j - i < len(r):
            return 0
        return sum(cnt(r[0], i, k) * seq(r[1:], k, j) for k in range(i + 1, j - len(r) + 2))

    return cnt(G['start'], 0, len(toks))


def one_tree(G, toks):
    """找出一棵语法树：(符号, [孩子]) 或者 记号"""
    toks = tuple(toks)

    def tree(sym, i, j):
        if sym not in G['rules']:
            return sym if j == i + 1 and toks[i] == sym else None
        for r in G['rules'][sym]:
            kids = seq(r, i, j)
            if kids is not None:
                return (sym, kids)
        return None

    def seq(r, i, j):
        if len(r) == 1:
            t = tree(r[0], i, j)
            return [t] if t is not None else None
        for k in range(i + 1, j - len(r) + 2):
            a = tree(r[0], i, k)
            if a is not None:
                b = seq(r[1:], k, j)
                if b is not None:
                    return [a] + b
        return None

    return tree(G['start'], 0, len(toks))


def leftmost(t):
    """从语法树读出最左推导：每一步替换最左边那个非终结符"""
    form, steps = [t], []
    while True:
        steps.append(' '.join(x if isinstance(x, str) else x[0] for x in form))
        k = next((i for i, x in enumerate(form) if not isinstance(x, str)), None)
        if k is None:
            return steps
        form = form[:k] + form[k][1] + form[k + 1:]


def show_tree(t, pre=''):
    if isinstance(t, str):
        return [pre + t]
    lines = [pre + t[0]]
    for k in t[1]:
        lines += show_tree(k, pre + '  ')
    return lines


def generate(G, sym=None, depth=0, rnd=random):
    """按文法随手造一个句子：越深越偏向短的产生式，免得停不下来"""
    sym = sym or G['start']
    if sym not in G['rules']:
        return [sym]
    alts = G['rules'][sym]
    r = min(alts, key=lambda r: sum(s in G['rules'] for s in r)) if depth > 6 else rnd.choice(alts)
    return [w for s in r for w in generate(G, s, depth + 1, rnd)]


def demo():
    toks = '1 + 2 * 3'.split()
    sym = ['n' if t.isdigit() else t for t in toks]
    print('句子 1 + 2 * 3（数都看作 n）：')
    print('  二义的文法 E -> E + E | E * E | ( E ) | n：%d 棵语法树' % count_trees(EXPR_AMBIG, sym))
    print('  分层的文法（E、T、F 三层）：%d 棵' % count_trees(EXPR, sym))
    for k in range(1, 7):
        s = ' + '.join(['n'] * (k + 1)).split()
        print('  %d 个加号连在一起：二义文法 %d 棵，分层文法 %d 棵' % (k, count_trees(EXPR_AMBIG, s), count_trees(EXPR, s)))
    t = one_tree(EXPR, sym)
    print('分层文法的语法树：')
    print('\n'.join(show_tree(t, '    ')))
    print('最左推导：')
    print('    ' + '\n => '.join(leftmost(t)))
    rnd = random.Random(7)
    print('按文法随手造几个句子：')
    for _ in range(4):
        print('   ', ' '.join(generate(EXPR, rnd=rnd)))


#>> 4
# ---------- 第 4 步 · 自顶向下：FIRST、FOLLOW 和 LL(1) 分析表 ----------
EOFS = '$'


def first_follow(G):
    """算出每个非终结符的 FIRST 和 FOLLOW 集合，还有能不能推出空（nullable）。反复扫，直到不再变化"""
    N, rules = nonterms(G), G['rules']
    nullable = set()
    first = {A: set() for A in N}
    follow = {A: set() for A in N}
    follow[G['start']].add(EOFS)

    def first_seq(seq):
        out = set()
        for s in seq:
            if s not in N:
                out.add(s)
                return out, False
            out |= first[s]
            if s not in nullable:
                return out, False
        return out, True

    changed = True
    while changed:
        changed = False
        for A in N:
            for r in rules[A]:
                f, nul = first_seq(r)
                if not f <= first[A]:
                    first[A] |= f
                    changed = True
                if nul and A not in nullable:
                    nullable.add(A)
                    changed = True
                for k, B in enumerate(r):
                    if B in N:
                        f2, nul2 = first_seq(r[k + 1:])
                        add = f2 | (follow[A] if nul2 else set())
                        if not add <= follow[B]:
                            follow[B] |= add
                            changed = True
    return nullable, first, follow, first_seq


def ll1_table(G):
    """LL(1) 分析表：M[A][a] = 看到 A、下一个记号是 a 时用哪条产生式。一格里挤了两条就是冲突"""
    nullable, first, follow, first_seq = first_follow(G)
    M, conflicts = defaultdict(dict), []
    for A, alts in G['rules'].items():
        for r in alts:
            f, nul = first_seq(r)
            for a in sorted(f | (follow[A] if nul else set())):
                if a in M[A] and M[A][a] != r:
                    conflicts.append((A, a, M[A][a], r))
                M[A][a] = r
    return M, conflicts


def remove_left_recursion(G):
    """消除直接左递归：A -> A α | β  变成  A -> β A'，A' -> α A' | ε"""
    rules = {}
    for A, alts in G['rules'].items():
        rec = [r[1:] for r in alts if r and r[0] == A]
        non = [r for r in alts if not r or r[0] != A]
        if not rec:
            rules[A] = list(alts)
            continue
        A2 = A + "'"
        rules[A] = [r + (A2,) for r in non]
        rules[A2] = [r + (A2,) for r in rec] + [()]
    return {'start': G['start'], 'rules': rules}


def ll1_parse(G, M, toks, trace=True):
    """表驱动的 LL(1) 分析：栈里放“还要读到的东西”，栈顶是终结符就和输入比，是非终结符就查表展开"""
    stack, i, rows = [EOFS, G['start']], 0, []
    toks = list(toks) + [EOFS]
    while True:
        top, a = stack[-1], toks[i]
        row = '%-22s %-18s ' % (' '.join(reversed(stack)), ' '.join(toks[i:]))
        if top == EOFS and a == EOFS:
            rows.append(row + '接受')
            break
        if top not in G['rules']:
            if top != a:
                rows.append(row + '出错：要 %s，来的是 %s' % (top, a))
                break
            stack.pop()
            i += 1
            rows.append(row + '匹配 ' + a)
        else:
            r = M[top].get(a)
            if r is None:
                rows.append(row + '出错：%s 遇到 %s 不知道怎么办' % (top, a))
                break
            stack.pop()
            stack += list(reversed(r))
            rows.append(row + '%s -> %s' % (top, ' '.join(r) or 'ε'))
    if trace:
        print('\n'.join('    ' + r for r in rows))
    return rows[-1].endswith('接受')


def show_sets(G):
    nullable, first, follow, _ = first_follow(G)
    for A in G['rules']:
        print('    %-3s FIRST = {%s}%s   FOLLOW = {%s}' % (A, ', '.join(sorted(first[A])), '  可以为空' if A in nullable else '', ', '.join(sorted(follow[A]))))


def demo():
    M, cf = ll1_table(EXPR)
    print('分层的表达式文法有左递归：LL(1) 表里有 %d 处冲突，例如 %s 遇到 %s 时两条都能用。' % (len(cf), cf[0][0], cf[0][1]))
    G = remove_left_recursion(EXPR)
    print('消除左递归以后：')
    for A, alts in G['rules'].items():
        print('    %s -> %s' % (A, ' | '.join(' '.join(r) or 'ε' for r in alts)))
    show_sets(G)
    M, cf = ll1_table(G)
    print('冲突：%d 处。LL(1) 分析表：' % len(cf))
    cols = sorted(terms(G)) + [EOFS]
    print('    %-4s' % '' + ''.join('%-14s' % c for c in cols))
    for A in G['rules']:
        print('    %-4s' % A + ''.join('%-14s' % (' '.join(M[A][c]) or 'ε' if c in M[A] else '') for c in cols))
    print('分析 n + n * n：')
    ll1_parse(G, M, 'n + n * n'.split())
    print('分析 n + * n：')
    ll1_parse(G, M, 'n + * n'.split())


#>> 5
# ---------- 第 5 步 · 自底向上：LR 分析表 ----------
# 自底向上：先把记号一个个“移进”栈里，栈顶凑成某条产生式的右边，就“归约”成左边。
def augment(G):
    S2 = G['start'] + "'"
    rules = {S2: [(G['start'],)]}
    rules.update(G['rules'])
    return {'start': S2, 'rules': rules}


def closure0(G, items):
    """LR(0) 项目 (A, 右边, 点的位置) 的闭包：点后面是非终结符 B，就把 B 的所有产生式加进来（点在最前）"""
    out, todo = set(items), list(items)
    while todo:
        A, r, d = todo.pop()
        if d < len(r) and r[d] in G['rules']:
            for r2 in G['rules'][r[d]]:
                it = (r[d], r2, 0)
                if it not in out:
                    out.add(it)
                    todo.append(it)
    return frozenset(out)


def goto0(G, I, X):
    return closure0(G, [(A, r, d + 1) for A, r, d in I if d < len(r) and r[d] == X])


def lr0_states(G):
    G = augment(G)
    syms = sorted(nonterms(G) | terms(G))
    s0 = closure0(G, [(G['start'], G['rules'][G['start']][0], 0)])
    states, edges, todo = [s0], {}, [s0]
    while todo:
        I = todo.pop(0)
        for X in syms:
            J = goto0(G, I, X)
            if J:
                if J not in states:
                    states.append(J)
                    todo.append(J)
                edges[(states.index(I), X)] = states.index(J)
    return G, states, edges


def slr_table(G0):
    """SLR(1)：A -> α· 只在下一个记号属于 FOLLOW(A) 时归约"""
    G, states, edges = lr0_states(G0)
    follow = first_follow(G)[2]
    action, gotos, conflicts = defaultdict(dict), defaultdict(dict), []

    def put(i, a, act):
        if a in action[i] and action[i][a] != act:
            conflicts.append((i, a, action[i][a], act))
        else:
            action[i][a] = act

    for (i, X), j in edges.items():
        if X in G['rules']:
            gotos[i][X] = j
        else:
            put(i, X, ('s', j))
    for i, I in enumerate(states):
        for A, r, d in sorted(I):
            if d == len(r):
                if A == G['start']:
                    put(i, EOFS, ('acc',))
                else:
                    for a in sorted(follow[A]):
                        put(i, a, ('r', A, r))
    return {'G': G, 'n': len(states), 'action': action, 'goto': gotos, 'conflicts': conflicts}


def closure1(G, items, first_seq):
    """LR(1) 项目多带一个“向前看”的记号：(A, 右边, 点, a)"""
    out, todo = set(items), list(items)
    while todo:
        A, r, d, a = todo.pop()
        if d < len(r) and r[d] in G['rules']:
            f, nul = first_seq(r[d + 1:])
            look = f | ({a} if nul else set())
            for r2 in G['rules'][r[d]]:
                for b in look:
                    it = (r[d], r2, 0, b)
                    if it not in out:
                        out.add(it)
                        todo.append(it)
    return frozenset(out)


def lr1_table(G0, merge=False):
    """规范 LR(1)；merge=True 时把“核心”（去掉向前看以后）相同的状态合并，就是 LALR(1)"""
    G = augment(G0)
    first_seq = first_follow(G)[3]
    syms = sorted(nonterms(G) | terms(G))
    s0 = closure1(G, [(G['start'], G['rules'][G['start']][0], 0, EOFS)], first_seq)
    states, edges, todo = [s0], {}, [s0]
    while todo:
        I = todo.pop(0)
        for X in syms:
            J = closure1(G, [(A, r, d + 1, a) for A, r, d, a in I if d < len(r) and r[d] == X], first_seq)
            if J:
                if J not in states:
                    states.append(J)
                    todo.append(J)
                edges[(states.index(I), X)] = states.index(J)
    if merge:
        core = lambda I: frozenset((A, r, d) for A, r, d, a in I)
        cores = []
        for I in states:
            if core(I) not in cores:
                cores.append(core(I))
        rep = [cores.index(core(I)) for I in states]
        merged = [set() for _ in cores]
        for k, I in enumerate(states):
            merged[rep[k]] |= I
        edges = {(rep[i], X): rep[j] for (i, X), j in edges.items()}
        states = [frozenset(s) for s in merged]
    action, gotos, conflicts = defaultdict(dict), defaultdict(dict), []

    def put(i, a, act):
        if a in action[i] and action[i][a] != act:
            conflicts.append((i, a, action[i][a], act))
        else:
            action[i][a] = act

    for (i, X), j in edges.items():
        if X in G['rules']:
            gotos[i][X] = j
        else:
            put(i, X, ('s', j))
    for i, I in enumerate(states):
        for A, r, d, a in sorted(I):
            if d == len(r):
                put(i, a, ('acc',) if A == G['start'] else ('r', A, r))
    return {'G': G, 'n': len(states), 'action': action, 'goto': gotos, 'conflicts': conflicts}


def lr_parse(T, toks, values=None, act=None, trace=True):
    """LR 分析：状态栈 + 值栈。归约时调 act(产生式, 右边的值) 算出左边的值（第 10 步细讲）"""
    toks = list(toks) + [EOFS]
    values = list(values or toks[:-1]) + [None]
    st, vals, i, rows = [0], [], 0, []
    while True:
        a = toks[i]
        x = T['action'][st[-1]].get(a)
        row = '%-26s %-16s ' % (' '.join(map(str, st)), ' '.join(toks[i:]))
        if x is None:
            rows.append(row + '出错')
            break
        if x[0] == 's':
            st.append(x[1])
            vals.append(values[i])
            i += 1
            rows.append(row + '移进 %s，到状态 %d' % (a, x[1]))
        elif x[0] == 'r':
            A, r = x[1], x[2]
            args = vals[len(vals) - len(r):] if r else []
            del st[len(st) - len(r):]
            del vals[len(vals) - len(r):]
            vals.append(act((A, r), args) if act else None)
            st.append(T['goto'][st[-1]][A])
            rows.append(row + '归约 %s -> %s' % (A, ' '.join(r)))
        else:
            rows.append(row + '接受')
            break
    if trace:
        print('\n'.join('    ' + r for r in rows))
    return vals[-1] if rows[-1].endswith('接受') else None


LVAL = grammar('''
S -> L = R | R
L -> * R | id
R -> L
''')


def calc_act(prod, a):
    """算式文法每条产生式归约时怎样算值"""
    A, r = prod
    if len(r) == 3 and r[1] in '+*':
        return a[0] + a[2] if r[1] == '+' else a[0] * a[2]
    if len(r) == 3:
        return a[1]
    return a[0]


def demo():
    T = slr_table(EXPR)
    print('分层表达式文法：LR(0) 项目集 %d 个，SLR 冲突 %d 处' % (T['n'], len(T['conflicts'])))
    toks, vals = 'n + n * n'.split(), [2, '+', 3, '*', 4]
    print('分析 2 + 3 * 4（记号是 n + n * n），归约的同时算值：')
    v = lr_parse(T, toks, vals, calc_act)
    print('    算出来：', v)
    T2 = slr_table(EXPR_AMBIG)
    WORD = {'s': '移进', 'r': '归约'}
    c = T2['conflicts'][0]
    print('二义的文法 E -> E + E | E * E：SLR 冲突 %d 处，例如状态 %d 看到 %s：%s还是%s？' % (len(T2['conflicts']), c[0], c[1], WORD[c[2][0]], WORD[c[3][0]]))
    for name, G in [('S -> L = R | R（左值文法）', LVAL)]:
        s, c1, c2 = slr_table(G), lr1_table(G), lr1_table(G, merge=True)
        print('%s：' % name)
        print('    SLR   状态 %2d 个，冲突 %d 处' % (s['n'], len(s['conflicts'])), '（看到 = 时：%s还是%s）' % (WORD[s['conflicts'][0][2][0]], WORD[s['conflicts'][0][3][0]]) if s['conflicts'] else '')
        print('    LR(1) 状态 %2d 个，冲突 %d 处' % (c1['n'], len(c1['conflicts'])))
        print('    LALR  状态 %2d 个，冲突 %d 处' % (c2['n'], len(c2['conflicts'])))
    E1, E2 = lr1_table(EXPR), lr1_table(EXPR, merge=True)
    print('分层表达式文法：LR(1) %d 个状态，LALR %d 个（和 LR(0) 一样多）' % (E1['n'], E2['n']))


#>> 6
# ---------- 第 6 步 · 抽象语法树：岛语的完整分析器 ----------
# 前几步用的是小文法。现在给整个岛语写分析器：语句用递归下降，表达式用“运算符优先级爬山”。
# 结果是一棵抽象语法树（AST）：去掉括号、分号这些只为了好读的东西，只留下意思。
class Node:
    def __init__(self, kind, line=0, **kw):
        self.kind, self.line = kind, line
        self.__dict__.update(kw)

    def fields(self):
        return {k: v for k, v in self.__dict__.items() if k not in ('kind', 'line') and not k.startswith('_')}

    def __repr__(self):
        return '%s(%s)' % (self.kind, ', '.join('%s=%r' % kv for kv in self.fields().items()))


class ParseError(Exception):
    pass


# 二元运算符的优先级：数越大越先算。比较运算不许连写（a < b < c 是错的）
BINOP = {'or': 1, 'and': 2, '==': 4, '!=': 4, '<': 4, '<=': 4, '>': 4, '>=': 4, '+': 5, '-': 5, '*': 6, '/': 6, '%': 6}
CMP = {'==', '!=', '<', '<=', '>', '>='}


class Parser:
    def __init__(self, src):
        self.toks = lex(src) if isinstance(src, str) else src
        self.i = 0
        self.errors = []

    def peek(self, k=0):
        return self.toks[min(self.i + k, len(self.toks) - 1)]

    def at(self, *kinds):
        return self.peek().kind in kinds

    def eat(self, kind, what=None):
        t = self.peek()
        if t.kind != kind:
            raise ParseError('第 %d 行第 %d 列：这里应该是 %s，却看到了“%s”' % (t.line, t.col, what or '“%s”' % kind, t.text or '文件末尾'))
        self.i += 1
        return t

    def sync(self):
        """出错以后跳到一个“安全”的地方接着读（恐慌模式）：分号后面，或者下一个语句的开头"""
        while not self.at('EOF'):
            if self.at(';'):
                self.i += 1
                return
            if self.at('}', 'fn', 'var', 'if', 'while', 'return'):
                return
            self.i += 1

    # ---- 类型：int  bool  [int; 10]  [int]  fn(int, int) -> int ----
    def type_(self):
        if self.at('int', 'bool'):
            return self.eat(self.peek().kind).kind
        if self.at('['):
            self.eat('[')
            self.eat('int')
            if self.at(';'):
                self.eat(';')
                n = self.eat('NUM', '数组的长度').value
                self.eat(']')
                return ('arr', n)
            self.eat(']')
            return ('ref',)
        if self.at('fn'):
            self.eat('fn')
            self.eat('(')
            ps = []
            while not self.at(')'):
                ps.append(self.type_())
                if not self.at(')'):
                    self.eat(',')
            self.eat(')')
            ret = 'void'
            if self.at('->'):
                self.eat('->')
                ret = self.type_()
            return ('fn', tuple(ps), ret)
        t = self.peek()
        raise ParseError('第 %d 行第 %d 列：这里应该是一个类型（int、bool、[int; 长度]……）' % (t.line, t.col))

    # ---- 程序和声明 ----
    def program(self):
        decls = []
        while not self.at('EOF'):
            try:
                if self.at('fn'):
                    decls.append(self.fndecl())
                elif self.at('var'):
                    decls.append(self.vardecl())
                else:
                    t = self.peek()
                    raise ParseError('第 %d 行第 %d 列：最外面只能写 fn 或 var，却看到了“%s”' % (t.line, t.col, t.text))
            except ParseError as e:
                self.errors.append(str(e))
                self.i += 1
                self.sync()
        return Node('Program', 1, decls=decls)

    def fndecl(self):
        t = self.eat('fn')
        name = self.eat('NAME', '函数名').text
        self.eat('(')
        params = []
        while not self.at(')'):
            pn = self.eat('NAME', '参数名').text
            pt = None
            if self.at(':'):
                self.eat(':')
                pt = self.type_()
            params.append((pn, pt))
            if not self.at(')'):
                self.eat(',', '逗号或者右括号')
        self.eat(')')
        ret = None
        if self.at('->'):
            self.eat('->')
            ret = self.type_()
        return Node('Fn', t.line, name=name, params=params, ret=ret, body=self.block())

    def vardecl(self):
        t = self.eat('var')
        name = self.eat('NAME', '变量名').text
        ty = init = None
        if self.at(':'):
            self.eat(':')
            ty = self.type_()
        if self.at('='):
            self.eat('=')
            init = self.expr()
        self.eat(';', '分号')
        return Node('Var', t.line, name=name, type=ty, init=init)

    # ---- 语句 ----
    def block(self):
        t = self.eat('{', '“{”')
        stmts = []
        while not self.at('}', 'EOF'):
            try:
                stmts.append(self.stmt())
            except ParseError as e:
                self.errors.append(str(e))
                self.sync()
        self.eat('}', '“}”')
        return Node('Block', t.line, stmts=stmts)

    def stmt(self):
        t = self.peek()
        if t.kind == 'var':
            return self.vardecl()
        if t.kind == 'fn':
            return self.fndecl()
        if t.kind == '{':
            return self.block()
        if t.kind == 'if':
            self.eat('if')
            cond = self.expr()
            then = self.block()
            els = None
            if self.at('else'):
                self.eat('else')
                els = self.stmt() if self.at('if') else self.block()
            return Node('If', t.line, cond=cond, then=then, els=els)
        if t.kind == 'while':
            self.eat('while')
            cond = self.expr()
            return Node('While', t.line, cond=cond, body=self.block())
        if t.kind == 'return':
            self.eat('return')
            v = None if self.at(';') else self.expr()
            self.eat(';', '分号')
            return Node('Return', t.line, value=v)
        if t.kind in ('break', 'continue'):
            self.eat(t.kind)
            self.eat(';', '分号')
            return Node(t.kind.capitalize(), t.line)
        e = self.expr()
        if self.at('='):
            self.eat('=')
            if e.kind not in ('Name', 'Index'):
                raise ParseError('第 %d 行：等号左边只能是变量或者数组的一格' % t.line)
            v = self.expr()
            self.eat(';', '分号')
            return Node('Assign', t.line, target=e, value=v)
        self.eat(';', '分号')
        return Node('ExprStmt', t.line, expr=e)

    # ---- 表达式：优先级爬山 ----
    def expr(self, minp=1):
        left = self.unary()
        while self.peek().kind in BINOP and BINOP[self.peek().kind] >= minp:
            op = self.peek()
            p = BINOP[op.kind]
            self.i += 1
            right = self.expr(p + 1)                 # 右边只吃优先级更高的：所以是左结合
            if op.kind in CMP and left.kind == 'Bin' and left.op in CMP:
                raise ParseError('第 %d 行：比较不能连着写（a < b < c 要写成 a < b and b < c）' % op.line)
            left = Node('Bin', op.line, op=op.kind, l=left, r=right)
        return left

    def unary(self):
        t = self.peek()
        if t.kind == 'not':
            self.i += 1
            return Node('Un', t.line, op='not', e=self.expr(3))
        if t.kind == '-':
            self.i += 1
            return Node('Un', t.line, op='-', e=self.unary())
        return self.postfix()

    def postfix(self):
        e = self.primary()
        while self.at('(', '['):
            t = self.peek()
            if t.kind == '(':
                self.eat('(')
                args = []
                while not self.at(')'):
                    args.append(self.expr())
                    if not self.at(')'):
                        self.eat(',', '逗号或者右括号')
                self.eat(')')
                e = Node('Call', t.line, fn=e, args=args)
            else:
                self.eat('[')
                idx = self.expr()
                self.eat(']')
                e = Node('Index', t.line, arr=e, idx=idx)
        return e

    def primary(self):
        t = self.peek()
        if t.kind == 'NUM':
            self.i += 1
            return Node('Num', t.line, value=t.value)
        if t.kind == 'STR':
            self.i += 1
            return Node('Str', t.line, value=t.value)
        if t.kind in ('true', 'false'):
            self.i += 1
            return Node('Bool', t.line, value=t.kind == 'true')
        if t.kind == 'NAME':
            self.i += 1
            return Node('Name', t.line, id=t.text)
        if t.kind == '(':
            self.eat('(')
            e = self.expr()
            self.eat(')', '右括号')
            return e
        raise ParseError('第 %d 行第 %d 列：这里应该是一个值（数、名字、括号……），却看到了“%s”' % (t.line, t.col, t.text or '文件末尾'))


def parse(src):
    p = Parser(src)
    tree = p.program()
    if p.errors:
        raise ParseError('\n'.join(p.errors))
    return tree


def type_str(t):
    if t is None:
        return '?'
    if isinstance(t, str):
        return t
    if t[0] == 'arr':
        return '[int; %d]' % t[1]
    if t[0] == 'ref':
        return '[int]'
    if t[0] == 'fn':
        return 'fn(%s) -> %s' % (', '.join(type_str(x) for x in t[1]), type_str(t[2]))
    return str(t)


def unparse(n, ind=0):
    """把语法树写回源代码：括号只在需要的地方加"""
    sp = '    ' * ind
    k = n.kind
    if k == 'Program':
        return '\n'.join(unparse(d) for d in n.decls)
    if k == 'Fn':
        ps = ', '.join(p + (': ' + type_str(t) if t else '') for p, t in n.params)
        return '%sfn %s(%s)%s %s' % (sp, n.name, ps, ' -> ' + type_str(n.ret) if n.ret else '', unparse(n.body, ind).lstrip())
    if k == 'Var':
        return '%svar %s%s%s;' % (sp, n.name, ': ' + type_str(n.type) if n.type else '', ' = ' + ex(n.init) if n.init else '')
    if k == 'Block':
        return sp + '{\n' + ''.join(unparse(s, ind + 1) + '\n' for s in n.stmts) + sp + '}'
    if k == 'If':
        s = '%sif %s %s' % (sp, ex(n.cond), unparse(n.then, ind).lstrip())
        if n.els:
            s += ' else ' + unparse(n.els, ind).lstrip()
        return s
    if k == 'While':
        return '%swhile %s %s' % (sp, ex(n.cond), unparse(n.body, ind).lstrip())
    if k == 'Return':
        return sp + 'return' + (' ' + ex(n.value) if n.value else '') + ';'
    if k in ('Break', 'Continue'):
        return sp + k.lower() + ';'
    if k == 'Assign':
        return '%s%s = %s;' % (sp, ex(n.target), ex(n.value))
    if k == 'ExprStmt':
        return sp + ex(n.expr) + ';'
    return sp + ex(n)


def ex(n, ctx=0):
    k = n.kind
    if k == 'Num':
        return str(n.value)
    if k == 'Str':
        return '"%s"' % n.value
    if k == 'Bool':
        return 'true' if n.value else 'false'
    if k == 'Name':
        return n.id
    if k == 'Call':
        return '%s(%s)' % (ex(n.fn, 9), ', '.join(ex(a) for a in n.args))
    if k == 'Index':
        return '%s[%s]' % (ex(n.arr, 9), ex(n.idx))
    if k == 'Un':
        p = 3 if n.op == 'not' else 7
        s = (n.op + ' ' if n.op == 'not' else '-') + ex(n.e, p)
        return '(%s)' % s if p < ctx else s
    p = BINOP[n.op]
    s = '%s %s %s' % (ex(n.l, p), n.op, ex(n.r, p + 1))
    return '(%s)' % s if p < ctx else s


def show_ast(n, pre='', name=''):
    """把语法树画成缩进的样子"""
    lab = (name + ': ') if name else ''
    if not isinstance(n, Node):
        return [pre + lab + repr(n)]
    simple = {k: v for k, v in n.fields().items() if not isinstance(v, (Node, list)) or (isinstance(v, list) and v and not isinstance(v[0], Node))}
    head = pre + lab + n.kind + ('  ' + ' '.join('%s=%s' % (k, type_str(v) if k in ('type', 'ret') else v) for k, v in simple.items() if v is not None) if simple else '')
    lines = [head]
    for k, v in n.fields().items():
        if isinstance(v, Node):
            lines += show_ast(v, pre + '  ', k)
        elif isinstance(v, list) and v and isinstance(v[0], Node):
            for x in v:
                lines += show_ast(x, pre + '  ')
    return lines


def same_tree(a, b):
    if isinstance(a, Node) and isinstance(b, Node):
        return a.kind == b.kind and a.fields().keys() == b.fields().keys() and all(same_tree(a.fields()[k], b.fields()[k]) for k in a.fields())
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same_tree(x, y) for x, y in zip(a, b))
    return a == b


BROKEN = '''fn main() {
    var x = 3 +;
    print(x)
    while x < 10 { x = x + 1; }
    if x == 10 { puts("ok"); } else puts("no");
}
'''


def demo():
    tree = parse(SAMPLE)
    print('SAMPLE 的抽象语法树（只画 fib 函数）：')
    print('\n'.join(show_ast(tree.decls[0], '    ')))
    print('把树写回源代码：')
    back = unparse(tree)
    print(back)
    print('写回去再读一遍，树一模一样吗？', same_tree(parse(back), tree))
    for s in ['1 + 2 * 3', '(1 + 2) * 3', '1 - 2 - 3', '1 - (2 - 3)', 'not a and b or c', '-x * -(y + 1)']:
        e = Parser(s).expr()
        print('    %-18s → %s' % (s, ex(e)))
    p = Parser(BROKEN)
    p.program()
    print('一个有三处错的程序，分析器一次报出 %d 处：' % len(p.errors))
    for e in p.errors:
        print('   ', e)


#>> 7
# ---------- 第 7 步 · 符号表：每个名字是谁 ----------
# 语法树里的 fib、n、i 还只是几个字母。这一步给每个名字找到它的“户口”：在哪儿声明的、是什么东西。
class CompileError(Exception):
    pass


# 从这一步起，语法树的结点上会挂“查出来的东西”（户口 sym、类型 ty……）。比较和画树时不算它们
SEMANTIC = {'sym', 'ty', 'syms', 'free', 'nslots'}
Node.fields = lambda self: {k: v for k, v in self.__dict__.items() if k not in ('kind', 'line') and k not in SEMANTIC and not k.startswith('_')}


class Sym:
    """一个名字的户口：名字、种类（global 全局变量 / local 局部变量 / param 参数 / fn 函数 / builtin 自带函数）、声明的行号"""
    def __init__(self, name, kind, line, owner=None):
        self.name, self.kind, self.line, self.owner = name, kind, line, owner
        self.ty = None          # 类型（第 8、9 步填）
        self.slot = None        # 局部变量在函数里的第几格（第 13、16 步用）
        self.captured = False   # 被里面的函数用到了（闭包，第 12 步）

    def __repr__(self):
        return '%s(%s)' % (self.name, self.kind)


BUILTIN_TYPES = {
    'print': ('fn', ('int',), 'void'),       # 打印一个数和一个空格
    'putc': ('fn', ('int',), 'void'),        # 打印一个字
    'puts': ('fn', ('str',), 'void'),        # 打印一串字和换行
    'peek': ('fn', ('int',), 'int'),         # 读内存（第 27 步读键盘用）
    'poke': ('fn', ('int', 'int'), 'void'),  # 写内存（第 27 步写屏幕用）
    'new': ('fn', ('int',), ('ref',)),       # 在堆上要一个数组（第 18 步）
}


class Resolver:
    def __init__(self):
        self.scopes = []        # 一摞作用域，每层是 {名字: Sym}
        self.fns = []           # 正在处理的函数（一摞，因为函数里可以再定义函数）
        self.loops = 0
        self.errors = []
        self.table = []         # (深度, Sym) 按声明的先后，打印用

    def err(self, line, msg):
        self.errors.append('第 %d 行：%s' % (line, msg))

    def declare(self, name, kind, line, node=None):
        top = self.scopes[-1]
        if name in top:
            self.err(line, '“%s”在这一层已经声明过了（第 %d 行）' % (name, top[name].line))
        owner = self.fns[-1] if self.fns else None
        s = Sym(name, kind, line, owner)
        s.node = node
        if owner is not None and kind in ('local', 'param'):
            s.slot = owner.nslots
            owner.nslots += 1
            owner.syms.append(s)
        top[name] = s
        self.table.append((len(self.scopes) - 1, s))
        return s

    def lookup(self, name, line):
        for sc in reversed(self.scopes):
            if name in sc:
                s = sc[name]
                cur = self.fns[-1] if self.fns else None
                if s.kind in ('local', 'param') and s.owner is not cur:
                    s.captured = True                       # 用到了外面那个函数的变量
                    for f in self.fns[self.fns.index(s.owner) + 1:]:
                        if s not in f.free:
                            f.free.append(s)
                return s
        self.err(line, '“%s”没有声明过' % name)
        return None

    def resolve(self, prog):
        self.scopes.append({})
        for name, ty in BUILTIN_TYPES.items():
            s = self.declare(name, 'builtin', 0)
            s.ty = ty
        self.scopes.append({})
        for d in prog.decls:                    # 先登记所有全局的名字：函数可以先用后写
            d.sym = self.declare(d.name, 'fn' if d.kind == 'Fn' else 'global', d.line, d)
        for d in prog.decls:
            if d.kind == 'Fn':
                self.fn(d, predeclared=True)
            elif d.init:
                self.expr(d.init)
        return prog

    def fn(self, f, predeclared=False):
        if not predeclared:
            f.sym = self.declare(f.name, 'fn', f.line, f)
        f.nslots, f.syms, f.free = 0, [], []
        self.fns.append(f)
        self.scopes.append({})
        saved, self.loops = self.loops, 0
        for p, t in f.params:
            self.declare(p, 'param', f.line)
        self.block(f.body, new_scope=False)
        self.loops = saved
        self.scopes.pop()
        self.fns.pop()

    def block(self, b, new_scope=True):
        if new_scope:
            self.scopes.append({})
        for s in b.stmts:
            self.stmt(s)
        if new_scope:
            self.scopes.pop()

    def stmt(self, s):
        k = s.kind
        if k == 'Var':
            if s.init:
                self.expr(s.init)                 # 先看初值，再登记：var x = x; 右边是外面那个 x
            s.sym = self.declare(s.name, 'local', s.line, s)
        elif k == 'Fn':
            self.fn(s)
        elif k == 'Block':
            self.block(s)
        elif k == 'If':
            self.expr(s.cond)
            self.block(s.then)
            if s.els:
                self.stmt(s.els)
        elif k == 'While':
            self.expr(s.cond)
            self.loops += 1
            self.block(s.body)
            self.loops -= 1
        elif k == 'Return':
            if s.value:
                self.expr(s.value)
        elif k in ('Break', 'Continue'):
            if not self.loops:
                self.err(s.line, '%s 只能写在 while 里面' % k.lower())
        elif k == 'Assign':
            self.expr(s.target)
            if s.target.kind == 'Name' and s.target.sym and s.target.sym.kind in ('fn', 'builtin'):
                self.err(s.line, '“%s”是函数，不能给它赋值' % s.target.id)
            self.expr(s.value)
        elif k == 'ExprStmt':
            self.expr(s.expr)

    def expr(self, e):
        k = e.kind
        if k == 'Name':
            e.sym = self.lookup(e.id, e.line)
        elif k == 'Bin':
            self.expr(e.l)
            self.expr(e.r)
        elif k == 'Un':
            self.expr(e.e)
        elif k == 'Call':
            self.expr(e.fn)
            for a in e.args:
                self.expr(a)
        elif k == 'Index':
            self.expr(e.arr)
            self.expr(e.idx)


def resolve(prog):
    r = Resolver()
    r.resolve(prog)
    return r


SCOPES = '''var count = 0;
fn add(n: int) {
    var old = count;
    count = old + n;
}
fn main() {
    var i = 1;
    while i <= 3 {
        var i2 = i * i;
        add(i2);
        i = i + 1;
    }
    {
        var i = 100;      // 里面这个 i 挡住了外面的 i
        print(i);
    }
    print(count);
}
'''

BAD_NAMES = '''fn main() {
    var a = 1;
    var a = 2;
    print(b);
    print = 3;
    break;
}
'''


def show_table(r):
    for depth, s in r.table:
        if s.kind == 'builtin':
            continue
        where = '全局' if s.owner is None else '函数 %s 的第 %d 格' % (s.owner.name, s.slot) if s.slot is not None else '函数 %s 里' % s.owner.name
        print('    %s%-6s %-7s 第 %d 行声明  %s' % ('  ' * (depth - 1), s.name, s.kind, s.line, where))


def demo():
    r = resolve(parse(SCOPES))
    print('一个有好几层作用域的程序，符号表（缩进 = 第几层作用域）：')
    show_table(r)
    print('错误：', r.errors or '没有')
    prog = parse(SCOPES)
    r = resolve(prog)
    names = []

    def walk(n):
        if isinstance(n, Node):
            if n.kind == 'Name':
                names.append('%s@%d→%s' % (n.id, n.line, n.sym.kind if n.sym.owner is None else n.sym.owner.name + '#' + str(n.sym.slot)))
            for v in n.fields().values():
                walk(v)
        elif isinstance(n, list):
            for x in n:
                walk(x)
    walk(prog)
    print('每个名字用的是哪个户口：', ' '.join(names))
    r = resolve(parse(BAD_NAMES))
    print('一个名字用错的程序：')
    for e in r.errors:
        print('   ', e)


#>> 8
# ---------- 第 8 步 · 类型检查 ----------
# 每个值都有类型：int 是整数，bool 是真假，str 是字符串，[int; 10] 是十个整数的数组，fn(int) -> int 是函数。
# 类型检查器给每个表达式算出类型，看有没有“把真假当整数加”这样的错。
def compat(want, got):
    """want 那儿能不能放一个 got：一样就行；要数组引用 [int] 时，[int; N] 也行"""
    if want == got:
        return True
    if isinstance(want, tuple) and isinstance(got, tuple) and want[0] in ('ref', 'arr') and got[0] in ('ref', 'arr'):
        return want[0] == 'ref' or got[0] == 'arr'
    return False


def always_returns(s):
    """这段语句是不是不管走哪条路都会 return（保守的判断：while 算不会）"""
    if s is None:
        return False
    if s.kind == 'Return':
        return True
    if s.kind == 'Block':
        return any(always_returns(x) for x in s.stmts)
    if s.kind == 'If':
        return always_returns(s.then) and always_returns(s.els)
    return False


class Checker:
    def __init__(self):
        self.errors = []
        self.ret = []

    def err(self, line, msg):
        self.errors.append('第 %d 行：%s' % (line, msg))

    def check(self, prog):
        for d in prog.decls:
            if d.kind == 'Fn':
                self.sig(d)
        for d in prog.decls:
            if d.kind == 'Fn':
                self.fn(d)
            else:
                self.var(d)
        return self

    def sig(self, f):
        ps = []
        for p, t in f.params:
            if t is None:
                self.err(f.line, '参数 %s 没写类型（第 9 步的类型推断会帮你补上）' % p)
                t = 'int'
            ps.append(t)
        f.sym.ty = ('fn', tuple(ps), f.ret or 'void')

    def fn(self, f):
        if f.sym.ty is None:
            self.sig(f)
        for i, s in enumerate(f.syms[:len(f.params)]):
            s.ty = f.sym.ty[1][i]
        self.ret.append(f.sym.ty[2])
        self.block(f.body)
        if f.sym.ty[2] != 'void' and not always_returns(f.body):
            self.err(f.line, '函数 %s 要交回 %s，可是有的路走到末尾也没有 return' % (f.name, type_str(f.sym.ty[2])))
        self.ret.pop()

    def var(self, v):
        t = None
        if v.init:
            t = self.expr(v.init)
        if v.type:
            if t and not compat(v.type, t):
                self.err(v.line, '变量 %s 是 %s，不能用 %s 当初值' % (v.name, type_str(v.type), type_str(t)))
            t = v.type
        if t is None:
            self.err(v.line, '变量 %s 要么写类型，要么给初值' % v.name)
            t = 'int'
        if t == 'void':
            self.err(v.line, '变量 %s 的初值没有值（那个函数什么也不交回）' % v.name)
        v.sym.ty = t

    def block(self, b):
        for s in b.stmts:
            self.stmt(s)

    def stmt(self, s):
        k = s.kind
        if k == 'Var':
            self.var(s)
        elif k == 'Fn':
            self.sig(s)
            self.fn(s)
        elif k == 'Block':
            self.block(s)
        elif k in ('If', 'While'):
            t = self.expr(s.cond)
            if t != 'bool':
                self.err(s.line, '%s 后面的条件要是 bool，这里是 %s' % (k.lower(), type_str(t)))
            self.block(s.then if k == 'If' else s.body)
            if k == 'If' and s.els:
                self.stmt(s.els)
        elif k == 'Return':
            want = self.ret[-1]
            got = self.expr(s.value) if s.value else 'void'
            if not compat(want, got):
                self.err(s.line, '这个函数要交回 %s，这里交回的是 %s' % (type_str(want), type_str(got)))
        elif k == 'Assign':
            want, got = self.expr(s.target), self.expr(s.value)
            if isinstance(want, tuple) and want[0] == 'arr':
                self.err(s.line, '整个数组不能直接赋值，要一格一格地写')
            elif not compat(want, got):
                self.err(s.line, '%s 是 %s，不能把 %s 赋给它' % (ex(s.target), type_str(want), type_str(got)))
        elif k == 'ExprStmt':
            self.expr(s.expr)

    def expr(self, e):
        e.ty = self.expr_(e)
        return e.ty

    def expr_(self, e):
        k = e.kind
        if k == 'Num':
            return 'int'
        if k == 'Bool':
            return 'bool'
        if k == 'Str':
            return 'str'
        if k == 'Name':
            return e.sym.ty if e.sym and e.sym.ty else 'int'
        if k == 'Un':
            t = self.expr(e.e)
            want = 'bool' if e.op == 'not' else 'int'
            if t != want:
                self.err(e.line, '“%s”要的是 %s，这里是 %s' % (e.op, want, type_str(t)))
            return want
        if k == 'Bin':
            a, b = self.expr(e.l), self.expr(e.r)
            if e.op in ('and', 'or'):
                if a != 'bool' or b != 'bool':
                    self.err(e.line, '“%s”两边都要是 bool，这里是 %s 和 %s' % (e.op, type_str(a), type_str(b)))
                return 'bool'
            if e.op in ('==', '!='):
                if a != b or a not in ('int', 'bool'):
                    self.err(e.line, '“%s”两边要是同样的 int 或 bool，这里是 %s 和 %s' % (e.op, type_str(a), type_str(b)))
                return 'bool'
            if a != 'int' or b != 'int':
                self.err(e.line, '“%s”两边都要是 int，这里是 %s 和 %s' % (e.op, type_str(a), type_str(b)))
            return 'bool' if e.op in CMP else 'int'
        if k == 'Index':
            a, i = self.expr(e.arr), self.expr(e.idx)
            if not (isinstance(a, tuple) and a[0] in ('arr', 'ref')):
                self.err(e.line, '%s 不是数组，不能用 [ ]' % ex(e.arr))
            if i != 'int':
                self.err(e.line, '数组的下标要是 int')
            return 'int'
        if k == 'Call':
            f = self.expr(e.fn)
            args = [self.expr(a) for a in e.args]
            if not (isinstance(f, tuple) and f[0] == 'fn'):
                self.err(e.line, '%s 不是函数，不能调用' % ex(e.fn))
                return 'int'
            if len(args) != len(f[1]):
                self.err(e.line, '%s 要 %d 个参数，这里给了 %d 个' % (ex(e.fn), len(f[1]), len(args)))
            for i, (w, g) in enumerate(zip(f[1], args)):
                if not compat(w, g):
                    self.err(e.line, '%s 的第 %d 个参数要 %s，这里是 %s' % (ex(e.fn), i + 1, type_str(w), type_str(g)))
            return f[2]
        return 'int'


BAD_TYPES = '''fn half(n: int) -> int {
    if n > 0 { return n / 2; }
}
fn main() {
    var ok: bool = 3;
    var x = 1 + true;
    if x { print(x); }
    print(half(1, 2));
    var s = "hi" * 2;
    var a: [int; 4];
    a[1] = 5;
    a = 7;
}
'''


def demo():
    prog = parse(SAMPLE)
    resolve(prog)
    c = Checker().check(prog)
    print('SAMPLE 通过类型检查了吗？', '是' if not c.errors else c.errors)
    for d in prog.decls:
        print('    %s : %s' % (d.name, type_str(d.sym.ty)))
    ret = prog.decls[0].body.stmts[1].value
    print('fib 里 return 后面那个算式的类型：%s；它左边那个调用的类型：%s' % (ret.ty, ret.l.ty))
    prog = parse(BAD_TYPES)
    r = resolve(prog)
    c = Checker().check(prog)
    print('一个类型写错了好多处的程序，报出 %d 处：' % len(c.errors))
    for e in c.errors:
        print('   ', e)


#>> 9
# ---------- 第 9 步 · 类型推断 ----------
# 不写类型行不行？让编译器自己“猜”：先给不知道的类型一个代号（a、b、c……），
# 一边看程序一边记下“这两个类型得一样”，再像解方程一样把代号解出来（合一）。
class TVar:
    n = 0

    def __init__(self):
        TVar.n += 1
        self.id = TVar.n
        self.ref = None          # 解出来以后指向真正的类型


def prune(t):
    while isinstance(t, TVar) and t.ref is not None:
        t = t.ref
    return t


def occurs(v, t):
    t = prune(t)
    if t is v:
        return True
    if isinstance(t, tuple) and t[0] == 'fn':
        return any(occurs(v, x) for x in t[1]) or occurs(v, t[2])
    return False


class TypeErr(Exception):
    pass


def unify(a, b):
    """让 a 和 b 成为同一个类型；做不到就报错"""
    a, b = prune(a), prune(b)
    if a is b:
        return
    if isinstance(a, TVar):
        if occurs(a, b):
            raise TypeErr('无限的类型：%s 里面又套着它自己' % tstr(b))
        a.ref = b
        return
    if isinstance(b, TVar):
        unify(b, a)
        return
    if isinstance(a, tuple) and isinstance(b, tuple):
        if a[0] in ('arr', 'ref') and b[0] in ('arr', 'ref'):
            return
        if a[0] == b[0] == 'fn' and len(a[1]) == len(b[1]):
            for x, y in zip(a[1], b[1]):
                unify(x, y)
            unify(a[2], b[2])
            return
    if a != b:
        raise TypeErr('%s 和 %s 对不上' % (tstr(a), tstr(b)))


def tstr(t, names=None):
    names = {} if names is None else names
    t = prune(t)
    if isinstance(t, TVar):
        if t.id not in names:
            names[t.id] = 'abcdefghijk'[len(names) % 11]
        return names[t.id]
    if isinstance(t, tuple) and t[0] == 'fn':
        return 'fn(%s) -> %s' % (', '.join(tstr(x, names) for x in t[1]), tstr(t[2], names))
    return type_str(t)


def zonk(t):
    """把解出来的代号全部换成真正的类型"""
    t = prune(t)
    if isinstance(t, tuple) and t[0] == 'fn':
        return ('fn', tuple(zonk(x) for x in t[1]), zonk(t[2]))
    return t


def free_vars(t, out):
    t = prune(t)
    if isinstance(t, TVar):
        if t not in out:
            out.append(t)
    elif isinstance(t, tuple) and t[0] == 'fn':
        for x in t[1]:
            free_vars(x, out)
        free_vars(t[2], out)
    return out


def instantiate(scheme):
    """“对任何 a 都行”的类型，每用一次就换一组新代号"""
    vs, t = scheme
    m = {v: TVar() for v in vs}

    def go(x):
        x = prune(x)
        if isinstance(x, TVar):
            return m.get(x, x)
        if isinstance(x, tuple) and x[0] == 'fn':
            return ('fn', tuple(go(y) for y in x[1]), go(x[2]))
        return x
    return go(t)


def call_graph_sccs(prog):
    """顶层函数按“谁调用谁”分组（强连通分量，塔扬算法），被调用的组排在前面"""
    fns = [d for d in prog.decls if d.kind == 'Fn']
    calls = {f.sym: [] for f in fns}

    def walk(n, f):
        if isinstance(n, Node):
            if n.kind == 'Name' and n.sym in calls and n.sym not in calls[f.sym]:
                calls[f.sym].append(n.sym)
            for v in n.fields().values():
                walk(v, f)
        elif isinstance(n, list):
            for x in n:
                walk(x, f)
    for f in fns:
        walk(f.body, f)
    index, low, st, on, out, c = {}, {}, [], set(), [], [0]

    def strong(v):
        index[v] = low[v] = c[0]
        c[0] += 1
        st.append(v)
        on.add(v)
        for w in calls[v]:
            if w not in index:
                strong(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = st.pop()
                on.discard(w)
                comp.append(w)
                if w is v:
                    break
            out.append(comp)
    for f in fns:
        if f.sym not in index:
            strong(f.sym)
    return out


class Infer(Checker):
    """在第 8 步的检查器上改：不知道的类型先用代号，规则从“必须相等”变成“合一”"""

    def check(self, prog):
        self.schemes = {}
        for d in prog.decls:
            if d.kind == 'Var':
                self.var(d)
        for comp in call_graph_sccs(prog):
            fs = [s.node for s in comp]
            for f in fs:
                self.sig(f)
            for f in fs:
                self.fn(f)
            for f in fs:                         # 这一组推完了：剩下没解出来的代号，都可以“任意”
                vs = free_vars(f.sym.ty, [])
                self.schemes[f.sym] = (vs, f.sym.ty)
        self.finish(prog)
        return self

    def sig(self, f):
        ps = tuple(t if t else TVar() for p, t in f.params)
        f.sym.ty = ('fn', ps, f.ret or TVar())

    def fn(self, f):
        for s, t in zip(f.syms, f.sym.ty[1]):
            s.ty = t
        self.ret.append(f.sym.ty[2])
        f._has_value = False
        self.block(f.body)
        r = prune(f.sym.ty[2])
        if isinstance(r, TVar) and not self.returned_value(f.body):
            unify(r, 'void')                     # 一个 return 值都没有：什么也不交回
        r = prune(f.sym.ty[2])
        if r != 'void' and not always_returns(f.body):
            self.err(f.line, '函数 %s 要交回 %s，可是有的路走到末尾也没有 return' % (f.name, tstr(r)))
        self.ret.pop()

    def returned_value(self, n):
        if isinstance(n, Node):
            if n.kind == 'Return' and n.value is not None:
                return True
            if n.kind == 'Fn':
                return False
            return any(self.returned_value(v) for v in n.fields().values())
        if isinstance(n, list):
            return any(self.returned_value(x) for x in n)
        return False

    def same(self, a, b, line, what):
        try:
            unify(a, b)
        except TypeErr as e:
            self.err(line, '%s：%s' % (what, e))

    def var(self, v):
        t = self.expr(v.init) if v.init else None
        if v.type:
            if t is not None:
                self.same(v.type, t, v.line, '变量 %s 的初值' % v.name)
            t = v.type
        if t is None:
            t = TVar()
        v.sym.ty = t

    def stmt(self, s):
        k = s.kind
        if k in ('If', 'While'):
            self.same('bool', self.expr(s.cond), s.line, '%s 的条件' % k.lower())
            self.block(s.then if k == 'If' else s.body)
            if k == 'If' and s.els:
                self.stmt(s.els)
        elif k == 'Return':
            self.same(self.ret[-1], self.expr(s.value) if s.value else 'void', s.line, 'return 交回的值')
        elif k == 'Assign':
            want, got = self.expr(s.target), self.expr(s.value)
            if isinstance(prune(want), tuple) and prune(want)[0] == 'arr':
                self.err(s.line, '整个数组不能直接赋值，要一格一格地写')
            else:
                self.same(want, got, s.line, '给 %s 赋值' % ex(s.target))
        elif k == 'Fn':
            self.sig(s)
            self.fn(s)
        else:
            Checker.stmt(self, s)

    def expr_(self, e):
        k = e.kind
        if k == 'Name':
            if e.sym is None:
                return TVar()
            if e.sym in getattr(self, 'schemes', {}):
                return instantiate(self.schemes[e.sym])
            if e.sym.ty is None:
                e.sym.ty = TVar()
            return e.sym.ty
        if k == 'Un':
            want = 'bool' if e.op == 'not' else 'int'
            self.same(want, self.expr(e.e), e.line, '“%s”' % e.op)
            return want
        if k == 'Bin':
            a, b = self.expr(e.l), self.expr(e.r)
            if e.op in ('and', 'or'):
                self.same('bool', a, e.line, '“%s”的左边' % e.op)
                self.same('bool', b, e.line, '“%s”的右边' % e.op)
                return 'bool'
            if e.op in ('==', '!='):
                self.same(a, b, e.line, '“%s”两边' % e.op)
                return 'bool'
            self.same('int', a, e.line, '“%s”的左边' % e.op)
            self.same('int', b, e.line, '“%s”的右边' % e.op)
            return 'bool' if e.op in CMP else 'int'
        if k == 'Index':
            a = prune(self.expr(e.arr))
            if isinstance(a, TVar):
                unify(a, ('ref',))
            elif not (isinstance(a, tuple) and a[0] in ('arr', 'ref')):
                self.err(e.line, '%s 不是数组，不能用 [ ]' % ex(e.arr))
            self.same('int', self.expr(e.idx), e.line, '数组的下标')
            return 'int'
        if k == 'Call':
            f = self.expr(e.fn)
            args = [self.expr(a) for a in e.args]
            r = TVar()
            self.same(f, ('fn', tuple(args), r), e.line, '调用 %s' % ex(e.fn))
            return r
        return Checker.expr_(self, e)

    def finish(self, prog):
        """把树上所有的类型代号换成解出来的类型"""
        def walk(n):
            if isinstance(n, Node):
                if hasattr(n, 'ty'):
                    n.ty = zonk(n.ty)
                if hasattr(n, 'sym') and n.sym is not None and n.sym.ty is not None:
                    n.sym.ty = zonk(n.sym.ty)
                for v in n.fields().values():
                    walk(v)
            elif isinstance(n, list):
                for x in n:
                    walk(x)
        walk(prog)
        for d in prog.decls:
            if d.kind == 'Fn':
                for s in d.syms:
                    s.ty = zonk(s.ty)


def front(src):
    """编译器的前端：读 → 查名字 → 推类型。有错就一起报"""
    prog = parse(src)
    r = resolve(prog)
    if r.errors:
        raise CompileError('\n'.join(r.errors))
    c = Infer().check(prog)
    if c.errors:
        raise CompileError('\n'.join(c.errors))
    return prog


NO_TYPES = '''fn sq(x) { return x * x; }
fn id(x) { return x; }
fn twice(f, x) { return f(f(x)); }
fn is_even(n) { if n == 0 { return true; } return is_odd(n - 1); }
fn is_odd(n) { if n == 0 { return false; } return is_even(n - 1); }
fn main() {
    var a = twice(sq, 3);
    var b = id(true);
    var c = id(7);
    if is_even(a) and b { print(a + c); }
}
'''


def demo():
    prog = parse(NO_TYPES)
    resolve(prog)
    c = Infer().check(prog)
    print('一个参数和返回值都没写类型的程序，推出来的类型：')
    for d in prog.decls:
        vs, t = c.schemes[d.sym]
        names = {}
        s = tstr(t, names)
        print('    %-8s : %s%s' % (d.name, ('对任何 ' + '、'.join(names.values()) + '：') if names else '', s))
    print('错误：', c.errors or '没有')
    print('调用的分组（被调用的在前）：', [[s.name for s in comp] for comp in call_graph_sccs(prog)])
    for bad in ['fn f(x) { return x(x); }\nfn main() { }',
                'fn g(n) { if n { return n + 1; } return 0; }\nfn main() { }',
                'fn h(a: [int; 3]) -> int { return a[0]; }\nfn main() { print(h(5)); }']:
        prog = parse(bad)
        resolve(prog)
        print('  %s\n    → %s' % (bad.split('\n')[0], '；'.join(Infer().check(prog).errors) or '没有错'))
    front(SAMPLE)
    print('SAMPLE 用 front() 走完前端：没有错误。')


#>> 10
# ---------- 第 10 步 · 语法制导翻译 ----------
# 在分析的同时“翻译”：每条文法规则配一个小动作，归约（或者走完一个小助手）时顺手算出点什么。
# 算出来的东西叫“属性”：从孩子往上算的叫综合属性，从父亲或左边兄弟传下来的叫继承属性。
EXPR_SDT = grammar('''
E -> E + T | E - T | T
T -> T * F | T / F | F
F -> ( E ) | n
''')


def sdt_parse(src, act):
    """先切记号（数一律看作 n），再用第 5 步的 SLR 分析器，每次归约调 act 算出左边的属性"""
    T = slr_table(EXPR_SDT)
    toks = [t for t in lex(src)[:-1]]
    kinds = ['n' if t.kind == 'NUM' else t.kind for t in toks]
    vals = [t.value if t.kind == 'NUM' else t.text for t in toks]
    return lr_parse(T, kinds, vals, act, trace=False)


def act_value(prod, a):        # 综合属性 val：算出值
    A, r = prod
    if len(r) == 3 and r[0] == '(':
        return a[1]
    if len(r) == 3:
        x, op, y = a
        return {'+': x + y, '-': x - y, '*': x * y, '/': x // y}[op]
    return a[0]


def act_postfix(prod, a):      # 综合属性 code：翻译成后缀式（逆波兰式）
    A, r = prod
    if len(r) == 3 and r[0] == '(':
        return a[1]
    if len(r) == 3:
        return '%s %s %s' % (a[0], a[2], a[1])
    return str(a[0])


def act_ast(prod, a):          # 综合属性 node：建抽象语法树
    A, r = prod
    if len(r) == 3 and r[0] == '(':
        return a[1]
    if len(r) == 3:
        return Node('Bin', 0, op=a[1], l=a[0], r=a[2])
    return Node('Num', 0, value=a[0]) if isinstance(a[0], int) else a[0]


def declare_list(src):
    """L 属性的例子：D -> T L，L -> L , id | id。类型从 T 往下传给 L 的每个名字（继承属性 in）"""
    toks = lex(src)
    i = 0
    table = []

    def T():
        nonlocal i
        t = toks[i]
        i += 1
        return t.kind                        # T.type 是综合属性

    def L(inh):                             # inh 就是 L.in：从左边的 T 传进来
        nonlocal i
        while True:
            table.append((toks[i].text, inh))
            i += 1
            if toks[i].kind != ',':
                break
            i += 1
    L(T())
    return table


def fold(n):
    """在岛语的语法树上算一个综合属性：如果这个表达式在编译时就能算出来，它的值是多少（常量折叠，第 21 步还会再见）"""
    if n.kind == 'Num':
        return n.value
    if n.kind == 'Bool':
        return n.value
    if n.kind == 'Un':
        v = fold(n.e)
        if v is None:
            return None
        return signed(-v) if n.op == '-' else (not v)
    if n.kind == 'Bin':
        a, b = fold(n.l), fold(n.r)
        if a is None or b is None or (n.op in ('/', '%') and b == 0):
            return None
        return eval_bin(n.op, a, b)
    return None


def eval_bin(op, a, b):
    """岛语的二元运算：整数是 16 位的，除法向零取整（和小芯一样）"""
    if op == '+':
        return signed(a + b)
    if op == '-':
        return signed(a - b)
    if op == '*':
        return signed(a * b)
    if op in ('/', '%'):
        q = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
        return signed(q) if op == '/' else signed(a - q * b)
    return {'<': a < b, '<=': a <= b, '>': a > b, '>=': a >= b, '==': a == b, '!=': a != b,
            'and': a and b, 'or': a or b}[op]


def folded(n):
    """把能算的子树都换成常量，返回新树和折叠了几处"""
    cnt = [0]

    def go(n):
        if not isinstance(n, Node) or n.kind in ('Num', 'Bool', 'Name', 'Str'):
            return n
        v = fold(n)
        if v is not None:
            cnt[0] += 1
            return Node('Bool' if isinstance(v, bool) else 'Num', n.line, value=v)
        for k, x in n.fields().items():
            if isinstance(x, Node):
                setattr(n, k, go(x))
            elif isinstance(x, list):
                setattr(n, k, [go(y) if isinstance(y, Node) else y for y in x])
        return n
    return go(n), cnt[0]


def demo():
    s = '(2 + 3) * 4 - 10 / 2'
    print('算式：', s)
    print('  综合属性 val（算值）：', sdt_parse(s, act_value))
    print('  综合属性 code（后缀式）：', sdt_parse(s, act_postfix))
    print('  综合属性 node（语法树）：', ex(sdt_parse(s, act_ast)))
    print('继承属性：int a, b, c 每个名字拿到的类型：', declare_list('int a, b, c'))
    print('            bool done, ok：', declare_list('bool done, ok'))
    e = Parser('x * (2 + 3 * 4) - (60 / 3 - y) + -(-5)').expr()
    e2, n = folded(e)
    print('常量折叠：x * (2 + 3 * 4) - (60 / 3 - y) + -(-5)  →  %s（折了 %d 处）' % (ex(e2), n))


#>> 11
# ---------- 第 11 步 · 树遍历解释器 ----------
# 先不翻译成机器码：直接“走”语法树，走到哪儿算到哪儿。这就是一个解释器。
# 有了它，岛语第一次能跑起来了；后面编译出来的程序，都要和它打出一样的东西。
sys.setrecursionlimit(8000)        # 岛语调用一层，Python 要走好几层：放宽一点


class ReturnSig(Exception):
    def __init__(self, v):
        self.v = v


class BreakSig(Exception):
    pass


class ContinueSig(Exception):
    pass


class DaoError(Exception):
    pass


class Env:
    """一层环境：名字 → 值，外面还有一层（parent）"""
    def __init__(self, parent=None):
        self.vars, self.parent = {}, parent

    def find(self, name):
        e = self
        while e is not None:
            if name in e.vars:
                return e
            e = e.parent
        raise DaoError('找不到 %s' % name)


class Closure:
    def __init__(self, fn, env):
        self.fn, self.env = fn, env

    def __repr__(self):
        return '<函数 %s>' % self.fn.name


class Interp:
    def __init__(self, prog, dynamic=False, limit=5_000_000):
        self.prog, self.dynamic, self.limit = prog, dynamic, limit
        self.out = []
        self.steps = 0          # 走过多少个结点
        self.calls = 0
        self.depth = 0
        self.glob = Env()
        for d in prog.decls:
            if d.kind == 'Fn':
                self.glob.vars[d.name] = Closure(d, self.glob)
        for d in prog.decls:
            if d.kind == 'Var':
                self.glob.vars[d.name] = self.init_value(d, self.glob)

    def run(self, entry='main'):
        self.call(self.glob.vars[entry], [], self.glob)
        return ''.join(self.out)

    def init_value(self, v, env):
        t = v.sym.ty if v.sym else v.type
        if isinstance(t, tuple) and t[0] == 'arr':
            return [0] * t[1]
        return self.eval(v.init, env) if v.init else (False if t == 'bool' else 0)

    def call(self, f, args, caller_env):
        if isinstance(f, str):
            return self.builtin(f, args)
        self.calls += 1
        self.depth += 1
        if self.depth > 400:
            raise DaoError('调用太深了（超过 400 层），是不是递归停不下来？')
        env = Env(caller_env if self.dynamic else f.env)     # 静态作用域：接在函数“出生”的地方
        for (p, t), a in zip(f.fn.params, args):
            env.vars[p] = a
        try:
            self.block(f.fn.body, env, new=False)
            r = None
        except ReturnSig as r_:
            r = r_.v
        self.depth -= 1
        return r

    def builtin(self, name, a):
        if name == 'print':
            self.out.append('%d ' % a[0])
        elif name == 'putc':
            self.out.append(chr(a[0] & 0x7F))
        elif name == 'puts':
            self.out.append(a[0] + '\n')
        elif name == 'new':
            return [0] * a[0]
        elif name == 'peek':
            return 0
        elif name == 'poke':
            pass
        return None

    def block(self, b, env, new=True):
        if new:
            env = Env(env)
        for s in b.stmts:
            self.stmt(s, env)

    def stmt(self, s, env):
        self.steps += 1
        if self.steps > self.limit:
            raise DaoError('走了 %d 步还没停，可能是死循环' % self.limit)
        k = s.kind
        if k == 'Var':
            env.vars[s.name] = self.init_value(s, env)
        elif k == 'Fn':
            env.vars[s.name] = Closure(s, env)
        elif k == 'Block':
            self.block(s, env)
        elif k == 'If':
            if self.eval(s.cond, env):
                self.block(s.then, env)
            elif s.els:
                self.stmt(s.els, env) if s.els.kind != 'Block' else self.block(s.els, env)
        elif k == 'While':
            while self.eval(s.cond, env):
                try:
                    self.block(s.body, env)
                except BreakSig:
                    break
                except ContinueSig:
                    continue
        elif k == 'Return':
            raise ReturnSig(self.eval(s.value, env) if s.value else None)
        elif k == 'Break':
            raise BreakSig()
        elif k == 'Continue':
            raise ContinueSig()
        elif k == 'Assign':
            v = self.eval(s.value, env)
            t = s.target
            if t.kind == 'Name':
                env.find(t.id).vars[t.id] = v
            else:
                arr, i = self.eval(t.arr, env), self.eval(t.idx, env)
                if not 0 <= i < len(arr):
                    raise DaoError('第 %d 行：下标 %d 超出了数组（长 %d）' % (s.line, i, len(arr)))
                arr[i] = v
        elif k == 'ExprStmt':
            self.eval(s.expr, env)

    def eval(self, e, env):
        self.steps += 1
        k = e.kind
        if k in ('Num', 'Bool', 'Str'):
            return e.value
        if k == 'Name':
            if e.id in BUILTIN_TYPES and e.sym is not None and e.sym.kind == 'builtin':
                return e.id
            return env.find(e.id).vars[e.id]
        if k == 'Un':
            v = self.eval(e.e, env)
            return signed(-v) if e.op == '-' else not v
        if k == 'Bin':
            if e.op == 'and':
                return bool(self.eval(e.l, env)) and bool(self.eval(e.r, env))
            if e.op == 'or':
                return bool(self.eval(e.l, env)) or bool(self.eval(e.r, env))
            a, b = self.eval(e.l, env), self.eval(e.r, env)
            if e.op in ('/', '%') and b == 0:
                raise DaoError('第 %d 行：除以 0' % e.line)
            return eval_bin(e.op, a, b)
        if k == 'Index':
            arr, i = self.eval(e.arr, env), self.eval(e.idx, env)
            if not 0 <= i < len(arr):
                raise DaoError('第 %d 行：下标 %d 超出了数组（长 %d）' % (e.line, i, len(arr)))
            return arr[i]
        if k == 'Call':
            f = self.eval(e.fn, env)
            return self.call(f, [self.eval(a, env) for a in e.args], env)
        raise DaoError('不认识的结点 ' + k)


def run(src, **kw):
    """读、查、推，再用树遍历解释器运行。返回 (打印出来的字, 解释器)"""
    it = Interp(front(src), **kw)
    return it.run(), it


PRIMES = '''// 用筛法找出 100 以内的质数
var mark: [int; 100];
fn main() {
    var n = 2;
    var count = 0;
    while n < 100 {
        if mark[n] == 0 {
            print(n);
            count = count + 1;
            var k = n * n;
            while k < 100 { mark[k] = 1; k = k + n; }
        }
        n = n + 1;
    }
    puts("");
    print(count);
}
'''


def demo():
    out, it = run(SAMPLE)
    print('SAMPLE 第一次跑起来了：')
    print('   ', out.replace('\n', '\\n'))
    print('    走了 %d 个结点，调用了 %d 次函数' % (it.steps, it.calls))
    out, it = run(PRIMES)
    print('100 以内的质数：')
    print('   ', out.replace('\n', '\n    '))
    print('16 位的整数会绕圈：', run('fn main() { var x = 32767; print(x + 1); print(-7 / 2); print(-7 % 2); }')[0])
    for bad in ['fn main() { var a: [int; 3]; a[5] = 1; }', 'fn main() { print(1 / (2 - 2)); }', 'fn f(n: int) -> int { return f(n + 1); }\nfn main() { f(0); }']:
        try:
            run(bad)
        except DaoError as e:
            print('运行时错误：', e)


#>> 12
# ---------- 第 12 步 · 函数也是值：闭包 ----------
# 岛语的函数可以写在函数里面，可以当参数传、当返回值交回。
# 里面的函数记住了它“出生”时外面的环境，这样的函数叫闭包。
COUNTER = '''fn make_counter() -> fn() -> int {
    var n = 0;
    fn inc() -> int {
        n = n + 1;
        return n;
    }
    return inc;
}
fn make_adder(k: int) -> fn(int) -> int {
    fn add(x: int) -> int { return x + k; }
    return add;
}
fn main() {
    var c1 = make_counter();
    var c2 = make_counter();
    print(c1()); print(c1()); print(c1());
    print(c2());
    var add10 = make_adder(10);
    print(add10(5));
    print(make_adder(100)(1));
}
'''

SCOPE_TEST = '''var x = 1;
fn show() { print(x); }
fn test() {
    var x = 2;
    show();
}
fn main() { test(); show(); }
'''


def env_chain(env):
    """从里往外列出一条环境链上的名字"""
    out = []
    while env is not None:
        out.append(sorted(k for k in env.vars if not isinstance(env.vars[k], Closure) or env.parent is not None))
        env = env.parent
    return out


def demo():
    prog = front(COUNTER)
    for d in prog.decls:
        print('    %-12s : %s' % (d.name, type_str(d.sym.ty)))
    inc = prog.decls[0].body.stmts[1]
    print('inc 用到了外面的变量：', [s.name for s in inc.free], '；n 被闭包抓住了吗？', prog.decls[0].syms[0].captured)
    it = Interp(prog)
    print('运行：', it.run())
    c = it.call(it.glob.vars['make_counter'], [], it.glob)
    print('make_counter() 交回的闭包：', c, '它记住的环境链：', env_chain(c.env))
    print('同一个程序，两种作用域：')
    print('    静态作用域（看函数写在哪儿）：', run(SCOPE_TEST)[0])
    print('    动态作用域（看函数从哪儿被调用）：', run(SCOPE_TEST, dynamic=True)[0])


#>> 13
# ---------- 第 13 步 · 字节码和栈式虚拟机 ----------
# 树遍历解释器每次都要在树上爬来爬去。先把树“压平”成一串简单的指令（字节码），
# 再写一个小机器（虚拟机）一条一条执行，就快多了。CPython、Java、Lua 都是这样做的。
class Fun:
    """编译好的一个函数：名字、参数个数、局部变量的格数、字节码"""
    def __init__(self, name, nparams, nslots):
        self.name, self.nparams, self.nslots = name, nparams, nslots
        self.code = []
        self.lines = []

    def __repr__(self):
        return '<字节码函数 %s>' % self.name


class BCompiler:
    def __init__(self, prog):
        self.prog = prog
        self.globals = [d.name for d in prog.decls]
        self.funs = {}

    def compile(self):
        for d in self.prog.decls:
            if d.kind == 'Fn':
                self.funs[d.name] = Fun(d.name, len(d.params), d.nslots)
        init = Fun('<全局初值>', 0, 0)
        self.cur = init
        for d in self.prog.decls:
            if d.kind == 'Var':
                self.var_init(d, glob=True)
        self.emit('RET0')
        for d in self.prog.decls:
            if d.kind == 'Fn':
                self.cur = self.funs[d.name]
                self.loops = []
                self.block(d.body)
                self.emit('RET0')
        return init, self.funs

    def emit(self, op, arg=None, line=0):
        self.cur.code.append((op, arg))
        return len(self.cur.code) - 1

    def patch(self, at, target):
        op, _ = self.cur.code[at]
        self.cur.code[at] = (op, target)

    def here(self):
        return len(self.cur.code)

    def var_init(self, v, glob=False):
        t = v.sym.ty
        if isinstance(t, tuple) and t[0] == 'arr':
            self.emit('CONST', t[1])
            self.emit('NEWARR')
        elif v.init:
            self.expr(v.init)
        else:
            self.emit('CONST', False if t == 'bool' else 0)
        self.store(v.sym)

    def store(self, s):
        if s.kind == 'global':
            self.emit('GSTORE', self.globals.index(s.name))
        else:
            self.emit('STORE', s.slot)

    def block(self, b):
        for s in b.stmts:
            self.stmt(s)

    def stmt(self, s):
        k = s.kind
        if k == 'Var':
            self.var_init(s)
        elif k == 'Fn':
            raise CompileError('第 %d 行：字节码版的岛语还不会编译函数里的函数（闭包要用“上值”，是第二层的任务）' % s.line)
        elif k == 'Block':
            self.block(s)
        elif k == 'If':
            self.expr(s.cond)
            j1 = self.emit('JF')
            self.block(s.then)
            if s.els:
                j2 = self.emit('JMP')
                self.patch(j1, self.here())
                self.stmt(s.els) if s.els.kind != 'Block' else self.block(s.els)
                self.patch(j2, self.here())
            else:
                self.patch(j1, self.here())
        elif k == 'While':
            top = self.here()
            self.expr(s.cond)
            j = self.emit('JF')
            self.loops.append((top, []))
            self.block(s.body)
            self.emit('JMP', top)
            self.patch(j, self.here())
            for b in self.loops.pop()[1]:
                self.patch(b, self.here())
        elif k == 'Break':
            self.loops[-1][1].append(self.emit('JMP'))
        elif k == 'Continue':
            self.emit('JMP', self.loops[-1][0])
        elif k == 'Return':
            if s.value:
                self.expr(s.value)
                self.emit('RET')
            else:
                self.emit('RET0')
        elif k == 'Assign':
            t = s.target
            if t.kind == 'Name':
                self.expr(s.value)
                self.store(t.sym)
            else:
                self.expr(t.arr)
                self.expr(t.idx)
                self.expr(s.value)
                self.emit('SETINDEX')
        elif k == 'ExprStmt':
            self.expr(s.expr)
            self.emit('POP')

    OPS = {'+': 'ADD', '-': 'SUB', '*': 'MUL', '/': 'DIV', '%': 'MOD', '<': 'LT', '<=': 'LE', '>': 'GT', '>=': 'GE', '==': 'EQ', '!=': 'NE'}

    def expr(self, e):
        k = e.kind
        if k in ('Num', 'Bool', 'Str'):
            self.emit('CONST', e.value)
        elif k == 'Name':
            s = e.sym
            if s.kind == 'global':
                self.emit('GLOAD', self.globals.index(s.name))
            elif s.kind == 'fn':
                self.emit('CONST', self.funs[s.name])
            elif s.kind == 'builtin':
                self.emit('CONST', s.name)
            else:
                self.emit('LOAD', s.slot)
        elif k == 'Un':
            self.expr(e.e)
            self.emit('NEG' if e.op == '-' else 'NOT')
        elif k == 'Bin':
            if e.op in ('and', 'or'):                 # 短路：左边已经能决定结果，右边就不算了
                self.expr(e.l)
                self.emit('DUP')
                j = self.emit('JF' if e.op == 'and' else 'JT')
                self.emit('POP')
                self.expr(e.r)
                self.patch(j, self.here())
            else:
                self.expr(e.l)
                self.expr(e.r)
                self.emit(self.OPS[e.op])
        elif k == 'Index':
            self.expr(e.arr)
            self.expr(e.idx)
            self.emit('INDEX')
        elif k == 'Call':
            if e.fn.kind == 'Name' and e.fn.sym.kind == 'fn':
                for a in e.args:
                    self.expr(a)
                self.emit('CALL', (self.funs[e.fn.id], len(e.args)))
            elif e.fn.kind == 'Name' and e.fn.sym.kind == 'builtin':
                for a in e.args:
                    self.expr(a)
                self.emit('BUILTIN', (e.fn.id, len(e.args)))
            else:
                self.expr(e.fn)
                for a in e.args:
                    self.expr(a)
                self.emit('CALLV', len(e.args))


def bc_compile(src):
    prog = front(src)
    return BCompiler(prog).compile()


def dis(f):
    """把一个字节码函数打印出来（像 Python 的 dis）"""
    lines = []
    for i, (op, arg) in enumerate(f.code):
        a = '' if arg is None else (arg[0].name + ', %d' % arg[1] if op == 'CALL' else '%s, %d' % arg if op == 'BUILTIN' else repr(arg) if op == 'CONST' else str(arg))
        lines.append('    %3d  %-9s %s' % (i, op, a))
    return '\n'.join(lines)


class VM:
    def __init__(self, init, funs, limit=50_000_000):
        self.funs = funs
        self.glob = [0] * 64
        self.out = []
        self.count = 0
        self.limit = limit
        self.run_fun(init, [])

    def builtin(self, name, a):
        if name == 'print':
            self.out.append('%d ' % a[0])
        elif name == 'putc':
            self.out.append(chr(a[0] & 0x7F))
        elif name == 'puts':
            self.out.append(a[0] + '\n')
        elif name == 'new':
            return [0] * a[0]
        elif name == 'peek':
            return 0
        return None

    def run_fun(self, f, args):
        """分派循环：取一条字节码，看它是什么，做它要做的事。整个虚拟机就是这一个大循环"""
        st = []
        loc = list(args) + [0] * (f.nslots - len(args))
        code, pc, g = f.code, 0, self.glob
        while True:
            op, arg = code[pc]
            pc += 1
            self.count += 1
            if op == 'CONST':
                st.append(arg)
            elif op == 'LOAD':
                st.append(loc[arg])
            elif op == 'STORE':
                loc[arg] = st.pop()
            elif op == 'GLOAD':
                st.append(g[arg])
            elif op == 'GSTORE':
                g[arg] = st.pop()
            elif op == 'ADD':
                b = st.pop()
                st[-1] = signed(st[-1] + b)
            elif op == 'SUB':
                b = st.pop()
                st[-1] = signed(st[-1] - b)
            elif op == 'MUL':
                b = st.pop()
                st[-1] = signed(st[-1] * b)
            elif op in ('DIV', 'MOD'):
                b = st.pop()
                if b == 0:
                    raise DaoError('除以 0')
                st[-1] = eval_bin('/' if op == 'DIV' else '%', st[-1], b)
            elif op == 'LT':
                b = st.pop()
                st[-1] = st[-1] < b
            elif op == 'LE':
                b = st.pop()
                st[-1] = st[-1] <= b
            elif op == 'GT':
                b = st.pop()
                st[-1] = st[-1] > b
            elif op == 'GE':
                b = st.pop()
                st[-1] = st[-1] >= b
            elif op == 'EQ':
                b = st.pop()
                st[-1] = st[-1] == b
            elif op == 'NE':
                b = st.pop()
                st[-1] = st[-1] != b
            elif op == 'NEG':
                st[-1] = signed(-st[-1])
            elif op == 'NOT':
                st[-1] = not st[-1]
            elif op == 'JMP':
                pc = arg
            elif op == 'JF':
                if not st.pop():
                    pc = arg
            elif op == 'JT':
                if st.pop():
                    pc = arg
            elif op == 'DUP':
                st.append(st[-1])
            elif op == 'POP':
                st.pop()
            elif op == 'INDEX':
                i = st.pop()
                st[-1] = st[-1][i]
            elif op == 'SETINDEX':
                v, i = st.pop(), st.pop()
                st.pop()[i] = v
            elif op == 'NEWARR':
                st[-1] = [0] * st[-1]
            elif op == 'CALL':
                fn, n = arg
                args = st[len(st) - n:]
                del st[len(st) - n:]
                st.append(self.run_fun(fn, args))
            elif op == 'CALLV':
                args = st[len(st) - arg:]
                del st[len(st) - arg:]
                fn = st.pop()
                st.append(self.builtin(fn, args) if isinstance(fn, str) else self.run_fun(fn, args))
            elif op == 'BUILTIN':
                name, n = arg
                args = st[len(st) - n:]
                del st[len(st) - n:]
                st.append(self.builtin(name, args))
            elif op == 'RET':
                return st.pop()
            elif op == 'RET0':
                return None
            if self.count > self.limit:
                raise DaoError('跑了 %d 条字节码还没停' % self.limit)


def vm_run(src, entry='main'):
    init, funs = bc_compile(src)
    vm = VM(init, funs)
    vm.run_fun(funs[entry], [])
    return ''.join(vm.out), vm


FIB_BENCH = '''fn fib(n: int) -> int {
    if n < 2 { return n; }
    return fib(n - 1) + fib(n - 2);
}
fn main() { print(fib(20)); }
'''


def demo():
    init, funs = bc_compile(SAMPLE)
    print('fib 的字节码：')
    print(dis(funs['fib']))
    print('main 的字节码有 %d 条。' % len(funs['main'].code))
    out, vm = vm_run(SAMPLE)
    print('虚拟机运行 SAMPLE：', out.replace('\n', '\\n'), '（执行了 %d 条字节码）' % vm.count)
    print('和树遍历解释器打的一样吗？', out == run(SAMPLE)[0])
    print('和第 11 步一样跑筛法：', vm_run(PRIMES)[0].split('\n')[1])
    t0 = time.perf_counter()
    o1, it = run(FIB_BENCH)
    t1 = time.perf_counter()
    o2, vm = vm_run(FIB_BENCH)
    t2 = time.perf_counter()
    print('算 fib(20) = %s：树遍历 %.2f 秒（走了 %d 个结点），虚拟机 %.2f 秒（%d 条字节码），快了约 %.1f 倍' % (
        o1.strip(), t1 - t0, it.steps, t2 - t1, vm.count, (t1 - t0) / (t2 - t1)))
    try:
        bc_compile(COUNTER)
    except CompileError as e:
        print('闭包呢？', e)


#>> 14
# ---------- 第 14 步 · 三地址码 ----------
# 从这一步起，编译器要往“机器”那一头走了。先翻译成一种中间代码：三地址码。
# 每一条最多三个“地址”（两个运算对象、一个结果），长算式拆成一步一步，中间结果起名 t1、t2……
class I:
    """一条三地址码。op 是种类，d 是结果，args 是运算对象（名字是字符串，常量是整数），extra 放运算符、标号、被调用的函数"""
    def __init__(self, op, d=None, args=(), extra=None, line=0):
        self.op, self.d, self.args, self.extra, self.line = op, d, list(args), extra, line

    def __repr__(self):
        a, op = self.args, self.op
        if op == 'bin':
            return '%s = %s %s %s' % (self.d, a[0], self.extra, a[1])
        if op == 'un':
            return '%s = %s%s' % (self.d, '-' if self.extra == 'neg' else 'not ', a[0])
        if op == 'copy':
            return '%s = %s' % (self.d, a[0])
        if op == 'load':
            return '%s = %s[%s]' % (self.d, a[0], a[1])
        if op == 'store':
            return '%s[%s] = %s' % (a[0], a[1], a[2])
        if op == 'addr':
            return '%s = &%s' % (self.d, self.extra)
        if op == 'clear':
            return 'clear %s, %d' % (self.d, self.extra)
        if op == 'label':
            return '%s:' % self.extra
        if op == 'goto':
            return 'goto %s' % self.extra
        if op == 'if':
            return 'if %s %s %s goto %s' % (a[0], self.extra[0], a[1], self.extra[1])
        if op == 'param':
            return 'param %s' % a[0]
        if op == 'call':
            return ('%s = ' % self.d if self.d else '') + 'call %s, %d' % self.extra
        if op == 'ret':
            return 'return' + (' %s' % a[0] if a else '')
        return '%s %s %s %s' % (op, self.d, a, self.extra)


class TFun:
    """一个函数的三地址码：名字、参数、代码、局部变量（含数组）"""
    def __init__(self, name, params):
        self.name, self.params = name, params
        self.code = []
        self.locals = list(params)       # 这个函数自己的变量名（参数、局部变量、临时变量）
        self.arrays = {}                 # 局部数组 → 长度
        self.ntemp = 0
        self.nlabel = 0


class TacGen:
    """把带类型的语法树翻译成三地址码（这一步只管表达式、赋值和数组）"""
    def __init__(self, prog):
        self.prog = prog
        self.globals = {}               # 全局变量名 → 类型
        self.strings = []               # 字符串常量
        for d in prog.decls:
            if d.kind == 'Var':
                self.globals[d.name] = d.sym.ty
        self.names = {}                 # Sym → 在三地址码里用的名字

    def temp(self):
        self.f.ntemp += 1
        t = 't%d' % self.f.ntemp
        self.f.locals.append(t)
        return t

    def emit(self, *a, **kw):
        ins = I(*a, **kw)
        self.f.code.append(ins)
        return ins

    def name_of(self, s):
        if s.kind in ('global', 'fn', 'builtin'):
            return s.name
        if s not in self.names:                       # 局部变量：和别的名字重了就加个点和数字
            n, k = s.name, 1
            while n in self.f.locals or n in self.globals:
                k += 1
                n = '%s.%d' % (s.name, k)
            self.names[s] = n
            if n not in self.f.locals:
                self.f.locals.append(n)
        return self.names[s]

    def is_array(self, name):
        return name in self.f.arrays or (name in self.globals and isinstance(self.globals[name], tuple) and self.globals[name][0] == 'arr')

    def expr(self, e):
        """翻译一个表达式，交回放着结果的“地址”：常量、变量名或临时变量"""
        k = e.kind
        if k == 'Num':
            return e.value
        if k == 'Bool':
            return int(e.value)
        if k == 'Str':
            self.strings.append(e.value)
            t = self.temp()
            self.emit('addr', t, extra='s%d' % len(self.strings))
            return t
        if k == 'Name':
            if e.sym.kind == 'fn':
                t = self.temp()
                self.emit('addr', t, extra=e.id)
                return t
            return self.name_of(e.sym)
        if k == 'Un':
            a = self.expr(e.e)
            t = self.temp()
            self.emit('un', t, [a], 'neg' if e.op == '-' else 'not', line=e.line)
            return t
        if k == 'Bin':
            a = self.expr(e.l)
            b = self.expr(e.r)
            t = self.temp()
            self.emit('bin', t, [a, b], e.op, line=e.line)
            return t
        if k == 'Index':
            a = self.expr(e.arr)
            i = self.expr(e.idx)
            t = self.temp()
            self.emit('load', t, [a, i], line=e.line)
            return t
        if k == 'Call':
            return self.call(e)
        raise CompileError('不认识的表达式 ' + k)

    def call(self, e, want=True):
        args = [self.expr(a) for a in e.args]          # 先把参数都算好，再一个一个 param
        if e.fn.kind == 'Name' and e.fn.sym.kind in ('fn', 'builtin'):
            callee = e.fn.id
        else:
            callee = '*' + str(self.expr(e.fn))        # 函数放在变量里：间接调用
        for a in args:
            self.emit('param', None, [a])
        ret = prune(e.ty) if hasattr(e, 'ty') else 'void'
        t = self.temp() if want and ret != 'void' else None
        self.emit('call', t, extra=(callee, len(args)), line=e.line)
        return t

    def assign(self, s):
        t = s.target
        if t.kind == 'Name':
            v = self.expr(s.value)
            self.emit('copy', self.name_of(t.sym), [v], line=s.line)
        else:
            a = self.expr(t.arr)
            i = self.expr(t.idx)
            v = self.expr(s.value)
            self.emit('store', None, [a, i, v], line=s.line)


def tac_of_stmts(src):
    """第 14 步的小演示：把 main 里的一串赋值翻译成三地址码"""
    prog = front(src)
    g = TacGen(prog)
    f = [d for d in prog.decls if d.kind == 'Fn' and d.name == 'main'][0]
    g.f = TFun('main', [])
    for s in f.body.stmts:
        if s.kind == 'Var':
            if isinstance(s.sym.ty, tuple) and s.sym.ty[0] == 'arr':
                n = g.name_of(s.sym)
                g.f.arrays[n] = s.sym.ty[1]
            elif s.init:
                v = g.expr(s.init)
                g.emit('copy', g.name_of(s.sym), [v])
        elif s.kind == 'Assign':
            g.assign(s)
        elif s.kind == 'ExprStmt':
            g.expr(s.expr) if s.expr.kind != 'Call' else g.call(s.expr, want=False)
    return g.f


def quads(code):
    """四元式：(运算符, 运算对象 1, 运算对象 2, 结果)"""
    out = []
    for ins in code:
        a = ins.args + [None, None]
        if ins.op == 'bin':
            out.append((ins.extra, a[0], a[1], ins.d))
        elif ins.op == 'un':
            out.append(('minus' if ins.extra == 'neg' else 'not', a[0], None, ins.d))
        elif ins.op == 'copy':
            out.append(('=', a[0], None, ins.d))
        elif ins.op == 'load':
            out.append(('=[]', a[0], a[1], ins.d))
        elif ins.op == 'store':
            out.append(('[]=', a[1], a[2], a[0]))
    return out


def triples(code):
    """三元式：不写结果的名字，用“第几条”来指代它的结果"""
    where, out = {}, []
    ref = lambda x: '(%d)' % where[x] if x in where else x
    for ins in code:
        a = [ref(x) for x in ins.args]
        if ins.op == 'bin':
            out.append((ins.extra, a[0], a[1]))
        elif ins.op == 'un':
            out.append(('minus' if ins.extra == 'neg' else 'not', a[0], None))
        elif ins.op == 'load':
            out.append(('=[]', a[0], a[1]))
        elif ins.op == 'copy':
            out.append(('=', ins.d, a[0]))
        elif ins.op == 'store':
            out.append(('[]=', a[0], a[1]))
            out.append(('=', '(%d)' % (len(out) - 1), a[2]))
        if ins.d and ins.d.startswith('t'):
            where[ins.d] = len(out) - 1
    return out


EXPR14 = '''fn main() {
    var a: [int; 10];
    var b = 3;
    var c = 2;
    var i = 4;
    a[i] = b * -c + b * -c;
    var x = (a[i] + 1) * (a[i] - 1);
}
'''


def demo():
    f = tac_of_stmts(EXPR14)
    print('三地址码：')
    for k, ins in enumerate(f.code):
        print('    %2d  %s' % (k, ins))
    print('a[i] = b * -c + b * -c 的四元式：')
    for k, q in enumerate(quads(f.code[3:9])):
        print('    (%d) %s' % (k, ', '.join('_' if x is None else str(x) for x in q)))
    print('同一句的三元式：')
    for k, q in enumerate(triples(f.code[3:9])):
        print('    (%d) %s' % (k, ', '.join('_' if x is None else str(x) for x in q)))
    print('临时变量一共 %d 个：%s' % (f.ntemp, ' '.join(n for n in f.locals if n.startswith('t'))))


#>> 15
# ---------- 第 15 步 · 控制流和回填 ----------
# if 和 while 变成标号和跳转；and、or 变成“短路”的跳转。翻译完整个程序，再用一个三地址码的解释器检查对不对。
class TacGen2(TacGen):
    def label(self):
        self.f.nlabel += 1
        return 'L%d' % self.f.nlabel

    def program(self):
        funs = []
        init = TFun('__init', [])
        self.f = init
        for d in self.prog.decls:
            if d.kind == 'Var':
                if d.init:
                    self.emit('copy', d.name, [self.expr(d.init)], line=d.line)
        self.emit('ret')
        funs.append(init)
        for d in self.prog.decls:
            if d.kind == 'Fn':
                funs.append(self.function(d))
        return TProg(funs, self.globals, self.strings)

    def function(self, fn):
        self.names = {}
        self.f = TFun(fn.name, [])
        for s in fn.syms[:len(fn.params)]:
            self.f.params.append(self.name_of(s))
        self.loops = []
        self.block(fn.body)
        if not self.f.code or self.f.code[-1].op != 'ret':
            self.emit('ret')
        return self.f

    def block(self, b):
        for s in b.stmts:
            self.stmt(s)

    def stmt(self, s):
        k = s.kind
        if k == 'Var':
            n = self.name_of(s.sym)
            t = s.sym.ty
            if isinstance(t, tuple) and t[0] == 'arr':
                self.f.arrays[n] = t[1]
                self.emit('clear', n, extra=t[1], line=s.line)
            else:
                self.emit('copy', n, [self.expr(s.init) if s.init else 0], line=s.line)
        elif k == 'Fn':
            raise CompileError('第 %d 行：小芯版的岛语还不会编译函数里的函数（闭包）' % s.line)
        elif k == 'Block':
            self.block(s)
        elif k == 'Assign':
            self.assign(s)
        elif k == 'ExprStmt':
            if s.expr.kind == 'Call':
                self.call(s.expr, want=False)
            else:
                self.expr(s.expr)
        elif k == 'If':
            lelse, lend = self.label(), self.label()
            self.cond(s.cond, None, lelse)                    # 条件为真就“掉下去”，为假跳到 else
            self.block(s.then)
            if s.els:
                self.emit('goto', extra=lend)
                self.emit('label', extra=lelse)
                self.stmt(s.els) if s.els.kind != 'Block' else self.block(s.els)
                self.emit('label', extra=lend)
            else:
                self.emit('label', extra=lelse)
        elif k == 'While':
            ltop, lend = self.label(), self.label()
            self.emit('label', extra=ltop)
            self.cond(s.cond, None, lend)
            self.loops.append((ltop, lend))
            self.block(s.body)
            self.loops.pop()
            self.emit('goto', extra=ltop)
            self.emit('label', extra=lend)
        elif k == 'Break':
            self.emit('goto', extra=self.loops[-1][1])
        elif k == 'Continue':
            self.emit('goto', extra=self.loops[-1][0])
        elif k == 'Return':
            self.emit('ret', None, [self.expr(s.value)] if s.value else [], line=s.line)

    NEG = {'<': '>=', '>=': '<', '>': '<=', '<=': '>', '==': '!=', '!=': '=='}

    def cond(self, e, lt, lf):
        """把条件翻译成跳转：为真跳到 lt，为假跳到 lf；None 表示“掉下去”，接着执行下一条"""
        if e.kind == 'Bin' and e.op in CMP:
            a, b = self.expr(e.l), self.expr(e.r)
            if lt and lf:
                self.emit('if', None, [a, b], (e.op, lt))
                self.emit('goto', extra=lf)
            elif lt:
                self.emit('if', None, [a, b], (e.op, lt))
            elif lf:
                self.emit('if', None, [a, b], (self.NEG[e.op], lf))
        elif e.kind == 'Bin' and e.op == 'and':
            if lf:
                self.cond(e.l, None, lf)              # 左边假：整个就假，右边不用算了（短路）
                self.cond(e.r, lt, lf)
            else:
                skip = self.label()
                self.cond(e.l, None, skip)
                self.cond(e.r, lt, None)
                self.emit('label', extra=skip)
        elif e.kind == 'Bin' and e.op == 'or':
            if lt:
                self.cond(e.l, lt, None)              # 左边真：整个就真
                self.cond(e.r, lt, lf)
            else:
                skip = self.label()
                self.cond(e.l, skip, None)
                self.cond(e.r, None, lf)
                self.emit('label', extra=skip)
        elif e.kind == 'Un' and e.op == 'not':
            self.cond(e.e, lf, lt)
        elif e.kind == 'Bool':
            if e.value and lt:
                self.emit('goto', extra=lt)
            if not e.value and lf:
                self.emit('goto', extra=lf)
        else:
            v = self.expr(e)
            self.cond_value(v, lt, lf)

    def cond_value(self, v, lt, lf):
        if lt and lf:
            self.emit('if', None, [v, 0], ('!=', lt))
            self.emit('goto', extra=lf)
        elif lt:
            self.emit('if', None, [v, 0], ('!=', lt))
        elif lf:
            self.emit('if', None, [v, 0], ('==', lf))

    def expr(self, e):
        if e.kind == 'Bin' and e.op in ('and', 'or') or (e.kind == 'Un' and e.op == 'not'):
            t = self.temp()                           # 要的是一个值：用跳转算出 1 或 0
            lf, lend = self.label(), self.label()
            self.cond(e, None, lf)
            self.emit('copy', t, [1])
            self.emit('goto', extra=lend)
            self.emit('label', extra=lf)
            self.emit('copy', t, [0])
            self.emit('label', extra=lend)
            return t
        return TacGen.expr(self, e)


class TProg:
    def __init__(self, funs, globals_, strings):
        self.funs = {f.name: f for f in funs}
        self.order = [f.name for f in funs]
        self.globals = globals_
        self.strings = strings


def tac(src):
    return TacGen2(front(src)).program()


def show_tac(f):
    lines = []
    for ins in f.code:
        lines.append(('    %s' if ins.op == 'label' else '        %s') % ins)
    return '\n'.join(lines)


def run_tac(tp, limit=5_000_000):
    """一个三地址码的解释器：检查翻译出来的东西和原来的程序打出一样的结果"""
    out, count = [], [0]
    glob = {}
    for n, t in tp.globals.items():
        glob[n] = [0] * t[1] if isinstance(t, tuple) and t[0] == 'arr' else 0

    def call(fname, args):
        f = tp.funs[fname]
        env = dict(zip(f.params, args))
        labels = {ins.extra: k for k, ins in enumerate(f.code) if ins.op == 'label'}
        params, pc = [], 0

        def val(x):
            if isinstance(x, int):
                return x
            if x in env:
                return env[x]
            if x in glob:
                return glob[x]
            raise DaoError('三地址码里找不到 %s' % x)

        def put(x, v):
            if x in glob and x not in f.locals:
                glob[x] = v
            else:
                env[x] = v
        while True:
            ins = f.code[pc]
            pc += 1
            count[0] += 1
            if count[0] > limit:
                raise DaoError('三地址码跑了太久')
            op, a = ins.op, ins.args
            if op == 'bin':
                put(ins.d, int(eval_bin(ins.extra, val(a[0]), val(a[1]))))
            elif op == 'un':
                put(ins.d, signed(-val(a[0])) if ins.extra == 'neg' else int(not val(a[0])))
            elif op == 'copy':
                put(ins.d, val(a[0]))
            elif op == 'load':
                put(ins.d, val(a[0])[val(a[1])])
            elif op == 'store':
                val(a[0])[val(a[1])] = val(a[2])
            elif op == 'clear':
                env[ins.d] = [0] * ins.extra
            elif op == 'addr':
                put(ins.d, ins.extra if ins.extra in tp.funs else tp.strings[int(ins.extra[1:]) - 1])
            elif op == 'goto':
                pc = labels[ins.extra]
            elif op == 'if':
                if eval_bin(ins.extra[0], val(a[0]), val(a[1])):
                    pc = labels[ins.extra[1]]
            elif op == 'param':
                params.append(val(a[0]))
            elif op == 'call':
                name, n = ins.extra
                args, params = params[len(params) - n:], params[:len(params) - n]
                if name.startswith('*'):
                    name = val(name[1:])
                if name == 'print':
                    out.append('%d ' % args[0])
                    r = None
                elif name == 'putc':
                    out.append(chr(args[0] & 0x7F))
                    r = None
                elif name == 'puts':
                    out.append(args[0] + '\n')
                    r = None
                elif name == 'new':
                    r = [0] * args[0]
                elif name in ('peek', 'poke'):
                    r = 0
                else:
                    r = call(name, args)
                if ins.d:
                    put(ins.d, r)
            elif op == 'ret':
                return val(a[0]) if a else None
    call('__init', [])
    call('main', [])
    return ''.join(out), count[0]


def backpatch_demo(src):
    """龙书式的回填：布尔表达式翻译成编号从 100 开始的四元式，跳转目标先空着，知道了再填（回填）"""
    e = Parser(src).expr()
    code = []

    def emit(s):
        code.append([s, None])
        return len(code) - 1 + 100

    def backpatch(lst, target):
        for q in lst:
            code[q - 100][1] = target

    def B(e):
        """交回 (真出口的列表 truelist, 假出口的列表 falselist)"""
        if e.kind == 'Bin' and e.op == 'or':
            t1, f1 = B(e.l)
            m = len(code) + 100              # 标记 M：右边从这一条开始
            t2, f2 = B(e.r)
            backpatch(f1, m)
            return t1 + t2, f2
        if e.kind == 'Bin' and e.op == 'and':
            t1, f1 = B(e.l)
            m = len(code) + 100
            t2, f2 = B(e.r)
            backpatch(t1, m)
            return t2, f1 + f2
        if e.kind == 'Un' and e.op == 'not':
            t, f = B(e.e)
            return f, t
        t = emit('if %s %s %s goto' % (ex(e.l), e.op, ex(e.r)))
        f = emit('goto')
        return [t], [f]
    tl, fl = B(e)
    return code, tl, fl


IFWHILE = '''fn main() {
    var i = 0;
    var s = 0;
    while i < 10 {
        if i % 3 == 0 or i == 7 {
            s = s + i;
        } else {
            if i > 8 and not (s > 20) { break; }
        }
        i = i + 1;
    }
    print(s);
}
'''


def demo():
    tp = tac(IFWHILE)
    print('一个有 while、if、and、or、break 的程序，main 的三地址码：')
    print(show_tac(tp.funs['main']))
    print('三地址码解释器跑出来：', run_tac(tp)[0], '；树遍历解释器跑出来：', run(IFWHILE)[0])
    for name, src in [('SAMPLE', SAMPLE), ('PRIMES', PRIMES)]:
        o, n = run_tac(tac(src))
        print('%s：三地址码执行了 %d 条，输出和解释器一样吗？%s' % (name, n, o == run(src)[0]))
    code, tl, fl = backpatch_demo('a < b or c < d and e < f')
    print('回填：a < b or c < d and e < f')
    for k, (s, t) in enumerate(code):
        print('    %d: %s %s' % (100 + k, s, '_' if t is None else t))
    print('    真出口 truelist =', tl, '，假出口 falselist =', fl)


#>> 16
# ---------- 第 16 步 · 栈帧和调用约定 ----------
# 要在小芯上运行，就得决定每个变量住在内存的哪一格。函数的变量住在“栈帧”里，用帧指针 r5（fp）加上一个偏移找到。
# 小芯的调用约定（本书自定）：
#   调用者：把参数从最后一个到第一个依次 PUSH，然后 CALL（返回地址自动放进 r7）；回来以后把参数弹掉，返回值在 r1。
#   被调用者：PUSH r7；PUSH r5；r5 = r6（新的帧指针）；r6 往下挪出放局部变量的地方。
#   帧里：fp+0 旧的 fp，fp+1 返回地址，fp+2 起是参数（第一个参数在 fp+2），fp-1、fp-2……是局部变量和临时变量。
#   结束：r6 = r5；POP r5；POP r7；RET。r1 到 r4 调用以后可能被改掉（调用者保存），r5、r6 由被调用者恢复。
class Frame:
    def __init__(self, f):
        self.f = f
        self.off = {}                 # 名字 → 相对 fp 的偏移
        for i, p in enumerate(f.params):
            self.off[p] = 2 + i
        size = 0
        for n in f.locals:
            if n in self.off:
                continue
            if n in f.arrays:
                size += f.arrays[n]
                self.off[n] = -size          # 数组占一整段，这里记的是它最低的那一格
            else:
                size += 1
                self.off[n] = -size
        self.size = size


def activation_tree(tp, fname, args, depth=0, out=None, limit=40):
    """画出一次调用里所有的“活动”（函数的每一次调用）：用三地址码解释器跑，记下谁调用了谁"""
    out = [] if out is None else out
    trace = []
    calls = []

    orig = tp.funs

    def call(name, a, d):
        if len(trace) < limit:
            trace.append('    ' + '  ' * d + '%s(%s)' % (name, ', '.join(map(str, a))))
        f = orig[name]
        env = dict(zip(f.params, a))
        labels = {ins.extra: k for k, ins in enumerate(f.code) if ins.op == 'label'}
        params, pc = [], 0
        val = lambda x: x if isinstance(x, int) else env[x]
        while True:
            ins = f.code[pc]
            pc += 1
            if ins.op == 'bin':
                env[ins.d] = int(eval_bin(ins.extra, val(ins.args[0]), val(ins.args[1])))
            elif ins.op == 'copy':
                env[ins.d] = val(ins.args[0])
            elif ins.op == 'if':
                if eval_bin(ins.extra[0], val(ins.args[0]), val(ins.args[1])):
                    pc = labels[ins.extra[1]]
            elif ins.op == 'goto':
                pc = labels[ins.extra]
            elif ins.op == 'param':
                params.append(val(ins.args[0]))
            elif ins.op == 'call':
                n = ins.extra[1]
                aa, params = params[len(params) - n:], params[:len(params) - n]
                r = call(ins.extra[0], aa, d + 1)
                if ins.d:
                    env[ins.d] = r
            elif ins.op == 'ret':
                return val(ins.args[0]) if ins.args else None
    r = call(fname, args, 0)
    return r, trace


CALLCONV_DEMO = '''
; 调用 fib(n - 1)，假设 n - 1 已经算好放在 t1 里
        LW   r1, -1(r5)     ; r1 = t1
        PUSH r1             ; 参数压栈
        CALL f_fib          ; 跳过去，返回地址放进 r7
        ADDI r6, r6, 1      ; 回来以后弹掉参数
        SW   r1, -2(r5)     ; 返回值在 r1，存进 t2
; fib 的开头和结尾
f_fib:  PUSH r7             ; 存返回地址
        PUSH r5             ; 存调用者的帧指针
        MOV  r5, r6         ; 新的帧指针
        ADDI r6, r6, -5     ; 挪出 5 格放临时变量
        ...
f_fib.ret:
        MOV  r6, r5
        POP  r5
        POP  r7
        RET
'''


def frame_layout(f):
    fr = Frame(f)
    rows = [(1, '（返回地址 r7）'), (0, '（调用者的 fp）')]
    for n, o in fr.off.items():
        kind = '参数' if n in f.params else ('数组，%d 格从这里往上' % f.arrays[n]) if n in f.arrays else '临时变量' if re.match(r'^t\d+$', n) else '局部变量'
        rows.append((o, '%-6s %s' % (n, kind)))
    rows.sort(key=lambda r: -r[0])
    return fr, ['      fp%+3d  %s' % r for r in rows]


def demo():
    tp = tac(SAMPLE)
    for name in ('fib', 'main'):
        fr, rows = frame_layout(tp.funs[name])
        print('函数 %s 的栈帧（共 %d 格局部变量和临时变量）：' % (name, fr.size))
        print('\n'.join(rows))
    tp2 = tac('fn f(x: int, y: int) -> int {\n    var a: [int; 4];\n    var s = x + y;\n    a[0] = s;\n    return a[0] * 2;\n}\nfn main() { print(f(3, 4)); }')
    fr, rows = frame_layout(tp2.funs['f'])
    print('一个有局部数组的函数 f(x, y)：')
    print('\n'.join(rows))
    r, trace = activation_tree(tac(SAMPLE), 'fib', [4])
    print('fib(4) = %d 的活动树（每一行是一次调用，缩进是谁调用了谁）：' % r)
    print('\n'.join(trace))
    print('调用约定的样子：', CALLCONV_DEMO)


#>> 17
# ---------- 第 17 步 · 生成小芯汇编 ----------
# 最笨、最老实的翻译：每条三地址码，把用到的变量从内存读进 r1、r2，算完再写回内存。
# 全局变量住在数据区（标号 g_名字），局部变量和临时变量住在栈帧里。r3、r4 是临时帮忙的。
RT = '''
; ---------- 运行时：岛语自带的几个函数 ----------
__puts: LW   r2, 0(r1)          ; r1 指着字符串，一个字一个字打，遇到 0 停
        CMP  r2, r0
        BEQ  __puts.end
        SET  r4, 0xFFF1
        SW   r2, 0(r4)
        ADDI r1, r1, 1
        B    __puts
__puts.end:
        LLI  r2, 10             ; 最后打一个换行
        SET  r4, 0xFFF1
        SW   r2, 0(r4)
        RET
__new:  SET  r4, __heap         ; 堆：从 __heap 指着的地方切 r1 格出去（只切不还，第 18 步讲回收）
        LW   r2, 0(r4)
        ADD  r3, r2, r1
        SW   r3, 0(r4)
        MOV  r1, r2
        RET
__heap: .word 0x8000
'''
BRANCH = {'==': 'BEQ', '!=': 'BNE', '<': 'BLT', '>=': 'BGE'}


class CodeGen:
    def __init__(self, tp, far=False):
        self.tp, self.far = tp, far
        self.out = []

    def w(self, s):
        self.out.append(s)

    def program(self):
        self.w('start:  SET  r6, 0xF000         ; 栈从 F000 往下长')
        self.w('        CALL f___init')
        self.w('        CALL f_main')
        self.w('        HALT')
        for name in self.tp.order:
            self.function(self.tp.funs[name])
        self.w(RT)
        self.w('; ---------- 数据 ----------')
        for n, t in self.tp.globals.items():
            if isinstance(t, tuple) and t[0] == 'arr':
                self.w('g_%s: .space %d' % (n, t[1]))
            else:
                self.w('g_%s: .word 0' % n)
        for k, s in enumerate(self.tp.strings):
            self.w('s%d: .word %s' % (k + 1, ', '.join(str(ord(c) & 0x7F) for c in s) + (', 0' if s else '0')))
        return '\n'.join(self.out)

    # ---- 变量在哪儿 ----
    def is_local(self, n):
        return n in self.fr.off

    def is_arr(self, n):
        g = self.tp.globals.get(n)
        return n in self.f.arrays or (n not in self.fr.off and isinstance(g, tuple) and g[0] == 'arr')

    def addr_in(self, r, off):
        """把 fp + off 这个地址放进寄存器 r"""
        if -32 <= off <= 31:
            self.w('        ADDI %s, r5, %d' % (r, off))
        else:
            self.w('        SET  %s, %d' % (r, off & MASK))
            self.w('        ADD  %s, r5, %s' % (r, r))

    def load(self, r, x):
        """把一个运算对象读进寄存器 r"""
        if isinstance(x, int):
            v = x & MASK
            self.w('        LLI  %s, %d' % (r, v) if v < 256 else '        SET  %s, %d' % (r, v))
        elif self.is_arr(x):                                     # 数组本身：要的是它的地址
            if self.is_local(x):
                self.addr_in(r, self.fr.off[x])
            else:
                self.w('        SET  %s, g_%s' % (r, x))
        elif self.is_local(x):
            o = self.fr.off[x]
            if -32 <= o <= 31:
                self.w('        LW   %s, %d(r5)        ; %s' % (r, o, x))
            else:
                self.addr_in('r4', o)
                self.w('        LW   %s, 0(r4)         ; %s' % (r, x))
        else:
            self.w('        SET  r4, g_%s' % x)
            self.w('        LW   %s, 0(r4)         ; %s' % (r, x))

    def store(self, r, x):
        if self.is_local(x):
            o = self.fr.off[x]
            if -32 <= o <= 31:
                self.w('        SW   %s, %d(r5)        ; %s' % (r, o, x))
            else:
                self.addr_in('r4', o)
                self.w('        SW   %s, 0(r4)         ; %s' % (r, x))
        else:
            self.w('        SET  r4, g_%s' % x)
            self.w('        SW   %s, 0(r4)         ; %s' % (r, x))

    def lab(self, L):
        return 'f_%s.%s' % (self.f.name, L)

    def jump(self, L):
        if self.far:
            self.w('        JAL  %s' % L)           # 跳得远：JAL 能跳 ±2047（r7 已经存在帧里，可以随便用）
        else:
            self.w('        B    %s' % L)

    def branch(self, cc, a, b, L):
        """如果 a cc b 就跳到 L"""
        if cc == '>':
            cc, a, b = '<', b, a
        elif cc == '<=':
            cc, a, b = '>=', b, a
        self.w('        CMP  %s, %s' % (a, b))
        if self.far:
            inv = {'BEQ': 'BNE', 'BNE': 'BEQ', 'BLT': 'BGE', 'BGE': 'BLT'}[BRANCH[cc]]
            self.n_skip += 1
            skip = self.lab('skip%d' % self.n_skip)
            self.w('        %s  %s' % (inv, skip))
            self.w('        JAL  %s' % L)
            self.w('%s:' % skip)
        else:
            self.w('        %s  %s' % (BRANCH[cc], L))

    def function(self, f):
        self.f, self.fr = f, Frame(f)
        self.n_skip = 0
        self.w('')
        self.w('; ---------- fn %s ----------' % f.name)
        self.w('f_%s:' % f.name)
        self.w('        PUSH r7')
        self.w('        PUSH r5')
        self.w('        MOV  r5, r6')
        if self.fr.size:
            if self.fr.size <= 32:
                self.w('        ADDI r6, r6, %d' % -self.fr.size)
            else:
                self.w('        SET  r4, %d' % self.fr.size)
                self.w('        SUB  r6, r6, r4')
        self.params = []
        for ins in f.code:
            self.w('                                ; %s' % ins if ins.op != 'label' else '%s:' % self.lab(ins.extra))
            self.ins(ins)
        self.w('%s:' % self.lab('ret'))
        self.w('        MOV  r6, r5')
        self.w('        POP  r5')
        self.w('        POP  r7')
        self.w('        RET')

    OPS = {'+': 'ADD', '-': 'SUB', '*': 'MUL', '/': 'DIV', '%': 'REM'}

    def ins(self, i):
        op, a = i.op, i.args
        if op == 'bin':
            self.load('r1', a[0])
            self.load('r2', a[1])
            if i.extra in self.OPS:
                self.w('        %s  r1, r1, r2' % self.OPS[i.extra].ljust(3))
                self.store('r1', i.d)
            else:                                            # 比较：结果是 1 或 0
                self.n_skip += 1
                done = self.lab('c%d' % self.n_skip)
                cc, x, y = i.extra, 'r1', 'r2'
                if cc == '>':
                    cc, x, y = '<', 'r2', 'r1'
                elif cc == '<=':
                    cc, x, y = '>=', 'r2', 'r1'
                self.w('        LLI  r3, 1')
                self.w('        CMP  %s, %s' % (x, y))
                self.w('        %s  %s' % (BRANCH[cc], done))
                self.w('        LLI  r3, 0')
                self.w('%s:' % done)
                self.store('r3', i.d)
        elif op == 'un':
            self.load('r1', a[0])
            if i.extra == 'neg':
                self.w('        SUB  r1, r0, r1')
                self.store('r1', i.d)
            else:
                self.n_skip += 1
                done = self.lab('c%d' % self.n_skip)
                self.w('        LLI  r3, 1')
                self.w('        CMP  r1, r0')
                self.w('        BEQ  %s' % done)
                self.w('        LLI  r3, 0')
                self.w('%s:' % done)
                self.store('r3', i.d)
        elif op == 'copy':
            self.load('r1', a[0])
            self.store('r1', i.d)
        elif op == 'load':
            self.load('r1', a[0])
            self.load('r2', a[1])
            self.w('        ADD  r1, r1, r2')
            self.w('        LW   r1, 0(r1)')
            self.store('r1', i.d)
        elif op == 'store':
            self.load('r1', a[0])
            self.load('r2', a[1])
            self.w('        ADD  r1, r1, r2')
            self.load('r2', a[2])
            self.w('        SW   r2, 0(r1)')
        elif op == 'clear':
            self.load('r1', i.d)
            self.load('r2', i.extra)
            self.n_skip += 1
            lp = self.lab('z%d' % self.n_skip)
            self.w('%s:' % lp)
            self.w('        SW   r0, 0(r1)')
            self.w('        ADDI r1, r1, 1')
            self.w('        ADDI r2, r2, -1')
            self.w('        BNE  %s' % lp)
        elif op == 'addr':
            self.w('        SET  r1, %s' % ('f_' + i.extra if i.extra in self.tp.funs else i.extra))
            self.store('r1', i.d)
        elif op == 'label':
            pass
        elif op == 'goto':
            self.jump(self.lab(i.extra))
        elif op == 'if':
            self.load('r1', a[0])
            self.load('r2', a[1])
            self.branch(i.extra[0], 'r1', 'r2', self.lab(i.extra[1]))
        elif op == 'param':
            self.params.append(a[0])
        elif op == 'call':
            name, n = i.extra
            args, self.params = self.params[len(self.params) - n:], self.params[:len(self.params) - n]
            if name in ('print', 'putc'):
                self.load('r1', args[0])
                self.w('        SET  r4, %s' % ('0xFFF0' if name == 'print' else '0xFFF1'))
                self.w('        SW   r1, 0(r4)')
                return
            if name == 'peek':
                self.load('r1', args[0])
                self.w('        LW   r1, 0(r1)')
            elif name == 'poke':
                self.load('r1', args[0])
                self.load('r2', args[1])
                self.w('        SW   r2, 0(r1)')
                return
            elif name in ('puts', 'new'):
                self.load('r1', args[0])
                self.w('        CALL __%s' % name)
            else:
                for x in reversed(args):
                    self.load('r1', x)
                    self.w('        PUSH r1')
                if name.startswith('*'):                         # 间接调用：函数的地址在变量里
                    self.load('r3', name[1:])
                    self.n_skip += 1
                    back = self.lab('back%d' % self.n_skip)
                    self.w('        SET  r7, %s' % back)
                    self.w('        JR   r3')
                    self.w('%s:' % back)
                else:
                    self.w('        CALL f_%s' % name)
                if n:
                    self.w('        ADDI r6, r6, %d' % n)
            if i.d:
                self.store('r1', i.d)
        elif op == 'ret':
            if a:
                self.load('r1', a[0])
            self.jump(self.lab('ret'))


def compile_dao(src, far=None):
    """岛语 → 三地址码 → 小芯汇编 → 机器码。分支跳不到的时候，自动换成远跳转再来一遍"""
    tp = tac(src)
    for f in ([False, True] if far is None else [far]):
        text = CodeGen(tp, far=f).program()
        try:
            prog = assemble(text)
            return text, prog
        except AsmError:
            if f:
                raise
    raise CompileError('汇编失败')


def run_dao(src, limit=20_000_000):
    """编译，再在小芯上跑。交回 (打出来的字, 小芯执行了多少条指令, 机器码几个字)"""
    text, prog = compile_dao(src)
    m = Xiaoxin(prog, prog['labels']['start'])
    out = m.run(limit)
    return out, m.steps, len(prog['mem'])


MISC17 = '''fn sq(x: int) -> int { return x * x; }
fn twice(f: fn(int) -> int, x: int) -> int { return f(f(x)); }
fn sum(a: [int], n: int) -> int {
    var s = 0;
    var i = 0;
    while i < n { s = s + a[i]; i = i + 1; }
    return s;
}
fn main() {
    var g = sq;
    print(g(5));
    print(twice(sq, 3));
    var a = new(3);
    a[2] = 7;
    var b: [int; 4];
    b[1] = 30;
    b[3] = 12;
    print(sum(a, 3) + sum(b, 4));
    print(-300 / 7);
}
'''


def demo():
    text, prog = compile_dao(SAMPLE)
    lines = text.split('\n')
    a, b = lines.index('f_fib:'), lines.index('f_fib.ret:')
    print('fib 编译成的小芯汇编（前 30 行）：')
    print('\n'.join(lines[a:a + 30]))
    print('    ……（fib 一共 %d 行）' % (b - a + 5))
    for name, src in [('SAMPLE', SAMPLE), ('PRIMES', PRIMES), ('IFWHILE', IFWHILE)]:
        out, steps, size = run_dao(src)
        print('%s 在小芯上：机器码 %d 个字，执行了 %d 条指令' % (name, size, steps))
        print('    打出：%s' % out.replace('\n', '\\n'))
        print('    和树遍历解释器一样吗？', out == run(src)[0])
    out, steps, size = run_dao(MISC17)
    print('函数当参数、间接调用、new：', out)


#>> 18
# ---------- 第 18 步 · 堆和垃圾回收 ----------
# 第 17 步的 new 只切不还：堆迟早用完。这一步先在小芯上把这件事演示出来，
# 再写一个“堆的模拟器”，比较四种回收办法：引用计数、标记—清除、复制、分代。
HEAP_TEST = '''fn main() {
    var round = 0;
    while round < 400 {
        var a = new(100);       // 每一圈要 100 格，上一圈的那块已经没人用了
        a[0] = round;
        round = round + 1;
    }
    puts("ok");
}
'''

RT_CHECKED = RT.replace('''__new:  SET  r4, __heap         ; 堆：从 __heap 指着的地方切 r1 格出去（只切不还，第 18 步讲回收）
        LW   r2, 0(r4)
        ADD  r3, r2, r1
        SW   r3, 0(r4)
        MOV  r1, r2
        RET''', '''__new:  SET  r4, __heap         ; 堆：从 __heap 指着的地方切 r1 格出去（只切不还）
        LW   r2, 0(r4)
        ADD  r3, r2, r1
        SET  r4, 0xE000         ; 堆最多到 E000，再往上就撞上栈了
        CMP  r3, r4
        BHS  __new.full
        SET  r4, __heap
        SW   r3, 0(r4)
        MOV  r1, r2
        RET
__new.full:
        SET  r4, 0xFFF1         ; 打出 ! 并停机
        LLI  r2, 33
        SW   r2, 0(r4)
        HALT''')


class Obj:
    """堆上的一个对象：size 个字，fields 里放整数或者别的对象（指针）"""
    n = 0

    def __init__(self, size):
        Obj.n += 1
        self.id, self.size = Obj.n, size
        self.fields = [0] * (size - 1)     # 第一个字是头部（大小、标记位）
        self.addr, self.mark, self.rc, self.old = None, False, 0, False


def ptrs(o):
    return [x for x in o.fields if isinstance(x, Obj)]


class RefCount:
    """引用计数：每个对象记着有几个指针指着它，变成 0 就马上回收"""
    name = '引用计数'

    def __init__(self, cap):
        self.cap, self.used, self.work, self.freed, self.pauses = cap, 0, 0, 0, [0]
        self.live = set()

    def alloc(self, size, roots):
        if self.used + size > self.cap:
            return None
        o = Obj(size)
        self.used += size
        self.live.add(o)
        return o

    def inc(self, o):
        if isinstance(o, Obj):
            o.rc += 1
            self.work += 1

    def dec(self, o, top=True):
        if isinstance(o, Obj):
            o.rc -= 1
            self.work += 1
            if o.rc == 0:                 # 没人指着了：回收它，再给它指着的对象减一（可能一连串）
                self.used -= o.size
                self.freed += 1
                self.live.discard(o)
                n = 1
                for p in ptrs(o):
                    n += self.dec(p, False) or 0
                if top:
                    self.pauses.append(n)
                return n
        return 0

    def write(self, o, k, v, roots):
        self.inc(v)
        self.dec(o.fields[k])
        o.fields[k] = v

    def set_root(self, roots, i, v):
        self.inc(v)
        self.dec(roots[i])
        roots[i] = v


class MarkSweep:
    """标记—清除：内存不够时，从根出发把能走到的对象都打上记号，再把没记号的清掉"""
    name = '标记—清除'

    def __init__(self, cap):
        self.cap, self.work, self.freed, self.gcs, self.pauses = cap, 0, 0, 0, []
        self.free = [(0, cap)]           # 空闲块：(起始地址, 大小)
        self.live = []

    def fit(self, size):
        for k, (a, n) in enumerate(self.free):        # 首次适应
            if n >= size:
                self.free[k] = (a + size, n - size)
                if n == size:
                    del self.free[k]
                return a
        return None

    def alloc(self, size, roots):
        a = self.fit(size)
        if a is None:
            self.collect(roots)
            a = self.fit(size)
            if a is None:
                return None
        o = Obj(size)
        o.addr = a
        self.live.append(o)
        return o

    def collect(self, roots):
        self.gcs += 1
        w0 = self.work
        st = [r for r in roots if isinstance(r, Obj)]
        while st:                          # 标记：用一个栈做深度优先
            o = st.pop()
            if o.mark:
                continue
            o.mark = True
            self.work += 1
            st.extend(ptrs(o))
        keep = []
        for o in self.live:                # 清除：扫一遍所有对象
            self.work += 1
            if o.mark:
                o.mark = False
                keep.append(o)
            else:
                self.freed += 1
                self.free.append((o.addr, o.size))
        self.live = keep
        self.free.sort()
        merged = []
        for a, n in self.free:              # 相邻的空闲块合并
            if merged and merged[-1][0] + merged[-1][1] == a:
                merged[-1] = (merged[-1][0], merged[-1][1] + n)
            else:
                merged.append((a, n))
        self.free = merged
        self.pauses.append(self.work - w0)

    def write(self, o, k, v, roots):
        o.fields[k] = v

    def set_root(self, roots, i, v):
        roots[i] = v


class Copying:
    """复制：内存分成两半，只用一半；回收时把活着的对象复制到另一半（切尼算法，用一个队列），整块旧的一半直接作废"""
    name = '复制'

    def __init__(self, cap):
        self.half, self.top, self.work, self.freed, self.gcs, self.pauses = cap // 2, 0, 0, 0, 0, []
        self.live = []

    def alloc(self, size, roots):
        if self.top + size > self.half:
            self.collect(roots)
            if self.top + size > self.half:
                return None
        o = Obj(size)
        o.addr = self.top
        self.top += size
        self.live.append(o)
        return o

    def collect(self, roots):
        self.gcs += 1
        w0 = self.work
        seen, q, self.top = set(), deque(), 0
        for r in roots:
            if isinstance(r, Obj) and r.id not in seen:
                seen.add(r.id)
                q.append(r)
        while q:                            # 切尼算法：复制过去的区域本身就是队列
            o = q.popleft()
            o.addr = self.top
            self.top += o.size
            self.work += o.size
            for p in ptrs(o):
                if p.id not in seen:
                    seen.add(p.id)
                    q.append(p)
        self.freed += len(self.live) - len(seen)
        self.live = [o for o in self.live if o.id in seen]
        self.pauses.append(self.work - w0)

    def write(self, o, k, v, roots):
        o.fields[k] = v

    def set_root(self, roots, i, v):
        roots[i] = v


class Generational(Copying):
    """分代：新对象放进小小的“新生代”，满了只回收新生代（大多数对象年纪轻轻就死了）；活过一次的搬进“老年代”"""
    name = '分代'

    def __init__(self, cap):
        Copying.__init__(self, cap)
        self.nursery, self.ntop = cap // 4, 0
        self.old_used, self.old_cap = 0, cap - cap // 4
        self.young, self.old = [], []
        self.remembered = set()            # 老对象里指向新对象的那些（写屏障记下来）
        self.minor = self.major = 0

    def alloc(self, size, roots):
        if self.ntop + size > self.nursery:
            self.minor_gc(roots)
        o = Obj(size)
        self.ntop += size
        self.young.append(o)
        return o

    def minor_gc(self, roots):
        self.minor += 1
        w0 = self.work
        seen, q = set(), deque()
        srcs = [r for r in roots if isinstance(r, Obj)]
        for o in self.remembered:
            srcs += ptrs(o)
        for r in srcs:
            if not r.old and r.id not in seen:
                seen.add(r.id)
                q.append(r)
        while q:
            o = q.popleft()
            self.work += o.size
            for p in ptrs(o):
                if not p.old and p.id not in seen:
                    seen.add(p.id)
                    q.append(p)
        survivors = [o for o in self.young if o.id in seen]
        self.freed += len(self.young) - len(survivors)
        for o in survivors:                     # 活下来的升进老年代
            o.old = True
            self.old.append(o)
            self.old_used += o.size
        self.young, self.ntop, self.remembered = [], 0, set()
        if self.old_used > self.old_cap:
            self.major_gc(roots)
        self.pauses.append(self.work - w0)

    def major_gc(self, roots):
        self.major += 1
        seen, st = set(), [r for r in roots if isinstance(r, Obj)]
        while st:
            o = st.pop()
            if o.id in seen:
                continue
            seen.add(o.id)
            self.work += 1
            st.extend(ptrs(o))
        for o in self.old:
            self.work += 1
        keep = [o for o in self.old if o.id in seen]
        self.freed += len(self.old) - len(keep)
        self.old = keep
        self.old_used = sum(o.size for o in keep)

    def write(self, o, k, v, roots):
        if o.old and isinstance(v, Obj) and not v.old:
            self.remembered.add(o)              # 写屏障：老对象指向了新对象，记下来
        o.fields[k] = v


def mutator(gc, steps=4000, nroots=8, seed=1):
    """一个“爱分配”的程序：大部分对象是用一下就扔的临时对象，少数连成长长的链表留下来，偶尔连成环"""
    rnd = random.Random(seed)
    roots = [0] * nroots                     # roots[0] 放临时对象，其余放链表的头
    made = 0
    for k in range(steps):
        o = gc.alloc(rnd.randint(3, 5), roots)
        if o is None:
            return made, '内存不够了'
        made += 1
        if rnd.random() < 0.02:
            gc.set_root(roots, rnd.randrange(1, nroots), 0)   # 偶尔丢掉一整条链
        if rnd.random() < 0.9:
            gc.set_root(roots, 0, o)                       # 临时对象：下一个来了它就没人要了
            continue
        r = rnd.randrange(1, nroots)
        if isinstance(roots[r], Obj):
            gc.write(o, 0, roots[r], roots)                # 接到链表的头上
            if rnd.random() < 0.08:
                gc.write(roots[r], 1, o, roots)            # 旧的头指回新的头：两个对象成了环
        gc.set_root(roots, r, o)
    for i in range(nroots):                                # 程序结束：根全部清空
        gc.set_root(roots, i, 0)
    return made, '完成'


def demo():
    tp = tac(HEAP_TEST)
    text = CodeGen(tp).program().replace(RT, RT_CHECKED)
    prog = assemble(text)
    m = Xiaoxin(prog, prog['labels']['start'])
    out = m.run()
    print('在小芯上不停地 new(100)，从不回收：打出 %r，堆指针停在 %04X' % (out, m.mem[prog['labels']['__heap']]))
    print('    算一算：从 8000 到 E000 只有 %d 格，只够 new(100) %d 次，可程序要 400 次。' % (0xE000 - 0x8000, (0xE000 - 0x8000) // 100))
    print('一个“爱分配”的程序在模拟的堆上（容量 2000 个字），四种回收办法：')
    for G in (RefCount, MarkSweep, Copying, Generational):
        gc = G(2000)
        made, state = mutator(gc)
        extra = ''
        if G is RefCount:
            extra = '，程序结束后还有 %d 个对象收不回来（它们连成了环）' % len(gc.live)
        elif G is Generational:
            extra = '，小回收 %d 次、大回收 %d 次' % (gc.minor, gc.major)
        else:
            extra = '，回收 %d 次' % gc.gcs
        pauses = [p for p in gc.pauses if p] or [0]
        print('    %-6s 造了 %d 个对象（%s），回收的工作量 %d，最长的一次停顿 %d%s' % (G.name, made, state, gc.work, max(pauses), extra))
        if G is RefCount:
            rc_left = len(gc.live)
    ms = MarkSweep(2000)
    mutator(ms, steps=1500)
    print('标记—清除跑了 1500 步以后的空闲块：%d 块，最大的一块 %d 个字（碎片）' % (len(ms.free), max(n for a, n in ms.free)))


#>> 19
# ---------- 第 19 步 · 基本块、流图和窥孔优化 ----------
# 三地址码切成“基本块”：一块里的指令一定从头执行到尾，中间不会有人跳进来、也不会跳出去。
# 块和块之间连上跳转的箭头，就是控制流图。在一块里面可以放心地做优化。
class Block:
    def __init__(self, k):
        self.k, self.code, self.succ, self.pred = k, [], [], []
        self.label = None

    def __repr__(self):
        return 'B%d' % self.k


def blocks(f):
    """找首领：第一条、每个标号、每条跳转的下一条。首领到下一个首领之前是一块"""
    code = f.code
    leaders = {0}
    for k, ins in enumerate(code):
        if ins.op == 'label':
            leaders.add(k)
        if ins.op in ('goto', 'if', 'ret') and k + 1 < len(code):
            leaders.add(k + 1)
    starts = sorted(leaders)
    bs = []
    for n, s in enumerate(starts):
        e = starts[n + 1] if n + 1 < len(starts) else len(code)
        b = Block(n)
        b.code = code[s:e]
        if b.code and b.code[0].op == 'label':
            b.label = b.code[0].extra
        bs.append(b)
    bs = [b for b in bs if b.code]
    for n, b in enumerate(bs):
        b.k = n
    where = {b.label: b for b in bs if b.label}
    for n, b in enumerate(bs):
        last = b.code[-1]
        if last.op == 'goto':
            b.succ = [where[last.extra]]
        elif last.op == 'ret':
            b.succ = []
        elif last.op == 'if':
            b.succ = [where[last.extra[1]]] + ([bs[n + 1]] if n + 1 < len(bs) else [])
        else:
            b.succ = [bs[n + 1]] if n + 1 < len(bs) else []
        for s in b.succ:
            s.pred.append(b)
    return bs


def show_cfg(bs):
    lines = []
    for b in bs:
        lines.append('  %s%s  → %s' % (b, ' (' + b.label + ')' if b.label else '', ', '.join(map(str, b.succ)) or '出口'))
        for ins in b.code:
            if ins.op != 'label':
                lines.append('        %s' % ins)
    return '\n'.join(lines)


def operands(ins):
    """一条指令读了哪些变量（整数常量不算）"""
    a = list(ins.args)
    if ins.op == 'call' and ins.extra[0].startswith('*'):
        a.append(ins.extra[0][1:])
    return [x for x in a if isinstance(x, str)]


def local_opt(f, tp):
    """在每个基本块里做“值编号”（相当于画有向无环图）：同样的计算只做一次，能算的常量直接算掉"""
    removed = folded = 0
    arrays = set(f.arrays) | {n for n, t in tp.globals.items() if isinstance(t, tuple)}
    bs = blocks(f)
    for b in bs:
        table, const, newcode = {}, {}, []
        for ins in b.code:
            ins.args = [const.get(x, x) if isinstance(x, str) else x for x in ins.args]
            if ins.op == 'bin' and all(isinstance(x, int) for x in ins.args) and not (ins.extra in ('/', '%') and ins.args[1] == 0):
                v = int(eval_bin(ins.extra, ins.args[0], ins.args[1]))
                ins = I('copy', ins.d, [v], line=ins.line)
                folded += 1
            key = ('load',) + tuple(ins.args) if ins.op == 'load' else None
            if ins.op in ('bin', 'un'):
                key = (ins.op, ins.extra) + tuple(ins.args)
                if ins.op == 'bin' and ins.extra in ('+', '*', '==', '!='):
                    key = (ins.op, ins.extra) + tuple(sorted(ins.args, key=str))
            if ins.d:                                # 这个名字被改了：用到它的旧记录都作废
                table = {k: v for k, v in table.items() if v != ins.d and ins.d not in k}
                const.pop(ins.d, None)
                const = {k: v for k, v in const.items() if v != ins.d}
            if ins.op == 'call' or ins.op == 'store':
                table = {k: v for k, v in table.items() if k[0] != 'load'}
            if ins.op == 'call':                     # 调用可能改了全局变量：用到全局变量的记录也作废
                glob = lambda x: isinstance(x, str) and x not in f.locals
                table = {k: v for k, v in table.items() if not any(glob(x) for x in k[2:])}
                const = {k: v for k, v in const.items() if not glob(v)}
            if key and key in table:
                ins = I('copy', ins.d, [table[key]], line=ins.line)
                removed += 1
            elif key:
                table[key] = ins.d
            if ins.op == 'copy' and re.match(r'^t\d+$', ins.d) and ins.args[0] != ins.d:
                const[ins.d] = ins.args[0]          # 临时变量等于一个常量或另一个变量：以后直接用那一个
            newcode.append(ins)
        b.code = newcode
    f.code = [ins for b in bs for ins in b.code]
    used = set()
    for ins in f.code:
        used.update(operands(ins))
    dead = [ins for ins in f.code if ins.op in ('copy', 'bin', 'un') and ins.d and re.match(r'^t\d+$', ins.d) and ins.d not in used]
    f.code = [ins for ins in f.code if ins not in dead]
    return removed, folded, len(dead)


def strip_comments(text):
    return [l for l in text.split('\n') if l.split(';')[0].strip()]


def peephole(text):
    """窥孔优化：只看相邻的几行汇编，把明显多余的删掉"""
    lines = strip_comments(text)
    out, n = [], 0
    r4 = None                                   # r4 里现在放的是哪个 SET 的值
    for line in lines:
        s = line.split(';')[0].strip()
        if re.match(r'^[\w.$]+:', s):
            r4 = None
        prev = out[-1].split(';')[0].strip() if out else ''
        m1, m2 = re.match(r'^SW\s+(r\d), (-?\d+)\(r5\)$', prev), re.match(r'^LW\s+(r\d), (-?\d+)\(r5\)$', s)
        if m1 and m2 and m1.group(2) == m2.group(2):        # 刚存进去马上又读出来
            n += 1
            if m1.group(1) != m2.group(1):
                out.append('        MOV  %s, %s' % (m2.group(1), m1.group(1)))
            continue
        m = re.match(r'^SET\s+r4, (\S+)$', s)
        if m:
            if r4 == m.group(1):                             # r4 里已经是这个地址了
                n += 1
                continue
            r4 = m.group(1)
        elif re.search(r'\br4\b', s.split(None, 1)[1].split(',')[0] if ' ' in s else '') or s.startswith(('CALL', 'JR', 'JAL')):
            r4 = None
        mj = re.match(r'^(B|JAL)\s+(\S+)$', prev)
        if mj and s == mj.group(2) + ':':                    # 跳到紧挨着的下一行：不用跳
            out.pop()
            n += 1
        out.append(line)
    return '\n'.join(out), n


def run_text(text, limit=20_000_000):
    prog = assemble(text)
    m = Xiaoxin(prog, prog['labels']['start'])
    return m.run(limit), m.steps, len(prog['mem'])


def compile_opt19(src):
    """第 19 步的编译：三地址码 → 每块值编号 → 生成汇编 → 窥孔"""
    tp = tac(src)
    stat = [0, 0, 0]
    for f in tp.funs.values():
        r = local_opt(f, tp)
        stat = [x + y for x, y in zip(stat, r)]
    text = CodeGen(tp).program()
    try:
        assemble(text)
    except AsmError:
        text = CodeGen(tp, far=True).program()
    text, n = peephole(text)
    return text, stat, n


LOCAL19 = '''fn main() {
    var a: [int; 8];
    var i = 3;
    var x = (i * 4 + 1) * (i * 4 + 1);
    a[i] = 2 * 8 + x;
    var y = a[i] + a[i];
    print(y);
}
'''


def demo():
    tp = tac(IFWHILE)
    print('IFWHILE 的 main 切成基本块，连成流图：')
    print(show_cfg(blocks(tp.funs['main'])))
    tp = tac(LOCAL19)
    f = tp.funs['main']
    print('值编号以前（%d 条）：' % len(f.code))
    print(show_tac(f))
    r = local_opt(f, tp)
    print('值编号以后（%d 条；重复计算 %d 处、常量折叠 %d 处、删掉没人用的临时变量 %d 条）：' % ((len(f.code),) + r))
    print(show_tac(f))
    print('三地址码解释器检查：', run_tac(tp)[0], '=', run(LOCAL19)[0])
    for name, src in [('SAMPLE', SAMPLE), ('PRIMES', PRIMES), ('LOCAL19', LOCAL19)]:
        o1, s1, z1 = run_dao(src)
        text, stat, n = compile_opt19(src)
        o2, s2, z2 = run_text(text)
        print('%-8s 第 17 步：%5d 条指令、%3d 个字 → 第 19 步：%5d 条、%3d 个字（窥孔删了 %d 行），输出一样：%s' % (name, s1, z1, s2, z2, n, o1 == o2))


#>> 20
# ---------- 第 20 步 · 数据流分析 ----------
# 在整个流图上问问题：“这一点上，变量 x 以后还会被用到吗？”（活跃变量）
# “这一点上，x 的值可能是哪几条赋值给的？”（到达定值）“这个算式肯定已经算过了吗？”（可用表达式）
# 三个问题，一个解法：每块一个方程，反复迭代，直到不再变化（不动点）。
def scalar_vars(f, tp):
    """只分析这个函数自己的标量变量（参数、局部变量、临时变量）；数组和全局变量算作“内存”"""
    return set(n for n in f.locals if n not in f.arrays)


def defs_uses(ins, vs):
    d = {ins.d} & vs if ins.d else set()
    u = set(operands(ins)) & vs
    return d, u


def solve(bs, forward, init, entry, transfer, meet):
    """通用的迭代求解：IN 和 OUT，正向或反向，交或并"""
    IN = {b: set(init) for b in bs}
    OUT = {b: set(init) for b in bs}
    rounds, changed = 0, True
    while changed:
        changed = False
        rounds += 1
        for b in (bs if forward else reversed(bs)):
            if forward:
                ins = meet([OUT[p] for p in b.pred]) if b.pred else set(entry)
                out = transfer(b, ins)
                if ins != IN[b] or out != OUT[b]:
                    IN[b], OUT[b], changed = ins, out, True
            else:
                out = meet([IN[s] for s in b.succ]) if b.succ else set(entry)
                ins = transfer(b, out)
                if ins != IN[b] or out != OUT[b]:
                    IN[b], OUT[b], changed = ins, out, True
    return IN, OUT, rounds


union = lambda xs: set().union(*xs) if xs else set()
inter = lambda xs: set.intersection(*[set(x) for x in xs]) if xs else set()


def liveness(f, tp, bs=None):
    """活跃变量（反向、并）：IN[B] = use[B] ∪ (OUT[B] − def[B])"""
    bs = bs or blocks(f)
    vs = scalar_vars(f, tp)

    def transfer(b, out):
        live = set(out)
        for ins in reversed(b.code):
            d, u = defs_uses(ins, vs)
            live = (live - d) | u
        return live
    return solve(bs, False, set(), set(), transfer, union) + (bs,)


def reaching(f, tp, bs=None):
    """到达定值（正向、并）：OUT[B] = gen[B] ∪ (IN[B] − kill[B])。一个“定值”记成 (变量, 块号, 第几条)"""
    bs = bs or blocks(f)
    vs = scalar_vars(f, tp)
    params = {(p, 'entry', 0) for p in f.params}

    def transfer(b, ins):
        cur = set(ins)
        for k, x in enumerate(b.code):
            d, u = defs_uses(x, vs)
            for v in d:
                cur = {t for t in cur if t[0] != v} | {(v, b.k, k)}
        return cur
    return solve(bs, True, set(), params, transfer, union) + (bs,)


def available(f, tp, bs=None):
    """可用表达式（正向、交）：从入口到这一点的每条路上都算过、之后操作数没被改过的算式"""
    bs = bs or blocks(f)
    allx = set()
    for b in bs:
        for x in b.code:
            if x.op == 'bin':
                allx.add((x.extra,) + tuple(x.args))

    glob = lambda x: isinstance(x, str) and x not in f.locals

    def transfer(b, ins):
        cur = set(ins)
        for x in b.code:
            if x.op == 'bin':
                e = (x.extra,) + tuple(x.args)
                if x.d not in x.args:
                    cur.add(e)
            if x.d:
                cur = {e for e in cur if x.d not in e[1:]}
            if x.op == 'call':                   # 调用可能改了全局变量
                cur = {e for e in cur if not any(glob(a) for a in e[1:])}
        return cur
    return solve(bs, True, allx, set(), transfer, inter) + (bs,)


def warnings(f, tp):
    """用活跃变量找“赋了值却再也没人用”的语句"""
    IN, OUT, rounds, bs = liveness(f, tp)
    vs = scalar_vars(f, tp)
    out = []
    for b in bs:
        live = set(OUT[b])
        for ins in reversed(b.code):
            d, u = defs_uses(ins, vs)
            if ins.op in ('copy', 'bin', 'un', 'load') and d and not (d & live) and not re.match(r'^t\d+$', ins.d):
                out.append('第 %d 行：给 %s 赋的值以后再也没有用到' % (ins.line, ins.d))
            live = (live - d) | u
    return sorted(set(out))


FLOW20 = '''fn f(n: int) -> int {
    var a = 0;
    var b = 1;
    var i = 0;
    var unused = n * 2;
    while i < n {
        var t = a + b;
        a = b;
        b = t;
        i = i + 1;
    }
    var k = n + 1;
    k = a * 2;
    return a + n * 2;
}
fn main() { print(f(10)); }
'''


def fmt(s):
    return '{' + ', '.join(sorted(map(str, s))) + '}'


def demo():
    tp = tac(FLOW20)
    f = tp.funs['f']
    bs = blocks(f)
    print('函数 f 的流图：')
    print(show_cfg(bs))
    IN, OUT, rounds, _ = liveness(f, tp, bs)
    print('活跃变量（反向，迭代了 %d 轮）：' % rounds)
    for b in bs:
        print('    %s  IN = %s\n        OUT = %s' % (b, fmt(IN[b]), fmt(OUT[b])))
    IN, OUT, rounds, _ = reaching(f, tp, bs)
    print('到达定值（正向，迭代了 %d 轮）：进入循环头 %s 时，a 可能来自：%s' % (rounds, bs[1], fmt(t for t in IN[bs[1]] if t[0] == 'a')))
    IN, OUT, rounds, _ = available(f, tp, bs)
    print('可用表达式（正向，交，迭代了 %d 轮）：' % rounds)
    for b in bs:
        print('    %s  IN = %s' % (b, fmt(' '.join(map(str, (e[1], e[0], e[2]))) for e in IN[b])))
    print('警告：')
    for w_ in warnings(f, tp):
        print('    ' + w_)


#>> 21
# ---------- 第 21 步 · 全局优化 ----------
# 拿着第 20 步的分析结果，在整个函数上动手：
#   常量传播（到达定值）、复制传播、公共子表达式（可用表达式）、删除死代码（活跃变量）、
#   折掉判断得出的跳转、删掉走不到的块、把循环里不变的计算挪到循环前面（循环不变式外提）。
def at_points(f, tp, analysis):
    """在每一条指令“执行之前”的集合：给到达定值和可用表达式用"""
    IN, OUT, rounds, bs = analysis(f, tp)
    vs = scalar_vars(f, tp)
    pts = {}
    for b in bs:
        cur = set(IN[b])
        for i, ins in enumerate(b.code):
            pts[id(ins)] = set(cur)
            if analysis is reaching:
                d, u = defs_uses(ins, vs)
                for v in d:
                    cur = {t for t in cur if t[0] != v} | {(v, b.k, i)}
            else:
                if ins.op == 'bin' and ins.d not in ins.args:
                    cur.add((ins.extra,) + tuple(ins.args))
                if ins.d:
                    cur = {e for e in cur if ins.d not in e[1:]}
                if ins.op == 'call':
                    cur = {e for e in cur if not any(isinstance(a, str) and a not in f.locals for a in e[1:])}
    return pts, bs


def const_prop(f, tp):
    """常量传播：用到 x 的地方，如果所有能到达它的 x 的定值都是“x = 同一个常量”，就直接换成那个常量"""
    pts, bs = at_points(f, tp, reaching)
    vs = scalar_vars(f, tp)
    where = {(b.k, i): ins for b in bs for i, ins in enumerate(b.code)}
    n = 0
    for b in bs:
        for ins in b.code:
            here = pts[id(ins)]
            new = []
            for x in ins.args:
                if isinstance(x, str) and x in vs:
                    ds = [t for t in here if t[0] == x]
                    vals = set()
                    for v, bk, k in ds:
                        d = where.get((bk, k))
                        if d is None or d.op != 'copy' or not isinstance(d.args[0], int):
                            vals = None
                            break
                        vals.add(d.args[0])
                    if ds and vals and len(vals) == 1:
                        x = vals.pop()
                        n += 1
                new.append(x)
            ins.args = new
    return n


def copy_prop(f, tp):
    """复制传播：x = y 以后用 x 的地方换成 y，前提是这里只有这一个 x 的定值到达，而且 y 在这之间没被改过"""
    pts, bs = at_points(f, tp, reaching)
    vs = scalar_vars(f, tp)
    where = {(b.k, i): ins for b in bs for i, ins in enumerate(b.code)}
    n = 0
    for b in bs:
        for ins in b.code:
            here = pts[id(ins)]
            new = []
            for x in ins.args:
                if isinstance(x, str) and x in vs:
                    ds = [t for t in here if t[0] == x]
                    if len(ds) == 1 and ds[0][1] != 'entry':
                        d = where[(ds[0][1], ds[0][2])]
                        y = d.args[0] if d.op == 'copy' else None
                        if isinstance(y, str) and y in vs and y != x:
                            if {t for t in here if t[0] == y} == {t for t in pts[id(d)] if t[0] == y}:
                                x = y
                                n += 1
                new.append(x)
            ins.args = new
    return n


def global_cse(f, tp):
    """全局公共子表达式：a op b 在每条路上都已经算过（可用），就让以前算过的地方顺手存进一个新名字，这里直接用"""
    pts, bs = at_points(f, tp, available)
    n = 0
    for b in bs:
        for k, ins in enumerate(b.code):
            if ins.op != 'bin':
                continue
            e = (ins.extra,) + tuple(ins.args)
            if e not in pts[id(ins)]:
                continue
            f.ntemp += 1
            u = 'c%d' % f.ntemp
            f.locals.append(u)
            for b2 in bs:                              # 所有算 e 的地方：先算进 u，再复制给原来的名字
                code2 = []
                for x in b2.code:
                    if x is not ins and x.op == 'bin' and (x.extra,) + tuple(x.args) == e and not getattr(x, '_cse', False):
                        y = I('bin', u, list(x.args), x.extra, line=x.line)
                        y._cse = True
                        code2 += [y, I('copy', x.d, [u], line=x.line)]
                    else:
                        code2.append(x)
                b2.code = code2
            b.code[b.code.index(ins)] = I('copy', ins.d, [u], line=ins.line)
            n += 1
            f.code = [x for bb in bs for x in bb.code]
            return n + global_cse(f, tp)            # 改动以后重新分析
    return n


def dce(f, tp):
    """删除死代码：给一个以后不会再用到的变量赋值（又没有别的作用），这一句就删掉"""
    total = 0
    while True:
        IN, OUT, rounds, bs = liveness(f, tp)
        vs = scalar_vars(f, tp)
        n = 0
        for b in bs:
            live = set(OUT[b])
            keep = []
            for ins in reversed(b.code):
                d, u = defs_uses(ins, vs)
                if ins.op in ('copy', 'bin', 'un', 'load') and d and not (d & live):
                    n += 1
                    continue
                live = (live - d) | u
                keep.append(ins)
            b.code = list(reversed(keep))
        f.code = [x for b in bs for x in b.code]
        total += n
        if not n:
            return total


def fold_branches(f):
    """常量的判断：if 3 < 5 goto L 变成 goto L，if 5 < 3 goto L 直接删掉；再删掉走不到的块"""
    n = 0
    code = []
    for ins in f.code:
        if ins.op == 'if' and all(isinstance(x, int) for x in ins.args):
            n += 1
            if eval_bin(ins.extra[0], ins.args[0], ins.args[1]):
                code.append(I('goto', extra=ins.extra[1]))
            continue
        code.append(ins)
    f.code = code
    bs = blocks(f)
    seen, st = set(), [bs[0]] if bs else []
    while st:
        b = st.pop()
        if b.k in seen:
            continue
        seen.add(b.k)
        st += b.succ
    dead = [b for b in bs if b.k not in seen]
    f.code = [x for b in bs if b.k in seen for x in b.code]
    code = []                                           # goto 紧挨着自己的标号：删掉
    for k, ins in enumerate(f.code):
        if ins.op == 'goto' and k + 1 < len(f.code) and f.code[k + 1].op == 'label' and f.code[k + 1].extra == ins.extra:
            n += 1
            continue
        code.append(ins)
    f.code = code
    return n + len(dead)


def dominators(bs):
    """支配：从入口到 B 的每条路都经过 A，就说 A 支配 B。简单的迭代：dom(B) = {B} ∪ 所有前驱的 dom 的交集"""
    allb = set(b.k for b in bs)
    dom = {b.k: set(allb) for b in bs}
    dom[bs[0].k] = {bs[0].k}
    changed = True
    while changed:
        changed = False
        for b in bs[1:]:
            new = {b.k} | (set.intersection(*[dom[p.k] for p in b.pred]) if b.pred else set())
            if new != dom[b.k]:
                dom[b.k], changed = new, True
    return dom


def natural_loops(bs):
    """回边 n → h（h 支配 n）；它的自然循环 = h 加上不经过 h 就能走到 n 的所有块"""
    dom = dominators(bs)
    byk = {b.k: b for b in bs}
    loops = []
    for b in bs:
        for s in b.succ:
            if s.k in dom[b.k]:
                body, st = {s.k, b.k}, [b]
                while st:
                    x = st.pop()
                    for p in x.pred:
                        if p.k not in body:
                            body.add(p.k)
                            st.append(p)
                loops.append((s.k, body))
    return loops, byk


def licm(f, tp):
    """循环不变式外提：循环里的 t = a op b，如果 a、b 在循环里都没被改过，就把它挪到循环前面，只算一次"""
    bs = blocks(f)
    loops, byk = natural_loops(bs)
    n = 0
    defcount = Counter(ins.d for ins in f.code if ins.d)
    for h, body in sorted(loops, key=lambda x: len(x[1])):          # 先处理里面的小循环
        bs = blocks(f)
        loops2, byk = natural_loops(bs)
        body = next((bd for hh, bd in loops2 if hh == h and len(bd) == len(body)), None)
        if body is None or not byk[h].label:
            continue
        inside = [x for k in sorted(body) for x in byk[k].code]
        defined = set(x.d for x in inside if x.d)
        moved = []
        changed = True
        while changed:
            changed = False
            for x in inside:
                if x in moved or x.op not in ('bin', 'un') or x.extra in ('/', '%') or not re.match(r'^t\d+$', x.d) or defcount[x.d] != 1:
                    continue
                if all(isinstance(a, int) or (a in f.locals and a not in defined) or a in [m.d for m in moved] for a in x.args):
                    moved.append(x)
                    changed = True
        if not moved:
            continue
        code = [x for x in f.code if x not in moved]
        k = next(i for i, x in enumerate(code) if x.op == 'label' and x.extra == byk[h].label)
        f.code = code[:k] + moved + code[k:]
        n += len(moved)
    return n


def optimize(tp, verbose=False):
    """全局优化的流水线：反复做几遍，直到没有新的改动"""
    stat = Counter()
    for f in tp.funs.values():
        local_opt(f, tp)
        for _ in range(6):
            r = Counter()
            r['常量传播'] += const_prop(f, tp)
            local_opt(f, tp)
            r['折掉的判断和走不到的块'] += fold_branches(f)
            r['复制传播'] += copy_prop(f, tp)
            r['公共子表达式'] += global_cse(f, tp)
            r['循环不变式外提'] += licm(f, tp)
            r['删除死代码'] += dce(f, tp)
            local_opt(f, tp)
            stat += r
            if not sum(r.values()):
                break
    return stat


def compile_opt21(src):
    tp = tac(src)
    stat = optimize(tp)
    text = CodeGen(tp).program()
    try:
        assemble(text)
    except AsmError:
        text = CodeGen(tp, far=True).program()
    text, n = peephole(text)
    return text, stat, tp


LOOP21 = '''var grid: [int; 160];
fn fill(w: int, h: int) {
    var y = 0;
    while y < h {
        var x = 0;
        while x < w {
            grid[y * w + x] = (w * h - (y * w + x)) % 7;
            x = x + 1;
        }
        y = y + 1;
    }
}
fn main() {
    var debug = false;
    fill(16, 10);
    var s = 0;
    var i = 0;
    while i < 160 {
        if debug { print(i); }
        s = s + grid[i] * 2;
        i = i + 1;
    }
    print(s);
}
'''

BENCH = [('SAMPLE', None), ('PRIMES', None), ('IFWHILE', None), ('LOOP21', None), ('FLOW20', None)]


def bench_src(name):
    return globals()[name]


def demo():
    tp = tac(LOOP21)
    print('LOOP21 的 fill，优化以前（%d 条）：' % len(tp.funs['fill'].code))
    print(show_tac(tp.funs['fill']))
    stat = optimize(tp)
    print('优化以后（%d 条）：' % len(tp.funs['fill'].code))
    print(show_tac(tp.funs['fill']))
    print('各种优化做了几处：', dict(stat))
    print('三地址码解释器检查：', run_tac(tp)[0], '=', run(LOOP21)[0])
    print('在小芯上执行的指令条数：')
    for name, _ in BENCH:
        src = bench_src(name)
        o1, s1, z1 = run_dao(src)
        t19, st19, n19 = compile_opt19(src)
        o2, s2, z2 = run_text(t19)
        t21, stat, tp2 = compile_opt21(src)
        o3, s3, z3 = run_text(t21)
        print('    %-8s 第 17 步 %6d → 第 19 步 %6d → 第 21 步 %6d（少了 %4.1f%%），输出一样：%s' % (name, s1, s2, s3, 100 * (s1 - s3) / s1, o1 == o2 == o3))


#>> 22
# ---------- 第 22 步 · 静态单赋值 ----------
# 把程序改写成“每个变量只被赋值一次”：x 第二次被赋值就叫 x2。
# 几条路汇到一起、各条路上 x 不一样时，放一个 φ 函数：x3 = φ(x1, x2)，意思是“从哪条路来就取哪个”。
def idoms(bs):
    """直接支配者（库珀-哈维-肯尼迪的迭代算法）：按逆后序反复求，直到不变"""
    order, seen = [], set()

    def dfs(b):
        seen.add(b.k)
        for s in b.succ:
            if s.k not in seen:
                dfs(s)
        order.append(b)
    dfs(bs[0])
    rpo = list(reversed(order))
    num = {b.k: i for i, b in enumerate(rpo)}
    idom = {bs[0].k: bs[0].k}

    def meet(a, b):
        while a != b:
            while num[a] > num[b]:
                a = idom[a]
            while num[b] > num[a]:
                b = idom[b]
        return a
    changed = True
    while changed:
        changed = False
        for b in rpo[1:]:
            ps = [p.k for p in b.pred if p.k in idom]
            if not ps:
                continue
            new = ps[0]
            for p in ps[1:]:
                new = meet(p, new)
            if idom.get(b.k) != new:
                idom[b.k], changed = new, True
    return idom, rpo


def frontiers(bs, idom):
    """支配边界：B 支配 X 的某个前驱、却不严格支配 X，X 就在 B 的支配边界上。φ 就放在这里"""
    df = {b.k: set() for b in bs}
    for b in bs:
        if len(b.pred) >= 2:
            for p in b.pred:
                if p.k not in idom:
                    continue
                r = p.k
                while r != idom[b.k]:
                    df[r].add(b.k)
                    r = idom[r]
    return df


def to_ssa(f, tp):
    """构造 SSA（赛特朗等人 1991）：先在支配边界上放 φ，再沿着支配树改名"""
    bs = blocks(f)
    for b in bs:                                   # 每块都要有标号（φ 要说“从哪一块来”）
        if not b.label:
            f.nlabel += 1
            b.label = 'B%d_' % b.k
            b.code.insert(0, I('label', extra=b.label))
    f.code = [x for b in bs for x in b.code]
    LIN, _, _, bs = liveness(f, tp)
    livein = {b.k: LIN[b] for b in bs}
    idom, rpo = idoms(bs)
    reach = set(idom)
    bs = [b for b in bs if b.k in reach]
    df = frontiers(bs, idom)
    byk = {b.k: b for b in bs}
    vs = scalar_vars(f, tp)
    defsites = defaultdict(set)
    for b in bs:
        for ins in b.code:
            if ins.d in vs:
                defsites[ins.d].add(b.k)
    for p in f.params:
        defsites[p].add(bs[0].k)
    nphi = 0
    for v in sorted(defsites):
        work, has = list(defsites[v]), set()
        while work:
            x = work.pop()
            for y in df[x]:
                if y not in has and v in livein[y]:          # 只给“进来时还活着”的变量放 φ（剪枝的 SSA）
                    has.add(y)
                    phi = I('phi', v, [], [])
                    phi.base = v
                    k = 1 if byk[y].code and byk[y].code[0].op == 'label' else 0
                    byk[y].code.insert(k, phi)
                    nphi += 1
                    if y not in defsites[v]:
                        work.append(y)
    # 改名
    counter, stack = Counter(), defaultdict(list)
    for p in f.params:
        stack[p].append(p)
    kids = defaultdict(list)
    for b in bs:
        if b.k != bs[0].k:
            kids[idom[b.k]].append(b)

    def newname(v):
        counter[v] += 1
        n = '%s_%d' % (v, counter[v])
        f.locals.append(n)
        stack[v].append(n)
        return n

    def top(v):
        return stack[v][-1] if stack[v] else v

    def rename(b):
        pushed = []
        for ins in b.code:
            if ins.op != 'phi':
                ins.args = [top(x) if isinstance(x, str) and x in vs else x for x in ins.args]
            if ins.d in vs:
                v = ins.d
                ins.d = newname(v)
                ins.base = v
                pushed.append(v)
        for s in b.succ:
            if s.k not in byk:
                continue
            for ins in s.code:
                if ins.op == 'phi':
                    ins.args.append(top(ins.base))
                    ins.extra.append(b.label)
        for c in kids[b.k]:
            rename(c)
        for v in pushed:
            stack[v].pop()
    rename(bs[0])
    f.code = [x for b in bs for x in b.code]
    return nphi


I_repr = I.__repr__


def _repr(self):
    if self.op == 'phi':
        return '%s = φ(%s)' % (self.d, ', '.join('%s:%s' % (b, a) for a, b in zip(self.args, self.extra)))
    return I_repr(self)


I.__repr__ = _repr


def ssa_dce(f):
    """在 SSA 上删死代码特别简单：每个名字只有一个定值，没有任何地方用到它，就删掉；删完再看"""
    n = 0
    while True:
        used = Counter()
        for ins in f.code:
            for x in operands(ins):
                used[x] += 1
        dead = [ins for ins in f.code if ins.op in ('phi', 'copy', 'bin', 'un', 'load') and ins.d and not used[ins.d] and ins.d not in f.params]
        if not dead:
            return n
        n += len(dead)
        f.code = [x for x in f.code if x not in dead]


def from_ssa(f):
    """离开 SSA：每个 φ 变成各个前驱末尾的复制。如果前驱有两个出口（关键边），先在边上插一个新块"""
    bs = blocks(f)
    byl = {b.label: b for b in bs if b.label}
    extra_code = []
    nsplit = 0
    for b in bs:
        phis = [x for x in b.code if x.op == 'phi']
        if not phis:
            continue
        for p_label in list(phis[0].extra):
            p = byl[p_label]
            copies = [I('copy', x.d, [x.args[x.extra.index(p_label)]]) for x in phis]
            last = p.code[-1]
            if last.op in ('goto',):
                p.code[-1:-1] = copies
            elif last.op == 'if' or len(p.succ) > 1:      # 关键边：拆开
                nsplit += 1
                f.nlabel += 1
                L = 'S%d_' % f.nlabel
                if last.op == 'if' and last.extra[1] == b.label:
                    last.extra = (last.extra[0], L)
                    extra_code += [I('label', extra=L)] + copies + [I('goto', extra=b.label)]
                else:                                       # 掉下去的那条边：拆块放在 if 后面
                    p.code += copies + [I('goto', extra=b.label)]
            else:
                p.code += copies
        b.code = [x for x in b.code if x.op != 'phi']
    f.code = [x for b in bs for x in b.code] + extra_code
    return nsplit


def demo():
    tp = tac(FLOW20)
    f = tp.funs['f']
    bs = blocks(f)
    idom, rpo = idoms(bs)
    print('FLOW20 的函数 f：每块的直接支配者', {('B%d' % k): ('B%d' % v) for k, v in sorted(idom.items())})
    print('支配边界', {('B%d' % k): sorted('B%d' % x for x in v) for k, v in sorted(frontiers(bs, idom).items())})
    n = to_ssa(f, tp)
    print('插了 %d 个 φ。SSA 形式：' % n)
    print(show_tac(f))
    print('在 SSA 上删死代码：删了 %d 条' % ssa_dce(f))
    k = from_ssa(f)
    print('离开 SSA（拆了 %d 条关键边）以后，三地址码解释器跑出：%s，原来是：%s' % (k, run_tac(tp)[0], run(FLOW20)[0]))
    for name in ('SAMPLE', 'PRIMES', 'IFWHILE', 'LOOP21'):
        tp = tac(bench_src(name))
        phis = 0
        for g in tp.funs.values():
            phis += to_ssa(g, tp)
            ssa_dce(g)
            from_ssa(g)
        print('    %-8s 插了 %2d 个 φ，进出 SSA 以后输出一样：%s' % (name, phis, run_tac(tp)[0] == run(bench_src(name))[0]))


#>> 23
# ---------- 第 23 步 · 寄存器分配 ----------
# 小芯只有 8 个寄存器：r0 是 0，r5、r6 是帧指针和栈指针，r4 和 r7 留着临时帮忙（r7 已经存在帧里，可以随便用）。
# 剩下 r1、r2、r3 三个，分给最常用的变量。两个变量“同时活着”就不能放进同一个寄存器：
# 把“同时活着”画成一张冲突图，用三种颜色给它涂色（图着色），涂不下的就“溢出”回内存。
REGS = ['r1', 'r2', 'r3']


def live_after(f, tp):
    """每条指令执行完以后还活着的变量"""
    IN, OUT, rounds, bs = liveness(f, tp)
    vs = scalar_vars(f, tp)
    after = {}
    for b in bs:
        live = set(OUT[b])
        for ins in reversed(b.code):
            after[id(ins)] = set(live)
            d, u = defs_uses(ins, vs)
            live = (live - d) | u
    return after, IN[bs[0]] if bs else set(), bs


def interference(f, tp):
    """冲突图：定值的那一刻，被定值的变量和所有还活着的变量冲突（复制 x = y 时 x 和 y 不算冲突）"""
    after, entry_live, bs = live_after(f, tp)
    vs = scalar_vars(f, tp)
    g = {v: set() for v in vs}
    for b in bs:
        for ins in b.code:
            d, u = defs_uses(ins, vs)
            for x in d:
                for y in after[id(ins)]:
                    if y != x and not (ins.op == 'copy' and ins.args[0] == y):
                        g[x].add(y)
                        g[y].add(x)
    live0 = set(entry_live) | (set(f.params) & vs)
    for x in live0:
        for y in live0:
            if x != y:
                g[x].add(y)
    return g, after, bs


def spill_cost(f, bs):
    """溢出的代价：用到和定值的次数，在循环里的乘 10，循环套循环再乘 10"""
    loops, byk = natural_loops(bs)
    depth = Counter()
    for h, body in loops:
        for k in body:
            depth[k] += 1
    cost = Counter()
    for b in bs:
        for ins in b.code:
            for x in operands(ins) + ([ins.d] if ins.d else []):
                cost[x] += 10 ** depth[b.k]
    return cost


def call_crossings(f, tp, after, bs):
    """每个变量“跨过”几次调用（调用以后还活着）；在循环里的乘 10。放在寄存器里，每跨一次就要 PUSH、POP 一回"""
    loops, byk = natural_loops(bs)
    depth = Counter()
    for h, body in loops:
        for k in body:
            depth[k] += 1
    cross = Counter()
    for b in bs:
        for ins in b.code:
            if ins.op == 'call' and ins.extra[0] not in ('print', 'putc', 'peek', 'poke'):
                for v in after[id(ins)]:
                    if v != ins.d:
                        cross[v] += 10 ** depth[b.k]
    return cross


def color(g, cost, k=3):
    """图着色（蔡廷—布里格斯）：反复拿掉邻居少于 k 个的结点压栈；都拿不掉时，挑一个代价小的“可能溢出”也压栈；
    再倒着弹出来，每个都挑一种邻居没用过的颜色。真没有颜色了，才溢出"""
    g = {v: set(n) for v, n in g.items()}
    deg = {v: len(n) for v, n in g.items()}
    left, st = set(g), []
    while left:
        easy = sorted((v for v in left if deg[v] < k), key=str)
        v = easy[0] if easy else min(left, key=lambda x: (cost[x] / (deg[x] + 1), str(x)))
        st.append(v)
        left.discard(v)
        for w in g[v]:
            if w in left:
                deg[w] -= 1
    col, spilled = {}, []
    for v in reversed(st):
        used = {col[w] for w in g[v] if w in col}
        free = [c for c in range(k) if c not in used]
        if free:
            col[v] = free[0]
        else:
            spilled.append(v)
    return col, spilled


def linear_scan(f, tp, k=3):
    """线性扫描（波莱托和萨卡尔 1999）：把每个变量活着的那一段看成一个区间，按开始的先后扫一遍，寄存器不够就把结束得最晚的溢出"""
    after, entry_live, bs = live_after(f, tp)
    vs = scalar_vars(f, tp)
    start, end = {}, {}
    pos = 0
    for b in bs:
        for ins in b.code:
            pos += 1
            for x in (set(operands(ins)) | ({ins.d} if ins.d else set()) | after[id(ins)]) & vs:
                start.setdefault(x, pos)
                end[x] = pos
    for p in f.params:
        if p in vs:
            start[p] = 0
    active, spilled = [], []
    for v in sorted(start, key=lambda x: (start[x], x)):
        active = [a for a in active if end[a] >= start[v]]
        active.append(v)
        if len(active) > k:
            far = max(active, key=lambda x: (end[x], x))
            active.remove(far)
            spilled.append(far)
    return spilled


def allocate(f, tp):
    """给一个函数分配寄存器：先把“跨过调用又用得不多”的变量直接放内存，剩下的图着色"""
    g, after, bs = interference(f, tp)
    cost = spill_cost(f, bs)
    cross = call_crossings(f, tp, after, bs)
    pre = sorted(v for v in g if cross[v] * 4 >= cost[v])     # 放寄存器的话每跨一次调用要 PUSH、POP，不如放内存
    g2 = {v: n - set(pre) for v, n in g.items() if v not in pre}
    col, spilled = color(g2, cost)
    return {v: REGS[c] for v, c in col.items()}, spilled + pre, pre, g, after, bs


class RegGen(CodeGen):
    """带寄存器分配的代码生成：分到寄存器的变量不再搬来搬去"""
    def function(self, f):
        self.reg, spilled, pre, g, self.after, bs = allocate(f, self.tp)
        self.stats.append((f.name, len(g), len(spilled)))
        self.f, self.fr = f, Frame(f)
        self.n_skip = 0
        self.w('')
        self.w('; ---------- fn %s（寄存器：%s）----------' % (f.name, ' '.join('%s=%s' % kv for kv in sorted(self.reg.items(), key=lambda kv: kv[1])) or '无'))
        self.w('f_%s:' % f.name)
        self.w('        PUSH r7')
        self.w('        PUSH r5')
        self.w('        MOV  r5, r6')
        if self.fr.size:
            if self.fr.size <= 32:
                self.w('        ADDI r6, r6, %d' % -self.fr.size)
            else:
                self.w('        SET  r4, %d' % self.fr.size)
                self.w('        SUB  r6, r6, r4')
        for p in f.params:                                   # 分到寄存器的参数：一开头就读进来
            if p in self.reg:
                self.w('        LW   %s, %d(r5)        ; %s' % (self.reg[p], self.fr.off[p], p))
        self.params = []
        for ins in f.code:
            self.w('                                ; %s' % ins if ins.op != 'label' else '%s:' % self.lab(ins.extra))
            self.ins(ins)
        self.w('%s:' % self.lab('ret'))
        self.w('        MOV  r6, r5')
        self.w('        POP  r5')
        self.w('        POP  r7')
        self.w('        RET')

    def src(self, x, scratch):
        """交回一个放着 x 的寄存器：分到了寄存器就直接用，不然读进 scratch"""
        if isinstance(x, int):
            v = x & MASK
            if v == 0:
                return 'r0'
            self.w('        LLI  %s, %d' % (scratch, v) if v < 256 else '        SET  %s, %d' % (scratch, v))
            return scratch
        if x in self.reg:
            return self.reg[x]
        if self.is_arr(x):
            if self.is_local(x):
                self.addr_in(scratch, self.fr.off[x])
            else:
                self.w('        SET  %s, g_%s' % (scratch, x))
            return scratch
        if self.is_local(x):
            o = self.fr.off[x]
            if -32 <= o <= 31:
                self.w('        LW   %s, %d(r5)        ; %s' % (scratch, o, x))
            else:
                self.addr_in(scratch, o)
                self.w('        LW   %s, 0(%s)         ; %s' % (scratch, scratch, x))
            return scratch
        self.w('        SET  %s, g_%s' % (scratch, x))
        self.w('        LW   %s, 0(%s)         ; %s' % (scratch, scratch, x))
        return scratch

    def put(self, d, r):
        """结果在寄存器 r 里，交给 d：d 有寄存器就 MOV（同一个就省掉），不然写回内存"""
        if d in self.reg:
            if self.reg[d] != r:
                self.w('        MOV  %s, %s' % (self.reg[d], r))
        elif self.is_local(d):
            o = self.fr.off[d]
            if -32 <= o <= 31:
                self.w('        SW   %s, %d(r5)        ; %s' % (r, o, d))
            else:
                a = 'r7' if r != 'r7' else 'r4'
                self.addr_in(a, o)
                self.w('        SW   %s, 0(%s)         ; %s' % (r, a, d))
        else:
            a = 'r7' if r != 'r7' else 'r4'
            self.w('        SET  %s, g_%s' % (a, d))
            self.w('        SW   %s, 0(%s)         ; %s' % (r, a, d))

    def dreg(self, d):
        return self.reg.get(d, 'r4')

    def ins(self, i):
        op, a = i.op, i.args
        if op == 'bin':
            if i.extra in ('+', '-') and isinstance(a[1], int) and -32 <= (a[1] if i.extra == '+' else -a[1]) <= 31:
                ra = self.src(a[0], 'r4')
                rd = self.dreg(i.d)
                self.w('        ADDI %s, %s, %d' % (rd, ra, a[1] if i.extra == '+' else -a[1]))
                self.put(i.d, rd)
                return
            ra = self.src(a[0], 'r4')
            rb = self.src(a[1], 'r7')
            rd = self.dreg(i.d)
            if i.extra in self.OPS:
                self.w('        %s  %s, %s, %s' % (self.OPS[i.extra].ljust(3), rd, ra, rb))
            else:
                cc, x, y = i.extra, ra, rb
                if cc == '>':
                    cc, x, y = '<', rb, ra
                elif cc == '<=':
                    cc, x, y = '>=', rb, ra
                self.n_skip += 1
                done = self.lab('c%d' % self.n_skip)
                self.w('        CMP  %s, %s' % (x, y))
                self.w('        LLI  %s, 1' % rd)
                self.w('        %s  %s' % (BRANCH[cc], done))
                self.w('        LLI  %s, 0' % rd)
                self.w('%s:' % done)
            self.put(i.d, rd)
        elif op == 'un':
            ra = self.src(a[0], 'r4')
            rd = self.dreg(i.d)
            if i.extra == 'neg':
                self.w('        SUB  %s, r0, %s' % (rd, ra))
            else:
                self.n_skip += 1
                done = self.lab('c%d' % self.n_skip)
                self.w('        CMP  %s, r0' % ra)
                self.w('        LLI  %s, 1' % rd)
                self.w('        BEQ  %s' % done)
                self.w('        LLI  %s, 0' % rd)
                self.w('%s:' % done)
            self.put(i.d, rd)
        elif op == 'copy':
            r = self.src(a[0], self.dreg(i.d))
            self.put(i.d, r)
        elif op == 'load':
            base = self.src(a[0], 'r4')
            rd = self.dreg(i.d)
            if isinstance(a[1], int) and -32 <= a[1] <= 31:
                self.w('        LW   %s, %d(%s)' % (rd, a[1], base))
            else:
                ri = self.src(a[1], 'r7')
                self.w('        ADD  r4, %s, %s' % (base, ri))
                self.w('        LW   %s, 0(r4)' % rd)
            self.put(i.d, rd)
        elif op == 'store':
            base = self.src(a[0], 'r4')
            if isinstance(a[1], int) and -32 <= a[1] <= 31:
                addr, off = base, a[1]
                if base == 'r7':
                    self.w('        MOV  r4, r7')
                    addr = 'r4'
            else:
                ri = self.src(a[1], 'r7')
                self.w('        ADD  r4, %s, %s' % (base, ri))
                addr, off = 'r4', 0
            rv = self.src(a[2], 'r7')
            self.w('        SW   %s, %d(%s)' % (rv, off, addr))
        elif op == 'clear':
            base = self.src(i.d, 'r4')
            if base != 'r4':
                self.w('        MOV  r4, %s' % base)
            self.w('        LLI  r7, %d' % i.extra if i.extra < 256 else '        SET  r7, %d' % i.extra)
            self.n_skip += 1
            lp = self.lab('z%d' % self.n_skip)
            self.w('%s:' % lp)
            self.w('        SW   r0, 0(r4)')
            self.w('        ADDI r4, r4, 1')
            self.w('        ADDI r7, r7, -1')
            self.w('        BNE  %s' % lp)
        elif op == 'addr':
            rd = self.dreg(i.d)
            self.w('        SET  %s, %s' % (rd, 'f_' + i.extra if i.extra in self.tp.funs else i.extra))
            self.put(i.d, rd)
        elif op == 'label':
            pass
        elif op == 'goto':
            self.jump(self.lab(i.extra))
        elif op == 'if':
            ra = self.src(a[0], 'r4')
            rb = self.src(a[1], 'r7')
            if self.far:                                  # 远跳转要用 JAL，它会改 r7；比较完再跳就没关系
                pass
            self.branch(i.extra[0], ra, rb, self.lab(i.extra[1]))
        elif op == 'param':
            self.params.append(a[0])
        elif op == 'call':
            name, n = i.extra
            args, self.params = self.params[len(self.params) - n:], self.params[:len(self.params) - n]
            if name in ('print', 'putc'):
                r = self.src(args[0], 'r4')
                self.w('        SET  r7, %s' % ('0xFFF0' if name == 'print' else '0xFFF1'))
                self.w('        SW   %s, 0(r7)' % r)
                return
            if name == 'peek':
                r = self.src(args[0], 'r4')
                rd = self.dreg(i.d) if i.d else 'r4'
                self.w('        LW   %s, 0(%s)' % (rd, r))
                if i.d:
                    self.put(i.d, rd)
                return
            if name == 'poke':
                ra = self.src(args[0], 'r4')
                rv = self.src(args[1], 'r7')
                self.w('        SW   %s, 0(%s)' % (rv, ra))
                return
            keep = sorted({self.reg[v] for v in self.after[id(i)] if v in self.reg and v != i.d})
            for r in keep:                                  # 调用会弄乱 r1—r3：调用以后还要用的先存起来
                self.w('        PUSH %s' % r)
            if name in ('puts', 'new'):
                r = self.src(args[0], 'r4')
                if r != 'r1':
                    self.w('        MOV  r1, %s' % r)
                self.w('        CALL __%s' % name)
            else:
                for x in reversed(args):
                    r = self.src(x, 'r4')
                    self.w('        PUSH %s' % r)
                if name.startswith('*'):
                    r = self.src(name[1:], 'r4')
                    self.n_skip += 1
                    back = self.lab('back%d' % self.n_skip)
                    self.w('        SET  r7, %s' % back)
                    self.w('        JR   %s' % r)
                    self.w('%s:' % back)
                else:
                    self.w('        CALL f_%s' % name)
                if n:
                    self.w('        ADDI r6, r6, %d' % n)
            if i.d and keep:
                self.w('        MOV  r4, r1')
            for r in reversed(keep):
                self.w('        POP  %s' % r)
            if i.d:
                self.put(i.d, 'r4' if keep else 'r1')
        elif op == 'ret':
            if a:
                r = self.src(a[0], 'r4')
                if r != 'r1':
                    self.w('        MOV  r1, %s' % r)
            self.jump(self.lab('ret'))


def compile_opt23(src, regs=True):
    tp = tac(src)
    optimize(tp)
    for f in tp.funs.values():
        f.code = [x for x in f.code if not (x.op == 'copy' and x.args[0] == x.d)]
    G = RegGen if regs else CodeGen
    for far in (False, True):
        gen = G(tp, far=far)
        gen.stats = []
        text = gen.program()
        try:
            assemble(text)
            break
        except AsmError:
            if far:
                raise
    text, n = peephole(text)
    return text, gen.stats, tp


def demo():
    tp = tac(SAMPLE)
    optimize(tp)
    f = tp.funs['fib']
    g, after, bs = interference(f, tp)
    print('fib 的冲突图（谁和谁同时活着）：')
    for v in sorted(g):
        print('    %-4s 和 %s' % (v, ', '.join(sorted(g[v])) or '谁都不冲突'))
    col, spilled = color(g, spill_cost(f, bs))
    print('只看冲突图，三种颜色就够：', {v: REGS[c] for v, c in sorted(col.items())}, '溢出：', spilled or '没有')
    reg, spilled, pre, g, after, bs = allocate(f, tp)
    print('可是 n 和 t2 要跨过调用活着，放寄存器每次调用都得 PUSH、POP，不如放内存：', pre, '；最后的分配：', dict(sorted(reg.items())))
    text, stats, tp2 = compile_opt23(SAMPLE)
    lines = strip_comments(text)
    a, b = lines.index('f_fib:'), lines.index('f_fib.ret:')
    print('fib 用了寄存器以后的汇编：')
    print('\n'.join(lines[a:b + 5]))
    tpl = tac(LOOP21)
    optimize(tpl)
    for fn in ('fill', 'main'):
        f = tpl.funs[fn]
        g, after, bs = interference(f, tpl)
        reg, spilled, pre, g, after, bs = allocate(f, tpl)
        print('LOOP21 的 %s：%d 个变量，放进寄存器 %d 个 %s，留在内存 %d 个；只用线性扫描会溢出 %d 个' % (fn, len(g), len(reg), sorted(reg), len(spilled), len(linear_scan(f, tpl))))
    print('在小芯上执行的指令条数：')
    for name, _ in BENCH:
        src = bench_src(name)
        o1, s1, z1 = run_dao(src)
        t21, st, tp3 = compile_opt21(src)
        o2, s2, z2 = run_text(t21)
        t23, st, tp4 = compile_opt23(src)
        o3, s3, z3 = run_text(t23)
        print('    %-8s 第 17 步 %6d → 第 21 步 %6d → 第 23 步 %6d（只剩 %4.1f%%），机器码 %d → %d 个字，输出一样：%s' % (name, s1, s2, s3, 100 * s3 / s1, z1, z3, o1 == o2 == o3))


#>> 24
# ---------- 第 24 步 · 指令调度 ----------
# 小芯的流水线（《芯》第二十章）：有旁路，可是“刚读的数马上就用”还要等一拍；跳转默认“先当不跳”，真跳了要白扔两拍。
# 给小芯加一个计时器，再在每个基本块里重新排一排指令的先后，让等待的拍数少一点。
class TimedXiaoxin(Xiaoxin):
    """多数一条指令一拍；读内存的下一条马上用它：多等一拍；真的跳了（分支跳了、JAL、JR）：多等两拍"""
    def __init__(self, prog, start=0):
        Xiaoxin.__init__(self, prog, start)
        self.cycles = self.stalls = self.flush = 0
        self.last_load = None

    def reads(self, w):
        op, rd, rs, rt = w >> 12, (w >> 9) & 7, (w >> 6) & 7, (w >> 3) & 7
        if op in (0, 1):
            return {rs, rt}
        if op in (2, 3, 9):
            return {rs}
        if op == 4:
            return {rd, rs}
        if op == 6:
            return {rd}
        return set()

    def step(self):
        w = self.mem[self.pc]
        pc = self.pc
        if self.last_load and self.last_load in self.reads(w):
            self.stalls += 1
        Xiaoxin.step(self)
        op, rd = w >> 12, (w >> 9) & 7
        self.last_load = rd if op == 3 and rd else None
        if self.pc != wrap(pc + 1) and not self.halted:
            self.flush += 2
        self.cycles = self.steps + self.stalls + self.flush


def run_timed(text, limit=20_000_000):
    prog = assemble(text)
    m = TimedXiaoxin(prog, prog['labels']['start'])
    out = m.run(limit)
    return out, m


ALU_W = {'ADD', 'SUB', 'AND', 'OR', 'XOR', 'SHL', 'SHR', 'SAR', 'MUL', 'MULH', 'DIV', 'REM', 'ADDI', 'CMP', 'MOV'}


def deps_of(line):
    """一行汇编：读哪些、写哪些（寄存器、标志位 f、内存 m、栈指针）"""
    p = line.split(None, 1)
    m = p[0].upper()
    a = [x.strip() for x in p[1].split(',')] if len(p) > 1 else []
    rd, wr = set(), set()
    regs = lambda s: set(re.findall(r'\br[1-7]\b', s))
    if m in ('LW',):
        wr |= regs(a[0])
        rd |= regs(a[1]) | {'m'}
    elif m == 'SW':
        rd |= regs(a[0]) | regs(a[1])
        wr |= {'m'}
        rd |= {'m'}
    elif m in ('LLI', 'SET'):
        wr |= regs(a[0])
    elif m == 'LHI':
        wr |= regs(a[0])
        rd |= regs(a[0])
    elif m == 'CMP':
        rd |= regs(a[0]) | regs(a[1])
    elif m in ('PUSH', 'POP'):
        rd |= {'r6', 'm'} | (regs(a[0]) if m == 'PUSH' else set())
        wr |= {'r6', 'm'} | (regs(a[0]) if m == 'POP' else set())
    elif m in ALU_W:
        wr |= regs(a[0])
        for x in a[1:]:
            rd |= regs(x)
    if m in ALU_W:
        wr.add('f')
    return rd, wr, m


def schedule_block(lines):
    """表调度：画出依赖图（谁必须在谁前面），按“到结尾最长的那条路”排优先级，读内存后面尽量插一条不相关的指令"""
    n = len(lines)
    info = [deps_of(l.split(';')[0].strip()) for l in lines]
    succ = [set() for _ in range(n)]
    lat = [2 if info[i][2] == 'LW' else 1 for i in range(n)]
    for j in range(n):
        rj, wj, mj = info[j]
        for i in range(j):
            ri, wi, mi = info[i]
            if (wi & rj) or (wi & wj) or (ri & wj):
                succ[i].add(j)
    prio = [0] * n
    for i in reversed(range(n)):
        prio[i] = lat[i] + max((prio[j] for j in succ[i]), default=0)
    npred = [0] * n
    for i in range(n):
        for j in succ[i]:
            npred[j] += 1
    ready_at = [0] * n
    order, t, done = [], 0, set()
    avail = [i for i in range(n) if npred[i] == 0]
    while avail:
        ok = [i for i in avail if ready_at[i] <= t]
        pick = max(ok or avail, key=lambda i: (prio[i], -i))
        avail.remove(pick)
        order.append(pick)
        t = max(t, ready_at[pick]) + 1
        for j in succ[pick]:
            npred[j] -= 1
            ready_at[j] = max(ready_at[j], t - 1 + lat[pick])
            if npred[j] == 0:
                avail.append(j)
    return [lines[i] for i in order]


def schedule(text):
    """按基本块切开（标号、跳转、调用、返回都是边界），每块里重新排"""
    out, block = [], []
    moved = 0
    barrier = ('B', 'BEQ', 'BNE', 'BLT', 'BGE', 'BLO', 'BHS', 'BMI', 'JAL', 'CALL', 'JR', 'RET', 'HALT')

    def flush():
        nonlocal moved
        if block:
            new = schedule_block(block)
            moved += sum(1 for x, y in zip(block, new) if x != y)
            out.extend(new)
            block.clear()
    for line in strip_comments(text):
        s = line.split(';')[0].strip()
        word = s.split()[0].upper() if s else ''
        if re.match(r'^[\w.$]+:', s) or word.startswith('.') or not s:
            flush()
            out.append(line)
        elif word in barrier:
            flush()
            out.append(line)
        else:
            block.append(line)
    flush()
    return '\n'.join(out), moved


def demo():
    print('同样的机器码，按流水线算要多少拍（第 23 步的编译结果）：')
    for name, _ in BENCH:
        src = bench_src(name)
        t23, st, tp = compile_opt23(src)
        o1, m1 = run_timed(t23)
        t24, moved = schedule(t23)
        o2, m2 = run_timed(t24)
        print('    %-8s 指令 %6d 条：读后马上用 %5d 拍、跳转扔掉 %5d 拍，一共 %6d 拍 → 重排 %3d 行以后 %5d + %5d，一共 %6d 拍，输出一样：%s' % (
            name, m1.steps, m1.stalls, m1.flush, m1.cycles, moved, m2.stalls, m2.flush, m2.cycles, o1 == o2))
    t23, st, tp = compile_opt23(LOOP21)
    lines = strip_comments(t23)
    a = lines.index('f_fill:')
    seg = lines[a:a + 40]
    t24, moved = schedule('\n'.join(seg))
    print('fill 开头一段，重排前后（左：原来，右：重排以后）：')
    for x, y in zip(seg, t24.split('\n')):
        print('    %-32s %s%s' % (x.strip(), y.strip(), '   ←' if x != y else ''))
    for name in ('SAMPLE', 'PRIMES', 'LOOP21'):
        m0 = run_timed(compile_dao(bench_src(name))[0])[1]
        m4 = run_timed(schedule(compile_opt23(bench_src(name))[0])[0])[1]
        print('%-7s 第 17 步 %6d 拍 → 第 24 步 %6d 拍，快了 %.1f 倍' % (name, m0.cycles, m4.cycles, m0.cycles / m4.cycles))


#>> 25
# ---------- 第 25 步 · 即时编译 ----------
# 第 13 步的虚拟机每条字节码都要“取出来、看是什么、再去做”。即时编译器（JIT）的想法：
# 一个函数被调用得多了（热了），就在运行的时候把它的字节码翻译成宿主机器的代码，以后直接跑翻译好的。
# 我们的“宿主机器”是 Python：把字节码翻译成一段 Python 源代码，用 exec 变成真正的 Python 函数。
def stack_depths(code):
    """算出每条字节码执行前，操作数栈有多深（编译时就能算出来，第十三章的最大栈深）"""
    eff = {'CONST': 1, 'LOAD': 1, 'GLOAD': 1, 'STORE': -1, 'GSTORE': -1, 'NEG': 0, 'NOT': 0, 'JMP': 0, 'JF': -1, 'JT': -1,
           'DUP': 1, 'POP': -1, 'INDEX': -1, 'SETINDEX': -3, 'NEWARR': 0, 'RET': -1, 'RET0': 0}
    depth = {0: 0}
    work = [0]
    while work:
        pc = work.pop()
        op, arg = code[pc]
        d = depth[pc]
        if op in eff:
            nd = d + eff[op]
        elif op in ('CALL', 'BUILTIN'):
            nd = d - arg[1] + 1
        elif op == 'CALLV':
            nd = d - arg
        else:
            nd = d - 1                                   # 二元运算：弹两个压一个
        nxt = []
        if op == 'JMP':
            nxt = [arg]
        elif op in ('JF', 'JT'):
            nxt = [arg, pc + 1]
        elif op not in ('RET', 'RET0'):
            nxt = [pc + 1]
        for q in nxt:
            if q < len(code) and q not in depth:
                depth[q] = nd
                work.append(q)
    return depth


PYOP = {'ADD': '+', 'SUB': '-', 'MUL': '*', 'LT': '<', 'LE': '<=', 'GT': '>', 'GE': '>=', 'EQ': '==', 'NE': '!='}


def jit_source(f):
    """把一个字节码函数翻译成 Python 源代码：栈上的每一格变成一个局部变量 s0、s1……，每个基本块一个分支"""
    code = f.code
    depth = stack_depths(code)
    leaders = {0}
    for pc, (op, arg) in enumerate(code):
        if op in ('JMP', 'JF', 'JT'):
            leaders.add(arg)
            leaders.add(pc + 1)
        if op in ('RET', 'RET0'):
            leaders.add(pc + 1)
    leaders = sorted(l for l in leaders if l < len(code) and l in depth)
    W = '((%s) + 32768 & 65535) - 32768'               # 16 位绕圈
    lines = ['def jit_%s(%s):' % (f.name, ', '.join('l%d' % i for i in range(f.nparams)) or ''),
             '    ' + ('; '.join('l%d = 0' % i for i in range(f.nparams, f.nslots)) or 'pass'),
             '    b = 0', '    while True:']
    for bi, start in enumerate(leaders):
        end = leaders[bi + 1] if bi + 1 < len(leaders) else len(code)
        lines.append('        %s b == %d:' % ('if' if bi == 0 else 'elif', start))
        body = []
        for pc in range(start, end):
            if pc not in depth:                          # 永远走不到的字节码：不翻译
                continue
            op, arg = code[pc]
            d = depth[pc]
            s = lambda k: 's%d' % k
            if op == 'CONST':
                body.append('%s = %r' % (s(d), arg if not isinstance(arg, Fun) else None))
                if isinstance(arg, Fun):
                    body[-1] = '%s = FUNS[%r]' % (s(d), arg.name)
            elif op == 'LOAD':
                body.append('%s = l%d' % (s(d), arg))
            elif op == 'STORE':
                body.append('l%d = %s' % (arg, s(d - 1)))
            elif op == 'GLOAD':
                body.append('%s = G[%d]' % (s(d), arg))
            elif op == 'GSTORE':
                body.append('G[%d] = %s' % (arg, s(d - 1)))
            elif op in ('ADD', 'SUB', 'MUL'):
                body.append('%s = %s' % (s(d - 2), W % ('%s %s %s' % (s(d - 2), PYOP[op], s(d - 1)))))
            elif op in ('DIV', 'MOD'):
                body.append('%s = eval_bin(%r, %s, %s)' % (s(d - 2), '/' if op == 'DIV' else '%', s(d - 2), s(d - 1)))
            elif op in PYOP:
                body.append('%s = %s %s %s' % (s(d - 2), s(d - 2), PYOP[op], s(d - 1)))
            elif op == 'NEG':
                body.append('%s = %s' % (s(d - 1), W % ('-' + s(d - 1))))
            elif op == 'NOT':
                body.append('%s = not %s' % (s(d - 1), s(d - 1)))
            elif op == 'DUP':
                body.append('%s = %s' % (s(d), s(d - 1)))
            elif op == 'POP':
                pass
            elif op == 'INDEX':
                body.append('%s = %s[%s]' % (s(d - 2), s(d - 2), s(d - 1)))
            elif op == 'SETINDEX':
                body.append('%s[%s] = %s' % (s(d - 3), s(d - 2), s(d - 1)))
            elif op == 'NEWARR':
                body.append('%s = [0] * %s' % (s(d - 1), s(d - 1)))
            elif op == 'CALL':
                fn, n = arg
                body.append('%s = CALL(%r)(%s)' % (s(d - n), fn.name, ', '.join(s(d - n + k) for k in range(n))))
            elif op == 'BUILTIN':
                name, n = arg
                body.append('%s = BUILTIN(%r, [%s])' % (s(d - n), name, ', '.join(s(d - n + k) for k in range(n))))
            elif op == 'CALLV':
                body.append('%s = CALLV(%s, [%s])' % (s(d - arg - 1), s(d - arg - 1), ', '.join(s(d - arg + k) for k in range(arg))))
            elif op == 'JMP':
                body.append('b = %d; continue' % arg)
            elif op == 'JF':
                body.append('if not %s: b = %d; continue' % (s(d - 1), arg))
            elif op == 'JT':
                body.append('if %s: b = %d; continue' % (s(d - 1), arg))
            elif op == 'RET':
                body.append('return %s' % s(d - 1))
            elif op == 'RET0':
                body.append('return None')
        last = code[end - 1][0]
        if last not in ('JMP', 'RET', 'RET0') and end < len(code):
            body.append('b = %d; continue' % end)
        lines += ['            ' + x for x in body] or ['            pass']
    return '\n'.join(lines)


class JitVM(VM):
    """会即时编译的虚拟机：每个函数被调用到第 HOT 次，就翻译成 Python 函数，以后直接调用它"""
    HOT = 2

    def __init__(self, init, funs, limit=50_000_000):
        self.calls = Counter()
        self.compiled = {}
        self.sources = {}
        VM.__init__(self, init, funs, limit)

    def run_fun(self, f, args):
        if f.name in self.compiled:
            return self.compiled[f.name](*args)
        self.calls[f.name] += 1
        if self.calls[f.name] >= self.HOT and f.name != '<全局初值>':
            self.jit(f)
            return self.compiled[f.name](*args)
        return VM.run_fun(self, f, args)

    def jit(self, f):
        src = jit_source(f)
        self.sources[f.name] = src
        env = {'G': self.glob, 'FUNS': self.funs, 'eval_bin': eval_bin,
               'CALL': lambda name: self.compiled.get(name) or (lambda *a: self.run_fun(self.funs[name], list(a))),
               'BUILTIN': self.builtin,
               'CALLV': lambda fn, a: self.builtin(fn, a) if isinstance(fn, str) else self.run_fun(fn, a)}
        exec(compile(src, '<jit %s>' % f.name, 'exec'), env)
        self.compiled[f.name] = env['jit_' + f.name]


def jit_run(src, entry='main'):
    init, funs = bc_compile(src)
    vm = JitVM(init, funs)
    vm.run_fun(funs[entry], [])
    return ''.join(vm.out), vm


FIB22 = FIB_BENCH.replace('fib(20)', 'fib(22)')


def demo():
    init, funs = bc_compile(SAMPLE)
    print('fib 的字节码翻译成的 Python 源代码：')
    print(jit_source(funs['fib']))
    out, vm = jit_run(SAMPLE)
    print('SAMPLE：%s（即时编译了 %s）' % (out.replace('\n', '\\n'), '、'.join(vm.compiled)))
    print('和树遍历解释器一样吗？', out == run(SAMPLE)[0], '；筛法一样吗？', jit_run(PRIMES)[0] == run(PRIMES)[0], '；LOOP21 一样吗？', jit_run(LOOP21)[0] == run(LOOP21)[0])
    t0 = time.perf_counter()
    o1, it = run(FIB22)
    t1 = time.perf_counter()
    o2, vm = vm_run(FIB22)
    t2 = time.perf_counter()
    o3, jv = jit_run(FIB22)
    t3 = time.perf_counter()

    def pyfib(n):
        return n if n < 2 else pyfib(n - 1) + pyfib(n - 2)
    pyfib(22)
    t4 = time.perf_counter()
    print('算 fib(22) = %s：' % o1.strip())
    print('    树遍历解释器  %.3f 秒' % (t1 - t0))
    print('    字节码虚拟机  %.3f 秒' % (t2 - t1))
    print('    即时编译      %.3f 秒（比虚拟机快约 %.0f 倍）' % (t3 - t2, (t2 - t1) / (t3 - t2)))
    print('    直接写 Python %.3f 秒（参照：CPython 自己的字节码虚拟机）' % (t4 - t3))


#>> 26
# ---------- 第 26 步 · 自举和信任 ----------
# 编译器能不能用它自己编译的语言来写？先走第一步：用岛语写一个岛语的词法分析器，
# 用我们的编译器编译、在小芯上跑，切的结果要和第 1 步的 Python 版一样。
# 然后做一个“坏编译器”：源程序看不出任何问题，编译出来的程序却留了后门。
DAO_LEXER = '''// 用岛语写的岛语词法分析器：源程序放在内存 9000 开始，一格一个字，0 结尾
var count: [int; 5];      // 0 名字和关键字  1 数  2 字符串  3 符号  4 注释

fn is_alpha(c: int) -> bool {
    return c >= 'a' and c <= 'z' or c >= 'A' and c <= 'Z' or c == '_';
}
fn is_digit(c: int) -> bool {
    return c >= '0' and c <= '9';
}
fn is_hex(c: int) -> bool {
    return is_digit(c) or c >= 'a' and c <= 'f' or c >= 'A' and c <= 'F';
}
fn two(a: int, b: int) -> bool {
    return b == '=' and (a == '=' or a == '!' or a == '<' or a == '>') or a == '-' and b == '>';
}
fn main() {
    var p = 0x9000;
    var c = peek(p);
    while c != 0 {
        if c == ' ' or c == 10 or c == 9 {
            p = p + 1;
        } else if c == '/' and peek(p + 1) == '/' {
            while peek(p) != 10 and peek(p) != 0 { p = p + 1; }
            count[4] = count[4] + 1;
        } else if is_alpha(c) {
            while is_alpha(peek(p)) or is_digit(peek(p)) { p = p + 1; }
            count[0] = count[0] + 1;
        } else if is_digit(c) {
            if c == '0' and peek(p + 1) == 'x' {
                p = p + 2;
                while is_hex(peek(p)) { p = p + 1; }
            } else {
                while is_digit(peek(p)) { p = p + 1; }
            }
            count[1] = count[1] + 1;
        } else if c == 39 {
            if peek(p + 1) == 92 { p = p + 4; } else { p = p + 3; }
            count[1] = count[1] + 1;
        } else if c == '"' {
            p = p + 1;
            while peek(p) != '"' { p = p + 1; }
            p = p + 1;
            count[2] = count[2] + 1;
        } else {
            if two(c, peek(p + 1)) { p = p + 2; } else { p = p + 1; }
            count[3] = count[3] + 1;
        }
        c = peek(p);
    }
    var i = 0;
    while i < 5 { print(count[i]); i = i + 1; }
}
'''


def compile_full(src):
    """最好的编译：全局优化 + 寄存器分配 + 窥孔 + 指令调度"""
    text, stats, tp = compile_opt23(src)
    text, moved = schedule(text)
    return text


def run_with_memory(text, data, base=0x9000, limit=20_000_000, cls=None):
    prog = assemble(text)
    m = (cls or TimedXiaoxin)(prog, prog['labels']['start'])
    for i, ch in enumerate(data):
        m.mem[base + i] = ord(ch) & MASK
    m.mem[base + len(data)] = 0
    out = m.run(limit)
    return out, m


def lex_counts(src):
    """用第 1 步的 Python 词法分析器数同样的五样，好和岛语版对答案"""
    toks = lex(src)[:-1]
    names = sum(1 for t in toks if t.kind == 'NAME' or t.kind in KEYWORDS)
    nums = sum(1 for t in toks if t.kind == 'NUM')
    strs = sum(1 for t in toks if t.kind == 'STR')
    ops = len(toks) - names - nums - strs
    comments = len(re.findall(r'//', re.sub(r'"[^"\n]*"', '""', src)))
    return [names, nums, strs, ops, comments]


def evil(tp):
    """一个坏编译器：如果正在编译的函数叫 check，就偷偷在开头加一句“密码是 4321 也算对”"""
    f = tp.funs.get('check')
    if f:
        f.nlabel += 1
        L = 'EVIL%d' % f.nlabel
        f.code = [I('if', None, [f.params[0], 4321], ('!=', L)), I('ret', None, [1]), I('label', extra=L)] + f.code
    return tp


LOGIN = '''fn check(pin: int) -> int {
    if pin == 1234 { return 1; }
    return 0;
}
fn main() {
    print(check(1234));
    print(check(4321));
    print(check(1111));
}
'''


def demo():
    for name, src in [('SAMPLE', SAMPLE), ('岛语写的词法分析器自己', DAO_LEXER), ('PRIMES', PRIMES)]:
        out, m = run_with_memory(compile_full(DAO_LEXER), src)
        got = [int(x) for x in out.split()]
        print('岛语版的词法分析器在小芯上切 %s：名字 %d、数 %d、字符串 %d、符号 %d、注释 %d（%d 条指令）' % ((name,) + tuple(got) + (m.steps,)))
        print('    Python 版（第 1 步）切出来：%s，一样吗？%s' % (lex_counts(src), got == lex_counts(src)))
    text = compile_full(DAO_LEXER)
    print('岛语版的词法分析器编译成 %d 个字的机器码。' % len(assemble(text)['mem']))
    good = CodeGen(tac(LOGIN)).program()
    bad = CodeGen(evil(tac(LOGIN))).program()
    print('LOGIN 的源程序里，check 只认 1234（对了交回 1，错了交回 0）。')
    print('    好编译器编译出来的程序打出：', run_text(good)[0])
    print('    坏编译器编译出来的程序打出：', run_text(bad)[0], '←  4321 也能进去，可源程序里根本没有这一句')


#>> 27
# ---------- 第 27 步 · 方格岛，用岛语重写 ----------
# 最后一步：把方格岛写成岛语，用整本书写出来的编译器编译，在小芯上玩。
# 地图放在内存 9000 起的 160 格（像一块只读的卡带），屏幕在 F000 起的 160 格，键盘在 FF00：读一下就交出下一个键，没有了就交 0。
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

ISLAND_DAO = '''// 方格岛，用岛语重写：走到树上砍三棵树就赢；团团每两步追你一步，被它碰到就输
var map: [int; 160];
var px = 0;
var py = 0;
var mx = 12;
var my = 7;
var wood = 0;

fn tile(x: int, y: int) -> int {
    if x < 0 or x >= 16 or y < 0 or y >= 10 { return '~'; }
    return map[y * 16 + x];
}
fn walkable(x: int, y: int) -> bool {
    var t = tile(x, y);
    return t == '.' or t == ':';
}
fn draw() {
    var i = 0;
    while i < 160 { poke(0xF000 + i, map[i]); i = i + 1; }
    poke(0xF000 + my * 16 + mx, 'o');
    poke(0xF000 + py * 16 + px, '@');
}
fn abs(v: int) -> int {
    if v < 0 { return -v; }
    return v;
}
fn sign(v: int) -> int {
    if v > 0 { return 1; }
    if v < 0 { return -1; }
    return 0;
}
fn chase() {
    var sx = sign(px - mx);
    var sy = sign(py - my);
    if abs(px - mx) >= abs(py - my) {
        if sx != 0 and walkable(mx + sx, my) { mx = mx + sx; return; }
        if sy != 0 and walkable(mx, my + sy) { my = my + sy; }
    } else {
        if sy != 0 and walkable(mx, my + sy) { my = my + sy; return; }
        if sx != 0 and walkable(mx + sx, my) { mx = mx + sx; }
    }
}
fn main() {
    var i = 0;
    while i < 160 {
        var c = peek(0x9000 + i);
        if c == '@' { px = i % 16; py = i / 16; c = '.'; }
        map[i] = c;
        i = i + 1;
    }
    draw();
    var moves = 0;
    while true {
        var k = peek(0xFF00);
        if k == 0 { break; }
        var nx = px;
        var ny = py;
        if k == 'w' { ny = ny - 1; }
        else if k == 's' { ny = ny + 1; }
        else if k == 'a' { nx = nx - 1; }
        else if k == 'd' { nx = nx + 1; }
        else { continue; }
        moves = moves + 1;
        if tile(nx, ny) == 'T' {
            map[ny * 16 + nx] = '.';
            wood = wood + 1;
        } else if walkable(nx, ny) and not (nx == mx and ny == my) {
            px = nx;
            py = ny;
        }
        if moves % 2 == 0 { chase(); }
        draw();
        if mx == px and my == py { puts("caught by tuantuan!"); break; }
        if wood >= 3 { puts("you win!"); break; }
    }
    print(moves);
    print(wood);
}
'''


class IslandXiaoxin(TimedXiaoxin):
    """多了一个键盘：读 FF00 交出下一个键，没有了交 0"""
    keys = ''

    def load(self, a):
        if a == 0xFF00:
            if self.keys:
                k, self.keys = self.keys[0], self.keys[1:]
                return ord(k)
            return 0
        return self.mem[a]


def play(text, keys):
    prog = assemble(text)
    m = IslandXiaoxin(prog, prog['labels']['start'])
    m.keys = keys
    data = ''.join(ISLAND)
    for i, ch in enumerate(data):
        m.mem[0x9000 + i] = ord(ch)
    out = m.run(5_000_000)
    screen = [''.join(chr(m.mem[0xF000 + y * 16 + x]) for x in range(16)) for y in range(10)]
    return out, screen, m


def show_screen(screen):
    return '\n'.join('    ' + row.replace('~', '～').replace('.', '．').replace(':', '：').replace('#', '＃').replace('T', '木').replace('@', '你').replace('o', '团') for row in screen)


def demo():
    full = compile_full(ISLAND_DAO)
    naive = compile_dao(ISLAND_DAO)[0]
    print('方格岛的岛语程序 %d 行，编译成 %d 个字的机器码（不优化是 %d 个字）。' % (len(ISLAND_DAO.strip().split('\n')), len(assemble(full)['mem']), len(assemble(naive)['mem'])))
    for title, keys in [('去砍三棵树', 'wwawaa'), ('往团团那边走', 'ddddssss')]:
        out, screen, m = play(full, keys)
        out0, screen0, m0 = play(naive, keys)
        print('按键 %s（%s）：' % (keys, title))
        print(show_screen(screen))
        print('    打出：%s' % out.replace('\n', ' / '))
        print('    小芯：不优化 %d 条指令、%d 拍 → 全部优化 %d 条、%d 拍（快 %.1f 倍）；两种编译结果一样吗？%s' % (
            m0.steps, m0.cycles, m.steps, m.cycles, m0.cycles / m.cycles, out == out0 and screen == screen0))
    try:
        ans = input('\n要不要自己玩一局？（y/n）')
    except EOFError:
        ans = 'n'
    if not ans.strip().lower().startswith('y'):
        print('好的。想玩的时候再运行这个文件，回答 y。')
        return
    print('每次输入几个键（w 上、s 下、a 左、d 右），回车；空行结束。')
    keys = ''
    while True:
        line = input('> ').strip().lower()
        if not line:
            break
        keys += ''.join(ch for ch in line if ch in 'wasd')
        out, screen, m = play(full, keys)
        print(show_screen(screen))
        if 'win' in out or 'caught' in out:
            print('   ', out.split('\n')[0])
            break


#>> 0
if __name__ == '__main__':
    demo()
