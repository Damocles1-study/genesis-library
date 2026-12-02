# 第 18 步新写的代码
# ---------- 第 18 步 · 流量控制：别把对方淹了 ----------
# 接收方在每个报文段的“窗口”字段里写上自己还剩多少缓冲；发送方在途的数据不许超过它。
# 窗口为 0 时，发送方停下，隔一会儿发一个 1 字节的“探测”，问窗口开了没有（坚持计时器）。
RCVBUF = 8000


def wnd18(self):
    return max(0, RCVBUF - len(self.rcvbuf))


def _init18(self, *a):
    _init17b(self, *a)
    self.rwnd = 65535
    self.persist = None
    self.probes = 0
    self.wlog = []


_init17b = Conn.__init__
Conn.__init__ = _init18


def can_send18(self):
    return min(self.snd_una + self.rwnd, self.snd_una + WINDOW) - self.snd_nxt


def on_seg18(self, h):
    if h['flags'] & ACK and self.state not in ('SYN_SENT',):
        self.rwnd = h['win']
        if self.rwnd > 0:
            self.persist = None
            self.persist_iv = 2000.0
    _on_seg16(self, h)
    if self.rwnd == 0 and self.snd_nxt < self.snd_una + len(self.sndq) and self.persist is None:
        self.persist = SIM.now + 2 * (self.srtt or 1000)
        SIM.at(self.persist, self.probe, self.persist)


def probe(self, when):
    if when != self.persist or self.rwnd > 0:
        return
    self.probes += 1
    off = self.snd_nxt - self.snd_una
    if self.trace:
        log(f'{self.name()}：窗口是 0，发一个 1 字节的探测')
    self.send_seg(ACK, self.snd_nxt, bytes(self.sndq[off:off + 1]))   # 对方没地方放就扔掉，但会回一个带窗口的确认
    self.persist_iv = min(2 * getattr(self, 'persist_iv', 2000.0), 60000.0)   # 每探测一次，下次隔得更久
    self.persist = SIM.now + self.persist_iv
    SIM.at(self.persist, self.probe, self.persist)


def on_data18(self, h):
    if len(h['data']) > self.wnd() and h['seq'] == self.rcv_nxt:
        self.send_seg(ACK, self.snd_nxt)               # 装不下：扔掉，回一个确认告诉它窗口
        return
    on_data17(self, h)


def after_read18(self):
    """程序读走了数据，缓冲空出来了；空出来得够多，就主动告诉对方（窗口更新）"""
    self.wlog.append((round(SIM.now), self.wnd()))
    if self.wnd() >= min(MSS, RCVBUF // 2) and getattr(self, 'told_zero', False):
        self.told_zero = False
        self.send_seg(ACK, self.snd_nxt)


_send_seg17 = Conn.send_seg


def send_seg18(self, flags, seq, data=b''):
    if self.wnd() == 0:
        self.told_zero = True
    _send_seg17(self, flags, seq, data)


_on_seg16 = Conn.on_seg
Conn.wnd = wnd18
Conn.can_send = can_send18
Conn.on_seg = on_seg18
Conn.probe = probe
Conn.on_data = on_data18
Conn.after_read = after_read18
Conn.send_seg = send_seg18


def demo():
    global LOSS_RNG
    LOSS_RNG = random.Random(18)
    a, b, r = link3(delay=500)
    c, data, t = transfer(a, b, 30000, reader=(20000, 1000))   # 乙的程序每 20 毫秒才读 1000 字节
    print(f'乙的缓冲只有 {RCVBUF} 字节，程序读得慢：送 30000 字节用了 {us(t)}，一字不差吗？{data == bytes(i % 251 for i in range(30000))}')
    srv = None
    for conn in kern(b).conns.values():
        srv = conn
    print(f'甲停下来等过、发了 {c.probes} 次窗口探测；甲发出的报文段一共 {c.stats["segs"]} 个')
    wl = srv.wlog if srv else []
    print('乙每次读完以后的窗口（时刻 微秒, 窗口 字节）：', wl[:8], '……')
    print('在途的数据从来没超过对方的窗口：发得快的那一边，被收得慢的这一边“管住了”。')
