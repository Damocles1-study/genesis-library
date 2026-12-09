# 第 25 步新写的代码
# ---------------- 世界模型：学一个“下一刻会怎样”的模型，用它来想象、来规划 ----------------
WM_DT = 0.2                                              # 世界模型一步 = 0.2 秒；控制每 0.2 秒换一次


def follow_world(policy, seed, T=30.0, dt=0.05, v_set=12.0):
    """跟车的世界：前车平时按自己的巡航速度开，偶尔急刹 1—2.5 秒（每 10 秒约一次）。
    policy(状态, 前车加速度不可见) → 自车加速度，每 0.2 秒调用一次。状态 = (车距, 自车速度, 前车速度)。
    返回每 0.2 秒一条的 (状态, 动作, 下一状态)、是否撞车、最小车距、平均速度。"""
    r = np.random.default_rng(seed)
    vc = r.uniform(9, 14)
    gap, v, vl = r.uniform(15, 40), r.uniform(8, 13), vc
    events, t0 = [], r.uniform(3, 10)
    while t0 < T:
        events.append((t0, r.uniform(1.0, 2.5), r.uniform(4, 7)))
        t0 += r.uniform(6, 14)
    hold = int(round(WM_DT / dt))
    trans, hit, mg, vs = [], False, math.inf, []
    a = 0.0
    for k in range(int(T / dt)):
        t = k * dt
        if k % hold == 0:
            s = (gap, v, vl)
            a = min(max(policy(s), -6.0), 2.0)
            s_a = (s, a)
        ev = [e for e in events if e[0] <= t < e[0] + e[1]]
        al = -ev[0][2] if ev else min(max(0.8 * (vc - vl), -2.0), 1.5)
        vl = max(0.0, vl + (al + r.normal(0, 0.3)) * dt)
        v = max(0.0, v + a * dt)
        gap += (vl - v) * dt
        mg = min(mg, gap)
        vs.append(v)
        if (k + 1) % hold == 0:
            trans.append((s_a[0], s_a[1], (gap, v, vl)))
        if gap <= 0:
            hit = True
            break
    return trans, hit, mg, float(np.mean(vs))


def noisy_idm(seed, T_head=1.5, s0=2.0):
    r = np.random.default_rng(seed)
    return lambda s: idm(s[1], 12.0, s[0], s[1] - s[2], T=T_head, s0=s0) + r.normal(0, 1.0)


class WorldModel:
    """(车距, 自车速度, 前车速度, 动作) → 0.2 秒后三个数的变化量。用第 14 步的小网络 Reg 学。"""

    def __init__(self, seed=0):
        self.net = Reg(4, 3, hid=64, seed=seed)

    def fit(self, trans, epochs=60, seed=0):
        X = np.array([list(s) + [a] for s, a, _ in trans])
        Y = np.array([np.array(s2) - np.array(s) for s, a, s2 in trans])
        self.mx, self.sx = X.mean(0), X.std(0) + 1e-6
        self.my, self.sy = Y.mean(0), Y.std(0) + 1e-6
        Xn, Yn = (X - self.mx) / self.sx, (Y - self.my) / self.sy
        r = np.random.default_rng(seed)
        for _ in range(epochs):
            idx = r.permutation(len(X))
            for b in range(0, len(X), 256):
                j = idx[b:b + 256]
                self.net.step(Xn[j], Yn[j], lr=2e-3)

    def step(self, S, A):
        """一批状态 S（n × 3）、一批动作 A（n）→ 下一批状态。"""
        X = np.column_stack([S, A])
        d = self.net.forward((X - self.mx) / self.sx) * self.sy + self.my
        out = S + d
        out[:, 1:] = np.maximum(out[:, 1:], 0.0)
        return out


def true_model_step(S, A):
    """“知道物理”的模型：自车按动作变速，前车保持当前速度（不知道它会不会刹）。"""
    out = S.copy()
    out[:, 1] = np.maximum(0.0, S[:, 1] + A * WM_DT)
    out[:, 0] = S[:, 0] + (S[:, 2] - (S[:, 1] + out[:, 1]) / 2) * WM_DT
    return out


PLAN_SEQ = np.array([[a1] * 5 + [a2] * 5 for a1 in np.linspace(-6, 2, 9) for a2 in np.linspace(-6, 2, 9)])


