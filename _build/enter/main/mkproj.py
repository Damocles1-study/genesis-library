"""把主线 carpath 的四个版本的文件和真实运行结果写进 js/07proj.js，给网页终端用。

    python3 _build/enter/main/mkproj.py
"""
import io
import json
def J(o):
    return json.dumps(o, ensure_ascii=False).replace('</', '<\\/')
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
    v1, v2, v3, v4 = snap.files(1), snap.files(2), snap.files(3), snap.files(4)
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
    res["test3"] = run(v3, ["-m", "unittest"])
    res["test4"] = run(v4, ["-m", "unittest"])
    res["drive"] = run(v4, ["-m", "carpath", "drive", "grid.txt"])
    res["help3"] = run(v3, ["-m", "carpath", "-h"])
    res["help4"] = run(v4, ["-m", "carpath", "-h"])
    js = "/* 由 _build/enter/main/mkproj.py 生成：主线 carpath 四个版本的文件和真实运行结果。别手改 */\n"
    js += "const CP_V1 = " + J(v1) + ";\n"
    js += "const CP_V2 = " + J(v2) + ";\n"
    js += "const CP_V3 = " + J(v3) + ";\n"
    js += "const CP_V4 = " + J(v4) + ";\n"
    js += "const CP_RUN = " + J(res) + ";\n"
    with io.open(OUT, "w", encoding="utf-8") as f:
        f.write(js)
    for k, v in res.items():
        print(k, v["code"], (v["out"] + v["err"]).strip().splitlines()[-1][:70])


if __name__ == "__main__":
    main()
