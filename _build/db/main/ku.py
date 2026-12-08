#>> 0
# 岛库：给方格岛造一个数据库。一章一步，只用 Python 自带的东西（3.9 起都能跑）。
# 第 0 步：先用最笨的办法存档——一个文本文件，一行一条——看看会出什么事。
import os, sys, re, random, itertools, functools, math, time
import unicodedata

random.seed(2026)
DATA = 'ku_data'                       # 运行时生成的文件都放在这个文件夹里
os.makedirs(DATA, exist_ok=True)

# 方格岛的地图（和《链与树》《翻译》是同一张）
ISLAND = [
    '~~~~~~~~~~~~~~~~',
    '~~....TT..::~~~~',
    '~...T.....:::~~~',
    '~..##..@...::~~~',
    '~..###......~~~~',
    '~~..~~~.....T.~~',
    '~~..~~~..T....~~',
    '~~~.......##..~~',
    '~~~~~::....~~~~~',
    '~~~~~~~~~~~~~~~~',
]

# 岛上的人和东西（全是虚构的）
PLAYERS = [  # 编号, 名字, 血量, 来岛上的日子
    (1, '小格', 20, '2026-01-03'),
    (2, '豆子', 18, '2026-01-05'),
    (3, '舅舅', 20, '2026-01-03'),
    (4, '阿木', 16, '2026-02-11'),
    (5, '米粒', 20, '2026-02-14'),
]
ITEMS = [    # 编号, 名字, 种类, 一组几个
    (1, '木头', '材料', 64), (2, '石头', '材料', 64), (3, '煤', '材料', 64),
    (4, '木棍', '材料', 64), (5, '火把', '方块', 64), (6, '木镐', '工具', 1),
    (7, '石镐', '工具', 1), (8, '苹果', '食物', 64), (9, '面包', '食物', 64),
    (10, '沙子', '材料', 64),
]
INV = [      # 谁, 什么, 几个
    (1, 1, 12), (1, 4, 6), (1, 6, 1), (1, 8, 3),
    (2, 1, 30), (2, 2, 9), (2, 3, 4),
    (3, 2, 40), (3, 3, 16), (3, 5, 8), (3, 7, 1),
    (4, 8, 5), (4, 10, 20),
    (5, 1, 2), (5, 9, 2),
]
RECIPES = [  # 做出什么, 要什么, 几个
    (4, 1, 1), (5, 4, 1), (5, 3, 1),
    (6, 1, 3), (6, 4, 2), (7, 2, 3), (7, 4, 2),
]
GAMES = [    # 编号, 谁, 第几天, 得分, 走了几步
    (1, 1, 1, 12, 40), (2, 2, 1, 7, 55), (3, 1, 2, 15, 38), (4, 3, 2, 21, 30),
    (5, 2, 3, 9, 61), (6, 4, 3, 5, 70), (7, 1, 4, 18, 35), (8, 3, 4, 19, 33),
    (9, 5, 5, 11, 44), (10, 2, 5, 14, 50), (11, 1, 6, 22, 31), (12, 4, 6, 8, 66),
]


def name_of(rows, k):
    return next(r[1] for r in rows if r[0] == k)


def flat_rows():
    """把“谁有什么”摊平成一行一条：名字、血量、物品、种类、数量（这就是文本存档的样子）"""
    out = []
    for p, i, q in INV:
        pl = next(r for r in PLAYERS if r[0] == p)
        it = next(r for r in ITEMS if r[0] == i)
        out.append([pl[1], str(pl[2]), it[1], it[2], str(q)])
    return out


