# 第 19 步新写的代码
# ---------- 第 19 步 · 拥塞控制：别把路堵了 ----------
# 路上有一台路由器的出口只有 10 Mbps，排队最多 20 个分组，满了就扔（尾部丢弃）。
# 发送方另有一个“拥塞窗口” cwnd：开始很小，每收到一个确认就加大（慢开始，每个往返翻一倍）；
# 到了门限 ssthresh 以后改成每个往返只加一个 MSS（拥塞避免）；
# 三个重复确认：门限减半，窗口从门限开始（快恢复）；超时：门限减半，窗口回到 1 个 MSS。
def _init19(self, *a):
    _init18b(self, *a)
    self.cwnd, self.ssthresh = MSS, 16000             # 门限一开始定 16 个 MSS（真的 TCP 一开始常设得很大）
    self.inrec = False
    self.clog = []


_init18b = Conn.__init__
Conn.__init__ = _init19


def can_send19(self):
    return int(min(self.snd_una + self.rwnd, self.snd_una + self.cwnd) - self.snd_nxt)   # 拥塞窗口可以是小数，取整


def on_new_ack19(self):
    if self.inrec:
        if self.snd_una < self.recover:                # 只补上了一个洞（部分确认）：下一个洞马上补
            self.cwnd = max(MSS, self.cwnd - self.last_acked + MSS)
            self.retransmit()
            return
        self.cwnd = self.ssthresh                      # 快恢复结束
        self.inrec = False
    elif self.cwnd < self.ssthresh:
        self.cwnd += MSS                               # 慢开始
    else:
        self.cwnd += MSS * MSS / self.cwnd             # 拥塞避免：一个往返大约加一个 MSS
    self.clog.append((SIM.now, self.cwnd, self.ssthresh))


def on_loss19(self, why):
    top = max(self.snd_nxt, getattr(self, 'snd_max', 0))
    if why == 'dup3' and self.snd_una < getattr(self, 'recover', 0):
        return                                         # 还在处理上一次的丢包：别再减一次
    self.recover = top                                 # 发到哪儿了：这之前的重复确认都算同一次丢包
    flight = min(top - self.snd_una, self.cwnd)        # 在途的数据（不超过当时的拥塞窗口）
    self.ssthresh = max(flight / 2, 2 * MSS)
    if why == 'dup3':
        self.cwnd = self.ssthresh + 3 * MSS
        self.inrec = True
    else:
        self.cwnd = MSS
        self.inrec = False
    self.clog.append((SIM.now, self.cwnd, self.ssthresh, why))


def on_dup19(self):
    if self.inrec:
        self.cwnd += MSS
        self.output()


Conn.can_send = can_send19
Conn.on_new_ack = on_new_ack19
Conn.on_loss = on_loss19
Conn.on_dup = on_dup19


def _port_send19(self, frame):
    """有 rate 的口：一帧一帧排队发，前面排满 qlen 个就扔"""
    if not self.peer:
        return
    if getattr(self, 'loss', 0) and LOSS_RNG.random() < self.loss:
        return
    rate = getattr(self, 'rate', 100e6)
    tx = len(frame) * 8 / rate * 1e6
    start = max(SIM.now, getattr(self, 'busy', 0.0))
    q = self.__dict__.setdefault('q', deque())
    while q and q[0] <= SIM.now:
        q.popleft()                                    # 已经发完的不算在队里
    if len(q) >= getattr(self, 'qlen', 10**9):
        self.drops = getattr(self, 'drops', 0) + 1     # 队排满了：尾部丢弃
        return
    self.busy = start + tx
    q.append(self.busy)
    SIM.at(self.busy + getattr(self, 'delay', 0.5), self.peer.owner.on_frame, self.peer, frame)


Port.send = _port_send19


