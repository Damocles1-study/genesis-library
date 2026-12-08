# 第 0 步（共 14 步）的完整代码：包含第 0—0 步
# 岛库：给方格岛造一个数据库。一章一步，只用 Python 自带的东西（3.9 起都能跑）。
# 第 0 步：先用最笨的办法存档——一个文本文件，一行一条——看看会出什么事。
import os, sys, re, random, itertools, functools, math, time
import unicodedata

random.seed(2026)
DATA = 'ku_data'                       # 运行时生成的文件都放在这个文件夹里
os.makedirs(DATA, exist_ok=True)

# 方格岛的地图（和《链与树》《翻译》是同一张）
ISLAND = [
    '~~~~~~~~~~~~~~~~',
    '~~....TT..::~~~~',
    '~...T.....:::~~~',
    '~..##..@...::~~~',
    '~..###......~~~~',
    '~~..~~~.....T.~~',
    '~~..~~~..T....~~',
    '~~~.......##..~~',
    '~~~~~::....~~~~~',
    '~~~~~~~~~~~~~~~~',
]

# 岛上的人和东西（全是虚构的）
PLAYERS = [  # 编号, 名字, 血量, 来岛上的日子
    (1, '小格', 20, '2026-01-03'),
    (2, '豆子', 18, '2026-01-05'),
    (3, '舅舅', 20, '2026-01-03'),
    (4, '阿木', 16, '2026-02-11'),
    (5, '米粒', 20, '2026-02-14'),
]
ITEMS = [    # 编号, 名字, 种类, 一组几个
    (1, '木头', '材料', 64), (2, '石头', '材料', 64), (3, '煤', '材料', 64),
    (4, '木棍', '材料', 64), (5, '火把', '方块', 64), (6, '木镐', '工具', 1),
    (7, '石镐', '工具', 1), (8, '苹果', '食物', 64), (9, '面包', '食物', 64),
    (10, '沙子', '材料', 64),
]
INV = [      # 谁, 什么, 几个
    (1, 1, 12), (1, 4, 6), (1, 6, 1), (1, 8, 3),
    (2, 1, 30), (2, 2, 9), (2, 3, 4),
    (3, 2, 40), (3, 3, 16), (3, 5, 8), (3, 7, 1),
    (4, 8, 5), (4, 10, 20),
    (5, 1, 2), (5, 9, 2),
]
RECIPES = [  # 做出什么, 要什么, 几个
    (4, 1, 1), (5, 4, 1), (5, 3, 1),
    (6, 1, 3), (6, 4, 2), (7, 2, 3), (7, 4, 2),
]
GAMES = [    # 编号, 谁, 第几天, 得分, 走了几步
    (1, 1, 1, 12, 40), (2, 2, 1, 7, 55), (3, 1, 2, 15, 38), (4, 3, 2, 21, 30),
    (5, 2, 3, 9, 61), (6, 4, 3, 5, 70), (7, 1, 4, 18, 35), (8, 3, 4, 19, 33),
    (9, 5, 5, 11, 44), (10, 2, 5, 14, 50), (11, 1, 6, 22, 31), (12, 4, 6, 8, 66),
]


def name_of(rows, k):
    return next(r[1] for r in rows if r[0] == k)


def flat_rows():
    """把“谁有什么”摊平成一行一条：名字、血量、物品、种类、数量（这就是文本存档的样子）"""
    out = []
    for p, i, q in INV:
        pl = next(r for r in PLAYERS if r[0] == p)
        it = next(r for r in ITEMS if r[0] == i)
        out.append([pl[1], str(pl[2]), it[1], it[2], str(q)])
    return out


def write_lines(path, rows):
    with open(path, 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(','.join(r) + '\n')


def read_lines(path):
    with open(path, encoding='utf-8') as f:
        return [line.rstrip('\n').split(',') for line in f if line.strip()]


def demo0():
    path = os.path.join(DATA, 'save.txt')
    write_lines(path, flat_rows())
    rows = read_lines(path)
    print('存档 save.txt 一共', len(rows), '行，前四行：')
    for r in rows[:4]:
        print('   ', ','.join(r))

    print('\n麻烦一：同一件事记了好几遍')
    n = sum(1 for r in rows if r[0] == '豆子')
    print('    “豆子”这个名字写了', n, '遍；他改名叫“小豆”，粗心的程序只改了前两行：')
    k = 0
    for r in rows:
        if r[0] == '豆子' and k < 2:
            r[0] = '小豆'; k += 1
    write_lines(path, rows)
    names = sorted({r[0] for r in read_lines(path)})
    print('    现在存档里的名字：', ' '.join(names), '←“豆子”和“小豆”到底是不是一个人？')

    print('\n麻烦二：找一样东西，要从头读到尾')
    seen = 0
    for r in read_lines(path):
        seen += 1
        if r[2] == '石镐':
            break
    print('    找“谁有石镐”，读了', seen, '行（东西越多读得越多：一万行就可能读一万行）')

    print('\n麻烦三：两个程序同时改，有一个白改了')
    a = read_lines(path)                 # 程序甲读进来
    b = read_lines(path)                 # 程序乙也读进来
    a.append(['小格', '20', '火把', '方块', '4'])      # 甲：小格做了 4 个火把
    b.append(['阿木', '16', '面包', '食物', '1'])      # 乙：阿木烤了 1 个面包
    write_lines(path, a)                 # 甲先写回去
    write_lines(path, b)                 # 乙后写回去，把甲的覆盖了
    final = read_lines(path)
    print('    甲加的火把还在吗？', any(r[2] == '火把' and r[0] == '小格' for r in final),
          '   乙加的面包还在吗？', any(r[2] == '面包' and r[0] == '阿木' for r in final))

    print('\n麻烦四：写到一半断电')
    text = ''.join(','.join(r) + '\n' for r in final)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text[:len(text) * 2 // 3])   # 只写进去三分之二，然后“断电”
    tail = open(path, encoding='utf-8').read().split('\n')
    print('    存档只剩', len([t for t in tail if t]), '行，最后一行是：“' + [t for t in tail if t][-1] + '”')

    print('\n数据库要做到的四件事：一件事只记一次；找东西不用从头读；一起改不打架；断电也不坏。')


def demo():
    demo0()

if __name__ == '__main__':
    demo()
