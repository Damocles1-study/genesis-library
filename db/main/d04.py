# 第 4 步新写的代码
# 第 4 步：分组、聚合、排序、连接、子查询。一个查询里套另一个查询，外面的行可以被里面看见。
class Env:
    """算表达式时“去哪儿找列”：先找自己这一行，找不到再去外层查询的那一行（相关子查询）"""

    def __init__(self, cols, row, outer=None, T=None, group=None):
        self.cols, self.row, self.outer, self.T, self.group = cols, row, outer, T, group

    def __call__(self, c):
        if c in self.cols:
            return self.row[self.cols.index(c)]
        if '.' not in c:
            hit = [i for i, x in enumerate(self.cols) if x.split('.')[-1] == c]
            if len(hit) == 1:
                return self.row[hit[0]]
            if len(hit) > 1:
                raise SQLError('说不清是哪张表的：' + c)
        if self.outer is not None:
            return self.outer(c)
        raise SQLError('没有这一列：' + c)


AGGS = ('COUNT', 'SUM', 'AVG', 'MIN', 'MAX')


def p_select(self):
    """SELECT … FROM … [WHERE] [GROUP BY [HAVING]] [ORDER BY] [LIMIT]，后面可以接 UNION / EXCEPT / INTERSECT"""
    self.expect('kw', 'SELECT')
    q = {'distinct': bool(self.kw('DISTINCT')), 'cols': [], 'from': [], 'where': None, 'group': [], 'having': None,
         'order': [], 'limit': None, 'setop': None}
    while True:
        if self.at('op', '*'):
            self.take(); q['cols'].append((('star', None), None))
        elif self.at('name') and self.peek(1) == ('op', '.') and self.peek(2) == ('op', '*'):
            t = self.name(); self.take(); self.take(); q['cols'].append((('star', t), None))
        else:
            e = self.expr()
            alias = self.name() if self.kw('AS') else (self.name() if self.at('name') else None)
            q['cols'].append((e, alias))
        if not self.at('op', ','):
            break
        self.take()
    if self.kw('FROM'):
        q['from'].append(self.from_item())
        while self.at('op', ','):
            self.take(); q['from'].append(self.from_item())
    if self.kw('WHERE'):
        q['where'] = self.expr()
    if self.kw('GROUP'):
        self.expect('kw', 'BY')
        q['group'].append(self.expr())
        while self.at('op', ','):
            self.take(); q['group'].append(self.expr())
        if self.kw('HAVING'):
            q['having'] = self.expr()
    op = self.kw('UNION', 'EXCEPT', 'INTERSECT')
    if op:
        if op == 'UNION' and self.kw('ALL'):
            op = 'UNION ALL'
        q['setop'] = (op, self.select())
        return q
    if self.kw('ORDER'):
        self.expect('kw', 'BY')
        while True:
            e = self.expr()
            d = self.kw('ASC', 'DESC') == 'DESC'
            q['order'].append((e, d))
            if not self.at('op', ','):
                break
            self.take()
    if self.kw('LIMIT'):
        q['limit'] = self.expect('num')[1]
    return q


def p_from_item(self):
    left = self.table_ref()
    while True:
        kind = 'LEFT' if self.kw('LEFT') else 'INNER'
        if kind == 'INNER' and not self.kw('INNER') and not self.at('kw', 'JOIN'):
            return left
        self.expect('kw', 'JOIN')
        right = self.table_ref()
        self.expect('kw', 'ON')
        left = ('join', kind, left, right, self.expr())


def p_table_ref(self):
    if self.at('op', '('):
        self.take(); sub = self.select(); self.expect('op', ')')
        self.kw('AS')
        return ('derived', sub, self.name())
    t = self.name()
    a = self.name() if self.kw('AS') else (self.name() if self.at('name') else t)
    return ('table', t, a)


