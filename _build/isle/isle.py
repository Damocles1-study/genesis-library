import turtle
from collections import deque  #@13

SIZE = 36                      # 一格是 36 × 36 个像素
W = 16                         # 小岛有 16 格宽  #@1-3
H = 10                         # 10 格高  #@1-3
MAP = [  #@3-12
    '~~~~~~~~~~~~~~~~',  #@3-12
    '~~::::~~~~::::~~',  #@3-12
    '~::..:::::::.::~',  #@3-12
    '~:..T...##...T:~',  #@3-12
    '~:.....#.#....:~',  #@3-4
    '~:.....#M#....:~',  #@4-12
    '~:............:~',  #@3-12
    '~:..T......:..:~',  #@3-12
    '~::.......:::::~',  #@3-4
    '~::......P:::::~',  #@4-12
    '~~::::::::::~~~~',  #@3-12
    '~~~~~~~~~~~~~~~~',  #@3-12
]  #@3-12
LEVELS = [  #@12
    {'name': '第 1 关 · 石头窝', 'kind': 'chase', 'gold': 12, 'silver': 18,  #@12
     'buckets': 0,  #@13
     'tip': '团团只往离你远的那一边走。那边走不通，它就站着不动。',  #@12
     'map': ['~~~~~~~~~~~~~~~~',  #@12
             '~~::::~~~~::::~~',  #@12
             '~::..:::::::.::~',  #@12
             '~:..T...##...T:~',  #@12
             '~:.....#M#....:~',  #@12
             '~:............:~',  #@12
             '~:..T......:..:~',  #@12
             '~::......P:::::~',  #@12
             '~~::::::::::~~~~',  #@12
             '~~~~~~~~~~~~~~~~']},  #@12
    {'name': '第 2 关 · 蓝团团', 'kind': 'flee', 'gold': 12, 'silver': 18,  #@12
     'buckets': 0,  #@13
     'tip': '蓝团团躲着你。你站在它旁边，那一边就算堵住了。',  #@12
     'map': ['~~~~~~~~~~~~~~~~',  #@12
             '~~:::~~~~~~:::~~',  #@12
             '~::.::::::::..:~',  #@12
             '~:..T....T....:~',  #@12
             '~:.....M......:~',  #@12
             '~:....##..T...:~',  #@12
             '~:.T..#P......:~',  #@12
             '~::.......T..::~',  #@12
             '~~::::::::::::~~',  #@12
             '~~~~~~~~~~~~~~~~']},  #@12
    {'name': '第 3 关 · 水坝', 'kind': 'chase', 'gold': 8, 'silver': 12,  #@13
     'buckets': 1,  #@13
     'tip': '一桶水最多弄湿 6 格草地。沙子挡得住水。',  #@13
     'map': ['~~~~~~~~~~~~~~~~',  #@13
             '~::::::::::::::~',  #@13
             '~:..:.....:...:~',  #@13
             '~:..:.M...:...:~',  #@13
             '~:..:.....:...:~',  #@13
             '~:..::::.::...:~',  #@13
             '~:............:~',  #@13
             '~:.....P......:~',  #@13
             '~:::::::::::::~~',  #@13
             '~~~~~~~~~~~~~~~~']},  #@13
    {'name': '第 4 关 · 大岛', 'kind': 'chase', 'gold': 14, 'silver': 21,  #@13
     'buckets': 1,  #@13
     'tip': '木头和水都要用上。先想好团团会停在哪儿。',  #@13
     'map': ['~~~~~~~~~~~~~~~~',  #@13
             '~~::::~~~~::::~~',  #@13
             '~::T.::::::..T:~',  #@13
             '~:......M.....:~',  #@13
             '~:..#.........:~',  #@13
             '~:.......#....:~',  #@13
             '~:.T..........:~',  #@13
             '~::....P....::~~',  #@13
             '~~:::::::::::~~~',  #@13
             '~~~~~~~~~~~~~~~~']},  #@13
]  #@12
COLORS = {  #@3
    '~': '#4a90c8',    # 水  #@3
    '.': '#7cc35a',    # 草地  #@3
    ':': '#e8d48a',    # 沙滩  #@3
    '#': '#8a8a8a',    # 石头  #@3
    'T': '#7cc35a',    # 树：底下是草地，上面再画一个树冠  #@3
    'W': '#a0522d',    # 你放的木块  #@7
}  #@3
MOB_COLORS = {'chase': '#e53935', 'flee': '#1e88e5'}    # 红团团追你，蓝团团躲你  #@12
HELP = '方向键 走'  #@5-6
HELP = '方向键 走    空格 挖树'  #@6-7
HELP = '方向键 走    空格 挖    B 放木块'  #@7-10
HELP = '方向键 走    空格 挖    B 放木块    Z 撤销    R 重来'  #@10-12
HELP = '方向键 走  空格 挖  B 放木块  Z 撤销  R 重来  N 下一关'  #@12-13
HELP = '方向键 走  空格 挖  B 放  W 倒水  Z 撤销  R 重来  N 下一关'  #@13
W = len(MAP[0])                # 一行有几个字，小岛就有几格宽  #@3-12
H = len(MAP)                   # 有几行，就有几格高  #@3-12
W = len(LEVELS[0]['map'][0])   # 每一关的地图都是一样大  #@12
H = len(LEVELS[0]['map'])  #@12
level = 0                      # 现在是第几关（从 0 数）  #@12

