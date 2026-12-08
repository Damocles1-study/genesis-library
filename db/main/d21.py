# 第 21 步新写的代码
# 第 21 步：事务和调度。一个调度是一串 (事务, 动作, 东西)：R 读、W 写、C 提交、A 撤销。
import sqlite3


def sched(text):
    """'R1(A) W1(A) R2(A) C1 C2' → [(1, 'R', 'A'), (1, 'W', 'A'), (2, 'R', 'A'), (1, 'C', None), (2, 'C', None)]"""
    out = []
    for tok in text.split():
        m = re.fullmatch(r'([RWCA])(\d+)(?:\((\w+)\))?', tok)
        out.append((int(m.group(2)), m.group(1), m.group(3)))
    return out


def sched_text(s):
    return ' '.join(a + str(t) + ('(%s)' % x if x else '') for t, a, x in s)


def txns_of(s):
    return sorted({t for t, a, x in s})


def conflict_edges(s):
    """两个动作冲突：不同的事务、同一样东西、至少一个是写。前面的事务指向后面的事务。"""
    E = {}
    for i, (ti, ai, xi) in enumerate(s):
        for tj, aj, xj in s[i + 1:]:
            if ti != tj and xi and xi == xj and 'W' in (ai, aj) and ai in 'RW' and aj in 'RW':
                E.setdefault((ti, tj), '%s%d(%s) 在 %s%d(%s) 前面' % (ai, ti, xi, aj, tj, xj))
    return E


def find_cycle(nodes, edges):
    nxt = {n: sorted(b for a, b in edges if a == n) for n in nodes}
    color, stack = {n: 0 for n in nodes}, []

    def dfs(u):
        color[u] = 1
        stack.append(u)
        for v in nxt[u]:
            if color[v] == 1:
                return stack[stack.index(v):] + [v]
            if color[v] == 0:
                c = dfs(v)
                if c:
                    return c
        color[u] = 2
        stack.pop()
        return None
    for n in nodes:
        if color[n] == 0:
            c = dfs(n)
            if c:
                return c
    return None


def topo_order(nodes, edges):
    indeg = {n: 0 for n in nodes}
    for a, b in edges:
        indeg[b] += 1
    ready, out = sorted(n for n in nodes if indeg[n] == 0), []
    while ready:
        u = ready.pop(0)
        out.append(u)
        for a, b in sorted(edges):
            if a == u:
                indeg[b] -= 1
                if indeg[b] == 0:
                    ready.append(b)
                    ready.sort()
    return out


def conflict_serializable(s):
    T, E = txns_of(s), conflict_edges(s)
    c = find_cycle(T, E)
    return (False, c) if c else (True, topo_order(T, E))


def reads_from(s):
    """每一次读，读到的是谁写的（None 表示读到最初的值）"""
    last, out = {}, []
    for t, a, x in s:
        if a == 'R':
            out.append((t, x, last.get(x)))
        elif a == 'W':
            last[x] = t
    return out, last


def view_serializable(s):
    """和某个串行顺序“读到的一样、最后写的人一样”：穷举所有顺序（只适合很小的调度）"""
    rf, final = reads_from(s)
    for order in itertools.permutations(txns_of(s)):
        ser = [op for t in order for op in s if op[0] == t]
        rf2, final2 = reads_from(ser)
        if sorted(rf, key=str) == sorted(rf2, key=str) and final == final2:
            return order
    return None


def recovery_class(s):
    """可恢复：读了别人写的，要等那人先提交才能提交。无级联：只读已经提交的。严格：没提交的写，别人不读也不写。"""
    commit = {t: i for i, (t, a, x) in enumerate(s) if a in 'CA'}
    lastw, rec, casc, strict = {}, True, True, True
    for i, (t, a, x) in enumerate(s):
        if a in 'RW' and x in lastw:
            w, wi = lastw[x]
            if w != t and commit.get(w, 10 ** 9) > i:
                strict = False
                if a == 'R':
                    casc = False
                    if commit.get(t, 10 ** 9) < commit.get(w, 10 ** 9) or (t in commit and w not in commit):
                        rec = False
        if a == 'W':
            lastw[x] = (t, i)
    return '严格' if strict else '无级联' if casc else '可恢复' if rec else '不可恢复'


