# 第 9 步新写的代码
# ---------- 第 9 步 · 子网和转发：路由器只看前几位 ----------
TRACE = []


def log(s):
    TRACE.append(f'{SIM.now:9.2f} 微秒  {s}')


def mask_of(plen):
    return (0xFFFFFFFF << (32 - plen)) & 0xFFFFFFFF if plen else 0


def in_net(ip, net, plen):
    return ip_int(ip) & mask_of(plen) == ip_int(net) & mask_of(plen)


def net_of(ip, plen):
    return ip_str(ip_int(ip) & mask_of(plen))


def _port_send(self, frame):
    """线可以有长有短：delay 是这根线的传播时延（微秒）"""
    if self.peer:
        SIM.after(len(frame) * 8 / 100e6 * 1e6 + getattr(self, 'delay', 0.5), self.peer.owner.on_frame, self.peer, frame)


Port.send = _port_send


def plug(p, q, delay=0.5):
    p.peer, q.peer = q, p
    p.delay = q.delay = delay


class Iface:
    """接网线的一个口：有 MAC 地址，也有 IP 地址和前缀长度"""
    def __init__(self, owner, n, ip, plen):
        self.owner, self.mac, self.ip, self.plen = owner, mac(n), ip, plen
        self.port = Port(self)

    def send_eth(self, dst_mac, etype, payload):
        self.port.send(eth_frame(dst_mac, self.mac, etype, payload))

    def on_frame(self, port, frame):
        ok, dst, src, etype, data = eth_parse(frame)
        if ok and (dst == self.mac or dst == BROADCAST):
            self.owner.on_eth(self, src, etype, data)


ARP_STATIC = {}          # 这一步先手写一张“IP → MAC”对照表；第 10 步换成 ARP 自己去问


class Node:
    """主机和路由器都是 Node：有几个口，有一张转发表 [(网络, 前缀长度, 下一跳, 口)]"""
    MTU = 1500

    def __init__(self, name):
        self.name, self.ifaces, self.routes = name, [], []

    def add_if(self, n, ip, plen):
        i = Iface(self, n, ip, plen)
        self.ifaces.append(i)
        self.routes.append((net_of(ip, plen), plen, None, i))     # 直接相连的网络：下一跳就是目的地本身
        return i

    def add_route(self, net, plen, gw):
        i = self.route(gw)[3]
        self.routes.append((net, plen, gw, i))

    def route(self, dst):
        """最长前缀匹配：能匹配上的里面，前缀最长的那一条"""
        best = None
        for r in self.routes:
            if in_net(dst, r[0], r[1]) and (best is None or r[1] > best[1]):
                best = r
        return best

    def mine(self, ip):
        return any(i.ip == ip for i in self.ifaces)

    def resolve(self, iface, ip, then):
        if ip in ARP_STATIC:
            then(ARP_STATIC[ip])
        else:
            log(f'{self.name}：不知道 {ip} 的 MAC 地址，扔掉')

    def send_ip(self, pkt):
        p = ip_parse(pkt)
        r = self.route(p['dst'])
        if r is None:
            self.no_route(pkt, p)
            return
        net, plen, gw, i = r
        hop = gw or p['dst']
        for f in fragment(pkt, self.MTU) or []:
            self.resolve(i, hop, lambda m, f=f: i.send_eth(m, 0x0800, f))

    def no_route(self, pkt, p):
        log(f'{self.name}：没有去 {p["dst"]} 的路，扔掉')

    def on_eth(self, iface, src, etype, data):
        if etype == 0x0800:
            p = ip_parse(data)
            if p['ok']:
                self.on_ip(iface, data[:p['total']], p)


class Machine(Node):
    """一台小芯（主机）：一个口，一条默认路由指向网关"""
    def __init__(self, name, n, ip, plen, gw=None):
        super().__init__(name)
        self.if0 = self.add_if(n, ip, plen)
        if gw:
            self.routes.append(('0.0.0.0', 0, gw, self.if0))
        self.inbox = []

    def send(self, dst, proto, data, ttl=64):
        self.send_ip(ip_packet(self.if0.ip, dst, proto, data, ttl))

    def on_ip(self, iface, pkt, p):
        if self.mine(p['dst']) or p['dst'] == '255.255.255.255':
            self.deliver(p)

    def deliver(self, p):
        self.inbox.append(p)
        log(f'{self.name} 收到 {p["src"]} 的 “{p["data"].decode(errors="replace")}”（TTL 还剩 {p["ttl"]}）')


