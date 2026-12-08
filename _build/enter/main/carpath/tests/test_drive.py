import unittest

from carpath.drive import drive
from carpath.gridmap import GridMap
from carpath.plan import astar


class DriveTest(unittest.TestCase):
    def test_car_arrives_without_crash(self):
        g = GridMap.load("grid.txt")
        path, _ = astar(g, g.start, g.goal)
        track, rep = drive(g, path)
        self.assertTrue(rep["arrived"])
        self.assertIsNone(rep["crashed"])
        self.assertLess(rep["worst_offset"], 0.6)


if __name__ == "__main__":
    unittest.main()
