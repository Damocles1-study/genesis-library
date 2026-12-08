# 第 1 步新写的代码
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
