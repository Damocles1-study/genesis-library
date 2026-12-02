# 《包》主线总稿：让几台小芯连成网。
# “#>> N” 下面的段落属于第 N 步；make.py 把它切成 net/main/s00.py … 。
# 每一步的完整文件 = 第 0—N 步的段落按顺序拼起来；后面的步骤可以重新定义前面的函数（后写的算数）。
# 每一步最后都重新写一个 demo()，文件最末尾喊一次 demo()。

#>> 0
# ---------- 第 0 步 · 两台小芯，一根线 ----------
# 《调度》里，每台小芯上跑着一个内核。这本书只写内核里管网络的那一部分，
# 所以不再一条一条跑小芯的指令，只模拟“线上发生了什么、什么时候发生”。
# 时间的单位是微秒（百万分之一秒）。
import heapq
import random
from collections import deque


class Sim:
    """一个按时间顺序处理事件的“钟”：at(t, 事) 预约 t 时刻做一件事，run() 一件一件做完"""
    def __init__(self):
        self.now = 0.0
        self.q = []
        self.k = 0                       # 同一时刻的事，按预约的先后做

    def at(self, t, fn, *args):
        self.k += 1
        heapq.heappush(self.q, (t, self.k, fn, args))

    def after(self, dt, fn, *args):
        self.at(self.now + dt, fn, *args)

    def run(self, until=float('inf')):
        while self.q and self.q[0][0] <= until:
            t, _, fn, args = heapq.heappop(self.q)
            self.now = t
            fn(*args)
        self.now = max(self.now, min(until, self.now if not self.q else until))


SIM = Sim()
LIGHT = 2e8                              # 信号在铜线和光纤里大约每秒走 2 亿米（光速的三分之二）


def us(t):
    """把微秒写成好读的样子"""
    if t >= 1e6:
        return f'{t / 1e6:.3f} 秒'
    if t >= 1e3:
        return f'{t / 1e3:.3f} 毫秒'
    return f'{t:.2f} 微秒'


class Wire:
    """一根线：两头各接一台机器。bps 是每秒能送多少位，meters 是线有多长"""
    def __init__(self, a, b, bps=1e6, meters=1000):
        self.ends = [a, b]
        self.bps = bps
        self.meters = meters
        self.busy_until = {a: 0.0, b: 0.0}   # 每个方向各自排队（全双工）
        a.wire = self
        b.wire = self

    def other(self, me):
        return self.ends[1] if self.ends[0] is me else self.ends[0]

    def send(self, me, data):
        """me 把 data（字节串）放上线；返回对方收齐的时刻"""
        bits = len(data) * 8
        start = max(SIM.now, self.busy_until[me])
        t_tx = bits / self.bps * 1e6           # 发送时延：一位一位推上线
        t_prop = self.meters / LIGHT * 1e6     # 传播时延：信号在线上走
        self.busy_until[me] = start + t_tx
        done = start + t_tx + t_prop
        SIM.at(done, self.other(me).receive, data)
        return start, t_tx, t_prop, done


class Host:
    """一台小芯。现在它只会两件事：往线上发一串字节，收到了记下来"""
    def __init__(self, name):
        self.name = name
        self.wire = None
        self.inbox = []

    def send(self, data):
        return self.wire.send(self, data)

    def receive(self, data):
        self.inbox.append((SIM.now, data))


def demo():
    a, b = Host('甲'), Host('乙')
    Wire(a, b, bps=1e6, meters=2000)
    msg = '你好'.encode('utf-8')
    start, tx, prop, done = a.send(msg)
    SIM.run()
    print(f'甲发“你好”：{len(msg)} 个字节 = {len(msg) * 8} 位，线速 1 Mbps，线长 2 千米')
    print(f'  发送时延 {us(tx)}（把 {len(msg) * 8} 位推上线），传播时延 {us(prop)}（信号走 2 千米）')
    print(f'  乙在 {us(b.inbox[0][0])} 收齐：“{b.inbox[0][1].decode()}”')
    print(f'  线上同时“飞着”的位数（时延带宽积）= 1 Mbps × {us(prop)} = {1e6 * prop / 1e6:.0f} 位')

#>> 1
# ---------- 第 1 步 · 把 0 和 1 变成电压 ----------
# 线上没有“0”和“1”，只有高电压和低电压。一位切成两个半格，用不同的办法画出来。
def nrz(bits):
    """不归零：1 是高，0 是低。每一位两个半格一样"""
    out = []
    for b in bits:
        out += [1, 1] if b else [0, 0]
    return out


def manchester(bits):
    """曼彻斯特（以太网的约定）：每一位中间都跳一下；0 是高→低，1 是低→高"""
    out = []
    for b in bits:
        out += [0, 1] if b else [1, 0]
    return out


def diff_manchester(bits):
    """差分曼彻斯特：每一位中间都跳；位开头跳一下是 0，不跳是 1"""
    out, level = [], 1
    for b in bits:
        if b == 0:
            level = 1 - level              # 开头跳
        out += [level, 1 - level]
        level = 1 - level                  # 中间跳
    return out


def to_bits(data):
    return [(byte >> (7 - i)) & 1 for byte in data for i in range(8)]


def from_bits(bits):
    return bytes(sum(bits[i + k] << (7 - k) for k in range(8)) for i in range(0, len(bits) - 7, 8))


def wave(levels):
    """把电压画成一行字：高是 ‾，低是 _"""
    return ''.join('‾' if v else '_' for v in levels)


def fine(levels, per_half=10):
    """把每个半格拉长成 per_half 个小刻度：这就是线上的“电压随时间”"""
    return [v for v in levels for _ in range(per_half)]


def edges(sig):
    return [i for i in range(1, len(sig)) if sig[i] != sig[i - 1]]


def read_nrz(sig, drift, per_bit=20):
    """接收方的钟快了 drift：每一位它以为只有 per_bit × (1 − drift) 个刻度。
    在一位的正中间读；看到电压一跳，就知道到了一位的开头，重新对表。"""
    p, e = per_bit * (1 - drift), edges(sig)
    bits, t, k = [], p / 2, 0
    while t < len(sig):
        bits.append(sig[int(t)])
        while k < len(e) and e[k] <= t:
            k += 1
        if k < len(e) and e[k] < t + p:            # 下一位之前有一跳：照这一跳对表
            t = e[k] + p / 2
        else:                                      # 一长串一样的位，没有跳：只能照自己的钟数
            t += p
    return bits


def read_manchester(sig, drift, per_bit=20):
    """每一位中间都有一跳。找到这一跳，读它往哪边跳；下一跳应该在一位以后，在那附近找"""
    p, e = per_bit * (1 - drift), edges(sig)
    if not e:
        return []
    bits, cur = [], e[0]
    while True:
        bits.append(sig[cur])                      # 跳到高是 1，跳到低是 0
        near = [x for x in e if cur + 0.7 * p <= x <= cur + 1.3 * p]
        if not near:
            break
        cur = min(near, key=lambda x: abs(x - cur - p))
    return bits


def demo():
    bits = [0, 1, 0, 0, 0, 0, 0, 1]
    print('一个字节 01000001（字母 A）的三种画法：')
    print('  不归零      ', wave(nrz(bits)))
    print('  曼彻斯特    ', wave(manchester(bits)))
    print('  差分曼彻斯特', wave(diff_manchester(bits)))
    data = b'\x00\x00\x00\x00\x00\x00 OK'           # 前面一长串 0：不归零最怕这个
    sent = to_bits(data)
    for drift in (0.0, 0.01, 0.03, 0.06):
        a = read_nrz(fine(nrz(sent)), drift)[:len(sent)]
        b = read_manchester(fine(manchester(sent)), drift)[:len(sent)]
        ea = sum(x != y for x, y in zip(a, sent)) + abs(len(a) - len(sent))
        eb = sum(x != y for x, y in zip(b, sent)) + abs(len(b) - len(sent))
        print(f'接收方的钟快 {drift:.0%}：不归零读错 {ea:2} 位，曼彻斯特读错 {eb:2} 位')
    print('曼彻斯特每一位都跳一下，接收方跟着跳对表；代价是同样的位要跳两倍那么快。')

#>> 2
# ---------- 第 2 步 · 线有多快：带宽、噪声和两个公式 ----------
import math


def nyquist(hz, levels):
    """奈奎斯特：没有噪声时，每秒最多传 2 × 带宽 × log2(电平数) 位"""
    return 2 * hz * math.log2(levels)


def shannon(hz, snr_db):
    """香农：有噪声时，每秒最多传 带宽 × log2(1 + 信噪比) 位（信噪比要先从分贝换回倍数）"""
    return hz * math.log2(1 + 10 ** (snr_db / 10))


class NoisyWire(Wire):
    """会出错的线：每一位都有 ber 的可能被噪声翻过来"""
    def __init__(self, a, b, bps=1e6, meters=1000, ber=0.0, seed=1):
        super().__init__(a, b, bps, meters)
        self.ber = ber
        self.rng = random.Random(seed)
        self.flipped = 0

    def send(self, me, data):
        if self.ber:
            data = bytearray(data)
            for i in range(len(data)):
                for k in range(8):
                    if self.rng.random() < self.ber:
                        data[i] ^= 1 << k
                        self.flipped += 1
            data = bytes(data)
        return super().send(me, data)


LINKS = [('双绞线（教室里）', 100e6, 100, 1e-9), ('光纤（北京到上海）', 1e9, 1.2e6, 1e-12),
         ('无线（隔一堵墙）', 54e6, 30, 1e-5), ('同步卫星（一上一下）', 50e6, 7.2e7, 1e-7)]


def demo():
    print(f'电话线 3000 赫兹、两种电平，奈奎斯特上限 {nyquist(3000, 2):.0f} 位/秒；十六种电平 {nyquist(3000, 16):.0f} 位/秒')
    print(f'同一根线信噪比 30 分贝（一千倍），香农上限 {shannon(3000, 30):.0f} 位/秒：电平再多也超不过它')
    size = 1_000_000                                   # 一个 1 MB 的文件
    print(f'把一个 {size // 1000} KB 的文件送过四种线：')
    for name, bps, m, ber in LINKS:
        SIM.__init__()
        a, b = Host('甲'), Host('乙')
        w = NoisyWire(a, b, bps, m, ber, seed=7)
        start, tx, prop, done = a.send(bytes(size))
        SIM.run()
        print(f'  {name:<10} 发送 {us(tx):>12}  传播 {us(prop):>12}  共 {us(done):>12}  翻了 {w.flipped} 位')
    print('线越长，传播时延越大；线越快，发送时延越小。噪声会把 0 翻成 1，第 4 步要能发现它。')

#>> 3
# ---------- 第 3 步 · 帧：一段一段地发 ----------
# 线上是一长串字节。收的人怎么知道一段从哪儿开始、到哪儿结束？在两头放一个“旗子” 7E。
# 要是数据里本来就有 7E 呢？就在它前面放一个“转义” 7D，再把它改一改（PPP 的办法）。
FLAG, ESC = 0x7E, 0x7D


def stuff(payload):
    """字节填充：数据里的 7E、7D 都换成 7D 加（原字节 ^ 0x20）"""
    out = bytearray([FLAG])
    for x in payload:
        if x in (FLAG, ESC):
            out += bytes([ESC, x ^ 0x20])
        else:
            out.append(x)
    out.append(FLAG)
    return bytes(out)


def unstuff_stream(stream):
    """从一长串字节里切出一帧一帧"""
    frames, cur, inside, esc = [], bytearray(), False, False
    for x in stream:
        if x == FLAG:
            if inside and cur:
                frames.append(bytes(cur))
            cur, inside, esc = bytearray(), True, False
        elif inside:
            if esc:
                cur.append(x ^ 0x20)
                esc = False
            elif x == ESC:
                esc = True
            else:
                cur.append(x)
    return frames


def bit_stuff(bits):
    """比特填充（HDLC）：连着五个 1，后面塞一个 0，数据里就永远不会出现旗子 01111110"""
    out, run = [], 0
    for b in bits:
        out.append(b)
        run = run + 1 if b else 0
        if run == 5:
            out.append(0)
            run = 0
    return out


def bit_unstuff(bits):
    out, run, skip = [], 0, False
    for b in bits:
        if skip:
            skip = False
            run = 0
            continue
        out.append(b)
        run = run + 1 if b else 0
        if run == 5:
            skip = True
    return out


