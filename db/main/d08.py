# 第 8 步新写的代码
# 第 8 步：页。数据库不是一行一行地读写磁盘，而是一页一页地读写。
# 这里一页 512 字节（真实的数据库常用 4 KB、8 KB 或 16 KB；页小一点，例子里才看得清）。
import struct
from bisect import bisect_left, bisect_right
PAGE = 512
HDR = 8          # 页头：类型 1 字节、留空 1 字节、槽数 2 字节、空闲区开头 2 字节、空闲区结尾 2 字节


def encode_row(row):
    """一行变成一串字节：先写列数，每一列先写一个类型标记"""
    out = bytearray(struct.pack('<H', len(row)))
    for v in row:
        if v is None:
            out += b'N'
        elif isinstance(v, int):
            out += b'I' + struct.pack('<q', v)
        elif isinstance(v, float):
            out += b'R' + struct.pack('<d', v)
        else:
            b = str(v).encode('utf-8')
            out += b'T' + struct.pack('<H', len(b)) + b
    return bytes(out)


def decode_row(b):
    n = struct.unpack_from('<H', b, 0)[0]
    i, row = 2, []
    for _ in range(n):
        t = b[i:i + 1]
        i += 1
        if t == b'N':
            row.append(None)
        elif t == b'I':
            row.append(struct.unpack_from('<q', b, i)[0]); i += 8
        elif t == b'R':
            row.append(struct.unpack_from('<d', b, i)[0]); i += 8
        else:
            m = struct.unpack_from('<H', b, i)[0]
            row.append(bytes(b[i + 2:i + 2 + m]).decode('utf-8')); i += 2 + m
    return tuple(row)


class Page:
    """带槽的页：页头后面是槽目录（从前往后长），记录从页尾往前放，中间是空闲区"""
    def __init__(self, data=None, kind=1):
        if data is None:
            self.b = bytearray(PAGE)
            struct.pack_into('<BBHHH', self.b, 0, kind, 0, 0, HDR, PAGE)
        else:
            self.b = bytearray(data)

    def hdr(self):
        return struct.unpack_from('<BBHHH', self.b, 0)

    def set_hdr(self, n, fs, fe):
        struct.pack_into('<HHH', self.b, 2, n, fs, fe)

    @property
    def nslots(self):
        return self.hdr()[2]

    def free(self):
        _, _, n, fs, fe = self.hdr()
        return fe - fs

    def slot(self, i):
        return struct.unpack_from('<HH', self.b, HDR + 4 * i)

    def insert(self, rec):
        """放进一条记录，返回槽号；放不下返回 None。删掉的行留下的空槽可以再用"""
        _, _, n, fs, fe = self.hdr()
        reuse = next((i for i in range(n) if self.slot(i)[1] == 0), None)
        need = len(rec) + (0 if reuse is not None else 4)
        if fe - fs < need:
            if self.holes() + fe - fs >= need:      # 空洞加起来够，就先挤一挤
                self.compact()
                return self.insert(rec)
            return None
        fe -= len(rec)
        self.b[fe:fe + len(rec)] = rec
        i = reuse if reuse is not None else n
        struct.pack_into('<HH', self.b, HDR + 4 * i, fe, len(rec))
        if reuse is None:
            n += 1
            fs += 4
        self.set_hdr(n, fs, fe)
        return i

    def get(self, i):
        if i >= self.nslots:
            return None
        off, ln = self.slot(i)
        return None if ln == 0 else bytes(self.b[off:off + ln])

    def delete(self, i):
        """删除只是把槽清零，记录占的地方变成“空洞”，等挤一挤的时候才收回"""
        off, ln = self.slot(i)
        struct.pack_into('<HH', self.b, HDR + 4 * i, 0, 0)
        return ln

    def holes(self):
        _, _, n, fs, fe = self.hdr()
        used = sum(self.slot(i)[1] for i in range(n))
        return PAGE - fe - used

    def compact(self):
        """把记录挤到页尾，空洞并进空闲区；槽号不变，外面记着的（页号, 槽号）照样有效"""
        _, _, n, fs, _ = self.hdr()
        recs = [(i, self.get(i)) for i in range(n)]
        fe = PAGE
        for i, r in recs:
            if r is None:
                continue
            fe -= len(r)
            self.b[fe:fe + len(r)] = r
            struct.pack_into('<HH', self.b, HDR + 4 * i, fe, len(r))
        self.b[fs:fe] = bytes(fe - fs)
        self.set_hdr(n, fs, fe)

    def rows(self):
        out = []
        for i in range(self.nslots):
            r = self.get(i)
            if r is not None:
                out.append((i, decode_row(r)))
        return out


