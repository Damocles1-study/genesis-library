# 第 1 步新写的代码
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