class FrameHost(Host):
    """收到的字节先堆起来，再按旗子切成帧"""
    def __init__(self, name):
        super().__init__(name)
        self.stream = bytearray()
        self.frames = []

    def send_frame(self, payload):
        return self.send(stuff(payload))

    def receive(self, data):
        self.stream += data
        self.frames = unstuff_stream(self.stream)


def demo():
    SIM.__init__()
    a, b = FrameHost('甲'), FrameHost('乙')
    Wire(a, b, bps=1e6, meters=100)
    msgs = ['第一帧'.encode(), bytes([0x41, 0x7E, 0x42, 0x7D, 0x43]), '最后一帧'.encode()]
    for m in msgs:
        a.send_frame(m)
    SIM.run()
    print('线上走的字节：', stuff(msgs[1]).hex(' ').upper(), '  ← 数据里的 7E、7D 前面都加了 7D')
    for i, f in enumerate(b.frames):
        print(f'乙切出第 {i + 1} 帧：{f.hex(" ").upper():<30} 和发的一样吗？{f == msgs[i]}')
    bits = [0, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0]
    s = bit_stuff(bits)
    print('比特填充：', ''.join(map(str, bits)), '→', ''.join(map(str, s)), '→ 去掉以后', ''.join(map(str, bit_unstuff(s))))

#>> 4
# ---------- 第 4 步 · 出错了吗：CRC ----------
# 每一帧末尾附上 4 个字节的“指纹”CRC-32。收的人重算一遍，对不上就扔掉。
def crc32(data):
    """一位一位地做模 2 除法（以太网用的生成多项式 04C11DB7，反着排是 EDB88320）"""
    crc = 0xFFFFFFFF
    for x in data:
        crc ^= x
        for _ in range(8):
            crc = (crc >> 1) ^ (0xEDB88320 if crc & 1 else 0)
    return crc ^ 0xFFFFFFFF


def checksum16(data):
    """互联网校验和：两个字节一组加起来，进位绕回来加，最后取反（IP、UDP、TCP 用它）"""
    if len(data) % 2:
        data += b'\x00'
    s = 0
    for i in range(0, len(data), 2):
        s += (data[i] << 8) | data[i + 1]
        s = (s & 0xFFFF) + (s >> 16)
    return ~s & 0xFFFF


def seal(payload):
    return payload + crc32(payload).to_bytes(4, 'big')


def check(frame):
    """返回 (对不对, 数据)"""
    body, tail = frame[:-4], frame[-4:]
    return crc32(body).to_bytes(4, 'big') == tail, body


class CRCHost(FrameHost):
    def __init__(self, name):
        super().__init__(name)
        self.good, self.bad = [], 0

    def send_frame(self, payload):
        return self.send(stuff(seal(payload)))

    def receive(self, data):
        super().receive(data)
        self.good, self.bad = [], 0
        for f in self.frames:
            ok, body = check(f) if len(f) >= 4 else (False, b'')
            if ok:
                self.good.append(body)
            else:
                self.bad += 1


def demo():
    import zlib
    print('自己算的 CRC-32 和 Python 自带的 zlib.crc32 一样吗？', crc32(b'xiaoxin') == zlib.crc32(b'xiaoxin'))
    print(f'“123456789” 的 CRC-32 = {crc32(b"123456789"):08X}（这是公认的检验值 CBF43926）')
    for ber in (1e-4, 1e-3):
        SIM.__init__()
        a, b = CRCHost('甲'), CRCHost('乙')
        w = NoisyWire(a, b, bps=1e6, meters=100, ber=ber, seed=3)
        sent = [f'第{i:03d}帧：小芯的网'.encode() for i in range(500)]
        for p in sent:
            a.send_frame(p)
        SIM.run()
        wrong = sum(1 for p in b.good if p not in sent)
        print(f'误码率 {ber}：线上翻了 {w.flipped} 位；乙收下 {len(b.good)} 帧，扔掉 {b.bad} 帧，'
              f'收下的里头错的 {wrong} 帧，丢了旗子没切出来的 {500 - len(b.good) - b.bad} 帧')
    print('CRC 只负责“发现”，不负责“改对”。扔掉的帧怎么办？下一步：重发。')

#>> 5
# ---------- 第 5 步 · 丢了就重发：停等、回退 N、选择重传 ----------
# 为了看清楚，这一步不再一个字节一个字节地模拟，只看“一帧什么时候到、到没到”。
class Link:
    """一条会丢帧的线：发一帧要 t_frame 微秒，走过去要 t_prop 微秒，loss 是丢掉的可能"""
    def __init__(self, t_frame, t_prop, loss, seed=5):
        self.t_frame, self.t_prop, self.loss = t_frame, t_prop, loss
        self.rng = random.Random(seed)
        self.free = 0.0

    def send(self, deliver, *msg, ack=False):
        start = max(SIM.now, self.free) if not ack else SIM.now
        t = self.t_frame if not ack else self.t_frame / 20      # 确认帧很短
        if not ack:
            self.free = start + t
        if self.rng.random() >= self.loss:
            SIM.at(start + t + self.t_prop, deliver, *msg)
        return start + t


def arq(kind, n=200, W=7, t_frame=100.0, t_prop=500.0, loss=0.1, seed=5):
    """用 kind（'stop' / 'gbn' / 'sr'）把 n 帧可靠地送过去。返回 (总时间, 发了几次, 信道利用率)"""
    SIM.__init__()
    fwd, back = Link(t_frame, t_prop, loss, seed), Link(t_frame, t_prop, loss, seed + 1)
    if kind == 'stop':
        W = 1
    timeout = 2 * (t_frame + t_prop) + 50
    st = {'base': 0, 'next': 0, 'sent': 0, 'expect': 0, 'acked': set(), 'got': set(), 'timer': {}}

    def pump():
        while st['next'] < n and st['next'] < st['base'] + W:
            transmit(st['next'])
            st['next'] += 1

    def transmit(i):
        st['sent'] += 1
        end = fwd.send(on_frame, i)
        st['timer'][i] = end + timeout
        SIM.at(end + timeout, on_timeout, i, end + timeout)

    def on_timeout(i, when):
        if st['timer'].get(i) != when or i < st['base'] or i in st['acked']:
            return
        if kind == 'sr':
            transmit(i)                        # 只重发这一帧
        else:
            for k in range(st['base'], st['next']):
                transmit(k)                    # 从没确认的那一帧起，全部重发

    def on_frame(i):
        if kind == 'sr':
            if i < st['expect'] + W:
                st['got'].add(i)
                while st['expect'] in st['got']:
                    st['expect'] += 1
            back.send(on_ack, i, ack=True)     # 每一帧单独确认
        else:
            if i == st['expect']:
                st['expect'] += 1
            back.send(on_ack, st['expect'] - 1, ack=True)   # 累积确认：这一帧以前的都收到了

    def on_ack(a):
        if kind == 'sr':
            st['acked'].add(a)
            while st['base'] in st['acked']:
                st['base'] += 1
        elif a >= st['base']:
            st['base'] = a + 1
        pump()

    pump()
    SIM.run()
    total = SIM.now
    return total, st['sent'], n * t_frame / total


def demo():
    t_frame, t_prop = 100.0, 500.0
    print(f'一帧发 {t_frame:.0f} 微秒，走过去 {t_prop:.0f} 微秒；一共送 200 帧')
    print(f'{"":14}{"丢帧率":>6}{"发了几次":>8}{"总时间":>14}{"利用率":>8}{"公式（不丢时）":>14}')
    for loss in (0.0, 0.1, 0.3):
        for kind, W, name in (('stop', 1, '停等'), ('gbn', 7, '回退 N（窗口 7）'), ('sr', 7, '选择重传（7）'), ('gbn', 13, '回退 N（窗口 13）')):
            total, sent, u = arq(kind, W=W, loss=loss)
            f = min(1, W * t_frame / (t_frame + 2 * t_prop))
            print(f'{name:<14}{loss:>6.0%}{sent:>8}{us(total):>14}{u:>8.1%}{f:>14.1%}')
    print('窗口要多大才能让线一直忙？W ≥ (发一帧 + 两倍传播) ÷ 发一帧 = (100 + 1000) ÷ 100 = 11。')

#>> 6
# ---------- 第 6 步 · 一根线大家用：抢着说话 ----------
# 早年的以太网是一根粗电缆，所有机器都挂在上面。两台同时说话，信号叠在一起，谁也听不清：冲突。
SLOT = 51.2                           # 10 Mbps 以太网的争用期：512 位的时间，51.2 微秒


class Bus:
    """一根大家共用的线。每台机器发完一帧，歇一会儿又想发下一帧；想发的时候按规矩（kind）去抢"""
    TAU = SLOT / 2                        # 信号从线这头走到那头要多久（一来一回正好是一个争用期）

    def __init__(self, n, kind, load, frame_slots=10, seed=11, until=200000.0):
        self.n, self.kind = n, kind
        self.frame = frame_slots * SLOT            # 一帧占多少时间
        self.gap = n * self.frame / load           # 每台歇多久（平均）：load 是“大家想发的”是线能送的几倍
        self.rng = random.Random(seed)
        self.until = until
        self.on = []                               # 线上正在说的：[机器, 开始, 结束, 撞了没有]
        self.ok = self.coll = 0
        self.tries = [0] * n

    def start(self):
        for i in range(self.n):
            SIM.at(self.rng.expovariate(1 / self.gap), self.want, i)
        SIM.run(self.until)
        return self.ok * self.frame / self.until

    def want(self, i):
        if SIM.now > self.until:
            return
        if self.kind != 'aloha':                   # 先听：听得到的（信号已经传过来的）有人在说，就等他说完
            heard = [t for t in self.on if t[1] + self.TAU <= SIM.now < t[2]]
            if heard:
                SIM.at(max(t[2] for t in heard), self.want, i)
                return
        self.talk(i)

    def talk(self, i):
        me = [i, SIM.now, SIM.now + self.frame, False]
        for t in self.on:
            if t[2] > SIM.now:                     # 两段话叠在一起：撞了
                t[3] = me[3] = True
        if me[3] and self.kind == 'cd':            # 边说边听：大约 TAU 以后两边都发现了，马上闭嘴
            stop = SIM.now + self.TAU
            for t in self.on:
                if t[3] and t[2] > stop:
                    t[2] = stop
            me[2] = stop
        self.on.append(me)
        SIM.at(me[2], self.done, me)

    def done(self, t):
        if t in self.on:
            self.on.remove(t)
        i = t[0]
        if t[3]:
            self.coll += 1
            self.tries[i] = min(self.tries[i] + 1, 10)
            r = self.rng.randrange(2 ** self.tries[i])   # 二进制指数退避：第 k 次撞，从 0 到 2^k − 1 里挑一个
            SIM.after(r * SLOT, self.want, i)
        else:
            self.ok += 1
            self.tries[i] = 0
            SIM.after(self.rng.expovariate(1 / self.gap), self.want, i)


def demo():
    print('五台机器共用一根线，每台都很忙（想发的帧比线能送的多）：')
    print(f'{"规矩":<22}{"送成的帧":>8}{"冲突次数":>8}{"线的有效利用":>12}')
    for kind, name in (('aloha', 'ALOHA（想说就说）'), ('csma', 'CSMA（先听后说）'), ('cd', 'CSMA/CD（边说边听）')):
        SIM.__init__()
        bus = Bus(5, kind, load=2.0)
        u = bus.start()
        print(f'{name:<22}{bus.ok:>8}{bus.coll:>8}{u:>12.1%}')
    print('冲突的帧要重发；退避的范围每冲突一次翻一倍，所以越挤越会自己散开。')
    print(f'最短帧长：来回一趟的时间里必须还没发完，10 Mbps × 51.2 微秒 = {10e6 * SLOT / 1e6:.0f} 位 = 64 字节。')

#>> 7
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

#>> 8
# ---------- 第 8 步 · IP 分组：能跨过好几个局域网的信封 ----------
# MAC 地址只在一个局域网里管用。IP 地址分成“哪个网”和“网里第几台”，路由器只看前一半就知道往哪儿送。
# IPv4 首部 20 字节：版本和首部长度、服务类型、总长度、标识、标志和片偏移、TTL、协议、首部校验和、源地址、目的地址。
IP_HDR = 20


