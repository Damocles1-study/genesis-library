# 第 5 步新写的代码
# 第 5 步：建表、增删改、约束、视图。一条语句要么全做完，要么一点都不做。
class Col:
    def __init__(self, name, typ):
        self.name, self.typ = name, typ
        self.notnull = self.unique = False
        self.default = None
        self.ref = None          # (表, 列, 删除时怎么办)
        self.check = None


class TableDef(Table):
    def __init__(self, name, cols, key, checks=(), fks=()):
        Table.__init__(self, name, [(c.name, c.typ) for c in cols], key)
        self.defs = cols
        self.checks = list(checks)
        # 外键统一记成 (本表的几列, 引用的表, 那张表的几列, 删除时怎么办)
        self.fks = [([c.name], c.ref[0], [c.ref[1]], c.ref[2]) for c in cols if c.ref] + list(fks)


class View:
    def __init__(self, name, q, sql):
        self.name, self.q, self.sql = name, q, sql


class Catalog(dict):
    """名字 → 表；视图在被用到的那一刻才算出来"""

    def __getitem__(self, k):
        v = dict.__getitem__(self, k)
        if isinstance(v, View):
            cols, rows = run_select(v.q, self)
            t = Table(k, [(c, 'TEXT') for c in cols], [])
            t.rows = rows
            return t
        return v


def p_statement(self):
    tok = self.peek()
    if tok == ('kw', 'SELECT'):
        return ('select', self.select())
    if self.kw('CREATE'):
        if self.kw('VIEW'):
            name = self.name(); self.expect('kw', 'AS'); start = self.i
            return ('view', name, self.select(), start)
        self.expect('kw', 'TABLE')
        return self.create_table()
    if self.kw('INSERT'):
        self.expect('kw', 'INTO'); t = self.name(); cols = None
        if self.at('op', '('):
            self.take(); cols = [self.name()]
            while self.at('op', ','):
                self.take(); cols.append(self.name())
            self.expect('op', ')')
        if self.at('kw', 'SELECT'):
            return ('insert', t, cols, None, self.select())
        self.expect('kw', 'VALUES')
        rows = []
        while True:
            self.expect('op', '('); r = [self.expr()]
            while self.at('op', ','):
                self.take(); r.append(self.expr())
            self.expect('op', ')'); rows.append(r)
            if not self.at('op', ','):
                break
            self.take()
        return ('insert', t, cols, rows, None)
    if self.kw('UPDATE'):
        t = self.name(); self.expect('kw', 'SET'); sets = []
        while True:
            c = self.name(); self.expect('op', '='); sets.append((c, self.expr()))
            if not self.at('op', ','):
                break
            self.take()
        w = self.expr() if self.kw('WHERE') else None
        return ('update', t, sets, w)
    if self.kw('DELETE'):
        self.expect('kw', 'FROM'); t = self.name()
        w = self.expr() if self.kw('WHERE') else None
        return ('delete', t, w)
    if self.kw('DROP'):
        self.kw('TABLE', 'VIEW')
        return ('drop', self.name())
    raise SQLError('不认识的语句开头：%s' % (tok[1],))


def p_create_table(self):
    name = self.name(); self.expect('op', '(')
    cols, key, checks, fks = [], [], [], []

    def names():
        self.expect('op', '('); out = [self.name()]
        while self.at('op', ','):
            self.take(); out.append(self.name())
        self.expect('op', ')')
        return out

    def action():
        if self.at('kw', 'ON'):
            self.take(); self.expect('kw', 'DELETE')
            if self.kw('CASCADE'):
                return 'CASCADE'
            self.expect('kw', 'SET'); self.expect('kw', 'NULL')
            return 'SET NULL'
        return 'RESTRICT'
    while True:
        if self.at('name') and self.peek()[1].upper() == 'FOREIGN':
            self.take(); self.expect('kw', 'KEY'); mine = names()
            self.expect('kw', 'REFERENCES'); t = self.name(); theirs = names()
            fks.append((mine, t, theirs, action()))
        elif self.kw('PRIMARY'):
            self.expect('kw', 'KEY'); self.expect('op', '('); key = [self.name()]
            while self.at('op', ','):
                self.take(); key.append(self.name())
            self.expect('op', ')')
        elif self.kw('CHECK'):
            self.expect('op', '('); checks.append(self.expr()); self.expect('op', ')')
        else:
            c = Col(self.name(), self.take()[1].upper())
            while True:
                if self.kw('PRIMARY'):
                    self.expect('kw', 'KEY'); key = [c.name]
                elif self.kw('NOT'):
                    self.expect('kw', 'NULL'); c.notnull = True
                elif self.kw('UNIQUE'):
                    c.unique = True
                elif self.kw('DEFAULT'):
                    c.default = self.atom()[1]
                elif self.kw('CHECK'):
                    self.expect('op', '('); c.check = self.expr(); self.expect('op', ')')
                elif self.kw('REFERENCES'):
                    t = self.name(); rc = names()[0]
                    c.ref = (t, rc, action())
                else:
                    break
            cols.append(c)
        if not self.at('op', ','):
            break
        self.take()
    self.expect('op', ')')
    return ('create', name, cols, key or [cols[0].name], checks, fks)


