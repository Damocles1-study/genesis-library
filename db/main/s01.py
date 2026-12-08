# 第 1 步（共 14 步）的完整代码：包含第 0—1 步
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

if __name__ == '__main__':
    demo()