def ip_aton(s):
    return bytes(int(x) for x in s.split('.'))


def ip_ntoa(b):
    return '.'.join(str(x) for x in b)


def ip_int(s):
    return int.from_bytes(ip_aton(s), 'big')


def ip_str(n):
    return ip_ntoa(n.to_bytes(4, 'big'))


def ip_packet(src, dst, proto, payload, ttl=64, ident=0, df=0, mf=0, offset=0):
    total = IP_HDR + len(payload)
    h = (bytes([0x45, 0]) + total.to_bytes(2, 'big') + ident.to_bytes(2, 'big')
         + ((df << 14) | (mf << 13) | offset).to_bytes(2, 'big') + bytes([ttl, proto]) + b'\0\0'
         + ip_aton(src) + ip_aton(dst))
    h = h[:10] + checksum16(h).to_bytes(2, 'big') + h[12:]          # 第 4 步的互联网校验和
    return h + payload


def ip_parse(pkt):
    total = int.from_bytes(pkt[2:4], 'big')
    fo = int.from_bytes(pkt[6:8], 'big')
    return {'ver': pkt[0] >> 4, 'ihl': pkt[0] & 15, 'total': total, 'ident': int.from_bytes(pkt[4:6], 'big'),
            'df': (fo >> 14) & 1, 'mf': (fo >> 13) & 1, 'offset': fo & 0x1FFF, 'ttl': pkt[8], 'proto': pkt[9],
            'src': ip_ntoa(pkt[12:16]), 'dst': ip_ntoa(pkt[16:20]), 'ok': checksum16(pkt[:20]) == 0,
            'data': pkt[20:total]}


def set_ttl(pkt, ttl):
    """路由器每转一次，TTL 减 1；首部变了，校验和要重算"""
    h = bytearray(pkt[:20])
    h[8] = ttl
    h[10:12] = b'\0\0'
    h[10:12] = checksum16(bytes(h)).to_bytes(2, 'big')
    return bytes(h) + pkt[20:]


