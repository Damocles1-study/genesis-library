"""找路：广度优先（一圈一圈往外找）和 A*（先找离终点近的）。都返回 (路径, 看过几个格子)。"""
import heapq
from collections import deque


def _trace(came, goal):
    path = [goal]
    while came[path[-1]] is not None:
        path.append(came[path[-1]])
    return path[::-1]


def bfs(grid, start, goal):
    came = {start: None}
    q = deque([start])
    seen = 0
    while q:
        cur = q.popleft()
        seen += 1
        if cur == goal:
            return _trace(came, goal), seen
        for nb in grid.neighbors(cur):
            if nb not in came:
                came[nb] = cur
                q.append(nb)
    return None, seen


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def astar(grid, start, goal):
    came = {start: None}
    cost = {start: 0}
    heap = [(manhattan(start, goal), 0, start)]
    seen = 0
    done = set()
    while heap:
        _, g, cur = heapq.heappop(heap)
        if cur in done:
            continue
        done.add(cur)
        seen += 1
        if cur == goal:
            return _trace(came, goal), seen
        for nb in grid.neighbors(cur):
            ng = g + 1
            if ng < cost.get(nb, 1 << 30):
                cost[nb] = ng
                came[nb] = cur
                heapq.heappush(heap, (ng + manhattan(nb, goal), ng, nb))
    return None, seen


ALGOS = {"bfs": bfs, "astar": astar}
