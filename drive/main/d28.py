# 第 28 步新写的代码
# ---------------- 作品集：一条命令生成图和说明 ----------------
def svg_bars(path, title, groups, series, values, unit='', w=560, h=300):
    """不用任何画图库，直接写一张分组柱状图的 SVG。values[i][j] 是第 i 组、第 j 个系列；None 画成“×”。"""
    cols = ['#9a3f14', '#2c5c82', '#b07a12', '#5b7f3a']
    vmax = max(v for row in values for v in row if v is not None) * 1.15
    x0, y0, pw, ph = 50, 40, w - 70, h - 90
    gw = pw / len(groups)
    bw = gw * 0.8 / len(series)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="sans-serif" font-size="12">' % (w, h),
           '<rect width="100%%" height="100%%" fill="#f3ebda"/><text x="%d" y="22" font-size="15" font-weight="bold">%s</text>' % (x0, title)]
    for k in range(5):
        v = vmax * k / 4
        y = y0 + ph - ph * k / 4
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#ccc"/><text x="%d" y="%.1f" text-anchor="end">%.2g</text>' % (x0, x0 + pw, y, y, x0 - 4, y + 4, v))
    for i, g in enumerate(groups):
        for j, sname in enumerate(series):
            v = values[i][j]
            x = x0 + i * gw + gw * 0.1 + j * bw
            if v is None:
                out.append('<text x="%.1f" y="%.1f" text-anchor="middle" fill="%s">×</text>' % (x + bw / 2, y0 + ph - 4, cols[j % 4]))
                continue
            bh = ph * v / vmax
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (x, y0 + ph - bh, bw - 2, bh, cols[j % 4]))
        out.append('<text x="%.1f" y="%d" text-anchor="middle">%s</text>' % (x0 + i * gw + gw / 2, y0 + ph + 18, g))
    for j, sname in enumerate(series):
        out.append('<rect x="%d" y="%d" width="10" height="10" fill="%s"/><text x="%d" y="%d">%s</text>' % (x0 + j * 130, h - 22, cols[j % 4], x0 + j * 130 + 14, h - 13, sname))
    out.append('<text x="%d" y="%d" text-anchor="end" fill="#555">%s</text></svg>' % (w - 10, h - 13, unit))
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))


def demo():
    d = outpath('portfolio')
    os.makedirs(d, exist_ok=True)
    lanes = build_town()
    a, b = node_lane(lanes, (0, 0), (1, 0)), node_lane(lanes, (2, 1), (2, 2))
    path, _ = route(lanes, a.id, b.id)
    pts = np.concatenate([lanes[i].pts for i in path])
    keep = np.concatenate([[True], np.hypot(*np.diff(pts, axis=0).T) > 1e-6])
    ref = RefPath(pts[keep], v_set=12.0)
    ctrls = (('纯追踪', 'pp'), ('Stanley', 'stanley'), ('MPC', 'mpc'), ('MPC+延迟补偿', 'mpc_d'))
    V = []
    for dl in (0.0, 0.2, 0.4):
        row = []
        for nm, c in ctrls:
            r = drive_ref(ref, c, delay=dl)
            row.append(r['rms'] if r['done'] else None)
        V.append(row)
    svg_bars(os.path.join(d, 'control_delay.svg'), '方向盘延迟和横向误差（× = 偏出车道）', ['延迟 0 秒', '0.2 秒', '0.4 秒'], [n for n, _ in ctrls], V, '横向误差均方根（米）')

    kinds = ('cutin', 'ghost', 'brake', 'static')
    V2 = [[sum(run_scenario(k, p, pol)['hit'] for p in GRIDS[k]) for pol in ('const', 'idm', 'careful')] for k in kinds]
    svg_bars(os.path.join(d, 'scenarios.svg'), '四类场景、40 组参数里撞了几次', [NAMES[k] for k in kinds], [PNAMES[p] for p in ('const', 'idm', 'careful')], V2, '撞车次数')

    data = []
    for sd in range(200):
        data += follow_world(noisy_idm(sd), seed=1000 + sd)[0]
    wm = WorldModel()
    wm.fit(data)
    test = [follow_world(noisy_idm(500 + sd), seed=5000 + sd)[0] for sd in range(30)]
    V3 = [[rollout_err(wm, test, H)] for H in (1, 5, 10, 20)]
    svg_bars(os.path.join(d, 'world_model.svg'), '世界模型想象得越远，错得越多', ['0.2 秒', '1 秒', '2 秒', '4 秒'], ['车距误差'], V3, '平均误差（米）')

    readme = ['# minidrive：一个只用 numpy 的迷你自动驾驶栈', '',
              '在一个合成的小镇里，从坐标变换、传感器仿真、检测、跟踪、定位、预测，一直做到规划、控制、闭环场景测试、模仿学习和世界模型。', '',
              '## 几个结果', '',
              '| 实验 | 结果 |', '|---|---|',
              '| 方向盘延迟 0.4 秒时的横向误差 | 不补偿的 MPC 偏出车道；把延迟写进模型以后均方根 %.2f 米 |' % V[2][3],
              '| 四类场景 40 组参数 | 匀速 %d 次、IDM %d 次、IDM + 小心 %d 次撞车 |' % tuple(sum(V2[i][j] for i in range(4)) for j in range(3)),
              '| 世界模型想象 4 秒 | 车距平均误差 %.1f 米（0.2 秒时 %.2f 米） |' % (V3[3][0], V3[0][0]), '',
              '![控制](control_delay.svg) ![场景](scenarios.svg) ![世界模型](world_model.svg)', '',
              '## 怎样复现', '', '```', 'python3 s28.py      # 只需要 Python 3.9+ 和 numpy', '```', '',
              '## 我发现的问题和局限', '',
              '- 采样规划的碰撞检查只看到每条候选自己的时长，会选中“冲向停着的车”的轨迹；已修复并加了测试。',
              '- 速度规划在 0.5 秒的格子上查冲突，会漏掉格子之间的冲突；让行要写成硬约束。',
              '- 所有数据都是合成的，场景是一维直路；结论只说明方法，不代表真车上的数。']
    with open(os.path.join(d, 'README.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(readme) + '\n')
    print('一、生成作品集，写在 %s：' % os.path.relpath(d))
    for fn in sorted(os.listdir(d)):
        print('  %-20s %6d 字节' % (fn, os.path.getsize(os.path.join(d, fn))))
    print('\n二、README.md 的开头：')
    for line in readme[:12]:
        print('  ' + line)
    print('\n三、图是程序画的、数是程序算的：改了代码，重跑一次，作品集跟着更新，不会出现“图上的数和代码对不上”')
