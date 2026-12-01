# 第 10 步新写的代码
# ---------- 第 10 步 · ARP 和 ICMP：问邻居的 MAC，ping 和 traceroute ----------
ARP = 0x0806


def arp_pkt(op, sha, spa, tha, tpa):
    return (1).to_bytes(2, 'big') + (0x0800).to_bytes(2, 'big') + bytes([6, 4]) + op.to_bytes(2, 'big') + sha + ip_aton(spa) + tha + ip_aton(tpa)


def _resolve(self, iface, ip, then):
    """先查 ARP 缓存；没有就广播问一声“谁是 ip？”，等回答的时候把要发的东西排着队"""
    cache = self.__dict__.setdefault('arp', {})
    wait = self.__dict__.setdefault('waiting', {})
    if ip in cache:
        then(cache[ip])
        return
    if ip in wait:
        wait[ip].append(then)
        return
    wait[ip] = [then]
    log(f'{self.name}：谁是 {ip}？请告诉 {iface.ip}（ARP 广播）')
    iface.send_eth(BROADCAST, ARP, arp_pkt(1, iface.mac, iface.ip, b'\0' * 6, ip))


_old_on_eth = Node.on_eth


def _on_eth(self, iface, src, etype, data):
    if etype != ARP:
        _old_on_eth(self, iface, src, etype, data)
        return
    op = int.from_bytes(data[6:8], 'big')
    sha, spa, tpa = data[8:14], ip_ntoa(data[14:18]), ip_ntoa(data[24:28])
    cache = self.__dict__.setdefault('arp', {})
    if tpa == iface.ip or spa in cache:
        cache[spa] = sha                               # 顺手记下问的人是谁
    if op == 1 and tpa == iface.ip:
        log(f'{self.name}：我是 {tpa}，我的 MAC 是 {mac_str(iface.mac)}（ARP 回答）')
        iface.send_eth(sha, ARP, arp_pkt(2, iface.mac, iface.ip, sha, spa))
    if op == 2:
        for then in self.__dict__.setdefault('waiting', {}).pop(spa, []):
            then(sha)


Node.resolve = _resolve
Node.on_eth = _on_eth


def icmp(type_, code, ident, seq, data=b''):
    h = bytes([type_, code]) + b'\0\0' + ident.to_bytes(2, 'big') + seq.to_bytes(2, 'big') + data
    return h[:2] + checksum16(h).to_bytes(2, 'big') + h[4:]


def icmp_in(self, p):
    """收到 ICMP：别人 ping 我就回答；我的 ping 有了回音就交给等着的人"""
    d = p['data']
    t, ident, seq = d[0], int.from_bytes(d[4:6], 'big'), int.from_bytes(d[6:8], 'big')
    if t == 8:                                         # 回送请求：原样回一个回送回答
        self.send_ip(ip_packet(p['dst'], p['src'], 1, icmp(0, 0, ident, seq, d[8:])))
        return
    if t in (11, 3):                                   # 超时、终点不可达：里面装着原来那个分组的首部
        inner = d[8:]
        ident = int.from_bytes(inner[24:26], 'big')
        seq = int.from_bytes(inner[26:28], 'big')
    cb = self.__dict__.setdefault('pending', {}).pop((ident, seq), None)
    if cb:
        cb(t, p['src'])


Node.icmp_in = icmp_in


def _deliver(self, p):
    if p['proto'] == 1:
        self.icmp_in(p)
    else:
        Machine.deliver_old(self, p)


Machine.deliver_old = Machine.deliver
Machine.deliver = _deliver


def _local(self, iface, pkt, p):
    if p['proto'] == 1:
        self.icmp_in(p)


def _ttl_expired(self, iface, pkt, p):
    log(f'{self.name}：TTL 用完了，扔掉，回一个“超时”给 {p["src"]}')
    self.send_ip(ip_packet(iface.ip, p['src'], 1, icmp(11, 0, 0, 0, pkt[:28])))


