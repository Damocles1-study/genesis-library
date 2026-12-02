# 第 27 步新写的代码
# ---------- 第 27 步 · 方格岛联机：两个人一起玩 ----------
# 服务器（10.0.0.1）手里是“唯一的真相”：地图、两个人在哪儿、各砍了几棵树、团团在哪儿。
# 客户只把按键发过去（MOVE w / DIG），服务器每 100 毫秒走一拍，把新的局面发给每个人。
# 协议还是一行一条（第 21 章）：
#   客户 → 服务器：JOIN 名字 / MOVE w|a|s|d / DIG
#   服务器 → 客户：WELCOME 编号、MAP 一行地图（共 10 行）、SET x y 字符、TICK 拍号 编号 x y 木头 …… M x y
import time


class Island:
    def __init__(self):
        self.grid = [list(r) for r in ISLAND_TXT.split('\n')]
        self.H, self.W = len(self.grid), len(self.grid[0])
        self.players, self.mob, self.n, self.changes, self.events = {}, [7, 4], 0, [], []

    def free(self, x, y):
        return 0 <= x < self.W and 0 <= y < self.H and self.grid[y][x] in '.:'

    def join(self, name):
        pid = len(self.players) + 1
        x, y = [(2, 1), (12, 6), (8, 7)][pid - 1]
        self.players[pid] = {'name': name, 'x': x, 'y': y, 'face': (1, 0), 'wood': 0, 'home': (x, y)}
        return pid

    def act(self, pid, cmd):
        p = self.players[pid]
        if cmd in ('w', 'a', 's', 'd'):
            dx, dy = {'w': (0, -1), 'a': (-1, 0), 's': (0, 1), 'd': (1, 0)}[cmd]
            p['face'] = (dx, dy)
            nx, ny = p['x'] + dx, p['y'] + dy
            if self.free(nx, ny) and [nx, ny] != self.mob and not any((q['x'], q['y']) == (nx, ny) for q in self.players.values()):
                p['x'], p['y'] = nx, ny
        elif cmd == 'f':
            tx, ty = p['x'] + p['face'][0], p['y'] + p['face'][1]
            if self.grid[ty][tx] == 'T':
                self.grid[ty][tx] = '.'
                p['wood'] += 1
                self.changes.append((tx, ty, '.'))
                self.events.append(f'第 {self.n} 拍：{p["name"]} 砍了一棵树（{tx}, {ty}），现在有 {p["wood"]} 块木头')

    def chase(self):
        """团团用广度优先找离它最近的人，朝那儿走一步（《链与树》第十七章）"""
        goal = {(p['x'], p['y']) for p in self.players.values()}
        start = tuple(self.mob)
        prev, q = {start: None}, deque([start])
        while q:
            cur = q.popleft()
            if cur in goal:
                while prev[cur] != start and prev[cur] is not None:
                    cur = prev[cur]
                return cur
            for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                nx, ny = cur[0] + dx, cur[1] + dy
                if (nx, ny) not in prev and (self.free(nx, ny) or (nx, ny) in goal):
                    prev[(nx, ny)] = cur
                    q.append((nx, ny))
        return start

    def step(self):
        self.n += 1
        if self.n % 3 == 0 and self.players:
            self.mob = list(self.chase())
            for p in self.players.values():
                if [p['x'], p['y']] == self.mob:
                    lose = (p['wood'] + 1) // 2
                    p['wood'] -= lose
                    p['x'], p['y'] = p['home']
                    self.mob = [7, 4]                     # 团团抱着木头回窝
                    self.events.append(f'第 {self.n} 拍：团团抓住了 {p["name"]}！抢走 {lose} 块木头跑回窝里，{p["name"]}回到出生点')
                    break

    def state(self):
        return f'TICK {self.n} ' + ' '.join(f'{k} {p["x"]} {p["y"]} {p["wood"]}' for k, p in self.players.items()) + f' M {self.mob[0]} {self.mob[1]}'


