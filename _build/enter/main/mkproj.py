"""把主线 carpath 的第一、二版文件和真实运行结果写进 js/07proj.js，给第二部的网页终端用。

    python3 _build/enter/main/mkproj.py
"""
import io
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import snap  # noqa: E402

OUT = os.path.join(HERE, "..", "js", "07proj.js")


def run(files, args):
    with tempfile.TemporaryDirectory() as d:
        for rel, text in files.items():
            p = os.path.join(d, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with io.open(p, "w", encoding="utf-8") as f:
                f.write(text)
        r = subprocess.run([sys.executable] + args, cwd=d, capture_output=True, text=True)
        return {"out": r.stdout, "err": r.stderr.replace(d, "/Users/you/projects/carpath"), "code": r.returncode}


def main():
    v1, v2 = snap.files(1), snap.files(2)
    res = {
        "bfs": run(v1, ["-m", "carpath", "plan", "grid.txt"]),
        "astar": run(v2, ["-m", "carpath", "plan", "grid.txt"]),
        "bfs2": run(v2, ["-m", "carpath", "plan", "grid.txt", "--algo", "bfs"]),
        "test": run(v2, ["-m", "unittest"]),
    }
    bad = dict(v1)
    bad["grid.txt"] = v1["grid.txt"] + "临时：这一行不该提交\n"
    res["badgrid"] = run(bad, ["-m", "carpath", "plan", "grid.txt"])
    nomap = run(v1, ["-m", "carpath", "plan", "gird.txt"])
    res["nomap"] = nomap
    js = "/* 由 _build/enter/main/mkproj.py 生成：主线 carpath 第一、二版的文件和真实运行结果。别手改 */\n"
    js += "const CP_V1 = " + json.dumps(v1, ensure_ascii=False) + ";\n"
    js += "const CP_V2 = " + json.dumps(v2, ensure_ascii=False) + ";\n"
    js += "const CP_RUN = " + json.dumps(res, ensure_ascii=False) + ";\n"
    with io.open(OUT, "w", encoding="utf-8") as f:
        f.write(js)
    for k, v in res.items():
        print(k, v["code"], (v["out"] + v["err"]).strip().splitlines()[-1][:70])


if __name__ == "__main__":
    main()