def fragment(pkt, mtu):
    """包比下一段线的 MTU 大，就切成几片；每片的数据长度（最后一片除外）必须是 8 的倍数"""
    if len(pkt) <= mtu:
        return [pkt]
    p = ip_parse(pkt)
    if p['df']:
        return None                                 # 不许分片：只能扔掉（第 10 步会回一个 ICMP）
    room = (mtu - IP_HDR) // 8 * 8
    out = []
    for i in range(0, len(p['data']), room):
        chunk = p['data'][i:i + room]
        mf = 1 if i + room < len(p['data']) else p['mf']
        out.append(ip_packet(p['src'], p['dst'], p['proto'], chunk, p['ttl'], p['ident'], 0, mf, p['offset'] + i // 8))
    return out


def reassemble(frags):
    """目的主机按标识收齐所有片，按片偏移排好，拼回去"""
    ps = sorted((ip_parse(f) for f in frags), key=lambda p: p['offset'])
    data, at = b'', 0
    for p in ps:
        if p['offset'] * 8 != at:
            return None                             # 中间缺了一片
        data += p['data']
        at += len(p['data'])
    if ps[-1]['mf']:
        return None                                 # 最后一片还没到
    return data


def demo():
    pkt = ip_packet('10.0.1.10', '10.0.2.20', 253, '你好，丙'.encode(), ident=7)
    p = ip_parse(pkt)
    print('一个 IP 分组的首部（20 字节）：', pkt[:20].hex(' '))
    print(f"  版本 {p['ver']}  首部长 {p['ihl']}×4={p['ihl'] * 4} 字节  总长 {p['total']}  标识 {p['ident']}  TTL {p['ttl']}"
          f"  协议 {p['proto']}  {p['src']} → {p['dst']}  校验和对吗？{p['ok']}")
    big = ip_packet('10.0.1.10', '10.0.2.20', 17, bytes(3980), ident=42)
    frags = fragment(big, 1500)
    print(f'一个总长 {len(big)} 字节的分组，要过 MTU 1500 的线，切成 {len(frags)} 片：')
    for f in frags:
        q = ip_parse(f)
        print(f"  总长 {q['total']:4}  数据 {len(q['data']):4}  片偏移 {q['offset']:3}（= {q['offset'] * 8} 字节）  MF {q['mf']}")
    print('  拼回去和原来一样吗？', reassemble(frags) == bytes(3980), '  少一片还能拼吗？', reassemble(frags[:2]) is not None)
    print('  再过一段 MTU 576 的线：第一片又切成', len(fragment(frags[0], 576)), '片（片偏移接着原来的往下数）')

#>> 9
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

#>> 10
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

#>> 11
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

#>> 12
# ---------- 第 12 步 · 距离向量：只听邻居的 ----------
# 从这一步起，路由协议只看“谁和谁相连”，不再一个字节一个字节地模拟。时间单位换成秒。
INF = 16                                  # RIP 里 16 就是“到不了”


class Rip:
    def __init__(self, name):
        self.name, self.nbrs, self.table = name, set(), {name: (0, name)}

    def vector_for(self, nbr, poison):
        """发给邻居 nbr 的那份距离表；毒性逆转：从 nbr 那儿学来的路，告诉它“我到不了”"""
        return {d: (INF if poison and nh == nbr and d != self.name else c) for d, (c, nh) in self.table.items()}

    def hear(self, nbr, vec):
        changed = False
        for d, c in vec.items():
            new = min(INF, c + 1)
            cur = self.table.get(d)
            if cur is None or cur[1] == nbr or new < cur[0]:
                if cur != (new, nbr):
                    self.table[d] = (new, nbr)
                    changed = True
        return changed


def rip_net(edges):
    rs = {}
    for x, y in edges:
        rs.setdefault(x, Rip(x)).nbrs.add(y)
        rs.setdefault(y, Rip(y)).nbrs.add(x)
    return rs


def rip_run(rs, until, poison=False, period=30.0, fail=None, watch=None):
    """每台路由器每 30 秒把自己的表发给所有邻居。fail = (时刻, x, y)：那时 x—y 断了"""
    SIM.__init__()
    rnd = random.Random(12)
    hist = []

    def tick(r):
        for n in list(r.nbrs):
            SIM.after(0.01, deliver, rs[n], r.name, r.vector_for(n, poison))
        SIM.after(period + rnd.uniform(-1, 1), tick, r)

    def deliver(r, frm, vec):
        if frm in r.nbrs and r.hear(frm, vec) and watch:
            hist.append((SIM.now, watch[0] == r.name and r.table.get(watch[1])))

    def cut(x, y):
        for a, b in ((x, y), (y, x)):
            rs[a].nbrs.discard(b)
            for d, (c, nh) in list(rs[a].table.items()):
                if nh == b:
                    rs[a].table[d] = (INF, b)
    for r in rs.values():
        SIM.at(rnd.uniform(0, 2), tick, r)
    if fail:
        SIM.at(fail[0], cut, fail[1], fail[2])
    SIM.run(until)
    return hist


def demo():
    edges = [('A', 'B'), ('B', 'C'), ('C', 'D'), ('A', 'E'), ('E', 'D'), ('B', 'E')]
    rs = rip_net(edges)
    rip_run(rs, 200)
    print('五台路由器跑 200 秒以后，A 的路由表：' + '  '.join(f'{d}:{c} 跳经 {nh}' for d, (c, nh) in sorted(rs['A'].table.items())))
    for poison in (False, True):
        rs = rip_net([('A', 'B'), ('B', 'C')])
        hist = rip_run(rs, 900, poison=poison, fail=(100, 'B', 'C'), watch=('A', 'C'))
        seq = [f'{t:.0f}s:{v[0]}' for t, v in hist if v and t > 100]
        print(f'A—B—C 一条线，第 100 秒 B—C 断了。{"毒性逆转" if poison else "不加任何办法"}：A 到 C 的距离 ' + ' → '.join(seq[:16]))

#>> 13
# ---------- 第 13 步 · 链路状态：每人一张全图 ----------
class Ospf:
    def __init__(self, name):
        self.name, self.links, self.lsdb, self.seq = name, {}, {}, 0
        self.table, self.dirty, self.sent = {}, False, 0

    def lsa(self):
        self.seq += 1
        return (self.name, self.seq, dict(self.links))

    def spf(self):
        """迪杰斯特拉：以自己为起点，算出到每台路由器的最短距离和第一跳（《链与树》第十八章）"""
        dist, first, done = {self.name: 0}, {self.name: None}, set()
        heap = [(0, self.name)]
        while heap:
            d, u = heapq.heappop(heap)
            if u in done:
                continue
            done.add(u)
            for v, c in self.lsdb.get(u, (0, {}))[1].items():
                if u not in self.lsdb.get(v, (0, {}))[1]:
                    continue                          # 两边都说相连，才算这条线是通的
                if d + c < dist.get(v, 1e18):
                    dist[v] = d + c
                    first[v] = v if u == self.name else first[u]
                    heapq.heappush(heap, (d + c, v))
        self.table = {v: (dist[v], first[v]) for v in dist if v != self.name}


def ospf_net(edges):
    rs = {}
    for x, y, c in edges:
        rs.setdefault(x, Ospf(x)).links[y] = c
        rs.setdefault(y, Ospf(y)).links[x] = c
    return rs


def ospf_run(rs, events=(), hop=0.005, spf_delay=0.05):
    """每台路由器把自己的“链路状态通告”泛洪给所有人；谁的表变了，过 50 毫秒重算一次最短路"""
    SIM.__init__()
    stamp = {}

    def flood(r, msg, frm):
        name, seq, links = msg
        if r.lsdb.get(name, (0,))[0] >= seq:
            return                                    # 旧的或者见过的：不转
        r.lsdb[name] = (seq, links)
        for n in r.links:
            if n != frm:
                r.sent += 1
                SIM.after(hop, flood, rs[n], msg, r.name)
        if not r.dirty:
            r.dirty = True
            SIM.after(spf_delay, recompute, r)

    def recompute(r):
        r.dirty = False
        old = dict(r.table)
        r.spf()
        if r.table != old:
            stamp[r.name] = SIM.now

    def originate(r):
        flood(r, r.lsa(), None)

    def cut(x, y):
        rs[x].links.pop(y, None)
        rs[y].links.pop(x, None)
        originate(rs[x])
        originate(rs[y])
    for r in rs.values():
        SIM.at(0, originate, r)
    for t, x, y in events:
        SIM.at(t, cut, x, y)
    SIM.run()
    return stamp


def demo():
    edges = [('A', 'B', 2), ('B', 'C', 3), ('C', 'D', 1), ('A', 'E', 6), ('E', 'D', 2), ('B', 'E', 1), ('E', 'F', 4), ('D', 'F', 5)]
    rs = ospf_net(edges)
    ospf_run(rs)
    show = lambda: '  '.join(f'{d}:{c} 经 {nh}' for d, (c, nh) in sorted(rs['A'].table.items()))
    print('开始时 A 的表：' + show())
    print('一共发了', sum(r.sent for r in rs.values()), '份通告')
    rs = ospf_net(edges)
    stamp = ospf_run(rs, events=[(10, 'B', 'E')])
    print('第 10 秒 B—E 断了以后 A 的表：' + show())
    late = max(t for t in stamp.values())
    print(f'所有路由器在 {late - 10:.3f} 秒之内都改好了（RIP 要好几个 30 秒）')

#>> 14
# ---------- 第 14 步 · 自治系统之间：路径向量和规矩 ----------
# 互联网是几万个“自治系统”（AS）连成的。AS 之间不只看远近，更看生意：
# 客户付钱给提供者；对等的两家互不收钱。路由先挑客户给的，再挑对等的，最后才走提供者。
CUSTOMER, PEER, PROVIDER = 3, 2, 1


class AS:
    def __init__(self, n):
        self.n, self.rel, self.best, self.rpki = n, {}, {}, False

    def pick(self, cands):
        """先比关系（客户 > 对等 > 提供者），再比路径长短，最后比邻居的号码"""
        return max(cands, key=lambda r: (self.rel[r[0]] if r[0] in self.rel else 9, -len(r[1]), -r[0]))


def bgp_run(ases, announces, roa=None):
    """announces = [(AS 号, 前缀)]。roa：前缀 → 合法的起源 AS（开了 RPKI 的 AS 会丢掉起源不对的）"""
    for a in ases.values():
        a.best, a.heard = {}, {}
    q = deque()
    for n, pfx in announces:
        a = ases[n]
        a.best[pfx] = (n, (n,))
        q.append((n, pfx))
    rejected = 0
    while q:
        n, pfx = q.popleft()
        a = ases[n]
        frm, path = a.best[pfx]
        learned = CUSTOMER if frm == n else a.rel[frm]
        for m, r in a.rel.items():
            if learned != CUSTOMER and r != CUSTOMER:
                continue                              # 从对等或提供者学来的，只告诉自己的客户
            b = ases[m]
            if m in path:
                rejected += 1                         # 路径里已经有自己：成环了，不要
                continue
            if b.rpki and roa and pfx in roa and path[-1] != roa[pfx]:
                continue
            b.heard.setdefault(pfx, {})[n] = (n, (m,) + path)
            new = b.pick(list(b.heard[pfx].values()) + ([b.best[pfx]] if b.best.get(pfx, (None,))[0] == m else []))
            if b.best.get(pfx) != new:
                b.best[pfx] = new
                q.append((m, pfx))
    return rejected


def as_net():
    ases = {n: AS(n) for n in (100, 200, 300, 400, 500, 600, 666)}

    def prov(p, c):
        ases[p].rel[c] = CUSTOMER
        ases[c].rel[p] = PROVIDER

    def peer(x, y):
        ases[x].rel[y] = PEER
        ases[y].rel[x] = PEER
    peer(200, 300)
    prov(200, 400)
    prov(300, 500)
    prov(400, 100)
    prov(500, 600)
    prov(500, 666)
    prov(400, 600)
    return ases


def route_for(a, ip):
    """数据走哪条路：所有能匹配的前缀里挑最长的"""
    best = None
    for pfx, r in a.best.items():
        net, l = pfx.split('/')
        if in_net(ip, net, int(l)) and (best is None or int(l) > best[0]):
            best = (int(l), r)
    return best and best[1][1]


def demo():
    ases = as_net()
    rej = bgp_run(ases, [(100, '198.51.100.0/22')])
    print('AS100 宣告 198.51.100.0/22，各家选的路（AS 路径，从自己到起源）：')
    for n in (200, 300, 400, 500, 600, 666):
        print(f'  AS{n}：' + ' → '.join(map(str, ases[n].best['198.51.100.0/22'][1])))
    print('因为路径里已经有自己而拒收的通告：', rej, '次')
    ases = as_net()
    bgp_run(ases, [(100, '198.51.100.0/22'), (666, '198.51.100.0/24')])
    hit = [n for n in (200, 300, 400, 500, 600) if route_for(ases[n], '198.51.100.9')[-1] == 666]
    print('AS666 冒充宣告更具体的 198.51.100.0/24：去 198.51.100.9 的流量被它劫走的 AS：', hit)
    for checkers in ((300,), (300, 500)):
        ases = as_net()
        for n in checkers:
            ases[n].rpki = True
        bgp_run(ases, [(100, '198.51.100.0/22'), (666, '198.51.100.0/24')], roa={'198.51.100.0/24': 100})
        hit = [n for n in (200, 300, 400, 500, 600) if route_for(ases[n], '198.51.100.9')[-1] == 666]
        print('只有 ' + '、'.join(f'AS{n}' for n in checkers) + ' 开了 RPKI（只认 AS100 是起源），还被劫走的：', hit)


#>> 15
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

#>> 16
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

#>> 17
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

#>> 18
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

#>> 19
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

#>> 20
# ---------- 第 20 步 · 套接字编程：从模拟器到真的 Mac ----------
# 前面几步，程序向我们自己写的内核 yield ('socket', 'tcp')；真的 Mac 上，Python 的 socket 模块
# 做的是同一件事：每个函数都变成一次系统调用，交给 macOS 的内核（XNU）里真正的 TCP/IP 协议栈。
import socket
import threading

SAME = [('socket', "socket.socket(AF_INET, SOCK_STREAM 或 SOCK_DGRAM)"), ('bind', 's.bind((地址, 端口))'),
        ('listen', 's.listen()'), ('accept', 'c, addr = s.accept()'), ('connect', 's.connect((地址, 端口))'),
        ('send', 'c.sendall(数据)'), ('recv', 'c.recv(最多几个字节)'), ('sendto / recvfrom', 's.sendto(数据, 地址) / s.recvfrom(n)'),
        ('close', 'c.close()')]


def real_tcp_echo():
    """在本机 127.0.0.1 上开一个真的 TCP 回声服务器，再用真的客户端连上去"""
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('127.0.0.1', 0))                    # 端口写 0：让内核随便挑一个空闲的
    srv.listen()
    port = srv.getsockname()[1]

    def serve():
        c, addr = srv.accept()
        with c:
            while True:
                d = c.recv(1024)
                if not d:
                    break
                c.sendall(b'echo ' + d)
        srv.close()
    th = threading.Thread(target=serve)
    th.start()
    cli = socket.create_connection(('127.0.0.1', port), timeout=5)
    out = []
    for w in ('你好', '小芯'):
        cli.sendall(w.encode())
        out.append(cli.recv(1024).decode())
    mine, peer = cli.getsockname(), cli.getpeername()
    cli.close()
    th.join(5)
    return port, out, mine, peer


def real_udp():
    a = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    a.bind(('127.0.0.1', 0))
    b = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    b.settimeout(5)
    b.sendto(b'ping', a.getsockname())
    d, addr = a.recvfrom(100)
    a.sendto(b'pong ' + d, addr)
    r = b.recvfrom(100)[0]
    a.close()
    b.close()
    return r


def demo():
    print('模拟器里的系统调用，和真的 Python socket：')
    for x, y in SAME:
        print(f'  yield ({x!r:<22} …)   ↔   {y}')
    try:
        port, out, mine, peer = real_tcp_echo()
        print(f'真的 TCP：服务器在 127.0.0.1:{port}，客户端从 {mine[0]}:{mine[1]} 连过去，收到 {out}')
        print('真的 UDP：', real_udp())
    except OSError as e:
        print('这台机器上不让开套接字：', e)
    a, b, c = lan3(['甲', '乙', '丙'])
    kern(a).trace = False
    log_lines = []

    def server():
        s = yield ('socket', 'tcp')
        yield ('listen', s, 7)
        while True:
            conn = yield ('accept', s)
            spawn(a, handle(conn), '服务员')          # 每来一个客人，开一个新的“服务员”进程

    def handle(conn):
        while True:
            d = yield ('recv', conn)
            if not d:
                yield ('close', conn)
                return
            yield ('send', conn, d.upper())

    def client(name, words):
        s = yield ('socket', 'tcp')
        conn = yield ('connect', s, ('10.0.0.1', 7))
        conn.trace = False
        for w in words:
            yield ('send', conn, w)
            r = yield ('recv', conn)
            log_lines.append(f'{SIM.now:8.1f} 微秒  {name} 收到 {r.decode()}')
        yield ('close', conn)
    spawn(a, server())
    spawn(b, client('乙', [b'hello', b'tcp']))
    spawn(c, client('丙', [b'xiaoxin', b'net']))
    SIM.run()
    print('模拟器里的并发服务器：一个进程接客，每个客人一个服务员进程')
    print('\n'.join(log_lines))

#>> 21
# ---------- 第 21 步 · 聊天室：好几个人一起连、select、自己定协议 ----------
# 协议（一行一条，以换行结束，字是 UTF-8）：
#   客户 → 服务器：NICK 名字 / SAY 一句话 / QUIT
#   服务器 → 客户：*** 某某 进来了 / <某某> 一句话 / *** 某某 走了
# 服务器只用一个进程：select 一次等好几个套接字，谁有动静就处理谁。
import selectors


def _sys_select(self, p, socks):
    def ready(s):
        if isinstance(s, Conn):                       # 先判断是不是连接（服务器那边的连接也记着自己的监听者）
            return bool(s.rcvbuf) or s.eof or s.state == 'CLOSED'
        if hasattr(s, 'listener'):
            return bool(s.listener.backlog)
        return bool(s.rq)
    return self.block(p, lambda: [s for s in socks if ready(s)] or BLOCK)


Kernel.sys_select = _sys_select


def lines(buf):
    """从收到的字节里切出完整的行（TCP 是字节流，一次 recv 可能是半行，也可能是好几行）"""
    out = []
    while b'\n' in buf:
        i = buf.index(b'\n')
        out.append(bytes(buf[:i]).decode())
        del buf[:i + 1]
    return out


def chat_server(m):
    s = yield ('socket', 'tcp')
    yield ('listen', s, 6667)
    names, bufs, members = {}, {}, []
    while True:
        ready = yield ('select', [s] + members)
        for r in ready:
            if r is s:
                c = yield ('accept', s)
                c.trace = False
                members.append(c)
                bufs[c] = bytearray()
                continue
            d = yield ('recv', r)
            if not d:
                members.remove(r)
                if r in names:
                    for o in members:
                        yield ('send', o, f'*** {names[r]} 走了\n'.encode())
                yield ('close', r)
                continue
            bufs[r] += d
            for ln in lines(bufs[r]):
                cmd, _, rest = ln.partition(' ')
                if cmd == 'NICK':
                    names[r] = rest
                    msg = f'*** {rest} 进来了'
                elif cmd == 'SAY':
                    msg = f'<{names.get(r, "?")}> {rest}'
                elif cmd == 'QUIT':
                    yield ('close', r)
                    continue
                else:
                    continue
                for o in members:
                    yield ('send', o, (msg + '\n').encode())


def chat_client(m, nick, plan, screen):
    s = yield ('socket', 'tcp')
    c = yield ('connect', s, ('10.0.0.1', 6667))
    c.trace = False
    buf = bytearray()
    yield ('send', c, f'NICK {nick}\n'.encode())
    for wait, text in plan:
        yield ('sleep', wait)
        if text is None:
            yield ('close', c)
            break
        yield ('send', c, f'SAY {text}\n'.encode())
        while c.rcvbuf:
            buf += yield ('recv', c)
            screen += [f'{nick} 的屏幕：{x}' for x in lines(buf)]
    while True:
        d = yield ('recv', c)
        if not d:
            break
        buf += d
        screen += [f'{nick} 的屏幕：{x}' for x in lines(buf)]


def real_chat():
    """同样的协议，用真的 selectors 在本机跑一遍：一个服务器线程、两个客户"""
    sel = selectors.DefaultSelector()
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('127.0.0.1', 0))
    srv.listen()
    srv.setblocking(False)
    sel.register(srv, selectors.EVENT_READ)
    port, stop = srv.getsockname()[1], threading.Event()
    names, bufs = {}, {}

    def serve():
        while not stop.is_set():
            for key, _ in sel.select(timeout=0.05):
                sk = key.fileobj
                if sk is srv:
                    c, _ = srv.accept()
                    c.setblocking(False)
                    sel.register(c, selectors.EVENT_READ)
                    bufs[c] = bytearray()
                    continue
                try:
                    d = sk.recv(4096)
                except ConnectionError:
                    d = b''
                if not d:
                    sel.unregister(sk)
                    sk.close()
                    continue
                bufs[sk] += d
                for ln in lines(bufs[sk]):
                    cmd, _, rest = ln.partition(' ')
                    if cmd == 'NICK':
                        names[sk], msg = rest, f'*** {rest} 进来了'
                    else:
                        msg = f'<{names.get(sk, "?")}> {rest}'
                    for k2 in list(sel.get_map().values()):
                        if k2.fileobj is not srv:
                            k2.fileobj.sendall((msg + '\n').encode())
        sel.close()
        srv.close()
    th = threading.Thread(target=serve)
    th.start()
    a = socket.create_connection(('127.0.0.1', port), timeout=5)
    b = socket.create_connection(('127.0.0.1', port), timeout=5)
    a.sendall('NICK 小格\n'.encode())
    b.sendall('NICK 豆子\n'.encode())
    a.sendall('SAY 来挖矿吗\n'.encode())
    import time
    time.sleep(0.3)
    got = b.recv(4096).decode().strip().split('\n')
    a.close()
    b.close()
    stop.set()
    th.join(5)
    return got