def render(rows, pos, mob):
    g = [list(r) for r in rows]
    g[mob[1]][mob[0]] = 'M'
    for k, (x, y, w) in pos.items():
        g[y][x] = str(k)
    return [''.join(r) for r in g]


def game_server(game, log, ticks):
    s = yield ('socket', 'tcp')
    yield ('listen', s, 7777)
    conns = []
    spawn(s_machine(game), game_ticker(game, conns, log, ticks))
    while True:
        c = yield ('accept', s)
        c.trace = False
        spawn(c.k.m, game_reader(game, c, conns, log))


def s_machine(game):
    return game.machine


def game_reader(game, c, conns, log):
    buf, pid = bytearray(), None
    while True:
        while b'\n' not in buf:
            d = yield ('recv', c)
            if not d:
                return
            buf += d
        i = buf.index(b'\n')
        ln = bytes(buf[:i]).decode()
        del buf[:i + 1]
        cmd, _, arg = ln.partition(' ')
        if cmd == 'JOIN':
            pid = game.join(arg)
            conns.append(c)
            out = f'WELCOME {pid}\n' + ''.join(f'MAP {"".join(r)}\n' for r in game.grid)
            yield ('send', c, out.encode())
        elif pid:
            key = arg if cmd == 'MOVE' else 'f'
            log.append((SIM.now, 'server', game.players[pid]['name'], key))
            game.act(pid, key)


def game_ticker(game, conns, log, ticks):
    for _ in range(ticks):
        yield ('sleep', 100000)
        game.step()
        out = ''.join(f'SET {x} {y} {ch}\n' for x, y, ch in game.changes) + game.state() + '\n'
        game.changes.clear()
        for c in conns:
            yield ('send', c, out.encode())
    for c in conns:
        yield ('close', c)


def game_client(name, plan, view, log):
    c = yield from tcp_open('10.0.0.1', 7777)
    yield ('send', c, f'JOIN {name}\n'.encode())
    spawn(c.k.m, client_reader(c, name, view, log))
    t = 0
    for at, key in plan:
        yield ('sleep', at - t)
        t = at
        log.append((SIM.now, 'press', name, key))
        yield ('send', c, (f'MOVE {key}\n' if key != 'f' else 'DIG\n').encode())


def client_reader(c, name, view, log):
    buf, rows, me = bytearray(), [], None
    while True:
        d = yield ('recv', c)
        if not d:
            return
        buf += d
        while b'\n' in buf:
            i = buf.index(b'\n')
            ln = bytes(buf[:i]).decode()
            del buf[:i + 1]
            w = ln.split(' ')
            if w[0] == 'WELCOME':
                me = int(w[1])
            elif w[0] == 'MAP':
                rows.append(list(w[1]))
            elif w[0] == 'SET':
                rows[int(w[2])][int(w[1])] = w[3]
            elif w[0] == 'TICK':
                pos = {int(w[k]): (int(w[k + 1]), int(w[k + 2]), int(w[k + 3])) for k in range(2, len(w) - 3, 4)}
                old = view.get(name, {}).get('pos', {}).get(me)
                view[name] = {'n': int(w[1]), 'pos': pos, 'mob': (int(w[-2]), int(w[-1])), 'rows': [''.join(r) for r in rows]}
                if old and old != pos.get(me):
                    log.append((SIM.now, 'see', name, None))
                view.setdefault('frames', {}).setdefault(name, {})[int(w[1])] = render(view[name]['rows'], pos, view[name]['mob'])


