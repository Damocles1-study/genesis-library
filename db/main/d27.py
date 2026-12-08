# 第 27 步新写的代码
# 第 27 步：方格岛的存档服务器。把前面的零件装成一台真的、能用网络连上来的数据库服务器。
import socket, socketserver, threading, json


class TableLocks:
    """按表加的严格两段锁（第 22 步的思路）。等太久就当作死锁，撤销这个事务。"""

    def __init__(self, wait=1.0):
        self.held, self.cv, self.wait = {}, threading.Condition(), wait

    def get(self, t, name, mode):
        with self.cv:
            end = time.time() + self.wait
            while True:
                h = self.held.setdefault(name, {})
                others = {u: m for u, m in h.items() if u != t}
                if h.get(t) == 'X' or (mode == 'S' and h.get(t) == 'S'):
                    return True
                if not others or (mode == 'S' and all(m == 'S' for m in others.values())):
                    h[t] = mode
                    return True
                left = end - time.time()
                if left <= 0:
                    return False
                self.cv.wait(left)

    def release(self, t):
        with self.cv:
            for h in self.held.values():
                h.pop(t, None)
            self.cv.notify_all()


class SaveServer:
    """存档服务器：
      执行 SQL 用第 5 步的 Database；
      隔离用按表的严格两段锁：读 S、写 X；外键要读的父表加 S，级联会碰的子表加 X；
      Database 本身不是给多线程写的，所以每条语句执行时再拿一把很短的“闩”（latch）；
      提交时把这个事务的全部 SQL 写成日志的一行，并且 fsync 落盘之后才回答“提交了”；
      启动时从开局数据出发，把日志重放一遍（这是“逻辑日志”：记的是 SQL，不是页）。"""

    def __init__(self, path):
        self.path = path
        self.db = island_db()
        self.locks = TableLocks()
        self.latch = threading.Lock()
        self.next_id = 1
        self.replayed = self.torn = 0
        if os.path.exists(path):
            for line in open(path, encoding='utf-8'):
                try:
                    rec = json.loads(line)
                except ValueError:
                    self.torn += 1              # 写到一半断电的那一行：没写完就不算提交
                    continue
                for sql in rec['sql']:
                    self.db.execute(sql)
                self.replayed += 1
                self.next_id = max(self.next_id, rec['txn'] + 1)
        self.log = open(path, 'a', encoding='utf-8')

    def tables_in(self, sql):
        words = re.findall(r'\b(?:FROM|JOIN|INTO|UPDATE)\s+(\w+)', sql, re.I)
        return [w for w in words if w in self.db.T]

    def lock_for(self, t, sql):
        kind = sql.split()[0].upper()
        target = self.tables_in(sql)[0] if kind in ('INSERT', 'UPDATE', 'DELETE') and self.tables_in(sql) else None
        need = []
        for name in self.tables_in(sql):
            need.append((name, 'X' if name == target else 'S'))
        if target:
            tb = self.db.T[target]
            need += [(other, 'S') for mine, other, theirs, act in tb.fks]
            need += [(x.name, 'X') for x, a, b, act in self.db.refs_to(tb)]
        for name, mode in need:
            if not self.locks.get(t, name, mode):
                return name
        return None

    def begin(self):
        with self.latch:
            t = self.next_id
            self.next_id += 1
        return {'id': t, 'sql': [], 'undo': {}}

    def run(self, tx, sql):
        """在事务 tx 里执行一条 SQL。返回要回给客户的文字。"""
        busy = self.lock_for(tx['id'], sql)
        if busy:
            self.rollback(tx)
            raise SQLError('等“%s”的锁太久了（可能死锁），这个事务撤销了，请重来' % busy)
        with self.latch:
            kind = sql.split()[0].upper()
            if kind in ('INSERT', 'UPDATE', 'DELETE'):
                for x in self.db.tables():
                    if self.locks.held.get(x.name, {}).get(tx['id']) == 'X' and x.name not in tx['undo']:
                        tx['undo'][x.name] = list(x.rows)     # 第一次改这张表：先把旧的留一份，撤销时用
            res = self.db.execute(sql)
            if kind in ('INSERT', 'UPDATE', 'DELETE'):
                tx['sql'].append(sql)
        return res

    def commit(self, tx):
        if tx['sql']:
            line = json.dumps({'txn': tx['id'], 'sql': tx['sql']}, ensure_ascii=False)
            with self.latch:
                self.log.write(line + '\n')
                self.log.flush()
                os.fsync(self.log.fileno())          # 落盘以后才算提交
        self.locks.release(tx['id'])
        return '提交了'

    def rollback(self, tx):
        with self.latch:
            for name, rows in tx['undo'].items():
                x = self.db.T[name]
                x.rows = rows
                x.keys = {tuple(r[i] for i in x.ki) for r in x.rows}
        tx['sql'], tx['undo'] = [], {}
        self.locks.release(tx['id'])
        return '撤销了'

    def reply(self, res):
        if isinstance(res, tuple):
            cols, rows = res
            return '\n'.join(['\t'.join(cols)] + ['\t'.join(str(v) for v in r) for r in rows])
        return str(res)

    def serve(self, port=0):
        me = self

        class H(socketserver.StreamRequestHandler):
            def handle(self):
                tx = None
                self.wfile.write('岛库存档服务器。一行一句 SQL；BEGIN / COMMIT / ROLLBACK 管事务；QUIT 退出\n.\n'.encode('utf-8'))
                for raw in self.rfile:
                    sql = raw.decode('utf-8').strip().rstrip(';')
                    if not sql:
                        continue
                    word = sql.split()[0].upper()
                    try:
                        if word == 'QUIT':
                            break
                        if word == 'BEGIN':
                            tx = me.begin()
                            out = '开始了（事务 %d）' % tx['id']
                        elif word in ('COMMIT', 'ROLLBACK'):
                            out = (me.commit if word == 'COMMIT' else me.rollback)(tx) if tx else '没有在进行的事务'
                            tx = None
                        elif tx:
                            out = me.reply(me.run(tx, sql))
                        else:
                            one = me.begin()                  # 不在事务里：一句就是一个事务
                            try:
                                out = me.reply(me.run(one, sql))
                                me.commit(one)
                            except SQLError:
                                me.rollback(one)
                                raise
                    except SQLError as e:
                        out = '错误：' + str(e)
                        if tx and '撤销了' in str(e):
                            tx = None
                    self.wfile.write((out + '\n.\n').encode('utf-8'))
                if tx:
                    me.rollback(tx)                          # 客户断开了，没提交的不算

        socketserver.ThreadingTCPServer.allow_reuse_address = True
        self.srv = socketserver.ThreadingTCPServer(('127.0.0.1', port), H)
        self.srv.daemon_threads = True
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        return self.srv.server_address[1]

    def stop(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.log.close()


class Client:
    def __init__(self, port):
        self.s = socket.create_connection(('127.0.0.1', port))
        self.f = self.s.makefile('rwb')
        self.read()

    def read(self):
        lines = []
        for raw in self.f:
            line = raw.decode('utf-8').rstrip('\n')
            if line == '.':
                break
            lines.append(line)
        return '\n'.join(lines)

    def ask(self, sql):
        self.f.write((sql + '\n').encode('utf-8'))
        self.f.flush()
        return self.read()

    def close(self):
        try:
            self.ask('QUIT')
        except OSError:
            pass
        self.s.close()


def wood(c):
    return int(c.ask('SELECT SUM(qty) FROM inv WHERE item = 1').split('\n')[1])


def demo27():
    path = os.path.join(DATA, 'save.log')
    if os.path.exists(path):
        os.remove(path)
    sv = SaveServer(path)
    port = sv.serve()
    print('存档服务器开在本机 127.0.0.1 上（端口号让系统随便给一个空的）')
    c = Client(port)
    print('  >', "INSERT INTO inv VALUES (3, 1, 10), (4, 1, 10)", '→', c.ask("INSERT INTO inv VALUES (3, 1, 10), (4, 1, 10)"))
    print('  > SELECT ...（每人几块木头）')
    print('   ', c.ask("SELECT p.name, v.qty FROM players p JOIN inv v ON p.id = v.player WHERE v.item = 1 ORDER BY p.id").replace('\n', '\n    '))
    total = wood(c)
    print('  木头一共 %d 块' % total)

    print('\n五个人同时连上来，各自随手给别人木头，每人做 30 次（每次一个事务：扣自己的、加别人的）')
    stats = {'提交': 0, '撤销': 0, '不够': 0}
    mu = threading.Lock()

    def player(me, seed):
        rng = random.Random(seed)
        cl = Client(port)
        for _ in range(30):
            to, k = rng.choice([p for p in range(1, 6) if p != me]), rng.randint(1, 4)
            cl.ask('BEGIN')
            r = cl.ask('UPDATE inv SET qty = qty - %d WHERE player = %d AND item = 1 AND qty > %d' % (k, me, k))
            if r.startswith('错误'):
                with mu:
                    stats['撤销'] += 1
                continue
            if r.startswith('UPDATE 0'):
                cl.ask('ROLLBACK')
                with mu:
                    stats['不够'] += 1
                continue
            r = cl.ask('UPDATE inv SET qty = qty + %d WHERE player = %d AND item = 1' % (k, to))
            if r.startswith('错误'):
                with mu:
                    stats['撤销'] += 1
                continue
            cl.ask('COMMIT')
            with mu:
                stats['提交'] += 1
        cl.close()
    ths = [threading.Thread(target=player, args=(p, 270 + p)) for p in range(1, 6)]
    for th in ths:
        th.start()
    for th in ths:
        th.join()
    print('  提交 %d 次，木头不够自己撤销 %d 次，因为锁等太久被撤销 %d 次（谁先谁后每次运行都不一样，这几个数会变）' % (stats['提交'], stats['不够'], stats['撤销']))
    print('  木头一共 %d 块（应该还是 %d）' % (wood(c), total))

    print('\n两个人都先读、再想改同一张表：都拿着共享锁想升级成排他锁，互相等')
    a, b = Client(port), Client(port)
    a.ask('BEGIN'); b.ask('BEGIN')
    a.ask('SELECT qty FROM inv WHERE player = 1 AND item = 1')
    b.ask('SELECT qty FROM inv WHERE player = 2 AND item = 1')
    t0 = time.time()
    print('  甲改 →', a.ask('UPDATE inv SET qty = qty + 1 WHERE player = 1 AND item = 1'), '（等了 %.1f 秒）' % (time.time() - t0))
    print('  乙改 →', b.ask('UPDATE inv SET qty = qty + 1 WHERE player = 2 AND item = 1'), '→', b.ask('COMMIT'))
    a.close(); b.close()

    print('\n断电试验：甲开了一个事务、把小格的木头改成 999 还没提交；日志最后一行也只写了一半')
    before = c.ask("SELECT player, qty FROM inv WHERE item = 1 ORDER BY player")
    a = Client(port)
    a.ask('BEGIN')
    a.ask('UPDATE inv SET qty = 999 WHERE player = 1 AND item = 1')
    sv.stop()                                        # 服务器“断电”：内存里的东西全没了
    with open(path, 'a', encoding='utf-8') as f:
        f.write('{"txn": 99999, "sql": ["UPDATE inv SET qty = 1 WH')
    sv2 = SaveServer(path)
    port2 = sv2.serve()
    c2 = Client(port2)
    after = c2.ask("SELECT player, qty FROM inv WHERE item = 1 ORDER BY player")
    print('  重启：重放了 %d 个已提交的事务，扔掉 %d 行没写完的日志' % (sv2.replayed, sv2.torn))
    print('  重启后每人的木头和断电前最后一次提交的：', '一样' if after == before else '不一样', '（那个没提交的 999 没了）')
    print('  木头一共 %d 块（刚才乙单独加了 1 块）；小格的木头：%s' % (wood(c2), after.split('\n')[1].split('\t')[1]))

    con = sqlite_db(island_db().T)
    for line in open(path, encoding='utf-8'):
        try:
            for sql in json.loads(line)['sql']:
                con.execute(sql)
        except ValueError:
            pass
    lite = '\n'.join(['player\tqty'] + ['%d\t%d' % r for r in con.execute('SELECT player, qty FROM inv WHERE item = 1 ORDER BY player')])
    print('  把同一份日志交给 SQLite 重放，结果和岛库：', '一样' if lite == after else '不一样')
    c2.close()
    sv2.stop()
    try:
        ans = input('\n要不要开一台真的存档服务器（端口 5433），在别的终端里用 nc 127.0.0.1 5433 连上来玩？(y/n) ')
    except EOFError:
        ans = 'n'
    if ans.strip().lower().startswith('y'):
        sv3 = SaveServer(path)
        sv3.serve(5433)
        print('开好了。在另一个终端里输入：nc 127.0.0.1 5433，然后打 SQL，比如 SELECT * FROM players；按 Ctrl+C 关掉服务器')
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            sv3.stop()
    else:
        print('好的，不开。日志留在 %s，下次启动会从它恢复。' % path)


def demo():
    demo27()
