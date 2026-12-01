# 小岛工坊 · 第 13 天：水桶
# 保存成 isle.py，按 F5 运行。按键没反应时，先用鼠标点一下小岛的窗口。

import turtle
from collections import deque

SIZE = 36                      # 一格是 36 × 36 个像素
LEVELS = [
    {'name': '第 1 关 · 石头窝', 'kind': 'chase', 'gold': 12, 'silver': 18,
     'buckets': 0,
     'tip': '团团只往离你远的那一边走。那边走不通，它就站着不动。',
     'map': ['~~~~~~~~~~~~~~~~',
             '~~::::~~~~::::~~',
             '~::..:::::::.::~',
             '~:..T...##...T:~',
             '~:.....#M#....:~',
             '~:............:~',
             '~:..T......:..:~',
             '~::......P:::::~',
             '~~::::::::::~~~~',
             '~~~~~~~~~~~~~~~~']},
    {'name': '第 2 关 · 蓝团团', 'kind': 'flee', 'gold': 12, 'silver': 18,
     'buckets': 0,
     'tip': '蓝团团躲着你。你站在它旁边，那一边就算堵住了。',
     'map': ['~~~~~~~~~~~~~~~~',
             '~~:::~~~~~~:::~~',
             '~::.::::::::..:~',
             '~:..T....T....:~',
             '~:.....M......:~',
             '~:....##..T...:~',
             '~:.T..#P......:~',
             '~::.......T..::~',
             '~~::::::::::::~~',
             '~~~~~~~~~~~~~~~~']},
    {'name': '第 3 关 · 水坝', 'kind': 'chase', 'gold': 8, 'silver': 12,
     'buckets': 1,
     'tip': '一桶水最多弄湿 6 格草地。沙子挡得住水。',
     'map': ['~~~~~~~~~~~~~~~~',
             '~::::::::::::::~',
             '~:..:.....:...:~',
             '~:..:.M...:...:~',
             '~:..:.....:...:~',
             '~:..::::.::...:~',
             '~:............:~',
             '~:.....P......:~',
             '~:::::::::::::~~',
             '~~~~~~~~~~~~~~~~']},
    {'name': '第 4 关 · 大岛', 'kind': 'chase', 'gold': 14, 'silver': 21,
     'buckets': 1,
     'tip': '木头和水都要用上。先想好团团会停在哪儿。',
     'map': ['~~~~~~~~~~~~~~~~',
             '~~::::~~~~::::~~',
             '~::T.::::::..T:~',
             '~:......M.....:~',
             '~:..#.........:~',
             '~:.......#....:~',
             '~:.T..........:~',
             '~::....P....::~~',
             '~~:::::::::::~~~',
             '~~~~~~~~~~~~~~~~']},
]
COLORS = {
    '~': '#4a90c8',    # 水
    '.': '#7cc35a',    # 草地
    ':': '#e8d48a',    # 沙滩
    '#': '#8a8a8a',    # 石头
    'T': '#7cc35a',    # 树：底下是草地，上面再画一个树冠
    'W': '#a0522d',    # 你放的木块
}
MOB_COLORS = {'chase': '#e53935', 'flee': '#1e88e5'}    # 红团团追你，蓝团团躲你
HELP = '方向键 走  空格 挖  B 放  W 倒水  Z 撤销  R 重来  N 下一关'
W = len(LEVELS[0]['map'][0])   # 每一关的地图都是一样大
H = len(LEVELS[0]['map'])
level = 0                      # 现在是第几关（从 0 数）

history = []                   # 撤销用的一摞记录
water = deque()                # 正在流的水排成一队
wet = 0                        # 这一桶已经弄湿了几格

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


def say(x, y, text, size, color):
    """在屏幕的 (x, y) 写一行字"""
    pen.goto(x, y)
    pen.color(color)
    pen.write(text, font=('Arial', size, 'normal'))


