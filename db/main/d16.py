# 第 16 步新写的代码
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
