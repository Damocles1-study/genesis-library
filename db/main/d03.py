# 第 3 步新写的代码
# 第 3 步：SQL。先切记号，再用递归下降读懂 SELECT … FROM … WHERE …，翻译成关系代数，再算。
# 为了对答案，同样的数据也放进 Python 自带的 SQLite 里跑一遍。
import sqlite3

KEYWORDS = {'SELECT', 'DISTINCT', 'FROM', 'WHERE', 'AS', 'AND', 'OR', 'NOT', 'IS', 'NULL', 'LIKE', 'IN', 'BETWEEN',
            'ORDER', 'BY', 'ASC', 'DESC', 'LIMIT', 'GROUP', 'HAVING', 'JOIN', 'ON', 'LEFT', 'INNER', 'EXISTS',
            'COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'CREATE', 'TABLE', 'PRIMARY', 'KEY', 'REFERENCES', 'UNIQUE',
            'INSERT', 'INTO', 'VALUES', 'UPDATE', 'SET', 'DELETE', 'VIEW', 'CHECK', 'DROP', 'CASCADE', 'DEFAULT',
            'UNION', 'EXCEPT', 'INTERSECT', 'ALL', 'CASE', 'WHEN', 'THEN', 'ELSE', 'END', 'INDEX', 'EXPLAIN',
            'BEGIN', 'COMMIT', 'ROLLBACK'}
TOKEN = re.compile(r"\s*(?:(--[^\n]*)|(\d+\.\d+|\d+)|('(?:[^']|'')*')|([A-Za-z_一-鿿][\w一-鿿]*)|(<>|!=|<=|>=|\|\||[(),.*=<>+\-/%;?]))")


class SQLError(Exception):
    pass


def tokenize(sql):
    out, i = [], 0
    while i < len(sql):
        m = TOKEN.match(sql, i)
        if not m or m.end() == i:
            if sql[i:].strip() == '':
                break
            raise SQLError('看不懂第 %d 个字附近：%r' % (i + 1, sql[i:i + 10]))
        i = m.end()
        cmt, num, s, word, op = m.groups()
        if cmt:
            continue
        if num:
            out.append(('num', float(num) if '.' in num else int(num)))
        elif s:
            out.append(('str', s[1:-1].replace("''", "'")))
        elif word:
            out.append(('kw', word.upper()) if word.upper() in KEYWORDS else ('name', word))
        elif op:
            out.append(('op', '<>' if op == '!=' else op))
    out.append(('end', None))
    return out


class Parser:
    """递归下降。表达式用嵌套的元组表示：('col', 名字)、('val', 值)、('bin', 运算, 左, 右)、('not', x) ……"""

    def __init__(self, sql):
        self.t = tokenize(sql)
        self.i = 0

    def peek(self, k=0):
        return self.t[self.i + k]

    def take(self):
        tok = self.t[self.i]; self.i += 1; return tok

    def at(self, kind, val=None):
        tok = self.peek()
        return tok[0] == kind and (val is None or tok[1] == val)

    def kw(self, *words):
        if self.at('kw') and self.peek()[1] in words:
            return self.take()[1]
        return None

    def expect(self, kind, val=None):
        if not self.at(kind, val):
            got = self.peek()
            raise SQLError('这里要 %s，看到的是 %s' % (val or kind, got[1] if got[1] is not None else '结尾'))
        return self.take()

    def name(self):
        return self.expect('name')[1]

    # ---------- SELECT ----------
    def select(self):
        self.expect('kw', 'SELECT')
        q = {'distinct': bool(self.kw('DISTINCT')), 'cols': [], 'from': [], 'where': None}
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
        self.expect('kw', 'FROM')
        q['from'].append(self.table_ref())
        while self.at('op', ','):
            self.take(); q['from'].append(self.table_ref())
        if self.kw('WHERE'):
            q['where'] = self.expr()
        return q

    def table_ref(self):
        t = self.name()
        a = self.name() if self.kw('AS') else (self.name() if self.at('name') else t)
        return (t, a)

    # ---------- 表达式：OR < AND < NOT < 比较 < 加减 < 乘除 < 一元 < 原子 ----------
    def expr(self):
        e = self.and_()
        while self.kw('OR'):
            e = ('bin', 'OR', e, self.and_())
        return e

    def and_(self):
        e = self.not_()
        while self.kw('AND'):
            e = ('bin', 'AND', e, self.not_())
        return e

    def not_(self):
        if self.kw('NOT'):
            return ('not', self.not_())
        return self.cmp()

    def cmp(self):
        e = self.add()
        if self.at('op') and self.peek()[1] in ('=', '<>', '<', '>', '<=', '>='):
            return ('bin', self.take()[1], e, self.add())
        if self.kw('IS'):
            neg = bool(self.kw('NOT')); self.expect('kw', 'NULL')
            return ('isnull', e, neg)
        neg = bool(self.kw('NOT'))
        if self.kw('LIKE'):
            return ('like', e, self.add(), neg)
        if self.kw('BETWEEN'):
            lo = self.add(); self.expect('kw', 'AND'); hi = self.add()
            r = ('bin', 'AND', ('bin', '>=', e, lo), ('bin', '<=', e, hi))
            return ('not', r) if neg else r
        if self.kw('IN'):
            return self.in_list(e, neg)
        if neg:
            raise SQLError('NOT 后面要跟 LIKE、BETWEEN 或 IN')
        return e

    def in_list(self, e, neg):
        self.expect('op', '(')
        vals = [self.expr()]
        while self.at('op', ','):
            self.take(); vals.append(self.expr())
        self.expect('op', ')')
        return ('in', e, vals, neg)

    def add(self):
        e = self.mul()
        while self.at('op') and self.peek()[1] in ('+', '-', '||'):
            e = ('bin', self.take()[1], e, self.mul())
        return e

    def mul(self):
        e = self.unary()
        while self.at('op') and self.peek()[1] in ('*', '/', '%'):
            e = ('bin', self.take()[1], e, self.unary())
        return e

    def unary(self):
        if self.at('op', '-'):
            self.take(); return ('bin', '-', ('val', 0), self.unary())
        return self.atom()

    def atom(self):
        tok = self.peek()
        if tok[0] in ('num', 'str'):
            self.take(); return ('val', tok[1])
        if self.kw('NULL'):
            return ('val', None)
        if self.at('op', '('):
            self.take(); e = self.expr(); self.expect('op', ')'); return e
        if tok[0] == 'name':
            n = self.name()
            if self.at('op', '.'):
                self.take(); n = n + '.' + self.name()
            return ('col', n)
        raise SQLError('这里要一个值或者列名，看到的是 %s' % (tok[1] if tok[1] is not None else '结尾'))


