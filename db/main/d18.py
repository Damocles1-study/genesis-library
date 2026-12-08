# 第 18 步新写的代码
# 第 18 步：等价变换。SQL 先翻译成一棵“老老实实”的关系代数树（先做积、再选择、最后投影），
# 再按等价规则改写：拆开 AND、把选择往下推、把“积 + 选择”变成连接、把投影往下推。结果不变，中间表小得多。


class Tb:
    def __init__(self, cols, rows):
        self.cols, self.rows = cols, rows


def tables18():
    return {'players': Tb(['id', 'name', 'hp', 'joined'], PLAYERS),
            'games': Tb(['id', 'player', 'day', 'score', 'steps'], more_games(3000)),
            'digs': Tb(['id', 'game', 'x', 'y', 'item'], more_digs()),
            'items': Tb(['id', 'name', 'kind', 'stack'], ITEMS)}


def conj(e):
    """把 a AND b AND c 拆成 [a, b, c]"""
    if e is None:
        return []
    if e[0] == 'bin' and e[1] == 'AND':
        return conj(e[2]) + conj(e[3])
    return [e]


def cols_of(e):
    if isinstance(e, tuple):
        if e and e[0] == 'col':
            return {e[1]}
        return set().union(*[cols_of(x) for x in e]) if e else set()
    if isinstance(e, list):
        return set().union(*[cols_of(x) for x in e]) if e else set()
    return set()


def aliases(e):
    return {c.split('.')[0] for c in cols_of(e)}


def and_all(ps):
    e = ps[0]
    for p in ps[1:]:
        e = ('bin', 'AND', e, p)
    return e


def naive_plan(q):
    t = None
    for _, name, a in q['from']:
        leaf = ('scan', name, a)
        t = leaf if t is None else ('x', t, leaf)
    if q['where'] is not None:
        t = ('σ', q['where'], t)
    return ('π', [e for e, _ in q['cols']], t)


def optimize(q, T):
    """四条规则：(1) σ 的条件拆开；(2) 只用到一张表的条件推到那张表上；
    (3) 积上面有“两边列相等”的条件，就换成连接；(4) 每张表只留上面用得到的列"""
    preds = conj(q['where'])
    order = [a for _, _, a in q['from']]
    names = {a: n for _, n, a in q['from']}
    leaf = {a: ('scan', names[a], a) for a in order}
    for p in [p for p in preds if len(aliases(p)) == 1]:
        a = aliases(p).pop()
        leaf[a] = ('σ', p, leaf[a])
    rest = [p for p in preds if len(aliases(p)) != 1]
    need = cols_of([e for e, _ in q['cols']]) | cols_of(rest)
    for a in order:                                   # 规则 (4)：投影下推
        keep = [c for c in T[names[a]].cols if a + '.' + c in need]
        leaf[a] = ('π', [('col', a + '.' + c) for c in keep], leaf[a])
    t, have = leaf[order[0]], {order[0]}
    for a in order[1:]:
        have.add(a)
        on = [p for p in rest if aliases(p) <= have]
        rest = [p for p in rest if p not in on]
        t = ('⋈', on, t, leaf[a]) if on else ('x', t, leaf[a])
    if rest:
        t = ('σ', and_all(rest), t)
    return ('π', [e for e, _ in q['cols']], t)


def plan_text(t, d=0):
    pad = '  ' * d
    k = t[0]
    if k == 'scan':
        return pad + '%s %s\n' % (t[1], t[2])
    if k == 'σ':
        return pad + 'σ ' + etext(t[1]) + '\n' + plan_text(t[2], d + 1)
    if k == 'π':
        return pad + 'π ' + ', '.join(etext(e) for e in t[1]) + '\n' + plan_text(t[2], d + 1)
    if k == 'x':
        return pad + '×\n' + plan_text(t[1], d + 1) + plan_text(t[2], d + 1)
    return pad + '⋈ ' + ' AND '.join(etext(p) for p in t[1]) + '\n' + plan_text(t[2], d + 1) + plan_text(t[3], d + 1)


