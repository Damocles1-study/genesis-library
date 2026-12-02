#!/usr/bin/env python3
"""把主线编译器（第 20 步）的真实输出导出成 js/03data.js，给第三部的装置用。
用法：python3 _build/lang/main/export3.py（先跑 make.py 生成 lang/main/s20.py）"""
import os, json, re, difflib
HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, '..', '..', '..', 'lang', 'main', 's20.py')
g = {'__name__': 'export'}
exec(compile(open(S, encoding='utf-8').read(), S, 'exec'), g)

FIB3 = '''fn fib(n: int) -> int {
    if n < 2 { return n; }
    return fib(n - 1) + fib(n - 2);
}
fn main() { print(fib(3)); }
'''
progs = {'SAMPLE': g['SAMPLE'], 'PRIMES': g['PRIMES'], 'IFWHILE': g['IFWHILE'], 'MISC17': g['MISC17'], 'FIB3': FIB3}
out = {'progs': {}}
for name, src in progs.items():
    tp = g['tac'](src)
    text, prog = g['compile_dao'](src)
    o, steps, size = g['run_dao'](src)
    t19, stat, n = g['compile_opt19'](src)
    o2, s2, z2 = g['run_text'](t19)
    out['progs'][name] = {
        'src': src.rstrip('\n'),
        'tac': {f: [str(i) for i in tp.funs[f].code] for f in tp.order},
        'asm': text,
        'out': o, 'steps': steps, 'size': size,
        'steps19': s2, 'size19': z2,
        'frames': {f: sorted(g['Frame'](tp.funs[f]).off.items(), key=lambda x: -x[1]) for f in tp.order},
        'fsize': {f: g['Frame'](tp.funs[f]).size for f in tp.order},
    }

# 第十九章：IFWHILE 的 main 切块
tp = g['tac'](g['IFWHILE'])
bs = g['blocks'](tp.funs['main'])
out['cfg'] = [{'k': b.k, 'label': b.label, 'code': [str(i) for i in b.code if i.op != 'label'], 'succ': [s.k for s in b.succ]} for b in bs]
out['cfgCode'] = [str(i) for i in tp.funs['main'].code]

# 第十九章：fib 的窥孔优化前后
tp = g['tac'](g['SAMPLE'])
for f in tp.funs.values():
    g['local_opt'](f, tp)
before = g['strip_comments'](g['CodeGen'](tp).program())
after, n = g['peephole'](g['CodeGen'](tp).program())
after = after.split('\n')
a0 = before.index('f_fib:')
b0 = before.index('f_fib.ret:') + 5
seg = before[a0:b0]
a1 = after.index('f_fib:')
b1 = after.index('f_fib.ret:') + 5
seg2 = after[a1:b1]
diff = []
for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=seg, b=seg2, autojunk=False).get_opcodes():
    if tag == 'equal':
        diff += [[0, x] for x in seg[i1:i2]]
    else:
        diff += [[-1, x] for x in seg[i1:i2]] + [[1, x] for x in seg2[j1:j2]]
out['peep'] = diff

# 第二十章：FLOW20 的函数 f
tp = g['tac'](g['FLOW20'])
f = tp.funs['f']
bs = g['blocks'](f)
vs = g['scalar_vars'](f, tp)
blk = []
for b in bs:
    rows = []
    for i in b.code:
        if i.op == 'label':
            continue
        d, u = g['defs_uses'](i, vs)
        e = [i.extra] + [str(x) for x in i.args] if i.op == 'bin' else None
        rows.append({'s': str(i), 'd': sorted(d), 'u': sorted(u), 'e': e})
    blk.append({'k': b.k, 'label': b.label, 'ins': rows, 'succ': [s.k for s in b.succ], 'pred': [p.k for p in b.pred]})
out['flow'] = {'src': g['FLOW20'].rstrip('\n'), 'blocks': blk, 'params': f.params}

# 第十八章：四种回收办法
gcs = []
for G in (g['RefCount'], g['MarkSweep'], g['Copying'], g['Generational']):
    gc = G(2000)
    made, state = g['mutator'](gc)
    pauses = [p for p in gc.pauses if p] or [0]
    gcs.append({'name': G.name, 'made': made, 'state': state, 'work': gc.work, 'pause': max(pauses),
                'left': len(gc.live) if G is g['RefCount'] else 0,
                'gcs': getattr(gc, 'gcs', 0), 'minor': getattr(gc, 'minor', 0), 'major': getattr(gc, 'major', 0)})
out['gc'] = gcs

js = '/* 由 _build/lang/main/export3.py 从主线第 20 步的真实输出生成，别手改 */\nconst LANG3 = ' + json.dumps(out, ensure_ascii=False) + ';\n'
p = os.path.join(HERE, '..', 'js', '03data.js')
open(p, 'w', encoding='utf-8').write(js)
print('ok', p, len(js) // 1024, 'KB')
