# 第 24 步新写的代码
# ---------- 第 24 步 · 键盘和程序查询：一遍一遍地问“好了没有” ----------
KB = {'queue': [], 'script': [], 'ie': 0}


def kb_rd(p, off):
    if off == 0:                          # 数据端口：取走一个字
        return KB['queue'].pop(0) if KB['queue'] else 0
    return (1 if KB['queue'] else 0) | (KB['ie'] << 1)    # 状态端口：第 0 位“有字了”


def kb_wr(p, off, v):
    if off == 1:
        KB['ie'] = (v >> 1) & 1            # 控制：第 1 位“有字就举手”


def on_key(p):
    pass                                  # 第 25 步：在这里举手（中断请求）


def kb_tick(p):
    while KB['script'] and KB['script'][0][0] <= p['cycle']:
        t, ch = KB['script'].pop(0)
        KB['queue'].append(ord(ch))
        on_key(p)


def kb_reset():
    KB.update({'queue': [], 'script': [], 'ie': 0})


def type_keys(text, start, gap):
    KB['script'] = [(start + i * gap, ch) for i, ch in enumerate(text)]


attach(0xFF00, 0xFF01, '键盘', kb_rd, kb_wr)
TICKERS.append(kb_tick)
RESETS.append(kb_reset)
stage_wb_plain = stage_wb


def stage_wb(p):
    e = p['MEMWB']
    if e is not None:                     # 顺便数一数：每个地址的指令做完了几次
        hits = p.setdefault('pc_hits', {})
        hits[e['d']['pc']] = hits.get(e['d']['pc'], 0) + 1
    stage_wb_plain(p)


P_ECHO = '''
; 程序查询：一直问键盘“好了没有”，好了就把字搬到屏幕上；收到 . 就停
        SET r1, 0xFF00          ; 键盘：FF00 数据，FF01 状态
        SET r2, 0xF000          ; 屏幕上的光标
        LLI r5, '.'
poll:   LW r3, 1(r1)            ; 读状态
        LLI r4, 1
        AND r3, r3, r4
        BEQ poll                ; 还没有字：再问一遍
        LW r3, 0(r1)            ; 取走这个字
        CMP r3, r5
        BEQ done
        SW r3, 0(r2)
        ADDI r2, r2, 1
        B poll
done:   HALT
'''


def demo():
    prog = asm(P_ECHO)
    p = sys_new(prog)
    type_keys('HI, XIAOXIN.', 100, 300)
    while not p['halted'] and p['cycle'] < 100000:
        pipe_cycle(p)
    show_screen()
    lo, hi = prog['labels']['poll'], prog['labels']['poll'] + 3
    spin = sum(v for a, v in p['pc_hits'].items() if lo <= a <= hi)
    print(f'{pipe_stats(p)}')
    print(f'做完的 {p["retired"]} 条指令里，有 {spin} 条是在问“好了没有”（{spin / p["retired"]:.0%}）')
    print('408 的算法：主频 50 MHz，查询一次 100 拍，每秒查 1000 次 → 占', f'{100 * 1000 / 50e6:.1%}', '的时间')
