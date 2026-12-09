# 第 23 步新写的代码
# ---------------- 评测：一个综合分数、置信区间、随机种子、别在测试集上调参 ----------------
_policy22 = policy_acc


def policy_acc(pol, ego, agents, t, v_set, slow=7.0):
    """再加两种开法：'creep' 一直慢慢挪（最多 5 米/秒）；'careful@v' 是“小心”开法，但路边有车时降到 v 米/秒。"""
    if pol == 'creep':
        return _policy22('careful', ego, agents, t, min(v_set, 5.0))
    if pol.startswith('careful@'):
        return _policy22('careful', ego, agents, t, v_set, slow=float(pol[8:]))
    return _policy22(pol, ego, agents, t, v_set, slow)


PNAMES['creep'] = '一直慢慢挪'


def pdm_score(kind, p, pol, T=14.0, ttc_ok=1.0, dec_ok=4.0):
    """仿照 NAVSIM 的 PDM 分数（简化版）：
    不撞（NC）× 不出界（DAC）×（5 × 走了多远 EP + 5 × 碰撞时间够不够 TTC + 2 × 舒不舒服 C）÷ 12。
    这里的路是直的，不会出界，DAC 恒为 1；EP = 走的距离 ÷（初速度 × 14 秒），最多 1；
    TTC：全程最小碰撞时间不低于 1 秒记 1；C：最大减速度不超过 4 米/秒² 记 1。"""
    r = run_scenario(kind, p, pol, T=T, log=True)
    v0 = scenario(kind, p)[0]
    nc = 0.0 if r['hit'] else 1.0
    ep = min(1.0, r['rec'][-1][1] / (v0 * T))
    tt = 1.0 if r['ttc'] >= ttc_ok else 0.0
    c = 1.0 if r['dec'] <= dec_ok else 0.0
    return dict(nc=nc, ep=ep, ttc=tt, c=c, s=nc * (5 * ep + 5 * tt + 2 * c) / 12)


def test_set(n, seed, p_calm=0.5):
    r = np.random.default_rng(seed)
    return [rand_scenario(r, p_calm) for _ in range(n)]


def evaluate(pol, S):
    R = [pdm_score(k, p, pol) for k, p in S]
    return {key: np.array([x[key] for x in R]) for key in ('nc', 'ep', 'ttc', 'c', 's')}


def bootstrap_ci(x, B=2000, seed=0):
    r = np.random.default_rng(seed)
    m = np.array([x[r.integers(0, len(x), len(x))].mean() for _ in range(B)])
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def demo():
    S = test_set(400, seed=23)
    print('一、%d 个测试场景（一半平常、一半难缠），四种开法；分数仿照 NAVSIM 的 PDM 分数（简化版，见代码注释）' % len(S))
    print('  开法              撞车      走了多远 EP   碰撞时间够 TTC   舒服 C    综合分数')
    res = {}
    for pol in ('const', 'idm', 'careful', 'creep'):
        R = evaluate(pol, S)
        res[pol] = R
        print('  %-14s %6.1f%%     %5.2f        %5.2f         %5.2f     %5.3f' % (PNAMES[pol], 100 * (1 - R['nc'].mean()), R['ep'].mean(), R['ttc'].mean(), R['c'].mean(), R['s'].mean()))
    print('  只看撞车，“一直慢慢挪”最好；可它几乎不往前走，综合分数被 EP 拉下来。一个分数要同时管安全和“把活干了”')

    print('\n二、置信区间：同样 400 个场景，自助法（有放回地重抽 2000 次）')
    for pol in ('idm', 'careful'):
        lo, hi = bootstrap_ci(res[pol]['s'])
        print('  %-10s 综合分数 %.3f，95%% 区间 [%.3f, %.3f]' % (PNAMES[pol], res[pol]['s'].mean(), lo, hi))
    d = res['careful']['s'] - res['idm']['s']
    lo, hi = bootstrap_ci(d)
    print('  两者之差（同一个场景上相减，再重抽）：%.3f，95%% 区间 [%.3f, %.3f]%s' % (d.mean(), lo, hi, '，不含 0：差别是真的' if lo > 0 else '，含 0：说不清'))
    print('  有 %d 个场景“小心”更好，%d 个更差，其余一样' % ((d > 1e-9).sum(), (d < -1e-9).sum()))

    print('\n三、只换一批测试场景（每批 50 个），“IDM + 小心”的撞车比例：')
    rates = []
    for sd in range(5):
        R = evaluate('careful', test_set(50, seed=100 + sd))
        rates.append(1 - R['nc'].mean())
    print('  ' + '   '.join('%.0f%%' % (100 * x) for x in rates) + '　（同一个开法，只是考题不同）')
    print('  50 个场景太少：一次评测的结果，要和“换一批题会差多少”一起报')

    print('\n四、在测试集上调参：“小心”开法路边有车时降到多少米/秒？')
    pool = test_set(2000, seed=6, p_calm=0.2)
    cands = [3, 4, 5, 6, 7, 8, 9, 10, 12]
    M = np.array([evaluate('careful@%d' % v, pool)['s'] for v in cands])     # 9 × 2000：每个值在每个场景上的分数
    true = M.mean(1)
    print('  在 2000 个场景上算的“真实”分数：' + '，'.join('%d → %.3f' % (v, x) for v, x in zip(cands, true)))
    r = np.random.default_rng(0)
    picked, opt = [], []
    for _ in range(500):
        idx = r.choice(len(pool), 60, replace=False)
        sm = M[:, idx].mean(1)
        b = int(sm.argmax())
        picked.append(cands[b])
        opt.append(sm[b] - true[b])
    picked = np.array(picked)
    print('  假装只有 60 个场景当“测试集”，在上面挑分数最高的那个值，再拿这 60 个场景上的分数去报告。重复 500 次：')
    print('  挑中的值：' + '，'.join('%d 有 %d 次' % (v, (picked == v).sum()) for v in cands if (picked == v).sum()))
    print('  报告的分数平均比它的真实分数高 %.3f（不挑、直接报 7 米/秒的话，平均偏差是 %.3f）' % (np.mean(opt), np.mean([M[4, r.choice(len(pool), 60, replace=False)].mean() - true[4] for _ in range(500)])))
    print('  挑的时候用过的题，再拿来报分数，分数会偏高：挑出来的就是在这批题上运气好的那个。调参用验证集，测试集只在最后考一次')