def like(s, pat):
    rx = '^' + ''.join('.*' if c == '%' else '.' if c == '_' else re.escape(c) for c in pat) + '$'
    return re.match(rx, s, re.S | re.I) is not None


def ev(e, get):
    """算一个表达式。NULL 参与比较得到 None（“不知道”），这就是 SQL 的三值逻辑"""
    k = e[0]
    if k == 'val':
        return e[1]
    if k == 'col':
        return get(e[1])
    if k == 'not':
        v = ev(e[1], get)
        return None if v is None else not v
    if k == 'isnull':
        v = ev(e[1], get) is None
        return not v if e[2] else v
    if k == 'like':
        s, p = ev(e[1], get), ev(e[2], get)
        if s is None or p is None:
            return None
        return like(str(s), str(p)) != e[3]
    if k == 'in':
        v = ev(e[1], get)
        if v is None:
            return None
        vals = [ev(x, get) for x in e[2]]
        hit = v in [x for x in vals if x is not None]
        r = True if hit else (None if None in vals else False)
        return (None if r is None else not r) if e[3] else r
    if k == 'bin':
        op = e[1]
        if op == 'AND':
            a = ev(e[2], get)
            if a is False:
                return False
            b = ev(e[3], get)
            if b is False:
                return False
            return None if a is None or b is None else True
        if op == 'OR':
            a = ev(e[2], get)
            if a is True:
                return True
            b = ev(e[3], get)
            if b is True:
                return True
            return None if a is None or b is None else False
        a, b = ev(e[2], get), ev(e[3], get)
        if a is None or b is None:
            return None
        if op == '+': return a + b
        if op == '-': return a - b
        if op == '*': return a * b
        if op == '/':
            if b == 0:
                return None
            return a // b if isinstance(a, int) and isinstance(b, int) else a / b
        if op == '%': return None if b == 0 else a % b
        if op == '||': return str(a) + str(b)
        if op == '=': return a == b
        if op == '<>': return a != b
        if op == '<': return a < b
        if op == '>': return a > b
        if op == '<=': return a <= b
        if op == '>=': return a >= b
    raise SQLError('不认识的表达式：%r' % (e,))


