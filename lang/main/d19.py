# 第 19 步新写的代码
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
