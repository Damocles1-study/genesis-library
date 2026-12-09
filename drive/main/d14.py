# 第 14 步新写的代码
# ---------------- 学出来的预测：好在哪、坏在哪 ----------------
def agent_frame(d, lanefeat=False):
    """以车自己为原点、车头朝 x 轴：历史和未来都换到这个坐标系，网络就不用学“小镇的哪一块”。
    lanefeat=True 时，再把“沿车道走”的那条轨迹也放进输入：等于把地图告诉网络。"""
    p, v, yaw, _ = est_state(d['obs'])
    c, s = math.cos(yaw), math.sin(yaw)
    R = np.array([[c, s], [-s, c]])
    h = (d['obs'] - p) @ R.T
    f = (d['fut'] - p) @ R.T
    left = d['lane_est'].length - d['s_est']
    x = np.concatenate([h.ravel(), [v, min(left, 40.0) / 10.0, float(d['lane_est'].kind == 'turn')]])
    if lanefeat:
        x = np.concatenate([x, ((pred_lane(d, 1)[0] - p) @ R.T).ravel()])
    return x, f.ravel(), p, R


class Reg:
    """两层的回归网络：输入特征，输出未来 30 个点的 (x, y)。用均方误差训练，Adam。"""

    def __init__(self, n_in, n_out, hid=64, seed=0):
        r = np.random.default_rng(seed)
        self.W1 = r.normal(0, math.sqrt(2 / n_in), (n_in, hid))
        self.b1 = np.zeros(hid)
        self.W2 = r.normal(0, math.sqrt(1 / hid), (hid, n_out))
        self.b2 = np.zeros(n_out)
        self.ps = [self.W1, self.b1, self.W2, self.b2]
        self.m = [np.zeros_like(p) for p in self.ps]
        self.v = [np.zeros_like(p) for p in self.ps]
        self.t = 0

    def forward(self, X):
        self.X = X
        self.h = np.maximum(X @ self.W1 + self.b1, 0)
        return self.h @ self.W2 + self.b2

    def step(self, X, Y, lr=1e-3):
        out = self.forward(X)
        g = 2 * (out - Y) / len(X)
        gW2, gb2 = self.h.T @ g, g.sum(0)
        gh = g @ self.W2.T * (self.h > 0)
        gW1, gb1 = X.T @ gh, gh.sum(0)
        self.t += 1
        for p, gr, m, v in zip(self.ps, [gW1, gb1, gW2, gb2], self.m, self.v):
            m *= 0.9
            m += 0.1 * gr
            v *= 0.999
            v += 0.001 * gr * gr
            p -= lr * (m / (1 - 0.9 ** self.t)) / (np.sqrt(v / (1 - 0.999 ** self.t)) + 1e-8)
        return float(np.mean((out - Y) ** 2))


def fit_models(Str, Sva, epochs=60, seed=0, lanefeat=False):
    Xtr = np.array([agent_frame(d, lanefeat)[0] for d in Str])
    Ytr = np.array([agent_frame(d, lanefeat)[1] for d in Str])
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    A = np.column_stack([(Xtr - mu) / sd, np.ones(len(Xtr))])
    Wlin = np.linalg.solve(A.T @ A + 1.0 * np.eye(A.shape[1]), A.T @ Ytr)
    net = Reg(Xtr.shape[1], Ytr.shape[1], seed=seed)
    rng = np.random.default_rng(seed)
    Xn = (Xtr - mu) / sd
    best, bw = 1e9, None
    for ep in range(epochs):
        idx = rng.permutation(len(Xn))
        for b in range(0, len(idx), 64):
            j = idx[b:b + 64]
            net.step(Xn[j], Ytr[j])
        if ep % 5 == 4:
            e = metrics(Sva, lambda d: pred_learned(d, net, mu, sd, lanefeat))[1]
            if e < best:
                best, bw = e, [p.copy() for p in net.ps]
    for p, q in zip(net.ps, bw):
        p[...] = q
    return Wlin, net, mu, sd