def bottleneck(flows=1):
    SIM.__init__()
    TRACE.clear()
    srcs = [Machine('甲乙丙丁'[i], 51 + i, f'10.0.1.{10 + i}', 24, '10.0.1.1') for i in range(flows)]
    dst = Machine('服务器', 60, '10.0.2.20', 24, '10.0.2.1')
    r = Router('R')
    ra, rb = r.add_if(151, '10.0.1.1', 24), r.add_if(152, '10.0.2.1', 24)
    lan(*([m.if0 for m in srcs] + [ra]))
    plug(rb.port, dst.if0.port, delay=2000)            # 单程 2 毫秒
    rb.port.rate, rb.port.qlen = 10e6, 20              # 瓶颈：10 Mbps，最多排 20 个
    return srcs, dst, rb.port


def spark(vals, top):
    bars = '▁▂▃▄▅▆▇█'
    return ''.join(bars[min(7, int(v / top * 7.99))] for v in vals)


def demo():
    global LOSS_RNG, RCVBUF
    RCVBUF = 60000                                     # 接收缓冲调大：让拥塞窗口、而不是对方的窗口成为瓶颈
    LOSS_RNG = random.Random(19)
    (a,), dst, port = bottleneck(1)
    c, data, t = transfer(a, dst, 1_500_000)
    print(f'送 1.5 MB 过 10 Mbps 的瓶颈：用时 {us(t)}，平均 {1.5e6 * 8 / t:.2f} Mbps；路由器扔了 {getattr(port, "drops", 0)} 个分组；'
          f'快重传 {c.stats["fast"]} 次、超时 {c.stats["timeouts"]} 次；一字不差吗？{data == bytes(i % 251 for i in range(1_500_000))}')
    step = max(1, len(c.clog) // 70)
    print('拥塞窗口随时间（每格一段时间，越高越大）：')
    print('  ' + spark([e[1] for e in c.clog[::step]], max(e[1] for e in c.clog)))
    first = next(e for e in c.clog if len(e) > 3)
    print(f'  第一次丢包前窗口涨到 {first[2] * 2:.0f} 字节左右，门限减半成 {first[2]:.0f}；之后锯齿形地涨涨跌跌（加法增大，乘法减小）')
    LOSS_RNG = random.Random(20)
    srcs, dst, port = bottleneck(2)
    got = {}                                           # (第几个半秒, 谁) → 字节数
    kern(dst).trace = False

    def server():
        s = yield ('socket', 'tcp')
        yield ('listen', s, 5001)
        for _ in range(2):
            c = yield ('accept', s)
            spawn(dst, reader(c))

    def reader(c):
        k = 0 if c.rip.endswith('.10') else 1
        while True:
            d = yield ('recv', c)
            if not d:
                break
            b = int((SIM.now - 100000) // 500000)
            got[b, k] = got.get((b, k), 0) + len(d)

    def sender(m):
        s = yield ('socket', 'tcp')
        c = yield ('connect', s, ('10.0.2.20', 5001))
        c.trace = False
        yield ('send', c, bytes(3_000_000))
        yield ('close', c)
    spawn(dst, server())
    spawn(srcs[0], sender(srcs[0]))
    SIM.at(100000, spawn, srcs[1], sender(srcs[1]))   # 乙晚 0.1 秒才开始
    SIM.run(2100000)
    print('两条连接挤同一个瓶颈（乙晚开始 0.1 秒），之后每半秒两人各送了多少：')
    for b in range(4):
        x, y = got.get((b, 0), 0), got.get((b, 1), 0)
        print(f'  {0.1 + b * 0.5:.1f}—{0.6 + b * 0.5:.1f} 秒：甲 {x:>7} 字节，乙 {y:>7} 字节，甲占 {x / (x + y):.0%}；合起来 {(x + y) * 8 / 0.5 / 1e6:.2f} Mbps')
    print('  后到的乙一开始窗口小、吃亏；每次丢包两人都减半，大的减得多，份额在一半上下来回摆')
