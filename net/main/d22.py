# 第 22 步新写的代码
# ---------- 第 22 步 · DNS：名字怎样变成地址 ----------
# 报文是真的 DNS 格式（二进制，跑在 UDP 53 号端口上），只是没有做名字压缩。
# 小镇里有：根服务器、管 .test 的顶级服务器、管 island.test 和 sky.test 的权威服务器、
# 一台本地服务器（替大家去问，还会记在缓存里），和几台想上网的小芯。
# 名字都用 .test 结尾：这是专门留给测试用、永远不会出现在真实互联网上的顶级域。
A, NS, CNAME, MX = 1, 2, 5, 15
TNAME = {A: 'A', NS: 'NS', CNAME: 'CNAME', MX: 'MX'}


def town(spec, delays=None):
    """按 (名字, IP) 造一个用交换机连起来的小镇；delays：名字 → 这台到交换机的单程时延（微秒）"""
    SIM.__init__()
    TRACE.clear()
    ms = {n: Machine(n, 40 + i, ip, 24) for i, (n, ip) in enumerate(spec)}
    sw = lan(*[m.if0 for m in ms.values()])
    for m, p in zip(ms.values(), sw.ports):
        p.delay = p.peer.delay = (delays or {}).get(m.name, 500)
        kern(m).trace = False
    return ms


def name_enc(name):
    """www.island.test. → 3 www 6 island 4 test 0（每一段前面写它有几个字节）"""
    out = b''
    for part in name.rstrip('.').split('.'):
        if part:
            out += bytes([len(part)]) + part.encode()
    return out + b'\0'


def name_dec(b, i):
    parts = []
    while b[i]:
        n = b[i]
        parts.append(b[i + 1:i + 1 + n].decode())
        i += 1 + n
    return '.'.join(parts) + '.', i + 1


def rr_enc(r):
    name, t, ttl, data = r
    if t == A:
        rd = ip_aton(data)
    elif t == MX:
        rd = data[0].to_bytes(2, 'big') + name_enc(data[1])
    else:
        rd = name_enc(data)
    return name_enc(name) + t.to_bytes(2, 'big') + b'\0\1' + ttl.to_bytes(4, 'big') + len(rd).to_bytes(2, 'big') + rd


def rr_dec(b, i):
    name, i = name_dec(b, i)
    t, ttl, n = int.from_bytes(b[i:i + 2], 'big'), int.from_bytes(b[i + 4:i + 8], 'big'), int.from_bytes(b[i + 8:i + 10], 'big')
    i += 10
    rd = b[i:i + n]
    if t == A:
        data = ip_ntoa(rd)
    elif t == MX:
        data = (int.from_bytes(rd[:2], 'big'), name_dec(rd, 2)[0])
    else:
        data = name_dec(rd, 0)[0]
    return (name, t, ttl, data), i + n


def dns_msg(ident, q, qtype, rd=1, qr=0, aa=0, rcode=0, an=(), ns=(), ar=()):
    """12 字节首部（标识、标志、四个计数）+ 问题 + 回答、权威、附加三节"""
    flags = qr << 15 | aa << 10 | rd << 8 | (qr and rd) << 7 | rcode
    h = b''.join(x.to_bytes(2, 'big') for x in (ident, flags, 1, len(an), len(ns), len(ar)))
    return h + name_enc(q) + qtype.to_bytes(2, 'big') + b'\0\1' + b''.join(rr_enc(r) for r in (*an, *ns, *ar))


def dns_parse(b):
    ident, flags, qd, nan, nns, nar = (int.from_bytes(b[i:i + 2], 'big') for i in range(0, 12, 2))
    q, i = name_dec(b, 12)
    qtype = int.from_bytes(b[i:i + 2], 'big')
    i += 4
    secs = []
    for n in (nan, nns, nar):
        rs = []
        for _ in range(n):
            r, i = rr_dec(b, i)
            rs.append(r)
        secs.append(rs)
    return {'id': ident, 'qr': flags >> 15, 'aa': flags >> 10 & 1, 'rd': flags >> 8 & 1, 'rcode': flags & 15,
            'q': q, 'qtype': qtype, 'an': secs[0], 'ns': secs[1], 'ar': secs[2]}


