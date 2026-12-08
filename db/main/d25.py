# 第 25 步新写的代码
# 第 25 步：复制。一份数据放几台机器上：主的那台先记，再把日志传给别的；主的坏了，要选一个新的。
import heapq


def primary_backup(mode, seed, writes=40, crash_at=300):
    """主从复制的小模拟：每 10 毫秒来一个写；主传日志给从，单程 5—40 毫秒。
    async：主自己记下就告诉客户“好了”；sync：等从回了“收到”才告诉客户。
    第 crash_at 毫秒主机断电，从机接手。返回 (告诉过客户“好了”却丢掉的写, 客户平均等多久)"""
    rng = random.Random(seed)
    acked, lost, waits = [], 0, []
    for i in range(writes):
        t = i * 10
        if t >= crash_at:
            break
        there = t + rng.uniform(5, 40)          # 日志到达从机的时刻
        back = there + rng.uniform(5, 40)       # “收到”回到主机的时刻
        if mode == 'async':
            acked.append((i, there))
            waits.append(0)
        elif back < crash_at:
            acked.append((i, there))
            waits.append(back - t)
    lost = sum(1 for i, there in acked if there >= crash_at)
    return lost, len(acked), (sum(waits) / len(waits) if waits else 0)


class Raft:
    """五台机器上的 Raft（只做了选领导和复制日志，够看清它怎样保证“提交了的不会丢”）。时间单位毫秒。"""

    def __init__(self, n=5, seed=0):
        self.n, self.rng, self.now, self.seq = n, random.Random(seed), 0.0, 0
        self.ev = []
        self.cut = set()                       # 断开的两台：(a, b)
        self.leaders = {}                      # 任期 → 领导（检查一个任期最多一个领导）
        self.N = [{'id': i, 'term': 0, 'voted': None, 'log': [], 'commit': 0, 'role': '跟随者',
                   'votes': set(), 'next': {}, 'match': {}, 'alive': True, 'gen': 0} for i in range(n)]
        for i in range(n):
            self.reset_timer(i)

    def push(self, t, kind, data):
        self.seq += 1
        heapq.heappush(self.ev, (t, self.seq, kind, data))

    def reset_timer(self, i):
        nd = self.N[i]
        nd['gen'] += 1
        self.push(self.now + self.rng.uniform(150, 300), 'timeout', (i, nd['gen']))

    def send(self, a, b, msg):
        if (a, b) in self.cut or (b, a) in self.cut:
            return
        self.push(self.now + self.rng.uniform(5, 15), 'msg', (a, b, msg))

    def last(self, nd):
        return len(nd['log']), (nd['log'][-1][0] if nd['log'] else 0)

    def step_down(self, nd, term):
        if term > nd['term']:
            nd['term'], nd['voted'] = term, None
            if nd['role'] != '跟随者':
                nd['role'] = '跟随者'
                self.reset_timer(nd['id'])

    def heartbeat(self, i):
        nd = self.N[i]
        for p in range(self.n):
            if p != i:
                nx = nd['next'][p]
                prev_t = nd['log'][nx - 2][0] if nx >= 2 else 0
                self.send(i, p, ('append', nd['term'], nx - 1, prev_t, nd['log'][nx - 1:], nd['commit']))

    def handle(self, kind, data):
        if kind == 'timeout':
            i, gen = data
            nd = self.N[i]
            if not nd['alive'] or gen != nd['gen'] or nd['role'] == '领导':
                return
            nd['term'] += 1
            nd['role'], nd['voted'], nd['votes'] = '候选人', i, {i}
            self.reset_timer(i)
            li, lt = self.last(nd)
            for p in range(self.n):
                if p != i:
                    self.send(i, p, ('vote?', nd['term'], li, lt))
        elif kind == 'beat':
            i, term = data
            nd = self.N[i]
            if nd['alive'] and nd['role'] == '领导' and nd['term'] == term:
                self.heartbeat(i)
                self.push(self.now + 50, 'beat', (i, term))
        elif kind == 'msg':
            a, b, msg = data
            nd = self.N[b]
            if not nd['alive']:
                return
            self.step_down(nd, msg[1])
            if msg[0] == 'vote?':
                _, term, li, lt = msg
                mi, mt = self.last(nd)
                ok = term == nd['term'] and nd['voted'] in (None, a) and (lt > mt or (lt == mt and li >= mi))
                if ok:
                    nd['voted'] = a
                    self.reset_timer(b)
                self.send(b, a, ('vote', nd['term'], ok))
            elif msg[0] == 'vote':
                if nd['role'] == '候选人' and msg[1] == nd['term'] and msg[2]:
                    nd['votes'].add(a)
                    if len(nd['votes']) * 2 > self.n:
                        nd['role'] = '领导'
                        assert self.leaders.setdefault(nd['term'], b) == b, '一个任期出了两个领导'
                        nd['next'] = {p: len(nd['log']) + 1 for p in range(self.n)}
                        nd['match'] = {p: 0 for p in range(self.n)}
                        self.push(self.now, 'beat', (b, nd['term']))
            elif msg[0] == 'append':
                _, term, prev, prev_t, ents, lc = msg
                if term < nd['term']:
                    self.send(b, a, ('ack', nd['term'], False, 0))
                    return
                if nd['role'] != '跟随者':
                    nd['role'] = '跟随者'
                self.reset_timer(b)
                if prev > len(nd['log']) or (prev >= 1 and nd['log'][prev - 1][0] != prev_t):
                    self.send(b, a, ('ack', nd['term'], False, 0))
                    return
                for j, e in enumerate(ents):
                    k = prev + 1 + j
                    if k <= len(nd['log']) and nd['log'][k - 1][0] != e[0]:
                        del nd['log'][k - 1:]          # 和领导对不上的尾巴删掉
                    if k > len(nd['log']):
                        nd['log'].append(e)
                nd['commit'] = max(nd['commit'], min(lc, prev + len(ents)))
                self.send(b, a, ('ack', nd['term'], True, prev + len(ents)))
            elif msg[0] == 'ack':
                _, term, ok, m = msg
                if nd['role'] != '领导' or term != nd['term']:
                    return
                if ok:
                    nd['match'][a] = max(nd['match'][a], m)
                    nd['next'][a] = nd['match'][a] + 1
                    for k in range(len(nd['log']), nd['commit'], -1):
                        if nd['log'][k - 1][0] == nd['term'] and 1 + sum(nd['match'][p] >= k for p in range(self.n) if p != b) > self.n // 2:
                            nd['commit'] = k           # 过半数都有了，而且是自己任期里的，才算提交
                            break
                else:
                    nd['next'][a] = max(1, nd['next'][a] - 1)

    def run(self, until):
        while self.ev and self.ev[0][0] <= until:
            t, _, kind, data = heapq.heappop(self.ev)
            self.now = t
            self.handle(kind, data)
        self.now = until

    def leader(self):
        ls = [nd for nd in self.N if nd['alive'] and nd['role'] == '领导']
        return max(ls, key=lambda nd: nd['term'])['id'] if ls else None

    def write(self, i, cmd):
        nd = self.N[i]
        if nd['role'] == '领导':
            nd['log'].append((nd['term'], cmd))
            nd['match'][i] = len(nd['log'])
            return True
        return False

    def crash(self, i):
        self.N[i]['alive'] = False

    def restart(self, i):
        nd = self.N[i]
        nd['alive'], nd['role'], nd['commit'] = True, '跟随者', 0   # 任期、投票、日志存在磁盘上；提交到哪儿可以重新学
        self.reset_timer(i)

    def safe(self):
        """提交了的部分，任何两台都必须一样（一台的是另一台的开头）"""
        for x in self.N:
            for y in self.N:
                a, b = x['log'][:x['commit']], y['log'][:y['commit']]
                if a[:len(b)] != b[:len(a)]:
                    return False
        return True

    def show(self, title):
        print('  ' + title + '（第 %.0f 毫秒）' % self.now)
        for nd in self.N:
            log = ' '.join('%s·%d' % (c, t) for t, c in nd['log'])
            print('    %d号 %s 任期%-2d %s 提交到%-2d  %s' % (nd['id'], '  ' if nd['alive'] else '✗ ', nd['term'], cpad(nd['role'] if nd['alive'] else '断电', 6), nd['commit'], log))


