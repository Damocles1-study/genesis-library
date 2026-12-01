# 第 2 步新写的代码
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
