# 第 0 步（共 27 步）的完整代码：包含第 0—0 步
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

if __name__ == '__main__':
    demo()
