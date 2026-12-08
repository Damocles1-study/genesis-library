import unittest

from carpath.gridmap import GridMap
from carpath.plan import astar, bfs

SMALL = ["S . .", "# # .", "G . ."]


class PlanTest(unittest.TestCase):
    def setUp(self):
        self.g = GridMap([r.split() for r in SMALL])

    def test_bfs_finds_shortest(self):
        path, _ = bfs(self.g, self.g.start, self.g.goal)
        self.assertEqual(path[0], self.g.start)
        self.assertEqual(path[-1], self.g.goal)
        self.assertEqual(len(path) - 1, 6)

    def test_astar_same_length(self):
        p1, _ = bfs(self.g, self.g.start, self.g.goal)
        p2, _ = astar(self.g, self.g.start, self.g.goal)
        self.assertEqual(len(p1), len(p2))

    def test_no_path(self):
        g = GridMap([r.split() for r in ["S # .", "# # .", ". . G"]])
        path, _ = bfs(g, g.start, g.goal)
        self.assertIsNone(path)

    def test_astar_looks_at_fewer_cells(self):
        g = GridMap.load("grid.txt")
        _, s1 = bfs(g, g.start, g.goal)
        _, s2 = astar(g, g.start, g.goal)
        self.assertLessEqual(s2, s1)


if __name__ == "__main__":
    unittest.main()
