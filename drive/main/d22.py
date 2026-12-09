# 第 22 步新写的代码
# ---------------- 数据闭环：车队记录、触发条件挖难例、事后标注、按场景切分 ----------------
_scenario19 = scenario


def scenario(kind, p, seed=0):
    """在第 19 步的四类场景之外，加一类“平常”：前面一辆车不紧不慢地开，速度慢慢地上下浮动。"""
    if kind == 'calm':
        gap, v0 = p
        def mv(a, t, dt):
            a.v = v0 - 0.5 + 1.0 * math.sin(0.4 * t + gap)
            a.x += a.v * dt
        return v0, [Agent('car', gap + Car.L, 0.0, v0, Car.L, Car.W, mv)], None
    return _scenario19(kind, p, seed)


NAMES['calm'] = '平常'


def rand_scenario(r, p_calm=0.8):
    """随机抽一个场景和它的参数（参数在一个范围里连续取值，不再是第 19 步的网格）。
    真实的车队，绝大多数时间都是平平常常地开：这里八成是“平常”，两成是四类难缠的场景。"""
    if r.random() < p_calm:
        return 'calm', (float(r.uniform(25, 60)), float(r.uniform(8, 14)))
    kind = str(r.choice(['cutin', 'ghost', 'brake', 'static'], p=[0.3, 0.3, 0.3, 0.1]))
    if kind == 'cutin':
        p = (float(r.uniform(1, 18)), float(r.uniform(1, 9)))
    elif kind == 'ghost':
        p = (float(r.uniform(8, 50)), float(r.uniform(6, 16)))
    elif kind == 'brake':
        p = (float(r.uniform(2, 9)), float(r.uniform(0.5, 2.0)))
    else:
        p = (float(r.uniform(8, 16)), bool(r.random() < 0.5))
    return kind, p


def obs_feats(ego, agents):
    """车在每一刻“看见”的东西，压成 5 个数：自车速度、本车道前方看得见的东西的车距（最多 80 米）、
    接近速度、前方路边停着的车有多远（最多 45 米）、有没有车正在切进本车道（0 或 1）。"""
    eye = (ego['x'] + 1.5, ego['y'])
    gap, dv, park, cut = 80.0, 0.0, 45.0, 0.0
    for a in agents:
        if a.kind == 'parked':
            if 0 < a.x - ego['x'] < 45:
                park = min(park, a.x - ego['x'])
            continue
        dx = a.x - ego['x']
        if dx < 0 or dx > 80:
            continue
        if any(seg_hits_box(eye, (a.x, a.y), b) for b in agents if b is not a and b.kind == 'parked'):
            continue
        now = abs(a.y - ego['y']) < (Car.W + a.w) / 2 + 0.3
        soon = abs(a.y + a.vy * 1.5 - ego['y']) < (Car.W + a.w) / 2 + 0.3
        if not (now or soon):
            continue
        g = dx - (Car.L + a.l) / 2
        if g < gap:
            gap, dv, cut = g, ego['v'] - a.v, 0.0 if now else 1.0
    return [ego['v'], max(gap, 0.0), dv, park, cut]


def episode(kind, p, pol='idm', shadow='careful', dt=0.05, T=14.0, delay=0.2, every=0.25):
    """开一段，记下每 every 秒一帧：特征、实际的加速度、影子模式里另一种开法“会怎么开”。"""
    v0, agents, trig = scenario(kind, p)
    ego = dict(x=0.0, y=0.0, v=v0, lane=0)
    buf = [0.0] * int(round(delay / dt))
    hit, min_ttc, max_dec, frames = False, math.inf, 0.0, []
    keep = int(round(every / dt))
    for k in range(int(T / dt)):
        t = k * dt
        if trig:
            trig(ego, agents, t)
        acc, lane = policy_acc(pol, ego, agents, t, v0)
        if k % keep == 0:
            sh = policy_acc(shadow, ego, agents, t, v0)[0] if shadow else acc
            frames.append(dict(t=t, f=obs_feats(ego, agents), a=acc, sh=sh))
        ego['lane'] = lane
        buf.append(acc)
        a = min(max(buf.pop(0), -8.0), 2.0)
        ego['v'] = max(0.0, ego['v'] + a * dt)
        ego['x'] += ego['v'] * dt
        ego['y'] += max(-1.2 * dt, min(1.2 * dt, 3.5 * ego['lane'] - ego['y']))
        for ag in agents:
            ag.step(t, dt)
        max_dec = max(max_dec, -a)
        for ag in agents:
            dx, dy = ag.x - ego['x'], ag.y - ego['y']
            if abs(dx) < (Car.L + ag.l) / 2 and abs(dy) < (Car.W + ag.w) / 2:
                hit = True
            if abs(dy) < (Car.W + ag.w) / 2 and dx > 0 and ego['v'] > ag.v + 0.1:
                min_ttc = min(min_ttc, max(0.0, dx - (Car.L + ag.l) / 2) / (ego['v'] - ag.v))
        if hit:
            break
    return dict(kind=kind, p=p, hit=hit, ttc=min_ttc, dec=max_dec, frames=frames)


