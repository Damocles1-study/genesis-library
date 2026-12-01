# 小岛工坊 · 第 1 天：一格
# 保存成 isle.py，按 F5 运行。按键没反应时，先用鼠标点一下小岛的窗口。

import turtle

SIZE = 36                      # 一格是 36 × 36 个像素
W = 16                         # 小岛有 16 格宽
H = 10                         # 10 格高


screen = turtle.Screen()
screen.title('小岛工坊')
screen.setup(W * SIZE + 60, H * SIZE + 120)
pen = turtle.Turtle()
pen.hideturtle()
pen.penup()


def to_screen(x, y):
    """把“第 x 列、第 y 行”换成屏幕上的坐标（这一格的左上角）"""
    left = -W * SIZE / 2
    top = H * SIZE / 2 - 30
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


square(0, 0, '#7cc35a')        # 第 0 列、第 0 行：草地
square(1, 0, '#4a90c8')        # 第 1 列、第 0 行：水
square(0, 1, '#8a8a8a')        # 第 0 列、第 1 行：石头
turtle.done()