def demo():
    a, b, c, d = lan3(['服务器', '小格', '豆子', '阿浪'], delay=50)
    kern(a).trace = False
    screen = []
    spawn(a, chat_server(a))
    spawn(b, chat_client(b, '小格', [(1000, '大家好'), (3000, '一起挖矿吗？'), (6000, None)], screen))
    spawn(c, chat_client(c, '豆子', [(2000, '好啊'), (4000, '我带镐子')], screen))
    spawn(d, chat_client(d, '阿浪', [(2500, '我也来')], screen))
    SIM.run()
    print('\n'.join(x for x in screen if x.startswith('豆子')))
    print(f'（三个人的屏幕上一共显示了 {len(screen)} 行）')
    try:
        print('用真的套接字在本机跑同一个协议，豆子收到：', real_chat())
    except OSError as e:
        print('这台机器上不让开套接字：', e)


#>> 22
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


#>> 23
# ---------- 第 23 步 · HTTP：一问一答的网页 ----------
# HTTP/1.1 是一行一行的文字：请求行、几行首部、一个空行，后面是内容。
# Web 服务器跑在 www.island.test（10.0.0.10）的 80 号端口上，用的是第 16—19 步写的 TCP。
import re

ISLAND_TXT = '\n'.join([
    '~~~~~~~~~~~~~~~~',
    '~~....T...::~~~~',
    '~..T.....#..:~~~',
    '~....##.....T.~~',
    '~.T........#..:~',
    '~...:..T.......~',
    '~~..##.....T..~~',
    '~~~.....T....~~~',
    '~~~~~..::...~~~~',
    '~~~~~~~~~~~~~~~~'])
SITE = {
    '/': ('text/html; charset=utf-8', '<h1>方格岛</h1>\n<p><a href="/map.txt">地图</a></p>\n'
          '<img src="/duck.png"><img src="/tree.png"><img src="/stone.png">\n'.encode()),
    '/map.txt': ('text/plain; charset=utf-8', ISLAND_TXT.encode()),
    '/duck.png': ('image/png', bytes(i % 251 for i in range(2600))),    # 假装是图片：一串字节
    '/tree.png': ('image/png', bytes(i % 241 for i in range(1800))),
    '/stone.png': ('image/png', bytes(i % 233 for i in range(900))),
}
MOVED = {'/old': '/'}
REASON = {200: 'OK', 301: 'Moved Permanently', 400: 'Bad Request', 404: 'Not Found'}


def town_known(spec, delays=None):
    """和 town 一样，只是大家先互相认识（ARP 缓存填好），量时间时不把问 MAC 算进去"""
    ms = town(spec, delays)
    for m in ms.values():
        m.arp = {o.if0.ip: o.if0.mac for o in ms.values() if o is not m}
    return ms


def http_parse_req(raw):
    head = raw.split(b'\r\n\r\n')[0].decode()
    first, *rest = head.split('\r\n')
    method, path, ver = first.split(' ')
    h = {}
    for ln in rest:
        k, _, v = ln.partition(':')
        h[k.strip().lower()] = v.strip()
    return method, path, ver, h


def http_respond(raw):
    """一个请求（字节）→ 一个回答（字节），以及回答完要不要关掉连接"""
    try:
        method, path, ver, h = http_parse_req(raw)
    except ValueError:
        return b'HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\nConnection: close\r\n\r\n', True
    jar = dict(x.split('=', 1) for x in h.get('cookie', '').split('; ') if '=' in x)
    extra = [('Set-Cookie', 'visits=%d' % (int(jar.get('visits', 0)) + 1))]   # 服务器记不住人，让浏览器替它记
    if path in MOVED:
        code, ctype, body = 301, 'text/plain; charset=utf-8', b'moved'
        extra.append(('Location', MOVED[path]))
    elif path in SITE:
        code, (ctype, body) = 200, SITE[path]
    else:
        code, ctype, body = 404, 'text/html; charset=utf-8', '<h1>404 这里什么也没有</h1>'.encode()
    close = ver == 'HTTP/1.0' or h.get('connection', '').lower() == 'close'
    hs = [('Content-Type', ctype), ('Content-Length', str(len(body)))] + extra + ([('Connection', 'close')] if close else [])
    head = f'HTTP/1.1 {code} {REASON[code]}\r\n' + ''.join(f'{k}: {v}\r\n' for k, v in hs) + '\r\n'
    return head.encode() + (b'' if method == 'HEAD' else body), close


def http_server(port=80):
    s = yield ('socket', 'tcp')
    yield ('listen', s, port)
    while True:
        c = yield ('accept', s)
        c.trace = False
        spawn(c.k.m, http_conn(c))                     # 每个连接一个“服务员”进程


def http_conn(c):
    buf = bytearray()
    while True:
        while b'\r\n\r\n' not in buf:                  # 首部以一个空行结束
            d = yield ('recv', c)
            if not d:
                yield ('close', c)
                return
            buf += d
        i = buf.index(b'\r\n\r\n') + 4
        raw = bytes(buf[:i])
        del buf[:i]
        resp, close = http_respond(raw)
        yield ('send', c, resp)
        if close:
            yield ('close', c)
            return


def get_req(path, close=False, cookie=None):
    h = f'GET {path} HTTP/1.1\r\nHost: www.island.test\r\nUser-Agent: xiaoge-browser/0.1\r\n'
    if cookie:
        h += f'Cookie: {cookie}\r\n'
    if close:
        h += 'Connection: close\r\n'
    return (h + '\r\n').encode()


def read_resp(c, buf):
    """读一个回答：先读到空行，再按 Content-Length 读够内容"""
    while b'\r\n\r\n' not in buf:
        d = yield ('recv', c)
        if not d:
            return None
        buf += d
    i = buf.index(b'\r\n\r\n') + 4
    head = bytes(buf[:i]).decode()
    del buf[:i]
    n = int(re.search(r'Content-Length: (\d+)', head).group(1))
    while len(buf) < n:
        d = yield ('recv', c)
        if not d:
            break
        buf += d
    body = bytes(buf[:n])
    del buf[:n]
    return head, body


def tcp_open(ip, port):
    s = yield ('socket', 'tcp')
    c = yield ('connect', s, (ip, port))
    c.trace = False
    return c


def browser(ip, mode, out):
    """打开首页，再取首页里的三张图。mode：close 每个对象一条新连接；keep 一条持久连接一问一答；pipe 持久连接、一口气把请求都发出去"""
    t0 = yield ('time',)
    conns = 1
    c = yield from tcp_open(ip, 80)
    yield ('send', c, get_req('/', close=(mode == 'close')))
    buf = bytearray()
    head, body = yield from read_resp(c, buf)
    objs = re.findall(r'src="([^"]+)"', body.decode())
    if mode == 'close':
        yield ('close', c)
        for p in objs:
            c = yield from tcp_open(ip, 80)
            conns += 1
            yield ('send', c, get_req(p, close=True))
            yield from read_resp(c, bytearray())
            yield ('close', c)
    elif mode == 'keep':
        for p in objs:
            yield ('send', c, get_req(p))
            yield from read_resp(c, buf)
        yield ('close', c)
    else:
        yield ('send', c, b''.join(get_req(p) for p in objs))
        for p in objs:
            yield from read_resp(c, buf)
        yield ('close', c)
    t1 = yield ('time',)
    out[mode] = (t1 - t0, conns, len(objs) + 1)


def visit(ip, path, out, cookie=None):
    c = yield from tcp_open(ip, 80)
    yield ('send', c, get_req(path, cookie=cookie))
    out.append((yield from read_resp(c, bytearray())))
    yield ('close', c)


def real_http():
    """用真的套接字当服务器，用 Python 自带的 urllib（一个真的 HTTP 客户端）来取"""
    import urllib.request
    import urllib.error
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('127.0.0.1', 0))
    srv.listen()
    port = srv.getsockname()[1]

    def serve():
        for _ in range(2):
            c, _ = srv.accept()
            raw = b''
            while b'\r\n\r\n' not in raw:
                raw += c.recv(4096)
            c.sendall(http_respond(raw)[0])
            c.close()
        srv.close()
    th = threading.Thread(target=serve)
    th.start()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # 不走代理，直接连本机
    r = opener.open(f'http://127.0.0.1:{port}/map.txt', timeout=5)
    a = (r.status, r.headers['Content-Type'], r.read().decode().splitlines()[1])
    try:
        opener.open(f'http://127.0.0.1:{port}/nope', timeout=5)
        b = 200
    except urllib.error.HTTPError as e:
        b = e.code
    th.join(5)
    return port, a, b


def demo():
    spec = [('小格', '10.0.0.5'), ('www', '10.0.0.10')]
    ms = town_known(spec, {'www': 9500})               # 小格到服务器单程约 10 毫秒，往返约 20 毫秒
    spawn(ms['www'], http_server())
    got = []
    spawn(ms['小格'], visit('10.0.0.10', '/', got))
    SIM.run()
    print('小格的浏览器发出的请求：')
    print('  ' + get_req('/').decode().replace('\r\n', '\n  ').rstrip())
    head, body = got[0]
    print('服务器的回答：')
    print('  ' + head.replace('\r\n', '\n  ').rstrip())
    print('  ' + body.decode().replace('\n', '\n  ').rstrip())
    print('\n取首页和里面的三张图（往返时间 20 毫秒）：')
    names = {'close': '非持久连接：每个对象新开一条 TCP 连接', 'keep': '持久连接：一条连接，一问一答', 'pipe': '持久连接 + 流水线：请求一口气发出去'}
    for mode in ('close', 'keep', 'pipe'):
        ms = town_known(spec, {'www': 9500})
        spawn(ms['www'], http_server())
        out = {}
        spawn(ms['小格'], browser('10.0.0.10', mode, out))
        SIM.run()
        t, conns, n = out[mode]
        print(f'  {names[mode]}：{n} 个对象，{conns} 条连接，用了 {t / 1000:.1f} 毫秒（约 {t / 20000:.1f} 个往返）')
    ms = town_known(spec, {'www': 9500})
    spawn(ms['www'], http_server())
    got = []

    def visits():
        yield from visit('10.0.0.10', '/', got)
        cookie = re.search(r'Set-Cookie: (\S+)', got[-1][0]).group(1)
        yield from visit('10.0.0.10', '/', got, cookie)
        yield from visit('10.0.0.10', '/old', got)
        yield from visit('10.0.0.10', '/nope', got)
    spawn(ms['小格'], visits())
    SIM.run()
    print('\nCookie：第一次服务器说 “' + re.search(r'Set-Cookie: \S+', got[0][0]).group(0) + '”，第二次浏览器带上它，服务器说 “' + re.search(r'Set-Cookie: \S+', got[1][0]).group(0) + '”')
    print('GET /old → ' + got[2][0].split('\r\n')[0] + '，' + re.search(r'Location: \S+', got[2][0]).group(0))
    print('GET /nope → ' + got[3][0].split('\r\n')[0])
    try:
        port, a, b = real_http()
        print(f'\n用真的套接字在本机 127.0.0.1:{port} 开同一个服务器，Python 的 urllib 来取：/map.txt 得到 {a[0]}、{a[1]}，第二行是 “{a[2]}”；/nope 得到 {b}')
    except OSError as e:
        print('这台机器上不让开套接字：', e)


#>> 24
# ---------- 第 24 步 · 电子邮件：SMTP 送信，POP3 取信，MIME 装附件 ----------
# 小格（xiaoge@sky.test）给豆子（doudou@island.test）写信：
#   小格的邮件程序 —SMTP→ 小格的邮件服务器 mail.sky.test —（查 MX）—SMTP→ 豆子的邮件服务器 mail.island.test
#   豆子的邮件程序 —POP3→ mail.island.test，把信取回来
import base64
import email

MAILLOG = []


def readline(c, buf):
    while b'\n' not in buf:
        d = yield ('recv', c)
        if not d:
            return None
        buf += d
    i = buf.index(b'\n')
    ln = bytes(buf[:i]).decode().rstrip('\r')
    del buf[:i + 1]
    return ln


def tx(c, who, line):
    MAILLOG.append(f'  {who}：{line}')
    yield ('send', c, (line + '\r\n').encode())


def dot_stuff(lines):
    """信里有一行正好是“.”就会被当成信的结尾，所以凡是以“.”开头的行，前面再加一个“.”"""
    return ['.' + x if x.startswith('.') else x for x in lines]


