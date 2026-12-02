# 第 3 步新写的代码
# ---------- 第 3 步 · 文法和推导 ----------
# 记号切好了，下一步是看出“句子”的结构。规矩写成文法：E -> E + T 读作“一个 E 可以是 E 加 T”。
def grammar(text):
    """把多行的文法读成字典：左边 → [右边的符号元组, …]。第一行的左边是开始符号；ε 写成空"""
    g, start = {}, None
    for line in text.strip().split('\n'):
        if not line.strip():
            continue
        left, right = line.split('->')
        left = left.strip()
        start = start or left
        for alt_ in right.split('|'):
            g.setdefault(left, []).append(tuple(x for x in alt_.split() if x != 'ε'))
    return {'start': start, 'rules': g}


def nonterms(G):
    return set(G['rules'])


def terms(G):
    return {s for alts in G['rules'].values() for r in alts for s in r if s not in G['rules']}


EXPR_AMBIG = grammar('''
E -> E + E | E * E | ( E ) | n
''')
EXPR = grammar('''
E -> E + T | T
T -> T * F | F
F -> ( E ) | n
''')


def count_trees(G, toks):
    """数一数：这串记号按文法有几棵不同的语法树（文法里不能有 ε，也不能有 A -> B -> A 这样的圈）"""
    toks = tuple(toks)
    memo = {}

    def cnt(sym, i, j):
        if sym not in G['rules']:
            return 1 if j == i + 1 and toks[i] == sym else 0
        key = (sym, i, j)
        if key not in memo:
            memo[key] = 0
            memo[key] = sum(seq(r, i, j) for r in G['rules'][sym])
        return memo[key]

    def seq(r, i, j):
        if not r:
            return int(i == j)
        if len(r) == 1:
            return cnt(r[0], i, j)
        if j - i < len(r):
            return 0
        return sum(cnt(r[0], i, k) * seq(r[1:], k, j) for k in range(i + 1, j - len(r) + 2))

    return cnt(G['start'], 0, len(toks))


def one_tree(G, toks):
    """找出一棵语法树：(符号, [孩子]) 或者 记号"""
    toks = tuple(toks)

    def tree(sym, i, j):
        if sym not in G['rules']:
            return sym if j == i + 1 and toks[i] == sym else None
        for r in G['rules'][sym]:
            kids = seq(r, i, j)
            if kids is not None:
                return (sym, kids)
        return None

    def seq(r, i, j):
        if len(r) == 1:
            t = tree(r[0], i, j)
            return [t] if t is not None else None
        for k in range(i + 1, j - len(r) + 2):
            a = tree(r[0], i, k)
            if a is not None:
                b = seq(r[1:], k, j)
                if b is not None:
                    return [a] + b
        return None

    return tree(G['start'], 0, len(toks))


def leftmost(t):
    """从语法树读出最左推导：每一步替换最左边那个非终结符"""
    form, steps = [t], []
    while True:
        steps.append(' '.join(x if isinstance(x, str) else x[0] for x in form))
        k = next((i for i, x in enumerate(form) if not isinstance(x, str)), None)
        if k is None:
            return steps
        form = form[:k] + form[k][1] + form[k + 1:]


def show_tree(t, pre=''):
    if isinstance(t, str):
        return [pre + t]
    lines = [pre + t[0]]
    for k in t[1]:
        lines += show_tree(k, pre + '  ')
    return lines


def generate(G, sym=None, depth=0, rnd=random):
    """按文法随手造一个句子：越深越偏向短的产生式，免得停不下来"""
    sym = sym or G['start']
    if sym not in G['rules']:
        return [sym]
    alts = G['rules'][sym]
    r = min(alts, key=lambda r: sum(s in G['rules'] for s in r)) if depth > 6 else rnd.choice(alts)
    return [w for s in r for w in generate(G, s, depth + 1, rnd)]


def demo():
    toks = '1 + 2 * 3'.split()
    sym = ['n' if t.isdigit() else t for t in toks]
    print('句子 1 + 2 * 3（数都看作 n）：')
    print('  二义的文法 E -> E + E | E * E | ( E ) | n：%d 棵语法树' % count_trees(EXPR_AMBIG, sym))
    print('  分层的文法（E、T、F 三层）：%d 棵' % count_trees(EXPR, sym))
    for k in range(1, 7):
        s = ' + '.join(['n'] * (k + 1)).split()
        print('  %d 个加号连在一起：二义文法 %d 棵，分层文法 %d 棵' % (k, count_trees(EXPR_AMBIG, s), count_trees(EXPR, s)))
    t = one_tree(EXPR, sym)
    print('分层文法的语法树：')
    print('\n'.join(show_tree(t, '    ')))
    print('最左推导：')
    print('    ' + '\n => '.join(leftmost(t)))
    rnd = random.Random(7)
    print('按文法随手造几个句子：')
    for _ in range(4):
        print('   ', ' '.join(generate(EXPR, rnd=rnd)))
