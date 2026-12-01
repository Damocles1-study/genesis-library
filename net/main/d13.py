# 第 13 步新写的代码
# ---------- 第 13 步 · 链路状态：每人一张全图 ----------
class Ospf:
    def __init__(self, name):
        self.name, self.links, self.lsdb, self.seq = name, {}, {}, 0
        self.table, self.dirty, self.sent = {}, False, 0

    def lsa(self):
        self.seq += 1
        return (self.name, self.seq, dict(self.links))

    def spf(self):
        """迪杰斯特拉：以自己为起点，算出到每台路由器的最短距离和第一跳（《链与树》第十八章）"""
        dist, first, done = {self.name: 0}, {self.name: None}, set()
        heap = [(0, self.name)]
        while heap:
            d, u = heapq.heappop(heap)
            if u in done:
                continue
            done.add(u)
            for v, c in self.lsdb.get(u, (0, {}))[1].items():
                if u not in self.lsdb.get(v, (0, {}))[1]:
                    continue                          # 两边都说相连，才算这条线是通的
                if d + c < dist.get(v, 1e18):
                    dist[v] = d + c
                    first[v] = v if u == self.name else first[u]
                    heapq.heappush(heap, (d + c, v))
        self.table = {v: (dist[v], first[v]) for v in dist if v != self.name}


def ospf_net(edges):
    rs = {}
    for x, y, c in edges:
        rs.setdefault(x, Ospf(x)).links[y] = c
        rs.setdefault(y, Ospf(y)).links[x] = c
    return rs


def ospf_run(rs, events=(), hop=0.005, spf_delay=0.05):
    """每台路由器把自己的“链路状态通告”泛洪给所有人；谁的表变了，过 50 毫秒重算一次最短路"""
    SIM.__init__()
    stamp = {}

    def flood(r, msg, frm):
        name, seq, links = msg
        if r.lsdb.get(name, (0,))[0] >= seq:
            return                                    # 旧的或者见过的：不转
        r.lsdb[name] = (seq, links)
        for n in r.links:
            if n != frm:
                r.sent += 1
                SIM.after(hop, flood, rs[n], msg, r.name)
        if not r.dirty:
            r.dirty = True
            SIM.after(spf_delay, recompute, r)

    def recompute(r):
        r.dirty = False
        old = dict(r.table)
        r.spf()
        if r.table != old:
            stamp[r.name] = SIM.now

    def originate(r):
        flood(r, r.lsa(), None)

    def cut(x, y):
        rs[x].links.pop(y, None)
        rs[y].links.pop(x, None)
        originate(rs[x])
        originate(rs[y])
    for r in rs.values():
        SIM.at(0, originate, r)
    for t, x, y in events:
        SIM.at(t, cut, x, y)
    SIM.run()
    return stamp


def demo():
    edges = [('A', 'B', 2), ('B', 'C', 3), ('C', 'D', 1), ('A', 'E', 6), ('E', 'D', 2), ('B', 'E', 1), ('E', 'F', 4), ('D', 'F', 5)]
    rs = ospf_net(edges)
    ospf_run(rs)
    show = lambda: '  '.join(f'{d}:{c} 经 {nh}' for d, (c, nh) in sorted(rs['A'].table.items()))
    print('开始时 A 的表：' + show())
    print('一共发了', sum(r.sent for r in rs.values()), '份通告')
    rs = ospf_net(edges)
    stamp = ospf_run(rs, events=[(10, 'B', 'E')])
    print('第 10 秒 B—E 断了以后 A 的表：' + show())
    late = max(t for t in stamp.values())
    print(f'所有路由器在 {late - 10:.3f} 秒之内都改好了（RIP 要好几个 30 秒）')
