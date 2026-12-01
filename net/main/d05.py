# 第 5 步新写的代码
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
