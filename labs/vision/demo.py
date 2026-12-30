"""用同一组 80×80 灰度图核对 Python 和 C 的微孔边缘采样。"""
import argparse
import ctypes as ct
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
import reference

SIDE = reference.N
ROOT = Path(__file__).resolve().parent
Gray = ct.c_uint8
Triple = ct.c_double * 3


def compile_ray(folder):
    mac = sys.platform == "darwin"
    output = Path(folder) / ("ray.dylib" if mac else "ray.so")
    mode = ["-dynamiclib"] if mac else ["-shared", "-fPIC"]
    subprocess.run(["cc", "-std=c11", "-O3", "-Wall", "-Wextra", "-Werror",
                    "-fno-fast-math", "-ffp-contract=off", *mode,
                    str(ROOT / "ray.c"), "-lm", "-o", str(output)], check=True)
    ray = ct.CDLL(str(output)).qishan_ray
    ray.argtypes = [ct.POINTER(Gray), ct.c_size_t] + 6 * [ct.c_double] + [ct.POINTER(ct.c_double)]
    ray.restype = ct.c_int
    return ray


def disk(radius, dark, light):
    return bytes(dark if (x-40)**2 + (y-40)**2 <= radius**2 else light
                 for y in range(SIDE) for x in range(SIDE))


def call(ray, pixels, x, y, radius, u, v, threshold):
    # 缓冲区的实际字节数随指针一起传入，输出空间由调用者提供。
    buf = (Gray * len(pixels)).from_buffer_copy(pixels)
    out = Triple(-1.0, -1.0, -1.0)
    code = ray(buf, len(buf), x, y, radius, u, v, threshold, out)
    return code, tuple(out)


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def compare(ray, threshold):
    reference.GATES["minContrast"] = threshold
    image = disk(20, 0, 255)
    horizontal = (40, 40, 20, 1, 0)
    code, xyz = call(ray, image, *horizontal, threshold)
    check(code == 1 and all(abs(a-b) < 1e-10 for a, b in zip(xyz, (60.5, 40, 0.6))),
          f"理想圆手算不符，返回 {code}，读数 {xyz}")
    print(f"理想圆  | 中心 (40, 40) 向右，边缘 ({xyz[0]:.1f}, {xyz[1]:.1f})，过渡宽度 {xyz[2]:.2f} px")

    code, _ = call(ray, disk(20, 64, 111), *horizontal, threshold)
    check(code == int(threshold <= 47), f"低对比度判定不符，返回 {code}")
    print(f"低对比度 | 灰度差 47，阈值 {threshold}，{'检出边缘' if code else '未检出有效边缘'}（返回 {code}）")

    for pixels, x in ((image[:-1], 40), (image, 79)):
        code, out = call(ray, pixels, x, 40, 20, 1, 0, threshold)
        check(code == -1 and out == (-1, -1, -1), f"非法输入未被正确拒绝，长度 {len(pixels)}，x={x}")
    print("输入检查 | 6399 字节短缓冲、起点 x=79 均返回 -1，输出未改写")

    count = valid = mismatches = 0
    first = None
    for radius in (12, 20, 25):
        for dark, light in ((0, 255), (64, 111), (64, 112), (128, 128)):
            pixels = disk(radius, dark, light)
            for x, y in ((40.0, 40.0), (39.5, 40.25)):
                for i in range(96):
                    angle = i * math.pi / 48
                    args = (pixels, x, y, radius, math.cos(angle), math.sin(angle))
                    ref = reference.ray_edge(*args)
                    code, result = call(ray, *args, threshold)
                    count += 1
                    valid += ref is not None
                    if ref is None:
                        equal = code == 0
                    else:
                        equal = code == 1 and struct.pack(">ddd", *ref) == struct.pack(">ddd", *result)
                    if not equal:
                        mismatches += 1
                        if first is None:
                            first = (radius, dark, light, x, y, i, ref, code, result)
    print(f"批量对照 | {count} 条射线，Python 检出 {valid} 条，无有效边缘 {count-valid} 条，C 与 Python 差异 {mismatches} 条")
    check(mismatches == 0, f"首个差异（半径、内外灰度、起点、方向编号、参考值、状态、C 输出）{first}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min-contrast", type=int, default=48, help="最小灰度差，1 至 255，默认 48")
    args = parser.parse_args()
    if not 1 <= args.min_contrast <= 255:
        parser.error("--min-contrast 只接受 1 至 255 的整数")
    try:
        with tempfile.TemporaryDirectory(prefix="hole-demo-") as folder:
            compare(compile_ray(folder), args.min_contrast)
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        sys.exit(f"演示未通过，请核对 cc、源码和报错信息。{exc}")


if __name__ == "__main__":
    main()
