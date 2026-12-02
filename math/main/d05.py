# 第 5 步新写的代码
# ---------- 第 5 步 · 关系和闭包 ----------
# “a 和 b 挨着”“a 要用 b 做”——两样东西之间的关系，就是一组有序对 (a, b)。
# 关系有没有自反、对称、传递，决定它能拿来干什么：等价关系把东西分成一堆一堆，偏序关系给东西排先后。
def props(A, R):
    """检查关系 R（有序对的集合）在 A 上是不是 自反 / 对称 / 反对称 / 传递"""
    refl = all((a, a) in R for a in A)
    sym = all((b, a) in R for a, b in R)
    anti = all(a == b or (b, a) not in R for a, b in R)
    trans = all((a, d) in R for a, b in R for c, d in R if b == c)
    return {'自反': refl, '对称': sym, '反对称': anti, '传递': trans}


def warshall(A, R):
    """沃舍尔算法：传递闭包。k 一个一个当“中转站”：能 i→k 又能 k→j，就记上 i→j"""
    idx = {a: i for i, a in enumerate(A)}
    n = len(A)
    M = [[False] * n for _ in range(n)]
    for a, b in R:
        M[idx[a]][idx[b]] = True
    for k in range(n):
        Mk = M[k]
        for i in range(n):
            if M[i][k]:
                Mi = M[i]
                for j in range(n):
                    if Mk[j]:
                        Mi[j] = True
    return {(A[i], A[j]) for i in range(n) for j in range(n) if M[i][j]}


def classes(A, R):
    """等价关系分出来的等价类（一堆一堆）"""
    left, out = list(A), []
    while left:
        a = left[0]
        cls = [b for b in left if (a, b) in R]
        out.append(cls)
        left = [b for b in left if b not in cls]
    return out


# 合成配方：左边的东西要用右边的东西做（“直接要用”）
NEED = {('木板', '木头'), ('木棍', '木板'), ('工作台', '木板'), ('木镐', '木棍'), ('木镐', '木板'),
        ('木镐', '工作台'), ('石镐', '木棍'), ('石镐', '石头'), ('石镐', '工作台'), ('火把', '木棍'), ('火把', '煤')}
ITEMS = ['木头', '石头', '煤', '木板', '木棍', '工作台', '火把', '木镐', '石镐']


def hasse(A, R):
    """哈斯图：偏序里去掉自己到自己、去掉能“绕过去”的边，只留下最直接的那些"""
    strict = {(a, b) for a, b in R if a != b}
    return {(a, b) for a, b in strict if not any((a, c) in strict and (c, b) in strict for c in A)}


def topo(A, R):
    """拓扑排序：每次挑一个“它要用的东西都已经排好了”的，排进去"""
    out, left = [], list(A)
    while left:
        for a in left:
            if all(b in out for (x, b) in R if x == a and b != a):
                out.append(a); left.remove(a); break
        else:
            raise ValueError('有圈，排不出来')
    return out


def demo():
    print('第 5 步 · 关系和闭包')
    walk = [c for c in cells() if tile(*c) in '.:']
    ws = set(walk)
    adj = {(a, b) for a in walk for b in nbrs(*a) if b in ws}
    print(f'\n能走的格子 {len(walk)} 个；“挨着”这个关系有 {len(adj)} 对')
    print('  “挨着”：', '，'.join(f'{k}{"✓" if v else "✗"}' for k, v in props(walk, adj).items()))
    reach = warshall(walk, adj | {(a, a) for a in walk})
    print('  “走得到”（自反传递闭包）：', '，'.join(f'{k}{"✓" if v else "✗"}' for k, v in props(walk, reach).items()), '→ 是等价关系')
    print('\n“同一片”：挨着而且是同一种地形，再取自反传递闭包——也是等价关系。')
    A = list(cells())
    same = {(a, b) for a in A for b in nbrs(*a) if b in set(A) and tile(*a) == tile(*b)} | {(a, a) for a in A}
    cls = classes(A, warshall(A, same))
    cnt = Counter(NAME[tile(*c[0])] for c in cls)
    print(f'  160 格分成 {len(cls)} 个等价类：' + '，'.join(f'{k} {v} 片' for k, v in cnt.most_common()))
    mark, k, wl = {}, 0, []
    for c in sorted(cls, key=len, reverse=True):
        if tile(*c[0]) in '~#:' and len(c) > 1:
            for cell in c:
                mark[cell] = 'abcdefghij'[k]
            if tile(*c[0]) == '~':
                wl.append('abcdefghij'[k])
            k += 1
    show(lambda x, y: mark.get((x, y)), f'  （水、石、沙每一片换一个字母：{wl[0]} 是大海，{wl[1]} 是被陆地围起来的湖）')
    print('\n“要用”关系：')
    need = warshall(ITEMS, NEED | {(a, a) for a in ITEMS})
    print('  直接要用：', '，'.join(f'{k}{"✓" if v else "✗"}' for k, v in props(ITEMS, NEED).items()))
    print('  间接也算（自反传递闭包）：', '，'.join(f'{k}{"✓" if v else "✗"}' for k, v in props(ITEMS, need).items()), '→ 是偏序关系')
    print('  木镐一共（直接或间接）要用：', '、'.join(b for a, b in sorted(need, key=lambda p: ITEMS.index(p[1])) if a == '木镐' and b != '木镐'))
    hs = hasse(ITEMS, need)
    print(f'  哈斯图只留 {len(hs)} 条边（原来直接要用的 {len(NEED)} 条里，“木镐 → 木板”被绕过去了）：')
    print('   ', '；'.join(f'{a}→{b}' for a, b in sorted(hs, key=lambda p: (ITEMS.index(p[0]), ITEMS.index(p[1])))))
    print('  一种合成顺序（拓扑排序）：', ' → '.join(topo(ITEMS, NEED)))