ZONES = {
    '.': [('test.', NS, 172800, 'ns.test.'), ('ns.test.', A, 172800, '10.0.0.2')],
    'test.': [('island.test.', NS, 86400, 'ns.island.test.'), ('ns.island.test.', A, 86400, '10.0.0.3'),
              ('sky.test.', NS, 86400, 'ns.sky.test.'), ('ns.sky.test.', A, 86400, '10.0.0.3')],
    'island.test.': [('www.island.test.', A, 300, '10.0.0.10'), ('game.island.test.', CNAME, 300, 'www.island.test.'),
                     ('island.test.', MX, 3600, (10, 'mail.island.test.')), ('mail.island.test.', A, 3600, '10.0.0.11')],
    'sky.test.': [('sky.test.', MX, 3600, (10, 'mail.sky.test.')), ('mail.sky.test.', A, 3600, '10.0.0.12')],
}
SERVES = {'10.0.0.1': ['.'], '10.0.0.2': ['test.'], '10.0.0.3': ['island.test.', 'sky.test.']}
DNSLOG = []
WHO = {'10.0.0.1': '根', '10.0.0.2': 'test 顶级', '10.0.0.3': '岛的权威'}


def dlog(s):
    DNSLOG.append(f'{SIM.now / 1000:8.2f} 毫秒  {s}')


def suffix(q, z):
    return z == '.' or q == z or q.endswith('.' + z)


def answer(zones, q, qtype):
    """权威服务器怎样回答：有就答；是别人管的就“转介”；是别名就给 CNAME；没有就说不存在"""
    zone = max((z for z in zones if suffix(q, z)), key=len, default=None)
    if zone is None:
        return {'rcode': 5}                                 # 不归我管：拒绝
    recs = ZONES[zone]
    deleg = [r for r in recs if r[1] == NS and r[0] != zone and suffix(q, r[0])]
    if deleg:                                               # 转介：去问它的下级，附上下级的地址（“胶水”）
        return {'ns': deleg, 'ar': [r for r in recs if r[1] == A and any(r[0] == d[3] for d in deleg)]}
    exact = [r for r in recs if r[0] == q and r[1] == qtype]
    if exact:
        extra = [r for r in recs if qtype == MX and r[1] == A and any(r[0] == m[3][1] for m in exact)]
        return {'aa': 1, 'an': exact, 'ar': extra}
    cn = [r for r in recs if r[0] == q and r[1] == CNAME]
    if cn:
        return {'aa': 1, 'an': cn + [r for r in recs if r[0] == cn[0][3] and r[1] == qtype]}
    if any(r[0] == q for r in recs):
        return {'aa': 1}                                    # 有这个名字，没有这种记录
    return {'aa': 1, 'rcode': 3}                            # 没有这个名字（NXDOMAIN）


def dns_server(ip):
    s = yield ('socket', 'udp')
    yield ('bind', s, 53)
    while True:
        data, addr = yield ('recvfrom', s)
        m = dns_parse(data)
        r = answer(SERVES[ip], m['q'], m['qtype'])
        yield ('sendto', s, dns_msg(m['id'], m['q'], m['qtype'], rd=m['rd'], qr=1, **r), addr)


def resolver(cache, stats):
    """本地服务器：对小芯们是“递归”的（替你问到底），对外面是“迭代”的（一级一级自己去问）"""
    s = yield ('socket', 'udp')
    yield ('bind', s, 53)
    up = yield ('socket', 'udp')
    ident = [100]

    def put(r):
        cache.setdefault((r[0], r[1]), {})[r[3]] = SIM.now + r[2] * 1e6

    def get(name, t):
        e = cache.get((name, t), {})
        live = [(name, t, int((exp - SIM.now) / 1e6), d) for d, exp in e.items() if exp > SIM.now]
        return live or None

    def ask(server, q, qtype):
        ident[0] += 1
        dlog(f'本地服务器 → {WHO[server]}（{server}）：{q} 的 {TNAME[qtype]} 记录是什么？')
        yield ('sendto', up, dns_msg(ident[0], q, qtype, rd=0), (server, 53))
        data, _ = yield ('recvfrom', up)
        stats['out'] += 1
        return dns_parse(data)

    def resolve(q, qtype):
        hit = get(q, qtype)
        if hit:
            dlog(f'本地服务器：缓存里就有 {q} 的 {TNAME[qtype]}（还能用 {hit[0][2]} 秒）')
            return hit, 0
        cn = get(q, CNAME)
        if cn:
            more, rc = yield from resolve(cn[0][3], qtype)
            return cn + (more if rc == 0 else []), rc
        server, z = '10.0.0.1', '.'                         # 从离这个名字最近的、知道地址的服务器问起
        labels = q.split('.')
        for k in range(len(labels) - 1):
            dom = '.'.join(labels[k:])
            ns = get(dom, NS)
            ip = ns and get(ns[0][3], A)
            if ip:
                server, z = ip[0][3], dom
                dlog(f'本地服务器：缓存里记着 {dom} 归 {ns[0][3]} 管，直接问它')
                break
        while True:
            r = yield from ask(server, q, qtype)
            for x in r['an'] + r['ns'] + r['ar']:
                put(x)
            if r['rcode'] == 3:
                dlog(f'{WHO[server]}：没有 {q} 这个名字')
                return [], 3
            if r['an']:
                got = [x for x in r['an'] if x[1] == qtype]
                if got or qtype == CNAME:
                    dlog(f'{WHO[server]}：' + '；'.join(f'{x[0]} {TNAME[x[1]]} {x[3] if x[1] != MX else x[3][1]}' for x in r['an']))
                    return r['an'], 0
                target = r['an'][-1][3]
                dlog(f'{WHO[server]}：{q} 是 {target} 的别名')
                more, rc = yield from resolve(target, qtype)
                return r['an'] + more, rc
            if r['ns']:
                nsname = r['ns'][0][3]
                glue = [x for x in r['ar'] if x[0] == nsname]
                prev, server = server, glue[0][3]
                dlog(f'{WHO[prev]}：{r["ns"][0][0]} 归 {nsname}（{server}）管，你去问它')
                continue
            return [], 0

    while True:
        data, addr = yield ('recvfrom', s)
        m = dns_parse(data)
        ans, rc = yield from resolve(m['q'], m['qtype'])
        yield ('sendto', s, dns_msg(m['id'], m['q'], m['qtype'], rd=1, qr=1, rcode=rc, an=ans), addr)


