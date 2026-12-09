"""第七章附加：同样的数据，用 PyTorch 训练一个小卷积网络，在 Mac 上用 MPS（苹果显卡），在 NVIDIA 笔记本上用 CUDA。

放在 minidrive_s07.py（或 s07.py）旁边运行：
    python3 -m pip install torch          # 第一次要装
    python3 c7_torch.py                   # 自动挑 mps / cuda / cpu
    python3 c7_torch.py cpu               # 指定只用 CPU，比一比速度
"""
import importlib.util
import os
import sys
import time

import numpy as np
import torch
import torch.nn as nn

HERE = os.path.dirname(os.path.abspath(__file__))
for name in ('minidrive_s07.py', 's07.py'):
    path = os.path.join(HERE, name)
    if os.path.exists(path):
        break
else:
    sys.exit('找不到 minidrive_s07.py：先下载第七步的完整文件，和这个脚本放在同一个文件夹里')
spec = importlib.util.spec_from_file_location('md', path)
md = importlib.util.module_from_spec(spec)
spec.loader.exec_module(md)


def pick_device():
    if len(sys.argv) > 1:
        return torch.device(sys.argv[1])
    if torch.backends.mps.is_available():
        return torch.device('mps')
    if torch.cuda.is_available():
        return torch.device('cuda')
    return torch.device('cpu')


class TinyNet(nn.Module):
    """三层卷积：每一层看 3×3 格，三层叠起来正好也是 7×7 的视野，和主线的 MLP（9×9 窗口）差不多大。"""

    def __init__(self):
        super().__init__()
        self.f = nn.Sequential(nn.Conv2d(3, 32, 3, padding=1), nn.ReLU(),
                               nn.Conv2d(32, 32, 3, padding=2, dilation=2), nn.ReLU(),
                               nn.Conv2d(32, 1, 3, padding=1))

    def forward(self, x):
        return self.f(x)[:, 0]


def ap_of(net, scenes, dev):
    S, T, ng = [], [], 0
    net.eval()
    with torch.no_grad():
        X = torch.tensor(np.stack([s[0] for s in scenes]), dtype=torch.float32, device=dev)
        H = torch.sigmoid(net(X)).cpu().numpy()
    for h, (img, cs, P, ign) in zip(H, scenes):
        res, n = md.match_center(md.peaks(h), cs, 2.0, ign)
        S += [r[0] for r in res]
        T += [r[1] for r in res]
        ng += n
    net.train()
    return md.average_precision(S, T, ng)


def main():
    dev = pick_device()
    torch.manual_seed(0)
    print('设备：', dev)
    t0 = time.time()
    train_s = [md.make_scene(s) for s in range(100)]
    val_s = [md.make_scene(s) for s in range(1000, 1030)]
    test_s = [md.make_scene(s) for s in range(2000, 2030)]
    print('造数据用了 %.1f 秒（和主线第七步是同一批场景）' % (time.time() - t0))
    X = torch.tensor(np.stack([s[0] for s in train_s]), dtype=torch.float32, device=dev)
    Y = torch.tensor(np.stack([md.heat_target(128, s[1]) for s in train_s]), dtype=torch.float32, device=dev)
    W = 1 + 30 * (Y > 0.3).float()                    # 车中心附近的格子很少，给它们大一点的权重
    net = TinyNet().to(dev)
    opt = torch.optim.Adam(net.parameters(), lr=3e-3)
    lossf = nn.BCEWithLogitsLoss(reduction='none')
    best, best_ap, best_ep = None, -1, 0
    t0 = time.time()
    for ep in range(200):
        perm = torch.randperm(len(X), device=dev)
        for k in range(0, len(X), 10):
            b = perm[k:k + 10]
            loss = (lossf(net(X[b]), Y[b]) * W[b]).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
        if (ep + 1) % 20 == 0:
            ap = ap_of(net, val_s, dev)
            print('  第 %2d 轮  训练损失 %.4f  验证集 AP %.3f' % (ep + 1, loss.item(), ap))
            if ap > best_ap:
                best_ap, best_ep = ap, ep + 1
                best = {k: v.clone() for k, v in net.state_dict().items()}
    if dev.type == 'mps':
        torch.mps.synchronize()
    print('训练 200 轮用了 %.1f 秒' % (time.time() - t0))
    net.load_state_dict(best)
    print('留下验证集最好的第 %d 轮；测试集平均精度 %.3f' % (best_ep, ap_of(net, test_s, dev)))
    print('参数一共 %d 个' % sum(p.numel() for p in net.parameters()))


if __name__ == '__main__':
    main()
