# 第 6 步新写的代码
# ---------- 第 6 步 · 编号和配对 ----------
# 函数：每个输入对应恰好一个输出。格子 (x, y) ↔ 编号 y × 16 + x 是一一对应（双射），
# 所以存档里只记一个数就行。两个数也能“配成”一个数：康托尔配对。
def index_of(x, y):
    return y * W + x


def cell_of(i):
    return i % W, i // W


def kinds(f, A, B):
    """函数 f: A → B 是单射（不撞车）、满射（B 都被打到）、双射吗"""
    img = [f(a) for a in A]
    inj = len(set(img)) == len(img)
    surj = set(img) == set(B)
    return inj, surj


def pair(a, b):
    """康托尔配对：沿着对角线一条一条数过去。(0,0)→0，(1,0)→1，(0,1)→2，(2,0)→3 ……"""
    return (a + b) * (a + b + 1) // 2 + b


def unpair(z):
    w = (math.isqrt(8 * z + 1) - 1) // 2      # 第几条对角线
    b = z - w * (w + 1) // 2
    return w - b, b


def diagonal(rows):
    """对角线论证：第 i 行的第 i 位反过来，拼出一行和表里每一行都不一样的"""
    return ''.join('1' if r[i] == '0' else '0' for i, r in enumerate(rows))


def demo():
    print('第 6 步 · 编号和配对')
    A = list(cells())
    B = range(N)
    print('\n格子 → 编号 y × 16 + x：单射 %s，满射 %s' % kinds(lambda c: index_of(*c), A, B))
    print('  反过来 编号 → 格子，再走回来都是原样吗？', all(index_of(*cell_of(i)) == i for i in B))
    for m in (160, 97, 50):
        f = lambda c, m=m: (c[0] * 31 + c[1] * 17) % m
        inj, surj = kinds(f, A, range(m))
        img = Counter(f(c) for c in A)
        print(f'  “散列” (31x + 17y) mod {m}：单射 {inj}，满射 {surj}，最挤的一个编号上撞了 {max(img.values())} 格')
    print('  格子比编号多的时候（160 > 97），一定会撞车：这叫鸽笼原理（第九章）。')
    print('\n康托尔配对：两个数配成一个数，还能拆回去')
    for a, b in [(0, 0), (1, 0), (0, 1), (7, 3), (123, 456)]:
        z = pair(a, b)
        print(f'  ({a}, {b}) → {z} → {unpair(z)}')
    print('  前 10 个编号对应的数对：', [unpair(z) for z in range(10)])
    rows = ['0110', '1010', '0001', '1111']
    print('\n对角线论证：表里有', rows)
    d = diagonal(rows)
    print(f'  每行取第 i 位再反过来，得到 {d}：它在表里吗？{d in rows}。不管表多长，都能这样造出一个不在表里的。')
