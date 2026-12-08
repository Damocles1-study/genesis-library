# 第 7 步新写的代码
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
