# 第 23 步新写的代码
# 第 23 步：多版本。改一行不覆盖旧的，而是加一个新版本；每个事务按自己开始那一刻的“快照”去读。
import shutil, tempfile


class MV:
    """一个多版本的小仓库。versions[键] = [(值, 提交时刻 或 None, 谁写的), ...]，从旧到新。
    四种隔离级别：RU 读未提交、RC 读已提交、SI 快照（很多数据库把它叫“可重复读”）、SER 可串行化。
    SER 用的是“提交时检查我读过的东西有没有被别人先改了”的乐观做法（本书的简化版）。"""

    def __init__(self, start):
        self.clock = 0
        self.versions = {k: [(v, 0, 0)] for k, v in start.items()}
        self.active = {}

    def begin(self, level):
        self.clock += 1
        t = {'id': self.clock, 'start': self.clock, 'level': level, 'writes': {}, 'reads': set(), 'scans': [], 'ok': True}
        self.active[t['id']] = t
        return t

    def visible(self, t, ver):
        v, cts, who = ver
        if who == t['id']:
            return True
        if t['level'] == 'RU':
            return True                       # 连别人没提交的也看得见
        if cts is None:
            return False
        if t['level'] == 'RC':
            return True                       # 看见所有已经提交的
        return cts <= t['start']              # SI、SER：只看开始以前提交的

    def read(self, t, k):
        t['reads'].add(k)
        for ver in reversed(self.versions.get(k, [])):
            if self.visible(t, ver):
                return ver[0]
        return None

    def scan(self, t, pred):
        keys = sorted(k for k in self.versions if self.read(t, k) is not None and pred(k, self.read(t, k)))
        t['scans'].append(pred)
        return keys

    def write(self, t, k, v):
        vs = self.versions.setdefault(k, [])
        vs[:] = [x for x in vs if not (x[2] == t['id'] and x[1] is None)]
        vs.append((v, None, t['id']))       # 没提交的新版本（RU 的人看得见）
        t['writes'][k] = v

    def newer(self, t, k):
        return any(c is not None and c > t['start'] and w != t['id'] for v, c, w in self.versions.get(k, []))

    def commit(self, t):
        self.clock += 1
        bad = None
        if t['level'] in ('SI', 'SER'):
            bad = next((k for k in t['writes'] if self.newer(t, k)), None)   # 先提交的赢
            if bad:
                bad = '“%s”已经被别人先改了' % bad
        if t['level'] == 'SER' and not bad:
            k = next((k for k in sorted(t['reads']) if self.newer(t, k)), None)
            if k:
                bad = '读过的“%s”被别人改了' % k
            for pred in t['scans']:
                for key, vs in self.versions.items():
                    if not bad and any(c is not None and c > t['start'] and w != t['id'] and v is not None and pred(key, v) for v, c, w in vs):
                        bad = '查过的范围里多了“%s”' % key
        if bad:
            self.abort(t)
            return bad
        for k, vs in self.versions.items():
            vs[:] = [(v, self.clock if (w == t['id'] and c is None) else c, w) for v, c, w in vs]
        del self.active[t['id']]
        return None

    def abort(self, t):
        for vs in self.versions.values():
            vs[:] = [x for x in vs if not (x[2] == t['id'] and x[1] is None)]
        t['ok'] = False
        self.active.pop(t['id'], None)

    def vacuum(self):
        """比所有还在跑的事务都老、又被更新的版本盖住了的旧版本，可以扔掉"""
        oldest = min([t['start'] for t in self.active.values()], default=self.clock)
        gone = 0
        for vs in self.versions.values():
            keep = []
            for i, ver in enumerate(vs):
                later = [x for x in vs[i + 1:] if x[1] is not None and x[1] <= oldest]
                if later and ver[1] is not None:
                    gone += 1
                else:
                    keep.append(ver)
            vs[:] = keep
        return gone