grid = []                      # 把每一行拆成一格一格，以后才能改  #@3-4
for row in MAP:  #@3-4
    grid.append(list(row))  #@3-4
grid = []                      # 把每一行拆成一格一格，以后才能改  #@4-10
for y in range(H):  #@4-10
    row = list(MAP[y])  #@4-10
    for x in range(W):  #@4-10
        if row[x] == 'P':      # P 是你一开始站的地方  #@4-10
            px, py = x, y  #@4-10
            row[x] = '.'  #@4-10
        if row[x] == 'M':      # M 是团团一开始站的地方  #@4-10
            mx, my = x, y  #@4-10
            row[x] = '.'  #@4-10
    grid.append(row)  #@4-10
fx, fy = 1, 0                  # 你面朝哪边：(1, 0) 是朝右  #@6-10
wood = 0                       # 手里有几块木头  #@6-10
turns = 0                      # 过了几回合  #@8-10
caught = False                 # 被团团抓住了吗  #@9-10
won = False                    # 把团团围住了吗  #@9-10
history = []                   # 撤销用的一摞记录  #@10
water = deque()                # 正在流的水排成一队  #@13
wet = 0                        # 这一桶已经弄湿了几格  #@13

screen = turtle.Screen()
screen.title('小岛工坊')
screen.setup(W * SIZE + 60, H * SIZE + 160)
screen.tracer(0)               # 先别一笔一笔地显示，画完再一起显示  #@2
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


def dot(x, y, color, size):  #@3
    """在第 x 列、第 y 行这一格的正中间点一个圆点"""  #@3
    sx, sy = to_screen(x, y)  #@3
    pen.goto(sx + SIZE / 2, sy - SIZE / 2)  #@3
    pen.dot(size, color)  #@3
  #@3
  #@3
def say(x, y, text, size, color):  #@5
    """在屏幕的 (x, y) 写一行字"""  #@5
    pen.goto(x, y)  #@5
    pen.color(color)  #@5
    pen.write(text, font=('Arial', size, 'normal'))  #@5
  #@11
  #@11
def banner(text, color):  #@11
    """在小岛正中间写一行大字，底下垫一块白板"""  #@11
    pen.goto(-170, 70)  #@11
    pen.color(color, 'white')  #@11
    pen.pendown()  #@11
    pen.begin_fill()  #@11
    for i in range(2):  #@11
        pen.forward(340)  #@11
        pen.right(90)  #@11
        pen.forward(110)  #@11
        pen.right(90)  #@11
    pen.end_fill()  #@11
    pen.penup()  #@11
    pen.goto(0, -20)  #@11
    pen.write(text, align='center', font=('Arial', 44, 'bold'))  #@11
  #@3
  #@3
