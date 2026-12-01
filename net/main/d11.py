# 第 11 步新写的代码
# ---------- 第 11 步 · DHCP 和 NAT：开机要一个地址；一个公网地址给一家人用 ----------
# 这两样都跑在 UDP 上。UDP 的首部只有 8 个字节：源端口、目的端口、长度、校验和（第 15 步细讲）。
def udp(sport, dport, data):
    return sport.to_bytes(2, 'big') + dport.to_bytes(2, 'big') + (8 + len(data)).to_bytes(2, 'big') + b'\0\0' + data


def udp_parse(seg):
    return int.from_bytes(seg[0:2], 'big'), int.from_bytes(seg[2:4], 'big'), seg[8:int.from_bytes(seg[4:6], 'big')]


def _send_ip11(self, pkt):
    p = ip_parse(pkt)
    if p['dst'] == '255.255.255.255':                  # 受限广播：不查路由，直接从口上广播出去
        for i in self.ifaces:
            i.send_eth(BROADCAST, 0x0800, pkt)
        return
    Node.send_ip_old(self, pkt)


Node.send_ip_old = Node.send_ip
Node.send_ip = _send_ip11


def _deliver11(self, p):
    if p['proto'] == 17:
        sport, dport, data = udp_parse(p['data'])
        h = self.__dict__.setdefault('udp', {}).get(dport)
        if h:
            h(p['src'], sport, data)
        return
    _deliver(self, p)


Machine.deliver = _deliver11


def configure(m, ip, plen, gw):
    m.if0.ip, m.if0.plen = ip, plen
    m.routes = [(net_of(ip, plen), plen, None, m.if0), ('0.0.0.0', 0, gw, m.if0)]


def dhcp_client(m):
    """开机：广播“谁能给我一个地址？”（DISCOVER），挑一个回答（OFFER），再广播“我就要这个”（REQUEST），等确认（ACK）"""
    me = mac_str(m.if0.mac)

    def got(src, sport, data):
        w = data.decode().split()
        if w[0] == 'OFFER' and w[1] == me:
            log(f'{m.name}：收到 {src} 的报价 {w[2]}，广播：我就要它（REQUEST）')
            m.send('255.255.255.255', 17, udp(68, 67, f'REQUEST {me} {w[2]}'.encode()))
        if w[0] == 'ACK' and w[1] == me:
            configure(m, w[2], int(w[3]), w[4])
            log(f'{m.name}：拿到地址 {w[2]}/{w[3]}，网关 {w[4]}，DNS {w[5]}，租期 {w[6]} 秒')
    m.__dict__.setdefault('udp', {})[68] = got
    log(f'{m.name}：我还没有地址，广播：谁能给我一个？（DISCOVER）')
    m.send_ip(ip_packet('0.0.0.0', '255.255.255.255', 17, udp(68, 67, f'DISCOVER {me}'.encode())))


