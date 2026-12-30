"""只复核取景 air-384-8000-2 的 24 张选模图导出误差记录。未执行训练、导出或推理。"""
import csv
from pathlib import Path
import argparse
import math

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--max-output', type=float, default=0.002)
args = parser.parse_args()
if not math.isfinite(args.max_output) or args.max_output <= 0:
    parser.error("请输入一个有限的正数")
with Path(__file__).with_name("transfer.csv").open(encoding='utf-8', newline='') as handle:
    rows = list(csv.DictReader(handle))
if [r['sample'] for r in rows] != [str(i) for i in range(1,25)]:
    raise SystemExit("检查样本数量和顺序")
print('来自 24 张选模图的导出对照记录，仅检查保存的三列误差。')
bad = set()
for key, limit in [('maxOutput',args.max_output), ('maxBoxPx',0.01), ('maxScore',0.001)]:
    numbers = [float(r[key]) for r in rows]
    if not all(math.isfinite(n) and n >= 0 for n in numbers):
        raise SystemExit("误差需要有限且非负")
    failed = [r["sample"] for r,n in zip(rows,numbers) if n >= limit]
    print(f"{key:10} 最大 {max(numbers):.8g}  要求小于 {limit:g}  未过 {len(failed)} 张")
    bad.update(failed)
print('未通过的行编号', ', '.join(sorted(bad, key=int)) or '无')
raise SystemExit(int(bool(bad)))
