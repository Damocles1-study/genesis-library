#!/usr/bin/env python3
"""把主线编译器（第 27 步）的真实输出导出成 js/04data.js，给第四部的装置用。
用法：python3 _build/lang/main/export4.py（先跑 make.py 生成 lang/main/s27.py）"""
import os, json, re
HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, '..', '..', '..', 'lang', 'main', 's27.py')
g = {'__name__': 'export'}
exec(compile(open(S, encoding='utf-8').read(), S, 'exec'), g)
out = {}

# 编译的几个级别：指令条数和拍数
bench = {}
for name in ('SAMPLE', 'PRIMES', 'IFWHILE', 'LOOP21', 'FLOW20'):
    src = g[name]
    row = {}
    t17 = g['compile_dao'](src)[0]
    t19 = g['compile_opt19'](src)[0]
    t21 = g['compile_opt21'](src)[0]
    t23 = g['compile_opt23'](src)[0]
    t24 = g['schedule'](t23)[0]
    for k, t in (('17', t17), ('19', t19), ('21', t21), ('23', t23), ('24', t24)):
        o, m = g['run_timed'](t)
        row[k] = {'steps': m.steps, 'cycles': m.cycles, 'stalls': m.stalls, 'flush': m.flush, 'size': len(g['assemble'](t)['mem'])}
    bench[name] = row
out['bench'] = bench

# 第二十一章：LOOP21 的 fill 优化前后
tp = g['tac'](g['LOOP21'])
before = [str(i) for i in tp.funs['fill'].code]
stat = g['optimize'](tp)
after = [str(i) for i in tp.funs['fill'].code]
out['opt'] = {'before': before, 'after': after, 'stat': dict(stat)}

# 第二十二章：FLOW20 的 f 的支配、边界和 SSA；IFWHILE 的支配树
tp = g['tac'](g['FLOW20'])
f = tp.funs['f']
ssa_before = [str(i) for i in f.code]
g['to_ssa'](f, tp)
out['ssa'] = {'before': ssa_before, 'after': [str(i) for i in f.code]}
tp = g['tac'](g['IFWHILE'])
bs = g['blocks'](tp.funs['main'])
idom, rpo = g['idoms'](bs)
df = g['frontiers'](bs, idom)
out['dom'] = {'blocks': [{'k': b.k, 'label': b.label, 'code': [str(i) for i in b.code if i.op != 'label'], 'succ': [s.k for s in b.succ]} for b in bs],
              'idom': {str(k): v for k, v in idom.items()}, 'df': {str(k): sorted(v) for k, v in df.items()}}

# 第二十三章：冲突图
graphs = {}
for prog, fn in (('SAMPLE', 'fib'), ('LOOP21', 'fill'), ('LOOP21', 'main')):
    tp = g['tac'](g[prog])
    g['optimize'](tp)
    ff = tp.funs[fn]
    gr, after, bs = g['interference'](ff, tp)
    reg, spilled, pre, gr2, after2, bs2 = g['allocate'](ff, tp)
    cost = g['spill_cost'](ff, bs)
    graphs[prog + '.' + fn] = {'nodes': sorted(gr), 'edges': sorted({tuple(sorted((a, b))) for a in gr for b in gr[a]}),
                               'reg': reg, 'spilled': spilled, 'pre': pre, 'cost': {v: cost[v] for v in gr},
                               'linear': len(g['linear_scan'](ff, tp))}
out['graphs'] = graphs
t17 = g['strip_comments'](g['compile_dao'](g['SAMPLE'])[0])
t23 = g['strip_comments'](g['compile_opt23'](g['SAMPLE'])[0])
seg = lambda L: L[L.index('f_fib:'):L.index('f_fib.ret:') + 5]
out['fibasm'] = {'before': seg(t17), 'after': seg(t23)}

# 第二十四章：fill 的内层循环重排前后
t23 = g['strip_comments'](g['compile_opt23'](g['LOOP21'])[0])
a = t23.index('f_fill.L3:')
b = next(i for i in range(a + 1, len(t23)) if t23[i].strip().startswith('B ') or t23[i].strip().startswith('B\t'))
inner = t23[a:b + 1]
inner2 = g['schedule']('\n'.join(inner))[0].split('\n')
out['sched'] = {'before': inner, 'after': inner2}

# 第二十五章：fib 的即时编译源代码
init, funs = g['bc_compile'](g['SAMPLE'])
out['jit'] = g['jit_source'](funs['fib'])
out['fibbc'] = g['dis'](funs['fib'])

# 第二十六章：岛语写的词法分析器、坏编译器
lex_text = g['compile_full'](g['DAO_LEXER'])
o, m = g['run_with_memory'](lex_text, g['SAMPLE'])
good = g['CodeGen'](g['tac'](g['LOGIN'])).program()
bad = g['CodeGen'](g['evil'](g['tac'](g['LOGIN']))).program()
tg, tb = g['tac'](g['LOGIN']), g['evil'](g['tac'](g['LOGIN']))
out['boot'] = {'lexer': g['DAO_LEXER'].rstrip('\n'), 'lexasm': lex_text, 'lexsize': len(g['assemble'](lex_text)['mem']), 'counts': [int(x) for x in o.split()], 'steps': m.steps,
               'login': g['LOGIN'].rstrip('\n'), 'good': g['run_text'](good)[0], 'bad': g['run_text'](bad)[0],
               'tacgood': [str(i) for i in tg.funs['check'].code], 'tacbad': [str(i) for i in tb.funs['check'].code]}

# 第二十七章：方格岛
full = g['compile_full'](g['ISLAND_DAO'])
out['island'] = {'src': g['ISLAND_DAO'].rstrip('\n'), 'asm': full, 'map': g['ISLAND'], 'size': len(g['assemble'](full)['mem']),
                 'naive': len(g['assemble'](g['compile_dao'](g['ISLAND_DAO'])[0])['mem'])}

js = '/* 由 _build/lang/main/export4.py 从主线第 27 步的真实输出生成，别手改 */\nconst LANG4 = ' + json.dumps(out, ensure_ascii=False) + ';\n'
p = os.path.join(HERE, '..', 'js', '04data.js')
open(p, 'w', encoding='utf-8').write(js)
print('ok', p, len(js) // 1024, 'KB')
print(json.dumps(bench, ensure_ascii=False))
