# 第 7 步新写的代码
# ---------- 第 7 步 · 交换机：每台机器一个门牌 ----------
# 每块网卡出厂时有一个 6 字节的 MAC 地址。以太网帧 = 目的地址 + 源地址 + 类型 + 数据 + CRC。
BROADCAST = b'\xff' * 6


def mac(n):
    """给第 n 台小芯编一个 MAC 地址（02 开头表示“自己编的”）"""
    return bytes([0x02, 0, 0, 0, 0, n])


def mac_str(m):
    return ':'.join(f'{x:02x}' for x in m)


def eth_frame(dst, src, etype, payload):
    body = dst + src + etype.to_bytes(2, 'big') + payload.ljust(46, b'\x00')   # 数据不够 46 字节要补齐
    return body + crc32(body).to_bytes(4, 'big')


def eth_parse(frame):
    ok, body = check(frame)
    return ok, body[0:6], body[6:12], int.from_bytes(body[12:14], 'big'), body[14:]


class Port:
    """网卡或交换机上的一个口，用一根线连到另一个口"""
    def __init__(self, owner, k=0):
        self.owner, self.k, self.peer = owner, k, None

    def send(self, frame):
        if self.peer:
            SIM.after(len(frame) * 8 / 100e6 * 1e6 + 0.5, self.peer.owner.on_frame, self.peer, frame)


def plug(p, q):
    p.peer, q.peer = q, p


class Nic:
    """一台小芯的网卡"""
    LOG = []

    def __init__(self, name, n):
        self.name, self.mac, self.port = name, mac(n), Port(self)
        self.got = []

    def send(self, dst, payload, etype=0x88B5):
        self.port.send(eth_frame(dst, self.mac, etype, payload))

    def on_frame(self, port, frame):
        ok, dst, src, etype, data = eth_parse(frame)
        if not ok:
            return
        if dst == self.mac or dst == BROADCAST:
            self.got.append((src, data.rstrip(b'\x00')))
        else:
            Nic.LOG.append(self.name)          # 不是给我的，也到了我这儿（集线器才会这样）


class Hub:
    """集线器：从一个口进来，原样从所有别的口出去"""
    def __init__(self, n):
        self.ports = [Port(self, k) for k in range(n)]
        self.sent = 0

    def on_frame(self, port, frame):
        for p in self.ports:
            if p is not port:
                p.send(frame)
                self.sent += 1


class Switch(Hub):
    """交换机：记下“谁在哪个口”，只往那个口送；不认识的、广播的才每个口都送"""
    def __init__(self, n, name='交换机'):
        super().__init__(n)
        self.name, self.table, self.log = name, {}, []

    def on_frame(self, port, frame):
        dst, src = frame[0:6], frame[6:12]
        if self.table.get(src) != port.k:
            self.table[src] = port.k
            self.log.append(f'学到 {mac_str(src)} 在 {port.k} 号口')
        if dst != BROADCAST and dst in self.table:
            if self.table[dst] != port.k:
                self.ports[self.table[dst]].send(frame)
                self.sent += 1
        else:
            super().on_frame(port, frame)


def lan(box_cls, n=4):
    SIM.__init__()
    Nic.LOG = []
    box = box_cls(n)
    nics = [Nic('甲乙丙丁'[i], i + 1) for i in range(n)]
    for i, c in enumerate(nics):
        plug(c.port, box.ports[i])
    return box, nics


def demo():
    f = eth_frame(mac(2), mac(1), 0x88B5, '你好'.encode())
    print(f'一个以太网帧（{len(f)} 字节）：目的 {f[0:6].hex(":")}  源 {f[6:12].hex(":")}  类型 {f[12:14].hex()}  '
          f'数据 46 字节（补了零）  CRC {f[-4:].hex()}')
    for cls, name in ((Hub, '集线器'), (Switch, '交换机')):
        box, (a, b, c, d) = lan(cls)
        for src, dst, msg in ((a, b, '甲→乙'), (b, a, '乙→甲'), (a, b, '甲→乙'), (c, a, '丙→甲'), (d, BROADCAST, '丁→大家')):
            src.send(dst if isinstance(dst, bytes) else dst.mac, msg.encode())
            SIM.run()
        print(f'{name}：一共往外送了 {box.sent} 次；收到“不是给自己的帧”的次数 {len(Nic.LOG)}；乙收到 {len(b.got)} 帧')
        if cls is Switch:
            for line in box.log:
                print('   ', line)
    print('交换机第一次不认识乙，只好每个口都送（泛洪）；乙一回话，它就学会了。')
