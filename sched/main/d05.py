# 第 5 步新写的代码
# ---------- 第 5 步 · 时钟中断 ----------
# 定时器每隔 TIMER 拍举一次手。内核接住以后数一数：这个进程用满一个时间片了吗？用满了，就请它下去排队。
TIMER = 10                                      # 定时器多少拍响一次
QUANTUM = 50                                    # 时间片：最多连续跑多少拍
IRQ_COST = 2                                    # 内核处理一次时钟中断花几拍
K.update(irqs=0)


def need_resched(t):
    """用满时间片、而且有人在等：该换人了"""
    return K['slice'] >= QUANTUM and len(K['ready']) > 0


def after_tick():
    t = K['cur']
    if CLK['now'] >= K.get('tnext', 0):         # 定时器响了：硬件打断用户程序，跳进内核
        K['tnext'] = CLK['now'] - CLK['now'] % TIMER + TIMER
        K['irqs'] += 1
        charge(IRQ_COST)
        if t is not None and t['state'] == 'running' and need_resched(t):
            deschedule(t, 'ready')              # 抢占：不管它愿不愿意


def demo():
    reset()
    spawn('G', p_greedy('G', 3000))
    spawn('A', p_greedy('A', 400))
    spawn('B', p_greedy('B', 400))
    run()
    print('有了时钟中断，不让人的 G 也得让：', console())
    print('时间线（每格 50 拍）：', gantt(50))
    print(f'时钟中断 {K["irqs"]} 次，上下文切换 {K["switches"]} 次')
    print('时间片太小，切换就太多：（每次切换 10 拍）')
    print('  时间片   切换次数   切换占的时间   A 完成的时刻')
    global QUANTUM
    for q in (10, 50, 200, 2000):
        QUANTUM = q
        reset()
        spawn('G', p_greedy('G', 3000))
        a = spawn('A', p_greedy('A', 400))
        run()
        busy = CLK['now']
        print(f'  {q:>5}   {K["switches"]:>7}     {K["switches"] * SWITCH_COST / busy:>7.1%}       {a["end"]:>6}')
    QUANTUM = 50