def quorum_trials(N, W, R, trials=10000, seed=25):
    """N 份副本，写到其中 W 份，读其中 R 份、取版本号最大的。读到旧值的比例"""
    rng = random.Random(seed)
    stale = 0
    for _ in range(trials):
        ver = [0] * N
        for p in rng.sample(range(N), W):
            ver[p] = 1
        stale += max(ver[p] for p in rng.sample(range(N), R)) < 1
    return stale / trials


def demo25():
    print('主从复制：主机在第 300 毫秒断电，从机接手。三十次模拟的平均：')
    for mode, label in [('async', '异步：主机记下就回“好了”'), ('sync', '同步：等从机收到才回“好了”')]:
        res = [primary_backup(mode, s) for s in range(30)]
        print('  ' + cpad(label, 34) + '回过“好了”的写 %.1f 个，其中丢了 %.1f 个；客户平均等 %.0f 毫秒' %
              (sum(r[1] for r in res) / 30, sum(r[0] for r in res) / 30, sum(r[2] for r in res) / 30))

    print('\nRaft：五台机器，选领导、复制日志')
    r = Raft(seed=7)
    r.run(400)
    L = r.leader()
    r.show('一开始谁都不是领导，等得最不耐烦的先站出来拉票；%d 号当选' % L)
    for k in range(1, 6):
        r.write(L, '存档%d' % k)
        r.run(r.now + 20)
    r.run(r.now + 150)
    r.show('领导收到五次存档，传给大家，过半数收到就提交')
    r.crash(L)
    r.run(r.now + 600)
    L2 = r.leader()
    r.write(L2, '存档6')
    r.run(r.now + 200)
    r.show('%d 号断电；剩下四台选出 %d 号当新领导，接着存' % (L, L2))
    r.restart(L)
    r.run(r.now + 300)
    r.show('%d 号回来了，跟着新领导补上落下的日志' % L)

    side = [L2, (L2 + 1) % 5]
    rest = [i for i in range(5) if i not in side]
    r.cut = {(a, b) for a in side for b in rest}
    r.write(L2, '小岛A')
    r.write(L2, '小岛B')
    r.run(r.now + 700)
    L3 = r.leader()
    r.write(L3, '大岛C')
    r.run(r.now + 200)
    r.show('网断成两半：%s 号在少数那边，%s 号在多数那边。少数那边的领导收了“小岛A、B”却提交不了；多数那边选出 %d 号' %
           ('、'.join(map(str, side)), '、'.join(map(str, rest)), L3))
    r.cut = set()
    r.run(r.now + 500)
    r.show('网通了：旧领导看见更大的任期，退回跟随者；没提交的“小岛A、B”被新领导的日志盖掉')
    print('  出过的领导（任期 → 几号）：', r.leaders, '；提交了的日志各台一致：', r.safe())

    bad = 0
    for s in range(200):
        x = Raft(seed=100 + s)
        rng = random.Random(s)
        for step in range(30):
            Lx = x.leader()
            if Lx is not None:
                x.write(Lx, 'w%d' % step)
            c = rng.random()
            if c < 0.15:
                x.crash(rng.randrange(5))
            elif c < 0.3:
                for nd in x.N:
                    if not nd['alive']:
                        x.restart(nd['id'])
            elif c < 0.4:
                g = set(rng.sample(range(5), 2))
                x.cut = {(a, b) for a in g for b in range(5) if b not in g}
            elif c < 0.5:
                x.cut = set()
            x.run(x.now + rng.uniform(20, 200))
            bad += not x.safe()
    print('  再随机折腾 200 回（断电、重启、断网，每回 30 下），每一下都检查：出错 %d 次' % bad)

    print('\n不选领导、靠“读写都问好几台”：三份副本，写到 W 份，读 R 份取最新的。读到旧值的比例：')
    for W, R in [(1, 1), (2, 1), (1, 2), (2, 2), (3, 1)]:
        print('  W = %d, R = %d：%5.1f%%%s' % (W, R, 100 * quorum_trials(3, W, R), '   ← R + W > N，一定能碰上最新的那份' if R + W > 3 else ''))


def demo():
    demo25()