def lookup(name, qtype, out, server='10.0.0.4'):
    """小芯上的“存根解析器”：把问题交给本地服务器，等它问到底"""
    s = yield ('socket', 'udp')
    t0 = yield ('time',)
    yield ('sendto', s, dns_msg(7, name, qtype), (server, 53))
    data, _ = yield ('recvfrom', s)
    t1 = yield ('time',)
    out.append((name, qtype, dns_parse(data), t1 - t0))


def dns_town(more=(), delays=None):
    spec = [('根', '10.0.0.1'), ('test 顶级', '10.0.0.2'), ('岛的权威', '10.0.0.3'), ('本地服务器', '10.0.0.4')] + list(more)
    d = {'根': 15000, 'test 顶级': 10000, '岛的权威': 5000, '本地服务器': 500}
    d.update(delays or {})
    ms = town(spec, d)
    for n, ip in spec[:3]:
        spawn(ms[n], dns_server(ip))
    cache, stats = {}, {'out': 0}
    spawn(ms['本地服务器'], resolver(cache, stats))
    DNSLOG.clear()
    return ms, cache, stats


def show(r):
    name, qtype, m, t = r
    if m['rcode'] == 3:
        return f'{name} 的 {TNAME[qtype]}：没有这个名字（NXDOMAIN），用了 {t / 1000:.2f} 毫秒'
    rs = '；'.join(f'{x[0]} {TNAME[x[1]]} {x[3] if x[1] != MX else str(x[3][0]) + " " + x[3][1]}（TTL {x[2]}）' for x in m['an'])
    return f'{name} 的 {TNAME[qtype]}：{rs}，用了 {t / 1000:.2f} 毫秒'


def demo():
    q = dns_msg(7, 'www.island.test', A)
    print('一个 DNS 问题（' + str(len(q)) + ' 字节）：' + q.hex(' '))
    print('  前 12 字节是首部：标识 0007、标志 0100（RD=1，请替我问到底）、问题 1 个、回答 0 个……；后面是 3 www 6 island 4 test 0、类型 A、类别 IN')
    ms, cache, stats = dns_town([('小格', '10.0.0.5'), ('豆子', '10.0.0.6')])
    out = []
    plan = [(0, '小格', 'www.island.test.', A), (1e6, '豆子', 'www.island.test.', A), (2e6, '小格', 'game.island.test.', A),
            (3e6, '豆子', 'island.test.', MX), (4e6, '小格', 'nosuch.island.test.', A), (600e6, '豆子', 'www.island.test.', A)]
    marks = []
    for t, who, name, qt in plan:
        SIM.at(t, lambda w=who, n=name, qt=qt: (marks.append((len(DNSLOG), stats['out'])), spawn(ms[w], lookup(n, qt, out))))
    SIM.run()
    marks.append((len(DNSLOG), stats['out']))
    for k, (t, who, name, qt) in enumerate(plan):
        print(f'\n{who} 问 {name.rstrip(".")} 的 {TNAME[qt]}' + ('（10 分钟以后，300 秒的 TTL 过期了）' if t > 5e6 else ''))
        print('\n'.join('  ' + x for x in DNSLOG[marks[k][0]:marks[k + 1][0]]))
        print('  → ' + show(out[k]) + f'；本地服务器往外问了 {marks[k + 1][1] - marks[k][1]} 次')
