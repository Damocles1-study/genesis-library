# 第 14 步新写的代码
# ---------- 第 14 步 · 自治系统之间：路径向量和规矩 ----------
# 互联网是几万个“自治系统”（AS）连成的。AS 之间不只看远近，更看生意：
# 客户付钱给提供者；对等的两家互不收钱。路由先挑客户给的，再挑对等的，最后才走提供者。
CUSTOMER, PEER, PROVIDER = 3, 2, 1


class AS:
    def __init__(self, n):
        self.n, self.rel, self.best, self.rpki = n, {}, {}, False

    def pick(self, cands):
        """先比关系（客户 > 对等 > 提供者），再比路径长短，最后比邻居的号码"""
        return max(cands, key=lambda r: (self.rel[r[0]] if r[0] in self.rel else 9, -len(r[1]), -r[0]))


def bgp_run(ases, announces, roa=None):
    """announces = [(AS 号, 前缀)]。roa：前缀 → 合法的起源 AS（开了 RPKI 的 AS 会丢掉起源不对的）"""
    for a in ases.values():
        a.best, a.heard = {}, {}
    q = deque()
    for n, pfx in announces:
        a = ases[n]
        a.best[pfx] = (n, (n,))
        q.append((n, pfx))
    rejected = 0
    while q:
        n, pfx = q.popleft()
        a = ases[n]
        frm, path = a.best[pfx]
        learned = CUSTOMER if frm == n else a.rel[frm]
        for m, r in a.rel.items():
            if learned != CUSTOMER and r != CUSTOMER:
                continue                              # 从对等或提供者学来的，只告诉自己的客户
            b = ases[m]
            if m in path:
                rejected += 1                         # 路径里已经有自己：成环了，不要
                continue
            if b.rpki and roa and pfx in roa and path[-1] != roa[pfx]:
                continue
            b.heard.setdefault(pfx, {})[n] = (n, (m,) + path)
            new = b.pick(list(b.heard[pfx].values()) + ([b.best[pfx]] if b.best.get(pfx, (None,))[0] == m else []))
            if b.best.get(pfx) != new:
                b.best[pfx] = new
                q.append((m, pfx))
    return rejected


def as_net():
    ases = {n: AS(n) for n in (100, 200, 300, 400, 500, 600, 666)}

    def prov(p, c):
        ases[p].rel[c] = CUSTOMER
        ases[c].rel[p] = PROVIDER

    def peer(x, y):
        ases[x].rel[y] = PEER
        ases[y].rel[x] = PEER
    peer(200, 300)
    prov(200, 400)
    prov(300, 500)
    prov(400, 100)
    prov(500, 600)
    prov(500, 666)
    prov(400, 600)
    return ases


def route_for(a, ip):
    """数据走哪条路：所有能匹配的前缀里挑最长的"""
    best = None
    for pfx, r in a.best.items():
        net, l = pfx.split('/')
        if in_net(ip, net, int(l)) and (best is None or int(l) > best[0]):
            best = (int(l), r)
    return best and best[1][1]


def demo():
    ases = as_net()
    rej = bgp_run(ases, [(100, '198.51.100.0/22')])
    print('AS100 宣告 198.51.100.0/22，各家选的路（AS 路径，从自己到起源）：')
    for n in (200, 300, 400, 500, 600, 666):
        print(f'  AS{n}：' + ' → '.join(map(str, ases[n].best['198.51.100.0/22'][1])))
    print('因为路径里已经有自己而拒收的通告：', rej, '次')
    ases = as_net()
    bgp_run(ases, [(100, '198.51.100.0/22'), (666, '198.51.100.0/24')])
    hit = [n for n in (200, 300, 400, 500, 600) if route_for(ases[n], '198.51.100.9')[-1] == 666]
    print('AS666 冒充宣告更具体的 198.51.100.0/24：去 198.51.100.9 的流量被它劫走的 AS：', hit)
    for checkers in ((300,), (300, 500)):
        ases = as_net()
        for n in checkers:
            ases[n].rpki = True
        bgp_run(ases, [(100, '198.51.100.0/22'), (666, '198.51.100.0/24')], roa={'198.51.100.0/24': 100})
        hit = [n for n in (200, 300, 400, 500, 600) if route_for(ases[n], '198.51.100.9')[-1] == 666]
        print('只有 ' + '、'.join(f'AS{n}' for n in checkers) + ' 开了 RPKI（只认 AS100 是起源），还被劫走的：', hit)
