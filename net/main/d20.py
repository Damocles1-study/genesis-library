# 第 20 步新写的代码
# ---------- 第 20 步 · 套接字编程：从模拟器到真的 Mac ----------
# 前面几步，程序向我们自己写的内核 yield ('socket', 'tcp')；真的 Mac 上，Python 的 socket 模块
# 做的是同一件事：每个函数都变成一次系统调用，交给 macOS 的内核（XNU）里真正的 TCP/IP 协议栈。
import socket
import threading

SAME = [('socket', "socket.socket(AF_INET, SOCK_STREAM 或 SOCK_DGRAM)"), ('bind', 's.bind((地址, 端口))'),
        ('listen', 's.listen()'), ('accept', 'c, addr = s.accept()'), ('connect', 's.connect((地址, 端口))'),
        ('send', 'c.sendall(数据)'), ('recv', 'c.recv(最多几个字节)'), ('sendto / recvfrom', 's.sendto(数据, 地址) / s.recvfrom(n)'),
        ('close', 'c.close()')]


def real_tcp_echo():
    """在本机 127.0.0.1 上开一个真的 TCP 回声服务器，再用真的客户端连上去"""
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('127.0.0.1', 0))                    # 端口写 0：让内核随便挑一个空闲的
    srv.listen()
    port = srv.getsockname()[1]

    def serve():
        c, addr = srv.accept()
        with c:
            while True:
                d = c.recv(1024)
                if not d:
                    break
                c.sendall(b'echo ' + d)
        srv.close()
    th = threading.Thread(target=serve)
    th.start()
    cli = socket.create_connection(('127.0.0.1', port), timeout=5)
    out = []
    for w in ('你好', '小芯'):
        cli.sendall(w.encode())
        out.append(cli.recv(1024).decode())
    mine, peer = cli.getsockname(), cli.getpeername()
    cli.close()
    th.join(5)
    return port, out, mine, peer


def real_udp():
    a = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    a.bind(('127.0.0.1', 0))
    b = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    b.settimeout(5)
    b.sendto(b'ping', a.getsockname())
    d, addr = a.recvfrom(100)
    a.sendto(b'pong ' + d, addr)
    r = b.recvfrom(100)[0]
    a.close()
    b.close()
    return r


def demo():
    print('模拟器里的系统调用，和真的 Python socket：')
    for x, y in SAME:
        print(f'  yield ({x!r:<22} …)   ↔   {y}')
    try:
        port, out, mine, peer = real_tcp_echo()
        print(f'真的 TCP：服务器在 127.0.0.1:{port}，客户端从 {mine[0]}:{mine[1]} 连过去，收到 {out}')
        print('真的 UDP：', real_udp())
    except OSError as e:
        print('这台机器上不让开套接字：', e)
    a, b, c = lan3(['甲', '乙', '丙'])
    kern(a).trace = False
    log_lines = []

    def server():
        s = yield ('socket', 'tcp')
        yield ('listen', s, 7)
        while True:
            conn = yield ('accept', s)
            spawn(a, handle(conn), '服务员')          # 每来一个客人，开一个新的“服务员”进程

    def handle(conn):
        while True:
            d = yield ('recv', conn)
            if not d:
                yield ('close', conn)
                return
            yield ('send', conn, d.upper())

    def client(name, words):
        s = yield ('socket', 'tcp')
        conn = yield ('connect', s, ('10.0.0.1', 7))
        conn.trace = False
        for w in words:
            yield ('send', conn, w)
            r = yield ('recv', conn)
            log_lines.append(f'{SIM.now:8.1f} 微秒  {name} 收到 {r.decode()}')
        yield ('close', conn)
    spawn(a, server())
    spawn(b, client('乙', [b'hello', b'tcp']))
    spawn(c, client('丙', [b'xiaoxin', b'net']))
    SIM.run()
    print('模拟器里的并发服务器：一个进程接客，每个客人一个服务员进程')
    print('\n'.join(log_lines))
