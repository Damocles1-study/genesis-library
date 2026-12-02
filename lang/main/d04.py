# 第 4 步新写的代码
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
