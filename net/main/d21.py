# 第 21 步新写的代码
# ---------- 第 21 步 · 聊天室：好几个人一起连、select、自己定协议 ----------
# 协议（一行一条，以换行结束，字是 UTF-8）：
#   客户 → 服务器：NICK 名字 / SAY 一句话 / QUIT
#   服务器 → 客户：*** 某某 进来了 / <某某> 一句话 / *** 某某 走了
# 服务器只用一个进程：select 一次等好几个套接字，谁有动静就处理谁。
import selectors


def _sys_select(self, p, socks):
    def ready(s):
        if isinstance(s, Conn):                       # 先判断是不是连接（服务器那边的连接也记着自己的监听者）
            return bool(s.rcvbuf) or s.eof or s.state == 'CLOSED'
        if hasattr(s, 'listener'):
            return bool(s.listener.backlog)
        return bool(s.rq)
    return self.block(p, lambda: [s for s in socks if ready(s)] or BLOCK)


Kernel.sys_select = _sys_select


def lines(buf):
    """从收到的字节里切出完整的行（TCP 是字节流，一次 recv 可能是半行，也可能是好几行）"""
    out = []
    while b'\n' in buf:
        i = buf.index(b'\n')
        out.append(bytes(buf[:i]).decode())
        del buf[:i + 1]
    return out


def chat_server(m):
    s = yield ('socket', 'tcp')
    yield ('listen', s, 6667)
    names, bufs, members = {}, {}, []
    while True:
        ready = yield ('select', [s] + members)
        for r in ready:
            if r is s:
                c = yield ('accept', s)
                c.trace = False
                members.append(c)
                bufs[c] = bytearray()
                continue
            d = yield ('recv', r)
            if not d:
                members.remove(r)
                if r in names:
                    for o in members:
                        yield ('send', o, f'*** {names[r]} 走了\n'.encode())
                yield ('close', r)
                continue
            bufs[r] += d
            for ln in lines(bufs[r]):
                cmd, _, rest = ln.partition(' ')
                if cmd == 'NICK':
                    names[r] = rest
                    msg = f'*** {rest} 进来了'
                elif cmd == 'SAY':
                    msg = f'<{names.get(r, "?")}> {rest}'
                elif cmd == 'QUIT':
                    yield ('close', r)
                    continue
                else:
                    continue
                for o in members:
                    yield ('send', o, (msg + '\n').encode())


def chat_client(m, nick, plan, screen):
    s = yield ('socket', 'tcp')
    c = yield ('connect', s, ('10.0.0.1', 6667))
    c.trace = False
    buf = bytearray()
    yield ('send', c, f'NICK {nick}\n'.encode())
    for wait, text in plan:
        yield ('sleep', wait)
        if text is None:
            yield ('close', c)
            break
        yield ('send', c, f'SAY {text}\n'.encode())
        while c.rcvbuf:
            buf += yield ('recv', c)
            screen += [f'{nick} 的屏幕：{x}' for x in lines(buf)]
    while True:
        d = yield ('recv', c)
        if not d:
            break
        buf += d
        screen += [f'{nick} 的屏幕：{x}' for x in lines(buf)]


def real_chat():
    """同样的协议，用真的 selectors 在本机跑一遍：一个服务器线程、两个客户"""
    sel = selectors.DefaultSelector()
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('127.0.0.1', 0))
    srv.listen()
    srv.setblocking(False)
    sel.register(srv, selectors.EVENT_READ)
    port, stop = srv.getsockname()[1], threading.Event()
    names, bufs = {}, {}

    def serve():
        while not stop.is_set():
            for key, _ in sel.select(timeout=0.05):
                sk = key.fileobj
                if sk is srv:
                    c, _ = srv.accept()
                    c.setblocking(False)
                    sel.register(c, selectors.EVENT_READ)
                    bufs[c] = bytearray()
                    continue
                try:
                    d = sk.recv(4096)
                except ConnectionError:
                    d = b''
                if not d:
                    sel.unregister(sk)
                    sk.close()
                    continue
                bufs[sk] += d
                for ln in lines(bufs[sk]):
                    cmd, _, rest = ln.partition(' ')
                    if cmd == 'NICK':
                        names[sk], msg = rest, f'*** {rest} 进来了'
                    else:
                        msg = f'<{names.get(sk, "?")}> {rest}'
                    for k2 in list(sel.get_map().values()):
                        if k2.fileobj is not srv:
                            k2.fileobj.sendall((msg + '\n').encode())
        sel.close()
        srv.close()
    th = threading.Thread(target=serve)
    th.start()
    a = socket.create_connection(('127.0.0.1', port), timeout=5)
    b = socket.create_connection(('127.0.0.1', port), timeout=5)
    a.sendall('NICK 小格\n'.encode())
    b.sendall('NICK 豆子\n'.encode())
    a.sendall('SAY 来挖矿吗\n'.encode())
    import time
    time.sleep(0.3)
    got = b.recv(4096).decode().strip().split('\n')
    a.close()
    b.close()
    stop.set()
    th.join(5)
    return got


def demo():
    a, b, c, d = lan3(['服务器', '小格', '豆子', '阿浪'], delay=50)
    kern(a).trace = False
    screen = []
    spawn(a, chat_server(a))
    spawn(b, chat_client(b, '小格', [(1000, '大家好'), (3000, '一起挖矿吗？'), (6000, None)], screen))
    spawn(c, chat_client(c, '豆子', [(2000, '好啊'), (4000, '我带镐子')], screen))
    spawn(d, chat_client(d, '阿浪', [(2500, '我也来')], screen))
    SIM.run()
    print('\n'.join(x for x in screen if x.startswith('豆子')))
    print(f'（三个人的屏幕上一共显示了 {len(screen)} 行）')
    try:
        print('用真的套接字在本机跑同一个协议，豆子收到：', real_chat())
    except OSError as e:
        print('这台机器上不让开套接字：', e)