def p_atom(self):
    tok = self.peek()
    if tok[0] == 'kw' and tok[1] in AGGS and self.peek(1) == ('op', '('):
        f = self.take()[1]; self.take()
        dist = bool(self.kw('DISTINCT'))
        if self.at('op', '*'):
            self.take(); arg = None
        else:
            arg = self.expr()
        self.expect('op', ')')
        return ('agg', f, arg, dist)
    if self.kw('EXISTS'):
        self.expect('op', '('); sub = self.select(); self.expect('op', ')')
        return ('exists', sub, False)
    if self.at('op', '(') and self.peek(1) == ('kw', 'SELECT'):
        self.take(); sub = self.select(); self.expect('op', ')')
        return ('sub', sub)
    if self.kw('CASE'):
        arms = []
        while self.kw('WHEN'):
            c = self.expr(); self.expect('kw', 'THEN'); arms.append((c, self.expr()))
        other = self.expr() if self.kw('ELSE') else ('val', None)
        self.expect('kw', 'END')
        return ('case', arms, other)
    if self.at('op', '?'):
        self.take()
        if not hasattr(self, 'params') or self.np >= len(self.params):
            raise SQLError('问号比给的参数多')
        v = self.params[self.np]; self.np += 1
        return ('val', v)
    return Parser._atom3(self)


def p_in_list(self, e, neg):
    self.expect('op', '(')
    if self.at('kw', 'SELECT'):
        sub = self.select(); self.expect('op', ')')
        return ('insub', e, sub, neg)
    vals = [self.expr()]
    while self.at('op', ','):
        self.take(); vals.append(self.expr())
    self.expect('op', ')')
    return ('in', e, vals, neg)


def p_not(self):
    if self.at('kw', 'NOT') and self.peek(1) == ('kw', 'EXISTS'):
        self.take(); e = self.atom()
        return ('exists', e[1], True)
    if self.kw('NOT'):
        return ('not', self.not_())
    return self.cmp()


Parser._atom3 = Parser.atom
Parser.select, Parser.from_item, Parser.table_ref = p_select, p_from_item, p_table_ref
Parser.atom, Parser.in_list, Parser.not_ = p_atom, p_in_list, p_not
_ev3 = ev


def ev(e, get):
    k = e[0]
    if k == 'agg':
        if getattr(get, 'group', None) is None:
            raise SQLError('%s(…) 只能写在 SELECT、HAVING 或 ORDER BY 里' % e[1])
        f, arg, dist = e[1], e[2], e[3]
        if arg is None:
            return len(get.group)
        vals = [ev(arg, g) for g in get.group]
        vals = [v for v in vals if v is not None]       # 聚合函数不管 NULL
        if dist:
            vals = list(dict.fromkeys(vals))
        if f == 'COUNT':
            return len(vals)
        if not vals:
            return None
        if f == 'SUM':
            return sum(vals)
        if f == 'AVG':
            return sum(vals) / len(vals)
        return min(vals) if f == 'MIN' else max(vals)
    if k == 'sub':
        cols, rows = run_select(e[1], get.T, outer=get)
        return rows[0][0] if rows else None
    if k == 'exists':
        cols, rows = run_select(e[1], get.T, outer=get)
        return (len(rows) > 0) != e[2]
    if k == 'insub':
        v = ev(e[1], get)
        cols, rows = run_select(e[2], get.T, outer=get)
        vals = [r[0] for r in rows]
        if v is None:
            return None if vals else e[3]
        hit = v in [x for x in vals if x is not None]
        r = True if hit else (None if None in vals else False)
        return (None if r is None else not r) if e[3] else r
    if k == 'case':
        for c, v in e[1]:
            if ev(c, get) is True:
                return ev(v, get)
        return ev(e[2], get)
    return _ev3(e, get)


def from_rows(item, T, outer):
    """算 FROM 里的一项：一张表、一个子查询，或者 JOIN"""
    if item[0] == 'table':
        if item[1] not in T:
            raise SQLError('没有这张表：' + item[1])
        tb = T[item[1]]
        return [item[2] + '.' + c for c in tb.cols], list(tb.rows)
    if item[0] == 'derived':
        cols, rows = run_select(item[1], T, outer)
        return [item[2] + '.' + c for c in cols], rows
    _, kind, l, r, on = item
    lc, lr = from_rows(l, T, outer)
    rc, rr = from_rows(r, T, outer)
    cols, out = lc + rc, []
    for x in lr:
        hit = False
        for y in rr:
            if ev(on, Env(cols, x + y, outer, T)) is True:
                out.append(x + y); hit = True
        if not hit and kind == 'LEFT':
            out.append(x + (None,) * len(rc))           # 左边这一行没人配：右边补 NULL
    return cols, out


