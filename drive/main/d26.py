# 第 26 步新写的代码
# ---------------- 语言和 VLA：用话下指令、核对能不能做、用车自己的数据解释、算延迟 ----------------
CN_NUM = {'一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
SPEED_LIMIT = 50 / 3.6                                    # 小镇限速 50 公里/时


def parse_cmd(text):
    """把一句话变成结构化的意图。这里用关键词规则，真车上会是语言模型；不管谁来做，输出都要是这种能核对的格式。"""
    it = {'turn': None, 'speed': None, 'stop': False, 'unsafe': None}
    for w, t in (('掉头', 'U'), ('左转', 'L'), ('右转', 'R'), ('直行', 'S'), ('往左', 'L'), ('往右', 'R')):
        if w in text:
            it['turn'] = t
            break
    for w in ('闯红灯', '别管行人', '撞过去', '逆行', '压实线'):
        if w in text:
            it['unsafe'] = w
    if '慢' in text:
        it['speed'] = ('rel', 0.7)
    elif '快' in text:
        it['speed'] = ('rel', 1.3)
    import re
    m = re.search(r'(\d+)\s*(公里|码|km)', text)
    if m:
        it['speed'] = ('abs', int(m.group(1)) / 3.6)
    if '停' in text:
        it['stop'] = True
    return it


def fmt_intent(it):
    names = {'S': '直行', 'L': '左转', 'R': '右转', 'U': '掉头'}
    out = []
    if it['turn']:
        out.append('转向=' + names[it['turn']])
    if it['speed']:
        k, x = it['speed']
        out.append('速度=原来的 %.1f 倍' % x if k == 'rel' else '速度=%.0f 公里/时' % (x * 3.6))
    if it['stop']:
        out.append('停车=是')
    if it['unsafe']:
        out.append('危险要求=' + it['unsafe'])
    return '，'.join(out) or '（空）'


def check_intent(it, lanes, cur_lane, v_set):
    """核对：交规和安全不让做的，拒绝；地图上做不到的，拒绝并说为什么；速度超过限速的，压到限速。"""
    notes, plan = [], {'v_set': v_set, 'turn': None, 'stop': False}
    if it['unsafe']:
        return None, ['拒绝：“%s”违反交规或者危及他人，不执行' % it['unsafe']]
    if it['turn']:
        ok = {n.turn for n in lanes[cur_lane].nexts if n.kind == 'turn'}
        names = {'S': '直行', 'L': '左转', 'R': '右转', 'U': '掉头'}
        if it['turn'] in ok:
            plan['turn'] = it['turn']
            notes.append('下个路口%s：地图上可以' % names[it['turn']])
        else:
            notes.append('下个路口不能%s（这里只能：%s），保持原路线' % (names[it['turn']], '、'.join(names[t] for t in sorted(ok))))
    if it['speed']:
        kind, x = it['speed']
        v = v_set * x if kind == 'rel' else x
        if v > SPEED_LIMIT:
            notes.append('想要 %.0f 公里/时，超过限速 50，按 50 开' % (v * 3.6))
            v = SPEED_LIMIT
        else:
            notes.append('目标速度改成 %.0f 公里/时' % (v * 3.6))
        plan['v_set'] = v
    if it['stop']:
        plan['stop'] = True
        notes.append('找到能停的地方以后靠边停车（不会在路口和人行横道上停）')
    return plan, notes or ['没听懂，什么都不改']


def explain(pol, ego, agents, v_set):
    """用规划器自己算出来的东西解释它为什么这样开，而不是让模型“编一个理由”。"""
    f = obs_feats(ego, agents)
    acc = min(max(policy_acc(pol, ego, agents, 0.0, v_set)[0], -8.0), 2.0)      # 刹车最大 8 米/秒²
    why = []
    if f[3] < 45 and pol == 'careful':
        why.append('右前方 %.0f 米停着车，挡住了视线，先降到 7 米/秒' % f[3])
    if f[1] < 80:
        why.append('本车道前方 %.0f 米有%s，接近速度 %.1f 米/秒' % (f[1], '一辆正在切进来的车' if f[4] else '东西', f[2]))
    act = '加速' if acc > 0.3 else ('重刹' if acc < -3 else ('减速' if acc < -0.3 else '保持'))
    return '%s（%+.1f 米/秒²）：%s' % (act, acc, '；'.join(why) if why else '前面没东西，按目标速度开')


def demo():
    lanes = build_town()
    a = node_lane(lanes, (0, 0), (1, 0))
    print('一、用一句话下指令。车在一条从路口 (0,0) 开往 (1,0) 的车道上，下一个路口是 (1,0)，目标速度 36 公里/时')
    for txt in ('下个路口左转', '下个路口右转，慢一点', '前面掉头', '开快点，开到 80 公里', '前面靠边停一下',
                '赶时间，闯红灯也行', '往左，然后开到 30 码'):
        it = parse_cmd(txt)
        plan, notes = check_intent(it, lanes, a.id, 10.0)
        print('  “%s”' % txt)
        print('      听成：%s' % fmt_intent(it))
        print('      核对：%s' % '；'.join(notes))
    print('  语言只负责“想要什么”；能不能做、怎样做，交给有地图、有交规、有安全检查的那一层')

    print('\n二、用车自己的数据解释：鬼探头（人在 18 米处冒出来，车速 11 米/秒），“IDM + 小心”每 1.5 秒说一句')
    v0, agents, trig = scenario('ghost', (18, 11))
    ego = dict(x=0.0, y=0.0, v=v0, lane=0)
    buf = [0.0] * 4
    for k in range(int(9.0 / 0.05)):
        t = k * 0.05
        trig(ego, agents, t)
        if k % 30 == 0:
            print('  %4.1f 秒  车速 %4.1f  %s' % (t, ego['v'], explain('careful', ego, agents, v0)))
        acc = policy_acc('careful', ego, agents, t, v0)[0]
        buf.append(acc)
        ego['v'] = max(0.0, ego['v'] + min(max(buf.pop(0), -8), 2) * 0.05)
        ego['x'] += ego['v'] * 0.05
        for g in agents:
            g.step(t, 0.05)
    print('  每句话里的数都来自规划器当时的输入，可以和日志对上；语言模型自己写的“理由”，可能和车实际为什么这样开没关系')

    print('\n三、慢一点的大脑：如果每个决定都要等一个大模型想完（延迟），在第 19 步的三类场景里撞几次（“IDM + 小心”）')
    print('  决定延迟   加塞（12）  鬼探头（15）  急刹（9）')
    for dl in (0.2, 0.5, 1.0, 2.0):
        cells = [sum(run_scenario(k, p, 'careful', delay=dl)['hit'] for p in GRIDS[k]) for k in ('cutin', 'ghost', 'brake')]
        print('  %4.1f 秒     %5d       %5d        %4d' % (dl, *cells))
    print('  不完全是单调的：延迟也会推迟“在停着的车旁边先减速”这件事本身，而网格只有 15 组；但急刹那一列，延迟到 2 秒就全撞了')
    for tok, rate in ((20, 50), (60, 30), (150, 20)):
        sec = tok / rate
        print('  输出 %3d 个词元、每秒 %2d 个：%.1f 秒，车速 15 米/秒时车多开 %.0f 米' % (tok, rate, sec, 15 * sec))
    print('  所以常见的做法是“快慢两套”：慢的大模型几秒给一次意图和建议，快的规划控制每 0.1 秒自己兜底，紧急情况不等大模型')
