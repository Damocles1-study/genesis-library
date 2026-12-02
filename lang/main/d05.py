# 第 5 步新写的代码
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
