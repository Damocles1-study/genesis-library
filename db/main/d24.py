# 第 24 步新写的代码
# 第 24 步：日志和恢复。先写日志，再改页；提交时只要把日志写到磁盘。断电以后，照日志重做、撤销。


class WalDB:
    """一个按 ARIES 思路的小数据库（简化版）。页 = {'lsn': 最后一次改它的日志号, 'd': {键: 值}}。
    规矩：
      先写日志（WAL）：一页要写回磁盘以前，改它的那些日志必须已经在磁盘上；
      提交时把日志刷到磁盘，但不急着写页（不强制）；没提交的脏页也可能被写回（可偷）。
    rules 可以故意关掉一条规矩，看看会出什么事。"""

    def __init__(self, npages=4, keys_per=5, rules=('wal', 'undo')):
        self.rules = rules
        self.disk = {p: {'lsn': 0, 'd': {'k%d' % (p * keys_per + i): 20 for i in range(keys_per)}} for p in range(npages)}
        self.page_of = {k: p for p, pg in self.disk.items() for k in pg['d']}
        self.log_disk = []          # 已经在磁盘上的日志
        self.log_mem = []           # 还在内存里的日志
        self.buf = {}               # 内存里的页
        self.last = {}              # 每个事务最后一条日志的号
        self.lsn = 0

    def page(self, p):
        if p not in self.buf:
            self.buf[p] = {'lsn': self.disk[p]['lsn'], 'd': dict(self.disk[p]['d'])}
        return self.buf[p]

    def append(self, rec):
        self.lsn += 1
        rec['lsn'] = rec.get('lsn') or self.lsn
        rec['prev'] = self.last.get(rec['t'])
        self.last[rec['t']] = rec['lsn']
        self.log_mem.append(rec)
        return rec['lsn']

    def flush_log(self, upto=None):
        keep = []
        for r in self.log_mem:
            (self.log_disk if upto is None or r['lsn'] <= upto else keep).append(r)
        self.log_mem = keep

    def begin(self, t):
        self.append({'t': t, 'type': 'begin'})

    def update(self, t, k, v):
        pg = self.page(self.page_of[k])
        n = self.append({'t': t, 'type': 'upd', 'k': k, 'old': pg['d'][k], 'new': v})
        pg['d'][k] = v
        pg['lsn'] = n

    def commit(self, t):
        self.append({'t': t, 'type': 'commit'})
        self.flush_log()            # 提交 = 日志落盘

    def flush_page(self, p):
        if p not in self.buf:
            return
        if 'wal' in self.rules:
            self.flush_log(self.buf[p]['lsn'])
        self.disk[p] = {'lsn': self.buf[p]['lsn'], 'd': dict(self.buf[p]['d'])}

    def checkpoint(self):
        active = sorted({r['t'] for r in self.log_disk + self.log_mem} - {r['t'] for r in self.log_disk + self.log_mem if r['type'] in ('commit', 'end')} - {0})
        self.append({'t': 0, 'type': 'ckpt', 'active': {t: self.last[t] for t in active}})   # 真的 ARIES 还记下脏页表，用来决定从哪儿开始重做
        self.flush_log()

    def crash(self):
        """断电：内存里的页和没刷下去的日志全没了"""
        self.buf, self.log_mem, self.last = {}, [], {}

    def recover(self, crash_at=None):
        """三遍：分析、重做、撤销。crash_at 让它在撤销做到一半时再断一次电（测试用）"""
        log = self.log_disk
        by = {r['lsn']: r for r in log}
        ck = max((r for r in log if r['type'] == 'ckpt'), key=lambda r: r['lsn'], default=None)
        start = ck['lsn'] if ck else 0
        att = dict(ck['active']) if ck else {}       # 还没结束的事务 → 最后一条日志
        for r in log:                                # 分析
            if r['lsn'] <= start or r['t'] == 0:
                continue
            if r['type'] in ('commit', 'end'):
                att.pop(r['t'], None)
            else:
                att[r['t']] = r['lsn']
        stats = {'重做': 0, '跳过': 0, '撤销': 0}
        for r in log:                                # 重做：照着历史把所有改动（包括输家的）再做一遍
            if r['type'] in ('upd', 'clr'):
                pg = self.page(self.page_of[r['k']])
                if pg['lsn'] < r['lsn']:
                    pg['d'][r['k']] = r['new']
                    pg['lsn'] = r['lsn']
                    stats['重做'] += 1
                else:
                    stats['跳过'] += 1
        self.lsn = max([r['lsn'] for r in log], default=0)
        self.last = dict(att)
        if 'undo' not in self.rules:
            return stats
        todo = {t: n for t, n in att.items()}       # 撤销：从后往前，每撤一步写一条补偿日志
        while todo:
            t = max(todo, key=lambda u: todo[u])
            n = todo[t]
            r = by.get(n)
            if r is None or r['type'] == 'begin':
                self.append({'t': t, 'type': 'end'})
                del todo[t]
                continue
            if r['type'] == 'clr':
                todo[t] = r['undo_next']
                continue
            if r['type'] == 'upd':
                pg = self.page(self.page_of[r['k']])
                m = self.append({'t': t, 'type': 'clr', 'k': r['k'], 'new': r['old'], 'undo_next': r['prev']})
                by[m] = self.log_mem[-1]
                pg['d'][r['k']] = r['old']
                pg['lsn'] = m
                stats['撤销'] += 1
                if crash_at is not None:
                    crash_at -= 1
                    if crash_at == 0:
                        self.flush_log()
                        return None             # 撤销到一半又断电了
            todo[t] = r['prev']
        self.flush_log()
        for p in list(self.buf):
            self.flush_page(p)
        return stats

    def state(self):
        out = {}
        for p in self.disk:
            pg = self.buf.get(p, self.disk[p])
            out.update(pg['d'])
        return out


