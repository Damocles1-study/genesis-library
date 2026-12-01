import turtle
from collections import deque  #@12

SIZE = 36                      # 一格是 36 × 36 个像素
MAP = [  #@3
    '~~~~~~~~~~~~~~~~',  #@3
    '~~::....T...::~~',  #@3
    '~:..T.....##..:~',  #@3
    '~:.....T..#...:~',  #@3
    '~:.TT.........:~',  #@3
    '~:......~~..T.:~',  #@3
    '~:..##..~~....:~',  #@3
    '~:T.........T.:~',  #@3
    '~~::..T.....::~~',  #@3
    '~~~~~~~~~~~~~~~~',  #@3
]  #@3
COLORS = {  #@3
    '~': '#4a90c8',    # 水  #@3
    '.': '#7cc35a',    # 草地  #@3
    ':': '#e8d48a',    # 沙滩  #@3
    '#': '#8a8a8a',    # 石头  #@3
    'T': '#2e7d32',    # 树  #@3
    'W': '#a0522d',    # 你放的木块  #@7
}  #@3
W = 16                         # 小岛有 16 格宽  #@1-3
H = 10                         # 10 格高  #@1-3
W = len(MAP[0])                # 一行有几个字，小岛就有几格宽  #@3
H = len(MAP)                   # 有几行，就有几格高  #@3

grid = []                      # 把每一行拆成一格一格，以后才能改  #@3
for row in MAP:  #@3
    grid.append(list(row))  #@3

px, py = 7, 4                  # 你站在第 7 列、第 4 行  #@4
fx, fy = 1, 0                  # 你面朝哪边：(1, 0) 是朝右  #@6
wood = 0                       # 手里有几块木头  #@6
steps = 0                      # 走了几步  #@6
mx, my = 13, 7                 # 团团站在哪儿  #@9
caught = False                 # 被团团抓住了吗  #@10
won = False                    # 赢了吗  #@13
history = []                   # 撤销用的一摞记录  #@11
water = deque()                # 正在流的水  #@12

screen = turtle.Screen()
screen.title('小岛工坊')
screen.setup(W * SIZE + 60, H * SIZE + 120)
screen.tracer(0)               # 先别一笔一笔地显示，画完再一起显示  #@2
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


def dot(x, y, color, size):  #@4
    """在第 x 列、第 y 行这一格的正中间点一个圆点"""  #@4
    sx, sy = to_screen(x, y)  #@4
    pen.goto(sx + SIZE / 2, sy - SIZE / 2)  #@4
    pen.dot(size, color)  #@4
  #@4
  #@4
def draw():  #@3
    """把整个小岛重新画一遍"""  #@3
    pen.clear()  #@3
    for y in range(H):  #@3
        for x in range(W):  #@3
            square(x, y, COLORS[grid[y][x]])  #@3
    dot(px, py, 'white', SIZE * 0.7)                       # 你  #@4
    dot(px + fx * 0.22, py + fy * 0.22, 'black', 9)        # 眼睛：看着你面朝的那边  #@6
    dot(mx, my, '#e53935', SIZE * 0.6)                     # 团团  #@9
    pen.goto(-W * SIZE / 2, H * SIZE / 2 - 20)  #@6
    pen.color('black')  #@6
    pen.write(f'木头 {wood}    步数 {steps}', font=('Arial', 16, 'normal'))  #@6-10
    pen.write(f'木头 {wood}    步数 {steps}    {message()}', font=('Arial', 16, 'normal'))  #@10
    screen.update()  #@3
  #@5
  #@5
def can_walk(x, y):  #@5
    """这一格能不能站：草地和沙滩能，水、石头、树、木块不能"""  #@5
    return grid[y][x] == '.' or grid[y][x] == ':'  #@5
  #@10
  #@10
def playing():  #@10
    """游戏还在进行吗"""  #@10
    return not caught  #@10-13
    return not caught and not won  #@13
  #@10
  #@10
def message():  #@10
    """写在最上面的那句话"""  #@10
    if caught:  #@10
        return '被团团抓住了！按 Z 撤销'  #@10
    if won:  #@13
        return '团团被围住了，你赢了！'  #@13
    return ''  #@10
  #@13
  #@13
def trapped():  #@13
    """团团四面都走不了，就是被围住了"""  #@13
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:  #@13
        if can_walk(mx + dx, my + dy):  #@13
            return False  #@13
    return True  #@13
  #@10
  #@10
def check():  #@10
    """看看是不是被抓住了（或者赢了）"""  #@10
    global caught  #@10-13
    global caught, won  #@13
    if (px, py) == (mx, my):  #@10
        caught = True  #@10
    if not caught and trapped():  #@13
        won = True  #@13
  #@11
  #@11
def save():  #@11
    """把现在的样子抄一份，放到那一摞的最上面"""  #@11
    copy = []  #@11
    for row in grid:  #@11
        copy.append(row[:])  #@11
    history.append((px, py, fx, fy, mx, my, wood, steps, copy))  #@11
  #@11
  #@11
