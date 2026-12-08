# 第 22 步新写的代码
# 第 22 步：两段锁。读要共享锁（S），写要排他锁（X）；锁一直拿到提交（严格两段锁）。


class LockMgr:
    def __init__(self):
        self.held = {}     # 东西 → {事务: 'S' 或 'X'}

    def ok(self, t, x, mode):
        h = self.held.get(x, {})
        others = {u: m for u, m in h.items() if u != t}
        return not others or (mode == 'S' and all(m == 'S' for m in others.values()))

    def get(self, t, x, mode):
        h = self.held.setdefault(x, {})
        if h.get(t) == 'X' or h.get(t) == mode:
            return True
        if self.ok(t, x, mode):
            h[t] = mode
            return True
        return False

    def holders(self, t, x, mode):
        return [u for u, m in self.held.get(x, {}).items() if u != t and (mode == 'X' or m == 'X')]

    def release(self, t):
        for h in self.held.values():
            h.pop(t, None)


def transfer_ops(a, b, k):
    """从 a 搬 k 块到 b：先读两边，再写两边"""
    return [('R', a, None), ('R', b, None), ('W', a, lambda L: L[a] - k), ('W', b, lambda L: L[b] + k)]


def run_2pl(txns, policy, start, rng):
    """txns: {事务号: 动作表}。policy: none 不加锁；detect 等待图找环；wait-die；wound-wait。
    每一拍随机挑一个还没做完的事务往前走一步。返回 (提交的调度, 结果, 统计)"""
    db = dict(start)
    lm = LockMgr()
    ts = {t: t for t in txns}                 # 时间戳：号小的老
    pc = {t: 0 for t in txns}
    local = {t: {} for t in txns}
    tries = {t: 0 for t in txns}              # 第几次尝试
    glog = []                                 # 按时间先后记下 (事务, 第几次, 动作)
    undo = {t: [] for t in txns}
    waiting, done = {}, set()
    st = {'拍数': 0, '等待': 0, '撤销重来': 0, '死锁': 0}   # 等待：被锁挡住的拍数

    def abort(t):
        for x, old in reversed(undo[t]):
            db[x] = old
        lm.release(t)
        pc[t], local[t], undo[t] = 0, {}, []
        tries[t] += 1
        waiting.pop(t, None)
        st['撤销重来'] += 1

    while len(done) < len(txns):
        st['拍数'] += 1
        if st['拍数'] > 100000:
            raise RuntimeError('跑不完')
        live = [t for t in sorted(txns) if t not in done]
        t = rng.choice(live)
        if pc[t] == len(txns[t]):
            glog.append((t, tries[t], (t, 'C', None)))
            lm.release(t)
            done.add(t)
            continue
        a, x, f = txns[t][pc[t]]
        mode = 'S' if a == 'R' and policy != 'detect-x' else 'X'   # detect-x：读的时候就拿排他锁（像 SELECT ... FOR UPDATE）
        if policy != 'none' and not lm.get(t, x, mode):
            hs = lm.holders(t, x, mode)
            st['等待'] += 1
            if policy == 'wait-die' and any(ts[t] > ts[u] for u in hs):
                abort(t)                       # 年轻的不等，自己死
                continue
            if policy == 'wound-wait' and any(ts[t] < ts[u] for u in hs):
                for u in hs:
                    if ts[t] < ts[u]:
                        abort(u)               # 老的把年轻的“刺伤”
                if not lm.get(t, x, mode):
                    waiting[t] = hs
                    continue
            else:
                waiting[t] = hs
                if policy.startswith('detect'):
                    E = {(u, v) for u, vs in waiting.items() for v in vs}
                    c = find_cycle(sorted({u for e in E for u in e}), E)
                    if c:
                        st['死锁'] += 1
                        abort(max(c, key=lambda u: ts[u]))   # 撤销环里最年轻的
                continue
        waiting.pop(t, None)
        if a == 'R':
            local[t][x] = db[x]
        else:
            undo[t].append((x, db[x]))
            db[x] = f(local[t])
        glog.append((t, tries[t], (t, a, x)))
        pc[t] += 1
    sched_out = [op for t, k, op in glog if k == tries[t]]   # 撤销掉的那几次尝试不算
    return sched_out, db, st


def compat_table():
    """多粒度锁的相容表：IS IX S SIX X"""
    M = ['IS', 'IX', 'S', 'SIX', 'X']
    # 两种锁相容：一个想往下读/写，另一个不能在这一层上挡着它
    ok = {('IS', 'IS'), ('IS', 'IX'), ('IS', 'S'), ('IS', 'SIX'), ('IX', 'IS'), ('IX', 'IX'),
          ('S', 'IS'), ('S', 'S'), ('SIX', 'IS')}
    return M, ok


def demo22():
    print('先看最经典的死锁：T1 从 A 搬到 B，T2 从 B 搬到 A，两个都先读两边')
    s = sched('R1(A) R2(B) R1(B) R2(A)')
    lm = LockMgr()
    for t, a, x in s:
        lm.get(t, x, 'S')
    print('  两个都拿到了 A、B 的共享锁：', {x: dict(h) for x, h in sorted(lm.held.items())})
    print('  T1 要写 A：', '拿到' if lm.get(1, 'A', 'X') else '等 T%d' % lm.holders(1, 'A', 'X')[0],
          '；T2 要写 B：', '拿到' if lm.get(2, 'B', 'X') else '等 T%d' % lm.holders(2, 'B', 'X')[0], '→ 互相等，死锁')

    names = ['小格', '豆子', '舅舅', '阿木', '米粒']
    start = {n: 20 for n in names}
    print('\n五个人每人 20 块木头。随机造 300 批，每批 4 个转账事务，随机交错着做：')
    print('  ' + cpad('办法', 18) + ''.join(cpad(h, 10, True) for h in ('木头少了', '不可串行', '挡住几拍', '撤销重来', '死锁', '平均拍数')))
    for policy in ['none', 'detect', 'detect-x', 'wait-die', 'wound-wait']:
        rng = random.Random(22)
        lost = notcs = 0
        tot = {'拍数': 0, '等待': 0, '撤销重来': 0, '死锁': 0}
        for batch in range(300):
            txns = {}
            for t in range(1, 5):
                a, b = rng.sample(names, 2)
                txns[t] = transfer_ops(a, b, rng.randint(1, 5))
            s, db, st = run_2pl(txns, policy, start, random.Random(batch))
            lost += sum(db.values()) != 100
            notcs += not conflict_serializable(s)[0]
            for k in tot:
                tot[k] += st[k]
        label = {'none': '不加锁', 'detect': '两段锁+找环', 'detect-x': '读就拿排他锁+找环', 'wait-die': '等待-死亡', 'wound-wait': '受伤-等待'}[policy]
        print('  ' + cpad(label, 18) + '%10d%10d%10d%10d%10d%10.1f' % (lost, notcs, tot['等待'], tot['撤销重来'], tot['死锁'], tot['拍数'] / 300))
    print('  ← 不加锁时，有的批木头总数不再是 100（丢了更新）；加了锁以后 300 批全都冲突可串行化')
    print('  ← 先读后写的事务都拿着共享锁想升级，最容易互相卡住；读的时候直接拿排他锁，死锁少得多')

    print('\n多粒度锁的相容表（锁整张表之前，先在上一层挂个“意向”）：')
    M, ok = compat_table()
    print('       ' + ''.join('%5s' % m for m in M))
    for a in M:
        print('  %5s' % a + ''.join('%5s' % ('✓' if (a, b) in ok else '·') for b in M))


def demo():
    demo22()