class Home(Router):
    """家里的路由器：里面一个口、外面一个口；里面的口上跑一个 DHCP 服务器；出去的分组做 NAT"""
    def __init__(self, name):
        super().__init__(name)
        self.pool, self.leases = 100, {}
        self.nat, self.back, self.next_port = {}, {}, 40000
        self.drops = 0

    def on_eth(self, iface, src, etype, data):
        if etype == 0x0800 and iface is self.ifaces[0]:
            p = ip_parse(data)
            if p['dst'] == '255.255.255.255' and p['proto'] == 17:
                self.dhcp(iface, p)
                return
        _on_eth(self, iface, src, etype, data)

    def dhcp(self, iface, p):
        sport, dport, data = udp_parse(p['data'])
        w = data.decode().split()
        if w[0] == 'DISCOVER':
            ip = self.leases.get(w[1]) or f'192.168.1.{self.pool}'
            if w[1] not in self.leases:
                self.leases[w[1]] = ip
                self.pool += 1
            msg = f'OFFER {w[1]} {ip}'
        elif w[0] == 'REQUEST':
            msg = f'ACK {w[1]} {w[2]} 24 {iface.ip} 192.168.1.1 86400'
        else:
            return
        iface.send_eth(BROADCAST, 0x0800, ip_packet(iface.ip, '255.255.255.255', 17, udp(67, 68, msg.encode())))

    def on_ip(self, iface, pkt, p):
        inside, outside = self.ifaces
        if iface is inside and not in_net(p['dst'], inside.ip, inside.plen):
            pkt, p = self.out(pkt, p)
        elif iface is outside and p['dst'] == outside.ip:
            r = self.inbound(pkt, p)
            if r is None:
                self.drops += 1
                log(f'{self.name}：外面来的 {p["src"]} 不在 NAT 表里，扔掉')
                return
            pkt, p = r
        Router.on_ip(self, iface, pkt, p)

    @staticmethod
    def l4key(p):
        d = p['data']
        return int.from_bytes(d[4:6] if p['proto'] == 1 else d[0:2], 'big')

    @staticmethod
    def rewrite(p, src, dst, port, which):
        d = bytearray(p['data'])
        if p['proto'] == 1:
            d[4:6] = port.to_bytes(2, 'big')
            d[2:4] = b'\0\0'
            d[2:4] = checksum16(bytes(d)).to_bytes(2, 'big')
        else:
            k = 0 if which == 'src' else 2
            d[k:k + 2] = port.to_bytes(2, 'big')
        pkt = ip_packet(src, dst, p['proto'], bytes(d), p['ttl'], p['ident'])
        return pkt, ip_parse(pkt)

    def out(self, pkt, p):
        key = (p['proto'], p['src'], self.l4key(p))
        if key not in self.nat:
            self.nat[key] = self.next_port
            self.back[(p['proto'], self.next_port)] = key
            self.next_port += 1
        port = self.nat[key]
        log(f'{self.name}：NAT  {p["src"]}:{key[2]} → {self.ifaces[1].ip}:{port}')
        return self.rewrite(p, self.ifaces[1].ip, p['dst'], port, 'src')

    def inbound(self, pkt, p):
        if p['proto'] == 1:
            port = self.l4key(p)
        else:
            port = int.from_bytes(p['data'][2:4], 'big')
        key = self.back.get((p['proto'], port))
        if not key:
            return None
        return self.rewrite(p, p['src'], key[1], key[2], 'dst')


def demo():
    SIM.__init__()
    TRACE.clear()
    pa = Machine('平板', 50, '0.0.0.0', 0)
    pb = Machine('电脑', 51, '0.0.0.0', 0)
    home = Home('家里的路由器')
    hin = home.add_if(150, '192.168.1.1', 24)
    hout = home.add_if(151, '203.0.113.5', 24)
    server = Machine('服务器', 80, '203.0.113.80', 24, '203.0.113.1')
    lan(pa.if0, pb.if0, hin)
    lan(hout, server.if0)
    seen = []
    server.udp = {7: lambda src, sport, data: (seen.append((src, sport)), server.send(src, 17, udp(7, sport, b'echo ' + data)))}
    dhcp_client(pa)
    SIM.run()
    dhcp_client(pb)
    SIM.run()
    print('\n'.join(TRACE))
    TRACE.clear()
    got = []
    for m in (pa, pb):
        m.udp[5000] = lambda src, sport, data, m=m: got.append((m.name, src, data.decode()))
        m.send('203.0.113.80', 17, udp(5000, 7, f'{m.name}来了'.encode()))
    ping(pa, '203.0.113.80', 1, ident=9)
    SIM.run()
    print('\n'.join(t for t in TRACE if 'NAT' in t))
    print('服务器看见的来信地址：', seen)
    print('回信到了谁手里：', got)
    print('NAT 表：' + '；'.join(f'{k[1]}:{k[2]}（{"ICMP" if k[0] == 1 else "UDP"}）↔ {hout.ip}:{v}' for k, v in home.nat.items()))
    server.send('203.0.113.5', 17, udp(7, 41234, b'hi'))
    SIM.run()
    print(TRACE[-1])
