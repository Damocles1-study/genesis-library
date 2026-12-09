# 第 20 步新写的代码
# ---------------- 车上的计算机：话题和时间戳、延迟、时间同步、录包回放、CAN 帧 ----------------
import json
import hashlib
import struct


class Bus:
    """一个极小的“发布—订阅”中间件，跑在模拟时钟上（离散事件）。
    节点往话题上发消息；订阅这个话题的回调在“发出时刻 + 处理延迟”被调用。每条消息带 stamp（数据采集的时刻）。"""

    def __init__(self, seed=0):
        self.t, self.q, self.subs, self.n, self.rng = 0.0, [], {}, 0, np.random.default_rng(seed)
        self.log = []                                      # 录包：所有发出去的消息
        self.recording = True

    def sub(self, topic, fn, latency=(0.0, 0.0), spike=(0.0, 0.0)):
        """latency = (平均, 抖动)，spike = (偶尔卡一下的概率, 卡多久)。单位秒。"""
        self.subs.setdefault(topic, []).append((fn, latency, spike))

    def pub(self, topic, msg):
        if self.recording:
            self.log.append((round(self.t, 6), topic, msg))
        for fn, (mu, jit), (pk, dur) in self.subs.get(topic, []):
            d = max(0.0, mu + jit * self.rng.standard_normal()) + (dur if self.rng.random() < pk else 0.0)
            self.at(self.t + d, fn, msg)

    def at(self, t, fn, *args):
        self.n += 1
        heapq.heappush(self.q, (t, self.n, fn, args))

    def every(self, period, fn, start=0.0):
        def tick():
            fn()
            self.at(self.t + period, tick)
        self.at(start, tick)

    def run(self, until):
        while self.q and self.q[0][0] <= until:
            self.t, _, fn, args = heapq.heappop(self.q)
            fn(*args)


def pipeline(seed=0, until=60.0, spike=0.02, replay=None, plan_start=0.033):
    """激光 10 Hz → 检测（约 40 毫秒）→ 跟踪（约 5 毫秒）→ 规划（10 Hz 定时，用最新的跟踪结果）→ 控制（50 Hz）。
    世界里前车在 30 米外以 2 米/秒的相对速度靠近。replay 给了录包时，激光消息从录包里来。
    返回：从激光采集到控制用上的延迟，以及规划的输出（用来比较是否可复现）。"""
    bus = Bus(seed)
    st = dict(track=None, plan=None, lat=[], plans=[])

    def lidar():
        t = bus.t
        bus.pub('/lidar', dict(stamp=t, gap=30.0 - 2.0 * t + 0.1 * math.sin(7 * t)))

    def detect(m):
        bus.pub('/objects', dict(stamp=m['stamp'], gap=m['gap']))

    def track(m):
        st['track'] = m
        bus.pub('/tracks', m)

    def plan():
        tr = st['track']
        if tr is None:
            return
        # 用跟踪结果和它的时间戳算一个减速度（时间戳很重要：结果是多久以前的世界）
        age = bus.t - tr['stamp']
        gap_now = tr['gap'] - 2.0 * age
        a = round(idm(10.0, 12.0, gap_now, 2.0), 4)
        st['plan'] = dict(stamp=tr['stamp'], a=a)
        st['plans'].append((round(bus.t, 4), a))

    def control():
        if st['plan']:
            st['lat'].append(bus.t - st['plan']['stamp'])

    bus.sub('/objects', track, latency=(0.005, 0.001))
    bus.sub('/lidar', detect, latency=(0.040, 0.010), spike=(spike, 0.150))
    if replay is None:
        bus.every(0.1, lidar)
    else:
        bus.recording = False
        for t, topic, msg in replay:
            if topic == '/lidar':
                bus.at(t, bus.pub, topic, msg)
    bus.every(0.1, plan, start=plan_start)
    bus.every(0.02, control, start=0.011)
    bus.run(until)
    return st, bus


def approx_sync(a, b, tol):
    """近似时间同步：a 的每条消息找时间戳最近、还没被用过的 b，相差不超过 tol 才算一对。返回配上的对和 a 里没配上的个数。"""
    b = np.asarray(b)
    used, pairs = set(), []
    for x in a:
        k = int(np.searchsorted(b, x))
        cand = [j for j in (k - 1, k) if 0 <= j < len(b) and j not in used]
        if not cand:
            continue
        j = min(cand, key=lambda j: abs(b[j] - x))
        if abs(b[j] - x) <= tol:
            used.add(j)
            pairs.append((x, float(b[j])))
    return pairs, len(a) - len(pairs)


# ---- CAN 帧：8 个字节，按“比例 × 原始值 + 偏移”编码物理量 ----
STEER_CMD = dict(id=0x101, sigs=[('angle', 0, 16, 0.1, -780.0), ('speed', 16, 16, 0.01, 0.0), ('enable', 32, 1, 1, 0)])


def can_encode(spec, values, counter):
    raw = 0
    for name, start, bits, scale, off in spec['sigs']:
        r = int(round((values[name] - off) / scale))
        r = min(max(r, 0), (1 << bits) - 1)
        raw |= r << start
    raw |= (counter & 0xF) << 48                        # 第 7 个字节的低 4 位：滚动计数
    data = bytearray(raw.to_bytes(8, 'little'))
    data[7] = (sum(data[:7]) + spec['id']) & 0xFF        # 最后一个字节：校验和
    return bytes(data)


