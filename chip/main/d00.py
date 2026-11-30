# 第 0 步新写的代码
# 小芯 · 一层一层《芯》主线
# 运行：在终端里  python3 这个文件的名字.py
# 上一本《地基》搭了一台 8 位的“小机”：一个 ACC、16 格内存、十条指令。
# 这一本把它长大成“小芯”：16 位、8 个寄存器、65536 格内存，从门开始一块一块地搭。
import random

WIDTH = 16
MASK = 0xFFFF


def wrap(v):
    """只留最右边 16 位：和小芯的寄存器一样，满了就绕回来"""
    return v & MASK


def signed(v):
    """把 16 位当补码读：最高位是 1 就是负数"""
    v = wrap(v)
    if v >= 0x8000:
        return v - 0x10000
    return v


def bits(v, w=16):
    return format(v & ((1 << w) - 1), '0%db' % w)


def hx(v):
    return format(v & MASK, '04X')


PLAN = [
    ('一个字', '16 位（小机是 8 位）'),
    ('寄存器', 'r0 到 r7 一共 8 个；r0 永远是 0，r6 当栈指针，r7 记“回来的地方”'),
    ('标志位', 'N 负数、Z 是零、C 进位或借位、V 溢出'),
    ('内存', '65536 格，每格一个字；0000—EFFF 是内存条，F000—FFFF 留给屏幕、键盘这些设备'),
    ('指令', '每条 16 位；最左边 4 位说做什么，一共 12 种'),
    ('屏幕', '16 × 10 格，就是方格岛那么大，住在 F000 开始的 160 格里'),
]


def demo():
    print('小芯，开工！')
    for k, v in PLAN:
        print(f'{k:　<4} {v}')
    print('试一试：48879 写成十六进制是', hx(48879), '；5 写成 16 位二进制是', bits(5), '；FFFF 当补码是', signed(0xFFFF))

if __name__ == '__main__':
    demo()