def dns_q(name, qtype):
    s = yield ('socket', 'udp')
    yield ('sendto', s, dns_msg(9, name, qtype), ('10.0.0.4', 53))
    data, _ = yield ('recvfrom', s)
    return dns_parse(data)


def smtp_send(ip, me, helo, frm, rcpt, msg):
    """SMTP 的客户一方：每说一句，都要等服务器回一个三位数的应答码"""
    c = yield from tcp_open(ip, 25)
    buf = bytearray()
    yield from readline(c, buf)                        # 服务器的应答（服务器那边自己会记下来）
    for line, ok in ((f'HELO {helo[1]}', '250'), (f'MAIL FROM:<{frm}>', '250'), (f'RCPT TO:<{rcpt}>', '250'), ('DATA', '354')):
        yield from tx(c, me, line)
        r = yield from readline(c, buf)
        if not r.startswith(ok):
            return False
    body = dot_stuff(msg.split('\r\n'))
    MAILLOG.append(f'  {me}：（信的内容，{len(body)} 行，最后一行是一个“.”）')
    yield ('send', c, ('\r\n'.join(body) + '\r\n.\r\n').encode())
    yield from readline(c, buf)                        # 服务器的应答（服务器那边自己会记下来）
    yield from tx(c, me, 'QUIT')
    yield from readline(c, buf)                        # 服务器的应答（服务器那边自己会记下来）
    yield ('close', c)
    return True


def smtp_server(host, domain, boxes):
    s = yield ('socket', 'tcp')
    yield ('listen', s, 25)
    while True:
        c = yield ('accept', s)
        c.trace = False
        spawn(c.k.m, smtp_conn(c, host, domain, boxes))


def smtp_conn(c, host, domain, boxes):
    buf, rcpts, frm = bytearray(), [], None
    yield from tx(c, host, f'220 {host} 准备好了')
    while True:
        ln = yield from readline(c, buf)
        if ln is None:
            return
        up = ln.upper()
        if up.startswith(('HELO', 'EHLO')):
            yield from tx(c, host, f'250 {host} 你好')
        elif up.startswith('MAIL FROM:'):
            frm = ln[10:].strip('<> ')
            yield from tx(c, host, '250 OK')
        elif up.startswith('RCPT TO:'):
            rcpts.append(ln[8:].strip('<> '))
            yield from tx(c, host, '250 OK')
        elif up == 'DATA':
            yield from tx(c, host, '354 请写信，单独一行“.”表示写完')
            lines_ = []
            while True:
                x = yield from readline(c, buf)
                if x == '.':
                    break
                lines_.append(x[1:] if x.startswith('..') else x)          # 去掉发信时多加的那个“.”
            msg = '\r\n'.join(lines_)
            for r in rcpts:
                user, dom = r.split('@')
                if dom == domain:
                    boxes.setdefault(user, []).append(msg)
                else:
                    spawn(c.k.m, relay(host, frm, r, msg))                # 不是我这儿的人：替他转送
            yield from tx(c, host, f'250 收下了，一共 {len(msg.encode())} 字节')
        elif up == 'QUIT':
            yield from tx(c, host, f'221 {host} 再见')
            yield ('close', c)
            return
        else:
            yield from tx(c, host, '500 看不懂')


def relay(host, frm, rcpt, msg):
    dom = rcpt.split('@')[1]
    m = yield from dns_q(dom + '.', MX)
    mx = m['an'][0][3][1]
    a = yield from dns_q(mx, A)
    ip = a['an'][0][3]
    MAILLOG.append(f'{host} 问 DNS：{dom} 的 MX 是 {mx.rstrip(".")}，它的 A 是 {ip}。{host} → {mx.rstrip(".")}：')
    yield from smtp_send(ip, host, (mx.rstrip('.'), host), frm, rcpt, msg)


def pop3_server(host, boxes, passwords):
    s = yield ('socket', 'tcp')
    yield ('listen', s, 110)
    while True:
        c = yield ('accept', s)
        c.trace = False
        spawn(c.k.m, pop3_conn(c, host, boxes, passwords))


def pop3_conn(c, host, boxes, passwords):
    buf, user, ok = bytearray(), None, False
    yield from tx(c, host, '+OK POP3 准备好了')
    while True:
        ln = yield from readline(c, buf)
        if ln is None:
            return
        cmd, _, arg = ln.partition(' ')
        box = boxes.get(user, []) if ok else []
        if cmd == 'USER':
            user = arg
            yield from tx(c, host, '+OK')
        elif cmd == 'PASS':
            ok = passwords.get(user) == arg
            yield from tx(c, host, f'+OK 你有 {len(boxes.get(user, []))} 封信' if ok else '-ERR 密码不对')
        elif cmd == 'STAT' and ok:
            yield from tx(c, host, f'+OK {len(box)} {sum(len(m.encode()) for m in box)}')
        elif cmd == 'RETR' and ok:
            m = box[int(arg) - 1]
            yield from tx(c, host, f'+OK {len(m.encode())} 字节')
            MAILLOG.append(f'  {host}：（信的内容……最后一行“.”）')
            yield ('send', c, ('\r\n'.join(dot_stuff(m.split('\r\n'))) + '\r\n.\r\n').encode())
        elif cmd == 'DELE' and ok:
            box[int(arg) - 1] = None
            yield from tx(c, host, '+OK 删了')
        elif cmd == 'QUIT':
            if ok:
                boxes[user] = [m for m in box if m is not None]
            yield from tx(c, host, '+OK 再见')
            yield ('close', c)
            return
        else:
            yield from tx(c, host, '-ERR')


def pop3_fetch(ip, me, user, pw, out):
    c = yield from tcp_open(ip, 110)
    buf = bytearray()
    yield from readline(c, buf)
    for line in (f'USER {user}', f'PASS {pw}', 'STAT', 'RETR 1'):
        yield from tx(c, me, line)
        yield from readline(c, buf)
    msg = []
    while True:
        x = yield from readline(c, buf)
        if x == '.':
            break
        msg.append(x[1:] if x.startswith('..') else x)
    out.append('\r\n'.join(msg))
    for line in ('DELE 1', 'QUIT'):
        yield from tx(c, me, line)
        yield from readline(c, buf)
    yield ('close', c)


PNG = b'\x89PNG\r\n\x1a\n' + bytes(range(64))          # 假装是一张 72 字节的小图


def mime_letter(frm, to, subject, text, fname, data):
    """信封（MAIL FROM、RCPT TO）之外，信纸本身也有“首部”；汉字和图片都要先变成 ASCII 字母（base64）"""
    bd = 'island-boundary-42'
    b64 = lambda b: base64.b64encode(b).decode()
    att = base64.encodebytes(data).decode().rstrip('\n').split('\n')     # 每 76 个字母一行
    return '\r\n'.join([f'From: {frm}', f'To: {to}', f'Subject: =?UTF-8?B?{b64(subject.encode())}?=', 'MIME-Version: 1.0',
                        f'Content-Type: multipart/mixed; boundary="{bd}"', '',
                        f'--{bd}', 'Content-Type: text/plain; charset=utf-8', 'Content-Transfer-Encoding: base64', '', b64(text.encode()),
                        f'--{bd}', f'Content-Type: image/png; name="{fname}"', 'Content-Transfer-Encoding: base64',
                        f'Content-Disposition: attachment; filename="{fname}"', ''] + att + [f'--{bd}--'])


def demo():
    MAILLOG.clear()
    ms, cache, stats = dns_town([('小格', '10.0.0.5'), ('豆子', '10.0.0.6'), ('mail.island', '10.0.0.11'), ('mail.sky', '10.0.0.12')],
                                {'mail.island': 4000, 'mail.sky': 1000})
    boxes_i, boxes_s = {}, {}
    spawn(ms['mail.island'], smtp_server('mail.island.test', 'island.test', boxes_i))
    spawn(ms['mail.island'], pop3_server('mail.island.test', boxes_i, {'doudou': 'dou-123'}))
    spawn(ms['mail.sky'], smtp_server('mail.sky.test', 'sky.test', boxes_s))
    letter = mime_letter('xiaoge@sky.test', 'doudou@island.test', '明天一起挖矿', '豆子：\n明天下午三点，方格岛见。我带镐子，你带火把。\n小格', 'duck.png', PNG)

    def send():
        MAILLOG.append('小格的邮件程序 → mail.sky.test（小格自己的邮件服务器）：')
        yield from smtp_send('10.0.0.12', '小格', ('mail.sky.test', 'xiaoge-laptop'), 'xiaoge@sky.test', 'doudou@island.test', letter)
    got = []
    spawn(ms['小格'], send())
    SIM.at(2e6, lambda: (MAILLOG.append('（两秒以后）豆子的邮件程序 → mail.island.test，用 POP3 取信：'), spawn(ms['豆子'], pop3_fetch('10.0.0.11', '豆子', 'doudou', 'dou-123', got))))
    SIM.run()
    print('\n'.join(MAILLOG))
    raw = got[0]
    print(f'\n豆子收到的信一共 {len(raw.encode())} 字节，开头几行：')
    print('  ' + '\n  '.join(raw.split('\r\n')[:5]))
    m = email.message_from_string(raw.replace('\r\n', '\n'))
    subject = str(email.header.make_header(email.header.decode_header(m['Subject'])))
    parts = [p for p in m.walk() if not p.is_multipart()]
    text = parts[0].get_payload(decode=True).decode()
    pic = parts[1].get_payload(decode=True)
    print(f'用 Python 自带的 email 库拆开：主题“{subject}”；正文“{text.splitlines()[1]}”；附件 {parts[1].get_filename()} {len(pic)} 字节，和原图一样吗？{pic == PNG}')
    print(f'  附件变成 base64 以后有 {len(base64.b64encode(PNG))} 个字母：每 3 个字节变 4 个字母，多了三分之一')
    print(f'  POP3 取完信用 DELE 删了它，现在豆子的信箱里还有 {len(boxes_i.get("doudou", []))} 封')
    print('  点号加倍：', dot_stuff(['.隐藏的一行', '.', '普通的一行']))


#>> 25
# ---------- 第 25 步 · 文件分发：都找服务器要，还是大家互相传 ----------
# 一个 1 Gb（125 MB）的新地图包要发给 N 个同伴。
# 这一步不再一个分组一个分组地模拟（文件太大，太慢），而是按“轮”来算：
# 把文件切成 200 块；一轮的时间正好够一个同伴上传一块。
# 每一轮：服务器能上传 15 块，每个同伴能上传 1 块，每个同伴最多收 10 块；
# 谁手里有、对方缺，就传给对方；先传大家最缺的那块（最稀有优先）。
from collections import Counter

F_BITS = 1e9                    # 文件大小：1 Gb
US, U, D = 30e6, 2e6, 20e6      # 服务器上传 30 Mbps；每个同伴上传 2 Mbps、下载 20 Mbps


def cs_time(n):
    """客户—服务器：服务器要把 N 份都传出去；最慢的同伴也要把一份收完"""
    return max(n * F_BITS / US, F_BITS / D)


def p2p_bound(n):
    """对等方式的下界：服务器至少传一份；同伴至少收一份；N 份的总量要靠所有人的上传能力一起扛"""
    return max(F_BITS / US, F_BITS / D, n * F_BITS / (US + n * U))


def swarm(n, pieces=200, rarest=True, seed=25, seed_rounds=None):
    """seed_rounds：服务器只在头几轮上传，之后就下线了"""
    rnd = random.Random(seed)
    tau = F_BITS / pieces / U                    # 一轮多少秒
    srv_k, dl_k = int(US / U), int(D / U)
    full = (1 << pieces) - 1
    have = [0] * n                               # 每个同伴手里有哪几块（用一个整数的二进制位来记）
    rounds = 0
    while any(h != full for h in have):
        rounds += 1
        count = Counter(p for h in have for p in range(pieces) if h >> p & 1)
        new, got = [0] * n, [0] * n
        ups = ['服务器'] * srv_k + list(range(n))
        rnd.shuffle(ups)
        for who in ups:
            if who == '服务器' and seed_rounds and rounds > seed_rounds:
                continue
            src = full if who == '服务器' else have[who]
            cands = [j for j in range(n) if j != who and got[j] < dl_k and src & ~have[j] & ~new[j]]
            if not cands:
                continue
            j = rnd.choice(cands)
            need = [p for p in range(pieces) if (src & ~have[j] & ~new[j]) >> p & 1]
            p = min(need, key=lambda x: (count[x], rnd.random())) if rarest else rnd.choice(need)
            new[j] |= 1 << p
            got[j] += 1
            count[p] += 1
        if not any(got):                         # 这一轮谁也没收到新块：卡住了
            union = 0
            for h in have:
                union |= h
            return None, rounds, bin(full & ~union).count('1')
        for j in range(n):
            have[j] |= new[j]
    return rounds * tau, rounds, 0


