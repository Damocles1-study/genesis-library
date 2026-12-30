"""复算已存的逐孔分数，保留原判定，不重新处理图像。"""
import argparse
import csv
from pathlib import Path


def count(rows, threshold):
    bad = old_misses = new_misses = eligible_good = extra_good = 0
    for row in rows:
        good = row['good'] == '1'
        if not good:
            bad += 1
        if row['m2'] != 'pass':
            continue
        queue = float(row['score']) >= threshold
        if good:
            eligible_good += 1
            if queue:
                extra_good += 1
        else:
            old_misses += 1
            if not queue:
                new_misses += 1
    return bad, old_misses, new_misses, eligible_good, extra_good


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('threshold', type=float, nargs='?', default=0.25)
    threshold = parser.parse_args().threshold
    if not 0 <= threshold <= 0.80:
        parser.error('请用 0 到 0.80 之间的阈值')
    with Path(__file__).with_name('all.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    print('阈值', threshold, '预定实验' if threshold == 0.25 else '同批事后探索')
    for name in ('normal', 'notch', 'glare'):
        group = [r for r in rows if r['group'] == name]
        if len(group) != 192:
            raise ValueError('数据行数不符')
        bad, before, after, passed, extra = count(group, threshold)
        print(f'{name:6}  原误放 {before}/{bad}  补查后误放 {after}/{bad}  新增好孔排队 {extra}/{passed}')


if __name__ == '__main__':
    main()