def can_decode(spec, data, last_counter=None):
    if (sum(data[:7]) + spec['id']) & 0xFF != data[7]:
        return None, '校验和不对'
    raw = int.from_bytes(data, 'little')
    out = {}
    for name, start, bits, scale, off in spec['sigs']:
        out[name] = ((raw >> start) & ((1 << bits) - 1)) * scale + off
    c = (raw >> 48) & 0xF
    warn = None
    if last_counter is not None and c != (last_counter + 1) & 0xF:
        warn = '计数从 %d 跳到 %d：中间丢了 %d 帧' % (last_counter, c, (c - last_counter - 1) & 0xF)
    out['counter'] = c
    return out, warn


def demo():
    st, bus = pipeline()
    lat = np.array(st['lat']) * 1000
    print('一、一条最小的流水线跑 60 秒：激光 10 Hz → 检测 → 跟踪 → 规划 10 Hz → 控制 50 Hz（检测偶尔卡 150 毫秒）')
    print('  从激光采集，到控制用上由它算出的规划：中位数 %.0f 毫秒，95%% 分位 %.0f，99%% 分位 %.0f，最长 %.0f 毫秒' % (
        np.median(lat), np.percentile(lat, 95), np.percentile(lat, 99), lat.max()))
    st_b, _ = pipeline(plan_start=0.055)
    lb = np.array(st_b['lat']) * 1000
    print('  为什么中位数要 191 毫秒？检测加跟踪只要 45 毫秒，可规划的定时器每 0.1 秒醒一次，醒的时刻（第 33 毫秒）正好在跟踪结果到来之前，')
    print('  于是总是用上一帧的结果，再把这份规划用满 0.1 秒。把规划的定时器挪到第 55 毫秒（跟踪结果刚到之后）：中位数 %.0f、99%% 分位 %.0f 毫秒' % (np.median(lb), np.percentile(lb, 99)))
    for v in (10.0, 20.0, 33.3):
        print('  车速 %.1f 米/秒（%3.0f 公里/时）时，%.0f 毫秒的延迟 = 车多开 %.1f 米才开始反应' % (v, v * 3.6, np.percentile(lat, 99), v * np.percentile(lat, 99) / 1000))
    print('  平均延迟好看没用，要看最慢的那几次：刹车距离是按最坏情况算的')

    print('\n二、时间同步：相机 30 Hz、激光 10 Hz，两个钟各自有抖动；按时间戳配对')
    rng = np.random.default_rng(1)
    cam = np.cumsum(np.full(1800, 1 / 30)) + rng.normal(0, 0.002, 1800)
    lid = np.cumsum(np.full(600, 0.1)) + 0.013 + rng.normal(0, 0.003, 600)
    for tol in (0.005, 0.017, 0.05):
        pairs, miss = approx_sync(list(lid), list(cam), tol)
        dts = np.array([abs(a - b) for a, b in pairs]) * 1000
        print('  允许相差 %2.0f 毫秒：配上 %3d 对（激光 %d 帧里有 %d 帧没配上），配上的平均相差 %.1f 毫秒' % (tol * 1000, len(pairs), len(lid), miss, dts.mean()))
    print('  如果不看时间戳、直接拿“最新的一张图”配激光：最多可能差 33 毫秒，迎面 30 米/秒相对速度的车在图上就偏了 1 米')

    print('\n三、录包和回放：把激光消息录下来，回放给同样的检测、跟踪、规划')
    path = outpath('run.bag.jsonl')
    with open(path, 'w') as f:
        for t, topic, msg in bus.log:
            f.write(json.dumps(dict(t=t, topic=topic, msg=msg)) + '\n')
    rec = [(d['t'], d['topic'], d['msg']) for d in map(json.loads, open(path))]
    h = lambda plans: hashlib.md5(json.dumps(plans).encode()).hexdigest()[:10]
    print('  录下 %d 条消息（%d 字节），写在 out/run.bag.jsonl' % (len(rec), os.path.getsize(path)))
    print('  原来那次规划输出的指纹：', h(st['plans']))
    for seed in (0, 0, 5):
        st2, _ = pipeline(seed=seed, replay=rec)
        print('  回放（处理延迟的随机种子 %d）：%s' % (seed, h(st2['plans'])))
    print('  同一个种子回放，结果一模一样；换了种子，处理延迟变了，规划拿到的“最新结果”就不一样。')
    print('  要能复现一个问题，光录传感器数据不够，还要录（或者固定）每一步花了多久、用的是哪一份输入')

    print('\n四、CAN 帧：一条方向盘指令，8 个字节')
    last = None
    frames = [can_encode(STEER_CMD, dict(angle=a, speed=8.33, enable=1), c) for c, a in enumerate((0.0, 12.5, 25.0, 37.5, 50.0))]
    print('  转角 12.5°、车速 8.33 米/秒、使能 1、计数 1 → %s' % frames[1].hex(' '))
    for k in (0, 1, 3, 4):                                 # 第 2 帧丢了
        out, warn = can_decode(STEER_CMD, frames[k], last)
        print('  收到：转角 %5.1f°、车速 %.2f、计数 %d%s' % (out['angle'], out['speed'], out['counter'], ('  ← ' + warn) if warn else ''))
        last = out['counter']
    bad = bytearray(frames[4])
    bad[1] ^= 0x10
    print('  第 5 帧在线上翻了 1 位：', can_decode(STEER_CMD, bytes(bad), 3)[1])
    bits = 47 + 64 + 20                                    # 标准帧 47 位开销 + 64 位数据 + 大约 20 位填充
    for n in (20, 40):
        print('  一帧约 %d 位；500 kbit/s 的总线上，%d 种消息各 100 Hz，占用约 %.0f%%' % (bits, n, n * 100 * bits / 500000 * 100))
    print('  超过一半就容易让低优先级的消息排不上队；真实的车会分成好几条总线，或者换成更快的 CAN FD、车载以太网')
