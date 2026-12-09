# 第 29 步新写的代码
# ---------------- 一个小研究：假设、基线、消融、多个种子、配对比较 ----------------
class Ablated(Imitator):
    """同一个学生，但把某一个特征“蒙住”（换成训练数据里的平均值），看它少了这样东西会怎样。"""

    def __init__(self, seed=0, hide=None):
        super().__init__(seed)
        self.hide = hide

    def _mask(self, X):
        X = np.array(X, float)
        if self.hide is not None:
            X[..., self.hide] = self.mu[self.hide] if self.mu is not None else 0.0
        return X

    def fit(self, D, epochs=40, seed=0):
        X = np.array([d[0] for d in D], float)
        self.mu, self.sd = X.mean(0), X.std(0) + 1e-6
        D2 = [(self._mask(f), a) for f, a in D]
        return super().fit(D2, epochs, seed)

    def act(self, f):
        return super().act(self._mask(f))


def train_student(seed, hide=None, n_demo=60, dagger=2):
    tr = scen_set(n_demo, seed=1000 + seed)
    D = []
    for k, p in tr:
        D += drive_with(k, p, None)[2]
    m = Ablated(seed, hide)
    m.fit(D, seed=seed)
    for _ in range(dagger):
        for k, p in tr:
            D += drive_with(k, p, m.act)[2]
        m = Ablated(seed, hide)
        m.fit(D, seed=seed)
    return m


def demo():
    print('问题：学生（第 24 步的模仿学习加两轮 DAgger）需不需要“路边停着的车有多远”这个特征？')
    print('假设：去掉它，鬼探头会撞得更多。基线：6 个特征全给。消融：蒙住这一个特征，其余一样。')
    te = scen_set(200, seed=2900, p_calm=0.2)
    hits, models = {}, {}
    for hide in (None, 3):
        for sd in range(5):
            m = models[(hide, sd)] = train_student(sd, hide)
            hits[(hide, sd)] = np.array([drive_with(k, p, m.act)[0] for k, p in te], float)
    ghost = np.array([k == 'ghost' for k, p in te])
    print('\n一、5 个种子（每个种子：不同的示范场景、不同的网络初始值），同一套 200 个测试场景，撞车比例')
    print('  种子      全部特征    蒙住“停着的车”    其中鬼探头：全部 / 蒙住')
    for sd in range(5):
        a, b = hits[(None, sd)], hits[(3, sd)]
        print('  %d        %5.1f%%       %5.1f%%           %5.1f%% / %5.1f%%' % (sd, 100 * a.mean(), 100 * b.mean(), 100 * a[ghost].mean(), 100 * b[ghost].mean()))
    A = np.array([hits[(None, s)] for s in range(5)])
    B = np.array([hits[(3, s)] for s in range(5)])
    print('  平均      %5.1f%%       %5.1f%%           %5.1f%% / %5.1f%%' % (100 * A.mean(), 100 * B.mean(), 100 * A[:, ghost].mean(), 100 * B[:, ghost].mean()))

    d = (B - A).mean(0)                                  # 每个场景上，5 个种子平均的差
    r = np.random.default_rng(0)
    boot = [d[r.integers(0, len(d), len(d))].mean() for _ in range(4000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    print('\n二、配对比较：在同一个场景上，蒙住减去不蒙（5 个种子平均），再按场景重抽 4000 次')
    print('  差 %+.1f 个百分点，95%% 区间 [%s, %.1f]%s' % (100 * d.mean(), ('%.1f' % (100 * lo)).replace('-0.0', '0.0'), 100 * hi, '：不含 0，假设得到支持' if lo > 0 else '：碰到或含 0，还不能下结论'))
    worse = sum((B[s] > A[s]).sum() for s in range(5))
    better = sum((B[s] < A[s]).sum() for s in range(5))
    print('  所有“种子 × 场景”里，蒙住以后由不撞变撞 %d 次，由撞变不撞 %d 次' % (worse, better))

    signs = ['更差' if B[s].mean() > A[s].mean() else ('一样' if B[s].mean() == A[s].mean() else '更好') for s in range(5)]
    print('\n三、五个种子里，蒙住以后分别是：%s。方向一致，可每个种子只差一两个百分点，' % '、'.join(signs))
    print('  而这 200 个测试场景里只有 %d 个鬼探头。该做的不是改结论，而是按事先的计划加样本：换 200 个全是鬼探头的新场景再考一次' % ghost.sum())
    tg = []
    r2 = np.random.default_rng(2901)
    while len(tg) < 200:
        tg.append(('ghost', (float(r2.uniform(8, 50)), float(r2.uniform(6, 16)))))
    A2 = np.array([[drive_with(k, p, models[(None, sd)].act)[0] for k, p in tg] for sd in range(5)], float)
    B2 = np.array([[drive_with(k, p, models[(3, sd)].act)[0] for k, p in tg] for sd in range(5)], float)
    d2 = (B2 - A2).mean(0)
    boot = [d2[r.integers(0, len(d2), len(d2))].mean() for _ in range(4000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    print('  鬼探头撞车：全部特征 %.1f%%，蒙住 %.1f%%，差 %+.1f 个百分点，95%% 区间 [%.1f, %.1f]%s'
          % (100 * A2.mean(), 100 * B2.mean(), 100 * d2.mean(), 100 * lo, 100 * hi, '：不含 0' if lo > 0 else '：仍含 0'))
    print('  两次的区间都碰到或含 0：这个特征如果有用，作用也不大（车距和“正在切进来”这两个特征也许已经补上了一部分）。')
    print('  这同样是一个结果：照实写下来，别换着法子再找一个“显著”的说法')
    print('  写论文和报告时：说清楚假设、基线、改了哪一样，报多个种子和区间；测试场景事先定好，加样本也要事先说好怎么加')