def write_lines(path, rows):
    with open(path, 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(','.join(r) + '\n')


def read_lines(path):
    with open(path, encoding='utf-8') as f:
        return [line.rstrip('\n').split(',') for line in f if line.strip()]


def demo0():
    path = os.path.join(DATA, 'save.txt')
    write_lines(path, flat_rows())
    rows = read_lines(path)
    print('存档 save.txt 一共', len(rows), '行，前四行：')
    for r in rows[:4]:
        print('   ', ','.join(r))

    print('\n麻烦一：同一件事记了好几遍')
    n = sum(1 for r in rows if r[0] == '豆子')
    print('    “豆子”这个名字写了', n, '遍；他改名叫“小豆”，粗心的程序只改了前两行：')
    k = 0
    for r in rows:
        if r[0] == '豆子' and k < 2:
            r[0] = '小豆'; k += 1
    write_lines(path, rows)
    names = sorted({r[0] for r in read_lines(path)})
    print('    现在存档里的名字：', ' '.join(names), '←“豆子”和“小豆”到底是不是一个人？')

    print('\n麻烦二：找一样东西，要从头读到尾')
    seen = 0
    for r in read_lines(path):
        seen += 1
        if r[2] == '石镐':
            break
    print('    找“谁有石镐”，读了', seen, '行（东西越多读得越多：一万行就可能读一万行）')

    print('\n麻烦三：两个程序同时改，有一个白改了')
    a = read_lines(path)                 # 程序甲读进来
    b = read_lines(path)                 # 程序乙也读进来
    a.append(['小格', '20', '火把', '方块', '4'])      # 甲：小格做了 4 个火把
    b.append(['阿木', '16', '面包', '食物', '1'])      # 乙：阿木烤了 1 个面包
    write_lines(path, a)                 # 甲先写回去
    write_lines(path, b)                 # 乙后写回去，把甲的覆盖了
    final = read_lines(path)
    print('    甲加的火把还在吗？', any(r[2] == '火把' and r[0] == '小格' for r in final),
          '   乙加的面包还在吗？', any(r[2] == '面包' and r[0] == '阿木' for r in final))

    print('\n麻烦四：写到一半断电')
    text = ''.join(','.join(r) + '\n' for r in final)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text[:len(text) * 2 // 3])   # 只写进去三分之二，然后“断电”
    tail = open(path, encoding='utf-8').read().split('\n')
    print('    存档只剩', len([t for t in tail if t]), '行，最后一行是：“' + [t for t in tail if t][-1] + '”')

    print('\n数据库要做到的四件事：一件事只记一次；找东西不用从头读；一起改不打架；断电也不坏。')


def demo():
    demo0()

#>> 1
# 第 1 步：关系模型。一张表 = 名字 + 几列（每列有类型）+ 一堆行；用“键”认出每一行。
NULL = None


def cwidth(s):
    """一个字符串在等宽字体里占几格：汉字占两格"""
    return sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in str(s))


def cpad(s, w, right=False):
    s = str(s)
    gap = ' ' * max(0, w - cwidth(s))
    return gap + s if right else s + gap


def fmt(v):
    if v is None:
        return 'NULL'
    if isinstance(v, float):
        return ('%.2f' % v).rstrip('0').rstrip('.')
    return str(v)


def show(cols, rows, title=None, limit=12):
    """把一张表画出来"""
    rows = list(rows)
    cells = [[fmt(v) for v in r] for r in rows[:limit]]
    w = [max([cwidth(c)] + [cwidth(r[i]) for r in cells]) for i, c in enumerate(cols)]
    num = [all(isinstance(r[i], (int, float)) or r[i] is None for r in rows[:limit]) and rows for i in range(len(cols))]
    if title:
        print(title)
    print('  ' + ' │ '.join(cpad(c, w[i]) for i, c in enumerate(cols)))
    print('  ' + '─┼─'.join('─' * x for x in w))
    for r in cells:
        print('  ' + ' │ '.join(cpad(v, w[i], right=bool(num[i])) for i, v in enumerate(r)))
    more = len(rows) - limit
    print('  （' + str(len(rows)) + ' 行' + ('，只画了前 %d 行' % limit if more > 0 else '') + '）')


TYPES = {'INT': int, 'TEXT': str, 'REAL': float}


class Table:
    """一张表：cols 是 [(列名, 类型)]，key 是主键的列名（可以几列）"""

    def __init__(self, name, cols, key):
        self.name = name
        self.cols = [c for c, t in cols]
        self.types = [t for c, t in cols]
        self.key = list(key)
        self.ki = [self.cols.index(k) for k in self.key]
        self.rows = []
        self.keys = set()

    def check(self, row):
        if len(row) != len(self.cols):
            raise ValueError('%s 有 %d 列，这一行给了 %d 个值' % (self.name, len(self.cols), len(row)))
        for v, c, t in zip(row, self.cols, self.types):
            if v is not None and not isinstance(v, TYPES[t]) and not (t == 'REAL' and isinstance(v, int)):
                raise ValueError('%s.%s 要 %s，给的是 %r' % (self.name, c, t, v))
        k = tuple(row[i] for i in self.ki)
        if any(x is None for x in k):
            raise ValueError('主键 %s 不能是 NULL' % '、'.join(self.key))
        return k

    def insert(self, row):
        row = tuple(row)
        k = self.check(row)
        if k in self.keys:
            raise ValueError('主键重复：%s 里已经有 %s = %s' % (self.name, '、'.join(self.key), k if len(k) > 1 else k[0]))
        self.rows.append(row)
        self.keys.add(k)

    def show(self, limit=12):
        show(self.cols, self.rows, '表 %s（主键：%s）' % (self.name, '、'.join(self.key)), limit)


def tiles_rows():
    kind = {'~': '水', '.': '草', '#': '石', 'T': '树', ':': '沙', '@': '草'}
    return [(x, y, kind[ch]) for y, line in enumerate(ISLAND) for x, ch in enumerate(line)]


def island_tables():
    T = {}
    T['players'] = Table('players', [('id', 'INT'), ('name', 'TEXT'), ('hp', 'INT'), ('joined', 'TEXT')], ['id'])
    T['items'] = Table('items', [('id', 'INT'), ('name', 'TEXT'), ('kind', 'TEXT'), ('stack', 'INT')], ['id'])
    T['inv'] = Table('inv', [('player', 'INT'), ('item', 'INT'), ('qty', 'INT')], ['player', 'item'])
    T['recipes'] = Table('recipes', [('product', 'INT'), ('part', 'INT'), ('qty', 'INT')], ['product', 'part'])
    T['games'] = Table('games', [('id', 'INT'), ('player', 'INT'), ('day', 'INT'), ('score', 'INT'), ('steps', 'INT')], ['id'])
    T['tiles'] = Table('tiles', [('x', 'INT'), ('y', 'INT'), ('kind', 'TEXT')], ['x', 'y'])
    for t, data in [('players', PLAYERS), ('items', ITEMS), ('inv', INV), ('recipes', RECIPES), ('games', GAMES), ('tiles', tiles_rows())]:
        for r in data:
            T[t].insert(r)
    return T


def is_superkey(rows, cols, attrs):
    """这几列的值能不能认出每一行（在这批数据里没有两行一样）"""
    idx = [cols.index(a) for a in attrs]
    seen = set()
    for r in rows:
        k = tuple(r[i] for i in idx)
        if k in seen:
            return False
        seen.add(k)
    return True


def candidate_keys(rows, cols):
    """在这批数据里找“最小的超键”：去掉任何一列就认不出来了"""
    found = []
    for n in range(1, len(cols) + 1):
        for attrs in itertools.combinations(cols, n):
            if any(set(k) <= set(attrs) for k in found):
                continue
            if is_superkey(rows, cols, attrs):
                found.append(attrs)
    return found


def demo1():
    T = island_tables()
    T['players'].show()
    T['items'].show(5)
    T['inv'].show(6)
    print('tiles 表一格一行：', len(T['tiles'].rows), '行 = 16 列 × 10 行地图')
    print('\n试着放进几行坏数据：')
    for t, row in [('players', (2, '团团', 30, '2026-03-01')), ('players', (6, '团团', '很多', '2026-03-01')),
                   ('inv', (None, 3, 1)), ('items', (11, '铁锭', '材料'))]:
        try:
            T[t].insert(row)
            print('    放进去了：', row)
        except ValueError as e:
            print('    不行：', e)
    print('\n这批数据里，哪些列能当键（候选键）：')
    for t in ['players', 'items', 'inv', 'games']:
        ks = candidate_keys(T[t].rows, T[t].cols)
        print('    %-8s' % t, '  '.join('(' + '、'.join(k) + ')' for k in ks))
    print('    注意：players 里 name 现在也能当键，可是“名字不重复”只是这批数据碰巧如此；')
    print('    键是定规矩的人说了算（以后会不会来两个“小格”？），不能光看数据猜。')


def demo():
    demo1()

#>> 2
# 第 2 步：关系代数。表进、表出的几样运算：选择、投影、并、差、积、连接、改名、除。
class Rel:
    """一个关系 = 列名 + 一组行（集合：没有重复，没有顺序）"""

    def __init__(self, cols, rows, name=''):
        self.cols = list(cols)
        self.rows = list(dict.fromkeys(tuple(r) for r in rows))   # 去重，保持出现的顺序
        self.name = name

    def __len__(self):
        return len(self.rows)

    def show(self, title=None, limit=12):
        show(self.cols, self.rows, title, limit)

    def col(self, c):
        if c in self.cols:
            return self.cols.index(c)
        hit = [i for i, x in enumerate(self.cols) if x.split('.')[-1] == c]
        if len(hit) == 1:
            return hit[0]
        raise KeyError(('没有这一列：' if not hit else '说不清是哪一列：') + c)


def R(t, alias=None):
    """把一张 Table 变成关系，列名带上表名：players.id、players.name ……"""
    a = alias or t.name
    return Rel([a + '.' + c for c in t.cols], t.rows, a)


def select(r, pred, text='?'):          # σ 选择：留下满足条件的行
    get = lambda row: (lambda c: row[r.col(c)])
    out = Rel(r.cols, [row for row in r.rows if pred(get(row))])
    out.name = 'σ[%s](%s)' % (text, r.name)
    return out


def project(r, cols):                   # π 投影：只留几列（重复的行合成一行）
    idx = [r.col(c) for c in cols]
    out = Rel([r.cols[i] for i in idx], [tuple(row[i] for i in idx) for row in r.rows])
    out.name = 'π[%s](%s)' % (','.join(cols), r.name)
    return out


def rename(r, new):                     # ρ 改名
    return Rel(new, r.rows, 'ρ(%s)' % r.name)


def same_shape(a, b):
    if len(a.cols) != len(b.cols):
        raise ValueError('并、差、交要两边列数一样')


def union(a, b):
    same_shape(a, b); return Rel(a.cols, a.rows + b.rows, '(%s ∪ %s)' % (a.name, b.name))


def diff(a, b):
    same_shape(a, b); s = set(b.rows); return Rel(a.cols, [r for r in a.rows if r not in s], '(%s − %s)' % (a.name, b.name))


def intersect(a, b):
    same_shape(a, b); s = set(b.rows); return Rel(a.cols, [r for r in a.rows if r in s], '(%s ∩ %s)' % (a.name, b.name))


def product(a, b):                      # × 笛卡儿积：每一行配每一行
    return Rel(a.cols + b.cols, [x + y for x in a.rows for y in b.rows], '(%s × %s)' % (a.name, b.name))


def join(a, b, on):                     # ⋈ 连接：积 + 选择。on = [(a 的列, b 的列)] 要相等
    ia = [a.col(x) for x, y in on]
    ib = [b.col(y) for x, y in on]
    out = [x + y for x in a.rows for y in b.rows if all(x[i] == y[j] for i, j in zip(ia, ib))]
    return Rel(a.cols + b.cols, out, '(%s ⋈ %s)' % (a.name, b.name))


def natural_join(a, b):                 # 自然连接：同名的列相等，同名的列只留一份
    short = lambda c: c.split('.')[-1]
    common = [c for c in a.cols if short(c) in [short(d) for d in b.cols]]
    on = [(c, next(d for d in b.cols if short(d) == short(c))) for c in common]
    j = join(a, b, on)
    drop = {len(a.cols) + b.col(y) for x, y in on}
    keep = [i for i in range(len(j.cols)) if i not in drop]
    return Rel([short(j.cols[i]) for i in keep], [tuple(r[i] for i in keep) for r in j.rows], '(%s ⋈ %s)' % (a.name, b.name))


def divide(a, b):
    """÷ 除：a(x, y) ÷ b(y) = 和 b 里每一个 y 都配过的那些 x"""
    ys = [c for c in a.cols if c.split('.')[-1] in [d.split('.')[-1] for d in b.cols]]
    xs = [c for c in a.cols if c not in ys]
    need = set(tuple(r) for r in b.rows)
    have = {}
    for r in a.rows:
        x = tuple(r[a.col(c)] for c in xs)
        have.setdefault(x, set()).add(tuple(r[a.col(c)] for c in ys))
    return Rel(xs, [x for x, s in have.items() if need <= s], '(%s ÷ %s)' % (a.name, b.name))


def demo2():
    T = island_tables()
    P, I, V, C = R(T['players']), R(T['items']), R(T['inv']), R(T['recipes'])
    q = select(P, lambda c: c('hp') < 20, 'hp < 20')
    q.show('σ 选择：血量不满 20 的人')
    project(I, ['kind']).show('π 投影：物品有哪几种（重复的合成一行）')
    who_wood = project(join(select(V, lambda c: c('item') == 1, 'item = 1'), P, [('inv.player', 'players.id')]), ['players.name'])
    who_coal = project(join(select(V, lambda c: c('item') == 3, 'item = 3'), P, [('inv.player', 'players.id')]), ['players.name'])
    print('有木头的：', [r[0] for r in who_wood.rows], '   有煤的：', [r[0] for r in who_coal.rows])
    print('∩ 两样都有：', [r[0] for r in intersect(who_wood, who_coal).rows],
          '   ∪ 至少一样：', [r[0] for r in union(who_wood, who_coal).rows],
          '   − 有木头没煤：', [r[0] for r in diff(who_wood, who_coal).rows])
    print('\n× 积有多大：players %d 行 × items %d 行 = %d 行' % (len(P), len(I), len(product(P, I))))
    j = natural_join(natural_join(rename(V, ['player', 'item', 'qty']), rename(project(P, ['players.id', 'players.name']), ['player', 'who'])),
                     rename(project(I, ['items.id', 'items.name']), ['item', 'what']))
    project(j, ['who', 'what', 'qty']).show('⋈ 自然连接：把三张表接起来，谁有什么', limit=6)
    # 除：做一个木镐要的每一样原料，谁都有？
    need = rename(project(select(C, lambda c: c('product') == 6, 'product = 6'), ['recipes.part']), ['item'])
    has = rename(project(V, ['inv.player', 'inv.item']), ['player', 'item'])
    ok = divide(has, need)
    print('\n÷ 除：做木镐要的原料是', [name_of(ITEMS, r[0]) for r in need.rows], '，每样都有的人：',
          [name_of(PLAYERS, r[0]) for r in ok.rows])
    print('  这个式子是：', ok.name)


def demo():
    demo2()

#>> 3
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

#>> 4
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

#>> 5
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

#>> 6
# 第 6 步：实体联系图（ER 图）。先画“有哪些东西、它们之间什么关系”，再按规则变成表。
ER = {
    'entities': {
        '玩家': {'table': 'players', 'attrs': [('id', 'INT'), ('name', 'TEXT'), ('hp', 'INT')], 'key': ['id']},
        '物品': {'table': 'items', 'attrs': [('id', 'INT'), ('name', 'TEXT'), ('kind', 'TEXT')], 'key': ['id']},
        '箱子': {'table': 'chests', 'attrs': [('x', 'INT'), ('y', 'INT'), ('color', 'TEXT')], 'key': ['x', 'y']},
        '一局': {'table': 'games', 'attrs': [('id', 'INT'), ('day', 'INT'), ('score', 'INT')], 'key': ['id']},
        '格子': {'table': 'slots', 'attrs': [('no', 'INT'), ('qty', 'INT')], 'key': ['no'], 'weak': '箱子'},
    },
    'relations': [
        # 名字, 一边, 另一边, 对应关系, 联系自己的属性, 变成表时用的列名
        ('拥有', '玩家', '物品', 'M:N', [('qty', 'INT')], ('owns', 'player', 'item')),
        ('玩了', '玩家', '一局', '1:N', [], 'player'),
        ('放', '箱子', '格子', '1:N', [], None),          # 格子是弱实体：离开箱子就说不清是哪一格
        ('装着', '格子', '物品', 'N:1', [], 'item'),
        ('合成', '物品', '物品', 'M:N', [('qty', 'INT')], ('recipe', 'product', 'part')),
        ('主人', '玩家', '箱子', '1:N', [], 'owner'),
    ],
}


def er_text(er):
    lines = []
    for name, e in er['entities'].items():
        attrs = ', '.join(('[' + a + ']' if a in e['key'] else a) for a, t in e['attrs'])
        lines.append('  %s%s（%s）' % (name, ' 弱实体，靠“' + e['weak'] + '”认出' if e.get('weak') else '', attrs))
    for r, a, b, card, attrs, nm in er['relations']:
        lines.append('  %s ──%s── %s   %s%s' % (a, r, b, card, '，联系有属性 ' + ', '.join(x for x, t in attrs) if attrs else ''))
    return '\n'.join(lines)


def er_to_sql(er):
    """规则：实体变表；弱实体的主键 = 主人的主键 + 自己的部分键；1:N 在 N 那边加外键；M:N 单独建一张表"""
    ents = er['entities']
    defs = {}
    for name, e in ents.items():
        cols, key, fks = list(e['attrs']), list(e['key']), []
        if e.get('weak'):
            o = ents[e['weak']]
            own = [(o['table'][:-1] + '_' + k, dict(o['attrs'])[k], k) for k in o['key']]
            cols = [(c, t) for c, t, k in own] + cols
            fks = [([c for c, t, k in own], o['table'], o['key'], True)]
            key = [c for c, t, k in own] + key
        defs[name] = {'table': e['table'], 'cols': cols, 'key': key, 'fks': fks}
    extra = []
    for r, a, b, card, attrs, nm in er['relations']:
        if card in ('1:N', 'N:1'):
            one, many = (a, b) if card == '1:N' else (b, a)
            if ents[many].get('weak') == one:
                continue                                    # 弱实体已经带上主人的键了
            o, d = ents[one], defs[many]
            cs = [nm] if len(o['key']) == 1 else [nm + '_' + k for k in o['key']]
            d['cols'] += [(c, dict(o['attrs'])[k]) for c, k in zip(cs, o['key'])]
            d['fks'].append((cs, o['table'], o['key'], False))
        else:
            tname, pa, pb = nm
            ea, eb = ents[a], ents[b]
            ca = [pa if len(ea['key']) == 1 else pa + '_' + k for k in ea['key']]
            cb = [pb if len(eb['key']) == 1 else pb + '_' + k for k in eb['key']]
            extra.append({'table': tname,
                          'cols': [(c, dict(ea['attrs'])[k]) for c, k in zip(ca, ea['key'])] +
                                  [(c, dict(eb['attrs'])[k]) for c, k in zip(cb, eb['key'])] + list(attrs),
                          'key': ca + cb, 'fks': [(ca, ea['table'], ea['key'], True), (cb, eb['table'], eb['key'], True)]})
    out = []
    for d in [defs[n] for n in ['玩家', '物品', '箱子', '格子', '一局']] + extra:
        parts = []
        for c, t in d['cols']:
            fk = next((f for f in d['fks'] if c in f[0]), None)
            ref = ''
            if fk and len(fk[0]) == 1:
                ref = ' REFERENCES %s(%s)%s' % (fk[1], fk[2][0], ' ON DELETE CASCADE' if fk[3] else '')
            parts.append(c + ' ' + t + ref)
        for fk in d['fks']:
            if len(fk[0]) > 1:      # 几列一起的外键，写在表的最后
                parts.append('FOREIGN KEY (%s) REFERENCES %s(%s)%s' % (', '.join(fk[0]), fk[1], ', '.join(fk[2]), ' ON DELETE CASCADE' if fk[3] else ''))
        parts.append('PRIMARY KEY (%s)' % ', '.join(d['key']))
        out.append('CREATE TABLE %s (%s)' % (d['table'], ', '.join(parts)))
    return out


def demo6():
    print('方格岛的 ER 图（[ ] 里是键）：')
    print(er_text(ER))
    print('\n按规则变成表：')
    sqls = er_to_sql(ER)
    db = Database()
    for s in sqls:
        print('  ' + s)
        db.execute(s)
    print('\n放一点数据试试：')
    for s in ["INSERT INTO players VALUES (1, '小格', 20)", "INSERT INTO items VALUES (1, '木头', '材料')",
              "INSERT INTO items VALUES (4, '木棍', '材料')", "INSERT INTO chests VALUES (5, 3, '红', 1)",
              "INSERT INTO slots VALUES (5, 3, 0, 12, 1)", "INSERT INTO slots VALUES (5, 3, 1, 5, 4)",
              "INSERT INTO slots VALUES (6, 3, 0, 1, 1)", "INSERT INTO owns VALUES (1, 1, 12)",
              "INSERT INTO recipe VALUES (4, 1, 1)", "DELETE FROM chests WHERE x = 5 AND y = 3"]:
        try:
            print('  ✓', s, '→', db.execute(s))
        except SQLError as e:
            print('  ✗', s, '\n      ', e)
    print('  删了箱子，它的格子也没了（弱实体跟着主人走）：', db.execute('SELECT COUNT(*) FROM slots')[1][0][0], '行')
    print('\n数一数：5 个实体 → 5 张表；1:N 的“玩了”“装着”“主人”变成外键；M:N 的“拥有”“合成”各变成一张表；')
    print('“放”连着弱实体，已经包含在 slots 的主键里。一共', len(sqls), '张表。')


def demo():
    demo6()

#>> 7
# 第 7 步：函数依赖和范式。第 0 步那个“一行记一切”的存档，到底哪里不好？怎样拆才对？
def closure(attrs, fds):
    """属性集的闭包：从 attrs 出发，按函数依赖一直推，能推出哪些属性"""
    c = set(attrs)
    changed = True
    while changed:
        changed = False
        for l, r in fds:
            if set(l) <= c and not set(r) <= c:
                c |= set(r); changed = True
    return c


def implies(fds, l, r):
    return set(r) <= closure(l, fds)


def keys_of(attrs, fds):
    """所有候选键：闭包是全部属性、而且去掉任何一个都不行"""
    attrs = sorted(attrs)
    only_left = [a for a in attrs if not any(a in r for l, r in fds)]   # 从不出现在右边的属性一定在每个键里
    rest = [a for a in attrs if a not in only_left]
    found = []
    for n in range(0, len(rest) + 1):
        for extra in itertools.combinations(rest, n):
            k = set(only_left) | set(extra)
            if any(f <= k for f in found):
                continue
            if closure(k, fds) >= set(attrs):
                found.append(k)
    return [''.join(sorted(k)) if all(len(a) == 1 for a in k) else tuple(sorted(k)) for k in found]


def minimal_cover(fds):
    """最小覆盖：右边只留一个属性；去掉左边多余的属性；去掉多余的依赖"""
    F = [(tuple(sorted(l)), (a,)) for l, r in fds for a in r]
    F = list(dict.fromkeys(F))
    G = []
    for l, r in F:
        l = list(l)
        for a in list(l):
            if len(l) > 1 and set(r) <= closure([x for x in l if x != a], F):
                l.remove(a)
        G.append((tuple(l), r))
    G = list(dict.fromkeys(G))
    for f in list(G):
        rest = [g for g in G if g != f]
        if implies(rest, f[0], f[1]):
            G = rest
    return G


def project_fds(fds, sub):
    """把依赖“投影”到一部分属性上：对 sub 的每个子集求闭包（属性少时可以这样硬算）"""
    out = []
    sub = sorted(sub)
    for n in range(1, len(sub)):
        for l in itertools.combinations(sub, n):
            r = (closure(l, fds) & set(sub)) - set(l)
            if r:
                out.append((l, tuple(sorted(r))))
    return minimal_cover(out) if out else []


def is_bcnf(attrs, fds):
    """BCNF：每个非平凡的依赖，左边都是超键"""
    for l, r in fds:
        if not set(r) <= set(l) and not closure(l, fds) >= set(attrs):
            return (l, r)
    return None


def is_3nf(attrs, fds):
    """3NF：左边是超键，或者右边每个属性都在某个候选键里（主属性）"""
    ks = [set(k) for k in keys_of(attrs, fds)]
    prime = set().union(*ks)
    for l, r in fds:
        for a in r:
            if a in l or closure(l, fds) >= set(attrs) or a in prime:
                continue
            return (l, (a,))
    return None


def bcnf_decompose(attrs, fds):
    """BCNF 分解：找一个违反的依赖 X → Y，拆成 X ∪ Y 和 其余 ∪ X，一直拆到都满足"""
    out, todo = [], [tuple(sorted(attrs))]
    while todo:
        a = todo.pop()
        f = project_fds(fds, a)
        bad = is_bcnf(a, f)
        if not bad:
            out.append(a)
            continue
        x = set(bad[0]); xp = closure(x, f) & set(a)
        todo += [tuple(sorted(xp)), tuple(sorted(set(a) - xp | x))]
    return out


def synth_3nf(attrs, fds):
    """3NF 合成：最小覆盖里左边相同的依赖合成一张表；如果没有一张表含候选键，再加一张"""
    G = minimal_cover(fds)
    groups = {}
    for l, r in G:
        groups.setdefault(l, set(l)).update(r)
    rels = [tuple(sorted(s)) for s in groups.values()]
    rels = [r for r in rels if not any(set(r) < set(o) for o in rels)]
    ks = keys_of(attrs, fds)
    if not any(set(k) <= set(r) for k in ks for r in rels):
        rels.append(tuple(sorted(ks[0])))
    return rels


def lossless(attrs, parts, fds):
    """追踪法（chase）检查无损连接：表格里某一行全变成“已知”，就是无损的"""
    attrs = sorted(attrs)
    tab = [[('a', c) if c in p else ('b', i, c) for c in attrs] for i, p in enumerate(parts)]
    changed = True
    while changed:
        changed = False
        for l, r in fds:
            li = [attrs.index(c) for c in l]
            for i in range(len(tab)):
                for j in range(i + 1, len(tab)):
                    if all(tab[i][k] == tab[j][k] for k in li):
                        for c in r:
                            k = attrs.index(c)
                            x, y = tab[i][k], tab[j][k]
                            if x != y:
                                keep = x if x[0] == 'a' else y if y[0] == 'a' else min(x, y)
                                old = y if keep == x else x
                                for row in tab:
                                    if row[k] == old:
                                        row[k] = keep
                                changed = True
    return any(all(v[0] == 'a' for v in row) for row in tab)


def preserves(fds, parts):
    """每个依赖都能在某张小表里（或几张小表合起来）检查出来吗"""
    lost = []
    for l, r in fds:
        z = set(l)
        while True:
            old = set(z)
            for p in parts:
                z |= closure(z & set(p), fds) & set(p)
            if z == old:
                break
        if not set(r) <= z:
            lost.append((l, r))
    return lost


def fd_text(fds):
    fds = [(tuple(l), tuple(r)) for l, r in fds]
    return '，'.join(''.join(l) + '→' + ''.join(r) if all(len(x) == 1 for x in l + r) else ','.join(l) + ' → ' + ','.join(r) for l, r in fds)


def demo7():
    print('第 0 步的存档是一张大表：save(名字, 血量, 物品, 种类, 数量)。用一个字母代表一列：')
    print('  P 名字   H 血量   I 物品   K 种类   Q 数量')
    A = 'PHIKQ'
    F = [('P', 'H'), ('I', 'K'), ('PI', 'Q')]
    print('  规矩（函数依赖）：', fd_text(F), '  ← 名字定了血量就定了；物品定了种类就定了；名字和物品定了数量就定了')
    print('  {P} 的闭包 =', ''.join(sorted(closure('P', F))), '   {P, I} 的闭包 =', ''.join(sorted(closure('PI', F))))
    print('  候选键：', keys_of(A, F))
    print('  是 BCNF 吗？', '是' if not is_bcnf(A, F) else '不是：' + fd_text([is_bcnf(A, F)]) + ' 的左边不是键')
    print('  是 3NF 吗？', '是' if not is_3nf(A, F) else '不是：' + fd_text([is_3nf(A, F)]) + '，血量只依赖键的一部分（部分依赖），连 2NF 都不满足')
    parts = bcnf_decompose(A, F)
    print('  BCNF 分解：', ' + '.join('(' + ''.join(p) + ')' for p in sorted(parts, key=len)),
          '  无损？', lossless(A, parts, F), '  保持依赖？', not preserves(F, parts))
    print('  → 这就是第 1 步那三张表：players(名字, 血量)、items(物品, 种类)、inv(名字, 物品, 数量)。“豆子”只记一次，改名就不会改漏。')
    print('\n一个拆不干净的例子：上课表 (S 学生, T 老师, C 课)。一个老师只教一门课 T→C；一个学生每门课只跟一个老师 SC→T')
    A2, F2 = 'STC', [('T', 'C'), ('SC', 'T')]
    print('  候选键：', keys_of(A2, F2), '  3NF？', not is_3nf(A2, F2), '  BCNF？', not is_bcnf(A2, F2))
    p2 = bcnf_decompose(A2, F2)
    print('  BCNF 分解：', ' + '.join('(' + ''.join(p) + ')' for p in sorted(p2)), '  无损？', lossless(A2, p2, F2),
          '  丢掉的依赖：', fd_text(preserves(F2, p2)) or '没有')
    print('  → BCNF 一定能无损，但不一定能保持依赖；3NF 两样都能保证。这里 3NF 不用拆。')
    print('\n教科书上的大例子：R(ABCDEG)，F = AB→C, C→A, BC→D, ACD→B, D→EG, BE→C, CG→BD, CE→AG')
    A3 = 'ABCDEG'
    F3 = [('AB', 'C'), ('C', 'A'), ('BC', 'D'), ('ACD', 'B'), ('D', 'EG'), ('BE', 'C'), ('CG', 'BD'), ('CE', 'AG')]
    print('  候选键：', keys_of(A3, F3))
    print('  一个最小覆盖：', fd_text(minimal_cover(F3)))
    p3 = synth_3nf(A3, F3)
    print('  3NF 合成：', ' + '.join('(' + ''.join(p) + ')' for p in p3), '  无损？', lossless(A3, p3, F3),
          '  保持依赖？', not preserves(F3, p3))


def demo():
    demo7()

#>> 8
# 第 8 步：页。数据库不是一行一行地读写磁盘，而是一页一页地读写。
# 这里一页 512 字节（真实的数据库常用 4 KB、8 KB 或 16 KB；页小一点，例子里才看得清）。
import struct
from bisect import bisect_left, bisect_right
PAGE = 512
HDR = 8          # 页头：类型 1 字节、留空 1 字节、槽数 2 字节、空闲区开头 2 字节、空闲区结尾 2 字节


def encode_row(row):
    """一行变成一串字节：先写列数，每一列先写一个类型标记"""
    out = bytearray(struct.pack('<H', len(row)))
    for v in row:
        if v is None:
            out += b'N'
        elif isinstance(v, int):
            out += b'I' + struct.pack('<q', v)
        elif isinstance(v, float):
            out += b'R' + struct.pack('<d', v)
        else:
            b = str(v).encode('utf-8')
            out += b'T' + struct.pack('<H', len(b)) + b
    return bytes(out)


def decode_row(b):
    n = struct.unpack_from('<H', b, 0)[0]
    i, row = 2, []
    for _ in range(n):
        t = b[i:i + 1]
        i += 1
        if t == b'N':
            row.append(None)
        elif t == b'I':
            row.append(struct.unpack_from('<q', b, i)[0]); i += 8
        elif t == b'R':
            row.append(struct.unpack_from('<d', b, i)[0]); i += 8
        else:
            m = struct.unpack_from('<H', b, i)[0]
            row.append(bytes(b[i + 2:i + 2 + m]).decode('utf-8')); i += 2 + m
    return tuple(row)


class Page:
    """带槽的页：页头后面是槽目录（从前往后长），记录从页尾往前放，中间是空闲区"""
    def __init__(self, data=None, kind=1):
        if data is None:
            self.b = bytearray(PAGE)
            struct.pack_into('<BBHHH', self.b, 0, kind, 0, 0, HDR, PAGE)
        else:
            self.b = bytearray(data)

    def hdr(self):
        return struct.unpack_from('<BBHHH', self.b, 0)

    def set_hdr(self, n, fs, fe):
        struct.pack_into('<HHH', self.b, 2, n, fs, fe)

    @property
    def nslots(self):
        return self.hdr()[2]

    def free(self):
        _, _, n, fs, fe = self.hdr()
        return fe - fs

    def slot(self, i):
        return struct.unpack_from('<HH', self.b, HDR + 4 * i)

    def insert(self, rec):
        """放进一条记录，返回槽号；放不下返回 None。删掉的行留下的空槽可以再用"""
        _, _, n, fs, fe = self.hdr()
        reuse = next((i for i in range(n) if self.slot(i)[1] == 0), None)
        need = len(rec) + (0 if reuse is not None else 4)
        if fe - fs < need:
            if self.holes() + fe - fs >= need:      # 空洞加起来够，就先挤一挤
                self.compact()
                return self.insert(rec)
            return None
        fe -= len(rec)
        self.b[fe:fe + len(rec)] = rec
        i = reuse if reuse is not None else n
        struct.pack_into('<HH', self.b, HDR + 4 * i, fe, len(rec))
        if reuse is None:
            n += 1
            fs += 4
        self.set_hdr(n, fs, fe)
        return i

    def get(self, i):
        if i >= self.nslots:
            return None
        off, ln = self.slot(i)
        return None if ln == 0 else bytes(self.b[off:off + ln])

    def delete(self, i):
        """删除只是把槽清零，记录占的地方变成“空洞”，等挤一挤的时候才收回"""
        off, ln = self.slot(i)
        struct.pack_into('<HH', self.b, HDR + 4 * i, 0, 0)
        return ln

    def holes(self):
        _, _, n, fs, fe = self.hdr()
        used = sum(self.slot(i)[1] for i in range(n))
        return PAGE - fe - used

    def compact(self):
        """把记录挤到页尾，空洞并进空闲区；槽号不变，外面记着的（页号, 槽号）照样有效"""
        _, _, n, fs, _ = self.hdr()
        recs = [(i, self.get(i)) for i in range(n)]
        fe = PAGE
        for i, r in recs:
            if r is None:
                continue
            fe -= len(r)
            self.b[fe:fe + len(r)] = r
            struct.pack_into('<HH', self.b, HDR + 4 * i, fe, len(r))
        self.b[fs:fe] = bytes(fe - fs)
        self.set_hdr(n, fs, fe)

    def rows(self):
        out = []
        for i in range(self.nslots):
            r = self.get(i)
            if r is not None:
                out.append((i, decode_row(r)))
        return out


class Pager:
    """管一个文件：第 n 页放在第 n × PAGE 个字节处。记下读了几页、写了几页"""
    def __init__(self, path, fresh=False):
        self.path = path
        if fresh and os.path.exists(path):
            os.remove(path)
        self.f = open(path, 'r+b' if os.path.exists(path) else 'w+b')
        self.reads = self.writes = 0

    def npages(self):
        self.f.seek(0, 2)
        return self.f.tell() // PAGE

    def read(self, n):
        self.reads += 1
        self.f.seek(n * PAGE)
        return self.f.read(PAGE)

    def write(self, n, data):
        assert len(data) == PAGE
        self.writes += 1
        self.f.seek(n * PAGE)
        self.f.write(data)

    def allocate(self):
        n = self.npages()
        self.write(n, bytes(Page().b))
        return n

    def close(self):
        self.f.flush()
        self.f.close()


def hexdump(b, start=0, n=PAGE, mark=()):
    """像 xxd 那样每行 16 个字节"""
    lines = []
    for o in range(start, start + n, 16):
        chunk = b[o:o + 16]
        h = ' '.join('%02x' % x for x in chunk)
        lines.append('    %04x  %-47s' % (o, h))
    return '\n'.join(lines)


def more_games(n, seed=8):
    """一张大一点的战绩表：n 局，按天排好（第 1 天到第 60 天），给后面几步用"""
    rnd = random.Random(seed)
    rows = []
    for i in range(n):
        day = 1 + i * 60 // n
        player = rnd.choice([1, 1, 2, 2, 3, 3, 4, 5])
        rows.append((i + 1, player, day, rnd.randint(0, 100), rnd.randint(20, 200)))
    return rows


def pack_table(rows):
    """把一串行塞进页里：一页放满了就开新的一页"""
    pages = [Page()]
    for r in rows:
        if pages[-1].insert(encode_row(r)) is None:
            pages.append(Page())
            assert pages[-1].insert(encode_row(r)) is not None
    return pages


def demo8():
    rec = encode_row(PLAYERS[1])
    print('一行变成字节：', PLAYERS[1], '→', len(rec), '个字节')
    print('   ', ' '.join('%02x' % x for x in rec))
    print('   ', decode_row(rec), '← 读回来一模一样')
    p = Page()
    for r in PLAYERS:
        p.insert(encode_row(r))
    _, _, n, fs, fe = p.hdr()
    print('\nplayers 五行放进一页：%d 个槽，空闲区从第 %d 字节到第 %d 字节，还剩 %d 字节' % (n, fs, fe, fe - fs))
    print('  页头和槽目录（前 32 字节）：')
    print(hexdump(p.b, 0, 32))
    print('  页尾（最后放进去的记录在前面）：')
    print(hexdump(p.b, PAGE - 64, 64))
    print('  槽目录：', [p.slot(i) for i in range(n)], '← (记录从第几字节开始, 多长)')
    p.delete(3)
    print('\n删掉 4 号阿木（槽 3）：槽清零，记录还在原地，变成 %d 字节的空洞；空闲区还是 %d 字节' % (p.holes(), p.free()))
    p.compact()
    print('挤一挤以后：空洞没了，空闲区 %d 字节；其余几行的槽号不变：' % p.free(), [r[1][1] for r in p.rows()])
    print('再放一行，用的是空出来的槽：', p.insert(encode_row((6, '小满', 20, '2026-03-01'))))

    path = os.path.join(DATA, 'island.db')
    pg = Pager(path, fresh=True)
    where = {}
    for name, rows in [('players', PLAYERS), ('items', ITEMS), ('inv', INV), ('recipes', RECIPES),
                       ('games', GAMES), ('tiles', tiles_rows()), ('games3000', more_games(3000))]:
        pages = pack_table(rows)
        first = pg.npages()
        for pp in pages:
            pg.write(pg.npages(), bytes(pp.b))
        where[name] = (first, len(pages), len(rows))
    pg.close()
    print('\n写进 %s：%d 页，共 %d 字节' % (path, sum(v[1] for v in where.values()), os.path.getsize(path)))
    for name, (first, k, nr) in where.items():
        print('  %-10s 第 %3d 页起，%3d 页，%4d 行，平均一页 %.1f 行' % (name, first, k, nr, nr / k))
    pg = Pager(path)
    first, k, _ = where['players']
    back = Page(pg.read(first)).rows()
    print('关掉文件再打开，读第 %d 页：' % first, [r[1][1] for r in back], '← 断电重启也还在')
    first, k, nr = where['games3000']
    pg.reads = 0
    total = sum(r[3] for i in range(first, first + k) for _, r in Page(pg.read(i)).rows())
    print('把 3000 局的得分加起来：读了 %d 页，总分 %d（和 Python 直接加的 %d 一样）' % (pg.reads, total, sum(r[3] for r in more_games(3000))))
    print('只想改一局的得分，也要读一整页、写一整页：磁盘不会只写 8 个字节。')
    pg.close()


def demo():
    demo8()

#>> 9
# 第 9 步：缓冲池。内存里留几格“页框”，读过的页先放着；下次再要，就不用去磁盘了。
class BufferPool:
    """frames 个页框。policy：LRU（最久没用的出去）、FIFO、CLOCK（转圈给第二次机会）、MRU、LRU2（看倒数第二次访问）"""
    def __init__(self, pager, frames, policy='LRU'):
        self.pager, self.cap, self.policy = pager, frames, policy
        self.pages = {}          # 页号 → Page（模拟时是 None）
        self.dirty, self.pins = set(), {}
        self.t = 0
        self.last = {}           # 页号 → 最近一次访问的时刻
        self.hist = {}           # 页号 → 最近两次访问的时刻（LRU2 用）
        self.loaded = {}         # 页号 → 调进来的时刻（FIFO 用）
        self.ring, self.ref, self.hand = [], {}, 0   # CLOCK：一圈页框、引用位、指针
        self.hits = self.misses = self.flushes = 0

    def victim(self):
        cand = [n for n in self.pages if not self.pins.get(n)]
        if not cand:
            raise RuntimeError('所有页框都被钉住了，没法腾地方')
        if self.policy == 'LRU':
            return min(cand, key=lambda n: self.last[n])
        if self.policy == 'MRU':
            return max(cand, key=lambda n: self.last[n])
        if self.policy == 'FIFO':
            return min(cand, key=lambda n: self.loaded[n])
        if self.policy == 'LRU2':      # 只来过一次的先走；都来过两次，倒数第二次最早的走
            return min(cand, key=lambda n: (self.hist[n][0] if len(self.hist[n]) > 1 else -1, self.last[n]))
        if self.policy == 'CLOCK':
            while True:
                n = self.ring[self.hand]
                if self.pins.get(n):
                    pass
                elif self.ref[n]:
                    self.ref[n] = 0
                else:
                    return n
                self.hand = (self.hand + 1) % len(self.ring)
        raise ValueError(self.policy)

    def evict(self, n):
        if n in self.dirty:
            self.pager.write(n, bytes(self.pages[n].b))
            self.dirty.discard(n)
            self.flushes += 1
        del self.pages[n]
        if self.policy == 'CLOCK':
            i = self.ring.index(n)
            self.ring.pop(i)
            if self.hand > i:
                self.hand -= 1
            if self.ring:
                self.hand %= len(self.ring)

    def get(self, n, pin=False):
        self.t += 1
        if n in self.pages:
            self.hits += 1
        else:
            self.misses += 1
            if len(self.pages) >= self.cap:
                self.evict(self.victim())
            self.pages[n] = Page(self.pager.read(n)) if self.pager else None
            self.loaded[n] = self.t
            if self.policy == 'CLOCK':
                self.ring.insert(self.hand, n)
                self.hand = (self.hand + 1) % len(self.ring)
        self.last[n] = self.t
        self.hist[n] = (self.hist.get(n, ()) + (self.t,))[-2:]
        self.ref[n] = 1
        if pin:
            self.pins[n] = self.pins.get(n, 0) + 1
        return self.pages[n]

    def unpin(self, n, dirty=False):
        self.pins[n] -= 1
        if dirty:
            self.dirty.add(n)

    def mark_dirty(self, n):
        self.dirty.add(n)

    def flush_all(self):
        for n in sorted(self.dirty):
            self.pager.write(n, bytes(self.pages[n].b))
            self.flushes += 1
        self.dirty.clear()

    def rate(self):
        return self.hits / max(1, self.hits + self.misses)


def opt_hits(trace, frames):
    """最理想的替换（OPT）：赶走“以后最晚才会再用到”的那一页。要知道未来，只能拿来当标尺"""
    nxt, pos = [0] * len(trace), {}
    for i in range(len(trace) - 1, -1, -1):
        nxt[i] = pos.get(trace[i], 10 ** 9)
        pos[trace[i]] = i
    have, hits = {}, 0
    for i, n in enumerate(trace):
        if n in have:
            hits += 1
        elif len(have) >= frames:
            out = max(have, key=lambda k: have[k])
            del have[out]
        have[n] = nxt[i]
    return hits / len(trace)


def traces():
    rnd = random.Random(9)
    hot = [rnd.choice(range(10)) if rnd.random() < 0.8 else rnd.choice(range(10, 200)) for _ in range(6000)]
    scan = list(range(200, 300)) * 6
    mix = []
    for k in range(6):                    # 点查询里时不时夹一次全表扫描
        mix += [rnd.choice(range(10)) if rnd.random() < 0.8 else rnd.choice(range(10, 200)) for _ in range(800)]
        mix += list(range(200, 300))
    return {'八成访问落在 10 页上': hot, '反复扫描 100 页': scan, '点查询中间夹着扫描': mix}


def demo9():
    print('三种访问模式，20 个页框，各种替换策略的命中率：')
    pols = ['FIFO', 'LRU', 'CLOCK', 'LRU2', 'MRU']
    print('  %-20s' % '' + ''.join('%8s' % p for p in pols) + '     OPT')
    for name, tr in traces().items():
        rates = []
        for pol in pols:
            bp = BufferPool(None, 20, pol)
            for n in tr:
                bp.get(n)
            rates.append(bp.rate())
        print('  %-20s' % name + ''.join('%7.1f%%' % (100 * r) for r in rates) + '  %6.1f%%' % (100 * opt_hits(tr, 20)))
    print('  ← 扫描 100 页、页框只有 20 个时，LRU 每次都刚好把下一页赶走（顺序洪泛），命中率是 0；')
    print('    LRU2 不让“只来过一次”的扫描页挤走热页；MRU 专治反复扫描，但平时很差。')

    path = os.path.join(DATA, 'island.db')
    pg = Pager(path)
    bp = BufferPool(pg, 4, 'LRU')
    p = bp.get(0, pin=True)
    rows = p.rows()
    i = next(s for s, r in rows if r[0] == 2)
    p.delete(i)
    p.insert(encode_row((2, '豆豆', 18, '2026-01-05')))
    bp.unpin(0, dirty=True)
    print('\n改了第 0 页（豆子改名），只改了内存里的那一份，磁盘还没变：写了 %d 页' % pg.writes)
    for n in range(1, 6):
        bp.get(n)
    print('又读了 5 页，第 0 页被挤出去，这时才写回磁盘：写了 %d 页；读了 %d 页' % (pg.writes, pg.reads))
    for n in range(4):
        bp.get(10 + n, pin=True)
    try:
        bp.get(20)
    except RuntimeError as e:
        print('四个页框都被钉住（正在用）时再要一页：', e)
    pg.close()
    pg = Pager(path)
    print('重新打开，第 0 页里的名字：', [r[1] for _, r in Page(pg.read(0)).rows()])
    pg.close()


def demo():
    demo9()

#>> 10
# 第 10 步：堆文件。一张表 = 一串页，行没有顺序，哪里有空放哪里；每一行有一个地址 RID =（页号, 槽号）。
class HeapFile:
    """每张表一个文件。打开时扫一遍每页的页头，记下还剩多少空（真实的数据库把它存成“空闲空间表”）"""
    def __init__(self, path, frames=8, policy='LRU', fresh=False):
        self.pager = Pager(path, fresh=fresh)
        self.bp = BufferPool(self.pager, frames, policy)
        self.free = {}
        for n in range(self.pager.npages()):
            self.free[n] = Page(self.pager.read(n)).free()

    def insert(self, row):
        rec = encode_row(row)
        need = len(rec) + 4
        n = next((k for k, f in self.free.items() if f >= need), None)
        if n is None:
            n = self.pager.allocate()
        p = self.bp.get(n, pin=True)
        s = p.insert(rec)
        if s is None:                     # 记的空闲数是估计（槽可能复用），真放不下就开新页
            self.bp.unpin(n)
            n = self.pager.allocate()
            p = self.bp.get(n, pin=True)
            s = p.insert(rec)
        self.free[n] = p.free()
        self.bp.unpin(n, dirty=True)
        return (n, s)

    def get(self, rid):
        n, s = rid
        r = self.bp.get(n).get(s)
        return None if r is None else decode_row(r)

    def delete(self, rid):
        n, s = rid
        p = self.bp.get(n, pin=True)
        p.delete(s)
        self.free[n] = p.free() + p.holes()
        self.bp.unpin(n, dirty=True)

    def update(self, rid, row):
        """放得下就原地改（槽号不变）；放不下就搬走，返回新的 RID（索引要跟着改）"""
        n, s = rid
        p = self.bp.get(n, pin=True)
        p.delete(s)
        rec = encode_row(row)
        if p.free() + p.holes() >= len(rec):
            s2 = p.insert(rec)
            self.free[n] = p.free()
            self.bp.unpin(n, dirty=True)
            return (n, s2)
        self.free[n] = p.free() + p.holes()
        self.bp.unpin(n, dirty=True)
        return self.insert(row)

    def scan(self):
        for n in range(self.pager.npages()):
            for s, r in self.bp.get(n).rows():
                yield (n, s), r

    def close(self):
        self.bp.flush_all()
        self.pager.close()


def demo10():
    path = os.path.join(DATA, 'games.tbl')
    big = more_games(3000)
    h = HeapFile(path, fresh=True)
    rids = [h.insert(r) for r in big]
    h.close()
    print('3000 局放进 games.tbl：%d 页；前三行的 RID：' % (os.path.getsize(path) // PAGE), rids[:3], '…… 最后一行：', rids[-1])
    h = HeapFile(path, frames=8)
    h.pager.reads = 0
    print('按 RID', rids[1233], '取第 1234 局：', h.get(rids[1233]), '读了 %d 页' % h.pager.reads)
    h.pager.reads = 0
    cnt, tot = 0, 0
    for rid, r in h.scan():
        if r[3] >= 95:
            cnt += 1
            tot += r[3]
    print('找出得分 ≥ 95 的局：%d 局；可是行没有顺序，只能整张表扫一遍，读了 %d 页' % (cnt, h.pager.reads))
    import sqlite3
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE g (id INT, player INT, day INT, score INT, steps INT)')
    con.executemany('INSERT INTO g VALUES (?,?,?,?,?)', big)
    print('  和 SQLite 对答案：', (cnt, tot) == con.execute('SELECT COUNT(*), SUM(score) FROM g WHERE score >= 95').fetchone())
    gone = rids[::3]
    for rid in gone:
        h.delete(rid)
    before = h.pager.npages()
    for i in range(500):
        h.insert((3001 + i, 1, 61, 50, 99))
    print('删掉三分之一（1000 局），再放进 500 局：文件还是 %d 页（原来 %d 页），新行填进了删出来的空' % (h.pager.npages(), before))
    r0 = rids[1]
    r1 = h.update(r0, (2, 1, 1, 77, 88))
    r2 = h.update(r1, (2, 1, 1, 77, 88, '这一局有一段很长很长的备注' * 3))
    print('改一行：放得下原地改', r0, '→', r1, '；变长了放不下就搬家', r1, '→', r2, '（指向它的索引都要改）')
    h.close()
    h = HeapFile(path)
    n = sum(1 for _ in h.scan())
    print('关掉再打开，扫一遍：%d 行（3000 − 1000 + 500）' % n)
    h.close()


def demo():
    demo10()

#>> 11
# 第 11 步：B+ 树索引。一个结点就是一页：512 字节能放约 40 个键，三层就能管六万多行。
FANOUT = (PAGE - HDR - 4) // 12          # 一个键 8 字节 + 一个指针 4 字节：41 个孩子


class Node:
    __slots__ = ('leaf', 'keys', 'vals', 'kids', 'next')

    def __init__(self, leaf):
        self.leaf, self.keys, self.vals, self.kids, self.next = leaf, [], [], [], None


class BPTree:
    """m 是一个结点最多几个孩子（叶子最多 m − 1 个键）。visits 数一数碰了几个结点（几页）"""
    def __init__(self, m=FANOUT):
        self.m = m
        self.root = Node(True)
        self.visits = 0
        self.splits = 0

    def _leaf(self, key):
        n = self.root
        self.visits += 1
        while not n.leaf:
            i = bisect_right(n.keys, key)
            n = n.kids[i]
            self.visits += 1
        return n

    def search(self, key):
        n = self._leaf(key)
        i = bisect_left(n.keys, key)
        return n.vals[i] if i < len(n.keys) and n.keys[i] == key else None

    def range(self, lo, hi):
        n = self._leaf(lo)
        i = bisect_left(n.keys, lo)
        out = []
        while n:
            while i < len(n.keys):
                if n.keys[i] > hi:
                    return out
                out.append((n.keys[i], n.vals[i]))
                i += 1
            n, i = n.next, 0
            if n:
                self.visits += 1
        return out

    def insert(self, key, val):
        res = self._ins(self.root, key, val)
        if res:
            k, right = res
            r = Node(False)
            r.keys, r.kids = [k], [self.root, right]
            self.root = r

    def _ins(self, n, key, val):
        if n.leaf:
            i = bisect_left(n.keys, key)
            if i < len(n.keys) and n.keys[i] == key:
                n.vals[i] = val
                return None
            n.keys.insert(i, key)
            n.vals.insert(i, val)
            if len(n.keys) < self.m:
                return None
            self.splits += 1
            h = len(n.keys) // 2
            r = Node(True)
            r.keys, r.vals, n.keys, n.vals = n.keys[h:], n.vals[h:], n.keys[:h], n.vals[:h]
            r.next, n.next = n.next, r
            return r.keys[0], r                 # 叶子分裂：右边第一个键“复制”上去
        i = bisect_right(n.keys, key)
        res = self._ins(n.kids[i], key, val)
        if not res:
            return None
        k, right = res
        n.keys.insert(i, k)
        n.kids.insert(i + 1, right)
        if len(n.kids) <= self.m:
            return None
        self.splits += 1
        h = len(n.keys) // 2
        up = n.keys[h]
        r = Node(False)
        r.keys, r.kids = n.keys[h + 1:], n.kids[h + 1:]
        n.keys, n.kids = n.keys[:h], n.kids[:h + 1]
        return up, r                            # 内部结点分裂：中间的键“挪”上去

    def delete(self, key):
        found = self._del(self.root, key)
        if not self.root.leaf and len(self.root.kids) == 1:
            self.root = self.root.kids[0]       # 根只剩一个孩子：树矮一层
        return found

    def _min_keys(self, n):
        return (self.m + 1) // 2 - 1            # 除了根，每个结点至少 ⌈m/2⌉ 个孩子，即 ⌈m/2⌉ − 1 个键

    def _del(self, n, key):
        if n.leaf:
            i = bisect_left(n.keys, key)
            if i < len(n.keys) and n.keys[i] == key:
                n.keys.pop(i)
                n.vals.pop(i)
                return True
            return False
        i = bisect_right(n.keys, key)
        c = n.kids[i]
        found = self._del(c, key)
        if len(c.keys) >= self._min_keys(c):
            return found
        left = n.kids[i - 1] if i > 0 else None
        right = n.kids[i + 1] if i + 1 < len(n.kids) else None
        if left and len(left.keys) > self._min_keys(left):          # 向左兄弟借一个
            if c.leaf:
                c.keys.insert(0, left.keys.pop())
                c.vals.insert(0, left.vals.pop())
                n.keys[i - 1] = c.keys[0]
            else:
                c.keys.insert(0, n.keys[i - 1])
                n.keys[i - 1] = left.keys.pop()
                c.kids.insert(0, left.kids.pop())
        elif right and len(right.keys) > self._min_keys(right):     # 向右兄弟借一个
            if c.leaf:
                c.keys.append(right.keys.pop(0))
                c.vals.append(right.vals.pop(0))
                n.keys[i] = right.keys[0]
            else:
                c.keys.append(n.keys[i])
                n.keys[i] = right.keys.pop(0)
                c.kids.append(right.kids.pop(0))
        else:                                                         # 借不到：和兄弟合并
            if left:
                a, b, j = left, c, i - 1
            else:
                a, b, j = c, right, i
            if a.leaf:
                a.keys += b.keys
                a.vals += b.vals
                a.next = b.next
            else:
                a.keys += [n.keys[j]] + b.keys
                a.kids += b.kids
            n.keys.pop(j)
            n.kids.pop(j + 1)
        return found

    def height(self):
        h, n = 1, self.root
        while not n.leaf:
            n, h = n.kids[0], h + 1
        return h

    def nodes(self):
        out, todo = [], [self.root]
        while todo:
            n = todo.pop()
            out.append(n)
            if not n.leaf:
                todo += n.kids
        return out

    def check(self):
        """检查四条规矩：键有序、叶子一样深、结点不太满也不太空、叶子链表连着全部的键"""
        depth = set()

        def walk(n, lo, hi, d):
            assert n.keys == sorted(n.keys)
            assert all((lo is None or k >= lo) and (hi is None or k < hi) for k in n.keys)
            if n is not self.root:
                assert len(n.keys) >= self._min_keys(n), '结点太空'
            if n.leaf:
                assert len(n.keys) < self.m
                depth.add(d)
                return
            assert len(n.kids) == len(n.keys) + 1 <= self.m
            for i, c in enumerate(n.kids):
                walk(c, n.keys[i - 1] if i else lo, n.keys[i] if i < len(n.keys) else hi, d + 1)
        walk(self.root, None, None, 0)
        assert len(depth) <= 1
        n = self.root
        while not n.leaf:
            n = n.kids[0]
        ks = []
        while n:
            ks += n.keys
            n = n.next
        assert ks == sorted(ks)
        return len(ks)

    def fill(self):
        leaves = [n for n in self.nodes() if n.leaf]
        return sum(len(n.keys) for n in leaves) / (len(leaves) * (self.m - 1))


def bulk_load(items, m=FANOUT, fill=1.0):
    """已经排好序的一大批键：从下往上一层一层直接搭，叶子按 fill 装满，不用一个一个插"""
    t = BPTree(m)
    per = max((m + 1) // 2 - 1, int((m - 1) * fill))
    level = []
    for i in range(0, len(items), per):
        n = Node(True)
        n.keys = [k for k, v in items[i:i + per]]
        n.vals = [v for k, v in items[i:i + per]]
        if level:
            level[-1].next = n
        level.append(n)
    if len(level) > 1 and len(level[-1].keys) < (m + 1) // 2 - 1:      # 最后一个太空，和前一个匀一匀
        a, b = level[-2], level[-1]
        ks, vs = a.keys + b.keys, a.vals + b.vals
        if len(ks) <= m - 1:                      # 合成一个装得下，就合成一个
            a.keys, a.vals, a.next = ks, vs, None
            level.pop()
        else:
            h = len(ks) // 2
            a.keys, a.vals, b.keys, b.vals = ks[:h], vs[:h], ks[h:], vs[h:]
    firsts = [n.keys[0] for n in level]
    while len(level) > 1:
        up, fk = [], []
        per2 = max((m + 1) // 2, int(m * fill))
        groups = [list(range(i, min(i + per2, len(level)))) for i in range(0, len(level), per2)]
        if len(groups) > 1 and len(groups[-1]) < (m + 1) // 2:
            allg = groups[-2] + groups[-1]
            h = len(allg) // 2
            groups[-2:] = [allg] if len(allg) <= m else [allg[:h], allg[h:]]
        for g in groups:
            n = Node(False)
            n.kids = [level[j] for j in g]
            n.keys = [firsts[j] for j in g[1:]]
            up.append(n)
            fk.append(firsts[g[0]])
        level, firsts = up, fk
    t.root = level[0] if level else Node(True)
    return t


def demo11():
    print('一页 %d 字节，一个键 8 字节 + 一个指针 4 字节，一个结点最多 %d 个孩子' % (PAGE, FANOUT))
    for h in (1, 2, 3, 4):
        print('  %d 层的 B+ 树最多管 %s 个键' % (h, format((FANOUT - 1) * FANOUT ** (h - 1), ',')))
    rnd = random.Random(11)
    t, ref = BPTree(5), {}
    for step in range(4000):
        k = rnd.randint(1, 600)
        if rnd.random() < 0.6:
            t.insert(k, 'v%d' % k)
            ref[k] = 'v%d' % k
        else:
            assert t.delete(k) == (k in ref)
            ref.pop(k, None)
        if step % 97 == 0:
            assert t.check() == len(ref)
    assert t.check() == len(ref) and all(t.search(k) == v for k, v in ref.items())
    print('\n5 阶的小树随机插入、删除 4000 次，每隔一会儿检查四条规矩，最后和字典逐个对答案：都对')
    small = BPTree(4)
    for k in [5, 15, 25, 35, 45, 55, 65, 75]:
        small.insert(k, k)

    def show(n, d=0):
        print('    ' + '  ' * d + ('叶 ' if n.leaf else '内 ') + str(n.keys))
        if not n.leaf:
            for c in n.kids:
                show(c, d + 1)
    print('4 阶的树依次插入 5 15 25 35 45 55 65 75：')
    show(small.root)

    h = HeapFile(os.path.join(DATA, 'games.tbl'), fresh=True)
    big = more_games(3000)
    rids = {r[0]: h.insert(r) for r in big}
    h.close()
    idx = BPTree()
    for r in big:
        idx.insert((r[3], r[0]), rids[r[0]])       # 键是（得分, 局号），这样同分的也不重复
    idx.check()
    print('\n给 3000 局按得分建索引：%d 层，%d 个结点，叶子平均装满 %.0f%%' % (idx.height(), len(idx.nodes()), 100 * idx.fill()))
    h = HeapFile(os.path.join(DATA, 'games.tbl'))
    idx.visits = 0
    h.pager.reads = 0
    hits = idx.range((95, 0), (100, 10 ** 9))
    rows = [h.get(rid) for _, rid in hits]
    print('得分 ≥ 95：索引碰了 %d 个结点，找到 %d 个 RID，再回堆文件取行读了 %d 页；不用索引要读 %d 页' %
          (idx.visits, len(hits), h.pager.reads, h.pager.npages()))
    assert all(r[3] >= 95 for r in rows) and len(rows) == sum(1 for r in big if r[3] >= 95)
    idx.visits = 0
    print('得分恰好是 37 的第一局：', idx.range((37, 0), (37, 10 ** 9))[0][0], '碰了 %d 个结点' % idx.visits)
    h.close()
    keys = list(range(20000))
    for name, order in [('按顺序插', keys), ('乱序插', random.Random(3).sample(keys, len(keys)))]:
        t = BPTree()
        for k in order:
            t.insert(k, k)
        print('%s 2 万个键：%d 层，叶子平均装满 %.0f%%，分裂了 %d 次' % (name, t.height(), 100 * t.fill(), t.splits))
    for f in (1.0, 0.7):
        t = bulk_load([(k, k) for k in keys], fill=f)
        assert t.check() == len(keys)
        print('排好序一次搭起来（装满 %d%%）：%d 层，%d 个结点' % (100 * f, t.height(), len(t.nodes())))


def demo():
    demo11()

#>> 12
# 第 12 步：散列索引。算一下键的散列值，直接跳到那一桶：等值查找一两页就到，可是不能按范围找。
import zlib


def hkey(k):
    """固定的散列函数（Python 自带的 hash 每次运行都不一样，存到磁盘上不能用）"""
    return zlib.crc32(repr(k).encode('utf-8'))


class Extendible:
    """可扩展散列：目录有 2^全局深度 格，指向桶；桶满了就分裂，必要时目录翻倍"""
    def __init__(self, cap):
        self.cap, self.gd = cap, 0
        self.dir = [{'ld': 0, 'items': {}}]
        self.splits = self.doubles = 0

    def _b(self, k):
        return self.dir[hkey(k) & ((1 << self.gd) - 1)]

    def get(self, k):
        return self._b(k)['items'].get(k)

    def put(self, k, v):
        b = self._b(k)
        if k in b['items'] or len(b['items']) < self.cap:
            b['items'][k] = v
            return
        if b['ld'] == self.gd:                    # 桶的深度追上目录了：目录翻倍
            self.dir = self.dir + self.dir
            self.gd += 1
            self.doubles += 1
        b0, b1 = {'ld': b['ld'] + 1, 'items': {}}, {'ld': b['ld'] + 1, 'items': {}}
        bit = 1 << b['ld']
        for kk, vv in b['items'].items():
            (b1 if hkey(kk) & bit else b0)['items'][kk] = vv
        for i in range(len(self.dir)):
            if self.dir[i] is b:
                self.dir[i] = b1 if i & bit else b0
        self.splits += 1
        self.put(k, v)

    def buckets(self):
        return len({id(b) for b in self.dir})


class Linear:
    """线性散列：桶按顺序一个一个分裂（分裂指针 p），不管满的是哪一桶；溢出的先挂在溢出页上"""
    def __init__(self, cap, n0=4):
        self.cap, self.n0, self.level, self.p = cap, n0, 0, 0
        self.b = [[] for _ in range(n0)]
        self.count = 0

    def _i(self, k):
        h = hkey(k)
        i = h % (self.n0 << self.level)
        if i < self.p:
            i = h % (self.n0 << (self.level + 1))
        return i

    def get(self, k):
        return next((v for kk, v in self.b[self._i(k)] if kk == k), None)

    def put(self, k, v):
        self.b[self._i(k)].append((k, v))
        self.count += 1
        if self.count > 0.8 * self.cap * len(self.b):          # 装填因子超过 0.8 就分裂一桶
            old = self.b[self.p]
            self.b.append([])
            self.b[self.p] = []
            self.p += 1
            if self.p == self.n0 << self.level:
                self.level += 1
                self.p = 0
            for kk, vv in old:
                self.b[self._i(kk)].append((kk, vv))

    def pages(self):
        return sum(max(1, -(-len(x) // self.cap)) for x in self.b)


def demo12():
    e = Extendible(2)
    print('桶里最多放 2 个键，依次放进 8 个名字：')
    for name in ['小格', '豆子', '舅舅', '阿木', '米粒', '小满', '大块头', '小雨']:
        e.put(name, 1)
        print('  放进 %-4s 全局深度 %d，目录 %d 格，%d 个桶' % (name, e.gd, len(e.dir), e.buckets()))
    print('  目录：', ' '.join('%s:%s' % (format(i, '0%db' % e.gd), '/'.join(e.dir[i]['items'])) for i in range(len(e.dir))))
    big = more_games(3000)
    e = Extendible(36)
    for r in big:
        e.put(r[0], r)
    assert all(e.get(r[0]) == r for r in big)
    print('\n3000 局按局号放进可扩展散列（一桶一页，36 个键）：全局深度 %d，目录 %d 格，%d 个桶，平均装满 %.0f%%' %
          (e.gd, len(e.dir), e.buckets(), 100 * 3000 / (36 * e.buckets())))
    print('  找第 1234 局：目录在内存里，只读 1 页：', e.get(1234))
    lin = Linear(36)
    for r in big:
        lin.put(r[0], r)
    assert all(lin.get(r[0]) == r for r in big)
    print('线性散列：%d 个桶，加上溢出页一共 %d 页；它不需要目录，一次只分裂一桶' % (len(lin.b), lin.pages()))
    print('  找“局号 1000 到 1010”：散列把相邻的键打散到各处，只能每一桶都看：', lin.pages(), '页（B+ 树只要 3 页左右）')
    bad = [k for k in range(100000) if hkey(k) & 1023 == hkey(0) & 1023][:3]
    worst = Extendible(2)
    for k in bad:
        worst.put(k, 1)
    print('  最坏的情况：三个键 %s 的散列值最低 10 位都一样，桶里只能放 2 个，' % bad)
    print('  于是分裂 %d 次、目录翻到 %d 格才分开（都是同一个键时永远分不开，只能挂溢出页）' % (worst.splits, len(worst.dir)))


def demo():
    demo12()

#>> 13
# 第 13 步：LSM 树。写的时候不去改磁盘上的页，先记在内存里，攒满了一次性顺序写成一个排好序的文件；
# 文件多了在后台合并。写得快，读的时候要多看几个文件，靠布隆过滤器少看几个。
import hashlib
TOMB = '__删掉了__'


class Bloom:
    """布隆过滤器：m 位、k 个散列。说“没有”就一定没有，说“可能有”有时是假的"""
    def __init__(self, n, bits_per_key=10):
        self.m = max(8, n * bits_per_key)
        self.k = max(1, round(bits_per_key * math.log(2)))
        self.bits = bytearray((self.m + 7) // 8)

    def _hs(self, key):
        d = hashlib.blake2b(repr(key).encode('utf-8'), digest_size=16).digest()
        a, b = int.from_bytes(d[:8], 'little'), int.from_bytes(d[8:], 'little') | 1
        return [(a + i * b) % self.m for i in range(self.k)]

    def add(self, key):
        for h in self._hs(key):
            self.bits[h >> 3] |= 1 << (h & 7)

    def may(self, key):
        return all(self.bits[h >> 3] >> (h & 7) & 1 for h in self._hs(key))


class SSTable:
    """排好序、写好就不再改的一个文件：每 BLOCK 个键一块，另有每块第一个键的“稀疏索引”和布隆过滤器"""
    BLOCK = 32

    def __init__(self, items, bits=10):
        self.items = items
        self.fence = [items[i][0] for i in range(0, len(items), self.BLOCK)]
        self.bloom = Bloom(len(items), bits) if bits else None
        if self.bloom:
            for k, _ in items:
                self.bloom.add(k)

    def get(self, key, stats):
        if self.bloom and not self.bloom.may(key):
            stats['跳过'] += 1
            return None
        b = bisect_right(self.fence, key) - 1
        if b < 0:
            return None
        stats['读块'] += 1
        blk = self.items[b * self.BLOCK:(b + 1) * self.BLOCK]
        i = bisect_left(blk, (key,))
        if i < len(blk) and blk[i][0] == key:
            return blk[i][1]
        return None


def merge(runs):
    """几个排好序的文件合成一个：同一个键，新的盖旧的（runs 从新到旧）"""
    out = {}
    for run in reversed(runs):
        for k, v in run.items:
            out[k] = v
    return sorted(out.items())


class LSM:
    """分层合并：内存表满了写成第 0 层的一个文件；第 0 层超过 4 个文件就整层合进第 1 层；
    第 i 层（i ≥ 1）只有一个排好序的大文件，容量是上一层的 T 倍，满了就合进下一层"""
    def __init__(self, mem=256, T=4, bits=10):
        self.mem_cap, self.T, self.bits = mem, T, bits
        self.mem = {}
        self.l0 = []                 # 新的在前
        self.levels = []             # levels[0] 是第 1 层
        self.user = self.written = 0

    def put(self, k, v):
        self.user += 1
        self.mem[k] = v
        if len(self.mem) >= self.mem_cap:
            self.flush()

    def delete(self, k):
        self.put(k, TOMB)

    def flush(self):
        if not self.mem:
            return
        t = SSTable(sorted(self.mem.items()), self.bits)
        self.written += len(t.items)
        self.l0.insert(0, t)
        self.mem = {}
        if len(self.l0) > 4:
            self.compact(0)

    def compact(self, i):
        if i == 0:
            src = self.l0
            self.l0 = []
        else:
            src = [self.levels[i - 1]]
            self.levels[i - 1] = None
        if len(self.levels) <= i:
            self.levels.append(None)
        dst = self.levels[i]
        items = merge(src + ([dst] if dst else []))
        if i + 1 == len(self.levels) and all(x is None for x in self.levels[i + 1:]):
            items = [(k, v) for k, v in items if v != TOMB]    # 最底层：墓碑可以扔掉了
        t = SSTable(items, self.bits)
        self.written += len(items)
        self.levels[i] = t
        if len(items) > self.mem_cap * 4 * self.T ** (i + 1):
            self.compact(i + 1)

    def get(self, k, stats=None):
        stats = stats if stats is not None else {'跳过': 0, '读块': 0}
        if k in self.mem:
            v = self.mem[k]
            return None if v == TOMB else v
        for t in self.l0 + [x for x in self.levels if x]:
            v = t.get(k, stats)
            if v is not None:
                return None if v == TOMB else v
        return None

    def files(self):
        return len(self.l0) + sum(1 for x in self.levels if x)


def demo13():
    n, bpk = 20000, 10
    bl = Bloom(n, bpk)
    for i in range(n):
        bl.add(('有', i))
    fp = sum(bl.may(('没有', i)) for i in range(20000)) / 20000
    print('布隆过滤器：%d 个键，每个键 %d 位，%d 个散列函数' % (n, bpk, bl.k))
    print('  实测误报率 %.2f%%，公式 (1 − e^(−kn/m))^k 算出来 %.2f%%' % (100 * fp, 100 * (1 - math.exp(-bl.k * n / bl.m)) ** bl.k))
    rnd = random.Random(13)
    db, ref = LSM(), {}
    for i in range(30000):
        k = rnd.randint(1, 8000)
        if rnd.random() < 0.05:
            db.delete(k)
            ref.pop(k, None)
        else:
            db.put(k, i)
            ref[k] = i
    assert all(db.get(k) == ref.get(k) for k in range(1, 8001))
    print('\n随机写 3 万次（8000 个不同的键，5% 是删除）：和字典逐个对答案，都对')
    print('  现在：内存表 %d 个键，第 0 层 %d 个文件，下面各层：%s' %
          (len(db.mem), len(db.l0), [len(x.items) if x else 0 for x in db.levels]))
    print('  用户写了 %d 个键值，实际写进文件 %d 个：写放大 %.1f 倍（但全是顺序写、整块写）' % (db.user, db.written, db.written / db.user))
    for bits in (10, 0):
        d2 = LSM(bits=bits)
        r2 = random.Random(13)
        for i in range(30000):
            d2.put(r2.randint(1, 8000), i)
        st = {'跳过': 0, '读块': 0}
        for k in range(8001, 10001):
            d2.get(k, st)
        print('  找 2000 个不存在的键，%s：读了 %d 块，%d 次被过滤器挡掉' % ('有布隆过滤器' if bits else '没有过滤器', st['读块'], st['跳过']))
    t = BPTree()
    bp = BufferPool(None, 16, 'LRU')
    leaf_of = {}
    r3 = random.Random(13)
    writes = 0
    for i in range(30000):
        k = r3.randint(1, 8000)
        t.insert(k, i)
        n = t._leaf(k)
        pid = id(n)
        if pid not in leaf_of:
            leaf_of[pid] = len(leaf_of)
        before = bp.misses
        bp.get(leaf_of[pid])
        if bp.misses > before:
            writes += 1
    print('同样的写入换成 B+ 树、只有 16 个页框：大约要写 %d 页、每页 %d 字节，平均写一个键值写了 %.0f 字节（都是随机写）' %
          (writes, PAGE, writes * PAGE / 30000))
    print('LSM 写一个键值平均写 %.0f 字节（一个键值约 20 字节 × 写放大）' % (20 * db.written / db.user))


def demo():
    demo13()

#>> 14
# 第 14 步：列存储。同一列的值放在一起：只读要用的列，而且同一列的值很像，压缩得很小。
def rle(vals):
    """游程编码：连着一样的值记成（值, 几个）"""
    out = []
    for v in vals:
        if out and out[-1][0] == v:
            out[-1][1] += 1
        else:
            out.append([v, 1])
    return out


def bits_for(n):
    return max(1, (n).bit_length())


def dict_encode(vals):
    d = sorted(set(vals))
    pos = {v: i for i, v in enumerate(d)}
    return d, [pos[v] for v in vals]


def column_bytes(name, vals):
    """一列的几种存法各要多少字节"""
    raw = 8 * len(vals)
    lo, hi = min(vals), max(vals)
    packed = (bits_for(hi - lo) * len(vals) + 7) // 8 + 8           # 减去最小值后按位挤紧
    runs = rle(vals)
    r = len(runs) * (8 + 4)
    deltas = [vals[0]] + [b - a for a, b in zip(vals, vals[1:])]
    dr = len(rle(deltas)) * (8 + 4)
    d, codes = dict_encode(vals)
    de = len(d) * 8 + (bits_for(len(d) - 1) * len(vals) + 7) // 8
    best = min([('挤紧', packed), ('游程', r), ('差值再游程', dr), ('字典', de)], key=lambda x: x[1])
    return raw, packed, r, dr, de, best


class ColumnStore:
    """每 BLOCK 行一段；每段每列单独存，并记下这一段的最小值和最大值（区间图）"""
    BLOCK = 128

    def __init__(self, cols, rows):
        self.cols = cols
        self.data = {c: [r[i] for r in rows] for i, c in enumerate(cols)}
        self.n = len(rows)
        self.zone = {c: [(min(v[i:i + self.BLOCK]), max(v[i:i + self.BLOCK])) for i in range(0, self.n, self.BLOCK)]
                     for c, v in self.data.items()}

    def sum_where(self, want, col, lo, hi):
        """SELECT SUM(want) WHERE lo <= col <= hi：先看区间图跳过整段，只读用得到的段和列"""
        read, total = 0, 0
        for b, (mn, mx) in enumerate(self.zone[col]):
            if mx < lo or mn > hi:
                continue
            s = slice(b * self.BLOCK, (b + 1) * self.BLOCK)
            cv, wv = self.data[col][s], self.data[want][s]
            read += 2 * len(cv)
            total += sum(w for c, w in zip(cv, wv) if lo <= c <= hi)
        return total, read


def demo14():
    big = more_games(3000)
    cols = ['id', 'player', 'day', 'score', 'steps']
    row_bytes = sum(len(encode_row(r)) + 4 for r in big)
    print('3000 局按行存：%d 字节（%d 页）' % (row_bytes, len(pack_table(big))))
    print('\n按列存，每一列几种存法（字节）：')
    print('  %-7s %8s %8s %8s %10s %8s   最好的' % ('列', '原样', '挤紧', '游程', '差值再游程', '字典'))
    tot = 0
    for i, c in enumerate(cols):
        raw, packed, r, dr, de, best = column_bytes(c, [x[i] for x in big])
        tot += best[1]
        print('  %-7s %8d %8d %8d %10d %8d   %s %d' % (c, raw, packed, r, dr, de, best[0], best[1]))
    print('  每列挑最好的，加起来 %d 字节，是按行存的 %.0f 分之一' % (tot, row_bytes / tot))
    print('  ← id 一个比一个大 1，差值全是 1，游程编码只要一条；day 已经排好序，游程也很短；player 只有 5 种，3 位就够')
    cs = ColumnStore(cols, big)
    s, read = cs.sum_where('score', 'day', 20, 22)
    import sqlite3
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE g (id INT, player INT, day INT, score INT, steps INT)')
    con.executemany('INSERT INTO g VALUES (?,?,?,?,?)', big)
    ref = con.execute('SELECT SUM(score) FROM g WHERE day BETWEEN 20 AND 22').fetchone()[0]
    print('\nSELECT SUM(score) FROM games WHERE day BETWEEN 20 AND 22')
    print('  按行存：每一页都要读（每一行的五列一起读进来），%d 个值' % (3000 * 5))
    print('  按列存 + 区间图：只看 day 和 score 两列，跳过不可能的段，读了 %d 个值；结果 %d，SQLite 说 %d' % (read, s, ref))
    s2, read2 = cs.sum_where('score', 'score', 90, 100)
    print('  换成按得分筛（得分没有排序，每一段里都有高分）：区间图一段也跳不过，读了 %d 个值' % read2)


def demo():
    demo14()

#>> 15
# 第 15 步：外部排序。内存只有 B 页，表有几百页：先一段一段排好写回磁盘（顺串），再几路归并。
import heapq


class Disk:
    """一块假的磁盘：几个“文件”，每个文件是一串 512 字节的页。读一页、写一页都记账。
    （和第 8 步的 Pager 一样按页计数，只是放在内存里，跑得快、不留下文件）"""
    def __init__(self):
        self.files, self.reads, self.writes, self.n = {}, 0, 0, 0
        self._cache = {}

    def new(self, tag='run'):
        self.n += 1
        return '%s%d' % (tag, self.n)

    def read_page(self, name, i):
        self.reads += 1
        key = (name, i, id(self.files[name][i]))
        if key not in self._cache:                  # 解码过的页记下来，只为了让 Python 跑得快；读的次数照记
            self._cache[key] = [r for s, r in Page(self.files[name][i]).rows()]
        return self._cache[key]

    def rows(self, name):
        """一页一页地读（同一时刻只占一页内存）"""
        for i in range(len(self.files[name])):
            yield from self.read_page(name, i)

    def npages(self, name):
        return len(self.files[name])

    def drop(self, name):
        del self.files[name]


class Writer:
    """输出缓冲：攒满一页才写一次盘"""
    def __init__(self, disk, name):
        self.disk, self.name, self.p = disk, name, Page()
        disk.files[name] = []

    def add(self, row):
        rec = encode_row(row)
        if self.p.insert(rec) is None:
            self.flush()
            self.p.insert(rec)

    def flush(self):
        if self.p.nslots:
            self.disk.files[self.name].append(bytes(self.p.b))
            self.disk.writes += 1
            self.p = Page()

    def close(self):
        self.flush()
        return self.name


def write_table(disk, rows, tag='t'):
    w = Writer(disk, disk.new(tag))
    for r in rows:
        w.add(r)
    return w.close()


def ext_sort(disk, src, B, key):
    """B 页内存的外部排序。第 0 趟：每次读 B 页、排好、写成一个顺串；
    以后每趟：B − 1 页当输入缓冲、1 页当输出缓冲，B − 1 路归并。返回 (结果文件, 趟数, 第 0 趟的顺串数)"""
    runs, N = [], disk.npages(src)
    for i in range(0, N, B):
        chunk = [r for j in range(i, min(i + B, N)) for r in disk.read_page(src, j)]
        chunk.sort(key=key)
        runs.append(write_table(disk, chunk, 'run'))
    first, passes = len(runs), 1
    while len(runs) > 1:
        nxt = []
        for i in range(0, len(runs), B - 1):
            group = runs[i:i + B - 1]
            w = Writer(disk, disk.new('run'))
            for r in heapq.merge(*(disk.rows(g) for g in group), key=key):
                w.add(r)
            nxt.append(w.close())
            for g in group:
                disk.drop(g)
        runs, passes = nxt, passes + 1
    return runs[0], passes, first


def sort_cost(N, B):
    """书上的公式：2N × (1 + ⌈log_{B−1} ⌈N/B⌉⌉)"""
    runs = math.ceil(N / B)
    p = 0
    while runs > 1:
        runs = math.ceil(runs / (B - 1)); p += 1
    return 2 * N * (1 + p), 1 + p


def replacement_runs(rows, M, key):
    """置换选择：内存里放 M 行的一个小顶堆；吐出最小的，读进下一行，
    新来的比刚吐出的还小，就留到下一个顺串。返回每个顺串的长度"""
    it = iter(rows)
    heap = [(key(r), i, r) for i, r in zip(range(M), it)]
    heapq.heapify(heap)
    lens, cur, later, cnt = [], 0, [], M
    last = None
    while heap or later:
        if not heap:
            lens.append(cur); cur = 0
            heap, later = later, []
            heapq.heapify(heap)
            last = None
        k, _, r = heapq.heappop(heap)
        last, cur = k, cur + 1
        nx = next(it, None)
        if nx is not None:
            cnt += 1
            item = (key(nx), cnt, nx)
            (heapq.heappush(heap, item) if item[0] >= last else later.append(item))
    lens.append(cur)
    return lens


def demo15():
    big = more_games(3000)
    disk = Disk()
    src = write_table(disk, big, 'games')
    N = disk.npages(src)
    print('三千局按得分排序（得分一样按局号）。表有 %d 页，每页约 %d 行' % (N, round(len(big) / N)))
    key = lambda r: (r[3], r[0])
    want = sorted(big, key=key)
    print('  %-8s %8s %6s %10s %12s' % ('内存几页', '第0趟顺串', '趟数', '实际读写页', '公式'))
    for B in (3, 5, 12, 50, 335):
        disk.reads = disk.writes = 0
        out, passes, first = ext_sort(disk, src, B, key)
        got = list(disk.rows(out))
        assert got == want
        disk.reads -= disk.npages(out)          # 刚才检查结果时读的不算
        cost, p2 = sort_cost(N, B)
        print('  B = %-5d %8d %6d %10d %12s' % (B, first, passes, disk.reads + disk.writes, '%d（%d 趟）' % (cost, p2)))
        disk.drop(out)
    print('  ← 每一趟都把整张表读一遍、写一遍；内存越大，趟数越少。B = 335 时一趟就排完（内存装得下整张表）')
    M = 5 * round(len(big) / N)
    for name, rows, k in [('按得分（乱的）', big, key), ('按局号（本来就排好了）', big, lambda r: r[0]),
                          ('按局号倒过来', big[::-1], lambda r: r[0])]:
        lens = replacement_runs(rows, M, k)
        print('置换选择，内存放 %d 行，%s：%d 个顺串，平均每个 %.0f 行（普通办法每个 %d 行，%d 个）' %
              (M, name, len(lens), sum(lens) / len(lens), M, math.ceil(len(rows) / M)))
    import sqlite3
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE g (id INT, player INT, day INT, score INT, steps INT)')
    con.executemany('INSERT INTO g VALUES (?,?,?,?,?)', big)
    ref = con.execute('SELECT * FROM g ORDER BY score, id').fetchall()
    print('和 SQLite 的 ORDER BY score, id 对答案：%s' % ('一样' if ref == want else '不一样'))


def demo():
    demo15()

#>> 16
# 第 16 步：连接算法。games（三千局）和 digs（六千条挖矿记录，每条记着是第几局挖的）按局号连起来。
# 同一个结果，五种算法，读的页数差几百倍。


def more_digs(n=6000, seed=16):
    """挖矿记录：编号, 第几局, x, y, 挖到什么（物品编号）。按编号存，局号是乱的"""
    rnd = random.Random(seed)
    return [(i + 1, rnd.randint(1, 3000), rnd.randint(0, 15), rnd.randint(0, 9), rnd.choice([1, 1, 1, 2, 2, 3, 8, 10]))
            for i in range(n)]


def join_block_nl(disk, R, S, B, ra, sb, out):
    """块嵌套循环：B − 2 页装外表 R 的一块（建一个小散列表），1 页读内表 S，1 页输出。
    B = 3 时就是“一页一页”的嵌套循环"""
    NR = disk.npages(R)
    for i in range(0, NR, B - 2):
        block = {}
        for j in range(i, min(i + B - 2, NR)):
            for r in disk.read_page(R, j):
                block.setdefault(r[ra], []).append(r)
        for s in disk.rows(S):
            for r in block.get(s[sb], ()):
                out.append(r + s)


def join_index_nl(disk, R, S, tree, ra, out):
    """索引嵌套循环：外表每一行，到内表的 B+ 树索引里找（碰几个结点算几页），
    每找到一条，再按行号去内表读那一页（没有聚簇，最坏每条一页）"""
    for r in disk.rows(R):
        for (k, sid), (pno, slot) in tree.range((r[ra], 0), (r[ra], 10 ** 9)):
            row = disk.read_page(S, pno)[slot]
            out.append(r + row)


def join_sort_merge(disk, R, S, B, ra, sb, out):
    """排序归并：两边都按连接列外部排序，再像拉拉链一样一起往前走"""
    r_s, _, _ = ext_sort(disk, R, B, key=lambda r: r[ra])
    s_s, _, _ = ext_sort(disk, S, B, key=lambda s: s[sb])
    ri, si = disk.rows(r_s), disk.rows(s_s)
    r, s = next(ri, None), next(si, None)
    while r is not None and s is not None:
        if r[ra] < s[sb]:
            r = next(ri, None)
        elif r[ra] > s[sb]:
            s = next(si, None)
        else:
            k, rs, ss = r[ra], [], []
            while r is not None and r[ra] == k:
                rs.append(r); r = next(ri, None)
            while s is not None and s[sb] == k:
                ss.append(s); s = next(si, None)
            out.extend(x + y for x in rs for y in ss)


def join_grace_hash(disk, R, S, B, ra, sb, out, stat=None):
    """格雷斯散列连接：先用同一个散列函数把两边各分成 B − 1 份写回磁盘，
    再一份一份地：R 的这一份在内存里建散列表（要放得进 B − 2 页），S 的同一份来探。
    R 的某一份还是太大，就换一个散列函数把这一份再分一次（递归分区）"""
    k = B - 1
    stat = stat if stat is not None else {}
    def part(T, c, salt):
        ws = [Writer(disk, disk.new('part')) for _ in range(k)]
        for r in disk.rows(T):
            ws[hkey((salt, r[c])) % k].add(r)
        return [w.close() for w in ws]
    def go(a, b, depth):
        if disk.npages(a) <= B - 2 or depth > 4:
            stat['最深'] = max(stat.get('最深', 0), depth)
            table = {}
            for r in disk.rows(a):
                table.setdefault(r[ra], []).append(r)
            for s in disk.rows(b):
                for r in table.get(s[sb], ()):
                    out.append(r + s)
            return
        pa, pb = part(a, ra, depth), part(b, sb, depth)
        for x, y in zip(pa, pb):
            go(x, y, depth + 1)
    go(R, S, 0)
    return stat


def demo16():
    games, digs = more_games(3000), more_digs()
    disk = Disk()
    R, S = write_table(disk, games, 'games'), write_table(disk, digs, 'digs')
    M, N = disk.npages(R), disk.npages(S)
    pr, ps = len(games), len(digs)
    B = 12
    print('games：%d 行 %d 页（M）；digs：%d 行 %d 页（N）；内存 B = %d 页' % (pr, M, ps, N, B))
    print('SELECT * FROM games g JOIN digs d ON g.id = d.game\n')
    import sqlite3
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE g (id INT, player INT, day INT, score INT, steps INT)')
    con.execute('CREATE TABLE d (id INT, game INT, x INT, y INT, item INT)')
    con.executemany('INSERT INTO g VALUES (?,?,?,?,?)', games)
    con.executemany('INSERT INTO d VALUES (?,?,?,?,?)', digs)
    ref = sorted(con.execute('SELECT * FROM g JOIN d ON g.id = d.game').fetchall())
    items = sorted(((s[1], s[0]), (n, i)) for n in range(N) for i, s in enumerate(disk.read_page(S, n)))
    tree = bulk_load(items)
    disk.reads = disk.writes = 0
    print('  %-22s %10s   %s' % ('算法', '读写页数', '公式'))
    print('  %-22s %10s   M + 行数(R) × N = %d（没真跑：要比较 1800 万对）' % ('一行一行的嵌套循环', '—', M + pr * N))
    rows = [
        ('一页一页的嵌套循环', lambda o: join_block_nl(disk, R, S, 3, 0, 1, o), 'M + M × N = %d' % (M + M * N)),
        ('块嵌套循环（B = 12）', lambda o: join_block_nl(disk, R, S, B, 0, 1, o), 'M + ⌈M/(B−2)⌉ × N = %d' % (M + math.ceil(M / (B - 2)) * N)),
        ('索引嵌套循环', lambda o: join_index_nl(disk, R, S, tree, 0, o), 'M + 行数(R) × (树高 + 匹配数)'),
        ('排序归并（B = 12）', lambda o: join_sort_merge(disk, R, S, B, 0, 1, o), '两边排序 + (M + N)'),
        ('格雷斯散列（B = 12）', lambda o: join_grace_hash(disk, R, S, B, 0, 1, o), '分两次才放得下：约 5(M + N) = %d' % (5 * (M + N))),
        ('格雷斯散列（B = 24）', lambda o: join_grace_hash(disk, R, S, 24, 0, 1, o), '分一次就放得下：约 3(M + N) = %d' % (3 * (M + N))),
    ]
    for name, f, formula in rows:
        disk.reads = disk.writes = 0
        tree.visits = 0
        out = []
        f(out)
        assert sorted(out) == ref, name
        extra = tree.visits
        print('  %-22s %10d   %s' % (name, disk.reads + disk.writes + extra, formula))
    print('\n五种算法连出来都是 %d 行，和 SQLite 一样。' % len(ref))
    print('格雷斯散列：B = 12 时 games 分成 11 份，每份约 %d 页，放不进 10 页，只好每份再分一次；'
          'B = 24 时分成 23 份，每份约 %d 页，放得下（要 B − 2 ≥ M/(B − 1)，大约 B ≥ √M）' % (round(M / 11), round(M / 23)))
    print('索引的树高 %d；平均每局挖了 %.1f 次，所以索引嵌套循环大约每局碰 %d 个结点 + %.0f 页' %
          (tree.height(), ps / pr, tree.height(), ps / pr))
    print('如果内存有 %d 页（装得下整个 games），直接在内存里建散列表：只读 M + N = %d 页' % (M + 2, M + N))


def demo():
    demo16()

#>> 17
# 第 17 步：执行模型。一个查询拆成一串“算子”，每个算子都只会三件事：open、next、close。
# 上面的算子要一行，就向下面的算子要一行（火山模型）；再试试一次要一批、以及把查询直接写成 Python 代码。
NEXT = [0]          # 一共调了几次 next


class Op:
    kids = ()

    def open(self):
        for k in self.kids:
            k.open()

    def close(self):
        for k in self.kids:
            k.close()

    def tree(self, d=0):
        return '  ' * d + self.label + '\n' + ''.join(k.tree(d + 1) for k in self.kids)

    def __iter__(self):
        self.open()
        while True:
            r = self.next()
            if r is None:
                break
            yield r
        self.close()


class Scan(Op):
    def __init__(self, name, rows):
        self.rows, self.label = rows, '扫描 ' + name

    def open(self):
        self.i = 0

    def next(self):
        NEXT[0] += 1
        if self.i >= len(self.rows):
            return None
        self.i += 1
        return self.rows[self.i - 1]


class Filter(Op):
    def __init__(self, child, pred, text):
        self.kids, self.pred, self.label = (child,), pred, '筛选 ' + text

    def next(self):
        NEXT[0] += 1
        while True:
            r = self.kids[0].next()
            if r is None or self.pred(r):
                return r


class Project(Op):
    def __init__(self, child, fn, text):
        self.kids, self.fn, self.label = (child,), fn, '投影 ' + text

    def next(self):
        NEXT[0] += 1
        r = self.kids[0].next()
        return None if r is None else self.fn(r)


class HashJoin(Op):
    """open 时把左边（建表的一边）全部读进一个散列表；next 时从右边一行一行来探"""
    def __init__(self, build, probe, bk, pk, text):
        self.kids, self.bk, self.pk, self.label = (build, probe), bk, pk, '散列连接 ' + text

    def open(self):
        Op.open(self)
        self.table = {}
        while True:
            r = self.kids[0].next()
            if r is None:
                break
            self.table.setdefault(self.bk(r), []).append(r)
        self.pending = []

    def next(self):
        NEXT[0] += 1
        while not self.pending:
            s = self.kids[1].next()
            if s is None:
                return None
            self.pending = [r + s for r in self.table.get(self.pk(s), ())]
        return self.pending.pop(0)


class Sort(Op):
    """要排序就得先把下面的全部要来（物化），这里流水线断了"""
    def __init__(self, child, key, text, desc=False):
        self.kids, self.key, self.desc, self.label = (child,), key, desc, '排序 ' + text

    def open(self):
        Op.open(self)
        rows = []
        while True:
            r = self.kids[0].next()
            if r is None:
                break
            rows.append(r)
        self.rows, self.i = sorted(rows, key=self.key, reverse=self.desc), 0

    def next(self):
        NEXT[0] += 1
        if self.i >= len(self.rows):
            return None
        self.i += 1
        return self.rows[self.i - 1]


class HashAgg(Op):
    """分组聚合：也要先全部要来。aggs = [('COUNT', None) 或 ('AVG', 取值函数) …]"""
    def __init__(self, child, group, aggs, text):
        self.kids, self.group, self.aggs, self.label = (child,), group, aggs, '分组 ' + text

    def open(self):
        Op.open(self)
        g = {}
        while True:
            r = self.kids[0].next()
            if r is None:
                break
            g.setdefault(self.group(r), []).append(r)
        out = []
        for k, rs in g.items():
            vals = []
            for f, fn in self.aggs:
                xs = [fn(r) for r in rs] if fn else rs
                vals.append(len(xs) if f == 'COUNT' else sum(xs) if f == 'SUM' else sum(xs) / len(xs))
            out.append(k + tuple(vals))
        self.rows, self.i = out, 0

    def next(self):
        NEXT[0] += 1
        if self.i >= len(self.rows):
            return None
        self.i += 1
        return self.rows[self.i - 1]


class Limit(Op):
    def __init__(self, child, n):
        self.kids, self.n, self.label = (child,), n, '只要 %d 行' % n

    def open(self):
        Op.open(self)
        self.k = 0

    def next(self):
        NEXT[0] += 1
        if self.k >= self.n:
            return None
        self.k += 1
        return self.kids[0].next()


def run_ops(plan):
    NEXT[0] = 0
    return list(plan), NEXT[0]


def vector_sum(rows, lo, hi, batch=1024):
    """向量化：一次处理一批（这里一批 1024 行），每个算子一次干完一整批"""
    total = 0
    for i in range(0, len(rows), batch):
        b = rows[i:i + batch]                              # 扫描：一批
        b = [r for r in b if lo <= r[2] <= hi]             # 筛选：一整批一起筛
        total += sum(r[3] for r in b)                      # 聚合：一整批一起加
    return total


def compile_sum(lo, hi):
    """编译：把这个查询直接写成一段 Python 代码，再让 Python 把它变成可以运行的函数"""
    src = ('def q(rows):\n'
           '    total = 0\n'
           '    for r in rows:\n'
           '        if %d <= r[2] <= %d:\n'
           '            total += r[3]\n'
           '    return total\n') % (lo, hi)
    env = {}
    exec(src, env)
    return env['q'], src


def demo17():
    games = more_games(3000)
    plan = Sort(HashAgg(HashJoin(Scan('players', PLAYERS),
                                 Filter(Scan('games', games), lambda g: 10 <= g[2] <= 30, 'day BETWEEN 10 AND 30'),
                                 lambda p: p[0], lambda g: g[1], 'p.id = g.player'),
                        lambda r: (r[1],), [('COUNT', None), ('AVG', lambda r: r[7])], 'p.name，COUNT(*)，AVG(g.score)'),
                lambda r: r[0], 'p.name')
    print('SELECT p.name, COUNT(*), AVG(g.score) FROM players p JOIN games g ON p.id = g.player')
    print('  WHERE g.day BETWEEN 10 AND 30 GROUP BY p.name ORDER BY p.name\n')
    print('执行计划（下面的先干活，每个算子只会 open、next、close）：')
    print(plan.tree(1), end='')
    rows, calls = run_ops(plan)
    import sqlite3
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE p (id INT, name TEXT, hp INT, joined TEXT)')
    con.execute('CREATE TABLE g (id INT, player INT, day INT, score INT, steps INT)')
    con.executemany('INSERT INTO p VALUES (?,?,?,?)', PLAYERS)
    con.executemany('INSERT INTO g VALUES (?,?,?,?,?)', games)
    ref = con.execute('SELECT p.name, COUNT(*), AVG(g.score) FROM p JOIN g ON p.id = g.player '
                      'WHERE g.day BETWEEN 10 AND 30 GROUP BY p.name ORDER BY p.name').fetchall()
    for r in rows:
        print('  %s  %d 局  平均 %.2f' % r)
    print('一共调了 %d 次 next；和 SQLite 对答案：%s' % (calls, '一样' if [(a, b, round(c, 6)) for a, b, c in rows] ==
                                                [(a, b, round(c, 6)) for a, b, c in ref] else '不一样'))
    hi = Filter(Scan('games', games), lambda g: g[3] >= 95, 'score >= 95')
    r1, c1 = run_ops(Limit(hi, 5))
    r2, c2 = run_ops(Limit(Sort(Filter(Scan('games', games), lambda g: g[3] >= 95, 'score >= 95'), lambda g: -g[3], 'score DESC'), 5))
    print('\nLIMIT 5，前面没有排序：调了 %d 次 next 就停了（找到 5 局就够，后面的根本没读）' % c1)
    print('LIMIT 5，前面要按得分排序：调了 %d 次 next（排序得先把三千局全要来）' % c2)
    big = more_games(300000)
    lo, hi_ = 10, 30
    t = time.perf_counter()
    plan = HashAgg(Filter(Scan('games', big), lambda g: lo <= g[2] <= hi_, ''), lambda r: (), [('SUM', lambda r: r[3])], '')
    v1 = list(plan)[0][0]
    t1 = time.perf_counter() - t
    t = time.perf_counter()
    v2 = vector_sum(big, lo, hi_)
    t2 = time.perf_counter() - t
    q, src = compile_sum(lo, hi_)
    t = time.perf_counter()
    v3 = q(big)
    t3 = time.perf_counter() - t
    assert v1 == v2 == v3
    print('\n三十万局算 SUM(score) WHERE day BETWEEN 10 AND 30 = %d，三种做法：' % v1)
    print('  一次一行（火山）：%5.0f 毫秒' % (t1 * 1000))
    print('  一次一批（向量化）：%5.0f 毫秒' % (t2 * 1000))
    print('  编译成代码：%5.0f 毫秒（时间每次运行都会略有不同）' % (t3 * 1000))
    print('编译出来的代码是：')
    print(''.join('    ' + l + '\n' for l in src.strip().split('\n')), end='')


def demo():
    demo17()

#>> 18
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

#>> 19
# 第 19 步：代价估计和连接顺序。优化器不能先把每种做法都跑一遍，只能“猜”每一步出来几行：
# 靠统计信息（行数、不同值个数、最小最大值、直方图）。再用动态规划挑一个连接顺序。


class Stats:
    def __init__(self, cols, rows, buckets=10):
        self.n, self.cols, self.col = len(rows), cols, {}
        for i, c in enumerate(cols):
            v = sorted(r[i] for r in rows if r[i] is not None)
            if not v or not isinstance(v[0], (int, float)):
                self.col[c] = {'V': len(set(v)), 'lo': None, 'hi': None}
                continue
            lo, hi = v[0], v[-1]
            w = (hi - lo + 1) / buckets
            width = [0] * buckets                      # 等宽直方图：每个桶的范围一样宽，数一数有几个
            for x in v:
                width[min(buckets - 1, int((x - lo) / w))] += 1
            depth = [v[min(len(v) - 1, (len(v) * j) // buckets)] for j in range(buckets)] + [hi]   # 等深：每个桶一样多行，记分界
            self.col[c] = {'V': len(set(v)), 'lo': lo, 'hi': hi, 'w': w, 'width': width, 'depth': depth}

    def eq(self, c):
        return 1 / self.col[c]['V']

    def rng(self, c, a, b, how='uniform'):
        """估计 a ≤ c ≤ b 的比例。uniform：只看最小最大值；width：用等宽直方图；depth：用等深直方图"""
        s = self.col[c]
        a, b = max(a, s['lo']), min(b, s['hi'])
        if a > b:
            return 0.0
        if how == 'uniform':
            return (b - a + 1) / (s['hi'] - s['lo'] + 1)
        if how == 'width':
            tot = 0
            for j, cnt in enumerate(s['width']):
                x0, x1 = s['lo'] + j * s['w'], s['lo'] + (j + 1) * s['w']
                ov = max(0, min(b + 1, x1) - max(a, x0))
                tot += cnt * ov / s['w']
            return tot / self.n
        d = s['depth']
        tot = 0
        for j in range(len(d) - 1):
            x0, x1 = d[j], d[j + 1] + (1 if j == len(d) - 2 else 0)
            if x1 <= x0:
                x1 = x0 + 1
            ov = max(0, min(b + 1, x1) - max(a, x0))
            tot += ov / (x1 - x0) / (len(d) - 1)
        return tot


def join_size(nr, ns, vr, vs):
    """连接 R.a = S.b 的估计：|R| × |S| / max(V(R,a), V(S,b))"""
    return nr * ns / max(vr, vs)


def demo19_stats(games):
    st = Stats(['id', 'player', 'day', 'score', 'steps'], games)
    print('games 的统计信息：%d 行；不同值个数' % st.n, ' '.join('%s %d' % (c, st.col[c]['V']) for c in st.cols))
    print('  得分的等宽直方图（0—100 分成 10 段，每段几局）：', st.col['score']['width'])
    print('  得分的等深直方图（每段 300 局，分界是）：', st.col['score']['depth'])
    cases = [('day BETWEEN 20 AND 22', lambda g: 20 <= g[2] <= 22, lambda h: st.rng('day', 20, 22, h)),
             ('score >= 95', lambda g: g[3] >= 95, lambda h: st.rng('score', 95, 100, h)),
             ('steps BETWEEN 20 AND 40', lambda g: 20 <= g[4] <= 40, lambda h: st.rng('steps', 20, 40, h)),
             ('player = 1', lambda g: g[1] == 1, lambda h: st.eq('player') if h == 'uniform' else st.rng('player', 1, 1, h)),
             ('day <= 10 AND id <= 500', lambda g: g[2] <= 10 and g[0] <= 500,
              lambda h: st.rng('day', 1, 10, h) * st.rng('id', 1, 500, h))]
    print('\n  %-26s %6s %8s %8s %8s' % ('条件', '实际', '只看最值', '等宽', '等深'))
    for text, f, est in cases:
        real = sum(1 for g in games if f(g))
        print('  %-26s %6d %8.0f %8.0f %8.0f' % (text, real, est('uniform') * st.n, est('width') * st.n, est('depth') * st.n))
    print('  ← player 不均匀（1、2、3 号各占四分之一），1/V 估成五分之一；最后一行 day 和 id 是一起变大的，')
    print('     把两个比例直接相乘（假设互不相干）估成 83，实际 500。等深直方图碰上只有五种值的列也会估偏')
    return st


def demo19_order(T):
    """四张表的连接顺序：只考虑左深树、不做积。代价 = 所有中间结果的行数加起来"""
    p = [r for r in T['players'].rows if r[1] == '小格']
    i = [r for r in T['items'].rows if r[1] == '煤']
    g, d = T['games'].rows, T['digs'].rows
    rel = {'p': p, 'g': g, 'd': d, 'i': i}
    stats = {a: Stats(T[n].cols, T[n].rows) for a, n in [('p', 'players'), ('g', 'games'), ('d', 'digs'), ('i', 'items')]}
    est_n = {'p': len(T['players'].rows) * stats['p'].eq('name'), 'i': len(T['items'].rows) * stats['i'].eq('name'),
             'g': len(g), 'd': len(d)}
    edges = {frozenset('pg'): ('p', 0, 'g', 1), frozenset('gd'): ('g', 0, 'd', 1), frozenset('di'): ('d', 4, 'i', 0)}
    V = {('p', 0): stats['p'].col['id']['V'], ('g', 1): stats['g'].col['player']['V'], ('g', 0): stats['g'].col['id']['V'],
         ('d', 1): stats['d'].col['game']['V'], ('d', 4): stats['d'].col['item']['V'], ('i', 0): stats['i'].col['id']['V']}

    def est(S):           # 一个集合连起来估计几行：基表行数相乘，每条连接边除以 max(V, V)
        n = 1.0
        for a in S:
            n *= est_n[a]
        for e, (a, ca, b, cb) in edges.items():
            if e <= S:
                n /= max(V[(a, ca)], V[(b, cb)])
        return n

    def connected(S, x):
        return any(frozenset((a, x)) in edges for a in S)

    best = {frozenset(a): (0.0, a) for a in rel}         # 动态规划：每个子集最便宜的左深顺序
    for size in range(2, 5):
        for S in itertools.combinations('pgdi', size):
            S = frozenset(S)
            for x in S:
                L = S - {x}
                if L in best and connected(L, x):
                    c = best[L][0] + est(S)
                    if S not in best or c < best[S][0]:
                        best[S] = (c, best[L][1] + x)

    def actual(order):     # 真的按这个顺序做散列连接，数中间结果
        cur, have, tot, sizes = [dict(zip(['%s%d' % (order[0], k) for k in range(len(rel[order[0]][0]))], r)) for r in rel[order[0]]], {order[0]}, 0, []
        for x in order[1:]:
            e = next(edges[frozenset((a, x))] for a in have if frozenset((a, x)) in edges)
            a, ca, b, cb = e
            mine, other = (cb, (a, ca)) if b == x else (ca, (b, cb))
            idx = {}
            for r in rel[x]:
                idx.setdefault(r[mine], []).append(r)
            cur = [dict(c, **{'%s%d' % (x, k): v for k, v in enumerate(r)}) for c in cur for r in idx.get(c['%s%d' % other], ())]
            have.add(x)
            tot += len(cur)
            sizes.append(len(cur))
        return tot, sizes

    orders = [o for o in itertools.permutations('pgdi') if all(connected(set(o[:k]), o[k]) for k in range(1, 4))]
    rows = []
    for o in orders:
        c = sum(est(frozenset(o[:k])) for k in range(2, 5))
        a, sizes = actual(o)
        rows.append((c, ''.join(o), a, sizes))
    rows.sort()
    names = {'p': 'players(小格)', 'g': 'games', 'd': 'digs', 'i': 'items(煤)'}
    print('\n四张表：players 只要小格（估 %.0f 行），items 只要煤（估 %.0f 行），games %d 行，digs %d 行' %
          (est_n['p'], est_n['i'], len(g), len(d)))
    print('不做积的左深顺序一共 %d 种（4! = 24 种里排掉了中途要做积的）：' % len(orders))
    print('  %-34s %10s %10s   各步实际行数' % ('顺序', '估的代价', '实际代价'))
    for c, o, a, sizes in rows:
        print('  %-34s %10.0f %10d   %s' % (' ⋈ '.join(names[x] for x in o), c, a, sizes))
    print('动态规划挑出来的：%s（估的代价 %.0f）' % (' ⋈ '.join(names[x] for x in best[frozenset('pgdi')][1]), best[frozenset('pgdi')][0]))


def demo19():
    T = tables18()
    demo19_stats(T['games'].rows)
    demo19_order(T)


def demo():
    demo19()

#>> 20
# 第 20 步：执行计划。把前面的零件装起来：表放在磁盘上的堆文件里，得分上有一个 B+ 树索引，
# 每条查询先估一估“扫全表”和“走索引”各要读几页，挑便宜的，用 EXPLAIN 说出来，再真的去读页。


class Param:
    def __init__(self, i):
        self.i = i


def bind(e, args):
    if isinstance(e, tuple):
        if len(e) == 2 and e[0] == 'val' and isinstance(e[1], Param):
            return ('val', args[e[1].i])
        return tuple(bind(x, args) for x in e)
    if isinstance(e, list):
        return [bind(x, args) for x in e]
    if isinstance(e, dict):
        return {k: bind(v, args) for k, v in e.items()}
    return e


class Engine:
    COLS = ['id', 'player', 'day', 'score', 'steps']

    def __init__(self, rows, frames=4):
        self.heap = HeapFile(os.path.join(DATA, 'games20.tbl'), frames=frames, fresh=True)
        rids = [self.heap.insert(r) for r in rows]
        self.heap.bp.flush_all()
        self.npages = self.heap.pager.npages()
        self.idx = {'id': bulk_load(sorted((r[0], rid) for r, rid in zip(rows, rids))),
                    'score': bulk_load(sorted(((r[3], r[0]), rid) for r, rid in zip(rows, rids)))}
        self.stats = Stats(self.COLS, rows)
        self.cache = {}

    def ranges(self, preds):
        """从 WHERE 的条件里找出“列 比较 常数”，变成每一列的 [下界, 上界]"""
        out = {}
        for p in preds:
            if p[0] == 'bin' and p[2][0] == 'col' and p[3][0] == 'val':
                c, op, v = p[2][1].split('.')[-1], p[1], p[3][1]
                lo, hi = out.get(c, (-10 ** 9, 10 ** 9))
                if op == '=':
                    lo, hi = max(lo, v), min(hi, v)
                elif op in ('>=', '>'):
                    lo = max(lo, v + (op == '>'))
                elif op in ('<=', '<'):
                    hi = min(hi, v - (op == '<'))
                out[c] = (lo, hi)
        return out

    def plan(self, q):
        preds = conj(q['where'])
        rg = self.ranges(preds)
        best = ('SCAN games', self.npages, None)
        for c, (lo, hi) in rg.items():
            if c not in self.idx:
                continue
            t = self.idx[c]
            est = self.stats.n * (self.stats.eq(c) if lo == hi else self.stats.rng(c, lo, hi))
            if c == 'id':        # 堆文件是按局号顺序放的：局号挨着的行在同一页（聚簇）
                cost = t.height() + math.ceil(est / (self.stats.n / self.npages))
                txt = 'SEARCH games USING INTEGER PRIMARY KEY (%s)' % ('id=?' if lo == hi else 'id>? AND id<?')
            else:                # 得分挨着的行散在各页：最坏每找到一行读一页
                cost = t.height() + est
                txt = 'SEARCH games USING INDEX idx_score (%s)' % ('score=?' if lo == hi else 'score>? AND score<?')
            if cost < best[1]:
                best = (txt, cost, (c, lo, hi))
        return {'q': q, 'preds': preds, 'how': best}

    def execute(self, pl, force=None):
        how = force if force is not None else pl['how']
        self.heap.bp = BufferPool(self.heap.pager, self.heap.bp.cap)     # 每条查询都从冷的缓冲池开始
        self.heap.pager.reads = 0
        visits0 = 0
        if how[2] is None:
            rows = [r for rid, r in self.heap.scan()]
        else:
            c, lo, hi = how[2]
            t = self.idx[c]
            t.visits = 0
            hits = t.range(lo, hi) if c == 'id' else t.range((lo, -1), (hi, 10 ** 9))
            visits0 = t.visits
            rows = [self.heap.get(rid) for k, rid in hits]
        out = [r for r in rows if all(ev(p, Env(['games.' + c for c in self.COLS], r)) is True for p in pl['preds'])]
        return out, self.heap.pager.reads + visits0

    def run(self, sql, args=()):
        """预编译：同一句 SQL（用 ? 占位）只分析、只做计划一次，以后直接换上参数"""
        if sql not in self.cache:
            p = Parser(sql)
            p.params, p.np = [Param(i) for i in range(sql.count('?'))], 0
            self.cache[sql] = p.select()
        q = bind(self.cache[sql], list(args))
        return self.execute(self.plan(q))[0]


def demo20():
    games = more_games(3000)
    eng = Engine(games)
    print('games 放在磁盘上：%d 页；B+ 树索引：id（高 %d）、score（高 %d）；缓冲池 4 页，每条查询从空的开始' %
          (eng.npages, eng.idx['id'].height(), eng.idx['score'].height()))
    import sqlite3
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE games (id INTEGER PRIMARY KEY, player INT, day INT, score INT, steps INT)')
    con.executemany('INSERT INTO games VALUES (?,?,?,?,?)', games)
    con.execute('CREATE INDEX idx_score ON games(score)')
    con.execute('ANALYZE')
    sqls = ['SELECT * FROM games WHERE id = 1234',
            'SELECT * FROM games WHERE id BETWEEN 100 AND 400',
            'SELECT * FROM games WHERE score >= 99',
            'SELECT * FROM games WHERE score >= 80',
            'SELECT * FROM games WHERE day = 7 AND score = 100',
            'SELECT * FROM games WHERE steps < 25']
    for sql in sqls:
        pl = eng.plan(Parser(sql).select())
        out, reads = eng.execute(pl)
        _, scan_reads = eng.execute(pl, force=('SCAN games', 0, None))
        ref = con.execute(sql).fetchall()
        sq = ' / '.join(r[-1] for r in con.execute('EXPLAIN QUERY PLAN ' + sql).fetchall())
        print('\n' + sql)
        print('  岛库的计划：%s（估 %.0f 页）→ 实际读 %d 页；%d 行，和 SQLite %s' %
              (pl['how'][0], pl['how'][1], reads, len(out), '一样' if sorted(out) == sorted(ref) else '不一样'))
        if pl['how'][2] is not None:
            print('  要是硬扫全表：读 %d 页' % scan_reads)
        print('  SQLite 的计划：%s' % sq)
    print('\n得分下限越来越低，走索引什么时候不划算了？（每找到一行最坏读一页）')
    print('  %-14s %6s %10s %10s   %s' % ('条件', '行数', '走索引', '扫全表', '岛库挑'))
    for lo in (100, 98, 96, 94, 92, 90, 88, 85):
        pl = eng.plan(Parser('SELECT * FROM games WHERE score >= %d' % lo).select())
        idx_how = ('', 0, ('score', lo, 10 ** 9))
        out, r_idx = eng.execute(pl, force=idx_how)
        _, r_scan = eng.execute(pl, force=('SCAN games', 0, None))
        print('  score >= %-5d %6d %10d %10d   %s' % (lo, len(out), r_idx, r_scan, '索引' if pl['how'][2] else '全表'))
    t = time.perf_counter()
    for k in range(1, 2001):
        eng.cache.clear()
        eng.run('SELECT * FROM games WHERE id = ?', (k,))
    t1 = time.perf_counter() - t
    t = time.perf_counter()
    for k in range(1, 2001):
        eng.run('SELECT * FROM games WHERE id = ?', (k,))
    t2 = time.perf_counter() - t
    print('\n按局号查两千次：每次重新分析 SQL %.0f 毫秒；预编译（分析一次，以后只换参数）%.0f 毫秒' % (t1 * 1000, t2 * 1000))
    eng.heap.close()


def demo():
    demo20()

#>> 21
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

#>> 22
# 第 22 步：两段锁。读要共享锁（S），写要排他锁（X）；锁一直拿到提交（严格两段锁）。


class LockMgr:
    def __init__(self):
        self.held = {}     # 东西 → {事务: 'S' 或 'X'}

    def ok(self, t, x, mode):
        h = self.held.get(x, {})
        others = {u: m for u, m in h.items() if u != t}
        return not others or (mode == 'S' and all(m == 'S' for m in others.values()))

    def get(self, t, x, mode):
        h = self.held.setdefault(x, {})
        if h.get(t) == 'X' or h.get(t) == mode:
            return True
        if self.ok(t, x, mode):
            h[t] = mode
            return True
        return False

    def holders(self, t, x, mode):
        return [u for u, m in self.held.get(x, {}).items() if u != t and (mode == 'X' or m == 'X')]

    def release(self, t):
        for h in self.held.values():
            h.pop(t, None)


def transfer_ops(a, b, k):
    """从 a 搬 k 块到 b：先读两边，再写两边"""
    return [('R', a, None), ('R', b, None), ('W', a, lambda L: L[a] - k), ('W', b, lambda L: L[b] + k)]


def run_2pl(txns, policy, start, rng):
    """txns: {事务号: 动作表}。policy: none 不加锁；detect 等待图找环；wait-die；wound-wait。
    每一拍随机挑一个还没做完的事务往前走一步。返回 (提交的调度, 结果, 统计)"""
    db = dict(start)
    lm = LockMgr()
    ts = {t: t for t in txns}                 # 时间戳：号小的老
    pc = {t: 0 for t in txns}
    local = {t: {} for t in txns}
    tries = {t: 0 for t in txns}              # 第几次尝试
    glog = []                                 # 按时间先后记下 (事务, 第几次, 动作)
    undo = {t: [] for t in txns}
    waiting, done = {}, set()
    st = {'拍数': 0, '等待': 0, '撤销重来': 0, '死锁': 0}   # 等待：被锁挡住的拍数

    def abort(t):
        for x, old in reversed(undo[t]):
            db[x] = old
        lm.release(t)
        pc[t], local[t], undo[t] = 0, {}, []
        tries[t] += 1
        waiting.pop(t, None)
        st['撤销重来'] += 1

    while len(done) < len(txns):
        st['拍数'] += 1
        if st['拍数'] > 100000:
            raise RuntimeError('跑不完')
        live = [t for t in sorted(txns) if t not in done]
        t = rng.choice(live)
        if pc[t] == len(txns[t]):
            glog.append((t, tries[t], (t, 'C', None)))
            lm.release(t)
            done.add(t)
            continue
        a, x, f = txns[t][pc[t]]
        mode = 'S' if a == 'R' and policy != 'detect-x' else 'X'   # detect-x：读的时候就拿排他锁（像 SELECT ... FOR UPDATE）
        if policy != 'none' and not lm.get(t, x, mode):
            hs = lm.holders(t, x, mode)
            st['等待'] += 1
            if policy == 'wait-die' and any(ts[t] > ts[u] for u in hs):
                abort(t)                       # 年轻的不等，自己死
                continue
            if policy == 'wound-wait' and any(ts[t] < ts[u] for u in hs):
                for u in hs:
                    if ts[t] < ts[u]:
                        abort(u)               # 老的把年轻的“刺伤”
                if not lm.get(t, x, mode):
                    waiting[t] = hs
                    continue
            else:
                waiting[t] = hs
                if policy.startswith('detect'):
                    E = {(u, v) for u, vs in waiting.items() for v in vs}
                    c = find_cycle(sorted({u for e in E for u in e}), E)
                    if c:
                        st['死锁'] += 1
                        abort(max(c, key=lambda u: ts[u]))   # 撤销环里最年轻的
                continue
        waiting.pop(t, None)
        if a == 'R':
            local[t][x] = db[x]
        else:
            undo[t].append((x, db[x]))
            db[x] = f(local[t])
        glog.append((t, tries[t], (t, a, x)))
        pc[t] += 1
    sched_out = [op for t, k, op in glog if k == tries[t]]   # 撤销掉的那几次尝试不算
    return sched_out, db, st


def compat_table():
    """多粒度锁的相容表：IS IX S SIX X"""
    M = ['IS', 'IX', 'S', 'SIX', 'X']
    # 两种锁相容：一个想往下读/写，另一个不能在这一层上挡着它
    ok = {('IS', 'IS'), ('IS', 'IX'), ('IS', 'S'), ('IS', 'SIX'), ('IX', 'IS'), ('IX', 'IX'),
          ('S', 'IS'), ('S', 'S'), ('SIX', 'IS')}
    return M, ok


def demo22():
    print('先看最经典的死锁：T1 从 A 搬到 B，T2 从 B 搬到 A，两个都先读两边')
    s = sched('R1(A) R2(B) R1(B) R2(A)')
    lm = LockMgr()
    for t, a, x in s:
        lm.get(t, x, 'S')
    print('  两个都拿到了 A、B 的共享锁：', {x: dict(h) for x, h in sorted(lm.held.items())})
    print('  T1 要写 A：', '拿到' if lm.get(1, 'A', 'X') else '等 T%d' % lm.holders(1, 'A', 'X')[0],
          '；T2 要写 B：', '拿到' if lm.get(2, 'B', 'X') else '等 T%d' % lm.holders(2, 'B', 'X')[0], '→ 互相等，死锁')

    names = ['小格', '豆子', '舅舅', '阿木', '米粒']
    start = {n: 20 for n in names}
    print('\n五个人每人 20 块木头。随机造 300 批，每批 4 个转账事务，随机交错着做：')
    print('  ' + cpad('办法', 18) + ''.join(cpad(h, 10, True) for h in ('木头少了', '不可串行', '挡住几拍', '撤销重来', '死锁', '平均拍数')))
    for policy in ['none', 'detect', 'detect-x', 'wait-die', 'wound-wait']:
        rng = random.Random(22)
        lost = notcs = 0
        tot = {'拍数': 0, '等待': 0, '撤销重来': 0, '死锁': 0}
        for batch in range(300):
            txns = {}
            for t in range(1, 5):
                a, b = rng.sample(names, 2)
                txns[t] = transfer_ops(a, b, rng.randint(1, 5))
            s, db, st = run_2pl(txns, policy, start, random.Random(batch))
            lost += sum(db.values()) != 100
            notcs += not conflict_serializable(s)[0]
            for k in tot:
                tot[k] += st[k]
        label = {'none': '不加锁', 'detect': '两段锁+找环', 'detect-x': '读就拿排他锁+找环', 'wait-die': '等待-死亡', 'wound-wait': '受伤-等待'}[policy]
        print('  ' + cpad(label, 18) + '%10d%10d%10d%10d%10d%10.1f' % (lost, notcs, tot['等待'], tot['撤销重来'], tot['死锁'], tot['拍数'] / 300))
    print('  ← 不加锁时，有的批木头总数不再是 100（丢了更新）；加了锁以后 300 批全都冲突可串行化')
    print('  ← 先读后写的事务都拿着共享锁想升级，最容易互相卡住；读的时候直接拿排他锁，死锁少得多')

    print('\n多粒度锁的相容表（锁整张表之前，先在上一层挂个“意向”）：')
    M, ok = compat_table()
    print('       ' + ''.join('%5s' % m for m in M))
    for a in M:
        print('  %5s' % a + ''.join('%5s' % ('✓' if (a, b) in ok else '·') for b in M))


def demo():
    demo22()

#>> 23
# 第 23 步：多版本。改一行不覆盖旧的，而是加一个新版本；每个事务按自己开始那一刻的“快照”去读。
import shutil, tempfile


class MV:
    """一个多版本的小仓库。versions[键] = [(值, 提交时刻 或 None, 谁写的), ...]，从旧到新。
    四种隔离级别：RU 读未提交、RC 读已提交、SI 快照（很多数据库把它叫“可重复读”）、SER 可串行化。
    SER 用的是“提交时检查我读过的东西有没有被别人先改了”的乐观做法（本书的简化版）。"""

    def __init__(self, start):
        self.clock = 0
        self.versions = {k: [(v, 0, 0)] for k, v in start.items()}
        self.active = {}

    def begin(self, level):
        self.clock += 1
        t = {'id': self.clock, 'start': self.clock, 'level': level, 'writes': {}, 'reads': set(), 'scans': [], 'ok': True}
        self.active[t['id']] = t
        return t

    def visible(self, t, ver):
        v, cts, who = ver
        if who == t['id']:
            return True
        if t['level'] == 'RU':
            return True                       # 连别人没提交的也看得见
        if cts is None:
            return False
        if t['level'] == 'RC':
            return True                       # 看见所有已经提交的
        return cts <= t['start']              # SI、SER：只看开始以前提交的

    def read(self, t, k):
        t['reads'].add(k)
        for ver in reversed(self.versions.get(k, [])):
            if self.visible(t, ver):
                return ver[0]
        return None

    def scan(self, t, pred):
        keys = sorted(k for k in self.versions if self.read(t, k) is not None and pred(k, self.read(t, k)))
        t['scans'].append(pred)
        return keys

    def write(self, t, k, v):
        vs = self.versions.setdefault(k, [])
        vs[:] = [x for x in vs if not (x[2] == t['id'] and x[1] is None)]
        vs.append((v, None, t['id']))       # 没提交的新版本（RU 的人看得见）
        t['writes'][k] = v

    def newer(self, t, k):
        return any(c is not None and c > t['start'] and w != t['id'] for v, c, w in self.versions.get(k, []))

    def commit(self, t):
        self.clock += 1
        bad = None
        if t['level'] in ('SI', 'SER'):
            bad = next((k for k in t['writes'] if self.newer(t, k)), None)   # 先提交的赢
            if bad:
                bad = '“%s”已经被别人先改了' % bad
        if t['level'] == 'SER' and not bad:
            k = next((k for k in sorted(t['reads']) if self.newer(t, k)), None)
            if k:
                bad = '读过的“%s”被别人改了' % k
            for pred in t['scans']:
                for key, vs in self.versions.items():
                    if not bad and any(c is not None and c > t['start'] and w != t['id'] and v is not None and pred(key, v) for v, c, w in vs):
                        bad = '查过的范围里多了“%s”' % key
        if bad:
            self.abort(t)
            return bad
        for k, vs in self.versions.items():
            vs[:] = [(v, self.clock if (w == t['id'] and c is None) else c, w) for v, c, w in vs]
        del self.active[t['id']]
        return None

    def abort(self, t):
        for vs in self.versions.values():
            vs[:] = [x for x in vs if not (x[2] == t['id'] and x[1] is None)]
        t['ok'] = False
        self.active.pop(t['id'], None)

    def vacuum(self):
        """比所有还在跑的事务都老、又被更新的版本盖住了的旧版本，可以扔掉"""
        oldest = min([t['start'] for t in self.active.values()], default=self.clock)
        gone = 0
        for vs in self.versions.values():
            keep = []
            for i, ver in enumerate(vs):
                later = [x for x in vs[i + 1:] if x[1] is not None and x[1] <= oldest]
                if later and ver[1] is not None:
                    gone += 1
                else:
                    keep.append(ver)
            vs[:] = keep
        return gone


def anomaly_runs():
    """五种异常，每种是一段写好的两个事务交错的剧本。返回 True 表示这种异常真的发生了。"""
    def dirty(L):
        db = MV({'小格木头': 12})
        a, b = db.begin(L), db.begin(L)
        db.write(a, '小格木头', 100)
        seen = db.read(b, '小格木头')
        db.abort(a)
        return seen == 100                    # 读到了一个后来被撤销的值

    def nonrepeat(L):
        db = MV({'小格木头': 12})
        a, b = db.begin(L), db.begin(L)
        first = db.read(a, '小格木头')
        db.write(b, '小格木头', 7)
        db.commit(b)
        return db.read(a, '小格木头') != first

    def phantom(L):
        db = MV({'第1局': 12, '第2局': 7})
        a, b = db.begin(L), db.begin(L)
        n1 = len(db.scan(a, lambda k, v: v >= 5))
        db.write(b, '第3局', 30)
        db.commit(b)
        return len(db.scan(a, lambda k, v: v >= 5)) != n1

    def lost(L):
        db = MV({'豆子木头': 30})
        a, b = db.begin(L), db.begin(L)
        x, y = db.read(a, '豆子木头'), db.read(b, '豆子木头')
        db.write(a, '豆子木头', x + 5)
        db.write(b, '豆子木头', y - 3)
        ra, rb = db.commit(a), db.commit(b)
        c = db.begin('RC')
        return db.read(c, '豆子木头') not in (32,) and ra is None and rb is None

    def skew(L):
        # 规矩：夜里至少一个人守夜。小格和豆子都在守，各自看到“另一个人还在”，各自请了假
        db = MV({'小格守夜': 1, '豆子守夜': 1})
        a, b = db.begin(L), db.begin(L)
        if db.read(a, '小格守夜') + db.read(a, '豆子守夜') >= 2:
            db.write(a, '小格守夜', 0)
        if db.read(b, '小格守夜') + db.read(b, '豆子守夜') >= 2:
            db.write(b, '豆子守夜', 0)
        db.commit(a)
        db.commit(b)
        c = db.begin('RC')
        return db.read(c, '小格守夜') + db.read(c, '豆子守夜') == 0
    return [('脏读', dirty), ('不可重复读', nonrepeat), ('幻读', phantom), ('丢失更新', lost), ('写偏斜', skew)]


def demo23():
    db = MV({'小格木头': 12})
    t1 = db.begin('SI')
    t2 = db.begin('SI')
    db.write(t2, '小格木头', 7)
    db.commit(t2)
    t3 = db.begin('SI')
    print('小格的木头：T1 开始以后，T2 把 12 改成 7 并提交了，然后 T3 开始')
    print('  仓库里存着两个版本：', [(v, '第 %s 刻提交' % c) for v, c, w in db.versions['小格木头']])
    print('  T1 读到 %d（它的快照里还是旧的），T3 读到 %d' % (db.read(t1, '小格木头'), db.read(t3, '小格木头')))
    db.commit(t1)
    db.commit(t3)
    print('  两个人都读完了，旧版本没人要了：清理掉 %d 个，剩下 %s' % (db.vacuum(), [v for v, c, w in db.versions['小格木头']]))

    print('\n五种异常 × 四种隔离级别（✗ 表示这种异常真的发生了）：')
    LV = [('RU', '读未提交'), ('RC', '读已提交'), ('SI', '快照'), ('SER', '可串行化')]
    print('  ' + cpad('', 12) + ''.join(cpad(n, 10) for k, n in LV))
    for name, f in anomaly_runs():
        print('  ' + cpad(name, 12) + ''.join(cpad('✗' if f(k) else '✓', 10) for k, n in LV))
    print('  ← 快照挡住了前四种（丢失更新是因为后提交的那个被撤销了），挡不住写偏斜：两个人改的是不同的行')
    print('  ← 读未提交那一格的写偏斜没发生，是碰巧：T2 读到了 T1 还没提交的“小格不守了”，就没请假')

    db = MV({'小格守夜': 1, '豆子守夜': 1})
    a, b = db.begin('SER'), db.begin('SER')
    db.read(a, '小格守夜'); db.read(a, '豆子守夜'); db.write(a, '小格守夜', 0)
    db.read(b, '小格守夜'); db.read(b, '豆子守夜'); db.write(b, '豆子守夜', 0)
    print('  可串行化下的写偏斜：T1 提交 →', db.commit(a) or '成功', '；T2 提交 →', db.commit(b) or '成功', '（T2 被撤销，要重来）')

    print('\n真的 SQLite：打开 WAL 模式，一个连接在读，另一个连接改了并提交')
    d = tempfile.mkdtemp()
    path = os.path.join(d, 'mv.db')
    w = sqlite3.connect(path, isolation_level=None)
    w.execute('PRAGMA journal_mode=WAL')
    w.execute('CREATE TABLE inv (who TEXT PRIMARY KEY, qty INT)')
    w.execute("INSERT INTO inv VALUES ('小格', 12)")
    r = sqlite3.connect(path, isolation_level=None)
    r.execute('BEGIN')
    print('  读的人第一次读：', r.execute("SELECT qty FROM inv WHERE who = '小格'").fetchone()[0])
    w.execute("UPDATE inv SET qty = 7 WHERE who = '小格'")
    print('  写的人改成 7 并提交了；读的人在同一个事务里再读：', r.execute("SELECT qty FROM inv WHERE who = '小格'").fetchone()[0], '← 还是快照里的')
    r.execute('COMMIT')
    print('  读的人结束事务以后再读：', r.execute("SELECT qty FROM inv WHERE who = '小格'").fetchone()[0])
    w2 = sqlite3.connect(path, isolation_level=None, timeout=0)
    w.execute('BEGIN IMMEDIATE')
    try:
        w2.execute('BEGIN IMMEDIATE')
    except sqlite3.OperationalError as e:
        print('  两个连接同时要写：', e, '← SQLite 同一时刻只让一个人写')
    w.execute('COMMIT')
    for c in (r, w, w2):
        c.close()
    shutil.rmtree(d)


def demo():
    demo23()

#>> 24
# 第 24 步：日志和恢复。先写日志，再改页；提交时只要把日志写到磁盘。断电以后，照日志重做、撤销。


class WalDB:
    """一个按 ARIES 思路的小数据库（简化版）。页 = {'lsn': 最后一次改它的日志号, 'd': {键: 值}}。
    规矩：
      先写日志（WAL）：一页要写回磁盘以前，改它的那些日志必须已经在磁盘上；
      提交时把日志刷到磁盘，但不急着写页（不强制）；没提交的脏页也可能被写回（可偷）。
    rules 可以故意关掉一条规矩，看看会出什么事。"""

    def __init__(self, npages=4, keys_per=5, rules=('wal', 'undo')):
        self.rules = rules
        self.disk = {p: {'lsn': 0, 'd': {'k%d' % (p * keys_per + i): 20 for i in range(keys_per)}} for p in range(npages)}
        self.page_of = {k: p for p, pg in self.disk.items() for k in pg['d']}
        self.log_disk = []          # 已经在磁盘上的日志
        self.log_mem = []           # 还在内存里的日志
        self.buf = {}               # 内存里的页
        self.last = {}              # 每个事务最后一条日志的号
        self.lsn = 0

    def page(self, p):
        if p not in self.buf:
            self.buf[p] = {'lsn': self.disk[p]['lsn'], 'd': dict(self.disk[p]['d'])}
        return self.buf[p]

    def append(self, rec):
        self.lsn += 1
        rec['lsn'] = rec.get('lsn') or self.lsn
        rec['prev'] = self.last.get(rec['t'])
        self.last[rec['t']] = rec['lsn']
        self.log_mem.append(rec)
        return rec['lsn']

    def flush_log(self, upto=None):
        keep = []
        for r in self.log_mem:
            (self.log_disk if upto is None or r['lsn'] <= upto else keep).append(r)
        self.log_mem = keep

    def begin(self, t):
        self.append({'t': t, 'type': 'begin'})

    def update(self, t, k, v):
        pg = self.page(self.page_of[k])
        n = self.append({'t': t, 'type': 'upd', 'k': k, 'old': pg['d'][k], 'new': v})
        pg['d'][k] = v
        pg['lsn'] = n

    def commit(self, t):
        self.append({'t': t, 'type': 'commit'})
        self.flush_log()            # 提交 = 日志落盘

    def flush_page(self, p):
        if p not in self.buf:
            return
        if 'wal' in self.rules:
            self.flush_log(self.buf[p]['lsn'])
        self.disk[p] = {'lsn': self.buf[p]['lsn'], 'd': dict(self.buf[p]['d'])}

    def checkpoint(self):
        active = sorted({r['t'] for r in self.log_disk + self.log_mem} - {r['t'] for r in self.log_disk + self.log_mem if r['type'] in ('commit', 'end')} - {0})
        self.append({'t': 0, 'type': 'ckpt', 'active': {t: self.last[t] for t in active}})   # 真的 ARIES 还记下脏页表，用来决定从哪儿开始重做
        self.flush_log()

    def crash(self):
        """断电：内存里的页和没刷下去的日志全没了"""
        self.buf, self.log_mem, self.last = {}, [], {}

    def recover(self, crash_at=None):
        """三遍：分析、重做、撤销。crash_at 让它在撤销做到一半时再断一次电（测试用）"""
        log = self.log_disk
        by = {r['lsn']: r for r in log}
        ck = max((r for r in log if r['type'] == 'ckpt'), key=lambda r: r['lsn'], default=None)
        start = ck['lsn'] if ck else 0
        att = dict(ck['active']) if ck else {}       # 还没结束的事务 → 最后一条日志
        for r in log:                                # 分析
            if r['lsn'] <= start or r['t'] == 0:
                continue
            if r['type'] in ('commit', 'end'):
                att.pop(r['t'], None)
            else:
                att[r['t']] = r['lsn']
        stats = {'重做': 0, '跳过': 0, '撤销': 0}
        for r in log:                                # 重做：照着历史把所有改动（包括输家的）再做一遍
            if r['type'] in ('upd', 'clr'):
                pg = self.page(self.page_of[r['k']])
                if pg['lsn'] < r['lsn']:
                    pg['d'][r['k']] = r['new']
                    pg['lsn'] = r['lsn']
                    stats['重做'] += 1
                else:
                    stats['跳过'] += 1
        self.lsn = max([r['lsn'] for r in log], default=0)
        self.last = dict(att)
        if 'undo' not in self.rules:
            return stats
        todo = {t: n for t, n in att.items()}       # 撤销：从后往前，每撤一步写一条补偿日志
        while todo:
            t = max(todo, key=lambda u: todo[u])
            n = todo[t]
            r = by.get(n)
            if r is None or r['type'] == 'begin':
                self.append({'t': t, 'type': 'end'})
                del todo[t]
                continue
            if r['type'] == 'clr':
                todo[t] = r['undo_next']
                continue
            if r['type'] == 'upd':
                pg = self.page(self.page_of[r['k']])
                m = self.append({'t': t, 'type': 'clr', 'k': r['k'], 'new': r['old'], 'undo_next': r['prev']})
                by[m] = self.log_mem[-1]
                pg['d'][r['k']] = r['old']
                pg['lsn'] = m
                stats['撤销'] += 1
                if crash_at is not None:
                    crash_at -= 1
                    if crash_at == 0:
                        self.flush_log()
                        return None             # 撤销到一半又断电了
            todo[t] = r['prev']
        self.flush_log()
        for p in list(self.buf):
            self.flush_page(p)
        return stats

    def state(self):
        out = {}
        for p in self.disk:
            pg = self.buf.get(p, self.disk[p])
            out.update(pg['d'])
        return out


def wal_trial(seed, rules=('wal', 'undo'), double=False):
    """随机跑一段：几个事务交错着搬木头，随机写回脏页、偶尔做检查点，随机一刻断电，再恢复。
    返回恢复后的结果是否等于“只算已提交的事务”的结果。"""
    rng = random.Random(seed)
    db = WalDB(rules=rules)
    truth = db.state()
    keys = sorted(truth)
    owner, live, nxt = {}, {}, 1
    steps = rng.randint(5, 80)
    for _ in range(steps):
        r = rng.random()
        if r < 0.25 or not live:
            t, nxt = nxt, nxt + 1
            live[t] = {}
            db.begin(t)
        elif r < 0.75:
            t = rng.choice(sorted(live))
            free = [k for k in keys if owner.get(k, t) == t]
            if len(free) >= 2:
                a, b = rng.sample(free, 2)
                cur = db.state()
                k = rng.randint(1, 3)
                for x, v in ((a, cur[a] - k), (b, cur[b] + k)):
                    owner[x] = t
                    live[t][x] = v
                    db.update(t, x, v)
        elif r < 0.85:
            t = rng.choice(sorted(live))
            db.commit(t)
            truth.update(live.pop(t))
            for x in [x for x, u in owner.items() if u == t]:
                del owner[x]
        elif r < 0.97:
            db.flush_page(rng.randrange(4))
        else:
            db.checkpoint()
    db.crash()
    if double:
        db.recover(crash_at=rng.randint(1, 3))
        db.crash()
    db.recover()
    return db.state() == truth


def demo24():
    db = WalDB()
    db.begin(1); db.update(1, 'k0', 15); db.update(1, 'k5', 25); db.commit(1)
    db.begin(2); db.update(2, 'k1', 99)
    db.flush_page(0)
    db.begin(3); db.update(3, 'k6', 1)
    print('一段小故事：T1 把 k0 的 5 块搬到 k5 并提交；T2 把 k1 改成 99 没提交，第 0 页被写回了磁盘；T3 改了 k6，日志还在内存里')
    print('  磁盘上的日志：')
    for r in db.log_disk:
        print('    %2d  T%d %-6s %s' % (r['lsn'], r['t'], r['type'], ('%s: %s → %s' % (r['k'], r['old'], r['new'])) if r['type'] == 'upd' else ''))
    db.crash()
    print('  断电！磁盘上：k0 = %d, k1 = %d, k5 = %d, k6 = %d（k5 的新值还没写回，k1 的脏值已经写回了）' %
          tuple(db.disk[db.page_of[k]]['d'][k] for k in ('k0', 'k1', 'k5', 'k6')))
    st = db.recover()
    s = db.state()
    print('  恢复：重做 %d 条、跳过 %d 条（页上的号已经够新），撤销 %d 条' % (st['重做'], st['跳过'], st['撤销']))
    print('  恢复以后：k0 = %d, k1 = %d, k5 = %d, k6 = %d ← T1 的留下，T2 的撤掉，T3 根本没发生' % (s['k0'], s['k1'], s['k5'], s['k6']))
    print('  恢复时新写的日志：', ', '.join('%d T%d %s' % (r['lsn'], r['t'], r['type'] + (' %s ← %s' % (r['k'], r['new']) if r['type'] == 'clr' else '')) for r in db.log_disk if r['type'] in ('clr', 'end')))

    print('\n随机断电一千次，每次恢复完和“只算已提交的事务”对答案：')
    for rules, double, label in [(('wal', 'undo'), False, '两条规矩都守'),
                                 (('wal', 'undo'), True, '两条都守，而且恢复到一半又断一次电'),
                                 (('undo',), False, '不守“先写日志”（页先落盘、日志还在内存）'),
                                 (('wal',), False, '恢复时只重做、不撤销')]:
        ok = sum(wal_trial(s, rules, double) for s in range(1000))
        print('  ' + cpad(label, 44) + '对 %4d 次，错 %4d 次' % (ok, 1000 - ok))


def demo():
    demo24()

#>> 25
# 第 25 步：复制。一份数据放几台机器上：主的那台先记，再把日志传给别的；主的坏了，要选一个新的。
import heapq


def primary_backup(mode, seed, writes=40, crash_at=300):
    """主从复制的小模拟：每 10 毫秒来一个写；主传日志给从，单程 5—40 毫秒。
    async：主自己记下就告诉客户“好了”；sync：等从回了“收到”才告诉客户。
    第 crash_at 毫秒主机断电，从机接手。返回 (告诉过客户“好了”却丢掉的写, 客户平均等多久)"""
    rng = random.Random(seed)
    acked, lost, waits = [], 0, []
    for i in range(writes):
        t = i * 10
        if t >= crash_at:
            break
        there = t + rng.uniform(5, 40)          # 日志到达从机的时刻
        back = there + rng.uniform(5, 40)       # “收到”回到主机的时刻
        if mode == 'async':
            acked.append((i, there))
            waits.append(0)
        elif back < crash_at:
            acked.append((i, there))
            waits.append(back - t)
    lost = sum(1 for i, there in acked if there >= crash_at)
    return lost, len(acked), (sum(waits) / len(waits) if waits else 0)


class Raft:
    """五台机器上的 Raft（只做了选领导和复制日志，够看清它怎样保证“提交了的不会丢”）。时间单位毫秒。"""

    def __init__(self, n=5, seed=0):
        self.n, self.rng, self.now, self.seq = n, random.Random(seed), 0.0, 0
        self.ev = []
        self.cut = set()                       # 断开的两台：(a, b)
        self.leaders = {}                      # 任期 → 领导（检查一个任期最多一个领导）
        self.N = [{'id': i, 'term': 0, 'voted': None, 'log': [], 'commit': 0, 'role': '跟随者',
                   'votes': set(), 'next': {}, 'match': {}, 'alive': True, 'gen': 0} for i in range(n)]
        for i in range(n):
            self.reset_timer(i)

    def push(self, t, kind, data):
        self.seq += 1
        heapq.heappush(self.ev, (t, self.seq, kind, data))

    def reset_timer(self, i):
        nd = self.N[i]
        nd['gen'] += 1
        self.push(self.now + self.rng.uniform(150, 300), 'timeout', (i, nd['gen']))

    def send(self, a, b, msg):
        if (a, b) in self.cut or (b, a) in self.cut:
            return
        self.push(self.now + self.rng.uniform(5, 15), 'msg', (a, b, msg))

    def last(self, nd):
        return len(nd['log']), (nd['log'][-1][0] if nd['log'] else 0)

    def step_down(self, nd, term):
        if term > nd['term']:
            nd['term'], nd['voted'] = term, None
            if nd['role'] != '跟随者':
                nd['role'] = '跟随者'
                self.reset_timer(nd['id'])

    def heartbeat(self, i):
        nd = self.N[i]
        for p in range(self.n):
            if p != i:
                nx = nd['next'][p]
                prev_t = nd['log'][nx - 2][0] if nx >= 2 else 0
                self.send(i, p, ('append', nd['term'], nx - 1, prev_t, nd['log'][nx - 1:], nd['commit']))

    def handle(self, kind, data):
        if kind == 'timeout':
            i, gen = data
            nd = self.N[i]
            if not nd['alive'] or gen != nd['gen'] or nd['role'] == '领导':
                return
            nd['term'] += 1
            nd['role'], nd['voted'], nd['votes'] = '候选人', i, {i}
            self.reset_timer(i)
            li, lt = self.last(nd)
            for p in range(self.n):
                if p != i:
                    self.send(i, p, ('vote?', nd['term'], li, lt))
        elif kind == 'beat':
            i, term = data
            nd = self.N[i]
            if nd['alive'] and nd['role'] == '领导' and nd['term'] == term:
                self.heartbeat(i)
                self.push(self.now + 50, 'beat', (i, term))
        elif kind == 'msg':
            a, b, msg = data
            nd = self.N[b]
            if not nd['alive']:
                return
            self.step_down(nd, msg[1])
            if msg[0] == 'vote?':
                _, term, li, lt = msg
                mi, mt = self.last(nd)
                ok = term == nd['term'] and nd['voted'] in (None, a) and (lt > mt or (lt == mt and li >= mi))
                if ok:
                    nd['voted'] = a
                    self.reset_timer(b)
                self.send(b, a, ('vote', nd['term'], ok))
            elif msg[0] == 'vote':
                if nd['role'] == '候选人' and msg[1] == nd['term'] and msg[2]:
                    nd['votes'].add(a)
                    if len(nd['votes']) * 2 > self.n:
                        nd['role'] = '领导'
                        assert self.leaders.setdefault(nd['term'], b) == b, '一个任期出了两个领导'
                        nd['next'] = {p: len(nd['log']) + 1 for p in range(self.n)}
                        nd['match'] = {p: 0 for p in range(self.n)}
                        self.push(self.now, 'beat', (b, nd['term']))
            elif msg[0] == 'append':
                _, term, prev, prev_t, ents, lc = msg
                if term < nd['term']:
                    self.send(b, a, ('ack', nd['term'], False, 0))
                    return
                if nd['role'] != '跟随者':
                    nd['role'] = '跟随者'
                self.reset_timer(b)
                if prev > len(nd['log']) or (prev >= 1 and nd['log'][prev - 1][0] != prev_t):
                    self.send(b, a, ('ack', nd['term'], False, 0))
                    return
                for j, e in enumerate(ents):
                    k = prev + 1 + j
                    if k <= len(nd['log']) and nd['log'][k - 1][0] != e[0]:
                        del nd['log'][k - 1:]          # 和领导对不上的尾巴删掉
                    if k > len(nd['log']):
                        nd['log'].append(e)
                nd['commit'] = max(nd['commit'], min(lc, prev + len(ents)))
                self.send(b, a, ('ack', nd['term'], True, prev + len(ents)))
            elif msg[0] == 'ack':
                _, term, ok, m = msg
                if nd['role'] != '领导' or term != nd['term']:
                    return
                if ok:
                    nd['match'][a] = max(nd['match'][a], m)
                    nd['next'][a] = nd['match'][a] + 1
                    for k in range(len(nd['log']), nd['commit'], -1):
                        if nd['log'][k - 1][0] == nd['term'] and 1 + sum(nd['match'][p] >= k for p in range(self.n) if p != b) > self.n // 2:
                            nd['commit'] = k           # 过半数都有了，而且是自己任期里的，才算提交
                            break
                else:
                    nd['next'][a] = max(1, nd['next'][a] - 1)

    def run(self, until):
        while self.ev and self.ev[0][0] <= until:
            t, _, kind, data = heapq.heappop(self.ev)
            self.now = t
            self.handle(kind, data)
        self.now = until

    def leader(self):
        ls = [nd for nd in self.N if nd['alive'] and nd['role'] == '领导']
        return max(ls, key=lambda nd: nd['term'])['id'] if ls else None

    def write(self, i, cmd):
        nd = self.N[i]
        if nd['role'] == '领导':
            nd['log'].append((nd['term'], cmd))
            nd['match'][i] = len(nd['log'])
            return True
        return False

    def crash(self, i):
        self.N[i]['alive'] = False

    def restart(self, i):
        nd = self.N[i]
        nd['alive'], nd['role'], nd['commit'] = True, '跟随者', 0   # 任期、投票、日志存在磁盘上；提交到哪儿可以重新学
        self.reset_timer(i)

    def safe(self):
        """提交了的部分，任何两台都必须一样（一台的是另一台的开头）"""
        for x in self.N:
            for y in self.N:
                a, b = x['log'][:x['commit']], y['log'][:y['commit']]
                if a[:len(b)] != b[:len(a)]:
                    return False
        return True

    def show(self, title):
        print('  ' + title + '（第 %.0f 毫秒）' % self.now)
        for nd in self.N:
            log = ' '.join('%s·%d' % (c, t) for t, c in nd['log'])
            print('    %d号 %s 任期%-2d %s 提交到%-2d  %s' % (nd['id'], '  ' if nd['alive'] else '✗ ', nd['term'], cpad(nd['role'] if nd['alive'] else '断电', 6), nd['commit'], log))


def quorum_trials(N, W, R, trials=10000, seed=25):
    """N 份副本，写到其中 W 份，读其中 R 份、取版本号最大的。读到旧值的比例"""
    rng = random.Random(seed)
    stale = 0
    for _ in range(trials):
        ver = [0] * N
        for p in rng.sample(range(N), W):
            ver[p] = 1
        stale += max(ver[p] for p in rng.sample(range(N), R)) < 1
    return stale / trials


def demo25():
    print('主从复制：主机在第 300 毫秒断电，从机接手。三十次模拟的平均：')
    for mode, label in [('async', '异步：主机记下就回“好了”'), ('sync', '同步：等从机收到才回“好了”')]:
        res = [primary_backup(mode, s) for s in range(30)]
        print('  ' + cpad(label, 34) + '回过“好了”的写 %.1f 个，其中丢了 %.1f 个；客户平均等 %.0f 毫秒' %
              (sum(r[1] for r in res) / 30, sum(r[0] for r in res) / 30, sum(r[2] for r in res) / 30))

    print('\nRaft：五台机器，选领导、复制日志')
    r = Raft(seed=7)
    r.run(400)
    L = r.leader()
    r.show('一开始谁都不是领导，等得最不耐烦的先站出来拉票；%d 号当选' % L)
    for k in range(1, 6):
        r.write(L, '存档%d' % k)
        r.run(r.now + 20)
    r.run(r.now + 150)
    r.show('领导收到五次存档，传给大家，过半数收到就提交')
    r.crash(L)
    r.run(r.now + 600)
    L2 = r.leader()
    r.write(L2, '存档6')
    r.run(r.now + 200)
    r.show('%d 号断电；剩下四台选出 %d 号当新领导，接着存' % (L, L2))
    r.restart(L)
    r.run(r.now + 300)
    r.show('%d 号回来了，跟着新领导补上落下的日志' % L)

    side = [L2, (L2 + 1) % 5]
    rest = [i for i in range(5) if i not in side]
    r.cut = {(a, b) for a in side for b in rest}
    r.write(L2, '小岛A')
    r.write(L2, '小岛B')
    r.run(r.now + 700)
    L3 = r.leader()
    r.write(L3, '大岛C')
    r.run(r.now + 200)
    r.show('网断成两半：%s 号在少数那边，%s 号在多数那边。少数那边的领导收了“小岛A、B”却提交不了；多数那边选出 %d 号' %
           ('、'.join(map(str, side)), '、'.join(map(str, rest)), L3))
    r.cut = set()
    r.run(r.now + 500)
    r.show('网通了：旧领导看见更大的任期，退回跟随者；没提交的“小岛A、B”被新领导的日志盖掉')
    print('  出过的领导（任期 → 几号）：', r.leaders, '；提交了的日志各台一致：', r.safe())

    bad = 0
    for s in range(200):
        x = Raft(seed=100 + s)
        rng = random.Random(s)
        for step in range(30):
            Lx = x.leader()
            if Lx is not None:
                x.write(Lx, 'w%d' % step)
            c = rng.random()
            if c < 0.15:
                x.crash(rng.randrange(5))
            elif c < 0.3:
                for nd in x.N:
                    if not nd['alive']:
                        x.restart(nd['id'])
            elif c < 0.4:
                g = set(rng.sample(range(5), 2))
                x.cut = {(a, b) for a in g for b in range(5) if b not in g}
            elif c < 0.5:
                x.cut = set()
            x.run(x.now + rng.uniform(20, 200))
            bad += not x.safe()
    print('  再随机折腾 200 回（断电、重启、断网，每回 30 下），每一下都检查：出错 %d 次' % bad)

    print('\n不选领导、靠“读写都问好几台”：三份副本，写到 W 份，读 R 份取最新的。读到旧值的比例：')
    for W, R in [(1, 1), (2, 1), (1, 2), (2, 2), (3, 1)]:
        print('  W = %d, R = %d：%5.1f%%%s' % (W, R, 100 * quorum_trials(3, W, R), '   ← R + W > N，一定能碰上最新的那份' if R + W > 3 else ''))


def demo():
    demo25()

#>> 26
# 第 26 步：分片和两阶段提交。一台机器放不下就切成几片；一个事务跨了几片，要么都做、要么都不做。
import hashlib, bisect


def ring_hash(s):
    return int(hashlib.md5(str(s).encode('utf-8')).hexdigest()[:8], 16)


class Ring:
    """一致性散列：每台机器在圆环上占 v 个点，一个键顺时针找到的第一个点归哪台就放哪台"""

    def __init__(self, nodes, v=100):
        self.pts = sorted((ring_hash('%s#%d' % (n, i)), n) for n in nodes for i in range(v))
        self.keys = [p for p, n in self.pts]

    def node(self, k):
        i = bisect.bisect(self.keys, ring_hash(k)) % len(self.pts)
        return self.pts[i][1]


def two_pc(fail=None):
    """两阶段提交：小格（第 0 片）给豆子（第 1 片）5 块木头。fail 是故意弄出来的故障。
    返回 (最后的决定, 时间线, 两片木头加起来, 分片干等的步数)"""
    tl, shard = [], {0: {'小格': 20}, 1: {'豆子': 20}}
    op = {0: ('小格', -5), 1: ('豆子', 5)}
    plog, clog, votes, blocked = {0: [], 1: []}, [], {}, 0
    tl.append('协调者 → 两片：要做这件事，准备好了吗？（PREPARE）')
    for p in (0, 1):
        if fail == ('不同意', p):
            votes[p] = 'NO'
            plog[p].append('撤销')
            tl.append('第 %d 片：检查约束没通过，回答“不行”（NO）' % p)
        else:
            votes[p] = 'YES'
            plog[p].append('准备好了')
            tl.append('第 %d 片：把要改的记进日志并落盘，锁住“%s”，回答“行”（YES）' % (p, op[p][0]))
        if fail == ('分片断电', p):
            tl.append('第 %d 片：回答完就断电了' % p)
    if fail == ('协调者断电', '收齐投票后'):
        tl.append('协调者：收齐了投票，还没写下决定就断电')
        blocked = 3
        tl.append('两片：都说了“行”，不知道结果，不敢提交也不敢撤销，锁着“小格”“豆子”干等……')
        tl.append('协调者重启：日志里没有决定 → 当作撤销（推定撤销），告诉两片')
        decision = '撤销'
    else:
        decision = '提交' if all(v == 'YES' for v in votes.values()) else '撤销'
        clog.append(decision)
        tl.append('协调者：写下决定“%s”并落盘——从这一刻起，结果就定了' % decision)
        if fail == ('协调者断电', '写下决定后'):
            tl.append('协调者：写完决定就断电，消息没发出去；两片干等')
            blocked = 2
            tl.append('协调者重启：日志里有“%s” → 重新发给两片' % decision)
    for p in (0, 1):
        if fail == ('分片断电', p):
            tl.append('第 %d 片重启：日志里有“准备好了”、没有结果 → 去问协调者 → “%s”' % (p, decision))
        if votes[p] == 'YES':
            if decision == '提交':
                k, d = op[p]
                shard[p][k] += d
            plog[p].append(decision)
            tl.append('第 %d 片：%s，放开锁' % (p, decision))
    total = shard[0]['小格'] + shard[1]['豆子']
    return decision, tl, total, blocked


def demo26():
    games = more_games(3000)
    print('三千局战绩分到四台机器上，三种分法每台几局：')
    ways = [('按玩家散列', lambda g: hkey(g[1]) % 4), ('按局号散列', lambda g: hkey(g[0]) % 4),
            ('按局号分段（每段 750）', lambda g: (g[0] - 1) // 750)]
    for name, f in ways:
        cnt = [0] * 4
        for g in games:
            cnt[f(g)] += 1
        need = len({f(g) for g in games if g[1] == 1})
        last = len({f(g) for g in games if g[2] >= 58})
        print('  ' + cpad(name, 24) + '%-24s 查小格的全部战绩要问 %d 台；查最后三天要问 %d 台' % (cnt, need, last))
    print('  ← 按玩家分：五个人只能分出五份，小格、豆子、舅舅各占四分之一，还有两个人撞进了同一台，忙闲不均；')
    print('     按段分：每台一样多，可是新来的局全挤在最后一台；按局号散列最匀，可是按人查要问遍所有机器')

    keys = list(range(1, 10001))
    moved_mod = sum(hkey(k) % 4 != hkey(k) % 5 for k in keys)
    r4, r5 = Ring(['甲', '乙', '丙', '丁']), Ring(['甲', '乙', '丙', '丁', '戊'])
    moved_ring = sum(r4.node(k) != r5.node(k) for k in keys)
    share = {n: sum(r5.node(k) == n for k in keys) for n in '甲乙丙丁戊'}
    print('\n一万个键，四台机器加到五台，要搬家的键：')
    print('  取余（%% 4 变成 %% 5）：%d 个（%.0f%%）' % (moved_mod, moved_mod / 100))
    print('  一致性散列（每台 100 个虚拟点）：%d 个（%.0f%%），新来的戊分到 %d 个；各台：%s' %
          (moved_ring, moved_ring / 100, share['戊'], share))

    print('\n两阶段提交：小格在第 0 片，豆子在第 1 片，小格给豆子 5 块木头')
    for fail, label in [(None, '一切顺利'), (('不同意', 1), '第 1 片不同意'), (('分片断电', 1), '第 1 片回答完断电'),
                        (('协调者断电', '收齐投票后'), '协调者收齐投票后断电'), (('协调者断电', '写下决定后'), '协调者写下决定后断电')]:
        dec, tl, total, blocked = two_pc(fail)
        print('  【%s】→ %s，木头加起来 %d%s' % (label, dec, total, '，两片锁着干等' if blocked else ''))
        for line in tl:
            print('      ' + line)

    print('\n不用两阶段提交、各片自己提交：在哪一步断电，木头还对不对（应该是 40）')
    steps = ['第 0 片扣 5 块', '第 0 片提交', '第 1 片加 5 块', '第 1 片提交']
    for k in range(5):
        a = 20 - 5 if k >= 2 else 20      # 第 0 片提交了才算数
        b = 20 + 5 if k >= 4 else 20
        print('  做完前 %d 步断电（%s）：%d %s' % (k, steps[k - 1] if k else '还没开始', a + b, '' if a + b == 40 else '← 木头凭空少了'))
    print('  两阶段提交下，上面五种故障里木头一直是 40：要么两片都提交，要么都撤销')


def demo():
    demo26()

#>> 27
# 第 27 步：方格岛的存档服务器。把前面的零件装成一台真的、能用网络连上来的数据库服务器。
import socket, socketserver, threading, json


class TableLocks:
    """按表加的严格两段锁（第 22 步的思路）。等太久就当作死锁，撤销这个事务。"""

    def __init__(self, wait=1.0):
        self.held, self.cv, self.wait = {}, threading.Condition(), wait

    def get(self, t, name, mode):
        with self.cv:
            end = time.time() + self.wait
            while True:
                h = self.held.setdefault(name, {})
                others = {u: m for u, m in h.items() if u != t}
                if h.get(t) == 'X' or (mode == 'S' and h.get(t) == 'S'):
                    return True
                if not others or (mode == 'S' and all(m == 'S' for m in others.values())):
                    h[t] = mode
                    return True
                left = end - time.time()
                if left <= 0:
                    return False
                self.cv.wait(left)

    def release(self, t):
        with self.cv:
            for h in self.held.values():
                h.pop(t, None)
            self.cv.notify_all()


class SaveServer:
    """存档服务器：
      执行 SQL 用第 5 步的 Database；
      隔离用按表的严格两段锁：读 S、写 X；外键要读的父表加 S，级联会碰的子表加 X；
      Database 本身不是给多线程写的，所以每条语句执行时再拿一把很短的“闩”（latch）；
      提交时把这个事务的全部 SQL 写成日志的一行，并且 fsync 落盘之后才回答“提交了”；
      启动时从开局数据出发，把日志重放一遍（这是“逻辑日志”：记的是 SQL，不是页）。"""

    def __init__(self, path):
        self.path = path
        self.db = island_db()
        self.locks = TableLocks()
        self.latch = threading.Lock()
        self.next_id = 1
        self.replayed = self.torn = 0
        if os.path.exists(path):
            for line in open(path, encoding='utf-8'):
                try:
                    rec = json.loads(line)
                except ValueError:
                    self.torn += 1              # 写到一半断电的那一行：没写完就不算提交
                    continue
                for sql in rec['sql']:
                    self.db.execute(sql)
                self.replayed += 1
                self.next_id = max(self.next_id, rec['txn'] + 1)
        self.log = open(path, 'a', encoding='utf-8')

    def tables_in(self, sql):
        words = re.findall(r'\b(?:FROM|JOIN|INTO|UPDATE)\s+(\w+)', sql, re.I)
        return [w for w in words if w in self.db.T]

    def lock_for(self, t, sql):
        kind = sql.split()[0].upper()
        target = self.tables_in(sql)[0] if kind in ('INSERT', 'UPDATE', 'DELETE') and self.tables_in(sql) else None
        need = []
        for name in self.tables_in(sql):
            need.append((name, 'X' if name == target else 'S'))
        if target:
            tb = self.db.T[target]
            need += [(other, 'S') for mine, other, theirs, act in tb.fks]
            need += [(x.name, 'X') for x, a, b, act in self.db.refs_to(tb)]
        for name, mode in need:
            if not self.locks.get(t, name, mode):
                return name
        return None

    def begin(self):
        with self.latch:
            t = self.next_id
            self.next_id += 1
        return {'id': t, 'sql': [], 'undo': {}}

    def run(self, tx, sql):
        """在事务 tx 里执行一条 SQL。返回要回给客户的文字。"""
        busy = self.lock_for(tx['id'], sql)
        if busy:
            self.rollback(tx)
            raise SQLError('等“%s”的锁太久了（可能死锁），这个事务撤销了，请重来' % busy)
        with self.latch:
            kind = sql.split()[0].upper()
            if kind in ('INSERT', 'UPDATE', 'DELETE'):
                for x in self.db.tables():
                    if self.locks.held.get(x.name, {}).get(tx['id']) == 'X' and x.name not in tx['undo']:
                        tx['undo'][x.name] = list(x.rows)     # 第一次改这张表：先把旧的留一份，撤销时用
            res = self.db.execute(sql)
            if kind in ('INSERT', 'UPDATE', 'DELETE'):
                tx['sql'].append(sql)
        return res

    def commit(self, tx):
        if tx['sql']:
            line = json.dumps({'txn': tx['id'], 'sql': tx['sql']}, ensure_ascii=False)
            with self.latch:
                self.log.write(line + '\n')
                self.log.flush()
                os.fsync(self.log.fileno())          # 落盘以后才算提交
        self.locks.release(tx['id'])
        return '提交了'

    def rollback(self, tx):
        with self.latch:
            for name, rows in tx['undo'].items():
                x = self.db.T[name]
                x.rows = rows
                x.keys = {tuple(r[i] for i in x.ki) for r in x.rows}
        tx['sql'], tx['undo'] = [], {}
        self.locks.release(tx['id'])
        return '撤销了'

    def reply(self, res):
        if isinstance(res, tuple):
            cols, rows = res
            return '\n'.join(['\t'.join(cols)] + ['\t'.join(str(v) for v in r) for r in rows])
        return str(res)

    def serve(self, port=0):
        me = self

        class H(socketserver.StreamRequestHandler):
            def handle(self):
                tx = None
                self.wfile.write('岛库存档服务器。一行一句 SQL；BEGIN / COMMIT / ROLLBACK 管事务；QUIT 退出\n.\n'.encode('utf-8'))
                for raw in self.rfile:
                    sql = raw.decode('utf-8').strip().rstrip(';')
                    if not sql:
                        continue
                    word = sql.split()[0].upper()
                    try:
                        if word == 'QUIT':
                            break
                        if word == 'BEGIN':
                            tx = me.begin()
                            out = '开始了（事务 %d）' % tx['id']
                        elif word in ('COMMIT', 'ROLLBACK'):
                            out = (me.commit if word == 'COMMIT' else me.rollback)(tx) if tx else '没有在进行的事务'
                            tx = None
                        elif tx:
                            out = me.reply(me.run(tx, sql))
                        else:
                            one = me.begin()                  # 不在事务里：一句就是一个事务
                            try:
                                out = me.reply(me.run(one, sql))
                                me.commit(one)
                            except SQLError:
                                me.rollback(one)
                                raise
                    except SQLError as e:
                        out = '错误：' + str(e)
                        if tx and '撤销了' in str(e):
                            tx = None
                    self.wfile.write((out + '\n.\n').encode('utf-8'))
                if tx:
                    me.rollback(tx)                          # 客户断开了，没提交的不算

        socketserver.ThreadingTCPServer.allow_reuse_address = True
        self.srv = socketserver.ThreadingTCPServer(('127.0.0.1', port), H)
        self.srv.daemon_threads = True
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        return self.srv.server_address[1]

    def stop(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.log.close()


class Client:
    def __init__(self, port):
        self.s = socket.create_connection(('127.0.0.1', port))
        self.f = self.s.makefile('rwb')
        self.read()

    def read(self):
        lines = []
        for raw in self.f:
            line = raw.decode('utf-8').rstrip('\n')
            if line == '.':
                break
            lines.append(line)
        return '\n'.join(lines)

    def ask(self, sql):
        self.f.write((sql + '\n').encode('utf-8'))
        self.f.flush()
        return self.read()

    def close(self):
        try:
            self.ask('QUIT')
        except OSError:
            pass
        self.s.close()


def wood(c):
    return int(c.ask('SELECT SUM(qty) FROM inv WHERE item = 1').split('\n')[1])


def demo27():
    path = os.path.join(DATA, 'save.log')
    if os.path.exists(path):
        os.remove(path)
    sv = SaveServer(path)
    port = sv.serve()
    print('存档服务器开在本机 127.0.0.1 上（端口号让系统随便给一个空的）')
    c = Client(port)
    print('  >', "INSERT INTO inv VALUES (3, 1, 10), (4, 1, 10)", '→', c.ask("INSERT INTO inv VALUES (3, 1, 10), (4, 1, 10)"))
    print('  > SELECT ...（每人几块木头）')
    print('   ', c.ask("SELECT p.name, v.qty FROM players p JOIN inv v ON p.id = v.player WHERE v.item = 1 ORDER BY p.id").replace('\n', '\n    '))
    total = wood(c)
    print('  木头一共 %d 块' % total)

    print('\n五个人同时连上来，各自随手给别人木头，每人做 30 次（每次一个事务：扣自己的、加别人的）')
    stats = {'提交': 0, '撤销': 0, '不够': 0}
    mu = threading.Lock()

    def player(me, seed):
        rng = random.Random(seed)
        cl = Client(port)
        for _ in range(30):
            to, k = rng.choice([p for p in range(1, 6) if p != me]), rng.randint(1, 4)
            cl.ask('BEGIN')
            r = cl.ask('UPDATE inv SET qty = qty - %d WHERE player = %d AND item = 1 AND qty > %d' % (k, me, k))
            if r.startswith('错误'):
                with mu:
                    stats['撤销'] += 1
                continue
            if r.startswith('UPDATE 0'):
                cl.ask('ROLLBACK')
                with mu:
                    stats['不够'] += 1
                continue
            r = cl.ask('UPDATE inv SET qty = qty + %d WHERE player = %d AND item = 1' % (k, to))
            if r.startswith('错误'):
                with mu:
                    stats['撤销'] += 1
                continue
            cl.ask('COMMIT')
            with mu:
                stats['提交'] += 1
        cl.close()
    ths = [threading.Thread(target=player, args=(p, 270 + p)) for p in range(1, 6)]
    for th in ths:
        th.start()
    for th in ths:
        th.join()
    print('  提交 %d 次，木头不够自己撤销 %d 次，因为锁等太久被撤销 %d 次（谁先谁后每次运行都不一样，这几个数会变）' % (stats['提交'], stats['不够'], stats['撤销']))
    print('  木头一共 %d 块（应该还是 %d）' % (wood(c), total))

    print('\n两个人都先读、再想改同一张表：都拿着共享锁想升级成排他锁，互相等')
    a, b = Client(port), Client(port)
    a.ask('BEGIN'); b.ask('BEGIN')
    a.ask('SELECT qty FROM inv WHERE player = 1 AND item = 1')
    b.ask('SELECT qty FROM inv WHERE player = 2 AND item = 1')
    t0 = time.time()
    print('  甲改 →', a.ask('UPDATE inv SET qty = qty + 1 WHERE player = 1 AND item = 1'), '（等了 %.1f 秒）' % (time.time() - t0))
    print('  乙改 →', b.ask('UPDATE inv SET qty = qty + 1 WHERE player = 2 AND item = 1'), '→', b.ask('COMMIT'))
    a.close(); b.close()

    print('\n断电试验：甲开了一个事务、把小格的木头改成 999 还没提交；日志最后一行也只写了一半')
    before = c.ask("SELECT player, qty FROM inv WHERE item = 1 ORDER BY player")
    a = Client(port)
    a.ask('BEGIN')
    a.ask('UPDATE inv SET qty = 999 WHERE player = 1 AND item = 1')
    sv.stop()                                        # 服务器“断电”：内存里的东西全没了
    with open(path, 'a', encoding='utf-8') as f:
        f.write('{"txn": 99999, "sql": ["UPDATE inv SET qty = 1 WH')
    sv2 = SaveServer(path)
    port2 = sv2.serve()
    c2 = Client(port2)
    after = c2.ask("SELECT player, qty FROM inv WHERE item = 1 ORDER BY player")
    print('  重启：重放了 %d 个已提交的事务，扔掉 %d 行没写完的日志' % (sv2.replayed, sv2.torn))
    print('  重启后每人的木头和断电前最后一次提交的：', '一样' if after == before else '不一样', '（那个没提交的 999 没了）')
    print('  木头一共 %d 块（刚才乙单独加了 1 块）；小格的木头：%s' % (wood(c2), after.split('\n')[1].split('\t')[1]))

    con = sqlite_db(island_db().T)
    for line in open(path, encoding='utf-8'):
        try:
            for sql in json.loads(line)['sql']:
                con.execute(sql)
        except ValueError:
            pass
    lite = '\n'.join(['player\tqty'] + ['%d\t%d' % r for r in con.execute('SELECT player, qty FROM inv WHERE item = 1 ORDER BY player')])
    print('  把同一份日志交给 SQLite 重放，结果和岛库：', '一样' if lite == after else '不一样')
    c2.close()
    sv2.stop()
    try:
        ans = input('\n要不要开一台真的存档服务器（端口 5433），在别的终端里用 nc 127.0.0.1 5433 连上来玩？(y/n) ')
    except EOFError:
        ans = 'n'
    if ans.strip().lower().startswith('y'):
        sv3 = SaveServer(path)
        sv3.serve(5433)
        print('开好了。在另一个终端里输入：nc 127.0.0.1 5433，然后打 SQL，比如 SELECT * FROM players；按 Ctrl+C 关掉服务器')
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            sv3.stop()
    else:
        print('好的，不开。日志留在 %s，下次启动会从它恢复。' % path)


def demo():
    demo27()

#>> 0
if __name__ == '__main__':
    demo()