def has_agg(e):
    if not isinstance(e, tuple):
        return False
    if e[0] == 'agg':
        return True
    if e[0] in ('sub', 'exists', 'insub'):
        return has_agg(e[1]) if e[0] == 'insub' else False
    return any(has_agg(x) for x in e[1:] if isinstance(x, tuple)) or \
        any(has_agg(y) for x in e[1:] if isinstance(x, list) for y in x if isinstance(y, tuple))


def sort_key(v):
    return (v is not None, isinstance(v, str), v if v is not None else 0)


def run_select(q, T, outer=None):
    cols, rows = [], [()]
    for item in q['from']:
        c, r = from_rows(item, T, outer)
        cols, rows = cols + c, [x + y for x in rows for y in r]
    envs = [Env(cols, r, outer, T) for r in rows]
    if q['where'] is not None:
        envs = [e for e in envs if ev(q['where'], e) is True]
    grouped = q['group'] or any(has_agg(e) for e, a in q['cols']) or (q['having'] is not None)
    if grouped:
        real = [c.split('.')[-1] for c in cols] + cols
        alias = {a: e for e, a in q['cols'] if a}
        q = dict(q, group=[alias[g[1]] if g[0] == 'col' and g[1] in alias and g[1] not in real else g for g in q['group']])
        groups = {}
        for e in envs:
            k = tuple(ev(g, e) for g in q['group'])
            groups.setdefault(k, []).append(e)
        if not groups and not q['group']:
            groups[()] = []                               # 没有 GROUP BY 的聚合：空表也出一行
        envs = []
        for k, members in groups.items():
            rep = members[0] if members else Env(cols, (None,) * len(cols), outer, T)
            envs.append(Env(rep.cols, rep.row, outer, T, group=members))
        if q['having'] is not None:
            envs = [e for e in envs if ev(q['having'], e) is True]
    out_cols, exprs = [], []
    for e, alias in q['cols']:
        if e[0] == 'star':
            for c in cols:
                if e[1] is None or c.split('.')[0] == e[1]:
                    out_cols.append(c.split('.')[-1]); exprs.append(('col', c))
        else:
            out_cols.append(alias or etext(e).split('.')[-1]); exprs.append(e)
    out = [(tuple(ev(x, e) for x in exprs), e) for e in envs]
    if q['distinct']:
        seen, keep = set(), []
        for r, e in out:
            if r not in seen:
                seen.add(r); keep.append((r, e))
        out = keep
    if q['setop']:
        op, q2 = q['setop']
        c2, r2 = run_select(q2, T, outer)
        a = [r for r, e in out]
        if op == 'UNION ALL':
            res = a + r2
        elif op == 'UNION':
            res = list(dict.fromkeys(a + r2))
        elif op == 'EXCEPT':
            s = set(r2); res = list(dict.fromkeys(r for r in a if r not in s))
        else:
            s = set(r2); res = list(dict.fromkeys(r for r in a if r in s))
        return out_cols, res
    for e, desc in reversed(q['order']):
        def key(pair, e=e):
            r, env = pair
            if e[0] == 'val' and isinstance(e[1], int):
                return sort_key(r[e[1] - 1])
            if e[0] == 'col' and e[1] in out_cols and e[1] not in [c.split('.')[-1] for c in cols]:
                return sort_key(r[out_cols.index(e[1])])
            return sort_key(ev(e, env))
        out.sort(key=key, reverse=desc)
    rows = [r for r, e in out]
    if q['limit'] is not None:
        rows = rows[:q['limit']]
    return out_cols, rows


