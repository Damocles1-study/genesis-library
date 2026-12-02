# 第 16 步新写的代码
# ---------- 第 16 步 · 栈帧和调用约定 ----------
# 要在小芯上运行，就得决定每个变量住在内存的哪一格。函数的变量住在“栈帧”里，用帧指针 r5（fp）加上一个偏移找到。
# 小芯的调用约定（本书自定）：
#   调用者：把参数从最后一个到第一个依次 PUSH，然后 CALL（返回地址自动放进 r7）；回来以后把参数弹掉，返回值在 r1。
#   被调用者：PUSH r7；PUSH r5；r5 = r6（新的帧指针）；r6 往下挪出放局部变量的地方。
#   帧里：fp+0 旧的 fp，fp+1 返回地址，fp+2 起是参数（第一个参数在 fp+2），fp-1、fp-2……是局部变量和临时变量。
#   结束：r6 = r5；POP r5；POP r7；RET。r1 到 r4 调用以后可能被改掉（调用者保存），r5、r6 由被调用者恢复。
class Frame:
    def __init__(self, f):
        self.f = f
        self.off = {}                 # 名字 → 相对 fp 的偏移
        for i, p in enumerate(f.params):
            self.off[p] = 2 + i
        size = 0
        for n in f.locals:
            if n in self.off:
                continue
            if n in f.arrays:
                size += f.arrays[n]
                self.off[n] = -size          # 数组占一整段，这里记的是它最低的那一格
            else:
                size += 1
                self.off[n] = -size
        self.size = size


def activation_tree(tp, fname, args, depth=0, out=None, limit=40):
    """画出一次调用里所有的“活动”（函数的每一次调用）：用三地址码解释器跑，记下谁调用了谁"""
    out = [] if out is None else out
    trace = []
    calls = []

    orig = tp.funs

    def call(name, a, d):
        if len(trace) < limit:
            trace.append('    ' + '  ' * d + '%s(%s)' % (name, ', '.join(map(str, a))))
        f = orig[name]
        env = dict(zip(f.params, a))
        labels = {ins.extra: k for k, ins in enumerate(f.code) if ins.op == 'label'}
        params, pc = [], 0
        val = lambda x: x if isinstance(x, int) else env[x]
        while True:
            ins = f.code[pc]
            pc += 1
            if ins.op == 'bin':
                env[ins.d] = int(eval_bin(ins.extra, val(ins.args[0]), val(ins.args[1])))
            elif ins.op == 'copy':
                env[ins.d] = val(ins.args[0])
            elif ins.op == 'if':
                if eval_bin(ins.extra[0], val(ins.args[0]), val(ins.args[1])):
                    pc = labels[ins.extra[1]]
            elif ins.op == 'goto':
                pc = labels[ins.extra]
            elif ins.op == 'param':
                params.append(val(ins.args[0]))
            elif ins.op == 'call':
                n = ins.extra[1]
                aa, params = params[len(params) - n:], params[:len(params) - n]
                r = call(ins.extra[0], aa, d + 1)
                if ins.d:
                    env[ins.d] = r
            elif ins.op == 'ret':
                return val(ins.args[0]) if ins.args else None
    r = call(fname, args, 0)
    return r, trace


CALLCONV_DEMO = '''
; 调用 fib(n - 1)，假设 n - 1 已经算好放在 t1 里
        LW   r1, -1(r5)     ; r1 = t1
        PUSH r1             ; 参数压栈
        CALL f_fib          ; 跳过去，返回地址放进 r7
        ADDI r6, r6, 1      ; 回来以后弹掉参数
        SW   r1, -2(r5)     ; 返回值在 r1，存进 t2
; fib 的开头和结尾
f_fib:  PUSH r7             ; 存返回地址
        PUSH r5             ; 存调用者的帧指针
        MOV  r5, r6         ; 新的帧指针
        ADDI r6, r6, -5     ; 挪出 5 格放临时变量
        ...
f_fib.ret:
        MOV  r6, r5
        POP  r5
        POP  r7
        RET
'''


def frame_layout(f):
    fr = Frame(f)
    rows = [(1, '（返回地址 r7）'), (0, '（调用者的 fp）')]
    for n, o in fr.off.items():
        kind = '参数' if n in f.params else ('数组，%d 格从这里往上' % f.arrays[n]) if n in f.arrays else '临时变量' if re.match(r'^t\d+$', n) else '局部变量'
        rows.append((o, '%-6s %s' % (n, kind)))
    rows.sort(key=lambda r: -r[0])
    return fr, ['      fp%+3d  %s' % r for r in rows]


def demo():
    tp = tac(SAMPLE)
    for name in ('fib', 'main'):
        fr, rows = frame_layout(tp.funs[name])
        print('函数 %s 的栈帧（共 %d 格局部变量和临时变量）：' % (name, fr.size))
        print('\n'.join(rows))
    tp2 = tac('fn f(x: int, y: int) -> int {\n    var a: [int; 4];\n    var s = x + y;\n    a[0] = s;\n    return a[0] * 2;\n}\nfn main() { print(f(3, 4)); }')
    fr, rows = frame_layout(tp2.funs['f'])
    print('一个有局部数组的函数 f(x, y)：')
    print('\n'.join(rows))
    r, trace = activation_tree(tac(SAMPLE), 'fib', [4])
    print('fib(4) = %d 的活动树（每一行是一次调用，缩进是谁调用了谁）：' % r)
    print('\n'.join(trace))
    print('调用约定的样子：', CALLCONV_DEMO)
