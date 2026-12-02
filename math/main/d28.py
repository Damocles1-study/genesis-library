# 第 28 步新写的代码
# ---------- 第 28 步 · 数学引擎 ----------
# 把全书的本事装进一只“聪明的团团”：它用状态机换心情（第 7 步），用视线判断能不能看见你（第 22 步），
# 看不见时在迷雾里用贝叶斯猜你在哪（第 16 步），追的时候走最短路（第 19 步）；
# 你挖树掉东西（第 17 步），结束时存档签名（第 14 步）。先让电脑自己玩一局给你看。
def smart_game(rng, moves, verbose=True):
    me, tuan, facing = start(), GAME_T, (-1, 0)
    fsm = FSM('逛', TUAN)
    belief = {c: (1.0 if c == me else 0.0) for c in WALK}
    bag, log = Counter(), []
    for t, mv in enumerate(moves, 1):
        dx, dy = {'n': (0, -1), 's': (0, 1), 'e': (1, 0), 'w': (-1, 0)}[mv]
        nxt = (me[0] + dx, me[1] + dy)
        if tile(*nxt) == 'T' and rng.random() < 0.5:
            bag[rng.choice(['苹果', '树苗', '木棍'])] += 1
        elif walkable(*nxt):
            me = nxt
        ok, why = sees(tuan, facing, me)
        state = fsm.feed('看见你' if ok else '看不见')
        belief = predict(belief)
        if ok:
            belief = {c: (1.0 if c == me else 0.0) for c in WALK}
        guess = max(belief, key=belief.get)
        target = me if ok else guess
        chase = rng.random() < (0.8 if state == '追' else 0.3)
        step = bfs_next(tuan, target) if chase else rng.choice(NB[tuan])
        if step != tuan:
            facing = vsub(step, tuan)
        tuan = step
        log.append((t, mv, me, tuan, state, ok))
        if verbose:
            print(f'  第 {t:>2} 回合：你走 {mv} → {me}；团团{"看见你了" if ok else "没看见你"}，心情“{state}”，'
                  f'{"直奔你" if state == "追" else "猜你在 " + str(guess)}，走到 {tuan}')
        if dist(me, tuan) <= 1:
            return 'lose', t, bag, log
    return 'win', len(moves), bag, log


def demo():
    print('第 28 步 · 数学引擎')
    plan = 'eeeess' + 'eee' + 'nn' + 'wwww'
    seed = next(s for s in range(1000) if smart_game(random.Random(s), plan, False)[0] == 'win' and sum(smart_game(random.Random(s), plan, False)[2].values()) >= 2)
    print(f'\n电脑替你走：{plan}（去东边那棵树 (12, 5) 挖三下，再回家）。下面是种子 {seed} 的一局：')
    result, t, bag, log = smart_game(random.Random(seed), plan)
    print(f'\n结果：{"平安回家" if result == "win" else "被团团抓住了"}（{t} 回合），背包：{dict(bag) or "空的"}')
    wins = sum(smart_game(random.Random(s), plan, False)[0] == 'win' for s in range(1000))
    lo, hi = wins / 1000 - 1.96 * math.sqrt(wins / 1000 * (1 - wins / 1000) / 1000), wins / 1000 + 1.96 * math.sqrt(wins / 1000 * (1 - wins / 1000) / 1000)
    print(f'同样的走法跑一千局：平安回家 {wins} 局，赢的机会约 {wins / 10:.1f}%（95% 置信区间 {lo:.1%} 到 {hi:.1%}）')
    pub, priv, _ = rsa_keys(64, 2026)
    save = f'玩家=小格；回合={t}；背包={sum(bag.values())}'
    sig = sign(save, priv)
    print(f'存档“{save}”已签名，验证：{verify(save, sig, pub)}')
    print('\n这只团团用到的数学：状态机（第 7 步）、向量和视线（第 22 步）、贝叶斯猜位置（第 16 步）、广度优先找路（第 19 步）、')
    print('  随机数（第 13、15 步）、期望和置信区间（第 17、19 步）、RSA 签名（第 14 步）。')
    try:
        ans = input('\n要不要自己玩一局？（y/n）')
    except EOFError:
        ans = 'n'
    if not ans.strip().lower().startswith('y'):
        print('好的。想玩的时候再运行这个文件，回答 y。')
        return
    cmd = regex_to_nfa('(go )?(n|s|e|w)')
    print('每回合输入一个方向：n 北、s 南、e 东、w 西（也可以写 go n）。走到树上有一半机会挖到东西。空行结束。')
    moves = []
    while True:
        line = input('> ').strip()
        if not line:
            break
        if not nfa_match(cmd, line):
            print('  看不懂这个命令（第 7 步的自动机说不合格）。')
            continue
        moves.append(line[-1])
        result, t, bag, log = smart_game(random.Random(len(moves)), moves, False)
        _, mv, me, tuan, state, ok = log[-1]
        show(lambda x, y: '你' if (x, y) == me else '团' if (x, y) == tuan else ('.' if ISLAND[y][x] == '@' else None))
        print(f'  团团{"看见你了" if ok else "没看见你"}，心情“{state}”。背包：{dict(bag) or "空的"}')
        if result == 'lose':
            print('  被团团抓住了！')
            break
