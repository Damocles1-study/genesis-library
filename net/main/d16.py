# 第 16 步新写的代码
# ---------- 第 16 步 · TCP 的连接：三次握手、四次挥手 ----------
# TCP 首部 20 字节：源端口、目的端口、序号、确认号、首部长度和六个标志、窗口、校验和、紧急指针。
FIN, SYN, RST, PSH, ACK = 1, 2, 4, 8, 16
MSS = 1000                                 # 一个报文段最多装多少字节（为了好算，取 1000）
MSL = 2000.0                               # 报文段在网上最多活多久（真的是 30 秒到 2 分钟，这里缩成 2 毫秒）


def flag_str(f):
    return '+'.join(n for n, b in (('SYN', SYN), ('FIN', FIN), ('RST', RST), ('ACK', ACK)) if f & b) or '-'


def tcp_seg(src, dst, sport, dport, seq, ack, flags, win, data=b''):
    h = (sport.to_bytes(2, 'big') + dport.to_bytes(2, 'big') + (seq % 2**32).to_bytes(4, 'big') + (ack % 2**32).to_bytes(4, 'big')
         + bytes([5 << 4, flags]) + win.to_bytes(2, 'big') + b'\0\0' + b'\0\0')
    seg = h + data
    pseudo = ip_aton(src) + ip_aton(dst) + bytes([0, 6]) + len(seg).to_bytes(2, 'big')
    return seg[:16] + checksum16(pseudo + seg).to_bytes(2, 'big') + seg[18:]


def tcp_parse(seg):
    return {'sport': int.from_bytes(seg[0:2], 'big'), 'dport': int.from_bytes(seg[2:4], 'big'),
            'seq': int.from_bytes(seg[4:8], 'big'), 'ack': int.from_bytes(seg[8:12], 'big'),
            'flags': seg[13], 'win': int.from_bytes(seg[14:16], 'big'), 'data': seg[(seg[12] >> 4) * 4:]}


class Conn:
    """一条 TCP 连接（传输控制块）"""
    def __init__(self, k, lport, rip, rport, iss):
        self.k, self.lport, self.rip, self.rport = k, lport, rip, rport
        self.state, self.iss = 'CLOSED', iss
        self.snd_una = self.snd_nxt = iss          # 最早的还没确认的、下一个要发的
        self.rcv_nxt = 0                           # 下一个盼着收到的
        self.sndq = bytearray()                    # 从 snd_una 起、还没被确认的数据
        self.rcvbuf = bytearray()                  # 收到了、程序还没读走的数据
        self.eof = False
        self.fin_sent = False
        self.trace = True
        self.stats = {'segs': 0, 'retx': 0, 'fast': 0, 'timeouts': 0}

    def name(self):
        return self.k.m.name

    def set_state(self, s):
        if self.trace:
            log(f'{self.name()}：{self.state} → {s}')
        self.state = s

    def wnd(self):
        return 65535

    def send_seg(self, flags, seq, data=b''):
        ack = self.rcv_nxt if flags & ACK else 0
        if self.trace:
            log(f'{self.name()} → {self.rip}  {flag_str(flags):8} seq={seq} ack={ack if flags & ACK else "-"} 数据 {len(data)} 字节')
        self.stats['segs'] += 1
        self.k.m.send(self.rip, 6, tcp_seg(self.k.m.if0.ip, self.rip, self.lport, self.rport, seq, ack, flags, self.wnd(), data))

    def connect(self):
        self.set_state('SYN_SENT')
        self.send_seg(SYN, self.iss)
        self.snd_nxt = self.iss + 1

    def output(self):
        """把还没发的数据切成一段一段发出去（这一步先不管丢包和窗口）"""
        if self.state not in ('ESTABLISHED', 'CLOSE_WAIT'):
            return
        while self.snd_nxt < self.snd_una + len(self.sndq):
            off = self.snd_nxt - self.snd_una
            data = bytes(self.sndq[off:off + MSS])
            self.send_seg(ACK | PSH, self.snd_nxt, data)
            self.snd_nxt += len(data)
        self.maybe_fin()

    def maybe_fin(self):
        if self.fin_sent or not getattr(self, 'want_close', False):
            return
        if self.snd_nxt == self.snd_una + len(self.sndq):
            self.fin_sent = True
            self.fin_seq = self.snd_nxt
            self.send_seg(FIN | ACK, self.snd_nxt)
            self.snd_nxt += 1
            if self.state in ('ESTABLISHED', 'CLOSE_WAIT'):
                self.set_state('FIN_WAIT_1' if self.state == 'ESTABLISHED' else 'LAST_ACK')

    def close(self):
        self.want_close = True
        self.maybe_fin()

    def on_ack(self, ack):
        if self.snd_una < ack <= self.snd_nxt:
            n = min(ack - self.snd_una, len(self.sndq))
            del self.sndq[:n]
            self.snd_una = ack
            return True
        return False

    def on_data(self, h):
        if h['seq'] == self.rcv_nxt and h['data']:
            self.rcvbuf += h['data']
            self.rcv_nxt += len(h['data'])
        if h['data']:
            self.send_seg(ACK, self.snd_nxt)

    def on_seg(self, h):
        f = h['flags']
        if f & RST:
            self.set_state('CLOSED')
            self.refused = True
            self.k.poke()
            return
        if self.state == 'SYN_SENT':
            if f & SYN and f & ACK and h['ack'] == self.iss + 1:
                self.rcv_nxt = h['seq'] + 1
                self.snd_una = h['ack']
                self.timer = None                  # 第 17 步起 SYN 也计时：握手完成，计时器停掉
                self.send_seg(ACK, self.snd_nxt)
                self.set_state('ESTABLISHED')
                self.output()
            self.k.poke()
            return
        if self.state == 'SYN_RCVD':
            if f & ACK and h['ack'] == self.iss + 1:
                self.snd_una = h['ack']
                self.set_state('ESTABLISHED')
                self.listener.backlog.append(self)
            else:
                if f & SYN:                        # 对方没收到我的 SYN+ACK，又发了一次 SYN
                    self.send_seg(SYN | ACK, self.iss)
                return
        if f & ACK:
            self.on_ack(h['ack'])
            if self.fin_sent and self.snd_una > self.fin_seq:
                if self.state == 'FIN_WAIT_1':
                    self.set_state('FIN_WAIT_2')
                elif self.state == 'LAST_ACK':
                    self.set_state('CLOSED')
                    self.k.conns.pop((self.lport, self.rip, self.rport), None)
        if h['data']:
            self.on_data(h)
        if f & FIN and h['seq'] + len(h['data']) == self.rcv_nxt:
            self.rcv_nxt += 1
            self.eof = True
            self.send_seg(ACK, self.snd_nxt)
            if self.state == 'ESTABLISHED':
                self.set_state('CLOSE_WAIT')
            elif self.state in ('FIN_WAIT_1', 'FIN_WAIT_2'):
                self.set_state('TIME_WAIT')
                SIM.after(2 * MSL, self.time_wait_done)
        elif f & FIN and h['seq'] < self.rcv_nxt:
            self.send_seg(ACK, self.snd_nxt)          # 重复的 FIN：我的确认丢了，再确认一次
        self.output()
        self.k.poke()

    def time_wait_done(self):
        self.set_state('CLOSED')
        self.k.conns.pop((self.lport, self.rip, self.rport), None)


