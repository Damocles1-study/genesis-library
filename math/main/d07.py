# 第 7 步新写的代码
# ---------- 第 7 步 · 团团的状态机 ----------
# 团团心里只有几种状态：睡、逛、追、逃。听到一件事（天黑、看见你、被打……），按一张表换到下一个状态。
# 这就是有限状态机。再做一台“自动机”，检查玩家打的命令写得对不对：从正则表达式自动造出来。
class FSM:
    def __init__(self, start, table):
        self.state, self.table = start, table

    def feed(self, ev):
        """收到事件 ev：表里有这一格就换状态，没有就不动"""
        self.state = self.table.get((self.state, ev), self.state)
        return self.state


TUAN = {('睡', '天黑'): '逛', ('逛', '天亮'): '睡', ('逛', '看见你'): '追', ('追', '看不见'): '逛',
        ('追', '被打'): '逃', ('逛', '被打'): '逃', ('逃', '跑远了'): '逛', ('追', '天亮'): '睡', ('逃', '天亮'): '睡'}


def dfa_run(start, accept, delta, s):
    """确定的有限自动机：一个字一个字读，读完停在接受状态就“认”"""
    q = start
    for ch in s:
        q = delta.get((q, ch))
        if q is None:
            return False
    return q in accept


# 二进制数能不能被 3 整除：状态 = 到目前为止读到的数除以 3 的余数。读一位 b，新数 = 2 × 旧数 + b
DIV3 = {(r, b): (2 * r + int(b)) % 3 for r in range(3) for b in '01'}


# 正则表达式 → 不确定的自动机（汤普森构造）。支持：字、[0-9] 这样的一类字、括号、| * + ?
class NFA:
    def __init__(self):
        self.n = 0
        self.eps = {}      # 状态 → 不读字就能去的状态
        self.edge = {}     # 状态 → [(一类字, 下一个状态)]

    def new(self):
        self.n += 1
        return self.n - 1


def regex_to_nfa(rx):
    nfa, pos = NFA(), [0]

    def peek():
        return rx[pos[0]] if pos[0] < len(rx) else None

    def frag_char(test):
        a, b = nfa.new(), nfa.new()
        nfa.edge.setdefault(a, []).append((test, b))
        return a, b

    def eps(a, b):
        nfa.eps.setdefault(a, []).append(b)

    def alt():
        a, b = cat()
        while peek() == '|':
            pos[0] += 1
            c, d = cat()
            s, t = nfa.new(), nfa.new()
            eps(s, a); eps(s, c); eps(b, t); eps(d, t)
            a, b = s, t
        return a, b

    def cat():
        first = None
        while peek() is not None and peek() not in '|)':
            f = star()
            if first is None:
                first = f
            else:
                eps(first[1], f[0]); first = (first[0], f[1])
        if first is None:                     # 空串
            s = nfa.new(); return s, s
        return first

    def star():
        a, b = atom()
        while peek() in ('*', '+', '?'):
            op = rx[pos[0]]; pos[0] += 1
            s, t = nfa.new(), nfa.new()
            eps(s, a); eps(b, t)
            if op in '*?':
                eps(s, t)
            if op in '*+':
                eps(b, a)
            a, b = s, t
        return a, b

    def atom():
        c = rx[pos[0]]; pos[0] += 1
        if c == '(':
            f = alt(); pos[0] += 1; return f
        if c == '[':
            j = rx.index(']', pos[0]); body = rx[pos[0]:j]; pos[0] = j + 1
            lo, hi = body.split('-')
            return frag_char(lambda ch, lo=lo, hi=hi: lo <= ch <= hi)
        if c == '\\':
            c = rx[pos[0]]; pos[0] += 1
        return frag_char(lambda ch, c=c: ch == c)

    start, end = alt()
    return nfa, start, end


def closure(nfa, S):
    """ε 闭包：不读字就能到的所有状态"""
    S, todo = set(S), list(S)
    while todo:
        q = todo.pop()
        for r in nfa.eps.get(q, []):
            if r not in S:
                S.add(r); todo.append(r)
    return S


def nfa_match(m, s):
    """模拟不确定的自动机：同时站在好几个状态上，一起往前走"""
    nfa, start, end = m
    cur = closure(nfa, {start})
    for ch in s:
        nxt = {t for q in cur for test, t in nfa.edge.get(q, []) if test(ch)}
        cur = closure(nfa, nxt)
        if not cur:
            return False
    return end in cur


CMD = '(go|dig|put) (n|s|e|w)( [1-9][0-9]*)?'


def demo():
    print('第 7 步 · 团团的状态机')
    t = FSM('睡', TUAN)
    evs = ['天黑', '看见你', '看不见', '看见你', '被打', '跑远了', '天亮', '看见你']
    print('\n团团听到的事和它的状态：')
    print('  睡', end='')
    for ev in evs:
        print(f' -{ev}→ {t.feed(ev)}', end='')
    print('\n  （最后一件“看见你”时它在睡觉，表里没有这一格，所以没反应）')
    print('\n能被 3 整除的二进制数：一台只有 3 个状态的自动机')
    for n in (6, 7, 9, 10, 21, 2026):
        s = to_base(n, 2)
        print(f'  {s:>12}（{n}）  自动机说 {"认" if dfa_run(0, {0}, DIV3, s) else "不认"}，n % 3 = {n % 3}')
    m = regex_to_nfa(CMD)
    print(f'\n玩家的命令要符合 {CMD}')
    print(f'  从它造出的自动机有 {m[0].n} 个状态')
    import re
    for c in ['go n', 'dig w 3', 'put s 12', 'go north', 'jump n', 'go n 0', 'dig  e']:
        a = nfa_match(m, c)
        print(f'  {c!r:<12} {"√ 合格" if a else "× 不合格"}' + ('' if a == bool(re.fullmatch(CMD, c)) else '  （和 re 不一样！）'))