Parser.statement, Parser.create_table = p_statement, p_create_table


class Database:
    def __init__(self):
        self.T = Catalog()
        self.log = []

    def tables(self):
        return [t for t in dict.values(self.T) if isinstance(t, TableDef)]

    def execute(self, sql, params=()):
        p = Parser(sql)
        p.params, p.np = list(params), 0
        st = p.statement()
        if p.at('op', ';'):
            p.take()
        if not p.at('end'):
            raise SQLError('多出来的：%s' % p.peek()[1])
        kind = st[0]
        if kind == 'select':
            return run_select(st[1], self.T)
        if kind == 'create':
            _, name, cols, key, checks, fks = st
            if name in self.T:
                raise SQLError('已经有 %s 了' % name)
            t = TableDef(name, cols, key, checks, fks)
            for mine, other, theirs, act in t.fks:
                if other not in self.T and other != name:
                    raise SQLError('%s 引用的表 %s 不存在' % (name, other))
            self.T[name] = t
            return 'CREATE TABLE ' + name
        if kind == 'view':
            self.T[st[1]] = View(st[1], st[2], sql)
            return 'CREATE VIEW ' + st[1]
        if kind == 'drop':
            for t in self.tables():
                if any(f[1] == st[1] for f in t.fks) and t.name != st[1]:
                    raise SQLError('%s 还在引用 %s，不能删' % (t.name, st[1]))
            dict.__delitem__(self.T, st[1])
            return 'DROP ' + st[1]
        t = self.T[st[1]]
        if not isinstance(t, TableDef):
            raise SQLError('%s 是视图，这本书的视图只能读' % st[1])
        snapshot = {x.name: list(x.rows) for x in self.tables()}
        try:
            n = getattr(self, 'do_' + kind)(t, st)
            for x in self.tables():
                self.verify(x)
        except SQLError:
            for x in self.tables():                       # 出错了：这条语句做的全部撤销
                x.rows = snapshot[x.name]
                x.keys = {tuple(r[i] for i in x.ki) for r in x.rows}
            raise
        return '%s %d 行' % (kind.upper(), n)

    def do_insert(self, t, st):
        _, name, cols, rows, sub = st
        cols = cols or t.cols
        if rows is None:
            rows = [[('val', v) for v in r] for r in run_select(sub, self.T)[1]]
        for r in rows:
            if len(r) != len(cols):
                raise SQLError('给了 %d 列的名字、%d 个值' % (len(cols), len(r)))
            vals = {c: ev(e, Env([], ())) for c, e in zip(cols, r)}
            row = tuple(vals.get(c.name, c.default) for c in t.defs)
            t.rows.append(row)
        return len(rows)

    def do_update(self, t, st):
        _, name, sets, w = st
        n, new = 0, []
        for r in t.rows:
            env = Env([name + '.' + c for c in t.cols], r, None, self.T)
            if w is None or ev(w, env) is True:
                r = list(r)
                for c, e in sets:
                    r[t.cols.index(c)] = ev(e, env)
                old = env.row
                r = tuple(r)
                self.cascade_update(t, old, r)
                n += 1
            new.append(tuple(r))
        t.rows = new
        return n

    def do_delete(self, t, st):
        _, name, w = st
        keep, gone = [], []
        for r in t.rows:
            env = Env([name + '.' + c for c in t.cols], r, None, self.T)
            (gone if w is None or ev(w, env) is True else keep).append(r)
        t.rows = keep
        for r in gone:
            self.on_delete(t, r)
        return len(gone)

    def refs_to(self, t):
        """谁的外键指向表 t：(那张表, 它的几列下标, t 的几列下标, 动作)"""
        for x in self.tables():
            for mine, other, theirs, act in x.fks:
                if other == t.name:
                    yield x, [x.cols.index(c) for c in mine], [t.cols.index(c) for c in theirs], act

    def cascade_update(self, t, old, new):
        for x, mi, ti, act in self.refs_to(t):
            ov, nv = tuple(old[i] for i in ti), tuple(new[i] for i in ti)
            if ov != nv and any(tuple(r[i] for i in mi) == ov for r in x.rows):
                raise SQLError('%s 里还有行引用 %s 的这一行，不能改它被引用的列' % (x.name, t.name))

    def on_delete(self, t, row):
        for x, mi, ti, act in list(self.refs_to(t)):
            v = tuple(row[i] for i in ti)
            hit = [r for r in x.rows if tuple(r[i] for i in mi) == v]
            if not hit:
                continue
            if act == 'CASCADE':
                x.rows = [r for r in x.rows if tuple(r[i] for i in mi) != v]
                for r in hit:
                    self.on_delete(x, r)
            elif act == 'SET NULL':
                x.rows = [tuple(None if i in mi else c for i, c in enumerate(r)) if tuple(r[i] for i in mi) == v else r for r in x.rows]
            else:
                raise SQLError('%s 里还有 %d 行引用它（%s = %s），不能删' % (x.name, len(hit), ','.join(x.cols[i] for i in mi), v[0] if len(v) == 1 else v))

    def verify(self, t):
        """检查一张表的全部约束"""
        keys = set()
        for r in t.rows:
            k = t.check(r)
            if t.ki and k in keys:
                raise SQLError('主键重复：%s 里 %s = %s' % (t.name, '、'.join(t.key), k[0] if len(k) == 1 else k))
            keys.add(k)
            env = Env([t.name + '.' + c for c in t.cols], r, None, self.T)
            for i, c in enumerate(t.defs):
                if c.notnull and r[i] is None:
                    raise SQLError('%s.%s 不能是 NULL' % (t.name, c.name))
                if c.check is not None and ev(c.check, env) is False:
                    raise SQLError('%s.%s 没通过检查：%s' % (t.name, c.name, etext(c.check)))
            for mine, other, theirs, act in t.fks:
                v = tuple(r[t.cols.index(c)] for c in mine)
                if None in v:
                    continue
                pt = self.T[other]
                pj = [pt.cols.index(c) for c in theirs]
                if not any(tuple(pr[j] for j in pj) == v for pr in pt.rows):
                    raise SQLError('%s(%s) = %s，可是 %s 里没有这一行' % (t.name, ','.join(mine), v[0] if len(v) == 1 else v, pt.name))
            for ch in t.checks:
                if ev(ch, env) is False:
                    raise SQLError('%s 没通过检查：%s' % (t.name, etext(ch)))
        for i, c in enumerate(t.defs):
            if c.unique:
                vals = [r[i] for r in t.rows if r[i] is not None]
                if len(vals) != len(set(vals)):
                    raise SQLError('%s.%s 要求不重复' % (t.name, c.name))
        t.keys = keys

    def show(self, sql, limit=12):
        cols, rows = self.execute(sql)
        show(cols, rows, limit=limit)