def anomaly_runs():
    """五种异常，每种是一段写好的两个事务交错的剧本。返回 True 表示这种异常真的发生了。"""
    def dirty(L):
        db = MV({'小格木头': 12})
        a, b = db.begin(L), db.begin(L)
        db.write(a, '小格木头', 100)
        seen = db.read(b, '小格木头')
        db.abort(a)
        return seen == 100                    # 读到了一个后来被撤销的值

    def nonrepeat(L):
        db = MV({'小格木头': 12})
        a, b = db.begin(L), db.begin(L)
        first = db.read(a, '小格木头')
        db.write(b, '小格木头', 7)
        db.commit(b)
        return db.read(a, '小格木头') != first

    def phantom(L):
        db = MV({'第1局': 12, '第2局': 7})
        a, b = db.begin(L), db.begin(L)
        n1 = len(db.scan(a, lambda k, v: v >= 5))
        db.write(b, '第3局', 30)
        db.commit(b)
        return len(db.scan(a, lambda k, v: v >= 5)) != n1

    def lost(L):
        db = MV({'豆子木头': 30})
        a, b = db.begin(L), db.begin(L)
        x, y = db.read(a, '豆子木头'), db.read(b, '豆子木头')
        db.write(a, '豆子木头', x + 5)
        db.write(b, '豆子木头', y - 3)
        ra, rb = db.commit(a), db.commit(b)
        c = db.begin('RC')
        return db.read(c, '豆子木头') not in (32,) and ra is None and rb is None

    def skew(L):
        # 规矩：夜里至少一个人守夜。小格和豆子都在守，各自看到“另一个人还在”，各自请了假
        db = MV({'小格守夜': 1, '豆子守夜': 1})
        a, b = db.begin(L), db.begin(L)
        if db.read(a, '小格守夜') + db.read(a, '豆子守夜') >= 2:
            db.write(a, '小格守夜', 0)
        if db.read(b, '小格守夜') + db.read(b, '豆子守夜') >= 2:
            db.write(b, '豆子守夜', 0)
        db.commit(a)
        db.commit(b)
        c = db.begin('RC')
        return db.read(c, '小格守夜') + db.read(c, '豆子守夜') == 0
    return [('脏读', dirty), ('不可重复读', nonrepeat), ('幻读', phantom), ('丢失更新', lost), ('写偏斜', skew)]


def demo23():
    db = MV({'小格木头': 12})
    t1 = db.begin('SI')
    t2 = db.begin('SI')
    db.write(t2, '小格木头', 7)
    db.commit(t2)
    t3 = db.begin('SI')
    print('小格的木头：T1 开始以后，T2 把 12 改成 7 并提交了，然后 T3 开始')
    print('  仓库里存着两个版本：', [(v, '第 %s 刻提交' % c) for v, c, w in db.versions['小格木头']])
    print('  T1 读到 %d（它的快照里还是旧的），T3 读到 %d' % (db.read(t1, '小格木头'), db.read(t3, '小格木头')))
    db.commit(t1)
    db.commit(t3)
    print('  两个人都读完了，旧版本没人要了：清理掉 %d 个，剩下 %s' % (db.vacuum(), [v for v, c, w in db.versions['小格木头']]))

    print('\n五种异常 × 四种隔离级别（✗ 表示这种异常真的发生了）：')
    LV = [('RU', '读未提交'), ('RC', '读已提交'), ('SI', '快照'), ('SER', '可串行化')]
    print('  ' + cpad('', 12) + ''.join(cpad(n, 10) for k, n in LV))
    for name, f in anomaly_runs():
        print('  ' + cpad(name, 12) + ''.join(cpad('✗' if f(k) else '✓', 10) for k, n in LV))
    print('  ← 快照挡住了前四种（丢失更新是因为后提交的那个被撤销了），挡不住写偏斜：两个人改的是不同的行')
    print('  ← 读未提交那一格的写偏斜没发生，是碰巧：T2 读到了 T1 还没提交的“小格不守了”，就没请假')

    db = MV({'小格守夜': 1, '豆子守夜': 1})
    a, b = db.begin('SER'), db.begin('SER')
    db.read(a, '小格守夜'); db.read(a, '豆子守夜'); db.write(a, '小格守夜', 0)
    db.read(b, '小格守夜'); db.read(b, '豆子守夜'); db.write(b, '豆子守夜', 0)
    print('  可串行化下的写偏斜：T1 提交 →', db.commit(a) or '成功', '；T2 提交 →', db.commit(b) or '成功', '（T2 被撤销，要重来）')

    print('\n真的 SQLite：打开 WAL 模式，一个连接在读，另一个连接改了并提交')
    d = tempfile.mkdtemp()
    path = os.path.join(d, 'mv.db')
    w = sqlite3.connect(path, isolation_level=None)
    w.execute('PRAGMA journal_mode=WAL')
    w.execute('CREATE TABLE inv (who TEXT PRIMARY KEY, qty INT)')
    w.execute("INSERT INTO inv VALUES ('小格', 12)")
    r = sqlite3.connect(path, isolation_level=None)
    r.execute('BEGIN')
    print('  读的人第一次读：', r.execute("SELECT qty FROM inv WHERE who = '小格'").fetchone()[0])
    w.execute("UPDATE inv SET qty = 7 WHERE who = '小格'")
    print('  写的人改成 7 并提交了；读的人在同一个事务里再读：', r.execute("SELECT qty FROM inv WHERE who = '小格'").fetchone()[0], '← 还是快照里的')
    r.execute('COMMIT')
    print('  读的人结束事务以后再读：', r.execute("SELECT qty FROM inv WHERE who = '小格'").fetchone()[0])
    w2 = sqlite3.connect(path, isolation_level=None, timeout=0)
    w.execute('BEGIN IMMEDIATE')
    try:
        w2.execute('BEGIN IMMEDIATE')
    except sqlite3.OperationalError as e:
        print('  两个连接同时要写：', e, '← SQLite 同一时刻只让一个人写')
    w.execute('COMMIT')
    for c in (r, w, w2):
        c.close()
    shutil.rmtree(d)


def demo():
    demo23()