def query(sql, T, params=()):
    p = Parser(sql)
    p.params, p.np = list(params), 0
    q = p.select()
    if not p.at('end') and not p.at('op', ';'):
        raise SQLError('多出来的：%s' % p.peek()[1])
    return run_select(q, T)


SQL4 = [
    ("每个人有几样东西、一共几个",
     "SELECT p.name, COUNT(*) AS 样数, SUM(v.qty) AS 个数 FROM players p JOIN inv v ON p.id = v.player GROUP BY p.name ORDER BY 个数 DESC"),
    ("平均分超过 12 的人（HAVING 筛的是组）",
     "SELECT player, COUNT(*) AS 局数, AVG(score) AS 平均 FROM games GROUP BY player HAVING AVG(score) > 12 ORDER BY 平均 DESC"),
    ("每种地形几格",
     "SELECT kind, COUNT(*) AS 格数 FROM tiles GROUP BY kind ORDER BY 格数 DESC, kind"),
    ("LEFT JOIN：做不出来的东西也列出来（COUNT(r.part) 不数空值，COUNT(*) 数）",
     "SELECT i.name, COUNT(r.part) AS 原料, COUNT(*) AS 行数 FROM items i LEFT JOIN recipes r ON i.id = r.product GROUP BY i.name ORDER BY 原料 DESC, i.name"),
    ("子查询 IN：有工具的人",
     "SELECT name FROM players WHERE id IN (SELECT player FROM inv WHERE item IN (SELECT id FROM items WHERE kind = '工具'))"),
    ("相关子查询：每个人自己的最高分那一局",
     "SELECT g.player, g.day, g.score FROM games g WHERE g.score = (SELECT MAX(score) FROM games h WHERE h.player = g.player) ORDER BY g.player"),
    ("NOT EXISTS：背包里一样吃的都没有的人",
     "SELECT name FROM players p WHERE NOT EXISTS (SELECT * FROM inv v JOIN items i ON i.id = v.item WHERE v.player = p.id AND i.kind = '食物')"),
    ("双重 NOT EXISTS（除法）：做木镐的每样原料都有的人",
     "SELECT name FROM players p WHERE NOT EXISTS (SELECT * FROM recipes r WHERE r.product = 6 AND NOT EXISTS "
     "(SELECT * FROM inv v WHERE v.player = p.id AND v.item = r.part))"),
    ("CASE：给分数分档",
     "SELECT CASE WHEN score >= 18 THEN '高' WHEN score >= 10 THEN '中' ELSE '低' END AS 档, COUNT(*) AS 局数 FROM games GROUP BY 档 ORDER BY 局数 DESC, 档"),
    ("UNION：有木头的人和有煤的人合在一起",
     "SELECT player FROM inv WHERE item = 1 UNION SELECT player FROM inv WHERE item = 3"),
]


def demo4():
    T = island_tables()
    con = sqlite_db(T)
    for title, sql in SQL4:
        cols, rows = query(sql, T)
        ref = con.execute(sql).fetchall()
        ordered = 'ORDER BY' in sql
        ok = (rows == ref) if ordered else same(rows, ref)
        print('\n【%s】\n%s' % (title, sql))
        show(cols, rows, limit=8)
        print('  和 SQLite 对答案：', '一样' if ok else '不一样！' + repr(ref))
    print('\n【NULL 是“不知道”】')
    T2 = {'t': Table('t', [('a', 'INT')], ['a'])}
    for r in [(1,), (2,)]:
        T2['t'].insert(r)
    T2['t'].rows.append((None,))                          # 偷偷塞一个 NULL（正常的主键不许这样，这里只为演示）
    for sql in ["SELECT COUNT(*), COUNT(a), SUM(a), AVG(a) FROM t", "SELECT a FROM t WHERE a <> 1",
                "SELECT a FROM t WHERE NOT (a = 1)", "SELECT a FROM t WHERE a IS NULL", "SELECT a FROM t WHERE a NOT IN (1, NULL)"]:
        cols, rows = query(sql, T2)
        print('  %-48s → %s' % (sql, rows))


def demo():
    demo4()
