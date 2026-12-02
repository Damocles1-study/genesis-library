# 第 17 步新写的代码
# ---------- 第 17 步 · TCP 的可靠传输：超时重传、往返时间、快重传 ----------
# 线会丢包。发送方给最早那个没确认的报文段计时；超时就重发它，并把超时时间翻倍。
# 超时时间按测到的往返时间算：平滑往返时间 SRTT、偏差 RTTVAR，RTO = SRTT + 4 × RTTVAR（RFC 6298）。
# 收到三个重复的确认，不等超时，马上重发（快重传）。接收方把先到的乱序报文段存起来。
WINDOW = 8 * MSS                           # 这一步先固定一个窗口；第 18 步换成对方告诉的窗口
RTO_MIN = 20000.0                          # 超时时间最少 20 毫秒（真的 TCP 一般不少于 200 毫秒到 1 秒），免得排队一长就“误以为丢了”


def _init17(self, *a):
    _init16(self, *a)
    self.rto, self.srtt, self.rttvar = 10000.0, None, None   # 还没测过往返时间时，超时先定 10 毫秒（真的 TCP 是 1 秒）
    self.timer = None
    self.timing = None                     # 正在给哪个序号计时（时刻、序号）
    self.ooo = {}                          # 乱序先到的：序号 → 数据
    self.dupacks = 0
    self.rto_log = []


_init16 = Conn.__init__
Conn.__init__ = _init17


def can_send(self):
    """还能再发多少字节"""
    return self.snd_una + WINDOW - self.snd_nxt


def output17(self):
    if self.state not in ('ESTABLISHED', 'CLOSE_WAIT', 'FIN_WAIT_1', 'LAST_ACK'):   # 发了 FIN 以后，前面的数据也可能要重发
        return
    while self.snd_nxt < self.snd_una + len(self.sndq) and self.can_send() > 0:
        off = self.snd_nxt - self.snd_una
        if self.can_send() < MSS and len(self.sndq) - off > self.can_send():
            break                                      # 只能发一小截又不是最后一截：等窗口够一整段再发（免得发一堆小报文段）
        data = bytes(self.sndq[off:off + int(min(MSS, self.can_send()))])
        if self.timing is None:
            self.timing = (SIM.now, self.snd_nxt)
        self.send_seg(ACK | PSH, self.snd_nxt, data)
        self.snd_nxt += len(data)
        self.arm()
    self.maybe_fin()
    if self.fin_sent:
        self.arm()


def arm(self, restart=False):
    if self.timer is None or restart:
        self.timer = SIM.now + self.rto
        SIM.at(self.timer, self.on_timer, self.timer)


def on_timer(self, when):
    if when != self.timer:
        return
    self.timer = None
    if self.snd_una >= max(self.snd_nxt, getattr(self, 'snd_max', 0)) or self.state == 'CLOSED':
        return
    self.stats['timeouts'] += 1
    self.backoffs = getattr(self, 'backoffs', 0) + 1
    if self.backoffs > 12:                             # 连着超时十几次：对方大概没了，放弃
        self.set_state('CLOSED')
        self.k.poke()
        return
    self.rto = min(self.rto * 2, 60e6)                 # 退避：超时时间翻倍
    self.timing = None                                 # 卡恩算法：重传过的不拿来测往返时间
    self.on_loss('timeout')
    if self.state == 'SYN_SENT' or (self.fin_sent and self.snd_una == self.fin_seq):
        self.retransmit()
    else:                                              # 退回到最早没确认的地方，从那儿重新发
        self.stats['retx'] += 1
        self.snd_max = max(getattr(self, 'snd_max', 0), self.snd_nxt)
        self.snd_nxt = self.snd_una
        if self.fin_sent:
            self.fin_sent = False                      # FIN 也退回去，等数据发完再发一次
        self.output()
    self.arm()


def retransmit(self):
    self.stats['retx'] += 1
    if self.state == 'SYN_SENT':
        self.send_seg(SYN, self.iss)
        return
    if self.fin_sent and self.snd_una == self.fin_seq:
        self.send_seg(FIN | ACK, self.fin_seq)
        return
    data = bytes(self.sndq[:MSS])
    self.send_seg(ACK | PSH, self.snd_una, data)


def on_loss(self, why):
    pass                                               # 第 19 步在这里减小拥塞窗口


