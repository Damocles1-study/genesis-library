# 第 4 步新写的代码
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
