# 第 16 步新写的代码
# ---------- 第 16 步 · 迷雾里的团团 ----------
# 起了雾，看不见团团。每一回合你能“听”一下：它离你近（3 步以内）的时候，十次有九次能听到动静；
# 离得远的时候，也有两成的时候会听错。贝叶斯公式告诉我们：听到（或没听到）以后，团团在每一格的可能性该怎样改。
P_HEAR_NEAR, P_HEAR_FAR = 0.9, 0.2


def bayes_disease(prior, sens, false_pos):
    """经典的例子：先验 prior，查对的概率 sens，误报的概率 false_pos；查出阳性以后真有病的概率"""
    p_pos = prior * sens + (1 - prior) * false_pos            # 全概率公式
    return prior * sens / p_pos


def predict(belief):
    """团团随便走了一步：每一格的可能性平均分给它的邻居（全概率公式）"""
    nb = {c: 0.0 for c in WALK}
    for c, p in belief.items():
        for n in NB[c]:
            nb[n] += p / len(NB[c])
    return nb


def update(belief, heard, me):
    """听到动静（或没听到）以后，用贝叶斯公式改：新的 ∝ 旧的 × 似然"""
    post = {}
    for c, p in belief.items():
        near = dist(c, me) <= 3
        like = (P_HEAR_NEAR if near else P_HEAR_FAR) if heard else (1 - P_HEAR_NEAR if near else 1 - P_HEAR_FAR)
        post[c] = p * like
    z = sum(post.values())
    return {c: v / z for c, v in post.items()}


def demo():
    print('第 16 步 · 迷雾里的团团')
    print('\n先算一个经典的：一千人里有一人得病，检查查得出 99% 的病人，可也会把 5% 的健康人误报成阳性。')
    print(f'  查出阳性，真得病的概率 = {bayes_disease(0.001, 0.99, 0.05):.3%}（大多数阳性是误报！）')
    print(f'  再查一次又是阳性：{bayes_disease(bayes_disease(0.001, 0.99, 0.05), 0.99, 0.05):.1%}')
    rng = random.Random(16)
    me = start()
    belief = {c: 1 / len(WALK) for c in WALK}            # 一开始什么都不知道：每格一样
    tuan = (12, 6)
    print(f'\n迷雾里：团团真正在 {tuan}（你不知道）。你站在 {me}，每回合听一次。')
    for t in range(1, 9):
        tuan = rng.choice(NB[tuan])
        belief = predict(belief)
        near = dist(tuan, me) <= 3
        heard = rng.random() < (P_HEAR_NEAR if near else P_HEAR_FAR)
        belief = update(belief, heard, me)
        best = max(belief, key=belief.get)
        p_near = sum(p for c, p in belief.items() if dist(c, me) <= 3)
        print(f'  第 {t} 回合：{"听到了" if heard else "没听到"}；团团在 3 步以内的可能性 {p_near:.0%}；'
              f'最可能在 {best}（{belief[best]:.1%}）；它其实在 {tuan}')
    show(lambda x, y: ('团' if (x, y) == tuan else '你' if (x, y) == me else str(min(9, int(belief[(x, y)] * 200)))) if (x, y) in belief else None,
         '  最后的“相信程度”（每格的可能性 × 200，取整，最多 9）：')