TRIGGERS = {'急刹（减速度超过 5 米/秒²）': lambda e: e['dec'] > 5.0,
            '碰撞时间低于 1 秒': lambda e: e['ttc'] < 1.0,
            '影子模式不一致（差 3 米/秒²以上）': lambda e: any(abs(f['a'] - f['sh']) > 3.0 for f in e['frames'])}


def fleet(n=2000, seed=22, pol='idm'):
    r = np.random.default_rng(seed)
    return [episode(*rand_scenario(r), pol=pol) for _ in range(n)]


def lateral_tracks(n=600, seed=5, dt=0.1, T=8.0, sigma=0.2):
    """左车道的车：三分之一切进来，三分之一晃一下又回去，三分之一直走。测量有 0.2 米的噪声。"""
    r = np.random.default_rng(seed)
    t = np.arange(0, T, dt)
    out = []
    for i in range(n):
        typ = i % 3
        t0 = r.uniform(1.0, 5.0)
        u = np.clip((t - t0) / 2.0, 0, 1)
        if typ == 0:
            y = 3.5 - 3.5 * (3 * u ** 2 - 2 * u ** 3)
        elif typ == 1:
            y = 3.5 - 0.9 * np.sin(np.pi * np.clip((t - t0) / 2.5, 0, 1))
        else:
            y = 3.5 + 0 * t
        out.append((y, y + r.normal(0, sigma, len(t))))
    return t, out


def label_lateral(t, tracks, H=1.5, dt=0.1):
    """问题：在第 t 秒，这辆车 1.5 秒后会不会压到本车道（y < 1.75）？
    车上（在线）：用最近 0.5 秒的测量拟合一条直线往前推。事后（离线）：可以看未来的测量，平滑以后直接读 1.5 秒后的位置。"""
    h = int(round(H / dt))
    on, off, n = 0, 0, 0
    for y, z in tracks:
        zs = np.convolve(z, np.ones(5) / 5, mode='same')
        for k in range(5, len(t) - h - 3):
            truth = y[k + h] < 1.75
            A = np.vstack([t[k - 4:k + 1], np.ones(5)]).T
            sl, b0 = np.linalg.lstsq(A, z[k - 4:k + 1], rcond=None)[0]
            online = sl * t[k + h] + b0 < 1.75
            offline = zs[k + h] < 1.75
            on += online == truth
            off += offline == truth
            n += 1
    return on / n, off / n, n


def risk_dataset(eps, every=4):
    """风险预测：从某一刻的 5 个特征，猜“这一段最后会不会撞”。每 every 帧取一帧（0.25 秒 × 4 = 1 秒一帧）。"""
    X, Y, G = [], [], []
    for gi, e in enumerate(eps):
        for f in e['frames'][::every]:
            X.append(f['f'])
            Y.append(e['hit'])
            G.append(gi)
    return np.array(X), np.array(Y), np.array(G)


def nn1_bal(Xtr, Ytr, Xte, Yte):
    """最近邻分类的“平衡准确率”：撞的里面猜对几成、没撞的里面猜对几成，两者取平均（瞎猜是 50%）。"""
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
    A, B = (Xtr - mu) / sd, (Xte - mu) / sd
    pred = np.empty(len(B), bool)
    for s in range(0, len(B), 400):
        D = ((B[s:s + 400, None, :] - A[None, :, :]) ** 2).sum(-1)
        pred[s:s + 400] = Ytr[D.argmin(1)]
    return float(((pred & Yte).sum() / Yte.sum() + (~pred & ~Yte).sum() / (~Yte).sum()) / 2)


