# 第 24 步新写的代码
# ---------------- 端到端的第一步：模仿学习、分布偏移、DAgger ----------------
def drive_with(kind, p, act, expert='careful', dt=0.05, T=14.0, delay=0.2, every=5):
    """用 act(特征) 给出的加速度开一段（车道选择仍按规则）；顺便每 every 步记下“这时专家会怎么开”。
    返回是否撞车、全程最小车距、记下的 (特征, 专家加速度)。"""
    v0, agents, trig = scenario(kind, p)
    ego = dict(x=0.0, y=0.0, v=v0, lane=0)
    buf = [0.0] * int(round(delay / dt))
    hit, min_gap, data = False, math.inf, []
    for k in range(int(T / dt)):
        t = k * dt
        if trig:
            trig(ego, agents, t)
        f = obs_feats(ego, agents) + [v0]
        ea, lane = policy_acc(expert, ego, agents, t, v0)
        acc = ea if act is None else act(f)
        if k % every == 0:
            data.append((f, ea))
        ego['lane'] = lane
        buf.append(acc)
        a = min(max(buf.pop(0), -8.0), 2.0)
        ego['v'] = max(0.0, ego['v'] + a * dt)
        ego['x'] += ego['v'] * dt
        ego['y'] += max(-1.2 * dt, min(1.2 * dt, 3.5 * ego['lane'] - ego['y']))
        for ag in agents:
            ag.step(t, dt)
        for ag in agents:
            dx, dy = ag.x - ego['x'], ag.y - ego['y']
            if abs(dy) < (Car.W + ag.w) / 2 and dx > 0:
                min_gap = min(min_gap, dx - (Car.L + ag.l) / 2)
            if abs(dx) < (Car.L + ag.l) / 2 and abs(dy) < (Car.W + ag.w) / 2:
                hit = True
        if hit:
            break
    return hit, min_gap, data


def scen_set(n, seed, p_calm=0.4):
    r = np.random.default_rng(seed)
    out = []
    while len(out) < n:
        k, p = rand_scenario(r, p_calm)
        if k != 'static':                               # 静止车要变道，这一章只学“踩多少油门刹车”
            out.append((k, p))
    return out


class Imitator:
    """一个小网络：6 个特征 → 加速度。就是第 14 步的 Reg，输出 1 维。"""

    def __init__(self, seed=0):
        self.net = Reg(6, 1, hid=64, seed=seed)
        self.mu = self.sd = None

    def fit(self, D, epochs=40, seed=0):
        X = np.array([d[0] for d in D], float)
        Y = np.clip(np.array([[d[1]] for d in D], float), -8, 2)
        if self.mu is None:
            self.mu, self.sd = X.mean(0), X.std(0) + 1e-6
        Xn = (X - self.mu) / self.sd
        r = np.random.default_rng(seed)
        for ep in range(epochs):
            idx = r.permutation(len(X))
            for s in range(0, len(X), 256):
                b = idx[s:s + 256]
                self.net.step(Xn[b], Y[b], lr=2e-3)
        return float(np.mean((self.net.forward(Xn) - Y) ** 2))

    def act(self, f):
        return float(self.net.forward(((np.array(f) - self.mu) / self.sd)[None])[0, 0])

    def mse(self, D):
        X = (np.array([d[0] for d in D]) - self.mu) / self.sd
        Y = np.clip(np.array([[d[1]] for d in D]), -8, 2)
        return float(np.mean((self.net.forward(X) - Y) ** 2))


def closed_loop(S, act):
    R = [drive_with(k, p, act) for k, p in S]
    return np.mean([r[0] for r in R]), [r for r in R]


def demo():
    tr, te = scen_set(60, seed=24), scen_set(300, seed=240)
    D = []
    for k, p in tr:
        D += drive_with(k, p, None)[2]
    held = []
    for k, p in te:
        held += drive_with(k, p, None)[2]
    ex_rate, _ = closed_loop(te, None)
    print('一、专家（“IDM + 小心”）开 60 段，录下 %d 对（特征 → 加速度）；测试用另外 300 段' % len(D))
    print('  专家自己在测试段上撞车 %.1f%%' % (100 * ex_rate))
    m = Imitator(seed=0)
    m.fit(D, epochs=40)
    m0 = m
    bc_rate, bc_runs = closed_loop(te, m.act)
    print('\n二、行为克隆：照着录下来的学（开环误差 = 在专家开过的状态上，学生和专家的加速度差的平方的平均）')
    print('  开环误差 %.3f（米/秒²）²；闭环撞车 %.1f%%' % (m.mse(held), 100 * bc_rate))

    print('\n三、DAgger：让学生自己开，记下它开到的地方，请专家在那些地方“补一句该怎么开”，加进数据再学')
    print('  轮次   数据量    开环误差    闭环撞车')
    print('  %3d   %6d     %.3f      %5.1f%%' % (0, len(D), m.mse(held), 100 * bc_rate))
    agg = list(D)
    for it in range(1, 5):
        for k, p in tr:
            agg += drive_with(k, p, m.act)[2]
        m = Imitator(seed=0)
        m.fit(agg, epochs=40)
        rate, runs = closed_loop(te, m.act)
        if it == 1:
            first = rate
        print('  %3d   %6d     %.3f      %5.1f%%' % (it, len(agg), m.mse(held), 100 * rate))
    print('  第 0 轮到第 1 轮，开环误差只降了约四分之一，闭环撞车却从 %.1f%% 降到 %.1f%%：开环分数和会不会开并不同步' % (100 * bc_rate, 100 * first))
    big = []
    for k, p in scen_set(300, seed=24):
        big += drive_with(k, p, None)[2]
    mb = Imitator(seed=0)
    mb.fit(big, epochs=40)
    print('  对照：不用 DAgger，让专家多开（300 段，%d 对，和第 4 轮差不多多）：开环误差 %.3f，闭环撞车 %.1f%%' % (len(big), mb.mse(held), 100 * closed_loop(te, mb.act)[0]))
    print('  多开也能治，但要专家真的去多开五倍；DAgger 只要专家在学生开到的地方“补一句”，在这里专家是一段程序，补一句几乎不要钱')

    X0 = np.array([d[0] for d in D])
    mu, sd = X0.mean(0), X0.std(0) + 1e-6
    def nn_dist(Q):
        A, B = (X0 - mu) / sd, (np.array([q[0] for q in Q]) - mu) / sd
        return np.array([np.sqrt(((A - b) ** 2).sum(1).min()) for b in B])
    ref = nn_dist(held[::4])
    thr = np.percentile(ref, 95)
    seen, seen_hit = [], []
    for k, p in te:
        h, _, dd = drive_with(k, p, m0.act)
        seen += dd
        if h:
            seen_hit += dd[-20:]                         # 撞车前最后 5 秒
    far = nn_dist(seen[::4])
    far_hit = nn_dist(seen_hit)
    print('\n四、分布偏移：学生开到的地方，离训练数据有多远（6 个特征标准化以后，到最近一条训练样本的距离）')
    print('  以专家在测试段上开到的状态为准，95%% 离训练数据不超过 %.2f' % thr)
    print('  行为克隆的学生自己开时，全部状态里有 %.1f%% 超过这个距离（专家是 5%%）：平常开车时它和专家差不多' % (100 * np.mean(far > thr)))
    print('  可在它撞车的那些段里，撞车前最后 5 秒有 %.1f%% 的状态超过这个距离：一犯错，就开进了没学过的地方，越错越远' % (100 * np.mean(far_hit > thr)))