def draw():  #@3
    """把整个小岛重新画一遍"""  #@3
    pen.clear()  #@3
    for y in range(H):  #@3
        for x in range(W):  #@3
            square(x, y, COLORS[grid[y][x]])  #@3
            if grid[y][x] == 'T':  #@3
                dot(x, y, '#1b5e20', SIZE * 0.8)            # 树冠  #@3
            if grid[y][x] == '#':  #@3
                dot(x - 0.12, y - 0.12, '#b8b8b8', SIZE * 0.3)   # 石头上的亮光  #@3
    dot(px, py, 'white', SIZE * 0.7)                        # 你  #@4
    dot(px + fx * 0.22, py + fy * 0.22, 'black', 9)         # 眼睛：看着你面朝的那边  #@6
    if turns % 2 == 1:                                      # 再过一回合团团就要走了  #@8
        dot(mx, my, 'gold', SIZE * 0.9)                     # 给它一圈金光  #@8
    dot(mx, my, '#e53935', SIZE * 0.65)                     # 团团  #@4-12
    dot(mx, my, MOB_COLORS[kind], SIZE * 0.65)              # 团团：红的还是蓝的  #@12
    dot(mx - 0.12, my - 0.06, 'white', 8)                   # 团团的两只眼睛  #@4
    dot(mx + 0.12, my - 0.06, 'white', 8)  #@4
    left = -W * SIZE / 2  #@5
    top = H * SIZE / 2 + 30        # 小岛上边再往上一点  #@6
    bottom = -H * SIZE / 2 + 20    # 小岛的下边  #@5
    say(left, top, status(), 16, 'black')  #@6
    say(left, bottom - 35, HELP, 13, '#555555')  #@5
    say(left, bottom - 60, message(), 14, '#1565c0')  #@9
    if caught:  #@11
        banner('哎呀！', '#c62828')  #@11
    if won:  #@11
        banner('★' * stars() + '☆' * (3 - stars()), '#e6a700')  #@11
    screen.update()  #@3
  #@6
  #@6
def status():  #@6
    """写在最上面的那一行字"""  #@6
    return f'木头 {wood}'  #@6-8
    return f'回合 {turns}    木头 {wood}'  #@8-12
    name = LEVELS[level]['name']  #@12
    return f'{name}    回合 {turns}    木头 {wood}'  #@12-13
    return f'{name}    回合 {turns}    木头 {wood}    水桶 {buckets}'  #@13
  #@9
  #@9
def message():  #@9
    """看情况，在小岛下面说一句话"""  #@9
    if caught:  #@9
        return '被团团抓住了！'  #@9-10
        return '被团团抓住了！按 Z 退一步，或者按 R 重来'  #@10
    if won:  #@9
        return '把团团围住了，你赢了！'  #@9-11
        return f'你赢了！用了 {turns} 回合。{GOLD} 回合以内赢，就是三颗星'  #@11-12
        return f'你赢了！用了 {turns} 回合。{LEVELS[level]["gold"]} 回合以内赢，就是三颗星'  #@12
    if turns == 0:                 # 刚开局：说一说这一关的诀窍  #@12
        return LEVELS[level]['tip']  #@12
    if turns % 2 == 1:  #@9
        return '团团在发光：你再做一件事，它就走一步'  #@9
    return ''  #@9
  #@5
  #@5
def can_walk(x, y):  #@5
    """这一格你能不能站：草地和沙滩能，水、石头、树、木块不能"""  #@5
    return grid[y][x] == '.' or grid[y][x] == ':'  #@5-9
    if (x, y) == (mx, my):         # 团团站着的那一格，你也不能踩  #@9
        return False  #@9
    return grid[y][x] == '.' or grid[y][x] == ':'  #@9
  #@8
  #@8
def mob_can_go(x, y):  #@8
    """这一格团团能不能走：它只走草地，不敢踩沙子"""  #@8
    if kind == 'flee' and (x, y) == (px, py):    # 蓝团团不往你身上走  #@12
        return False  #@12
    return grid[y][x] == '.'  #@8
  #@8
  #@8
def sign(n):  #@8
    """正数给 1，负数给 -1，零给 0"""  #@8
    if n > 0:  #@8
        return 1  #@8
    if n < 0:  #@8
        return -1  #@8
    return 0  #@8
  #@8
  #@8
def mob_step():  #@8
    """团团只朝“离你远的那一边”走一格；那边走不通，就站着不动"""  #@8
    global mx, my  #@8
    dx = sign(px - mx)             # 你在它右边是 1，左边是 -1  #@8
    dy = sign(py - my)             # 你在它下边是 1，上边是 -1  #@8
    if kind == 'flee':             # 蓝团团反过来，往远处跑  #@12
        dx, dy = -dx, -dy  #@12
    if abs(py - my) > abs(px - mx):   # 上下离得更远：只走上下  #@8
        dx = 0  #@8
    else:                          # 否则只走左右  #@8
        dy = 0  #@8
    if (dx, dy) != (0, 0) and mob_can_go(mx + dx, my + dy):  #@8
        mx = mx + dx  #@8
        my = my + dy  #@8
  #@8
  #@8