class Pager:
    """管一个文件：第 n 页放在第 n × PAGE 个字节处。记下读了几页、写了几页"""
    def __init__(self, path, fresh=False):
        self.path = path
        if fresh and os.path.exists(path):
            os.remove(path)
        self.f = open(path, 'r+b' if os.path.exists(path) else 'w+b')
        self.reads = self.writes = 0

    def npages(self):
        self.f.seek(0, 2)
        return self.f.tell() // PAGE

    def read(self, n):
        self.reads += 1
        self.f.seek(n * PAGE)
        return self.f.read(PAGE)

    def write(self, n, data):
        assert len(data) == PAGE
        self.writes += 1
        self.f.seek(n * PAGE)
        self.f.write(data)

    def allocate(self):
        n = self.npages()
        self.write(n, bytes(Page().b))
        return n

    def close(self):
        self.f.flush()
        self.f.close()


def hexdump(b, start=0, n=PAGE, mark=()):
    """像 xxd 那样每行 16 个字节"""
    lines = []
    for o in range(start, start + n, 16):
        chunk = b[o:o + 16]
        h = ' '.join('%02x' % x for x in chunk)
        lines.append('    %04x  %-47s' % (o, h))
    return '\n'.join(lines)


def more_games(n, seed=8):
    """一张大一点的战绩表：n 局，按天排好（第 1 天到第 60 天），给后面几步用"""
    rnd = random.Random(seed)
    rows = []
    for i in range(n):
        day = 1 + i * 60 // n
        player = rnd.choice([1, 1, 2, 2, 3, 3, 4, 5])
        rows.append((i + 1, player, day, rnd.randint(0, 100), rnd.randint(20, 200)))
    return rows


def pack_table(rows):
    """把一串行塞进页里：一页放满了就开新的一页"""
    pages = [Page()]
    for r in rows:
        if pages[-1].insert(encode_row(r)) is None:
            pages.append(Page())
            assert pages[-1].insert(encode_row(r)) is not None
    return pages


def demo8():
    rec = encode_row(PLAYERS[1])
    print('一行变成字节：', PLAYERS[1], '→', len(rec), '个字节')
    print('   ', ' '.join('%02x' % x for x in rec))
    print('   ', decode_row(rec), '← 读回来一模一样')
    p = Page()
    for r in PLAYERS:
        p.insert(encode_row(r))
    _, _, n, fs, fe = p.hdr()
    print('\nplayers 五行放进一页：%d 个槽，空闲区从第 %d 字节到第 %d 字节，还剩 %d 字节' % (n, fs, fe, fe - fs))
    print('  页头和槽目录（前 32 字节）：')
    print(hexdump(p.b, 0, 32))
    print('  页尾（最后放进去的记录在前面）：')
    print(hexdump(p.b, PAGE - 64, 64))
    print('  槽目录：', [p.slot(i) for i in range(n)], '← (记录从第几字节开始, 多长)')
    p.delete(3)
    print('\n删掉 4 号阿木（槽 3）：槽清零，记录还在原地，变成 %d 字节的空洞；空闲区还是 %d 字节' % (p.holes(), p.free()))
    p.compact()
    print('挤一挤以后：空洞没了，空闲区 %d 字节；其余几行的槽号不变：' % p.free(), [r[1][1] for r in p.rows()])
    print('再放一行，用的是空出来的槽：', p.insert(encode_row((6, '小满', 20, '2026-03-01'))))

    path = os.path.join(DATA, 'island.db')
    pg = Pager(path, fresh=True)
    where = {}
    for name, rows in [('players', PLAYERS), ('items', ITEMS), ('inv', INV), ('recipes', RECIPES),
                       ('games', GAMES), ('tiles', tiles_rows()), ('games3000', more_games(3000))]:
        pages = pack_table(rows)
        first = pg.npages()
        for pp in pages:
            pg.write(pg.npages(), bytes(pp.b))
        where[name] = (first, len(pages), len(rows))
    pg.close()
    print('\n写进 %s：%d 页，共 %d 字节' % (path, sum(v[1] for v in where.values()), os.path.getsize(path)))
    for name, (first, k, nr) in where.items():
        print('  %-10s 第 %3d 页起，%3d 页，%4d 行，平均一页 %.1f 行' % (name, first, k, nr, nr / k))
    pg = Pager(path)
    first, k, _ = where['players']
    back = Page(pg.read(first)).rows()
    print('关掉文件再打开，读第 %d 页：' % first, [r[1][1] for r in back], '← 断电重启也还在')
    first, k, nr = where['games3000']
    pg.reads = 0
    total = sum(r[3] for i in range(first, first + k) for _, r in Page(pg.read(i)).rows())
    print('把 3000 局的得分加起来：读了 %d 页，总分 %d（和 Python 直接加的 %d 一样）' % (pg.reads, total, sum(r[3] for r in more_games(3000))))
    print('只想改一局的得分，也要读一整页、写一整页：磁盘不会只写 8 个字节。')
    pg.close()


def demo():
    demo8()
