# 第 14 步新写的代码
# 第 14 步：列存储。同一列的值放在一起：只读要用的列，而且同一列的值很像，压缩得很小。
def rle(vals):
    """游程编码：连着一样的值记成（值, 几个）"""
    out = []
    for v in vals:
        if out and out[-1][0] == v:
            out[-1][1] += 1
        else:
            out.append([v, 1])
    return out


def bits_for(n):
    return max(1, (n).bit_length())


def dict_encode(vals):
    d = sorted(set(vals))
    pos = {v: i for i, v in enumerate(d)}
    return d, [pos[v] for v in vals]


def column_bytes(name, vals):
    """一列的几种存法各要多少字节"""
    raw = 8 * len(vals)
    lo, hi = min(vals), max(vals)
    packed = (bits_for(hi - lo) * len(vals) + 7) // 8 + 8           # 减去最小值后按位挤紧
    runs = rle(vals)
    r = len(runs) * (8 + 4)
    deltas = [vals[0]] + [b - a for a, b in zip(vals, vals[1:])]
    dr = len(rle(deltas)) * (8 + 4)
    d, codes = dict_encode(vals)
    de = len(d) * 8 + (bits_for(len(d) - 1) * len(vals) + 7) // 8
    best = min([('挤紧', packed), ('游程', r), ('差值再游程', dr), ('字典', de)], key=lambda x: x[1])
    return raw, packed, r, dr, de, best


class ColumnStore:
    """每 BLOCK 行一段；每段每列单独存，并记下这一段的最小值和最大值（区间图）"""
    BLOCK = 128

    def __init__(self, cols, rows):
        self.cols = cols
        self.data = {c: [r[i] for r in rows] for i, c in enumerate(cols)}
        self.n = len(rows)
        self.zone = {c: [(min(v[i:i + self.BLOCK]), max(v[i:i + self.BLOCK])) for i in range(0, self.n, self.BLOCK)]
                     for c, v in self.data.items()}

    def sum_where(self, want, col, lo, hi):
        """SELECT SUM(want) WHERE lo <= col <= hi：先看区间图跳过整段，只读用得到的段和列"""
        read, total = 0, 0
        for b, (mn, mx) in enumerate(self.zone[col]):
            if mx < lo or mn > hi:
                continue
            s = slice(b * self.BLOCK, (b + 1) * self.BLOCK)
            cv, wv = self.data[col][s], self.data[want][s]
            read += 2 * len(cv)
            total += sum(w for c, w in zip(cv, wv) if lo <= c <= hi)
        return total, read


def demo14():
    big = more_games(3000)
    cols = ['id', 'player', 'day', 'score', 'steps']
    row_bytes = sum(len(encode_row(r)) + 4 for r in big)
    print('3000 局按行存：%d 字节（%d 页）' % (row_bytes, len(pack_table(big))))
    print('\n按列存，每一列几种存法（字节）：')
    print('  %-7s %8s %8s %8s %10s %8s   最好的' % ('列', '原样', '挤紧', '游程', '差值再游程', '字典'))
    tot = 0
    for i, c in enumerate(cols):
        raw, packed, r, dr, de, best = column_bytes(c, [x[i] for x in big])
        tot += best[1]
        print('  %-7s %8d %8d %8d %10d %8d   %s %d' % (c, raw, packed, r, dr, de, best[0], best[1]))
    print('  每列挑最好的，加起来 %d 字节，是按行存的 %.0f 分之一' % (tot, row_bytes / tot))
    print('  ← id 一个比一个大 1，差值全是 1，游程编码只要一条；day 已经排好序，游程也很短；player 只有 5 种，3 位就够')
    cs = ColumnStore(cols, big)
    s, read = cs.sum_where('score', 'day', 20, 22)
    import sqlite3
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE g (id INT, player INT, day INT, score INT, steps INT)')
    con.executemany('INSERT INTO g VALUES (?,?,?,?,?)', big)
    ref = con.execute('SELECT SUM(score) FROM g WHERE day BETWEEN 20 AND 22').fetchone()[0]
    print('\nSELECT SUM(score) FROM games WHERE day BETWEEN 20 AND 22')
    print('  按行存：每一页都要读（每一行的五列一起读进来），%d 个值' % (3000 * 5))
    print('  按列存 + 区间图：只看 day 和 score 两列，跳过不可能的段，读了 %d 个值；结果 %d，SQLite 说 %d' % (read, s, ref))
    s2, read2 = cs.sum_where('score', 'score', 90, 100)
    print('  换成按得分筛（得分没有排序，每一段里都有高分）：区间图一段也跳不过，读了 %d 个值' % read2)


def demo():
    demo14()