def undo():  #@11
    """拿走最上面那一份，变回那时候的样子"""  #@11
    global px, py, fx, fy, mx, my, wood, steps, grid, caught  #@11-13
    global px, py, fx, fy, mx, my, wood, steps, grid, caught, won  #@13
    if len(history) == 0:  #@11
        return  #@11
    water.clear()                                          # 还在流的水也停下  #@12
    px, py, fx, fy, mx, my, wood, steps, grid = history.pop()  #@11
    caught = False  #@11
    won = False  #@13
    draw()  #@11
  #@9
  #@9
def mob_step():  #@9
    """团团朝你走一格：先试左右，走不了再试上下"""  #@9
    global mx, my  #@9
    dx = 0  #@9
    dy = 0  #@9
    if px > mx:  #@9
        dx = 1  #@9
    if px < mx:  #@9
        dx = -1  #@9
    if py > my:  #@9
        dy = 1  #@9
    if py < my:  #@9
        dy = -1  #@9
    if dx != 0 and can_walk(mx + dx, my):  #@9
        mx = mx + dx  #@9
    elif dy != 0 and can_walk(mx, my + dy):  #@9
        my = my + dy  #@9
  #@5
  #@5
def move(dx, dy):  #@5
    """往 (dx, dy) 那边走一格"""  #@5
    global px, py  #@5-6
    global px, py, fx, fy, steps  #@6
    if not playing():  #@10
        return  #@10
    fx, fy = dx, dy                # 先转过身去  #@6
    nx, ny = px + dx, py + dy      # 想去的那一格  #@5
    if can_walk(nx, ny):  #@5
        save()  #@11
        px, py = nx, ny  #@5
        steps = steps + 1  #@6
        if steps % 2 == 0:         # 你走两步，团团走一步  #@9
            mob_step()  #@9
    check()  #@10
    draw()  #@5
  #@5
  #@5
def up():  #@5
    move(0, -1)  #@5
  #@5
  #@5
def down():  #@5
    move(0, 1)  #@5
  #@5
  #@5
def left():  #@5
    move(-1, 0)  #@5
  #@5
  #@5
def right():  #@5
    move(1, 0)  #@5
  #@6
  #@6
def front():  #@6
    """你面前的那一格"""  #@6
    return px + fx, py + fy  #@6
  #@6
  #@6
def dig():  #@6
    """挖掉面前的树，得到一块木头"""  #@6
    global wood  #@6
    if not playing():  #@10
        return  #@10
    tx, ty = front()  #@6
    if grid[ty][tx] == 'T':  #@6-7
    if grid[ty][tx] == 'T' or grid[ty][tx] == 'W':         # 树和木块都能挖  #@7
        save()  #@11
        grid[ty][tx] = '.'  #@6
        wood = wood + 1  #@6
    draw()  #@6
  #@7
  #@7
def build():  #@7
    """在面前的空地上放一块木头"""  #@7
    global wood  #@7
    if not playing():  #@10
        return  #@10
    tx, ty = front()  #@7
    if wood > 0 and can_walk(tx, ty):  #@7-9
    if wood > 0 and can_walk(tx, ty) and (tx, ty) != (mx, my):  #@9
        save()  #@11
        grid[ty][tx] = 'W'  #@7
        wood = wood - 1  #@7
    check()  #@10
    draw()  #@7
  #@12
  #@12
def pour():  #@12
    """在面前的草地上倒一桶水"""  #@12
    if not playing():  #@12
        return  #@12
    tx, ty = front()  #@12
    if grid[ty][tx] != '.':  #@12
        return  #@12
    save()  #@12
    grid[ty][tx] = '~'  #@12
    water.append((tx, ty, 0))      # 排进队：在 (tx, ty)，是第 0 圈  #@12
    flow()  #@12
  #@12
  #@12
def flow():  #@12
    """水往外流一圈；过一会儿再流下一圈，一共流 3 圈"""  #@12
    if len(water) == 0:  #@12
        return  #@12
    r = water[0][2]                # 队头那一格是第几圈  #@12
    while len(water) > 0 and water[0][2] == r:  #@12
        x, y, r = water.popleft()  # 先排进来的先流  #@12
        if r == 3:  #@12
            continue  #@12
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:  #@12
            nx, ny = x + dx, y + dy  #@12
            if grid[ny][nx] == '.' and (nx, ny) != (px, py) and (nx, ny) != (mx, my):  #@12
                grid[ny][nx] = '~'  #@12
                water.append((nx, ny, r + 1))  #@12
    check()  #@12
    draw()  #@12
    screen.ontimer(flow, 250)      # 250 毫秒以后流下一圈  #@12


square(0, 0, '#7cc35a')        # 第 0 列、第 0 行：草地  #@1-2
square(1, 0, '#4a90c8')        # 第 1 列、第 0 行：水  #@1-2
square(0, 1, '#8a8a8a')        # 第 0 列、第 1 行：石头  #@1-2
for y in range(H):  #@2-3
    for x in range(W):  #@2-3
        square(x, y, '#7cc35a')  #@2-3
screen.update()  #@2-3
draw()  #@3
screen.onkey(up, 'Up')  #@5
screen.onkey(down, 'Down')  #@5
screen.onkey(left, 'Left')  #@5
screen.onkey(right, 'Right')  #@5
screen.onkey(dig, 'space')  #@6
screen.onkey(build, 'b')  #@7
screen.onkey(undo, 'z')  #@11
screen.onkey(pour, 'w')  #@12
screen.listen()                # 开始听键盘  #@5
turtle.done()
