# 第 2 步新写的代码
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
