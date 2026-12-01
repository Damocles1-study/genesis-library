# 第 6 步新写的代码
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