def _no_route(self, pkt, p):
    log(f'{self.name}：没有去 {p["dst"]} 的路，回一个“终点不可达”')
    if p['proto'] != 1 or p['data'][0] == 8:
        self.send_ip(ip_packet(self.ifaces[0].ip, p['src'], 1, icmp(3, 0, 0, 0, pkt[:28])))


Router.local = _local
Router.ttl_expired = _ttl_expired
Router.no_route = _no_route


def ping(host, dst, count=4, gap=2000.0, ident=1):
    """每隔 gap 微秒发一个回送请求，记下每个回答用了多久"""
    out = []

    def one(seq):
        t0 = SIM.now
        host.pending[(ident, seq)] = lambda t, src: out.append((seq, src, SIM.now - t0, t))
        host.send(dst, 1, icmp(8, 0, ident, seq, b'xiaoxin!'))
    host.__dict__.setdefault('pending', {})
    for s in range(count):
        SIM.after(s * gap, one, s)
    return out


def traceroute(host, dst, maxhops=8, ident=2):
    """TTL 从 1 开始一个一个加：第 k 站的路由器会把 TTL 减到 0，回一个“超时”，就知道它是谁了"""
    hops = []
    host.__dict__.setdefault('pending', {})

    def probe(ttl):
        t0 = SIM.now

        def back(t, src):
            hops.append((ttl, src, SIM.now - t0, t))
            if t == 11 and ttl < maxhops:
                probe(ttl + 1)
        host.pending[(ident, ttl)] = back
        host.send(dst, 1, icmp(8, 0, ident, ttl, b'trace'), ttl=ttl)
    probe(1)
    return hops


def net10():
    """甲 — R1 — R2 — R3 — 丙，三段路由器之间的线分别是 10、200、10 千米"""
    SIM.__init__()
    TRACE.clear()
    a = Machine('甲', 10, '10.0.1.10', 24, '10.0.1.1')
    c = Machine('丙', 20, '10.0.4.20', 24, '10.0.4.1')
    rs = [Router('R1'), Router('R2'), Router('R3')]
    r1a = rs[0].add_if(101, '10.0.1.1', 24)
    lan(a.if0, r1a)
    links = []
    for k in range(2):
        x = rs[k].add_if(110 + k * 10, f'10.0.{12 + 11 * k}.1', 30)
        y = rs[k + 1].add_if(111 + k * 10, f'10.0.{12 + 11 * k}.2', 30)
        plug(x.port, y.port, delay=[50, 1000][k])
        links.append((x, y))
    r3c = rs[2].add_if(130, '10.0.4.1', 24)
    lan(c.if0, r3c)
    rs[0].add_route('0.0.0.0', 0, '10.0.12.2')
    rs[1].add_route('10.0.1.0', 24, '10.0.12.1')
    rs[1].add_route('10.0.4.0', 24, '10.0.23.2')
    rs[2].add_route('0.0.0.0', 0, '10.0.23.1')
    return a, c, rs


def demo():
    a, c, rs = net10()
    res = ping(a, '10.0.4.20', 4)
    SIM.run()
    print('\n'.join(TRACE[:8]))
    print(f'…… 第一次 ping 一路上一共问了 {sum("ARP 广播" in t for t in TRACE)} 次 ARP')
    for seq, src, rtt, t in res:
        print(f'来自 {src} 的回答：seq={seq} 时间={rtt:.1f} 微秒' + ('  ← 第一次要先问 ARP，慢一点' if seq == 0 else ''))
    TRACE.clear()
    hops = traceroute(a, '10.0.4.20')
    SIM.run()
    print('traceroute 10.0.4.20：')
    for ttl, src, rtt, t in hops:
        print(f'  {ttl}  {src:10} {rtt:7.1f} 微秒  {"（终点回答）" if t == 0 else "（超时）"}')
    TRACE.clear()
    ping(a, '172.16.0.1', 1)
    SIM.run()
    print([t for t in TRACE if '不可达' in t][0])
