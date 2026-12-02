# 第 6 步新写的代码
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
