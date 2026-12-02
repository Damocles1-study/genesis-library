# 第 15 步新写的代码
# ---------- 第 15 步 · 端口和 UDP：内核里的套接字 ----------
# 分组到了小芯，交给哪个程序？每台小芯的内核（《调度》写的那个）多了一张“套接字表”：
# 端口号 → 套接字。程序用系统调用打开套接字、绑定端口、收发。
# 为了跑得快，用户程序写成 Python 的生成器：每 yield 一次，就是执行了一条 SYS 指令，陷进内核；
# 内核办完了，再把结果 send 回去，程序接着跑。办不完（比如还没收到数据），程序就睡着，等内核叫醒。
import zlib
crc32 = zlib.crc32                         # 第 4 步的 crc32 一位一位地算，太慢；换成 Python 自带的（结果一模一样）
BLOCK = object()


class Proc:
    def __init__(self, m, gen, name):
        self.m, self.gen, self.name, self.done = m, gen, name, False


def spawn(m, gen, name=''):
    p = Proc(m, gen, name)
    SIM.after(0, resume, p, None)
    return p


def resume(p, val):
    try:
        call = p.gen.send(val)
    except StopIteration:
        p.done = True
        return
    r = getattr(kern(p.m), 'sys_' + call[0])(p, *call[1:])
    if r is not BLOCK:
        SIM.after(0.1, resume, p, r)              # 一次系统调用算 0.1 微秒


def kern(m):
    if 'kernel' not in m.__dict__:
        m.kernel = Kernel(m)
    return m.kernel


class Sock:
    def __init__(self, kind):
        self.kind, self.port, self.rq = kind, None, deque()


def udp_ck(src, dst, seg):
    """UDP 校验和：前面加 12 字节的“伪首部”（源地址、目的地址、0、协议 17、长度）一起算"""
    pseudo = ip_aton(src) + ip_aton(dst) + bytes([0, 17]) + len(seg).to_bytes(2, 'big')
    c = checksum16(pseudo + seg)
    return c or 0xFFFF


def udp_seg(src, dst, sport, dport, data):
    seg = udp(sport, dport, data)
    return seg[:6] + udp_ck(src, dst, seg).to_bytes(2, 'big') + seg[8:]


class Kernel:
    def __init__(self, m):
        self.m, self.udp_socks, self.blocked, self.eph = m, {}, [], 49152

    def block(self, p, check):
        """能马上办就办；办不了就把“怎样检查”记下来，等有事发生时 poke 一下"""
        r = check()
        if r is BLOCK:
            self.blocked.append((p, check))
        return r

    def poke(self):
        for item in list(self.blocked):
            r = item[1]()
            if r is not BLOCK:
                self.blocked.remove(item)
                SIM.after(0.1, resume, item[0], r)

    def port(self):
        self.eph += 1
        return self.eph

    def sys_socket(self, p, kind):
        return Sock(kind)

    def sys_bind(self, p, s, port):
        s.port = port
        self.udp_socks[port] = s
        return 0

    def sys_sendto(self, p, s, data, addr):
        if s.port is None:
            self.sys_bind(p, s, self.port())          # 没绑端口就随便给一个“临时端口”
        src = self.m.if0.ip
        self.m.send(addr[0], 17, udp_seg(src, addr[0], s.port, addr[1], data))
        return len(data)

    def sys_recvfrom(self, p, s):
        return self.block(p, lambda: s.rq.popleft() if s.rq else BLOCK)

    def sys_sleep(self, p, us):
        SIM.after(us, resume, p, None)
        return BLOCK

    def sys_time(self, p):
        return SIM.now

    def udp_in(self, p):
        seg = p['data']
        if udp_ck(p['src'], p['dst'], seg[:6] + b'\0\0' + seg[8:]) != int.from_bytes(seg[6:8], 'big'):
            log(f'{self.m.name}：UDP 校验和不对，扔掉')
            return
        sport, dport, data = udp_parse(seg)
        s = self.udp_socks.get(dport)
        if s:
            s.rq.append((data, (p['src'], sport)))
            self.poke()
        elif dport in self.m.__dict__.get('udp', {}):
            self.m.udp[dport](p['src'], sport, data)
        else:
            log(f'{self.m.name}：{dport} 号端口没人在听，回一个“端口不可达”')
            pkt = ip_packet(p['src'], p['dst'], 17, seg)
            self.m.send(p['src'], 1, icmp(3, 3, 0, 0, pkt[:28]))