def demo():
    print('把 1 Gb 的文件发给 N 个同伴（服务器上传 30 Mbps，同伴上传 2 Mbps、下载 20 Mbps），最后一个同伴收完要多久：')
    print('    N   都找服务器要   大家互相传（下界）   大家互相传（模拟）')
    for n in (1, 2, 5, 10, 30, 100):
        t, r, _ = swarm(n)
        print(f'  {n:3}   {cs_time(n):8.0f} 秒   {p2p_bound(n):10.0f} 秒        {t:8.0f} 秒（{r} 轮）')
    print('都找服务器要：人数翻倍，时间也翻倍。大家互相传：每来一个人，也多带来一份上传能力，时间涨得很慢，最多到 F / U = 500 秒。')
    print('服务器只上传 14 轮（一共 210 块，刚够把 200 块每块送出去一次）就下线了，30 个同伴：')
    for rarest in (True, False):
        t, r, lost = swarm(30, rarest=rarest, seed_rounds=14)
        how = '先传最稀有的块' if rarest else '随便挑一块传'
        print(f'  {how}：' + (f'{r} 轮以后人人都收齐了' if t else f'第 {r} 轮卡住了：有 {lost} 块谁手里都没有，永远凑不齐'))


#>> 26
# ---------- 第 26 步 · 安全：加密、校验、证书，和一个小小的 TLS ----------
# 这一步的密码学是“玩具”：数字太小、写法太简单，只用来看懂道理，千万别拿去保护真东西。
# 真的程序用 Python 的 ssl 模块（底下是 OpenSSL）。为了每次输出一样，随机数用了固定的种子；
# 真的程序必须用 secrets 模块产生随机数。
import hashlib
import hmac
from math import gcd

CRYPTO_RNG = random.Random(26)
P_DH, G_DH = 2 ** 127 - 1, 3          # 迪菲—赫尔曼用的大质数和底数（真的要 2048 位以上，或者用椭圆曲线）
WIRE = []                              # 路上偷看的人看到的东西
TAMPER = {'on': False}


def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def keystream(key, nonce, n):
    """用散列函数一块一块“吐”出一长串看起来随机的字节，和明文异或就是密文（计数器模式的思路）"""
    out, i = b'', 0
    while len(out) < n:
        out += hashlib.sha256(key + nonce + i.to_bytes(4, 'big')).digest()
        i += 1
    return out[:n]


def is_prime(n):
    if n < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for p in small:
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d, r = d // 2, r + 1
    for a in small:                     # 米勒—拉宾检验：对 64 位的数，用这 12 个底数就够了
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def prime(bits):
    while True:
        n = CRYPTO_RNG.getrandbits(bits) | 1 << (bits - 1) | 1
        if is_prime(n):
            return n


def rsa_keys(bits=64):
    """RSA：公钥 (n, e) 给大家，私钥 (n, d) 自己藏好。n 只有 128 位：玩具"""
    while True:
        p, q = prime(bits), prime(bits)
        phi = (p - 1) * (q - 1)
        if p != q and gcd(65537, phi) == 1:
            n = p * q
            return (n, 65537), (n, pow(65537, -1, phi))


def h_int(data, n):
    return int.from_bytes(hashlib.sha256(data).digest(), 'big') % n


def sign(priv, data):
    n, d = priv
    return pow(h_int(data, n), d, n)            # 用私钥“签”：只有有私钥的人算得出来


def verify(pub, data, sig):
    n, e = pub
    return pow(sig, e, n) == h_int(data, n)     # 用公钥“验”：谁都能验


CA_PUB, CA_PRIV = rsa_keys()                   # 认证机构：大家的电脑里都预先装着它的公钥


def make_cert(name, pub, ca_priv):
    body = f'{name}|{pub[0]}|{pub[1]}'.encode()
    return body + b'|' + str(sign(ca_priv, body)).encode()


def check_cert(cert, name):
    body, _, sig = cert.rpartition(b'|')
    nm, n, e = body.decode().split('|')
    if not verify(CA_PUB, body, int(sig)):
        return None, '证书上的签名对不上：不是装在我电脑里的那个认证机构签的'
    if nm != name:
        return None, f'证书是发给 {nm} 的，不是 {name}'
    return (int(n), int(e)), '证书没问题'


def send_frame(c, who, kind, data):
    out = data
    if TAMPER['on'] and kind == '密文':
        out = data[:3] + bytes([data[3] ^ 1]) + data[4:]      # 路上有人偷偷改了一位
        TAMPER['on'] = False
    WIRE.append((who, kind, out))
    yield ('send', c, len(out).to_bytes(2, 'big') + out)       # 第 21 章的长度前缀分帧


def recv_frame(c, buf):
    while len(buf) < 2 or len(buf) < 2 + int.from_bytes(buf[:2], 'big'):
        d = yield ('recv', c)
        if not d:
            return None
        buf += d
    n = int.from_bytes(buf[:2], 'big')
    f = bytes(buf[2:2 + n])
    del buf[:2 + n]
    return f


def derive(shared, cr, sr):
    base = hashlib.sha256(shared.to_bytes(16, 'big') + cr + sr).digest()
    return {k: hashlib.sha256(base + k.encode()).digest() for k in ('c-enc', 'c-mac', 's-enc', 's-mac')}


def seal(keys, side, seq, data):
    nonce = seq.to_bytes(8, 'big')
    ct = xor(data, keystream(keys[side + '-enc'], nonce, len(data)))
    return ct + hmac.new(keys[side + '-mac'], nonce + ct, hashlib.sha256).digest()[:16]   # 后面附 16 字节校验码


def unseal(keys, side, seq, rec):
    nonce, ct, tag = seq.to_bytes(8, 'big'), rec[:-16], rec[-16:]
    if not hmac.compare_digest(tag, hmac.new(keys[side + '-mac'], nonce + ct, hashlib.sha256).digest()[:16]):
        return None
    return xor(ct, keystream(keys[side + '-enc'], nonce, len(ct)))


def tls_server(cert, priv, log):
    s = yield ('socket', 'tcp')
    yield ('listen', s, 443)
    while True:
        c = yield ('accept', s)
        c.trace = False
        spawn(c.k.m, tls_conn(c, cert, priv, log))


def tls_conn(c, cert, priv, log):
    buf = bytearray()
    hello = yield from recv_frame(c, buf)
    _, a_pub, cr = hello.split(b'\n')
    b = CRYPTO_RNG.randrange(2, P_DH - 2)
    sr = CRYPTO_RNG.getrandbits(128).to_bytes(16, 'big')
    part = hello + b'\n' + str(pow(G_DH, b, P_DH)).encode() + b'\n' + sr.hex().encode()
    yield from send_frame(c, '服务器', '握手', b'SERVER\n' + str(pow(G_DH, b, P_DH)).encode() + b'\n' + sr.hex().encode() + b'\n' + cert + b'\n' + str(sign(priv, part)).encode())
    keys = derive(pow(int(a_pub), b, P_DH), bytes.fromhex(cr.decode()), sr)
    rec = yield from recv_frame(c, buf)
    if rec is None:
        yield ('close', c)
        return
    req = unseal(keys, 'c', 0, rec)
    if req is None:
        log.append('服务器：校验码对不上，这条记录在路上被改过！断开连接')
        yield ('close', c)
        return
    resp, _ = http_respond(req)
    yield from send_frame(c, '服务器', '密文', seal(keys, 's', 0, resp))
    yield ('close', c)


def tls_client(ip, name, log, out):
    c = yield from tcp_open(ip, 443)
    buf = bytearray()
    a = CRYPTO_RNG.randrange(2, P_DH - 2)
    cr = CRYPTO_RNG.getrandbits(128).to_bytes(16, 'big')
    hello = b'HELLO\n' + str(pow(G_DH, a, P_DH)).encode() + b'\n' + cr.hex().encode()
    yield from send_frame(c, '小格', '握手', hello)
    m = yield from recv_frame(c, buf)
    _, b_pub, sr, cert, sig = m.split(b'\n')
    pub, why = check_cert(cert, name)
    log.append('小格查证书：' + why)
    if not pub:
        yield ('close', c)
        return
    part = hello + b'\n' + b_pub + b'\n' + sr
    if not verify(pub, part, int(sig)):
        log.append('小格：证书是真的，可是对方签不出这次握手——它没有这张证书的私钥，是冒充的！')
        yield ('close', c)
        return
    log.append('小格：对方用证书里的公钥签了这次握手，确实是 ' + name)
    keys = derive(pow(int(b_pub), a, P_DH), cr, bytes.fromhex(sr.decode()))
    yield from send_frame(c, '小格', '密文', seal(keys, 'c', 0, get_req('/')))
    rec = yield from recv_frame(c, buf)
    if rec:
        out.append(unseal(keys, 's', 0, rec))
    yield ('close', c)


def tls_run(target, name='www.island.test', tamper=False):
    ms = town_known([('小格', '10.0.0.5'), ('www', '10.0.0.10'), ('坏人', '10.0.0.66')], {'www': 9500})
    pub, priv = SERVER_KEYS
    log, out = [], []
    spawn(ms['www'], tls_server(make_cert('www.island.test', pub, CA_PRIV), priv, log))
    BAD['setup'](ms['坏人'])
    WIRE.clear()
    TAMPER['on'] = tamper
    spawn(ms['小格'], tls_client(target, name, log, out))
    SIM.run()
    return log, out


SERVER_KEYS = rsa_keys()
BAD = {}


def demo():
    letter = '明天下午三点，方格岛见。'.encode()
    print('散列（SHA-256）是信的“指纹”：')
    print('  “' + letter.decode() + '” → ' + hashlib.sha256(letter).hexdigest()[:32] + '…')
    print('  “' + letter.decode().replace('三', '四') + '” → ' + hashlib.sha256(letter.decode().replace('三', '四').encode()).hexdigest()[:32] + '…（只改一个字，指纹全变了）')
    a, b = CRYPTO_RNG.randrange(2, P_DH - 2), CRYPTO_RNG.randrange(2, P_DH - 2)
    A_, B_ = pow(G_DH, a, P_DH), pow(G_DH, b, P_DH)
    print('迪菲—赫尔曼：小格只把 A 发出去，服务器只把 B 发出去，两人却算出同一个秘密：')
    print(f'  A = {A_}\n  B = {B_}\n  小格算 B^a = {pow(B_, a, P_DH)}\n  服务器算 A^b = {pow(A_, b, P_DH)}')
    BAD['setup'] = lambda m: None
    log, out = tls_run('10.0.0.10')
    print('\n小格连 www.island.test 的 443 号端口（玩具 TLS）：')
    print('\n'.join('  ' + x for x in log))
    print('  小格解开回答，第一行：' + out[0].decode().split('\r\n')[0])
    print('  路上偷看的人看到的：')
    for who, kind, data in WIRE:
        print(f'    {who} 发出 {kind} {len(data)} 字节：' + (data[:40].decode(errors="replace").replace("\n", " / ") + '…' if kind == '握手' else data[:24].hex(' ') + ' …'))
    print('  线上有没有出现明文的 “GET”？', any(b'GET' in d for _, _, d in WIRE))
    log, out = tls_run('10.0.0.10', tamper=True)
    print('\n路上有人把小格的密文改了一位：')
    print('\n'.join('  ' + x for x in log[1:]))
    fake_pub, fake_priv = rsa_keys()
    my_ca_pub, my_ca_priv = rsa_keys()
    cases = [('坏人自己当认证机构，给自己签了一张 www.island.test 的证书', make_cert('www.island.test', fake_pub, my_ca_priv), fake_priv),
             ('坏人有一张真的证书，可那是发给 evil.test 的', make_cert('evil.test', fake_pub, CA_PRIV), fake_priv),
             ('坏人抄来了 www.island.test 的真证书，可是没有它的私钥', make_cert('www.island.test', SERVER_KEYS[0], CA_PRIV), fake_priv)]
    print('\nDNS 被人骗了，小格以为 10.0.0.66 就是 www.island.test（中间人）：')
    for title, cert, priv in cases:
        BAD['setup'] = lambda m, cert=cert, priv=priv: spawn(m, tls_server(cert, priv, []))
        log, out = tls_run('10.0.0.66')
        print(f'  {title}：{log[-1]}')