def pred_linear(d, W, mu, sd):
    x, _, p, R = agent_frame(d)
    y = np.append((x - mu) / sd, 1.0) @ W
    return [y.reshape(-1, 2) @ R + p]


def pred_learned(d, net, mu, sd, lanefeat=False):
    x, _, p, R = agent_frame(d, lanefeat)
    y = net.forward(((x - mu) / sd)[None])[0]
    return [y.reshape(-1, 2) @ R + p]


def demo():
    lanes = World(n_cars=0).lanes
    Str = attach_lane(noisy_hist(pred_dataset(seed=11, T=600.0), seed=1), lanes)
    Sva = attach_lane(noisy_hist(pred_dataset(seed=12, T=200.0), seed=2), lanes)
    Ste = attach_lane(noisy_hist(pred_dataset(seed=13, T=240.0), seed=3), lanes)
    print('训练 %d 个样本、验证 %d 个、测试 %d 个（三份用不同的随机种子造，车速 5—10 米/秒）' % (len(Str), len(Sva), len(Ste)))
    W, net, mu, sd = fit_models(Str, Sva)
    _, net2, mu2, sd2 = fit_models(Str, Sva, lanefeat=True)
    J = [d for d in Ste if d['junc']]
    St = [d for d in Ste if not d['junc']]
    rows = (('匀速直线', pred_cv), ('沿车道（一种）', lambda d: pred_lane(d, 1)),
            ('线性回归', lambda d: pred_linear(d, W, mu, sd)), ('小网络', lambda d: pred_learned(d, net, mu, sd)),
            ('小网络 + 车道', lambda d: pred_learned(d, net2, mu2, sd2, True)))
    print('\n一、测试集（和训练集同一个“世界”）')
    print('  方法            全部 ADE   直路 FDE   路口 FDE')
    for name, fn in rows:
        print('  %-12s  %6.2f 米  %6.2f 米  %6.2f 米' % (name, metrics(Ste, fn)[0], metrics(St, fn)[1], metrics(J, fn)[1]))
    d = [e for e in J if e['lane_est'].kind == 'road' and len(pred_lane(e, 3)) == 3 and e['lane_est'].length - e['s_est'] < 8][0]
    modes = pred_lane(d, 3)
    nn = pred_learned(d, net, mu, sd)[0]
    mid = np.mean([m[-1] for m in modes], axis=0)
    print('\n二、一个路口前的样本：三条路（直行、左转、右转）的第 3 秒终点，和小网络给的终点')
    for m, nm in zip(modes, ('可能一', '可能二', '可能三')):
        print('  %s：(%.1f, %.1f)' % (nm, m[-1, 0], m[-1, 1]))
    print('  小网络：(%.1f, %.1f)；三个终点的平均：(%.1f, %.1f)；真的走了：(%.1f, %.1f)' % (nn[-1, 0], nn[-1, 1], mid[0], mid[1], d['fut'][-1, 0], d['fut'][-1, 1]))
    print('  在路口它学会了“取平均”：均方误差最小的答案，是几条路中间那块没有路的地方')

    Sfast = attach_lane(noisy_hist(pred_dataset(seed=14, T=240.0, speed=(2, 4)), seed=4), lanes)
    Sf = [d for d in Sfast if not d['junc']]
    print('\n三、换一个世界：堵车了，车速 2—4 米/秒（训练时没见过这么慢的）。只看直路')
    print('  方法            直路 FDE（原来的世界）   直路 FDE（堵车的世界）')
    for name, fn in rows:
        print('  %-12s       %6.2f 米              %6.2f 米' % (name, metrics(St, fn)[1], metrics(Sf, fn)[1]))
    print('  离线测试集上分数好，不等于换个地方、换个车速还好：这就是“分布偏移”')
