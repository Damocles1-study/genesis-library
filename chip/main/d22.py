# 第 22 步新写的代码
# ---------- 第 22 步 · 分支预测：先猜，猜错了再说 ----------
BP = {'mode': '2bit', 'size': 16, 'btb': {}}


def predict(p, pc):
    """查分支目标缓冲（BTB）：这个地址以前跳过吗？计数器说“会跳”，就先去取目标那条"""
    if BP['mode'] == 'none':
        return wrap(pc + 1)
    e = BP['btb'].get(pc % BP['size'])
    if e and e['tag'] == pc and e['ctr'] >= 2:
        return e['target']
    return wrap(pc + 1)


def bp_update(p, d, taken, target):
    """执行段知道了真相：更新计数器。两位计数器 0 1 2 3，2 和 3 猜“跳”；一位的只有 0 和 3"""
    if BP['mode'] == 'none':
        return
    k = d['pc'] % BP['size']
    e = BP['btb'].get(k)
    if e is None or e['tag'] != d['pc']:
        e = {'tag': d['pc'], 'target': target, 'ctr': 2 if taken else 1}
        BP['btb'][k] = e
        return
    if BP['mode'] == '1bit':
        e['ctr'] = 3 if taken else 0
    elif taken:
        e['ctr'] = min(3, e['ctr'] + 1)
    else:
        e['ctr'] = max(0, e['ctr'] - 1)
    if taken:
        e['target'] = target


def demo():
    print('程序  预测方法    分支和跳转  猜错  准确率  拍数   CPI')
    for name, src in PROGS:
        prog = asm(src)
        for mode in ('none', '1bit', '2bit'):
            BP['mode'], BP['btb'] = mode, {}
            p = pipe_run(prog)
            ok = compare(p, iss_run(new_cpu(prog)))
            label = {'none': '总猜不跳', '1bit': '一位', '2bit': '两位计数器'}[mode]
            print(f'{name}  {label:6}  {p["branches"]:8}  {p["mispredict"]:5}  {1 - p["mispredict"] / max(1, p["branches"]):6.1%}  {p["cycle"]:5}  {p["cycle"] / p["retired"]:.2f}' + ('' if ok else ' 不对！'))
    BP['mode'], BP['btb'] = '2bit', {}