#>> 27
# ---------- 第 27 步 · 方格岛联机：两个人一起玩 ----------
# 服务器（10.0.0.1）手里是“唯一的真相”：地图、两个人在哪儿、各砍了几棵树、团团在哪儿。
# 客户只把按键发过去（MOVE w / DIG），服务器每 100 毫秒走一拍，把新的局面发给每个人。
# 协议还是一行一条（第 21 章）：
#   客户 → 服务器：JOIN 名字 / MOVE w|a|s|d / DIG
#   服务器 → 客户：WELCOME 编号、MAP 一行地图（共 10 行）、SET x y 字符、TICK 拍号 编号 x y 木头 …… M x y
import time


class Island:
    def __init__(self):
        self.grid = [list(r) for r in ISLAND_TXT.split('\n')]
        self.H, self.W = len(self.grid), len(self.grid[0])
        self.players, self.mob, self.n, self.changes, self.events = {}, [7, 4], 0, [], []

    def free(self, x, y):
        return 0 <= x < self.W and 0 <= y < self.H and self.grid[y][x] in '.:'

    def join(self, name):
        pid = len(self.players) + 1
        x, y = [(2, 1), (12, 6), (8, 7)][pid - 1]
        self.players[pid] = {'name': name, 'x': x, 'y': y, 'face': (1, 0), 'wood': 0, 'home': (x, y)}
        return pid

    def act(self, pid, cmd):
        p = self.players[pid]
        if cmd in ('w', 'a', 's', 'd'):
            dx, dy = {'w': (0, -1), 'a': (-1, 0), 's': (0, 1), 'd': (1, 0)}[cmd]
            p['face'] = (dx, dy)
            nx, ny = p['x'] + dx, p['y'] + dy
            if self.free(nx, ny) and [nx, ny] != self.mob and not any((q['x'], q['y']) == (nx, ny) for q in self.players.values()):
                p['x'], p['y'] = nx, ny
        elif cmd == 'f':
            tx, ty = p['x'] + p['face'][0], p['y'] + p['face'][1]
            if self.grid[ty][tx] == 'T':
                self.grid[ty][tx] = '.'
                p['wood'] += 1
                self.changes.append((tx, ty, '.'))
                self.events.append(f'第 {self.n} 拍：{p["name"]} 砍了一棵树（{tx}, {ty}），现在有 {p["wood"]} 块木头')

    def chase(self):
        """团团用广度优先找离它最近的人，朝那儿走一步（《链与树》第十七章）"""
        goal = {(p['x'], p['y']) for p in self.players.values()}
        start = tuple(self.mob)
        prev, q = {start: None}, deque([start])
        while q:
            cur = q.popleft()
            if cur in goal:
                while prev[cur] != start and prev[cur] is not None:
                    cur = prev[cur]
                return cur
            for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                nx, ny = cur[0] + dx, cur[1] + dy
                if (nx, ny) not in prev and (self.free(nx, ny) or (nx, ny) in goal):
                    prev[(nx, ny)] = cur
                    q.append((nx, ny))
        return start

    def step(self):
        self.n += 1
        if self.n % 3 == 0 and self.players:
            self.mob = list(self.chase())
            for p in self.players.values():
                if [p['x'], p['y']] == self.mob:
                    lose = (p['wood'] + 1) // 2
                    p['wood'] -= lose
                    p['x'], p['y'] = p['home']
                    self.mob = [7, 4]                     # 团团抱着木头回窝
                    self.events.append(f'第 {self.n} 拍：团团抓住了 {p["name"]}！抢走 {lose} 块木头跑回窝里，{p["name"]}回到出生点')
                    break

    def state(self):
        return f'TICK {self.n} ' + ' '.join(f'{k} {p["x"]} {p["y"]} {p["wood"]}' for k, p in self.players.items()) + f' M {self.mob[0]} {self.mob[1]}'


def render(rows, pos, mob):
    g = [list(r) for r in rows]
    g[mob[1]][mob[0]] = 'M'
    for k, (x, y, w) in pos.items():
        g[y][x] = str(k)
    return [''.join(r) for r in g]


def game_server(game, log, ticks):
    s = yield ('socket', 'tcp')
    yield ('listen', s, 7777)
    conns = []
    spawn(s_machine(game), game_ticker(game, conns, log, ticks))
    while True:
        c = yield ('accept', s)
        c.trace = False
        spawn(c.k.m, game_reader(game, c, conns, log))


def s_machine(game):
    return game.machine


def game_reader(game, c, conns, log):
    buf, pid = bytearray(), None
    while True:
        while b'\n' not in buf:
            d = yield ('recv', c)
            if not d:
                return
            buf += d
        i = buf.index(b'\n')
        ln = bytes(buf[:i]).decode()
        del buf[:i + 1]
        cmd, _, arg = ln.partition(' ')
        if cmd == 'JOIN':
            pid = game.join(arg)
            conns.append(c)
            out = f'WELCOME {pid}\n' + ''.join(f'MAP {"".join(r)}\n' for r in game.grid)
            yield ('send', c, out.encode())
        elif pid:
            key = arg if cmd == 'MOVE' else 'f'
            log.append((SIM.now, 'server', game.players[pid]['name'], key))
            game.act(pid, key)


def game_ticker(game, conns, log, ticks):
    for _ in range(ticks):
        yield ('sleep', 100000)
        game.step()
        out = ''.join(f'SET {x} {y} {ch}\n' for x, y, ch in game.changes) + game.state() + '\n'
        game.changes.clear()
        for c in conns:
            yield ('send', c, out.encode())
    for c in conns:
        yield ('close', c)


def game_client(name, plan, view, log):
    c = yield from tcp_open('10.0.0.1', 7777)
    yield ('send', c, f'JOIN {name}\n'.encode())
    spawn(c.k.m, client_reader(c, name, view, log))
    t = 0
    for at, key in plan:
        yield ('sleep', at - t)
        t = at
        log.append((SIM.now, 'press', name, key))
        yield ('send', c, (f'MOVE {key}\n' if key != 'f' else 'DIG\n').encode())


def client_reader(c, name, view, log):
    buf, rows, me = bytearray(), [], None
    while True:
        d = yield ('recv', c)
        if not d:
            return
        buf += d
        while b'\n' in buf:
            i = buf.index(b'\n')
            ln = bytes(buf[:i]).decode()
            del buf[:i + 1]
            w = ln.split(' ')
            if w[0] == 'WELCOME':
                me = int(w[1])
            elif w[0] == 'MAP':
                rows.append(list(w[1]))
            elif w[0] == 'SET':
                rows[int(w[2])][int(w[1])] = w[3]
            elif w[0] == 'TICK':
                pos = {int(w[k]): (int(w[k + 1]), int(w[k + 2]), int(w[k + 3])) for k in range(2, len(w) - 3, 4)}
                old = view.get(name, {}).get('pos', {}).get(me)
                view[name] = {'n': int(w[1]), 'pos': pos, 'mob': (int(w[-2]), int(w[-1])), 'rows': [''.join(r) for r in rows]}
                if old and old != pos.get(me):
                    log.append((SIM.now, 'see', name, None))
                view.setdefault('frames', {}).setdefault(name, {})[int(w[1])] = render(view[name]['rows'], pos, view[name]['mob'])


def real_play():
    """在本机开一个真的联机方格岛：几个人各开一个终端，用 nc 连上来玩"""
    import selectors
    game, sel = Island(), selectors.DefaultSelector()
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('127.0.0.1', 7777))
    srv.listen()
    srv.setblocking(False)
    sel.register(srv, selectors.EVENT_READ)
    who, bufs = {}, {}
    print('方格岛开在 127.0.0.1:7777。另开终端输入 nc 127.0.0.1 7777，先打名字回车，然后用 w a s d 走、f 砍树（每次回车）。按 control + C 关掉。')
    nxt = time.time()
    try:
        while True:
            for key, _ in sel.select(timeout=max(0, nxt - time.time())):
                c = key.fileobj
                if c is srv:
                    new, _ = srv.accept()
                    new.setblocking(False)
                    sel.register(new, selectors.EVENT_READ)
                    bufs[new] = b''
                    new.sendall('你叫什么名字？\n'.encode())
                    continue
                d = c.recv(1024)
                if not d:
                    sel.unregister(c)
                    c.close()
                    continue
                bufs[c] += d
                while b'\n' in bufs[c]:
                    ln, bufs[c] = bufs[c].split(b'\n', 1)
                    ln = ln.decode(errors='replace').strip()
                    if c not in who:
                        who[c] = game.join(ln or '无名') if len(game.players) < 3 else None
                    elif who[c] and ln[:1] in ('w', 'a', 's', 'd', 'f'):
                        game.act(who[c], ln[:1])
            if time.time() >= nxt:
                nxt += 0.3
                game.step()
                pos = {k: (p['x'], p['y'], p['wood']) for k, p in game.players.items()}
                screen = '\x1b[2J\x1b[H' + '\n'.join(render([''.join(r) for r in game.grid], pos, game.mob)) + '\n' + '  '.join(f'{k}={p["name"]}:{p["wood"]}' for k, p in game.players.items()) + '\n'
                for c in list(who):
                    try:
                        c.sendall(screen.encode())
                    except OSError:
                        pass
    except KeyboardInterrupt:
        print('关掉了')
    finally:
        sel.close()
        srv.close()


def demo():
    ms = town_known([('服务器', '10.0.0.1'), ('小格', '10.0.0.5'), ('豆子', '10.0.0.6')], {'豆子': 39500})
    game = Island()
    game.machine = ms['服务器']
    log, view = [], {}
    spawn(ms['服务器'], game_server(game, log, 40))
    spawn(ms['小格'], game_client('小格', [(200000, 's'), (350000, 'd'), (500000, 'f'), (650000, 's'), (800000, 'f'), (1500000, 'd')], view, log))
    spawn(ms['豆子'], game_client('豆子', [(200000, 'w'), (350000, 'w'), (500000, 'w'), (650000, 'f'), (800000, 's'), (950000, 's'), (1100000, 'a'), (1250000, 'f')], view, log))
    SIM.run()
    print('小格到服务器单程约 1 毫秒，豆子约 40 毫秒；服务器每 100 毫秒走一拍。')
    for name in ('小格', '豆子'):
        press = next(e for e in log if e[1] == 'press' and e[2] == name)
        got = next(e for e in log if e[1] == 'server' and e[2] == name)
        see = next(e for e in log if e[1] == 'see' and e[2] == name)
        print(f'  {name}第一次按键在 {press[0] / 1000:.0f} 毫秒，服务器 {got[0] / 1000:.0f} 毫秒收到，{name}自己屏幕上看到动了是 {see[0] / 1000:.0f} 毫秒（晚了 {(see[0] - press[0]) / 1000:.0f} 毫秒）')
    print('服务器上发生的事：')
    print('\n'.join('  ' + e for e in game.events))
    fr = view['frames']['小格']
    for n in (1, 12, 40):
        print(f'\n小格屏幕上的第 {n} 拍（1 是小格，2 是豆子，M 是团团，T 是树）：')
        print('\n'.join('  ' + r for r in fr[n]))
    final = view['小格']['pos']
    print(f'\n最后：小格 {final[1][2]} 块木头，豆子 {final[2][2]} 块木头。两块屏幕上的画面一样吗？{view["小格"]["rows"] == view["豆子"]["rows"] and view["小格"]["pos"] == view["豆子"]["pos"]}')
    try:
        ans = input('\n要不要在本机开一个真的联机方格岛，用几个终端一起玩？（y/n）')
    except EOFError:
        ans = 'n'
    if ans.strip().lower().startswith('y'):
        real_play()
    else:
        print('好的。想玩的时候再运行这个文件，回答 y。')


#>> 0
if __name__ == '__main__':
    demo()
