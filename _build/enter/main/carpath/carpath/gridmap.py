"""地图：每格一个字符，用空格隔开。. 是空地，# 是墙，S 是起点，G 是终点。"""


class GridMap:
    def __init__(self, rows):
        self.rows = [list(r) for r in rows]
        self.h = len(self.rows)
        self.w = len(self.rows[0]) if self.rows else 0
        for r in self.rows:
            if len(r) != self.w:
                raise ValueError("每一行的格子数要一样多")
        self.start = self.find("S")
        self.goal = self.find("G")

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            lines = [ln.split() for ln in f if ln.strip()]
        return cls(lines)

    def find(self, ch):
        for r, row in enumerate(self.rows):
            for c, x in enumerate(row):
                if x == ch:
                    return (r, c)
        return None

    def free(self, r, c):
        return 0 <= r < self.h and 0 <= c < self.w and self.rows[r][c] != "#"

    def neighbors(self, cell):
        r, c = cell
        for dr, dc in ((-1, 0), (0, 1), (1, 0), (0, -1)):
            if self.free(r + dr, c + dc):
                yield (r + dr, c + dc)

    def render(self, path=(), car=None):
        on = set(path)
        out = []
        for r, row in enumerate(self.rows):
            line = []
            for c, x in enumerate(row):
                if car is not None and (r, c) == car:
                    line.append("@")
                elif x in "SG#":
                    line.append(x)
                elif (r, c) in on:
                    line.append("*")
                else:
                    line.append(".")
            out.append(" ".join(line))
        return "\n".join(out)
