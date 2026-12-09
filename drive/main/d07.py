# 第 7 步新写的代码
# ---------------- 学一个检测器：一个小小的神经网络 ----------------
# 不用任何深度学习框架，用 numpy 手写：输入每个格子周围 9×9 格的俯视图（3 个通道），
# 输出“这里是不是一辆车的中心”的概率。这就是 CenterPoint 一类方法“预测中心热力图”的最简版。
WIN = 9


def heat_target(n, centers, res=0.5, size=64.0, sigma=1.0):
    ii, jj = np.mgrid[0:n, 0:n]
    H = np.zeros((n, n), np.float32)
    for x, y in centers:
        ci, cj = (x + size / 2) / res - .5, (y + size / 2) / res - .5
        H = np.maximum(H, np.exp(-((ii - ci) ** 2 + (jj - cj) ** 2) / (2 * sigma ** 2)))
    return H


def patches(img):
    """每个格子周围 WIN×WIN 格、3 个通道，展平成一行。边上补 0。"""
    p = WIN // 2
    x = np.pad(img, ((0, 0), (p, p), (p, p)))
    v = np.lib.stride_tricks.sliding_window_view(x, (WIN, WIN), axis=(1, 2))   # 3, n, n, W, W
    n = img.shape[1]
    return v.transpose(1, 2, 0, 3, 4).reshape(n * n, -1)


def make_scene(seed):
    w = World(n_cars=20, seed=seed, n_peds=6)
    rng = np.random.default_rng(seed)
    for _ in range(int(rng.integers(10, 200))):
        w.step(0.1)
    ft = ego_tree(w.ego)
    P, ring, hit, boxes = lidar_scan(w, ft, rng)
    img = bev_raster(P)
    allc = [g for g in gt_boxes(w, ft, hit, boxes, kinds=('car',), rmax=45.0, min_pts=1) if abs(g[1]) < 30 and abs(g[2]) < 30]
    care = [g for g in gt_boxes(w, ft, hit, boxes, kinds=('car',), rmax=45.0) if abs(g[1]) < 30 and abs(g[2]) < 30]
    cs = [(g[1], g[2]) for g in care]
    ign = [(g[1], g[2]) for g in allc if (g[1], g[2]) not in cs]   # 身上只有 1—4 个点的车：找到不加分，没找到也不扣分
    return img, cs, P, ign


class MLP:
    """两层的小网络：输入 → 32 个隐藏单元（ReLU）→ 1 个输出（sigmoid）。参数用 Adam 更新。"""

    def __init__(self, nin, nh=32, seed=0):
        r = np.random.default_rng(seed)
        self.p = {'W1': r.normal(0, math.sqrt(2 / nin), (nin, nh)), 'b1': np.zeros(nh),
                  'W2': r.normal(0, math.sqrt(1 / nh), (nh, 1)), 'b2': np.zeros(1)}
        self.m = {k: np.zeros_like(v) for k, v in self.p.items()}
        self.v = {k: np.zeros_like(v) for k, v in self.p.items()}
        self.t = 0

    def forward(self, X):
        h = np.maximum(X @ self.p['W1'] + self.p['b1'], 0)
        z = (h @ self.p['W2'] + self.p['b2'])[:, 0]
        return 1 / (1 + np.exp(-np.clip(z, -30, 30))), h

    def loss_grad(self, X, y, wt):
        """带权重的二元交叉熵，以及它对每个参数的梯度（反向传播，手推的）。"""
        p, h = self.forward(X)
        eps = 1e-7
        loss = -np.sum(wt * (y * np.log(p + eps) + (1 - y) * np.log(1 - p + eps))) / wt.sum()
        dz = (wt * (p - y) / wt.sum())[:, None]
        g = {'W2': h.T @ dz, 'b2': dz.sum(0)}
        dh = dz @ self.p['W2'].T * (h > 0)
        g['W1'], g['b1'] = X.T @ dh, dh.sum(0)
        return loss, g

    def adam(self, g, lr=3e-3, b1=0.9, b2=0.999):
        self.t += 1
        for k in self.p:
            self.m[k] = b1 * self.m[k] + (1 - b1) * g[k]
            self.v[k] = b2 * self.v[k] + (1 - b2) * g[k] ** 2
            mh, vh = self.m[k] / (1 - b1 ** self.t), self.v[k] / (1 - b2 ** self.t)
            self.p[k] -= lr * mh / (np.sqrt(vh) + 1e-8)


def sample(img, centers, rng, neg_ratio=6):
    X = patches(img)
    H = heat_target(img.shape[1], centers).reshape(-1)
    pos = np.where(H > 0.3)[0]
    occ = np.where(img[0].reshape(-1) > 0)[0]                 # 负样本多从“有点但不是车中心”的格子里挑（难的）
    cand = np.setdiff1d(occ, pos)
    k = min(len(cand), max(neg_ratio * len(pos), 200))
    neg = rng.choice(cand, k, replace=False) if k else np.array([], int)
    rnd = rng.choice(len(H), 1500, replace=False)            # 再随便挑一些格子：大多数是空地，也得学会说“不是”
    idx = np.unique(np.r_[pos, neg, rnd])
    return X[idx], (H[idx] > 0.5).astype(float), np.where(H[idx] > 0.5, 3.0, 1.0)