def size_naive(t, T):
    """不真算，只数行数：积的行数是两边相乘"""
    k = t[0]
    if k == 'scan':
        return len(T[t[1]].rows)
    if k == 'x':
        return size_naive(t[1], T) * size_naive(t[2], T)
    return size_naive(t[-1], T)


def run_plan(t, T, log):
    """真的算一遍，log 里记下每个结点出来几行"""
    k = t[0]
    if k == 'scan':
        cols, rows = [t[2] + '.' + c for c in T[t[1]].cols], list(T[t[1]].rows)
    elif k == 'σ':
        cols, rows = run_plan(t[2], T, log)
        rows = [r for r in rows if ev(t[1], Env(cols, r)) is True]
    elif k == 'π':
        c0, r0 = run_plan(t[2], T, log)
        cols = [etext(e) for e in t[1]]
        rows = [tuple(ev(e, Env(c0, r)) for e in t[1]) for r in r0]
    elif k == 'x':
        lc, lr = run_plan(t[1], T, log)
        rc, rr = run_plan(t[2], T, log)
        cols, rows = lc + rc, [a + b for a in lr for b in rr]
    else:
        lc, lr = run_plan(t[2], T, log)
        rc, rr = run_plan(t[3], T, log)
        cols = lc + rc
        eq = [(p[2][1], p[3][1]) for p in t[1] if p[0] == 'bin' and p[1] == '=' and p[2][0] == 'col' and p[3][0] == 'col']
        lk = [(a if a in lc else b) for a, b in eq]
        rk = [(b if a in lc else a) for a, b in eq]
        table = {}
        for b in rr:                                   # 用散列连接，右边建表
            table.setdefault(tuple(b[rc.index(c)] for c in rk), []).append(b)
        rows = [a + b for a in lr for b in table.get(tuple(a[lc.index(c)] for c in lk), ())]
        rows = [r for r in rows if all(ev(p, Env(cols, r)) is True for p in t[1])]
    log.append((k, len(rows)))
    return cols, rows


SQL18 = ("SELECT p.name, g.day, d.x, d.y FROM players p, games g, digs d "
         "WHERE p.id = g.player AND g.id = d.game AND d.item = 3 AND p.name = '豆子' AND g.day <= 5")


def demo18():
    T = tables18()
    q = Parser(SQL18).select()
    print(SQL18, '\n')
    t0 = naive_plan(q)
    print('照着定义翻译的树：')
    print(plan_text(t0, 1), end='')
    print('  ← 最下面的积有 %s 行，要先造出来再筛\n' % format(size_naive(t0, T), ','))
    t1 = optimize(q, T)
    print('改写以后：')
    print(plan_text(t1, 1), end='')
    log = []
    cols, rows = run_plan(t1, T, log)
    print('  各个结点出来的行数（从下往上）：', ' '.join('%s%d' % (k, n) for k, n in log))
    print('  中间一共只产生了 %s 行；结果 %d 行' % (format(sum(n for k, n in log), ','), len(rows)))
    import sqlite3
    con = sqlite3.connect(':memory:')
    for name, tb in T.items():
        con.execute('CREATE TABLE %s (%s)' % (name, ', '.join(tb.cols)))
        con.executemany('INSERT INTO %s VALUES (%s)' % (name, ','.join('?' * len(tb.cols))), tb.rows)
    ref = con.execute(SQL18).fetchall()
    print('  和 SQLite 对答案：%s' % ('一样' if sorted(ref) == sorted(rows) else '不一样'))
    small = "SELECT p.name, g.score FROM players p, games g WHERE p.id = g.player AND g.score >= 99"
    q2 = Parser(small).select()
    for name, t in [('老老实实', naive_plan(q2)), ('改写以后', optimize(q2, T))]:
        log = []
        _, r = run_plan(t, T, log)
        print('%s：%s → 中间一共 %s 行，结果 %d 行' % (name, small if name == '老老实实' else '同一句', format(sum(n for k, n in log), ','), len(r)))


def demo():
    demo18()