def wal_trial(seed, rules=('wal', 'undo'), double=False):
    """随机跑一段：几个事务交错着搬木头，随机写回脏页、偶尔做检查点，随机一刻断电，再恢复。
    返回恢复后的结果是否等于“只算已提交的事务”的结果。"""
    rng = random.Random(seed)
    db = WalDB(rules=rules)
    truth = db.state()
    keys = sorted(truth)
    owner, live, nxt = {}, {}, 1
    steps = rng.randint(5, 80)
    for _ in range(steps):
        r = rng.random()
        if r < 0.25 or not live:
            t, nxt = nxt, nxt + 1
            live[t] = {}
            db.begin(t)
        elif r < 0.75:
            t = rng.choice(sorted(live))
            free = [k for k in keys if owner.get(k, t) == t]
            if len(free) >= 2:
                a, b = rng.sample(free, 2)
                cur = db.state()
                k = rng.randint(1, 3)
                for x, v in ((a, cur[a] - k), (b, cur[b] + k)):
                    owner[x] = t
                    live[t][x] = v
                    db.update(t, x, v)
        elif r < 0.85:
            t = rng.choice(sorted(live))
            db.commit(t)
            truth.update(live.pop(t))
            for x in [x for x, u in owner.items() if u == t]:
                del owner[x]
        elif r < 0.97:
            db.flush_page(rng.randrange(4))
        else:
            db.checkpoint()
    db.crash()
    if double:
        db.recover(crash_at=rng.randint(1, 3))
        db.crash()
    db.recover()
    return db.state() == truth


def demo24():
    db = WalDB()
    db.begin(1); db.update(1, 'k0', 15); db.update(1, 'k5', 25); db.commit(1)
    db.begin(2); db.update(2, 'k1', 99)
    db.flush_page(0)
    db.begin(3); db.update(3, 'k6', 1)
    print('一段小故事：T1 把 k0 的 5 块搬到 k5 并提交；T2 把 k1 改成 99 没提交，第 0 页被写回了磁盘；T3 改了 k6，日志还在内存里')
    print('  磁盘上的日志：')
    for r in db.log_disk:
        print('    %2d  T%d %-6s %s' % (r['lsn'], r['t'], r['type'], ('%s: %s → %s' % (r['k'], r['old'], r['new'])) if r['type'] == 'upd' else ''))
    db.crash()
    print('  断电！磁盘上：k0 = %d, k1 = %d, k5 = %d, k6 = %d（k5 的新值还没写回，k1 的脏值已经写回了）' %
          tuple(db.disk[db.page_of[k]]['d'][k] for k in ('k0', 'k1', 'k5', 'k6')))
    st = db.recover()
    s = db.state()
    print('  恢复：重做 %d 条、跳过 %d 条（页上的号已经够新），撤销 %d 条' % (st['重做'], st['跳过'], st['撤销']))
    print('  恢复以后：k0 = %d, k1 = %d, k5 = %d, k6 = %d ← T1 的留下，T2 的撤掉，T3 根本没发生' % (s['k0'], s['k1'], s['k5'], s['k6']))
    print('  恢复时新写的日志：', ', '.join('%d T%d %s' % (r['lsn'], r['t'], r['type'] + (' %s ← %s' % (r['k'], r['new']) if r['type'] == 'clr' else '')) for r in db.log_disk if r['type'] in ('clr', 'end')))

    print('\n随机断电一千次，每次恢复完和“只算已提交的事务”对答案：')
    for rules, double, label in [(('wal', 'undo'), False, '两条规矩都守'),
                                 (('wal', 'undo'), True, '两条都守，而且恢复到一半又断一次电'),
                                 (('undo',), False, '不守“先写日志”（页先落盘、日志还在内存）'),
                                 (('wal',), False, '恢复时只重做、不撤销')]:
        ok = sum(wal_trial(s, rules, double) for s in range(1000))
        print('  ' + cpad(label, 44) + '对 %4d 次，错 %4d 次' % (ok, 1000 - ok))


def demo():
    demo24()
