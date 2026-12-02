# 第 10 步新写的代码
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