def _deliver15(self, p):
    if p['proto'] == 17:
        kern(self).udp_in(p)
    elif p['proto'] == 1 and p['data'][0] == 3 and p['data'][1] == 3:
        log(f'{self.name}：收到 {p["src"]} 的“端口不可达”')
    else:
        _deliver(self, p)


Machine.deliver = _deliver15


def _port_send15(self, frame):
    """一个口一次只能往线上推一帧：后面的帧排在前面的后面（先进先出，不会互相超车）。
    线可以丢包：loss 是丢掉一帧的可能"""
    if self.peer:
        if getattr(self, 'loss', 0) and LOSS_RNG.random() < self.loss:
            return
        start = max(SIM.now, getattr(self, 'busy', 0.0))
        self.busy = start + len(frame) * 8 / 100e6 * 1e6
        SIM.at(self.busy + getattr(self, 'delay', 0.5), self.peer.owner.on_frame, self.peer, frame)


Port.send = _port_send15
LOSS_RNG = random.Random(15)


def lan3(names, delay=0.5):
    """几台小芯接在一台交换机上：10.0.0.1、10.0.0.2……"""
    SIM.__init__()
    TRACE.clear()
    ms = [Machine(n, 30 + i, f'10.0.0.{i + 1}', 24) for i, n in enumerate(names)]
    sw = lan(*[m.if0 for m in ms])
    for p in sw.ports:
        p.delay = delay
        p.peer.delay = delay
    return ms


def demo():
    a, b = lan3(['甲', '乙'])
    got = []

    def echo_server(port):
        s = yield ('socket', 'udp')
        yield ('bind', s, port)
        while True:
            data, addr = yield ('recvfrom', s)
            yield ('sendto', s, b'echo ' + data, addr)

    def client():
        s = yield ('socket', 'udp')
        for w in (b'one', b'two', b'three'):
            yield ('sendto', s, w, ('10.0.0.1', 7))
            data, addr = yield ('recvfrom', s)
            got.append((data.decode(), addr))
        yield ('sendto', s, b'anyone?', ('10.0.0.1', 9999))
    spawn(a, echo_server(7), '回声服务器')
    spawn(b, client(), '客户')
    SIM.run()
    seg = udp_seg('10.0.0.2', '10.0.0.1', 49153, 7, b'one')
    print('一个 UDP 数据报：', seg.hex(' '), '（源端口 49153、目的端口 7、长度 11、校验和、数据“one”）')
    print('客户收到的回信：', got)
    print('\n'.join(t for t in TRACE if '端口' in t))
    a, b = lan3(['甲', '乙'])
    a.arp, b.arp = {b.if0.ip: b.if0.mac}, {a.if0.ip: a.if0.mac}   # 先认识了再丢包（ARP 不会重问）
    for p in b.if0.port.peer.owner.ports:
        p.loss = 0.2
    seen = []

    def sink():
        s = yield ('socket', 'udp')
        yield ('bind', s, 9)
        while True:
            data, addr = yield ('recvfrom', s)
            seen.append(int(data))

    def burst():
        s = yield ('socket', 'udp')
        for i in range(20):
            yield ('sendto', s, str(i).encode(), ('10.0.0.1', 9))
    spawn(a, sink())
    spawn(b, burst())
    SIM.run()
    print(f'在会丢包的线上发 20 个数据报，收到 {len(seen)} 个：{seen}。UDP 不管丢没丢、不重发。')
