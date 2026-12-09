# 第 27 步新写的代码
# ---------------- 用 AI 做项目：金标准测试、实验记录、可复现 ----------------
import json, hashlib, inspect, platform, time


def golden_numbers():
    """挑几样“全书都靠它们”的数：改代码以后，这些数变了，就要能说出为什么。"""
    lanes = build_town()
    a = node_lane(lanes, (0, 0), (1, 0))
    b = node_lane(lanes, (2, 1), (2, 2))
    path, _ = route(lanes, a.id, b.id)
    pts = np.concatenate([lanes[i].pts for i in path])
    keep = np.concatenate([[True], np.hypot(*np.diff(pts, axis=0).T) > 1e-6])
    ref = RefPath(pts[keep], v_set=12.0)
    mg, mt, _, _ = follow_sim('idm', delay=0.5)
    g = {'第 15 步 路线长度（米）': round(sum(lanes[i].length for i in path)),
         '第 15 步 前车急刹、反应 0.5 秒，IDM 最小车距（米）': round(mg, 2),
         '第 18 步 纯追踪横向误差均方根（米）': round(drive_ref(ref, 'pp')['rms'], 2),
         '第 18 步 带延迟补偿的 MPC，延迟 0.4 秒（米）': round(drive_ref(ref, 'mpc_d', delay=0.4)['rms'], 2)}
    for pol in ('idm', 'careful'):
        g['第 19 步 %s 撞车（加塞/鬼探头/急刹/静止）' % PNAMES[pol]] = '/'.join(str(sum(run_scenario(k, p, pol)['hit'] for p in GRIDS[k])) for k in ('cutin', 'ghost', 'brake', 'static'))
    g['第 23 步 小心开法 100 个场景的综合分数'] = '%.3f' % float(evaluate('careful', test_set(100, seed=23))['s'].mean())
    return g


def check_golden(gold, now):
    bad = [(k, gold[k], now.get(k)) for k in gold if gold[k] != now.get(k)]
    return bad


def code_hash(*fns):
    h = hashlib.sha256()
    for f in fns:
        h.update(inspect.getsource(f).encode())
    h.update(repr([getattr(f, '__defaults__', None) for f in fns]).encode())
    return h.hexdigest()[:10]


def log_exp(path, name, params, metrics, fns):
    rec = dict(time=time.strftime('%Y-%m-%d %H:%M'), name=name, params=params, metrics=metrics,
               code=code_hash(*fns), python=platform.python_version(), numpy=np.__version__)
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    return rec


PACKAGE = [('minidrive/world.py', '第 0 步：小镇、车、人'), ('minidrive/geometry.py', '第 1 步：坐标变换'),
           ('minidrive/sensors/', '第 2—4 步：相机、激光雷达、毫米波、标定'), ('minidrive/perception/', '第 5—7、9 步：检测、占用栅格、跟踪'),
           ('minidrive/localization/', '第 8、10—12 步：滤波、融合定位、位姿图、地图匹配'), ('minidrive/prediction/', '第 13—14 步'),
           ('minidrive/planning/', '第 15—17 步：路线、行为、运动和速度规划'), ('minidrive/control/', '第 18 步'),
           ('minidrive/sim/', '第 19、21—23 步：场景、闭环、评测'), ('minidrive/runtime/', '第 20 步：消息总线、录包、CAN'),
           ('minidrive/learning/', '第 24—26 步：模仿学习、世界模型、语言接口'), ('tests/', '金标准测试和每个模块的单元测试')]


def demo():
    gold_path = outpath('golden.json')
    gold = golden_numbers()
    with open(gold_path, 'w', encoding='utf-8') as f:
        json.dump(gold, f, ensure_ascii=False, indent=1)
    print('一、金标准：把几样关键的数存进 %s' % os.path.relpath(gold_path))
    for k, v in gold.items():
        print('  %-40s %s' % (k, v))

    print('\n二、请 AI 改代码。三个改动，每个都附带一句它的说法；跑一遍金标准，看哪些数变了')
    changes = (('只改了变量名和注释，逻辑没动', None, None),
               ('“让跟车更顺”：把 IDM 的最小车距从 2 米改成 1 米', idm, (1.5, 1.0, 1.5, 2.0)),
               ('“让车开快一点”：弯道横向加速度上限从 2.5 提到 3.5', RefPath.__init__, (10.0, 3.5, 2.0)))
    for say, fn, new in changes:
        old = fn.__defaults__ if fn else None
        if fn:
            fn.__defaults__ = new
        bad = check_golden(gold, golden_numbers())
        if fn:
            fn.__defaults__ = old
        print('  AI：%s' % say)
        if not bad:
            print('      金标准全部通过')
        for k, g, n in bad:
            print('      变了：%s  %s → %s' % (k, g, n))
    print('  “顺一点”“快一点”都是真的；可前一个让急刹时的最小车距变小了，后一个让弯道跟得更差。')
    print('  综合分数甚至还涨了一点：只看一个总分，会把这样的改动放过去。金标准不说改动对不对，它逼你看见、并写下为什么')

    log = outpath('experiments.jsonl')
    if os.path.exists(log):
        os.remove(log)
    print('\n三、实验记录：每次实验一行，写进 %s' % os.path.relpath(log))
    S = test_set(100, seed=23)
    for slow in (7, 5, 7):
        m = float(evaluate('careful@%d' % slow, S)['s'].mean())
        r = log_exp(log, '路边降速', {'slow': slow, 'scenarios': 'test_set(100, seed=23)'}, {'pdms': round(m, 4)}, (policy_acc, _policy22, run_scenario, pdm_score))
        print('  %s  slow=%d  综合分数 %.4f  代码指纹 %s  Python %s  numpy %s' % (r['name'], slow, m, r['code'], r['python'], r['numpy']))
    fns = (policy_acc, _policy22, run_scenario, pdm_score, idm)
    h0 = code_hash(*fns)
    idm.__defaults__ = (1.5, 1.0, 1.5, 2.0)
    h1 = code_hash(*fns)
    idm.__defaults__ = (1.5, 2.0, 1.5, 2.0)
    print('  把 IDM 也算进指纹：原来 %s，有人改了 IDM 的默认值以后 %s。实验记录里一眼能看出“这两次不是同一份代码”' % (h0, h1))
    print('  同样的参数、同样的场景、同样的代码，两次 slow=7 的分数一模一样：这就是“可复现”')

    print('\n四、把主线拆成一个包（建议的目录，别一次让 AI 全拆：一次搬一个模块，搬完跑金标准）')
    for p, d in PACKAGE:
        print('  %-26s %s' % (p, d))
