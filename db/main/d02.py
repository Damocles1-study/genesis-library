# 第 2 步新写的代码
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
