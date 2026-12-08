# 第 6 步新写的代码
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
