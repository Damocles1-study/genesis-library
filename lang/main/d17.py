# 第 17 步新写的代码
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