def banner(text, color):
    """在小岛正中间写一行大字，底下垫一块白板"""
    pen.goto(-170, 70)
    pen.color(color, 'white')
    pen.pendown()
    pen.begin_fill()
    for i in range(2):
        pen.forward(340)
        pen.right(90)
        pen.forward(110)
        pen.right(90)
    pen.end_fill()
    pen.penup()
    pen.goto(0, -20)
    pen.write(text, align='center', font=('Arial', 44, 'bold'))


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
    dot(px, py, 'white', SIZE * 0.7)                        # 你
    dot(px + fx * 0.22, py + fy * 0.22, 'black', 9)         # 眼睛：看着你面朝的那边
    if turns % 2 == 1:                                      # 再过一回合团团就要走了
        dot(mx, my, 'gold', SIZE * 0.9)                     # 给它一圈金光
    dot(mx, my, MOB_COLORS[kind], SIZE * 0.65)              # 团团：红的还是蓝的
    dot(mx - 0.12, my - 0.06, 'white', 8)                   # 团团的两只眼睛
    dot(mx + 0.12, my - 0.06, 'white', 8)
    left = -W * SIZE / 2
    top = H * SIZE / 2 + 30        # 小岛上边再往上一点
    bottom = -H * SIZE / 2 + 20    # 小岛的下边
    say(left, top, status(), 16, 'black')
    say(left, bottom - 35, HELP, 13, '#555555')
    say(left, bottom - 60, message(), 14, '#1565c0')
    if caught:
        banner('哎呀！', '#c62828')
    if won:
        banner('★' * stars() + '☆' * (3 - stars()), '#e6a700')
    screen.update()


def status():
    """写在最上面的那一行字"""
    name = LEVELS[level]['name']
    return f'{name}    回合 {turns}    木头 {wood}    水桶 {buckets}'


def message():
    """看情况，在小岛下面说一句话"""
    if caught:
        return '被团团抓住了！按 Z 退一步，或者按 R 重来'
    if won:
        return f'你赢了！用了 {turns} 回合。{LEVELS[level]["gold"]} 回合以内赢，就是三颗星'
    if turns == 0:                 # 刚开局：说一说这一关的诀窍
        return LEVELS[level]['tip']
    if turns % 2 == 1:
        return '团团在发光：你再做一件事，它就走一步'
    return ''


def can_walk(x, y):
    """这一格你能不能站：草地和沙滩能，水、石头、树、木块不能"""
    if (x, y) == (mx, my):         # 团团站着的那一格，你也不能踩
        return False
    return grid[y][x] == '.' or grid[y][x] == ':'


def mob_can_go(x, y):
    """这一格团团能不能走：它只走草地，不敢踩沙子"""
    if kind == 'flee' and (x, y) == (px, py):    # 蓝团团不往你身上走
        return False
    return grid[y][x] == '.'


def sign(n):
    """正数给 1，负数给 -1，零给 0"""
    if n > 0:
        return 1
    if n < 0:
        return -1
    return 0


def mob_step():
    """团团只朝“离你远的那一边”走一格；那边走不通，就站着不动"""
    global mx, my
    dx = sign(px - mx)             # 你在它右边是 1，左边是 -1
    dy = sign(py - my)             # 你在它下边是 1，上边是 -1
    if kind == 'flee':             # 蓝团团反过来，往远处跑
        dx, dy = -dx, -dy
    if abs(py - my) > abs(px - mx):   # 上下离得更远：只走上下
        dx = 0
    else:                          # 否则只走左右
        dy = 0
    if (dx, dy) != (0, 0) and mob_can_go(mx + dx, my + dy):
        mx = mx + dx
        my = my + dy


def end_turn():
    """你做完一件事，就过了一回合；每两回合，团团走一步"""
    global turns
    turns = turns + 1
    if turns % 2 == 0:
        mob_step()
    check()
    draw()


def playing():
    """游戏还在进行吗"""
    return not caught and not won and len(water) == 0     # 水还在流，也先等一等


def trapped():
    """团团四面都走不了，就是被围住了"""
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        if mob_can_go(mx + dx, my + dy):
            return False
    return True


def ding():
    """让电脑“叮”一声（有的电脑静音，听不见也没关系）"""
    screen.getcanvas().bell()


def check():
    """看看是被抓住了，还是赢了"""
    global caught, won
    if (px, py) == (mx, my):
        caught = True
        ding()
    elif trapped():
        won = True
        ding()


