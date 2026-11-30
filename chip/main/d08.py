# 第 8 步新写的代码
# ---------- 第 8 步 · 寄存器堆：两个读口，一个写口 ----------
RF = {'r': [0] * 8, 'wa': 0, 'wd': 0, 'we': 0, 'reads': 0, 'writes': 0}


def rf_read(i):
    """读口：组合逻辑，选好号码马上就有。r0 永远读出 0"""
    RF['reads'] = RF['reads'] + 1
    if i == 0:
        return 0
    return RF['r'][i]


def rf_write(i, v):
    """写口：先把号码和数放在门口，等时钟沿"""
    RF['wa'], RF['wd'], RF['we'] = i, wrap(v), 1


def rf_tick():
    """时钟沿：门口的数这时才真的写进去；写 r0 的被丢掉"""
    if RF['we'] and RF['wa'] != 0:
        RF['r'][RF['wa']] = RF['wd']
        RF['writes'] = RF['writes'] + 1
    RF['we'] = 0


def decoder(sel):
    """译码器：n 根选择线变成 2^n 根，只有一根是 1"""
    outs = []
    for k in range(2 ** len(sel)):
        term = []
        for i in range(len(sel)):
            if (k >> i) & 1:
                term.append(sel[i])
            else:
                term.append(NOT(sel[i]))
        outs.append(NOT(NAND(*term)))
    return outs


def rf_read_gates(i):
    """用门搭的读口：16 个八选一，选择线就是寄存器号"""
    sel = wires(i, 3)
    regs = [wires(0)] + [wires(RF['r'][k]) for k in range(1, 8)]
    out = []
    for b in range(16):
        out.append(MUX(sel, [regs[k][b] for k in range(8)]))
    return out


def demo():
    en = decoder(wires(5, 3))
    print('写 r5：写使能 =', ''.join(str(x[0]) for x in reversed(en)), '（从 r7 到 r0）')
    print('拍  做什么                        读 r3')
    rf_write(3, 42)
    print(' 1  门口放好“r3 ← 42”，还没到时钟沿  ', rf_read(3))
    rf_tick()
    print(' 1  时钟沿过去了                      ', rf_read(3))
    rf_write(0, 99)
    rf_tick()
    print(' 2  往 r0 写 99，读 r0 还是          ', rf_read(0))
    COUNT['gates'] = 0
    v, t = value(rf_read_gates(3))
    print('门搭的读口读 r3 =', v, '，要等', t, '个门，一个读口用了', COUNT['gates'], '个与非门')
    print('一共存了 7 × 16 =', 7 * 16, '位（r0 不用存）')