def real_play():
    """在本机开一个真的联机方格岛：几个人各开一个终端，用 nc 连上来玩"""
    import selectors
    game, sel = Island(), selectors.DefaultSelector()
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('127.0.0.1', 7777))
    srv.listen()
    srv.setblocking(False)
    sel.register(srv, selectors.EVENT_READ)
    who, bufs = {}, {}
    print('方格岛开在 127.0.0.1:7777。另开终端输入 nc 127.0.0.1 7777，先打名字回车，然后用 w a s d 走、f 砍树（每次回车）。按 control + C 关掉。')
    nxt = time.time()
    try:
        while True:
            for key, _ in sel.select(timeout=max(0, nxt - time.time())):
                c = key.fileobj
                if c is srv:
                    new, _ = srv.accept()
                    new.setblocking(False)
                    sel.register(new, selectors.EVENT_READ)
                    bufs[new] = b''
                    new.sendall('你叫什么名字？\n'.encode())
                    continue
                d = c.recv(1024)
                if not d:
                    sel.unregister(c)
                    c.close()
                    continue
                bufs[c] += d
                while b'\n' in bufs[c]:
                    ln, bufs[c] = bufs[c].split(b'\n', 1)
                    ln = ln.decode(errors='replace').strip()
                    if c not in who:
                        who[c] = game.join(ln or '无名') if len(game.players) < 3 else None
                    elif who[c] and ln[:1] in ('w', 'a', 's', 'd', 'f'):
                        game.act(who[c], ln[:1])
            if time.time() >= nxt:
                nxt += 0.3
                game.step()
                pos = {k: (p['x'], p['y'], p['wood']) for k, p in game.players.items()}
                screen = '\x1b[2J\x1b[H' + '\n'.join(render([''.join(r) for r in game.grid], pos, game.mob)) + '\n' + '  '.join(f'{k}={p["name"]}:{p["wood"]}' for k, p in game.players.items()) + '\n'
                for c in list(who):
                    try:
                        c.sendall(screen.encode())
                    except OSError:
                        pass
    except KeyboardInterrupt:
        print('关掉了')
    finally:
        sel.close()
        srv.close()


def demo():
    ms = town_known([('服务器', '10.0.0.1'), ('小格', '10.0.0.5'), ('豆子', '10.0.0.6')], {'豆子': 39500})
    game = Island()
    game.machine = ms['服务器']
    log, view = [], {}
    spawn(ms['服务器'], game_server(game, log, 40))
    spawn(ms['小格'], game_client('小格', [(200000, 's'), (350000, 'd'), (500000, 'f'), (650000, 's'), (800000, 'f'), (1500000, 'd')], view, log))
    spawn(ms['豆子'], game_client('豆子', [(200000, 'w'), (350000, 'w'), (500000, 'w'), (650000, 'f'), (800000, 's'), (950000, 's'), (1100000, 'a'), (1250000, 'f')], view, log))
    SIM.run()
    print('小格到服务器单程约 1 毫秒，豆子约 40 毫秒；服务器每 100 毫秒走一拍。')
    for name in ('小格', '豆子'):
        press = next(e for e in log if e[1] == 'press' and e[2] == name)
        got = next(e for e in log if e[1] == 'server' and e[2] == name)
        see = next(e for e in log if e[1] == 'see' and e[2] == name)
        print(f'  {name}第一次按键在 {press[0] / 1000:.0f} 毫秒，服务器 {got[0] / 1000:.0f} 毫秒收到，{name}自己屏幕上看到动了是 {see[0] / 1000:.0f} 毫秒（晚了 {(see[0] - press[0]) / 1000:.0f} 毫秒）')
    print('服务器上发生的事：')
    print('\n'.join('  ' + e for e in game.events))
    fr = view['frames']['小格']
    for n in (1, 12, 40):
        print(f'\n小格屏幕上的第 {n} 拍（1 是小格，2 是豆子，M 是团团，T 是树）：')
        print('\n'.join('  ' + r for r in fr[n]))
    final = view['小格']['pos']
    print(f'\n最后：小格 {final[1][2]} 块木头，豆子 {final[2][2]} 块木头。两块屏幕上的画面一样吗？{view["小格"]["rows"] == view["豆子"]["rows"] and view["小格"]["pos"] == view["豆子"]["pos"]}')
    try:
        ans = input('\n要不要在本机开一个真的联机方格岛，用几个终端一起玩？（y/n）')
    except EOFError:
        ans = 'n'
    if ans.strip().lower().startswith('y'):
        real_play()
    else:
        print('好的。想玩的时候再运行这个文件，回答 y。')