def interleavings(a, b):
    n, m = len(a), len(b)
    for pos in itertools.combinations(range(n + m), m):
        s, i, j = [], 0, 0
        for k in range(n + m):
            if k in pos:
                s.append(b[j]); j += 1
            else:
                s.append(a[i]); i += 1
        yield s


def run_values(s, prog, start):
    """真的按调度算一遍：prog[t] 是事务 t 的每一步要做的事（读进局部变量，或者算出来写回去）"""
    db, local, pc = dict(start), {t: {} for t in prog}, {t: 0 for t in prog}
    for t, a, x in s:
        step = prog[t][pc[t]]
        pc[t] += 1
        if a == 'R':
            local[t][x] = db[x]
        else:
            db[x] = step(local[t])
    return db


def demo21():
    print('四个调度，画前驱图看有没有环：')
    for text in ['R1(A) W1(A) R2(A) W2(A) R1(B) W1(B) R2(B) W2(B) C1 C2',
                 'R1(A) R2(A) W1(A) W2(A) C1 C2',
                 'R1(A) W2(A) W1(A) W3(A) C1 C2 C3',
                 'R2(B) W1(A) R2(A) W1(B) C1 C2']:
        s = sched(text)
        ok, x = conflict_serializable(s)
        E = conflict_edges(s)
        print('  ' + text)
        print('    边：' + ('；'.join('T%d → T%d（%s）' % (a, b, why) for (a, b), why in sorted(E.items())) or '没有'))
        if ok:
            print('    没有环 → 冲突可串行化，等价于 ' + ' → '.join('T%d' % t for t in x))
        else:
            v = view_serializable(s)
            print('    有环 ' + ' → '.join('T%d' % t for t in x) + ' → 不是冲突可串行化' +
                  ('；但它视图可串行化，等价于 ' + ' → '.join('T%d' % t for t in v) + '（因为有“盲写”）' if v else '，也不是视图可串行化'))

    print('\n小格给豆子 5 块木头（T1），同时豆子用掉 3 块木头做木棍（T2）。A = 小格的木头 12，B = 豆子的木头 30')
    t1 = [(1, 'R', 'A'), (1, 'W', 'A'), (1, 'R', 'B'), (1, 'W', 'B')]
    t2 = [(2, 'R', 'B'), (2, 'W', 'B')]
    prog = {1: [None, lambda L: L['A'] - 5, None, lambda L: L['B'] + 5], 2: [None, lambda L: L['B'] - 3]}
    start = {'A': 12, 'B': 30}
    right = run_values(t1 + t2, prog, start)
    good = cs = both = 0
    bad = []
    for s in interleavings(t1, t2):
        r = run_values(s, prog, start)
        ok = conflict_serializable(s)[0]
        good += r == right
        cs += ok
        both += ok and r == right
        if r != right:
            bad.append((sched_text(s), r))
    print('  两个事务一共有 %d 种交错的办法；串行做完应该是 A = %d，B = %d' % (len(list(interleavings(t1, t2))), right['A'], right['B']))
    print('  结果对的 %d 种，前驱图没有环的 %d 种，两者重合 %d 种' % (good, cs, both))
    for text, r in bad[:3]:
        print('  ✗ %s → B = %d（有一个人的修改丢了）' % (text, r['B']))

    print('\n可恢复、无级联、严格：')
    for text in ['W1(A) R2(A) C2 C1', 'W1(A) R2(A) C1 C2', 'W1(A) C1 R2(A) C2', 'W1(A) W2(A) C1 C2', 'W1(A) R2(A) A1 A2']:
        print('  %-24s %s' % (text, recovery_class(sched(text))))

    print('\n真的 SQLite 里的“原子性”：转账的第二句违反约束，整个事务撤销')
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE inv (who TEXT PRIMARY KEY, qty INT CHECK (qty >= 0))')
    con.executemany('INSERT INTO inv VALUES (?, ?)', [('小格', 12), ('豆子', 30)])
    con.commit()
    try:
        with con:   # with 块：没出错就提交，出错就撤销
            con.execute("UPDATE inv SET qty = qty + 20 WHERE who = '豆子'")
            con.execute("UPDATE inv SET qty = qty - 20 WHERE who = '小格'")
    except sqlite3.IntegrityError as e:
        print('  出错：', e)
    print('  撤销以后：', con.execute('SELECT * FROM inv ORDER BY who').fetchall(), '← 豆子那 20 块也没加上')


def demo():
    demo21()