def demo():
    eps = fleet()
    n = len(eps)
    print('一、车队开了 %d 段（八成是平常的跟车，两成是四类难缠的场景，参数随机取；车上装的是“IDM 跟车”，影子模式里跑着“IDM + 小心”）' % n)
    hits = [e for e in eps if e['hit']]
    print('  撞了 %d 段（%.1f%%）' % (len(hits), 100 * len(hits) / n))
    mined = set()
    for nm, fn in TRIGGERS.items():
        s = {i for i, e in enumerate(eps) if fn(e)}
        mined |= s
        print('  触发条件 %-26s 挑出 %4d 段（%4.1f%%），其中撞了的 %3d 段' % (nm, len(s), 100 * len(s) / n, sum(eps[i]['hit'] for i in s)))
    print('  三个条件合起来挑出 %d 段（%.1f%%），撞了的 %d 段里抓住 %d 段；只存这些，硬盘省下 %.0f%%'
          % (len(mined), 100 * len(mined) / n, len(hits), sum(eps[i]['hit'] for i in mined), 100 - 100 * len(mined) / n))
    by = {}
    for i in mined:
        by[eps[i]['kind']] = by.get(eps[i]['kind'], 0) + 1
    print('  挑出来的按场景：' + '，'.join('%s %d' % (NAMES[k], by.get(k, 0)) for k in ('cutin', 'ghost', 'brake', 'static')))

    r = np.random.default_rng(99)
    rand_idx = r.choice(n, len(mined), replace=False)
    mined_l = sorted(mined)
    def crash_rate(idx, pol):
        return np.mean([run_scenario(eps[i]['kind'], eps[i]['p'], pol)['hit'] for i in idx])
    print('\n二、把挑出来的变成测试集，和同样多的随机片段比一比（新版本“IDM + 小心”在两个集合上的撞车比例）')
    for pol in ('idm', 'careful'):
        print('  %-10s 随机集 %5.1f%%   难例集 %5.1f%%' % (PNAMES[pol], 100 * crash_rate(rand_idx, pol), 100 * crash_rate(mined_l, pol)))
    print('  随机集里大部分片段平安无事，分不出两个版本的好坏；难例集才考得出差别')

    t, tr = lateral_tracks()
    on, off, m = label_lateral(t, tr)
    print('\n三、事后标注：“这辆车 1.5 秒后会不会压进我的车道？”（%d 个时刻）' % m)
    print('  车上当场判断（只能看过去 0.5 秒）：准确率 %.1f%%' % (100 * on))
    print('  事后标注（可以看未来、可以平滑）：  准确率 %.1f%%' % (100 * off))
    print('  标注不用当场给，所以能“作弊”看未来；用这样的标签去训练车上的模型，模型就学着从过去猜未来')

    X, Y, G = risk_dataset(eps)
    r = np.random.default_rng(0)
    te_f = r.random(len(X)) < 0.2
    te_g = np.isin(G, r.permutation(n)[:n // 5])
    b1 = nn1_bal(X[~te_f], Y[~te_f], X[te_f], Y[te_f])
    b2 = nn1_bal(X[~te_g], Y[~te_g], X[te_g], Y[te_g])
    print('\n四、按帧切还是按片段切：%d 帧，任务是“看这一刻，猜这一段最后会不会撞”，用最近邻分类，报平衡准确率（瞎猜 50%%）' % len(X))
    print('  随机按帧切出 20%% 当测试集：      %.1f%%' % (100 * b1))
    print('  按片段切（%d 段整段当测试集）：  %.1f%%' % (n // 5, 100 * b2))
    print('  按帧切时，测试帧的“邻居”常常就是同一段里前一秒、后一秒的那一帧，答案也一样：分数虚高。')
    print('  它考的是“认不认得这一段”，不是“会不会预测”。切分要按片段，最好按地点、按日期')

    print('\n五、一块 256 GB 的硬盘能放多少（数据率是假设的示意值，真车要看自己的传感器配置）')
    for nm, mbps in (('只录特征和目标列表（第 20 步的录包约 3 KB/秒）', 0.003), ('一个 1080p 相机（压缩后约 1 MB/秒）', 1.0), ('六个相机加一个激光雷达（约 20 MB/秒）', 20.0)):
        hours = 256e3 / mbps / 3600
        print('  %-30s 约 %s' % (nm, ('%.0f 小时' % hours) if hours < 2e4 else ('%.0f 万小时' % (hours / 1e4))))
