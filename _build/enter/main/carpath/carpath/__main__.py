"""命令行入口：python3 -m carpath plan|drive|serve grid.txt"""
import argparse
import sys

from .drive import drive
from .gridmap import GridMap
from .plan import ALGOS


def main(argv=None):
    ap = argparse.ArgumentParser(prog="carpath", description="小车找路")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "drive", "serve"):
        p = sub.add_parser(name)
        p.add_argument("map", help="地图文件，比如 grid.txt")
        p.add_argument("--algo", choices=sorted(ALGOS), default="astar")
        if name == "serve":
            p.add_argument("--host", default="127.0.0.1")
            p.add_argument("--port", type=int, default=8000)
    args = ap.parse_args(argv)
    try:
        grid = GridMap.load(args.map)
    except FileNotFoundError:
        print("找不到地图文件：%s" % args.map, file=sys.stderr)
        return 2
    if grid.start is None or grid.goal is None:
        print("地图里要有一个 S 和一个 G", file=sys.stderr)
        return 2
    if args.cmd == "serve":
        from .web import serve
        serve(grid, args.host, args.port)
        return 0
    path, seen = ALGOS[args.algo](grid, grid.start, grid.goal)
    if path is None:
        print("没有路（看过 %d 个格子）" % seen)
        return 1
    if args.cmd == "plan":
        print(grid.render(path))
        print("算法 %s：路长 %d 格，看过 %d 个格子" % (args.algo, len(path) - 1, seen))
    else:
        track, rep = drive(grid, path)
        x, y, _ = track[-1]
        print(grid.render(path, car=(round(y), round(x))))
        print("开了 %d 步，到了吗：%s，最大偏离 %.2f 格，撞墙：%s"
              % (rep["steps"], "到了" if rep["arrived"] else "没到", rep["worst_offset"], rep["crashed"] or "没有"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
