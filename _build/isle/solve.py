#!/usr/bin/env python3
"""《小岛工坊》的关卡求解器：用广度优先找出每一关最少几回合能赢。

规则和 isle.py 第 13 天以后的程序一样（这里重写一遍，make.py 会把找到的走法
放回真的游戏程序里按一遍，确认两边一致）。

按键：U D L R 方向；S 空格（挖树、挖木块）；B 放木块；P 倒水（W 键）。
转身不算回合；其余每做成一件事算一回合，每两回合团团走一步。
"""
from collections import deque

DIRS = {'U': (0, -1), 'D': (0, 1), 'L': (-1, 0), 'R': (1, 0)}
WALK = '.:'
SPLASH = 6                                  # 一桶水最多弄湿 6 格草地
NEXT = [(1, 0), (-1, 0), (0, 1), (0, -1)]   # 和游戏里的顺序一样：右 左 下 上


def parse(level):
    rows = [list(r) for r in level['map']]
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c == 'P':
                p = (x, y); row[x] = '.'
            if c == 'M':
                m = (x, y); row[x] = '.'
    return rows, p, m


def sign(n):
    return (n > 0) - (n < 0)


class Sim:
    """一局游戏的全部状态，可以复制"""
    __slots__ = ('g', 'W', 'H', 'px', 'py', 'fx', 'fy', 'mx', 'my', 'wood', 'bucket', 'turns', 'caught', 'won', 'kind')

    @staticmethod
    def new(level):
        rows, p, m = parse(level)
        s = Sim()
        s.g = [''.join(r) for r in rows]
        s.H = len(rows); s.W = len(rows[0])
        s.px, s.py = p; s.mx, s.my = m; s.fx, s.fy = 1, 0
        s.wood = 0; s.bucket = level.get('buckets', 0); s.turns = 0; s.caught = False; s.won = False
        s.kind = level['kind']
        return s

    def copy(self):
        s = Sim()
        for k in Sim.__slots__:
            setattr(s, k, getattr(self, k))
        return s

    def at(self, x, y):
        return self.g[y][x]

    def put(self, x, y, c):
        r = self.g[y]
        self.g = self.g[:y] + [r[:x] + c + r[x + 1:]] + self.g[y + 1:]

    def can_walk(self, x, y):
        return self.g[y][x] in WALK

    def mob_can_go(self, x, y):
        if self.kind == 'flee' and (x, y) == (self.px, self.py):
            return False
        return self.g[y][x] == '.'          # 团团只走草地，不敢踩沙子

    def trapped(self):
        return not any(self.mob_can_go(self.mx + dx, self.my + dy) for dx, dy in DIRS.values())

    def mob_step(self):
        """团团只朝“离你远的那一边”走一格；那边走不通，就站着不动"""
        dx = sign(self.px - self.mx); dy = sign(self.py - self.my)
        if self.kind == 'flee':
            dx, dy = -dx, -dy
        if abs(self.py - self.my) > abs(self.px - self.mx):
            dx = 0
        else:
            dy = 0
        if (dx, dy) != (0, 0) and self.mob_can_go(self.mx + dx, self.my + dy):
            self.mx += dx; self.my += dy

    def check(self):
        if (self.px, self.py) == (self.mx, self.my):
            self.caught = True
        if not self.caught and self.trapped():
            self.won = True

    def end_turn(self):
        self.turns += 1
        if self.turns % 2 == 0:
            self.mob_step()
        self.check()

    def front(self):
        return self.px + self.fx, self.py + self.fy

    def act(self, k):
        """做一件事；返回 True 表示算了一回合"""
        if self.caught or self.won:
            return False
        if k in DIRS:
            dx, dy = DIRS[k]
            self.fx, self.fy = dx, dy
            nx, ny = self.px + dx, self.py + dy
            if (nx, ny) == (self.mx, self.my):      # 团团站的那一格不能踩
                return False
            if self.can_walk(nx, ny):
                self.px, self.py = nx, ny
                self.end_turn(); return True
            return False
        tx, ty = self.front()
        c = self.at(tx, ty)
        if k == 'S':
            if c in 'TW':
                self.put(tx, ty, '.'); self.wood += 1
                self.end_turn(); return True
            return False
        if k == 'B':
            if self.wood > 0 and c == '.' and (tx, ty) != (self.mx, self.my):
                self.put(tx, ty, 'W'); self.wood -= 1
                self.end_turn(); return True
            return False
        if k == 'P':
            if self.bucket > 0 and c == '.' and (tx, ty) != (self.mx, self.my):
                self.bucket -= 1
                q = deque([(tx, ty)])
                wet = 0
                while q and wet < SPLASH:
                    x, y = q.popleft()
                    if self.at(x, y) == '.' and (x, y) != (self.px, self.py) and (x, y) != (self.mx, self.my):
                        self.put(x, y, '~')
                        wet += 1
                        for dx, dy in NEXT:
                            q.append((x + dx, y + dy))
                self.end_turn(); return True
            return False
        return False

    def key(self):
        return (self.px, self.py, self.fx, self.fy, self.mx, self.my, self.wood, self.bucket, self.turns % 2, tuple(self.g))


def solve(level, limit=3_000_000, max_turns=60):
    """0-1 广度优先：转身不花回合。返回 (最少回合, 按键串)；找不到返回 (None, '')"""
    s0 = Sim.new(level)
    seen = {s0.key(): 0}
    dq = deque([(s0, '')])
    while dq:
        s, path = dq.popleft()
        if s.turns > max_turns:
            continue
        for k in 'UDLRSBP':
            t = s.copy()
            cost = t.act(k)
            if t.caught:
                continue
            if not cost and (t.fx, t.fy) == (s.fx, s.fy):
                continue
            if t.won:
                return t.turns, path + k
            kk = t.key()
            if kk in seen and seen[kk] <= t.turns:
                continue
            seen[kk] = t.turns
            if len(seen) > limit:
                return None, 'limit'
            if cost:
                dq.append((t, path + k))
            else:
                dq.appendleft((t, path + k))
    return None, ''


def replay(level, keys):
    s = Sim.new(level)
    for k in keys:
        s.act(k)
    return s


if __name__ == '__main__':
    import sys, time, runpy
    LV = runpy.run_path(sys.argv[1])['LEVELS'] if len(sys.argv) > 1 else []
    for lv in LV:
        t = time.time()
        n, keys = solve(lv)
        print(lv['name'], n, keys, f'{time.time() - t:.1f}s')
