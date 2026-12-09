"""对拍：在很多张随机地图上，比一比 A* 和广度优先找到的路是不是一样长。"""
import random
import unittest

from carpath.gridmap import GridMap
from carpath.plan import astar, bfs


def random_map(rnd, h=8, w=12, walls=0.3):
    rows = [["#" if rnd.random() < walls else "." for _ in range(w)] for _ in range(h)]
    rows[0][0], rows[h - 1][w - 1] = "S", "G"
    return GridMap(rows)


class RandomMapsTest(unittest.TestCase):
    def test_astar_matches_bfs(self):
        rnd = random.Random(2026)
        for k in range(300):
            g = random_map(rnd)
            p1, _ = bfs(g, g.start, g.goal)
            p2, _ = astar(g, g.start, g.goal)
            with self.subTest(map=k):
                self.assertEqual(p1 is None, p2 is None)
                if p1:
                    self.assertEqual(len(p1), len(p2))


if __name__ == "__main__":
    unittest.main()