class Listener:
    def __init__(self, port):
        self.port, self.backlog = port, deque()


ISN = {'next': 1000}


def _k_init16(self, m):
    _k_init15(self, m)
    self.listeners, self.conns = {}, {}


_k_init15 = Kernel.__init__
Kernel.__init__ = _k_init16


def _sys_listen(self, p, s, port):
    s.listener = Listener(port)
    self.listeners[port] = s.listener
    return 0


def _sys_accept(self, p, s):
    return self.block(p, lambda: s.listener.backlog.popleft() if s.listener.backlog else BLOCK)


def _sys_connect(self, p, s, addr):
    c = Conn(self, self.port(), addr[0], addr[1], ISN['next'])
    ISN['next'] += 4000
    self.conns[(c.lport, c.rip, c.rport)] = c
    c.connect()
    return self.block(p, lambda: c if c.state == 'ESTABLISHED' else ('refused' if getattr(c, 'refused', False) else BLOCK))


def _sys_send(self, p, c, data):
    c.sndq += data
    c.output()
    return len(data)


def _sys_recv(self, p, c, n=65536):
    def chk():
        if c.rcvbuf:
            d = bytes(c.rcvbuf[:n])
            del c.rcvbuf[:n]
            c.after_read()
            return d
        return b'' if c.eof or c.state == 'CLOSED' else BLOCK
    return self.block(p, chk)


def _sys_close(self, p, c):
    c.close()
    return 0


Conn.after_read = lambda self: None
Kernel.sys_listen = _sys_listen
Kernel.sys_accept = _sys_accept
Kernel.sys_connect = _sys_connect
Kernel.sys_send = _sys_send
Kernel.sys_recv = _sys_recv
Kernel.sys_close = _sys_close


def tcp_in(self, p):
    h = tcp_parse(p['data'])
    key = (h['dport'], p['src'], h['sport'])
    c = self.conns.get(key)
    if c:
        c.on_seg(h)
        return
    lis = self.listeners.get(h['dport'])
    if lis and h['flags'] & SYN and not h['flags'] & ACK:
        c = Conn(self, h['dport'], p['src'], h['sport'], 5000 + (ISN['next'] % 4000))
        ISN['next'] += 4000
        c.listener, c.trace = lis, getattr(self, 'trace', True)
        self.conns[key] = c
        c.rcv_nxt = h['seq'] + 1
        c.set_state('SYN_RCVD')
        c.send_seg(SYN | ACK, c.iss)
        c.snd_nxt = c.iss + 1
        return
    if not h['flags'] & RST:
        log(f'{self.m.name}：{h["dport"]} 号端口没人在听，回 RST')
        seg = tcp_seg(self.m.if0.ip, p['src'], h['dport'], h['sport'], h['ack'], h['seq'] + max(1, len(h['data'])), RST | ACK, 0)
        self.m.send(p['src'], 6, seg)


Kernel.tcp_in = tcp_in


def _deliver16(self, p):
    if p['proto'] == 6:
        kern(self).tcp_in(p)
    else:
        _deliver15(self, p)


Machine.deliver = _deliver16


def demo():
    a, b = lan3(['甲', '乙'], delay=100)          # 线长 20 千米：单程 100 微秒
    got = []

    def server():
        s = yield ('socket', 'tcp')
        yield ('listen', s, 80)
        c = yield ('accept', s)
        while True:
            d = yield ('recv', c)
            if not d:
                break
            got.append(d)
        yield ('close', c)

    def client():
        s = yield ('socket', 'tcp')
        c = yield ('connect', s, ('10.0.0.1', 80))
        yield ('send', c, '你好，甲！我是乙。'.encode())
        yield ('close', c)
        s2 = yield ('socket', 'tcp')
        r = yield ('connect', s2, ('10.0.0.1', 81))
        log(f'乙：连 81 号端口的结果：{r}')
    spawn(a, server())
    spawn(b, client())
    SIM.run()
    print('\n'.join(TRACE))
    print('甲收到：', b''.join(got).decode())