def on_ack17(self, ack):
    top = max(self.snd_nxt, getattr(self, 'snd_max', 0))
    if self.snd_una < ack <= top:
        if ack > self.snd_nxt:
            self.snd_nxt = ack                         # 退回去以后，对方其实早就收到了后面的
        if self.timing and ack > self.timing[1]:
            r = SIM.now - self.timing[0]
            if self.srtt is None:
                self.srtt, self.rttvar = r, r / 2
            else:
                self.rttvar = 0.75 * self.rttvar + 0.25 * abs(self.srtt - r)
                self.srtt = 0.875 * self.srtt + 0.125 * r
            self.rto = max(RTO_MIN, self.srtt + 4 * self.rttvar)
            self.rto_log.append((round(r), round(self.srtt), round(self.rto)))
            self.timing = None
        n = min(ack - self.snd_una, len(self.sndq))
        del self.sndq[:n]
        self.last_acked = ack - self.snd_una
        self.snd_una = ack
        self.dupacks = 0
        self.backoffs = 0
        self.on_new_ack()
        self.timer = None
        if self.snd_una < self.snd_nxt:
            self.arm()
        return True
    if ack == self.snd_una and self.snd_una < top:
        self.dupacks += 1
        if getattr(self, 'inrec', False):            # 已经在快恢复里了：只管让窗口“膨胀”一点
            self.on_dup()
        elif self.dupacks == 3 and self.snd_una >= getattr(self, 'recover', 0):
            self.stats['fast'] += 1
            self.retransmit()
            self.on_loss('dup3')
    return False


def on_new_ack(self):
    pass


def on_dup(self):
    pass


def on_data17(self, h):
    s, d = h['seq'], h['data']
    if s > self.rcv_nxt:
        self.ooo[s] = d                                # 先到的：存起来
    elif s + len(d) > self.rcv_nxt:
        d = d[self.rcv_nxt - s:]
        self.rcvbuf += d
        self.rcv_nxt += len(d)
        while self.rcv_nxt in self.ooo:                # 补上了缺口：把存着的接上
            d2 = self.ooo.pop(self.rcv_nxt)
            self.rcvbuf += d2
            self.rcv_nxt += len(d2)
    self.send_seg(ACK, self.snd_nxt)                   # 累积确认：总是确认“盼着的下一个”


_connect16 = Conn.connect


def connect17(self):
    _connect16(self)
    self.arm()                                         # SYN 也可能丢：一样计时


for _n, _f in (('connect', connect17), ('can_send', can_send), ('output', output17), ('arm', arm), ('on_timer', on_timer), ('retransmit', retransmit),
               ('on_loss', on_loss), ('on_ack', on_ack17), ('on_new_ack', on_new_ack), ('on_dup', on_dup), ('on_data', on_data17)):
    setattr(Conn, _n, _f)


def link3(rate_note='', delay=1000, loss=0.0):
    """甲 — R — 乙，路由器和乙之间是一根长线（单程 delay 微秒），可能丢包"""
    SIM.__init__()
    TRACE.clear()
    a = Machine('甲', 41, '10.0.1.10', 24, '10.0.1.1')
    b = Machine('乙', 42, '10.0.2.20', 24, '10.0.2.1')
    r = Router('R')
    ra, rb = r.add_if(141, '10.0.1.1', 24), r.add_if(142, '10.0.2.1', 24)
    plug(a.if0.port, ra.port, delay=1)
    plug(rb.port, b.if0.port, delay=delay)
    r.arp, b.arp = {b.if0.ip: b.if0.mac}, {rb.ip: rb.mac}   # 这两台先认识了（ARP 不会重问，别让它丢）
    rb.port.loss = loss
    b.if0.port.loss = loss
    return a, b, r


def transfer(a, b, size, reader=None, trace=False):
    """乙开一个服务器收数据，甲连上去发 size 个字节；返回 (甲的连接, 收到的数据, 用时)"""
    box = {'data': bytearray()}
    kern(b).trace = trace

    def server():
        s = yield ('socket', 'tcp')
        yield ('listen', s, 5001)
        c = yield ('accept', s)
        box['srv'] = c
        while True:
            if reader:
                yield ('sleep', reader[0])
            d = yield ('recv', c, reader[1] if reader else 65536)
            if not d:
                break
            box['data'] += d
        box['t'] = SIM.now

    def client():
        s = yield ('socket', 'tcp')
        c = yield ('connect', s, ('10.0.2.20', 5001))
        c.trace = trace
        box['c'] = c
        yield ('send', c, bytes(i % 251 for i in range(size)))
        yield ('close', c)
    spawn(b, server())
    spawn(a, client())
    SIM.run()
    return box['c'], bytes(box['data']), box.get('t', SIM.now)


def demo():
    global LOSS_RNG
    for loss in (0.0, 0.03):
        LOSS_RNG = random.Random(17)
        a, b, r = link3(delay=1000, loss=loss)
        c, data, t = transfer(a, b, 60000)
        ok = data == bytes(i % 251 for i in range(60000))
        s = c.stats
        print(f'丢包率 {loss:.0%}：送 60000 字节，收到的一字不差吗？{ok}  用时 {us(t)}  发了 {s["segs"]} 个报文段，'
              f'重传 {s["retx"]} 次（超时 {s["timeouts"]}、快重传 {s["fast"]}）')
    print('往返时间的估计（测到的、平滑后的、超时时间，单位微秒）：', c.rto_log[:6])