SCHEMA = """
CREATE TABLE players (id INT PRIMARY KEY, name TEXT NOT NULL UNIQUE, hp INT DEFAULT 20 CHECK (hp >= 0 AND hp <= 20), joined TEXT);
CREATE TABLE items (id INT PRIMARY KEY, name TEXT NOT NULL UNIQUE, kind TEXT NOT NULL, stack INT DEFAULT 64);
CREATE TABLE inv (player INT REFERENCES players(id) ON DELETE CASCADE, item INT REFERENCES items(id),
                  qty INT NOT NULL CHECK (qty > 0), PRIMARY KEY (player, item));
CREATE TABLE recipes (product INT REFERENCES items(id), part INT REFERENCES items(id), qty INT, PRIMARY KEY (product, part));
CREATE TABLE games (id INT PRIMARY KEY, player INT REFERENCES players(id) ON DELETE CASCADE, day INT, score INT, steps INT);
CREATE TABLE tiles (x INT, y INT, kind TEXT, PRIMARY KEY (x, y))
"""


def split_sql(script):
    """按分号拆成一条一条（字符串里的分号不算）"""
    out, cur, q = [], '', False
    for ch in script:
        if ch == "'":
            q = not q
        if ch == ';' and not q:
            if cur.strip():
                out.append(cur.strip())
            cur = ''
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def island_db():
    db = Database()
    for st in split_sql(SCHEMA):
        db.execute(st)
    for t, data in [('players', PLAYERS), ('items', ITEMS), ('inv', INV), ('recipes', RECIPES), ('games', GAMES), ('tiles', tiles_rows())]:
        for r in data:
            db.execute('INSERT INTO %s VALUES (%s)' % (t, ', '.join('?' * len(r))), r)
    return db


