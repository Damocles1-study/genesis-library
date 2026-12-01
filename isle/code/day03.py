# 小岛工坊 · 第 3 天：地图
# 保存成 isle.py，按 F5 运行。按键没反应时，先用鼠标点一下小岛的窗口。

import turtle

SIZE = 36                      # 一格是 36 × 36 个像素
MAP = [
    '~~~~~~~~~~~~~~~~',
    '~~::::~~~~::::~~',
    '~::..:::::::.::~',
    '~:..T...##...T:~',
    '~:.....#.#....:~',
    '~:............:~',
    '~:..T......:..:~',
    '~::.......:::::~',
    '~~::::::::::~~~~',
    '~~~~~~~~~~~~~~~~',
]
COLORS = {
    '~': '#4a90c8',    # 水
    '.': '#7cc35a',    # 草地
    ':': '#e8d48a',    # 沙滩
    '#': '#8a8a8a',    # 石头
    'T': '#7cc35a',    # 树：底下是草地，上面再画一个树冠
}
W = len(MAP[0])                # 一行有几个字，小岛就有几格宽
H = len(MAP)                   # 有几行，就有几格高

grid = []                      # 把每一行拆成一格一格，以后才能改
for row in MAP:
    grid.append(list(row))

screen = turtle.Screen()
screen.title('小岛工坊')
screen.setup(W * SIZE + 60, H * SIZE + 160)
screen.tracer(0)               # 先别一笔一笔地显示，画完再一起显示
pen = turtle.Turtle()
pen.hideturtle()
pen.penup()


def to_screen(x, y):
    """把“第 x 列、第 y 行”换成屏幕上的坐标（这一格的左上角）"""
    left = -W * SIZE / 2
    top = H * SIZE / 2 + 20
    return left + x * SIZE, top - y * SIZE


def square(x, y, color):
    """在第 x 列、第 y 行画一个涂了颜色的正方形"""
    sx, sy = to_screen(x, y)
    pen.goto(sx, sy)
    pen.color('#333333', color)
    pen.pendown()
    pen.begin_fill()
    for i in range(4):
        pen.forward(SIZE)
        pen.right(90)
    pen.end_fill()
    pen.penup()


def dot(x, y, color, size):
    """在第 x 列、第 y 行这一格的正中间点一个圆点"""
    sx, sy = to_screen(x, y)
    pen.goto(sx + SIZE / 2, sy - SIZE / 2)
    pen.dot(size, color)


def draw():
    """把整个小岛重新画一遍"""
    pen.clear()
    for y in range(H):
        for x in range(W):
            square(x, y, COLORS[grid[y][x]])
            if grid[y][x] == 'T':
                dot(x, y, '#1b5e20', SIZE * 0.8)            # 树冠
            if grid[y][x] == '#':
                dot(x - 0.12, y - 0.12, '#b8b8b8', SIZE * 0.3)   # 石头上的亮光
    screen.update()


draw()
turtle.done()
