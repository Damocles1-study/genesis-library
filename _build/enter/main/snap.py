"""把主线项目 carpath 切成四个版本，打包放到 enter/main/ 下，读者用 curl 下载。

    python3 _build/enter/main/snap.py          # 生成 carpath-v1..v4.tar.gz 和 grid.txt，并逐个解压跑一遍
v1 第一部：地图 + 广度优先，只有 plan 命令
v2 第二部：加 A*（在分支上做）、测试、.gitignore
v3 第三部：加网页服务 serve、systemd 服务文件
v4 第四部：加小车跟路 drive 和它的测试（最终版，就是 carpath/ 里的样子）
"""
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "carpath")
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "enter", "main"))
MTIME = 1796688000  # 固定时间戳，打包结果可重现


def read(rel):
    with open(os.path.join(SRC, rel), encoding="utf-8") as f:
        return f.read()


README = {
    1: """# carpath

小车在方格地图上找路。

    python3 -m carpath plan grid.txt

地图 grid.txt：`.` 空地，`#` 墙，`S` 起点，`G` 终点，格子之间用空格隔开。
""",
}
README[2] = README[1] + """
找路算法可以选：

    python3 -m carpath plan grid.txt --algo bfs
    python3 -m carpath plan grid.txt --algo astar

跑测试：

    python3 -m unittest
"""
README[3] = README[2] + """
在本机开一个网页：

    python3 -m carpath serve grid.txt --port 8000

然后用浏览器打开 http://127.0.0.1:8000 。部署到 Linux 服务器见 deploy/carpath.service。
"""
README[4] = README[3].replace("小车在方格地图上找路。", "小车在方格地图上找路，再让一辆会转弯的小车沿着路开过去。") + """
让小车开：

    python3 -m carpath drive grid.txt
"""

GITIGNORE = "__pycache__/\n*.pyc\n.venv/\n.DS_Store\n*.log\n.env\n"

SERVICE = """[Unit]
Description=carpath web
After=network.target

[Service]
User=carpath
WorkingDirectory=/opt/carpath
ExecStart=/usr/bin/python3 -m carpath serve grid.txt --host 127.0.0.1 --port 8000
Restart=on-failure

[Install]
WantedBy=multi-user.target
"""


def plan_py(v):
    s = read("carpath/plan.py")
    if v == 1:
        s = s.split("def manhattan")[0].rstrip() + '\n\n\nALGOS = {"bfs": bfs}\n'
        s = s.replace("import heapq\n", "")
        s = s.replace("找路：广度优先（一圈一圈往外找）和 A*（先找离终点近的）。", "找路：广度优先，一圈一圈往外找。")
    return s


def main_py(v):
    s = read("carpath/__main__.py")
    names = {1: ("plan",), 2: ("plan",), 3: ("plan", "serve"), 4: ("plan", "drive", "serve")}[v]
    s = s.replace('for name in ("plan", "drive", "serve"):', "for name in %s:" % repr(names).replace("'", '"'))
    s = s.replace('"""命令行入口：python3 -m carpath plan|drive|serve grid.txt"""', '"""命令行入口：python3 -m carpath %s grid.txt"""' % "|".join(names))
    if v == 1:
        s = s.replace('default="astar"', 'default="bfs"')
    if v < 4:
        s = s.replace("from .drive import drive\n", "")
        i = s.index('    if args.cmd == "plan":')
        j = s.index("    return 0\n\n\nif __name__")
        s = s[:i] + '    print(grid.render(path))\n    print("算法 %s：路长 %d 格，看过 %d 个格子" % (args.algo, len(path) - 1, seen))\n' + s[j:]
    if v < 3:
        i = s.index('        if name == "serve":')
        j = s.index("    args = ap.parse_args(argv)")
        s = s[:i] + s[j:]
        i = s.index('    if args.cmd == "serve":')
        j = s.index("    path, seen = ALGOS")
        s = s[:i] + s[j:]
    return s


def web_py(v):
    s = read("carpath/web.py")
    if v == 3:
        # 第三部还没有 drive：网页只画路，不画小车
        s = s.replace("from .drive import drive\n", "")
        s = s.replace("                track, report = drive(grid, path) if path else ([], {})\n", "                track, report = [], {}\n")
        s = s.replace(" 格，最大偏离 ' + d.report.worst_offset ", " 格' ")
        assert "worst_offset" not in s
    return s


def files(v):
    f = {
        "README.md": README[v],
        "grid.txt": read("grid.txt"),
        "carpath/__init__.py": re.sub(r'__version__ = "[^"]*"', '__version__ = "0.%d.0"' % v, read("carpath/__init__.py")),
        "carpath/gridmap.py": read("carpath/gridmap.py"),
        "carpath/plan.py": plan_py(v),
        "carpath/__main__.py": main_py(v),
    }
    if v >= 2:
        f[".gitignore"] = GITIGNORE
        f["tests/__init__.py"] = ""
        f["tests/test_plan.py"] = read("tests/test_plan.py")
    if v >= 3:
        f["carpath/web.py"] = web_py(v)
        f["deploy/carpath.service"] = SERVICE
        # 第二部第十四章读者自己加进来的持续集成配置，第三部起的下载包里也带上
        with open(os.path.join(OUT, "test.yml"), encoding="utf-8") as t:
            f[".github/workflows/test.yml"] = t.read()
    if v >= 4:
        f["carpath/drive.py"] = read("carpath/drive.py")
        f["tests/test_drive.py"] = read("tests/test_drive.py")
    return f


def pack(v):
    path = os.path.join(OUT, "carpath-v%d.tar.gz" % v)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz", format=tarfile.USTAR_FORMAT) as tar:
        dirs = set()
        for rel in sorted(files(v)):
            parts = rel.split("/")[:-1]
            for k in range(1, len(parts) + 1):
                d = "carpath/" + "/".join(parts[:k])
                if d not in dirs:
                    dirs.add(d)
        for d in ["carpath"] + sorted(dirs):
            ti = tarfile.TarInfo(d)
            ti.type = tarfile.DIRTYPE
            ti.mode = 0o755
            ti.mtime = MTIME
            tar.addfile(ti)
        for rel, text in sorted(files(v).items()):
            data = text.encode("utf-8")
            ti = tarfile.TarInfo("carpath/" + rel)
            ti.size = len(data)
            ti.mode = 0o644
            ti.mtime = MTIME
            tar.addfile(ti, io.BytesIO(data))
    with open(path, "wb") as f:
        f.write(buf.getvalue())
    return path


def check(v, path):
    with tempfile.TemporaryDirectory() as d:
        with tarfile.open(path) as tar:
            tar.extractall(d)
        root = os.path.join(d, "carpath")
        r = subprocess.run([sys.executable, "-m", "carpath", "plan", "grid.txt"], cwd=root, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        last = r.stdout.strip().splitlines()[-1]
        extra = ""
        if v >= 2:
            t = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=root, capture_output=True, text=True)
            assert t.returncode == 0, t.stderr
            extra = "，测试：" + t.stderr.strip().splitlines()[-1]
        if v >= 4:
            r2 = subprocess.run([sys.executable, "-m", "carpath", "drive", "grid.txt"], cwd=root, capture_output=True, text=True)
            assert r2.returncode == 0, r2.stderr
            extra += "，drive：" + r2.stdout.strip().splitlines()[-1]
        print("v%d  %s%s" % (v, last, extra))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    shutil.copy(os.path.join(SRC, "grid.txt"), os.path.join(OUT, "grid.txt"))
    for v in (1, 2, 3, 4):
        check(v, pack(v))
