# 第 21 步新写的代码
# ---------------- 安全：ASIL、冗余、运行设计域和最小风险、场景空间里找“不安全的地方”、要开多少公里 ----------------
def asil(S, E, C):
    """ISO 26262 风险图：严重度 S1—S3、暴露率 E1—E4、可控性 C1—C3。
    表上的规律正好是“三个数加起来”：10 → D，9 → C，8 → B，7 → A，更小 → QM（只按一般质量管理做）。S0、E0、C0 不评。"""
    if min(S, E, C) == 0:
        return 'QM'
    return {10: 'D', 9: 'C', 8: 'B', 7: 'A'}.get(S + E + C, 'QM')


def redundancy(lam, hours, beta):
    """两个独立通道都失效的概率，加上“同一个原因让两个一起坏”的共因失效（β 因子）。lam 是每小时失效率。"""
    p1 = 1 - math.exp(-lam * hours)
    indep = ((1 - beta) * p1) ** 2
    common = 1 - math.exp(-beta * lam * hours)
    return p1, indep, common


def odd_exit(v0=25.0, t_exit=5.0, takeover=None, warn_t=10.0, mrm_dec=2.0, dt=0.05):
    """车在高速上开，第 t_exit 秒驶出运行设计域（比如雨太大、地图到头了），发出接管请求。
    司机 takeover 秒后接手；warn_t 秒内没人接，就执行最小风险策略：以 mrm_dec 的减速度在本车道停下、打开双闪。"""
    x, v, t, state, log = 0.0, v0, 0.0, '自动驾驶', []
    while t < 60.0:
        new = state
        if state == '自动驾驶' and t >= t_exit:
            new = '请求接管'
        elif state == '请求接管':
            if takeover is not None and t - t_exit >= takeover:
                new = '司机接管'
            elif t - t_exit >= warn_t:
                new = '最小风险：减速停车'
        elif state == '最小风险：减速停车' and v <= 0.0:
            new = '已停车、双闪'
        if new != state:
            log.append((round(t, 2), new, round(x, 1), round(v, 1)))
            state = new
        if state in ('司机接管', '已停车、双闪'):
            break
        if state == '最小风险：减速停车':
            v = max(0.0, v - mrm_dec * dt)
        x += v * dt
        t += dt
    return log


def sample_ghost(n, pol='careful', seed=0):
    """在鬼探头的参数空间里随机撒点：人冒出来时离自车 8—50 米，自车速度 6—16 米/秒。返回每个点和撞没撞。"""
    rng = np.random.default_rng(seed)
    pts = np.column_stack([rng.uniform(8, 50, n), rng.uniform(6, 16, n)])
    hits = np.array([run_scenario('ghost', (D, v), pol)['hit'] for D, v in pts])
    return pts, hits


def demo():
    print('一、ISO 26262 的风险图：ASIL = 严重度 S × 暴露率 E × 可控性 C 查表（下面是 S3 那一块，C 越大越难控制）')
    print('         C1    C2    C3')
    for E in (1, 2, 3, 4):
        print('  S3 E%d   %-4s  %-4s  %-4s' % (E, asil(3, E, 1), asil(3, E, 2), asil(3, E, 3)))
    print('  三个示例（评级是本书举例，真实项目要按具体的车和功能逐项分析）：')
    for nm, S, E, C in (('高速上方向盘突然自己大角度转向', 3, 4, 3), ('高速上没有原因的全力制动', 3, 4, 2),
                        ('倒车影像晚了一秒才出来', 1, 4, 1)):
        print('  %-20s S%d E%d C%d → ASIL %s' % (nm, S, E, C, asil(S, E, C)))

    print('\n二、冗余：一个感知通道每小时失效率 1e-4（假设），开 1 小时')
    for beta in (0.0, 0.01, 0.1):
        p1, ind, com = redundancy(1e-4, 1.0, beta)
        print('  共因失效占比 β = %-4g：单通道坏的概率 %.1e；两个都坏（独立） %.1e，加上共因 %.1e，合计 %.1e' % (beta, p1, ind, com, ind + com))
    print('  两套一样的相机放在一起，被同一摊泥糊住就一起瞎了：冗余要“不一样”（不同原理、不同供电、不同软件）才有用')

    print('\n三、驶出运行设计域：120 公里/时，第 5 秒雨太大，请求接管')
    for title, tk in (('司机 3 秒后接手：', 3.0), ('司机一直没接：', None)):
        print(' ', title)
        for t, st, x, v in odd_exit(takeover=tk):
            print('    %5.1f 秒  %-10s 位置 %6.1f 米  速度 %4.1f 米/秒' % (t, st, x, v))
    print('  请求接管以后，车仍要自己负责一段时间；没人接手，就要能自己安全地停下（停在哪儿、开不开双闪、怎样避开后车，都是设计的一部分）')

    print('\n四、预期功能安全：在鬼探头的参数空间里随机撒点，找“没有故障也会出事”的地方（用第 19 步的“IDM + 小心”）')
    pts, hits = sample_ghost(600)
    for n in (50, 150, 600):
        k = int(hits[:n].sum())
        p = k / n
        half = 1.96 * math.sqrt(max(p * (1 - p), 1e-9) / n)
        print('  撒 %3d 个点：撞了 %3d 个，比例 %.3f（95%% 区间约 ± %.3f）' % (n, k, p, half))
    bad = pts[hits]
    print('  撞了的点：人冒出来时离自车 %.1f—%.1f 米，自车 %.1f—%.1f 米/秒' % (bad[:, 0].min(), bad[:, 0].max(), bad[:, 1].min(), bad[:, 1].max()))
    print('  这就是“触发条件”：在这个范围里，系统没有坏，按设计工作，照样会撞。下一步是改设计（更早减速、绕开停着的车），')
    print('  或者把这片参数划出运行设计域（比如路边停满车的窄街不开自动驾驶）')

    print('\n五、要开多少里程，才能说“比人安全”')
    for n in (1000, 10000):
        print('  测了 %5d 次一次都没出事：只能说失败率大概率（95%%）低于 3 / %d = %.4f（“三的规则”）' % (n, n, 3 / n))
    rate = 1.09e-8
    print('  以美国人类司机约每 1 亿英里 1.09 起死亡事故为基准：要一次都不出事地开 ln(20) / 1.09e-8 ≈ %.2f 亿英里，' % (math.log(20) / rate / 1e8))
    print('  才能有 95% 的把握说“不比人差”。这就是为什么大家要靠仿真、场景库和分解论证，而不是只靠路测里程')