def etext(e):
    """把表达式写回成字"""
    k = e[0]
    if k == 'val':
        return 'NULL' if e[1] is None else ("'%s'" % e[1] if isinstance(e[1], str) else str(e[1]))
    if k == 'col':
        return e[1]
    if k == 'not':
        return 'NOT ' + etext(e[1])
    if k == 'isnull':
        return etext(e[1]) + (' IS NOT NULL' if e[2] else ' IS NULL')
    if k == 'like':
        return etext(e[1]) + (' NOT' if e[3] else '') + ' LIKE ' + etext(e[2])
    if k == 'in':
        return etext(e[1]) + (' NOT' if e[3] else '') + ' IN (' + ', '.join(etext(x) for x in e[2]) + ')'
    if k == 'bin':
        return '(' + etext(e[2]) + ' ' + e[1] + ' ' + etext(e[3]) + ')' if e[1] in ('AND', 'OR') else etext(e[2]) + ' ' + e[1] + ' ' + etext(e[3])
    if k == 'agg':
        return e[1] + '(' + ('DISTINCT ' if e[3] else '') + ('*' if e[2] is None else etext(e[2])) + ')'
    if k == 'sub':
        return '(子查询)'
    if k == 'exists':
        return ('NOT ' if e[2] else '') + 'EXISTS (子查询)'
    if k == 'case':
        return 'CASE … END'
    return '?'


def run_select3(q, T):
    """按定义算：FROM 里的表做积，WHERE 选择，SELECT 投影。注意 SQL 默认保留重复的行（是“包”不是“集合”）"""
    cols, rows = [], [()]
    for t, a in q['from']:
        tb = T[t]
        cols = cols + [a + '.' + c for c in tb.cols]
        rows = [r + s for r in rows for s in tb.rows]

    def getter(row):
        def get(c):
            if c in cols:
                return row[cols.index(c)]
            hit = [i for i, x in enumerate(cols) if x.split('.')[1] == c]
            if len(hit) != 1:
                raise SQLError(('没有这一列：' if not hit else '说不清是哪张表的：') + c)
            return row[hit[0]]
        return get
    if q['where'] is not None:
        rows = [r for r in rows if ev(q['where'], getter(r)) is True]
    out_cols, exprs = [], []
    for e, alias in q['cols']:
        if e[0] == 'star':
            for c in cols:
                if e[1] is None or c.split('.')[0] == e[1]:
                    out_cols.append(c.split('.')[1]); exprs.append(('col', c))
        else:
            out_cols.append(alias or etext(e).split('.')[-1]); exprs.append(e)
    out = [tuple(ev(e, getter(r)) for e in exprs) for r in rows]
    if q['distinct']:
        out = list(dict.fromkeys(out))
    return out_cols, out


def algebra_text(q):
    s = ' × '.join(t if t == a else '%s %s' % (t, a) for t, a in q['from'])
    if q['where'] is not None:
        s = 'σ[%s](%s)' % (etext(q['where']), s)
    cols = ', '.join('*' if e[0] == 'star' else etext(e) for e, a in q['cols'])
    return ('δ ' if q['distinct'] else '') + 'π[%s](%s)' % (cols, s)


def sqlite_db(T):
    """把同样的表放进 SQLite（内存里），用来对答案"""
    con = sqlite3.connect(':memory:')
    for t in T.values():
        con.execute('CREATE TABLE %s (%s)' % (t.name, ', '.join('%s %s' % (c, ty) for c, ty in zip(t.cols, t.types))))
        con.executemany('INSERT INTO %s VALUES (%s)' % (t.name, ','.join('?' * len(t.cols))), t.rows)
    return con


def same(a, b):
    """两个结果是不是同一包行（不管顺序）"""
    norm = lambda rows: sorted((tuple(round(v, 6) if isinstance(v, float) else v for v in r) for r in rows), key=repr)
    return norm(a) == norm(b)


SQL3 = [
    "SELECT name, hp FROM players WHERE hp < 20",
    "SELECT DISTINCT kind FROM items",
    "SELECT kind FROM items",
    "SELECT p.name, i.name, v.qty FROM players p, inv v, items i WHERE p.id = v.player AND v.item = i.id AND v.qty >= 10",
    "SELECT name FROM items WHERE name LIKE '%镐' OR stack = 1",
    "SELECT x, y FROM tiles WHERE kind = '树'",
    "SELECT name, hp / 2 AS 心 FROM players WHERE joined BETWEEN '2026-01-01' AND '2026-01-31'",
]


def demo3():
    T = island_tables()
    print('切记号：', tokenize("SELECT name FROM players WHERE hp < 20")[:8], '……')
    con = sqlite_db(T)
    for sql in SQL3:
        q = Parser(sql).select()
        cols, rows = run_select3(q, T)
        ok = same(rows, con.execute(sql).fetchall())
        print('\n' + sql)
        print('  关系代数：', algebra_text(q))
        show(cols, rows, limit=6)
        print('  和 SQLite 对答案：', '一样' if ok else '不一样！')
    for bad in ["SELECT name FROM players WHERE", "SELECT nme FROM players", "SELECT id FROM players, inv"]:
        try:
            run_select3(Parser(bad).select(), T)
        except SQLError as e:
            print('\n' + bad, '\n  出错：', e)


def demo():
    demo3()