class Router(Node):
    """路由器：不是给自己的分组，TTL 减 1，查表，往下一跳送"""
    def on_ip(self, iface, pkt, p):
        if self.mine(p['dst']):
            self.local(iface, pkt, p)
            return
        if p['ttl'] <= 1:
            self.ttl_expired(iface, pkt, p)
            return
        r = self.route(p['dst'])
        if r:
            log(f'{self.name}：{p["dst"]} 匹配 {r[0]}/{r[1]}，下一跳 {r[2] or "直接交付"}')
        self.send_ip(set_ttl(pkt, p['ttl'] - 1))

    def local(self, iface, pkt, p):
        log(f'{self.name} 收到发给自己的分组')

    def ttl_expired(self, iface, pkt, p):
        log(f'{self.name}：TTL 用完了，扔掉')


def lan(*ifaces):
    """把几个口接到同一台交换机上，成一个局域网"""
    sw = Switch(len(ifaces))
    for k, i in enumerate(ifaces):
        plug(i.port, sw.ports[k])
    return sw


def aggregate(prefixes):
    """把相邻的两个同样长的前缀并成一个短一位的（路由聚合），一直并到并不动为止"""
    s = {(ip_int(n) & mask_of(l), l) for n, l in prefixes}
    changed = True
    while changed:
        changed = False
        for n, l in sorted(s):
            if l == 0:
                continue
            buddy = n ^ (1 << (32 - l))
            if (buddy, l) in s:
                s -= {(n, l), (buddy, l)}
                s.add((n & mask_of(l - 1), l - 1))
                changed = True
                break
    return sorted((ip_str(n), l) for n, l in s)


def net9():
    """两个局域网，中间两台路由器：甲乙在 10.0.1.0/24，丙在 10.0.2.0/24"""
    SIM.__init__()
    TRACE.clear()
    a = Machine('甲', 10, '10.0.1.10', 24, '10.0.1.1')
    b = Machine('乙', 11, '10.0.1.11', 24, '10.0.1.1')
    c = Machine('丙', 20, '10.0.2.20', 24, '10.0.2.1')
    r1, r2 = Router('R1'), Router('R2')
    r1a = r1.add_if(101, '10.0.1.1', 24)
    r1b = r1.add_if(102, '10.0.12.1', 30)
    r2b = r2.add_if(201, '10.0.12.2', 30)
    r2c = r2.add_if(202, '10.0.2.1', 24)
    lan(a.if0, b.if0, r1a)
    lan(c.if0, r2c)
    plug(r1b.port, r2b.port, delay=50)          # 两台路由器之间的线长一点：10 千米
    r1.add_route('10.0.2.0', 24, '10.0.12.2')
    r2.add_route('10.0.1.0', 24, '10.0.12.1')
    return a, b, c, r1, r2


def demo():
    a, b, c, r1, r2 = net9()
    for n in (a, b, c, r1, r2):
        for i in n.ifaces:
            ARP_STATIC[i.ip] = i.mac
    a.send('10.0.2.20', 253, '你好，丙'.encode())
    a.send('10.0.1.11', 253, '你好，乙'.encode())
    SIM.run()
    print('\n'.join(TRACE))
    r1.add_route('10.0.0.0', 16, '10.0.12.2')
    r1.add_route('0.0.0.0', 0, '10.0.12.2')
    print('R1 的转发表：' + '；'.join(f'{n}/{l} → {g or "直连"}' for n, l, g, i in r1.routes))
    for d in ('10.0.1.99', '10.0.2.7', '10.0.9.9', '8.8.8.8'):
        n, l, g, i = r1.route(d)
        print(f'  {d:10} 能匹配的最长前缀是 {n}/{l}，下一跳 {g or "直接交付"}')
    print('四个 /24 聚合：', aggregate([('192.168.0.0', 24), ('192.168.1.0', 24), ('192.168.2.0', 24), ('192.168.3.0', 24)]))
    print('三个 /24 聚合：', aggregate([('192.168.0.0', 24), ('192.168.1.0', 24), ('192.168.2.0', 24)]))