def demo5():
    db = island_db()
    print('建好了：', ', '.join('%s(%d 行)' % (t.name, len(t.rows)) for t in db.tables()))
    tests = [
        "INSERT INTO players (id, name) VALUES (6, '小满')",
        "INSERT INTO players VALUES (7, '小格', 20, '2026-03-01')",
        "INSERT INTO players VALUES (8, '大块头', 99, '2026-03-01')",
        "INSERT INTO inv VALUES (9, 1, 5)",
        "INSERT INTO inv VALUES (1, 2, 3), (1, 3, 0)",
        "UPDATE inv SET qty = qty + 10 WHERE player = 1 AND item = 1",
        "DELETE FROM items WHERE name = '煤'",
        "UPDATE players SET id = 9 WHERE name = '豆子'",
        "DELETE FROM players WHERE name = '阿木'",
    ]
    for sql in tests:
        try:
            print('  ✓', sql, '→', db.execute(sql))
        except SQLError as e:
            print('  ✗', sql, '\n      ', e)
    print('  第五条两行里有一行不合格，所以连合格的那一行也没放进去：小格有石头吗？',
          bool(db.execute("SELECT * FROM inv WHERE player = 1 AND item = 2")[1]))
    print('  删掉阿木以后，他的背包和战绩跟着删了（ON DELETE CASCADE）：',
          db.execute("SELECT COUNT(*) FROM inv WHERE player = 4")[1][0][0], '行背包，',
          db.execute("SELECT COUNT(*) FROM games WHERE player = 4")[1][0][0], '局战绩')
    print('\n视图：存起来的查询，用的时候才算')
    print('  ', db.execute("CREATE VIEW bag AS SELECT p.name AS who, i.name AS what, v.qty AS qty FROM players p "
                           "JOIN inv v ON p.id = v.player JOIN items i ON i.id = v.item"))
    db.show("SELECT who, SUM(qty) AS 个数 FROM bag GROUP BY who ORDER BY 个数 DESC")
    db.execute("UPDATE inv SET qty = 99 WHERE player = 5 AND item = 1")
    print('  改了米粒的木头以后再查视图：', db.execute("SELECT who, what, qty FROM bag WHERE who = '米粒'")[1])
    print('\n把用户输入直接拼进 SQL 会出事（SQL 注入）：')
    typed = "x' OR '1' = '1"
    sql = "SELECT name, hp FROM players WHERE name = '" + typed + "'"
    print('   拼出来的：', sql)
    print('   查到：', db.execute(sql)[1], '← 本来应该一个都查不到')
    print('   用问号占位、把输入当参数传：', db.execute("SELECT name, hp FROM players WHERE name = ?", [typed])[1])
    path = dump_sql()
    import sqlite3
    con = sqlite3.connect(':memory:')
    con.executescript(open(path, encoding='utf-8').read())
    print('\n写好了', path, '（建表 + 全部数据），交给 SQLite 也能建出同样的库：',
          con.execute("SELECT COUNT(*) FROM tiles").fetchone()[0], '格地图')
    print('   在终端里：sqlite3 island.db < ' + path)


def sql_lit(v):
    if v is None:
        return 'NULL'
    if isinstance(v, str):
        return "'" + v.replace("'", "''") + "'"
    return str(v)


def dump_sql(path=os.path.join(DATA, 'island.sql')):
    """把方格岛写成一个 SQL 脚本：先建表，再一行一行插数据"""
    lines = [st + ';' for st in split_sql(SCHEMA)]
    for t, data in [('players', PLAYERS), ('items', ITEMS), ('inv', INV), ('recipes', RECIPES), ('games', GAMES), ('tiles', tiles_rows())]:
        for r in data:
            lines.append('INSERT INTO %s VALUES (%s);' % (t, ', '.join(sql_lit(v) for v in r)))
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    return path


def demo():
    demo5()
