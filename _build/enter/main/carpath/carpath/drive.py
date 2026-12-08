"""开车：小车每一步往前走一点，方向盘一次最多打 max_turn 度，
总是朝着路上“前面 lookahead 格”的那个点开（这叫纯追踪，pure pursuit）。"""
import math


def _point_ahead(path, x, y, lookahead):
    """沿路找第一个离车至少 lookahead 远、并且在车后面最近点之后的路点。"""
    best = min(range(len(path)), key=lambda i: (path[i][0] - y) ** 2 + (path[i][1] - x) ** 2)
    for i in range(best, len(path)):
        r, c = path[i]
        if math.hypot(c - x, r - y) >= lookahead:
            return c, r
    r, c = path[-1]
    return c, r


def drive(grid, path, speed=0.25, max_turn=30.0, lookahead=0.8, max_steps=2000):
    """返回 (轨迹, 报告)。轨迹是 [(x, y, 朝向度数)]，x 是列，y 是行。"""
    r0, c0 = path[0]
    r1, c1 = path[1] if len(path) > 1 else path[0]
    x, y = float(c0), float(r0)
    heading = math.degrees(math.atan2(r1 - r0, c1 - c0))
    track = [(x, y, heading)]
    worst = 0.0
    crashed = None
    gr, gc = path[-1]
    for _ in range(max_steps):
        if math.hypot(gc - x, gr - y) < speed:
            break
        tx, ty = _point_ahead(path, x, y, lookahead)
        want = math.degrees(math.atan2(ty - y, tx - x))
        turn = (want - heading + 180) % 360 - 180
        turn = max(-max_turn, min(max_turn, turn))
        heading += turn
        x += speed * math.cos(math.radians(heading))
        y += speed * math.sin(math.radians(heading))
        track.append((x, y, heading))
        off = min(math.hypot(c - x, r - y) for r, c in path)
        worst = max(worst, off)
        if not grid.free(round(y), round(x)) and crashed is None:
            crashed = (round(y), round(x))
    arrived = math.hypot(gc - x, gr - y) < max(speed, 0.5)
    return track, {"steps": len(track) - 1, "worst_offset": round(worst, 2), "crashed": crashed, "arrived": arrived}
