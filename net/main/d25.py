# 第 25 步新写的代码
# ---------- 第 25 步 · 文件分发：都找服务器要，还是大家互相传 ----------
# 一个 1 Gb（125 MB）的新地图包要发给 N 个同伴。
# 这一步不再一个分组一个分组地模拟（文件太大，太慢），而是按“轮”来算：
# 把文件切成 200 块；一轮的时间正好够一个同伴上传一块。
# 每一轮：服务器能上传 15 块，每个同伴能上传 1 块，每个同伴最多收 10 块；
# 谁手里有、对方缺，就传给对方；先传大家最缺的那块（最稀有优先）。
from collections import Counter

F_BITS = 1e9                    # 文件大小：1 Gb
US, U, D = 30e6, 2e6, 20e6      # 服务器上传 30 Mbps；每个同伴上传 2 Mbps、下载 20 Mbps


def cs_time(n):
    """客户—服务器：服务器要把 N 份都传出去；最慢的同伴也要把一份收完"""
    return max(n * F_BITS / US, F_BITS / D)


def p2p_bound(n):
    """对等方式的下界：服务器至少传一份；同伴至少收一份；N 份的总量要靠所有人的上传能力一起扛"""
    return max(F_BITS / US, F_BITS / D, n * F_BITS / (US + n * U))


def swarm(n, pieces=200, rarest=True, seed=25, seed_rounds=None):
    """seed_rounds：服务器只在头几轮上传，之后就下线了"""
    rnd = random.Random(seed)
    tau = F_BITS / pieces / U                    # 一轮多少秒
    srv_k, dl_k = int(US / U), int(D / U)
    full = (1 << pieces) - 1
    have = [0] * n                               # 每个同伴手里有哪几块（用一个整数的二进制位来记）
    rounds = 0
    while any(h != full for h in have):
        rounds += 1
        count = Counter(p for h in have for p in range(pieces) if h >> p & 1)
        new, got = [0] * n, [0] * n
        ups = ['服务器'] * srv_k + list(range(n))
        rnd.shuffle(ups)
        for who in ups:
            if who == '服务器' and seed_rounds and rounds > seed_rounds:
                continue
            src = full if who == '服务器' else have[who]
            cands = [j for j in range(n) if j != who and got[j] < dl_k and src & ~have[j] & ~new[j]]
            if not cands:
                continue
            j = rnd.choice(cands)
            need = [p for p in range(pieces) if (src & ~have[j] & ~new[j]) >> p & 1]
            p = min(need, key=lambda x: (count[x], rnd.random())) if rarest else rnd.choice(need)
            new[j] |= 1 << p
            got[j] += 1
            count[p] += 1
        if not any(got):                         # 这一轮谁也没收到新块：卡住了
            union = 0
            for h in have:
                union |= h
            return None, rounds, bin(full & ~union).count('1')
        for j in range(n):
            have[j] |= new[j]
    return rounds * tau, rounds, 0


def demo():
    print('把 1 Gb 的文件发给 N 个同伴（服务器上传 30 Mbps，同伴上传 2 Mbps、下载 20 Mbps），最后一个同伴收完要多久：')
    print('    N   都找服务器要   大家互相传（下界）   大家互相传（模拟）')
    for n in (1, 2, 5, 10, 30, 100):
        t, r, _ = swarm(n)
        print(f'  {n:3}   {cs_time(n):8.0f} 秒   {p2p_bound(n):10.0f} 秒        {t:8.0f} 秒（{r} 轮）')
    print('都找服务器要：人数翻倍，时间也翻倍。大家互相传：每来一个人，也多带来一份上传能力，时间涨得很慢，最多到 F / U = 500 秒。')
    print('服务器只上传 14 轮（一共 210 块，刚够把 200 块每块送出去一次）就下线了，30 个同伴：')
    for rarest in (True, False):
        t, r, lost = swarm(30, rarest=rarest, seed_rounds=14)
        how = '先传最稀有的块' if rarest else '随便挑一块传'
        print(f'  {how}：' + (f'{r} 轮以后人人都收齐了' if t else f'第 {r} 轮卡住了：有 {lost} 块谁手里都没有，永远凑不齐'))
