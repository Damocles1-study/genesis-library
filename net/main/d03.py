# 第 3 步新写的代码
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