def stars():
    """这一局能拿几颗星"""
    if turns <= LEVELS[level]['gold']:
        return 3
    elif turns <= LEVELS[level]['silver']:
        return 2
    return 1


def start():
    """照着地图摆好一切，从头开始"""
    global grid, px, py, mx, my, fx, fy, wood, turns, caught, won, kind, buckets
    grid = []
    for y in range(H):
        row = list(LEVELS[level]['map'][y])
        for x in range(W):
            if row[x] == 'P':
                px, py = x, y
                row[x] = '.'
            if row[x] == 'M':
                mx, my = x, y
                row[x] = '.'
        grid.append(row)
    kind = LEVELS[level]['kind']   # 'chase' 是红团团，'flee' 是蓝团团
    buckets = LEVELS[level]['buckets']   # 这一关给你几桶水
    fx, fy = 1, 0
    wood = 0
    turns = 0
    caught = False
    won = False
    history.clear()


def save():
    """把现在的样子抄一份，放到那一摞的最上面"""
    copy = []
    for row in grid:
        copy.append(row[:])
    history.append((px, py, fx, fy, mx, my, wood, turns, buckets, copy))


def undo():
    """拿走最上面那一份，变回那时候的样子"""
    global px, py, fx, fy, mx, my, wood, turns, buckets, grid, caught, won
    if len(history) == 0 or len(water) > 0:
        return
    px, py, fx, fy, mx, my, wood, turns, buckets, grid = history.pop()
    caught = False
    won = False
    draw()


def restart():
    """按 R：这一关从头来"""
    start()
    draw()


def next_level():
    """按 N：换下一关；最后一关之后回到第 1 关"""
    global level
    level = (level + 1) % len(LEVELS)
    start()
    draw()


def move(dx, dy):
    """往 (dx, dy) 那边走一格"""
    global px, py, fx, fy
    if not playing():
        return
    fx, fy = dx, dy                # 先转过身去
    nx, ny = px + dx, py + dy      # 想去的那一格
    if can_walk(nx, ny):
        save()
        px, py = nx, ny
        end_turn()
        return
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
    """挖掉面前的树（或者木块），得到一块木头"""
    global wood
    if not playing():
        return
    tx, ty = front()
    if grid[ty][tx] == 'T' or grid[ty][tx] == 'W':          # 树和木块都能挖
        save()
        grid[ty][tx] = '.'
        wood = wood + 1
        end_turn()
        return
    draw()


def build():
    """在面前的草地上放一块木块"""
    global wood
    if not playing():
        return
    tx, ty = front()
    if wood > 0 and grid[ty][tx] == '.' and (tx, ty) != (mx, my):
        save()
        grid[ty][tx] = 'W'
        wood = wood - 1
        end_turn()
        return
    draw()


def pour():
    """在面前的草地上倒一桶水"""
    global buckets, wet
    if not playing():
        return
    tx, ty = front()
    if buckets > 0 and grid[ty][tx] == '.' and (tx, ty) != (mx, my):
        save()
        buckets = buckets - 1
        wet = 0
        water.append((tx, ty))     # 第一格排进队
        flow()


def flow():
    """队头那一格变成水，再把它的四个邻居排到队尾；过一会儿再来"""
    global wet
    x, y = water.popleft()         # 先排进来的先流
    if grid[y][x] == '.' and (x, y) != (px, py) and (x, y) != (mx, my):
        grid[y][x] = '~'
        wet = wet + 1
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            water.append((x + dx, y + dy))
    if len(water) == 0 or wet == 6:     # 没得流了，或者已经湿了 6 格
        water.clear()
        end_turn()                 # 水停了，这一回合才算完
        return
    draw()
    screen.ontimer(flow, 120)      # 120 毫秒以后流下一格


start()
draw()
screen.onkey(up, 'Up')
screen.onkey(down, 'Down')
screen.onkey(left, 'Left')
screen.onkey(right, 'Right')
screen.onkey(dig, 'space')
screen.onkey(build, 'b')
screen.onkey(undo, 'z')
screen.onkey(restart, 'r')
screen.onkey(next_level, 'n')
screen.onkey(pour, 'w')
screen.listen()                # 开始听键盘
turtle.done()