def end_turn():  #@8
    """你做完一件事，就过了一回合；每两回合，团团走一步"""  #@8
    global turns  #@8
    turns = turns + 1  #@8
    if turns % 2 == 0:  #@8
        mob_step()  #@8
    check()  #@9
    draw()  #@8
  #@9
  #@9
def playing():  #@9
    """游戏还在进行吗"""  #@9
    return not caught and not won  #@9-13
    return not caught and not won and len(water) == 0     # 水还在流，也先等一等  #@13
  #@9
  #@9
def trapped():  #@9
    """团团四面都走不了，就是被围住了"""  #@9
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:  #@9
        if mob_can_go(mx + dx, my + dy):  #@9
            return False  #@9
    return True  #@9
  #@9
  #@9
def ding():  #@9
    """让电脑“叮”一声（有的电脑静音，听不见也没关系）"""  #@9
    screen.getcanvas().bell()  #@9
  #@9
  #@9
def check():  #@9
    """看看是被抓住了，还是赢了"""  #@9
    global caught, won  #@9
    if (px, py) == (mx, my):  #@9
        caught = True  #@9
        ding()  #@9
    elif trapped():  #@9
        won = True  #@9
        ding()  #@9
  #@11
  #@11
GOLD = 12                      # 12 回合以内赢：三颗星  #@11-12
SILVER = 18                    # 18 回合以内赢：两颗星  #@11-12
  #@11
  #@11
def stars():  #@11
    """这一局能拿几颗星"""  #@11
    if turns <= GOLD:  #@11-12
    if turns <= LEVELS[level]['gold']:  #@12
        return 3  #@11
    elif turns <= SILVER:  #@11-12
    elif turns <= LEVELS[level]['silver']:  #@12
        return 2  #@11
    return 1  #@11
  #@10
  #@10
def start():  #@10
    """照着地图摆好一切，从头开始"""  #@10
    global grid, px, py, mx, my, fx, fy, wood, turns, caught, won  #@10-12
    global grid, px, py, mx, my, fx, fy, wood, turns, caught, won, kind  #@12-13
    global grid, px, py, mx, my, fx, fy, wood, turns, caught, won, kind, buckets  #@13
    grid = []  #@10
    for y in range(H):  #@10
        row = list(MAP[y])  #@10-12
        row = list(LEVELS[level]['map'][y])  #@12
        for x in range(W):  #@10
            if row[x] == 'P':  #@10
                px, py = x, y  #@10
                row[x] = '.'  #@10
            if row[x] == 'M':  #@10
                mx, my = x, y  #@10
                row[x] = '.'  #@10
        grid.append(row)  #@10
    kind = LEVELS[level]['kind']   # 'chase' 是红团团，'flee' 是蓝团团  #@12
    buckets = LEVELS[level]['buckets']   # 这一关给你几桶水  #@13
    fx, fy = 1, 0  #@10
    wood = 0  #@10
    turns = 0  #@10
    caught = False  #@10
    won = False  #@10
    history.clear()  #@10
  #@10
  #@10
def save():  #@10
    """把现在的样子抄一份，放到那一摞的最上面"""  #@10
    copy = []  #@10
    for row in grid:  #@10
        copy.append(row[:])  #@10
    history.append((px, py, fx, fy, mx, my, wood, turns, copy))  #@10-13
    history.append((px, py, fx, fy, mx, my, wood, turns, buckets, copy))  #@13
  #@10
  #@10
def undo():  #@10
    """拿走最上面那一份，变回那时候的样子"""  #@10
    global px, py, fx, fy, mx, my, wood, turns, grid, caught, won  #@10-13
    global px, py, fx, fy, mx, my, wood, turns, buckets, grid, caught, won  #@13
    if len(history) == 0 or len(water) > 0:  #@13
        return  #@13
    if len(history) == 0:  #@10-13
        return  #@10-13
    px, py, fx, fy, mx, my, wood, turns, grid = history.pop()  #@10-13
    px, py, fx, fy, mx, my, wood, turns, buckets, grid = history.pop()  #@13
    caught = False  #@10
    won = False  #@10
    draw()  #@10
  #@10
  #@10
