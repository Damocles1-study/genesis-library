# 小岛工坊 · 第 13 天：围住它
# 保存成 isle.py，按 F5 运行。按键没反应时，先用鼠标点一下小岛的窗口。

import turtle
from collections import deque

SIZE = 36                      # 一格是 36 × 36 个像素
MAP = [
    '~~~~~~~~~~~~~~~~',
    '~~::....T...::~~',
    '~:..T.....##..:~',
    '~:.....T..#...:~',
    '~:.TT.........:~',
    '~:......~~..T.:~',
    '~:..##..~~....:~',
    '~:T.........T.:~',
    '~~::..T.....::~~',
    '~~~~~~~~~~~~~~~~',
]
COLORS = {
    '~': '#4a90c8',    # 水
    '.': '#7cc35a',    # 草地
    ':': '#e8d48a',    # 沙滩
    '#': '#8a8a8a',    # 石头
    'T': '#2e7d32',    # 树
    'W': '#a0522d',    # 你放的木块
}
W = len(MAP[0])                # 一行有几个字，小岛就有几格宽
H = len(MAP)                   # 有几行，就有几格高

grid = []                      # 把每一行拆成一格一格，以后才能改
for row in MAP:
    grid.append(list(row))

px, py = 7, 4                  # 你站在第 7 列、第 4 行
fx, fy = 1, 0                  # 你面朝哪边：(1, 0) 是朝右
wood = 0                       # 手里有几块木头
steps = 0                      # 走了几步
mx, my = 13, 7                 # 团团站在哪儿
caught = False                 # 被团团抓住了吗
won = False                    # 赢了吗
history = []                   # 撤销用的一摞记录
water = deque()                # 正在流的水

screen = turtle.Screen()
screen.title('小岛工坊')
screen.setup(W * SIZE + 60, H * SIZE + 120)
screen.tracer(0)               # 先别一笔一笔地显示，画完再一起显示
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
    dot(px, py, 'white', SIZE * 0.7)                       # 你
    dot(px + fx * 0.22, py + fy * 0.22, 'black', 9)        # 眼睛：看着你面朝的那边
    dot(mx, my, '#e53935', SIZE * 0.6)                     # 团团
    pen.goto(-W * SIZE / 2, H * SIZE / 2 - 20)
    pen.color('black')
    pen.write(f'木头 {wood}    步数 {steps}    {message()}', font=('Arial', 16, 'normal'))
    screen.update()


def can_walk(x, y):
    """这一格能不能站：草地和沙滩能，水、石头、树、木块不能"""
    return grid[y][x] == '.' or grid[y][x] == ':'


def playing():
    """游戏还在进行吗"""
    return not caught and not won


def message():
    """写在最上面的那句话"""
    if caught:
        return '被团团抓住了！按 Z 撤销'
    if won:
        return '团团被围住了，你赢了！'
    return ''


def trapped():
    """团团四面都走不了，就是被围住了"""
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        if can_walk(mx + dx, my + dy):
            return False
    return True


def check():
    """看看是不是被抓住了（或者赢了）"""
    global caught, won
    if (px, py) == (mx, my):
        caught = True
    if not caught and trapped():
        won = True


def save():
    """把现在的样子抄一份，放到那一摞的最上面"""
    copy = []
    for row in grid:
        copy.append(row[:])
    history.append((px, py, fx, fy, mx, my, wood, steps, copy))


def undo():
    """拿走最上面那一份，变回那时候的样子"""
    global px, py, fx, fy, mx, my, wood, steps, grid, caught, won
    if len(history) == 0:
        return
    water.clear()                                          # 还在流的水也停下
    px, py, fx, fy, mx, my, wood, steps, grid = history.pop()
    caught = False
    won = False
    draw()


def mob_step():
    """团团朝你走一格：先试左右，走不了再试上下"""
    global mx, my
    dx = 0
    dy = 0
    if px > mx:
        dx = 1
    if px < mx:
        dx = -1
    if py > my:
        dy = 1
    if py < my:
        dy = -1
    if dx != 0 and can_walk(mx + dx, my):
        mx = mx + dx
    elif dy != 0 and can_walk(mx, my + dy):
        my = my + dy


def move(dx, dy):
    """往 (dx, dy) 那边走一格"""
    global px, py, fx, fy, steps
    if not playing():
        return
    fx, fy = dx, dy                # 先转过身去
    nx, ny = px + dx, py + dy      # 想去的那一格
    if can_walk(nx, ny):
        save()
        px, py = nx, ny
        steps = steps + 1
        if steps % 2 == 0:         # 你走两步，团团走一步
            mob_step()
    check()
    draw()


def up():
    move(0, -1)


def down():
    move(0, 1)


def left():
    move(-1, 0)


def right():
    move(1, 0)


def front():
    """你面前的那一格"""
    return px + fx, py + fy


def dig():
    """挖掉面前的树，得到一块木头"""
    global wood
    if not playing():
        return
    tx, ty = front()
    if grid[ty][tx] == 'T' or grid[ty][tx] == 'W':         # 树和木块都能挖
        save()
        grid[ty][tx] = '.'
        wood = wood + 1
    draw()


def build():
    """在面前的空地上放一块木头"""
    global wood
    if not playing():
        return
    tx, ty = front()
    if wood > 0 and can_walk(tx, ty) and (tx, ty) != (mx, my):
        save()
        grid[ty][tx] = 'W'
        wood = wood - 1
    check()
    draw()


def pour():
    """在面前的草地上倒一桶水"""
    if not playing():
        return
    tx, ty = front()
    if grid[ty][tx] != '.':
        return
    save()
    grid[ty][tx] = '~'
    water.append((tx, ty, 0))      # 排进队：在 (tx, ty)，是第 0 圈
    flow()


def flow():
    """水往外流一圈；过一会儿再流下一圈，一共流 3 圈"""
    if len(water) == 0:
        return
    r = water[0][2]                # 队头那一格是第几圈
    while len(water) > 0 and water[0][2] == r:
        x, y, r = water.popleft()  # 先排进来的先流
        if r == 3:
            continue
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nx, ny = x + dx, y + dy
            if grid[ny][nx] == '.' and (nx, ny) != (px, py) and (nx, ny) != (mx, my):
                grid[ny][nx] = '~'
                water.append((nx, ny, r + 1))
    check()
    draw()
    screen.ontimer(flow, 250)      # 250 毫秒以后流下一圈


draw()
screen.onkey(up, 'Up')
screen.onkey(down, 'Down')
screen.onkey(left, 'Left')
screen.onkey(right, 'Right')
screen.onkey(dig, 'space')
screen.onkey(build, 'b')
screen.onkey(undo, 'z')
screen.onkey(pour, 'w')
screen.listen()                # 开始听键盘
turtle.done()
