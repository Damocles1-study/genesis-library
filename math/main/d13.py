# 第 13 步新写的代码
# ---------- 第 13 步 · 种子和周期 ----------
# 钟面上 23 点再过 3 小时是 2 点：只看余数的算术叫“同余”。用它可以算模逆元、快速幂、中国剩余定理，
# 还能做一个“伪随机数生成器”：同一个种子，永远造出同一张岛。
def modinv(a, m):
    """模逆元：a·x ≡ 1 (mod m)，有解当且仅当 gcd(a, m) = 1"""
    g, x, _ = egcd(a % m, m)
    if g != 1:
        return None
    return x % m


def powmod(a, e, m):
    """快速幂（模 m 版）：第 3 步的不变式，每一步都取余，数永远不会变大"""
    r, a, k = 1, a % m, 0
    while e:
        if e & 1:
            r = r * a % m; k += 1
        a = a * a % m; e >>= 1; k += 1
    return r, k


def crt(rs, ms):
    """中国剩余定理：x ≡ rs[i] (mod ms[i])，模数两两互质时在 0 到 M − 1 里有唯一解"""
    M = 1
    for m in ms:
        M *= m
    x = 0
    for r, m in zip(rs, ms):
        Mi = M // m
        x += r * Mi * modinv(Mi, m)
    return x % M, M


class LCG:
    """线性同余生成器：x ← (a·x + c) mod m。参数取自一本常见的教科书（m = 2³²）"""
    def __init__(self, seed, a=1664525, c=1013904223, m=2 ** 32):
        self.x, self.a, self.c, self.m = seed % m, a, c, m

    def next(self):
        self.x = (self.a * self.x + self.c) % self.m
        return self.x

    def rand(self):
        return self.next() / self.m


def period(a, c, m, seed=0):
    x, seen = seed, {}
    for k in range(m + 1):
        if x in seen:
            return k - seen[x]
        seen[x] = k
        x = (a * x + c) % m


def make_island(seed):
    """用种子造一张岛：中间更可能是陆地，边上一圈是水"""
    g = LCG(seed)
    rows = []
    for y in range(H):
        row = ''
        for x in range(W):
            if x in (0, W - 1) or y in (0, H - 1):
                row += '~'; continue
            d = ((x - 7.5) / 7) ** 2 + ((y - 4.5) / 4.2) ** 2
            u = g.rand()
            if u < d * 0.9:
                row += '~'
            else:
                v = g.rand()
                row += '.' if v < .7 else 'T' if v < .82 else '#' if v < .92 else ':'
        rows.append(row)
    return rows


def demo():
    print('第 13 步 · 种子和周期')
    print(f'\n钟面：23 点过 3 小时是 {(23 + 3) % 24} 点；游戏里一天 24000 刻，第 100000 刻是当天的第 {100000 % 24000} 刻')
    print(f'模逆元：3 × {modinv(3, 7)} ≡ 1 (mod 7)；4 在模 8 下没有逆元：{modinv(4, 8)}')
    r, k = powmod(3, 200, 1000)
    print(f'快速幂：3²⁰⁰ mod 1000 = {r}，只做了 {k} 次乘法（Python 自带的 pow(3, 200, 1000) = {pow(3, 200, 1000)}）')
    x, M = crt([2, 3, 2], [3, 5, 7])
    print(f'\n《孙子算经》“物不知数”：三三数之剩二，五五数之剩三，七七数之剩二 → {x}（每隔 {M} 一个解）')
    print(f'三只团团巡逻：分别 4、7、9 步一圈，现在在第 1、4、0 步；再过几步同时回到起点？')
    first = next(t for t in range(1, 1000) if (1 + t) % 4 == 0 and (4 + t) % 7 == 0 and t % 9 == 0)
    print(f'  要 t ≡ 3 (mod 4)、t ≡ 3 (mod 7)、t ≡ 0 (mod 9)：中国剩余定理给出 {crt([3, 3, 0], [4, 7, 9])[0]}，挨个试也是 {first}')
    print('\n线性同余生成器的周期（m = 16）：')
    for a, c in [(5, 3), (5, 2), (3, 3), (1, 1), (4, 1)]:
        print(f'  a = {a}，c = {c}：周期 {period(a, c, 16)}' + ('（满周期：c 是奇数，a − 1 是 4 的倍数）' if period(a, c, 16) == 16 else ''))
    for seed in (2026, 7):
        print(f'\n种子 {seed} 造的岛：')
        for r in make_island(seed):
            print('  ' + r)
    print('  两次用种子 2026 造的岛一样吗？', make_island(2026) == make_island(2026))