def shooting_planner(model_step, v_set=12.0):
    """在想象里试 81 种“前 1 秒踩多少、后 1 秒踩多少”，挑代价最小的，只执行第一步。"""
    def pol(s):
        S = np.repeat(np.array([s], float), len(PLAN_SEQ), 0)
        cost = np.zeros(len(PLAN_SEQ))
        for h in range(PLAN_SEQ.shape[1]):
            A = PLAN_SEQ[:, h]
            S = model_step(S, A)
            cost += 0.05 * (S[:, 1] - v_set) ** 2 + 0.1 * A ** 2
            cost += 20.0 * np.maximum(0.0, S[:, 1] * 1.0 + 2.0 - S[:, 0])   # 车距小于“1 秒 + 2 米”就罚
            cost += 1000.0 * (S[:, 0] < 1.0)
        return float(PLAN_SEQ[int(cost.argmin()), 0])
    return pol


def rollout_err(wm, trans_eps, H):
    """从测试数据的某一刻出发，把录下来的动作喂给模型连续想象 H 步，和真实的车距比。"""
    errs = []
    for tr in trans_eps:
        for i in range(0, len(tr) - H, 5):
            S = np.array([tr[i][0]], float)
            for h in range(H):
                S = wm.step(S, np.array([tr[i + h][1]]))
            errs.append(abs(S[0, 0] - tr[i + H - 1][2][0]))
    return float(np.mean(errs))


def demo():
    data = []
    for sd in range(200):
        data += follow_world(noisy_idm(sd), seed=1000 + sd)[0]
    test = [follow_world(noisy_idm(500 + sd), seed=5000 + sd)[0] for sd in range(30)]
    wm = WorldModel()
    wm.fit(data)
    print('一、录 200 段“随手开”的跟车（%d 条“状态、动作、0.2 秒后的状态”），学一个世界模型' % len(data))
    print('  它要学会：踩了这一脚，车距和两车的速度会怎样变；前车会不会刹它看不见，只能学个“平均”')
    print('  拿录下来的动作让它连续想象，车距的平均误差：')
    for H in (1, 5, 10, 20):
        print('    想象 %4.1f 秒：%.2f 米' % (H * WM_DT, rollout_err(wm, test, H)))
    print('  一步很准，越往后想越偏：每一步的小错，会成为下一步的输入，一路滚雪球；')
    print('  还有一部分误差谁也消不掉：前车什么时候急刹，从现在的三个数里本来就看不出来')

    print('\n二、用想象来规划：每 0.2 秒在模型里试 81 种踩法（看 2 秒），挑最好的，只踩第一脚。40 段测试，前车会急刹')
    pols = (('IDM（不用模型）', lambda: (lambda s: idm(s[1], 12.0, s[0], s[1] - s[2]))),
            ('规划 + 写死的物理模型', lambda: shooting_planner(true_model_step)),
            ('规划 + 学出来的世界模型', lambda: shooting_planner(wm.step)))
    for nm, mk in pols:
        R = [follow_world(mk(), seed=9000 + sd) for sd in range(40)]
        R1 = R
        print('  %-20s 撞车 %2d / 40   最小车距中位数 %4.1f 米   平均速度 %4.1f 米/秒'
              % (nm, sum(x[1] for x in R), np.median([x[2] for x in R]), np.mean([x[3] for x in R])))

    careful = []
    for sd in range(200):
        careful += follow_world(noisy_idm(sd, T_head=3.0, s0=15.0), seed=1000 + sd)[0]
    wm2 = WorldModel()
    wm2.fit(careful)
    gaps = np.array([s[0] for s, a, s2 in careful])
    print('\n三、换一份数据：录数据的司机特别小心（时距 3 秒、至少留 15 米），车距小于 10 米的样本只占 %.2f%%' % (100 * np.mean(gaps < 10)))
    def small_gap_err(m):
        e = []
        for tr in test:
            for s, a, s2 in tr:
                if s[0] < 10:
                    p = m.step(np.array([s], float), np.array([a]))[0]
                    e.append(abs(p[2] - s2[2]) + abs(p[1] - s2[1]))
        return float(np.mean(e))
    print('  在车距小于 10 米的地方，一步预测两车速度的误差：随手开的数据学的 %.2f 米/秒，小心司机的数据学的 %.2f 米/秒' % (small_gap_err(wm), small_gap_err(wm2)))
    R = [follow_world(shooting_planner(wm2.step), seed=9000 + sd) for sd in range(40)]
    print('  用它来规划：撞车 %d / 40，最小车距中位数 %.1f 米，最近的一次 %.1f 米（随手开的数据学的模型：%.1f 米、%.1f 米）'
          % (sum(x[1] for x in R), np.median([x[2] for x in R]), min(x[2] for x in R), np.median([x[2] for x in R1]), min(x[2] for x in R1)))
    print('  这次没撞，但贴得更近了：模型在没见过的地方会“编”，规划器专门找代价最低的路，正好会往模型编错的地方钻。')
    print('  代价函数里那条“车距小于 1 秒 + 2 米就罚”的安全项，也是靠模型的预测来算的；模型错了，安全项一起错')