def peaks(Hm, thr=0.5, size=64.0, res=0.5):
    """3×3 里最大、并且超过阈值的格子当成一个检测（这一步就是热力图版的“非极大值抑制”）。"""
    p = np.pad(Hm, 1, constant_values=0)
    v = np.lib.stride_tricks.sliding_window_view(p, (3, 3)).max(axis=(2, 3))
    ii, jj = np.where((Hm >= v) & (Hm > thr))
    return [('car', float(Hm[i, j]), (i + .5) * res - size / 2, (j + .5) * res - size / 2) for i, j in zip(ii, jj)]


def train(scenes, val, epochs=25, seed=0, log=True):
    rng = np.random.default_rng(seed)
    data = [sample(img, cs, rng) for img, cs, _, _ in scenes]
    X = np.concatenate([d[0] for d in data])
    y = np.concatenate([d[1] for d in data])
    wt = np.concatenate([d[2] for d in data])
    vdata = [sample(img, cs, np.random.default_rng(1)) for img, cs, _, _ in val]
    Xv = np.concatenate([d[0] for d in vdata])
    yv = np.concatenate([d[1] for d in vdata])
    wv = np.concatenate([d[2] for d in vdata])
    net = MLP(X.shape[1], seed=seed)
    hist = []
    for ep in range(epochs):
        order = rng.permutation(len(X))
        for k in range(0, len(X), 256):
            b = order[k:k + 256]
            _, g = net.loss_grad(X[b], y[b], wt[b])
            net.adam(g)
        tl, _ = net.loss_grad(X, y, wt)
        vl, _ = net.loss_grad(Xv, yv, wv)
        ap = eval_center(net, val)
        hist.append((tl, vl, ap))
        if ap > max([h[2] for h in hist[:-1]] or [-1]):
            best = {k: v.copy() for k, v in net.p.items()}      # 记下验证集平均精度最高的那一轮的参数
        if log and (ep in (0, 2, 4, 9) or ep == epochs - 1):
            print('    第 %2d 轮  训练损失 %.3f  验证损失 %.3f  验证集 AP %.3f' % (ep + 1, tl, vl, ap))
    net.p = best
    if log:
        print('    留下验证集 AP 最高的第 %d 轮；验证损失最低的是第 %d 轮' % (
            1 + int(np.argmax([h[2] for h in hist])), 1 + int(np.argmin([h[1] for h in hist]))))
    return net, hist, len(X)


def eval_center(net, val, thr_m=2.0):
    S, T, ng = [], [], 0
    for img, cs, P, ign in val:
        Hm = net.forward(patches(img))[0].reshape(img.shape[1:])
        res, n = match_center(peaks(Hm), cs, thr_m, ign)
        S += [r[0] for r in res]
        T += [r[1] for r in res]
        ng += n
    return average_precision(S, T, ng)


def match_center(dets, centers, thr, ignore=()):
    """按分数从高到低配对；没配上真值、但离某个“不算数”的车很近的检测，直接扔掉（KITTI 叫 DontCare）。"""
    D = sorted(dets, key=lambda d: -d[1])
    used = [False] * len(centers)
    res = []
    for d in D:
        best, bj = thr, -1
        for j, (x, y) in enumerate(centers):
            dd = math.hypot(d[2] - x, d[3] - y)
            if not used[j] and dd <= best:
                best, bj = dd, j
        if bj >= 0:
            used[bj] = True
        elif any(math.hypot(d[2] - x, d[3] - y) <= thr for x, y in ignore):
            continue
        res.append((d[1], bj >= 0))
    return res, len(centers)


def demo():
    print('造数据：每个场景是小镇里随机的一刻，自车周围 64×64 米的俯视图 + 车的中心（真值）')
    train_s = [make_scene(s) for s in range(100)]
    val_s = [make_scene(s) for s in range(1000, 1030)]
    test_s = [make_scene(s) for s in range(2000, 2030)]
    print('  训练 100 个场景，验证 30 个（用来挑“哪一轮最好”），测试 30 个（只在最后看一次）')
    print('  测试集里要找的车 %d 辆；另有 %d 辆身上只有 1—4 个点，算“不算数”' % (sum(len(v[1]) for v in test_s), sum(len(v[3]) for v in test_s)))
    print('\n用 100 个场景训练 15 轮：')
    net, hist, n = train(train_s, val_s, epochs=15)
    print('  训练样本 %d 个（每个是 9×9×3 = 243 个数）' % n)
    S, T, ng = [], [], 0
    for img, cs, P, ign in test_s:
        dets = [(d[0], d[1], d[2], d[3]) for d in detect(P) if d[0] == 'car' and abs(d[2]) < 30 and abs(d[3]) < 30]
        res, k = match_center(dets, cs, 2.0, ign)
        S += [r[0] for r in res]
        T += [r[1] for r in res]
        ng += k
    print('\n测试集上的平均精度（中心离真值 2 米以内算找到，nuScenes 就是按中心距离算的）：')
    print('  第五步的聚类检测器：%.3f' % average_precision(S, T, ng))
    print('  学出来的小网络：    %.3f' % eval_center(net, test_s))
    print('\n只用 4 个场景训练，会怎样？')
    net4, hist4, n4 = train(train_s[:4], val_s, epochs=15)
    print('  测试集平均精度：%.3f' % eval_center(net4, test_s))
    print('  训练损失降到很低、验证损失却不降反升：它背下了那 4 个场景，没学会“车长什么样”（过拟合）')