def restart():  #@10
    """按 R：这一关从头来"""  #@10
    start()  #@10
    draw()  #@10
  #@12
  #@12
def next_level():  #@12
    """按 N：换下一关；最后一关之后回到第 1 关"""  #@12
    global level  #@12
    level = (level + 1) % len(LEVELS)  #@12
    start()  #@12
    draw()  #@12
  #@5
  #@5
def move(dx, dy):  #@5
    """往 (dx, dy) 那边走一格"""  #@5
    global px, py  #@5-6
    global px, py, fx, fy  #@6
    if not playing():  #@9
        return  #@9
    fx, fy = dx, dy                # 先转过身去  #@6
    nx, ny = px + dx, py + dy      # 想去的那一格  #@5
    if can_walk(nx, ny):  #@5
        save()  #@10
        px, py = nx, ny  #@5
        end_turn()  #@8
        return  #@8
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
    """挖掉面前的树（或者木块），得到一块木头"""  #@6
    global wood  #@6
    if not playing():  #@9
        return  #@9
    tx, ty = front()  #@6
    if grid[ty][tx] == 'T':  #@6-7
    if grid[ty][tx] == 'T' or grid[ty][tx] == 'W':          # 树和木块都能挖  #@7
        save()  #@10
        grid[ty][tx] = '.'  #@6
        wood = wood + 1  #@6
        end_turn()  #@8
        return  #@8
    draw()  #@6
  #@7
  #@7
def build():  #@7
    """在面前的草地上放一块木块"""  #@7
    global wood  #@7
    if not playing():  #@9
        return  #@9
    tx, ty = front()  #@7
    if wood > 0 and grid[ty][tx] == '.' and (tx, ty) != (mx, my):  #@7
        save()  #@10
        grid[ty][tx] = 'W'  #@7
        wood = wood - 1  #@7
        end_turn()  #@8
        return  #@8
    draw()  #@7
  #@13
  #@13
def pour():  #@13
    """在面前的草地上倒一桶水"""  #@13
    global buckets, wet  #@13
    if not playing():  #@13
        return  #@13
    tx, ty = front()  #@13
    if buckets > 0 and grid[ty][tx] == '.' and (tx, ty) != (mx, my):  #@13
        save()  #@13
        buckets = buckets - 1  #@13
        wet = 0  #@13
        water.append((tx, ty))     # 第一格排进队  #@13
        flow()  #@13
  #@13
  #@13
def flow():  #@13
    """队头那一格变成水，再把它的四个邻居排到队尾；过一会儿再来"""  #@13
    global wet  #@13
    x, y = water.popleft()         # 先排进来的先流  #@13
    if grid[y][x] == '.' and (x, y) != (px, py) and (x, y) != (mx, my):  #@13
        grid[y][x] = '~'  #@13
        wet = wet + 1  #@13
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:  #@13
            water.append((x + dx, y + dy))  #@13
    if len(water) == 0 or wet == 6:     # 没得流了，或者已经湿了 6 格  #@13
        water.clear()  #@13
        end_turn()                 # 水停了，这一回合才算完  #@13
        return  #@13
    draw()  #@13
    screen.ontimer(flow, 120)      # 120 毫秒以后流下一格  #@13


square(0, 0, '#7cc35a')        # 第 0 列、第 0 行：草地  #@1-2
square(1, 0, '#4a90c8')        # 第 1 列、第 0 行：水  #@1-2
square(0, 1, '#8a8a8a')        # 第 0 列、第 1 行：石头  #@1-2
for y in range(H):  #@2-3
    for x in range(W):  #@2-3
        square(x, y, '#7cc35a')  #@2-3
screen.update()  #@2-3
start()  #@10
draw()  #@3
screen.onkey(up, 'Up')  #@5
screen.onkey(down, 'Down')  #@5
screen.onkey(left, 'Left')  #@5
screen.onkey(right, 'Right')  #@5
screen.onkey(dig, 'space')  #@6
screen.onkey(build, 'b')  #@7
screen.onkey(undo, 'z')  #@10
screen.onkey(restart, 'r')  #@10
screen.onkey(next_level, 'n')  #@12
screen.onkey(pour, 'w')  #@13
screen.listen()                # 开始听键盘  #@5
turtle.done()
