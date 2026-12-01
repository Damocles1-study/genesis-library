# 第 12 步新写的代码
# ---------- 第 12 步 · 距离向量：只听邻居的 ----------
# 从这一步起，路由协议只看“谁和谁相连”，不再一个字节一个字节地模拟。时间单位换成秒。
INF = 16                                  # RIP 里 16 就是“到不了”


class Rip:
    def __init__(self, name):
        self.name, self.nbrs, self.table = name, set(), {name: (0, name)}

    def vector_for(self, nbr, poison):
        """发给邻居 nbr 的那份距离表；毒性逆转：从 nbr 那儿学来的路，告诉它“我到不了”"""
        return {d: (INF if poison and nh == nbr and d != self.name else c) for d, (c, nh) in self.table.items()}

    def hear(self, nbr, vec):
        changed = False
        for d, c in vec.items():
            new = min(INF, c + 1)
            cur = self.table.get(d)
            if cur is None or cur[1] == nbr or new < cur[0]:
                if cur != (new, nbr):
                    self.table[d] = (new, nbr)
                    changed = True
        return changed


def rip_net(edges):
    rs = {}
    for x, y in edges:
        rs.setdefault(x, Rip(x)).nbrs.add(y)
        rs.setdefault(y, Rip(y)).nbrs.add(x)
    return rs


def rip_run(rs, until, poison=False, period=30.0, fail=None, watch=None):
    """每台路由器每 30 秒把自己的表发给所有邻居。fail = (时刻, x, y)：那时 x—y 断了"""
    SIM.__init__()
    rnd = random.Random(12)
    hist = []

    def tick(r):
        for n in list(r.nbrs):
            SIM.after(0.01, deliver, rs[n], r.name, r.vector_for(n, poison))
        SIM.after(period + rnd.uniform(-1, 1), tick, r)

    def deliver(r, frm, vec):
        if frm in r.nbrs and r.hear(frm, vec) and watch:
            hist.append((SIM.now, watch[0] == r.name and r.table.get(watch[1])))

    def cut(x, y):
        for a, b in ((x, y), (y, x)):
            rs[a].nbrs.discard(b)
            for d, (c, nh) in list(rs[a].table.items()):
                if nh == b:
                    rs[a].table[d] = (INF, b)
    for r in rs.values():
        SIM.at(rnd.uniform(0, 2), tick, r)
    if fail:
        SIM.at(fail[0], cut, fail[1], fail[2])
    SIM.run(until)
    return hist


def demo():
    edges = [('A', 'B'), ('B', 'C'), ('C', 'D'), ('A', 'E'), ('E', 'D'), ('B', 'E')]
    rs = rip_net(edges)
    rip_run(rs, 200)
    print('五台路由器跑 200 秒以后，A 的路由表：' + '  '.join(f'{d}:{c} 跳经 {nh}' for d, (c, nh) in sorted(rs['A'].table.items())))
    for poison in (False, True):
        rs = rip_net([('A', 'B'), ('B', 'C')])
        hist = rip_run(rs, 900, poison=poison, fail=(100, 'B', 'C'), watch=('A', 'C'))
        seq = [f'{t:.0f}s:{v[0]}' for t, v in hist if v and t > 100]
        print(f'A—B—C 一条线，第 100 秒 B—C 断了。{"毒性逆转" if poison else "不加任何办法"}：A 到 C 的距离 ' + ' → '.join(seq[:16]))
