# 第 26 步新写的代码
# 第 26 步：分片和两阶段提交。一台机器放不下就切成几片；一个事务跨了几片，要么都做、要么都不做。
import hashlib, bisect


def ring_hash(s):
    return int(hashlib.md5(str(s).encode('utf-8')).hexdigest()[:8], 16)


class Ring:
    """一致性散列：每台机器在圆环上占 v 个点，一个键顺时针找到的第一个点归哪台就放哪台"""

    def __init__(self, nodes, v=100):
        self.pts = sorted((ring_hash('%s#%d' % (n, i)), n) for n in nodes for i in range(v))
        self.keys = [p for p, n in self.pts]

    def node(self, k):
        i = bisect.bisect(self.keys, ring_hash(k)) % len(self.pts)
        return self.pts[i][1]


def two_pc(fail=None):
    """两阶段提交：小格（第 0 片）给豆子（第 1 片）5 块木头。fail 是故意弄出来的故障。
    返回 (最后的决定, 时间线, 两片木头加起来, 分片干等的步数)"""
    tl, shard = [], {0: {'小格': 20}, 1: {'豆子': 20}}
    op = {0: ('小格', -5), 1: ('豆子', 5)}
    plog, clog, votes, blocked = {0: [], 1: []}, [], {}, 0
    tl.append('协调者 → 两片：要做这件事，准备好了吗？（PREPARE）')
    for p in (0, 1):
        if fail == ('不同意', p):
            votes[p] = 'NO'
            plog[p].append('撤销')
            tl.append('第 %d 片：检查约束没通过，回答“不行”（NO）' % p)
        else:
            votes[p] = 'YES'
            plog[p].append('准备好了')
            tl.append('第 %d 片：把要改的记进日志并落盘，锁住“%s”，回答“行”（YES）' % (p, op[p][0]))
        if fail == ('分片断电', p):
            tl.append('第 %d 片：回答完就断电了' % p)
    if fail == ('协调者断电', '收齐投票后'):
        tl.append('协调者：收齐了投票，还没写下决定就断电')
        blocked = 3
        tl.append('两片：都说了“行”，不知道结果，不敢提交也不敢撤销，锁着“小格”“豆子”干等……')
        tl.append('协调者重启：日志里没有决定 → 当作撤销（推定撤销），告诉两片')
        decision = '撤销'
    else:
        decision = '提交' if all(v == 'YES' for v in votes.values()) else '撤销'
        clog.append(decision)
        tl.append('协调者：写下决定“%s”并落盘——从这一刻起，结果就定了' % decision)
        if fail == ('协调者断电', '写下决定后'):
            tl.append('协调者：写完决定就断电，消息没发出去；两片干等')
            blocked = 2
            tl.append('协调者重启：日志里有“%s” → 重新发给两片' % decision)
    for p in (0, 1):
        if fail == ('分片断电', p):
            tl.append('第 %d 片重启：日志里有“准备好了”、没有结果 → 去问协调者 → “%s”' % (p, decision))
        if votes[p] == 'YES':
            if decision == '提交':
                k, d = op[p]
                shard[p][k] += d
            plog[p].append(decision)
            tl.append('第 %d 片：%s，放开锁' % (p, decision))
    total = shard[0]['小格'] + shard[1]['豆子']
    return decision, tl, total, blocked


def demo26():
    games = more_games(3000)
    print('三千局战绩分到四台机器上，三种分法每台几局：')
    ways = [('按玩家散列', lambda g: hkey(g[1]) % 4), ('按局号散列', lambda g: hkey(g[0]) % 4),
            ('按局号分段（每段 750）', lambda g: (g[0] - 1) // 750)]
    for name, f in ways:
        cnt = [0] * 4
        for g in games:
            cnt[f(g)] += 1
        need = len({f(g) for g in games if g[1] == 1})
        last = len({f(g) for g in games if g[2] >= 58})
        print('  ' + cpad(name, 24) + '%-24s 查小格的全部战绩要问 %d 台；查最后三天要问 %d 台' % (cnt, need, last))
    print('  ← 按玩家分：五个人只能分出五份，小格、豆子、舅舅各占四分之一，还有两个人撞进了同一台，忙闲不均；')
    print('     按段分：每台一样多，可是新来的局全挤在最后一台；按局号散列最匀，可是按人查要问遍所有机器')

    keys = list(range(1, 10001))
    moved_mod = sum(hkey(k) % 4 != hkey(k) % 5 for k in keys)
    r4, r5 = Ring(['甲', '乙', '丙', '丁']), Ring(['甲', '乙', '丙', '丁', '戊'])
    moved_ring = sum(r4.node(k) != r5.node(k) for k in keys)
    share = {n: sum(r5.node(k) == n for k in keys) for n in '甲乙丙丁戊'}
    print('\n一万个键，四台机器加到五台，要搬家的键：')
    print('  取余（%% 4 变成 %% 5）：%d 个（%.0f%%）' % (moved_mod, moved_mod / 100))
    print('  一致性散列（每台 100 个虚拟点）：%d 个（%.0f%%），新来的戊分到 %d 个；各台：%s' %
          (moved_ring, moved_ring / 100, share['戊'], share))

    print('\n两阶段提交：小格在第 0 片，豆子在第 1 片，小格给豆子 5 块木头')
    for fail, label in [(None, '一切顺利'), (('不同意', 1), '第 1 片不同意'), (('分片断电', 1), '第 1 片回答完断电'),
                        (('协调者断电', '收齐投票后'), '协调者收齐投票后断电'), (('协调者断电', '写下决定后'), '协调者写下决定后断电')]:
        dec, tl, total, blocked = two_pc(fail)
        print('  【%s】→ %s，木头加起来 %d%s' % (label, dec, total, '，两片锁着干等' if blocked else ''))
        for line in tl:
            print('      ' + line)

    print('\n不用两阶段提交、各片自己提交：在哪一步断电，木头还对不对（应该是 40）')
    steps = ['第 0 片扣 5 块', '第 0 片提交', '第 1 片加 5 块', '第 1 片提交']
    for k in range(5):
        a = 20 - 5 if k >= 2 else 20      # 第 0 片提交了才算数
        b = 20 + 5 if k >= 4 else 20
        print('  做完前 %d 步断电（%s）：%d %s' % (k, steps[k - 1] if k else '还没开始', a + b, '' if a + b == 40 else '← 木头凭空少了'))
    print('  两阶段提交下，上面五种故障里木头一直是 40：要么两片都提交，要么都撤销')


def demo():
    demo26()
